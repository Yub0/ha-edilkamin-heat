"""Tests unitaires purs de repairs.py (décisions, idempotence, aucun secret, 0 réseau)."""
from __future__ import annotations

import ast
import asyncio
import json
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

repairs = load_pure("repairs")
const = load_pure("const")

EXPECTED_ISSUES = {
    "firmware_below_min",
    "contract_incompatible",
    "clock_invalid_persistent",
    "setup_error",
    "discovery_conflict",
    "auto_ignite_u1_unresolved",
}


def _all_issues_snapshot():
    return {
        "firmware_version": "2025.01-legacy",
        "contract_compatible": False,
        "planner_state": "suspended:time_stale",
        "time_valid": "OFF",
        "setup_error": "load_failed",
        "discovery_conflict": True,
        "auto_ignite_last_refusal_reason": "rejected:u1_unresolved",
        "auto_ignite_u1_unresolved": True,
    }


class FirmwareDecisionTest(unittest.TestCase):
    def test_issue_keys_exact_6(self):
        self.assertEqual(set(repairs.ISSUE_KEYS), EXPECTED_ISSUES)
        self.assertEqual(len(repairs.ISSUE_KEYS), 6)

    def test_firmware_below_minimum_detection(self):
        minimum = const.MIN_FIRMWARE_VERSION
        self.assertEqual(minimum, "2026.12.26-schedRC1f")
        cases = [
            ("2026.12.25-schedRC1f", True),
            ("2026.12.26-schedRC1", True),
            ("2026.12.26-schedRC1e", True),
            ("2025.01-legacy", True),
            (minimum, False),
            ("v" + minimum, False),
            ("2026.12.26-schedRC1g", False),
            ("2026.12.27-schedRC1f", False),
            ("", False),
            (None, False),
            (123, False),
        ]
        for firmware, expected in cases:
            with self.subTest(firmware=firmware):
                self.assertEqual(
                    repairs.is_firmware_below_min(firmware, minimum), expected
                )


class PureDecisionsTest(unittest.TestCase):
    def test_empty_snapshot_no_issue(self):
        self.assertEqual(repairs.compute_repair_decisions("322707E4", {}), [])
        self.assertEqual(
            repairs.compute_repair_decisions("322707E4", None), []  # type: ignore[arg-type]
        )

    def test_contract_incompatible(self):
        for snapshot in (
            {"contract_compatible": False},
            {"compatible": False},
            {"contract_incompatible": True},
        ):
            with self.subTest(snapshot=snapshot):
                self.assertTrue(repairs.is_contract_incompatible(snapshot))
                keys = [
                    i.key
                    for i in repairs.compute_repair_decisions("322707E4", snapshot)
                ]
                self.assertEqual(keys, ["contract_incompatible"])
        self.assertFalse(repairs.is_contract_incompatible({}))
        self.assertFalse(repairs.is_contract_incompatible({"contract_compatible": True}))

    def test_clock_invalid_persistent(self):
        self.assertTrue(
            repairs.is_clock_invalid_persistent({"clock_invalid_persistent": True})
        )
        self.assertTrue(
            repairs.is_clock_invalid_persistent({"time_invalid_persistent": True})
        )
        self.assertTrue(
            repairs.is_clock_invalid_persistent(
                {"time_invalid_since_s": repairs.PERSISTENT_CLOCK_DELAY_S}
            )
        )
        self.assertFalse(
            repairs.is_clock_invalid_persistent(
                {"time_invalid_since_s": repairs.PERSISTENT_CLOCK_DELAY_S - 1}
            )
        )
        self.assertTrue(
            repairs.is_clock_invalid_persistent({"planner_state": "suspended:time_stale"})
        )
        self.assertFalse(repairs.is_clock_invalid_persistent({"time_valid": False}))
        keys = [
            i.key
            for i in repairs.compute_repair_decisions(
                "322707E4", {"planner_state": "suspended:time_stale"}
            )
        ]
        self.assertEqual(keys, ["clock_invalid_persistent"])

    def test_setup_error_detection(self):
        for snapshot in (
            {"setup_error": "boom"},
            {"setup_error": True},
            {"runtime_error": True},
            {"setup_failed": True},
        ):
            with self.subTest(snapshot=snapshot):
                self.assertTrue(repairs.has_setup_error(snapshot))
        self.assertFalse(repairs.has_setup_error({}))
        self.assertFalse(repairs.has_setup_error({"setup_error": "  "}))
        keys = [
            i.key
            for i in repairs.compute_repair_decisions("322707E4", {"setup_error": "boom"})
        ]
        self.assertEqual(keys, ["setup_error"])

    def test_discovery_conflict_detection(self):
        for snapshot in (
            {"discovery_conflict": True},
            {"legacy_discovery_conflict": True},
            {"discovery_conflict_count": 1},
        ):
            with self.subTest(snapshot=snapshot):
                self.assertTrue(repairs.has_discovery_conflict(snapshot))
        self.assertFalse(repairs.has_discovery_conflict({}))
        self.assertFalse(repairs.has_discovery_conflict({"discovery_conflict_count": 0}))
        keys = [
            i.key
            for i in repairs.compute_repair_decisions(
                "322707E4", {"discovery_conflict": True}
            )
        ]
        self.assertEqual(keys, ["discovery_conflict"])

    def test_all_five_issues_exact_and_namespaced(self):
        decisions = repairs.compute_repair_decisions(
            "A1B2C3D4", _all_issues_snapshot()
        )
        self.assertEqual({i.key for i in decisions}, EXPECTED_ISSUES)
        self.assertEqual(len(decisions), 6)
        issue_ids = [i.issue_id for i in decisions]
        self.assertEqual(len(issue_ids), len(set(issue_ids)))
        self.assertEqual(
            set(issue_ids),
            set(repairs.known_issue_ids("A1B2C3D4")),
        )
        for issue in decisions:
            with self.subTest(key=issue.key):
                self.assertIn("A1B2C3D4", issue.issue_id)
                self.assertTrue(issue.issue_id.startswith("edilkamin_heat_A1B2C3D4_"))
                self.assertEqual(issue.translation_key, issue.key)
                self.assertIn(issue.severity, ("info", "warning", "error"))
                self.assertIs(issue.is_fixable, False)
        severities = {i.key: i.severity for i in decisions}
        self.assertEqual(severities["discovery_conflict"], "info")
        self.assertEqual(severities["contract_incompatible"], "error")
        self.assertEqual(severities["setup_error"], "error")
        self.assertEqual(severities["firmware_below_min"], "warning")
        self.assertEqual(severities["clock_invalid_persistent"], "warning")
        self.assertEqual(severities["auto_ignite_u1_unresolved"], "info")

    def test_decisions_deterministic_json_serializable_no_secret(self):
        snapshot = dict(_all_issues_snapshot())
        snapshot.update(
            {
                "contact_phone": "0601020304",
                "contact_name": "Maman Test",
                "deadman_url": "https://hc-ping.com/SECRET-UUID",
                "deadman_interval": 300,
                "token": "tok_secret",
                "notify_service": "notify.mobile_app_secret",
                "password": "s3cr3t",
            }
        )
        first = [i.to_dict() for i in repairs.compute_repair_decisions("322707E4", snapshot)]
        second = [i.to_dict() for i in repairs.compute_repair_decisions("322707E4", snapshot)]
        self.assertEqual(first, second)
        dumped = json.dumps(first, sort_keys=True)
        for secret in (
            "0601020304",
            "Maman Test",
            "https://hc-ping.com/SECRET-UUID",
            "tok_secret",
            "notify.mobile_app_secret",
            "s3cr3t",
        ):
            self.assertNotIn(secret, dumped)
        self.assertNotIn("deadman_url", dumped)
        self.assertNotIn("deadman_interval", dumped)

    def test_issue_id_stable_per_bridge(self):
        self.assertEqual(
            repairs.issue_id_for("322707E4", "setup_error"),
            "edilkamin_heat_322707E4_setup_error",
        )
        self.assertNotEqual(
            repairs.issue_id_for("AAAAAAAA", "setup_error"),
            repairs.issue_id_for("BBBBBBBB", "setup_error"),
        )

    def test_setup_error_placeholder_sanitized_no_secret(self):
        secret_cases = [
            "failed calling https://hc-ping.com/SECRET-UUID",
            "auth token=SECRET-TOKEN failed",
            "password=Sup3rSecret",
            "Bearer abc.def.ghi",
        ]
        for error in secret_cases:
            with self.subTest(error=error):
                decisions = repairs.compute_repair_decisions(
                    "322707E4", {"setup_error": error}
                )
                self.assertEqual(len(decisions), 1)
                payload = decisions[0].to_dict()
                dumped = json.dumps(payload)
                self.assertEqual(payload["placeholders"]["error"], "runtime_error")
                for secret in (
                    "https://hc-ping.com/SECRET-UUID",
                    "SECRET-TOKEN",
                    "Sup3rSecret",
                    "abc.def.ghi",
                ):
                    self.assertNotIn(secret, dumped)
        long_error = "E" * 300
        decisions = repairs.compute_repair_decisions(
            "322707E4", {"setup_error": long_error}
        )
        placeholder = decisions[0].placeholders["error"]
        self.assertLessEqual(len(placeholder), 123)
        self.assertTrue(placeholder.endswith("..."))
        self.assertNotIn(long_error, json.dumps(decisions[0].to_dict()))


class FakeIssueSeverity:
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class FakeIssueRegistry:
    def __init__(self):
        self.active = {}
        self.created_calls = []
        self.deleted_calls = []

    def async_create_issue(self, hass, domain, issue_id, **kwargs):
        self.created_calls.append((domain, issue_id, dict(kwargs)))
        self.active[issue_id] = kwargs

    def async_delete_issue(self, hass, domain, issue_id):
        self.deleted_calls.append((domain, issue_id))
        self.active.pop(issue_id, None)


class AsyncSyncIdempotenceTest(unittest.TestCase):
    def _run_sync(self, registry, snapshot, bridge_id="322707E4"):
        original_importlib = repairs.importlib
        fake_module = types.SimpleNamespace(
            async_create_issue=registry.async_create_issue,
            async_delete_issue=registry.async_delete_issue,
            IssueSeverity=FakeIssueSeverity,
        )

        def _import_module(name):
            if name == "homeassistant.helpers.issue_registry":
                return fake_module
            if name == "homeassistant":
                raise ImportError("homeassistant absent")
            return original_importlib.import_module(name)

        repairs.importlib = types.SimpleNamespace(import_module=_import_module)
        try:
            hass = types.SimpleNamespace()
            entry = types.SimpleNamespace(
                entry_id="entry-1",
                data={"bridge_id": bridge_id},
                runtime_data=None,
            )
            return asyncio.run(
                repairs.async_sync_repairs(hass, entry, snapshot, bridge_id)
            )
        finally:
            repairs.importlib = original_importlib

    def test_create_desired_and_delete_stale_idempotent(self):
        registry = FakeIssueRegistry()
        snapshot = _all_issues_snapshot()
        result = self._run_sync(registry, snapshot)
        self.assertEqual(len(result), 6)
        self.assertEqual(set(registry.active), set(repairs.known_issue_ids("322707E4")))
        self.assertEqual(registry.deleted_calls, [])
        created_first = len(registry.created_calls)
        # Deuxième passage identique: mêmes créations idempotentes, aucune suppression.
        self._run_sync(registry, snapshot)
        self.assertEqual(len(registry.created_calls), created_first + 6)
        self.assertEqual(registry.deleted_calls, [])
        self.assertEqual(set(registry.active), set(repairs.known_issue_ids("322707E4")))

    def test_resolution_deletes_only_stale_issue_ids(self):
        registry = FakeIssueRegistry()
        self._run_sync(registry, _all_issues_snapshot())
        registry.created_calls.clear()
        # Seule l'erreur setup persiste; les 4 autres doivent être supprimées.
        result = self._run_sync(registry, {"setup_error": "still_failing"})
        self.assertEqual([i.key for i in result], ["setup_error"])
        self.assertEqual(
            set(registry.active),
            {"edilkamin_heat_322707E4_setup_error"},
        )
        deleted_ids = {issue_id for _, issue_id in registry.deleted_calls}
        self.assertEqual(len(deleted_ids), 5)
        self.assertNotIn("edilkamin_heat_322707E4_setup_error", deleted_ids)

    def test_no_registry_module_returns_decisions_without_raising(self):
        original_importlib = repairs.importlib
        repairs.importlib = types.SimpleNamespace(
            import_module=lambda name: (_ for _ in ()).throw(ImportError(name))
        )
        try:
            hass = types.SimpleNamespace()
            entry = types.SimpleNamespace(
                entry_id="entry-1",
                data={"bridge_id": "322707E4"},
                runtime_data=None,
            )
            result = asyncio.run(
                repairs.async_sync_repairs(
                    hass, entry, {"setup_error": "boom"}, "322707E4"
                )
            )
            self.assertEqual([i.key for i in result], ["setup_error"])
        finally:
            repairs.importlib = original_importlib

    def test_delete_bridge_issues_removes_namespaced_ids_only(self):
        registry = FakeIssueRegistry()
        original_importlib = repairs.importlib
        fake_module = types.SimpleNamespace(
            async_create_issue=registry.async_create_issue,
            async_delete_issue=registry.async_delete_issue,
            IssueSeverity=FakeIssueSeverity,
        )
        repairs.importlib = types.SimpleNamespace(
            import_module=lambda name: fake_module
            if name == "homeassistant.helpers.issue_registry"
            else original_importlib.import_module(name)
        )
        try:
            hass = types.SimpleNamespace()
            for issue_id in repairs.known_issue_ids("AAAAAAAA"):
                registry.active[issue_id] = {}
            registry.active["edilkamin_heat_BBBBBBBB_setup_error"] = {}
            asyncio.run(repairs.async_delete_bridge_issues(hass, "AAAAAAAA"))
            self.assertEqual(
                set(registry.active),
                {"edilkamin_heat_BBBBBBBB_setup_error"},
            )
            # Deuxième passage idempotent (suppressions répétées sans erreur).
            asyncio.run(repairs.async_delete_bridge_issues(hass, "AAAAAAAA"))
            self.assertEqual(
                set(registry.active),
                {"edilkamin_heat_BBBBBBBB_setup_error"},
            )
        finally:
            repairs.importlib = original_importlib

    def test_registry_payloads_contain_no_secrets(self):
        registry = FakeIssueRegistry()
        snapshot = dict(_all_issues_snapshot())
        snapshot.update(
            {
                "contact_phone": "0601020304",
                "deadman_url": "https://hc-ping.com/SECRET-UUID",
                "token": "tok_secret",
                "notify_service": "notify.mobile_app_secret",
            }
        )
        self._run_sync(registry, snapshot)
        dumped = repr(registry.created_calls)
        for secret in (
            "0601020304",
            "https://hc-ping.com/SECRET-UUID",
            "tok_secret",
            "notify.mobile_app_secret",
        ):
            self.assertNotIn(secret, dumped)
        # Aucun URL/réseau dans les kwargs (placeholders = firmware/error/kwargs).
        for _, _, kwargs in registry.created_calls:
            self.assertNotIn("data", kwargs)
            self.assertNotIn("url", kwargs)


class PureRepairsNoHaTest(unittest.TestCase):
    def test_no_top_level_homeassistant_import(self):
        source = (PACKAGE_DIR / "repairs.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotEqual(node.module.split(".")[0], "homeassistant")

    def test_no_network_client_or_http(self):
        source = (PACKAGE_DIR / "repairs.py").read_text(encoding="utf-8")
        for needle in ("aiohttp", "requests", "urllib", "httpx", "http_get"):
            self.assertNotIn(needle, source)


if __name__ == "__main__":
    unittest.main()
