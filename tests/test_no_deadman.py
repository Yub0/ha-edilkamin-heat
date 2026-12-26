"""Tests d'absence du dead-man (déscopé M1-M2) : aucun module, aucune option, aucun réseau."""
from __future__ import annotations

import ast
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

flags = load_pure("flags")
const = load_pure("const")
gates = load_pure("gates")

SOURCE_SUFFIXES = {".py", ".json", ".yaml", ".yml", ".js"}
FORBIDDEN_NETWORK_IMPORTS = {
    "aiohttp",
    "requests",
    "urllib",
    "urllib3",
    "httpx",
    "websockets",
    "socket",
    "paho",
    "aiomqtt",
    "gmqtt",
    "mosquitto",
}


def _package_files():
    return sorted(p for p in PACKAGE_DIR.rglob("*") if p.is_file())


class NoDeadmanModuleTest(unittest.TestCase):
    def test_deadman_module_does_not_exist(self):
        self.assertFalse((PACKAGE_DIR / "deadman.py").exists())
        self.assertFalse((PACKAGE_DIR / "dead_man.py").exists())
        self.assertFalse(
            [p for p in _package_files() if "deadman" in p.name.lower()]
        )

    def test_no_deadman_class_or_function(self):
        for path in PACKAGE_DIR.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    with self.subTest(file=path.name, name=node.name):
                        self.assertNotIn("deadman", node.name.lower())
                        self.assertNotIn("dead_man", node.name.lower())


class NoDeadmanOptionsTest(unittest.TestCase):
    def test_const_has_no_deadman_url_or_interval_option(self):
        assert const is not None
        for name in dir(const):
            if name.startswith("CONF_"):
                with self.subTest(const=name):
                    upper = name.upper()
                    self.assertNotIn("DEADMAN", upper)
                    self.assertNotIn("DEAD_MAN", upper)
                    self.assertNotIn("URL", upper)
                    self.assertNotIn("PING", upper)
                    self.assertNotIn("INTERVAL", upper)

    def test_no_deadman_url_or_interval_key_in_code_except_redaction(self):
        pattern = re.compile(
            r"deadman_url|deadman_interval|dead_man_url|deadmanUrl|deadmanInterval|deadman_endpoint",
            re.I,
        )
        offenders = []
        for path in _package_files():
            if path.suffix not in SOURCE_SUFFIXES:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            if pattern.search(text):
                offenders.append(path.name)
        # Seule la liste de caviardage de redaction.py peut mentionner ces clés.
        self.assertTrue(set(offenders) <= {"redaction.py"}, offenders)

    def test_config_flow_and_services_do_not_offer_deadman_url(self):
        for name in ("config_flow.py", "services.yaml", "translations/fr.json", "translations/en.json"):
            path = PACKAGE_DIR / name
            text = path.read_text(encoding="utf-8").lower()
            for needle in ("deadman_url", "deadman_interval", "ping_url", "healthcheck", "http_get"):
                with self.subTest(file=name, needle=needle):
                    self.assertNotIn(needle, text)

    def test_no_network_client_import_or_http_get(self):
        for path in PACKAGE_DIR.rglob("*.py"):
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root = alias.name.split(".")[0]
                        with self.subTest(file=path.name, module=root):
                            self.assertNotIn(root, FORBIDDEN_NETWORK_IMPORTS)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    root = node.module.split(".")[0]
                    with self.subTest(file=path.name, module=root):
                        self.assertNotIn(root, FORBIDDEN_NETWORK_IMPORTS)
            for needle in ("aiohttp", "http_get", "ping_url", "healthchecks.io", "hc-ping"):
                with self.subTest(file=path.name, needle=needle):
                    # redaction.py documente/caviarde les clés, sans requête.
                    if path.name == "redaction.py" and needle == "ping_url":
                        continue
                    self.assertNotIn(needle, source.lower())

    def test_no_deadman_entity_or_option_in_translations_entity_section(self):
        import json

        for lang in ("fr", "en"):
            data = json.loads(
                (PACKAGE_DIR / "translations" / "{lang}.json".format(lang=lang)).read_text(
                    encoding="utf-8"
                )
            )
            entity_text = json.dumps(data.get("entity", {}), ensure_ascii=False).lower()
            self.assertNotIn("deadman", entity_text)
            self.assertNotIn("dead-man", entity_text)
            # Option flag documentée comme hors périmètre, sans URL.
            options_text = json.dumps(data.get("options", {}), ensure_ascii=False)
            self.assertIn("Dead-man", options_text)
            self.assertNotIn("http", options_text.lower())


class DeadmanFlagDeferredTest(unittest.TestCase):
    def test_deadman_default_false_and_forced_false(self):
        self.assertIs(flags.CapabilityFlags().deadman, False)
        self.assertIs(flags.default_flags().deadman, False)
        parsed = flags.from_options({"deadman": True, "alerts": True})
        self.assertIs(parsed.deadman, False)
        self.assertIs(parsed.alerts, True)

    def test_deadman_true_refused_explicit_token(self):
        self.assertEqual(
            flags.validate_flags({"deadman": True}),
            "capability_deferred_deadman",
        )

    def test_deadman_true_refused_even_with_simulated_m3_gates(self):
        self.assertEqual(
            flags.validate_flags(
                {"deadman": True}, gates=gates.m3_unlocked_gates()
            ),
            "capability_deferred_deadman",
        )
        parsed = flags.from_options(
            {"deadman": True}, gates=gates.m3_unlocked_gates()
        )
        self.assertIs(parsed.deadman, False)

    def test_services_yaml_documents_deadman_refused(self):
        yaml_text = (PACKAGE_DIR / "services.yaml").read_text(encoding="utf-8")
        block = yaml_text.split("acknowledge_alert:", 1)[0].lower()
        self.assertIn("deadman", block)
        self.assertIn("capability_deferred_deadman", block)
        self.assertIn("auto_ignite_locked", block)

    def test_deadman_is_deferred_capability(self):
        self.assertIn("deadman", flags.DEFERRED_CAPABILITIES)
        self.assertNotIn("deadman", flags.OBSERVATION_CAPABILITIES)
        self.assertNotIn("deadman", flags.ACTIVE_CAPABILITIES)


if __name__ == "__main__":
    unittest.main()
