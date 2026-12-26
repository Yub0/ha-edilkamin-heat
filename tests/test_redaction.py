"""Tests unitaires purs de redaction.py (récursif, insensible casse, sans mutation)."""
from __future__ import annotations

import ast
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

redaction = load_pure("redaction")

REDACTED = "**REDACTED**"


class RedactionKeysTest(unittest.TestCase):
    def test_redact_keys_non_empty_strings(self):
        keys = redaction.REDACT_KEYS
        self.assertTrue(len(keys) > 0)
        for key in keys:
            self.assertIsInstance(key, str)
            self.assertTrue(key)

    def test_every_redact_key_is_redacted(self):
        for key in redaction.REDACT_KEYS:
            with self.subTest(key=key):
                secret = f"secret-value-{key}-123"
                result = redaction.redact_data({"entry": {key: secret}})
                self.assertEqual(result["entry"][key], REDACTED)
                self.assertNotIn(secret, json.dumps(result))

    def test_case_insensitive(self):
        for key in redaction.REDACT_KEYS:
            for variant in (key.upper(), key.lower(), key.title()):
                with self.subTest(key=variant):
                    secret = "s3cr3t-0601020304"
                    result = redaction.redact_data(
                        {"Nested": [{variant: secret, "normal": "ok"}]}
                    )
                    self.assertEqual(result["Nested"][0][variant], REDACTED)
                    self.assertEqual(result["Nested"][0]["normal"], "ok")
                    self.assertNotIn(secret, json.dumps(result))

    def test_sensitive_value_nested_structures_replaced_whole(self):
        key = next(iter(redaction.REDACT_KEYS))
        payload = {"outer": {key: {"nested_secret": "abc", "list": ["x", "y"]}}}
        result = redaction.redact_data(payload)
        self.assertEqual(result["outer"][key], REDACTED)


class RedactionRecursionTest(unittest.TestCase):
    def setUp(self):
        self.key = next(iter(redaction.REDACT_KEYS))

    def test_nested_dicts_and_lists(self):
        payload = {
            "bridge": {
                "mode": "shadow",
                "contact": {
                    self.key: "0601020304",
                    "display": "Parent",
                },
                "history": [
                    {"at": "2026-12-25T10:00:00Z", "status": "confirmed"},
                    {"meta": {self.key: "token-xyz"}},
                ],
            },
            "count": 3,
            "flag": False,
            "nothing": None,
        }
        result = redaction.redact_data(payload)
        self.assertEqual(
            result["bridge"]["contact"][self.key],
            REDACTED,
        )
        self.assertEqual(result["bridge"]["contact"]["display"], "Parent")
        self.assertEqual(result["bridge"]["history"][1]["meta"][self.key], REDACTED)
        self.assertEqual(result["bridge"]["history"][0]["status"], "confirmed")
        self.assertEqual(result["count"], 3)
        self.assertIs(result["flag"], False)
        self.assertIsNone(result["nothing"])
        dumped = json.dumps(result)
        self.assertNotIn("0601020304", dumped)
        self.assertNotIn("token-xyz", dumped)

    def test_no_mutation_of_input(self):
        payload = {
            "options": {
                self.key: "0601020304",
                "other": "visible",
            },
            "list": [{self.key: "secret-list"}],
        }
        snapshot = copy.deepcopy(payload)
        result = redaction.redact_data(payload)
        self.assertEqual(payload, snapshot)
        self.assertIsNot(result, payload)
        self.assertIsNot(result["options"], payload["options"])
        self.assertEqual(result["options"][self.key], REDACTED)
        self.assertEqual(result["list"][0][self.key], REDACTED)
        self.assertEqual(payload["options"][self.key], "0601020304")

    def test_non_sensitive_data_unchanged(self):
        payload = {
            "v": 1,
            "mode": "esp",
            "auto_ignite": False,
            "hash": "c32cac64",
            "items": [1, 2, 3],
            "text": "ok",
        }
        result = redaction.redact_data(payload)
        self.assertEqual(result, payload)

    def test_empty_containers_and_scalars(self):
        self.assertEqual(redaction.redact_data({}), {})
        self.assertEqual(redaction.redact_data({"a": [], "b": {}}), {"a": [], "b": {}})
        self.assertEqual(redaction.redact_data("plain"), "plain")
        self.assertIsNone(redaction.redact_data(None))

    def test_realistic_diagnostics_payload_has_no_plain_secret(self):
        diagnostics = {
            "integration_version": "0.1.0",
            "options": {
                self.key: "https://hc-ping.com/secret-uuid",
                "notify_target": "mobile_app_parent",
            },
            "journal": [
                {"event": "bridge_lost", "at": "2026-12-25T10:00:00Z"},
                {"event": "bridge_back", "at": "2026-12-25T10:01:00Z"},
            ],
            "counters": {"publishes": 0, "refused": 4},
        }
        result = redaction.redact_data(diagnostics)
        dumped = json.dumps(result, sort_keys=True)
        self.assertNotIn("secret-uuid", dumped)
        self.assertIn(REDACTED, dumped)
        self.assertEqual(result["counters"], {"publishes": 0, "refused": 4})
        self.assertEqual(result["options"]["notify_target"], "mobile_app_parent")


class PureRedactionNoHaTest(unittest.TestCase):
    def test_no_homeassistant_import(self):
        source = (PACKAGE_DIR / "redaction.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotEqual(node.module.split(".")[0], "homeassistant")


if __name__ == "__main__":
    unittest.main()
