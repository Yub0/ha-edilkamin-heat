"""Scans statiques M5 : verrou auto_ignite, kill-switch, 0 publish, docs/version, UI/translations."""
from __future__ import annotations

import ast
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

INTEGRATION_ROOT = PACKAGE_DIR.parents[1]
FRONTEND_DIR = PACKAGE_DIR / "frontend"
ADMIN_JS = FRONTEND_DIR / "edilkamin-admin-panel.js"
PARENT_JS = FRONTEND_DIR / "edilkamin-parent-panel.js"
ui = load_pure("ui_strings")
const = load_pure("const")
gates_mod = load_pure("gates")
flags_mod = load_pure("flags")
protocol = load_pure("protocol")


def _strip_comments(source: str) -> str:
    source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    source = re.sub(r"(?m)^\s*//.*$", "", source)
    return source


def _strip_embedded_strings(source: str) -> str:
    return re.sub(
        r"const EDILKAMIN_STRINGS = \{.*?\n\};", "", source, flags=re.S
    )


def _extract_embedded_strings(source: str):
    match = re.search(r"const EDILKAMIN_STRINGS = (\{.*?\n\});", source, re.S)
    assert match is not None, "EDILKAMIN_STRINGS absent"
    return json.loads(match.group(1))


def _py_files():
    return sorted(PACKAGE_DIR.rglob("*.py"))


def _text_files():
    return sorted(
        p
        for p in PACKAGE_DIR.rglob("*")
        if p.is_file() and p.suffix in {".py", ".json", ".yaml", ".yml", ".js"}
    )


class M5VersionAndDocsTest(unittest.TestCase):
    def test_version_0_5_1_phase_m5_locked_offline(self):
        self.assertEqual(const.INTEGRATION_VERSION, "0.5.2")
        self.assertEqual(const.INTEGRATION_PHASE, "M5-locked-offline")
        manifest = json.loads((PACKAGE_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "0.5.2")
        self.assertEqual(manifest["domain"], "edilkamin_heat")
        self.assertEqual(manifest["dependencies"], ["mqtt", "http"])
        pyproject = (INTEGRATION_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('version = "0.5.2"', pyproject)

    def test_changelog_section_0_5_0_and_m5_docs(self):
        changelog = (INTEGRATION_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## [0.5.0] - 2026-12-26", changelog)
        low = changelog.lower()
        for needle in (
            "auto_ignite",
            "kill-switch",
            "rejected:u1_unresolved",
            "rétroactif",
            "0 publish",
            "m5",
        ):
            self.assertIn(needle, low)
        m5_doc = INTEGRATION_ROOT / "docs" / "M5_AUTO_IGNITE.md"
        self.assertTrue(m5_doc.is_file())
        doc = m5_doc.read_text(encoding="utf-8").lower()
        for needle in (
            "g_s3a",
            "g_s3",
            "u1_resolved",
            "auto_ignite_capability",
            "auto_ignite_kill_switch",
            "rejected:u1_unresolved",
            "m5_unlocked_gates",
            "0 publish",
            "rétroactif",
            "1/jour",
            "spypublisher",
        ):
            self.assertIn(needle, doc)
        self.assertIn("## [0.5.1]", changelog)
        readme = (INTEGRATION_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("docs/M5_AUTO_IGNITE.md", readme)
        self.assertIn("M5-locked-offline", readme)
        self.assertIn("0.5.2", readme + changelog)
        self.assertIn("0.5.0", changelog)


class M5LiveLockStaticTest(unittest.TestCase):
    def test_live_gates_and_flags_locked_no_unlock_in_production(self):
        locked = gates_mod.locked_gates()
        self.assertFalse(locked.auto_ignite_gates_ready())
        self.assertIs(locked.u1_resolved, False)
        self.assertFalse(gates_mod.auto_ignite_gates_ready())
        live_flags = flags_mod.from_options(
            {
                "observe": False,
                "auto_ignite": True,
                "auto_ignite_kill_switch": False,
                "admin_planning": True,
                "parent_actions": True,
                "safe_reset_admin": True,
            },
            gates=locked,
        )
        self.assertIs(live_flags.observe, True)
        self.assertIs(live_flags.auto_ignite, False)
        self.assertIs(live_flags.auto_ignite_kill_switch, False)
        # Production code never uses the test-only unlock helpers.
        for path in _py_files():
            if path.name == "gates.py":
                continue
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertNotIn("m5_unlocked_gates", text)
                self.assertNotIn("m4_unlocked_gates", text)
                self.assertNotIn("m3_unlocked_gates", text)
                self.assertNotIn("gate_status_from_mapping", text)
        init_source = (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("gates = locked_gates()", init_source)
        self.assertIn("publisher=_m0_publish_disabled", init_source)
        self.assertIn("raise RuntimeError", init_source)
        self.assertNotIn("m5_unlocked_gates", init_source)
        self.assertIn("flags.auto_ignite = False", init_source)

    def test_no_m5_auto_ignite_true_literal_in_production_python(self):
        for path in _py_files():
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Dict):
                    for key, value in zip(node.keys, node.values):
                        if (
                            isinstance(key, ast.Constant)
                            and key.value == "auto_ignite"
                            and isinstance(value, ast.Constant)
                            and value.value is True
                        ):
                            self.fail(f"{path.name}: dict auto_ignite=True")
                if isinstance(node, ast.keyword):
                    if (
                        node.arg == "auto_ignite"
                        and isinstance(node.value, ast.Constant)
                        and node.value.value is True
                    ):
                        self.fail(f"{path.name}: keyword auto_ignite=True")

    def test_zero_publish_network_and_frozen_18_topics_preserved(self):
        self.assertEqual(len(protocol.STATE_SUFFIXES), 18)
        self.assertEqual(
            set(protocol.COMMAND_SUFFIXES),
            {"schedule/set", "override/set", "authority/set", "time/set"},
        )
        for path in _text_files():
            text = path.read_text(encoding="utf-8", errors="ignore")
            for pattern in (
                r"async_publish",
                r"mqtt\.(?:async_)?publish",
                r"\bpaho\b",
                r"\baiomqtt\b",
                r"\bgmqtt\b",
                r"\bmosquitto\b",
                r"\baiohttp\b",
                r"\brequests\b",
                r"\burllib\b",
                r"\bhttpx\b",
                r"\bwebsocket",
                r"\bsocket\b",
            ):
                with self.subTest(file=path.name, pattern=pattern):
                    self.assertIsNone(re.search(pattern, text))
        for path in _py_files():
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    if node.module == "homeassistant.components.mqtt":
                        self.assertEqual(
                            {alias.name for alias in node.names}, {"async_subscribe"}
                        )
        coordinator = (PACKAGE_DIR / "coordinator.py").read_text(encoding="utf-8")
        self.assertNotIn("mqtt.async_publish", coordinator)
        self.assertIn("STATE_SUFFIXES", coordinator)
        # No new MQTT topic subscription for M5: topic map still built from
        # the frozen STATE_SUFFIXES (18 entries).
        self.assertIn("for suffix in STATE_SUFFIXES", coordinator)

    def test_no_new_write_platform_or_climate(self):
        for filename in (
            "climate.py",
            "button.py",
            "number.py",
            "time.py",
            "select.py",
            "fan.py",
            "water_heater.py",
        ):
            self.assertFalse((PACKAGE_DIR / filename).exists())
        for path in _text_files():
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            with self.subTest(file=path.name):
                self.assertNotIn("climate", text)


class M5ServicesTranslationsUiTest(unittest.TestCase):
    def test_service_allowlist_unchanged_and_documented(self):
        self.assertEqual(len(const.ALL_SERVICES), 23)
        yaml_text = (PACKAGE_DIR / "services.yaml").read_text(encoding="utf-8")
        keys = set(re.findall(r"(?m)^([a-z_]+):\s*$", yaml_text))
        self.assertEqual(keys, set(const.ALL_SERVICES))
        auto_block = re.search(
            r"(?ms)^set_auto_ignite:\s*$.*?(?=^[a-z_]+:\s*$|\Z)", yaml_text
        ).group(0)
        low = auto_block.lower()
        for needle in (
            "m5",
            "confirmed",
            "rejected:u1_unresolved",
            "kill-switch",
            "retroactive",
            "1/day",
            "no retry",
            "0 publish",
        ):
            self.assertIn(needle, low)
        flags_block = re.search(
            r"(?ms)^set_capability_flags:\s*$.*?(?=^[a-z_]+:\s*$|\Z)", yaml_text
        ).group(0)
        self.assertIn("auto_ignite_kill_switch", flags_block)
        self.assertIn("kill-switch", flags_block.lower())
        self.assertIn("auto_ignite_locked", flags_block)

    def test_translations_fr_en_parity_and_m5_fields(self):
        fr = json.loads((PACKAGE_DIR / "translations" / "fr.json").read_text(encoding="utf-8"))
        en = json.loads((PACKAGE_DIR / "translations" / "en.json").read_text(encoding="utf-8"))

        def keys(node, prefix=""):
            out = []
            if isinstance(node, dict):
                for key, value in node.items():
                    out += keys(value, prefix + "." + key if prefix else key)
            else:
                out.append(prefix)
            return out

        self.assertEqual(set(keys(fr)), set(keys(en)))
        for lang, data in (("fr", fr), ("en", en)):
            services = data["services"]
            self.assertEqual(len(services), 23, lang)
            self.assertIn("auto_ignite_kill_switch", services["set_capability_flags"]["fields"])
            desc = services["set_auto_ignite"]["description"].lower()
            for token in ("rejected:u1_unresolved", "kill-switch", "retry", "m5"):
                self.assertIn(token, desc, (lang, token))
            self.assertIn("auto_ignite_kill_switch", data["options"]["step"]["init"]["data"])

    def test_ui_strings_new_keys_fr_en_and_no_parent_regression(self):
        self.assertEqual(ui.parity_violations(), [])
        self.assertEqual(ui.parent_text_violations(), [])
        for lang in ("fr", "en"):
            strings = ui.PANEL_STRINGS[lang]
            for key in (
                "admin.security.auto_ignite",
                "admin.security.auto_ignite_locked",
                "admin.security.auto_ignite_reason",
                "admin.security.auto_ignite_capability",
                "admin.security.auto_ignite_u1",
                "admin.security.auto_ignite_kill_switch",
                "admin.security.auto_ignite_kill_switch_active",
                "admin.security.auto_ignite_kill_switch_inactive",
                "admin.security.auto_ignite_no_retroactive",
                "admin.security.auto_ignite_m5_note",
                "admin.security.lock_auto_ignite",
                "admin.action.auto_ignite_locked",
            ):
                with self.subTest(lang=lang, key=key):
                    self.assertIn(key, strings)
                    self.assertTrue(strings[key].strip())

    def test_admin_panel_locked_display_only_no_active_control_no_network(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        code = _strip_comments(source)
        body = _strip_embedded_strings(code)
        self.assertNotIn("set_auto_ignite", body)
        self.assertNotRegex(body, r"auto_ignite[\"']?\s*:\s*true\b")
        self.assertNotRegex(body, r"name=[\"']auto_ignite[\"']")
        self.assertNotRegex(body, r"id=[\"']auto_ignite[\"']")
        self.assertNotRegex(body, r"data-prepare=[\"']auto_ignite[\"']")
        self.assertNotRegex(body, r"<(?:ha-switch|input|select)[^>]*auto_ignite")
        for key in (
            "admin.security.auto_ignite_capability",
            "admin.security.auto_ignite_u1",
            "admin.security.auto_ignite_kill_switch",
            "admin.security.auto_ignite_no_retroactive",
            "admin.security.auto_ignite_m5_note",
            "admin.security.lock_auto_ignite",
        ):
            with self.subTest(key=key):
                self.assertIn(key, source)
        # The embedded strings remain an exact copy of ui_strings admin keys.
        data = _extract_embedded_strings(source)
        for lang in ("fr", "en"):
            expected = {
                k: v
                for k, v in ui.PANEL_STRINGS[lang].items()
                if k.startswith("admin.")
            }
            self.assertEqual(data[lang], expected)
        # Allowlist unchanged, no kill-switch JS call / no set_capability_flags.
        allow = re.search(
            r"const ADMIN_PANEL_SERVICES = \[(.*?)\];", body, re.S
        ).group(1)
        services = set(re.findall(r"[\"']([a-z_]+)[\"']", allow))
        self.assertNotIn("set_auto_ignite", services)
        self.assertNotIn("set_capability_flags", services)
        self.assertEqual(len(services), 9)
        for forbidden in (
            r"\bcallWS\b",
            r"\bfetch\s*\(",
            r"https?://",
            r"\bimport\s*\(",
            r"\brequire\s*\(",
        ):
            self.assertIsNone(re.search(forbidden, body, re.I))
        self.assertIn("escapeHtml", body)
        self.assertIn("_autoIgniteView", body)
        # 6 listeners (dont expanded-changed) et aucun contrôle auto_ignite.
        listeners = re.findall(r"addEventListener\(([^,]*),", source)
        self.assertEqual(len(listeners), 6, listeners)
        self.assertIn('"expanded-changed"', listeners)
        self.assertEqual(
            sorted(listeners),
            sorted(
                [
                    '"value-changed"',
                    '"click"',
                    '"click"',
                    '"click"',
                    '"closed"',
                    '"expanded-changed"',
                ]
            ),
        )


class M5DiagnosticsSensorStaticTest(unittest.TestCase):
    def test_diagnostics_and_entities_expose_read_only_lock_kill_switch_counter(self):
        diagnostics = (PACKAGE_DIR / "diagnostics.py").read_text(encoding="utf-8")
        sensor = (PACKAGE_DIR / "sensor.py").read_text(encoding="utf-8")
        for token in (
            "auto_ignite",
            "kill_switch_active",
            "firmware_capability",
            "u1_resolved",
            "ignition_count_today",
            "max_ignitions_per_day",
            "retroactive_ignition",
            "immediate_ignition_on_enable",
            "read_only",
        ):
            with self.subTest(file="diagnostics.py", token=token):
                self.assertIn(token, diagnostics)
        for token in (
            "AutoIgniteSensor",
            "auto_ignite_diagnostic_view",
            "lock_reason",
            "kill_switch_active",
            "firmware_capability",
            "u1_resolved",
            "retroactive_ignition",
            "immediate_ignition_on_enable",
            "max_ignitions_per_day",
            "MAX_IGNITIONS_PER_DAY",
            "read_only",
        ):
            with self.subTest(file="sensor.py", token=token):
                self.assertIn(token, sensor)
        self.assertIn("async_redact_data", diagnostics)
        self.assertIn("MAX_DIAGNOSTICS_BYTES", diagnostics)
        self.assertIn("redact_data", diagnostics)
        # No new entity platform or write entity for auto_ignite/kill-switch.
        self.assertNotIn("Platform.SWITCH, Platform.BUTTON", (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8"))
        self.assertNotIn("async_turn_on", sensor)
        self.assertNotIn("async_turn_off", sensor)


if __name__ == "__main__":
    unittest.main()
