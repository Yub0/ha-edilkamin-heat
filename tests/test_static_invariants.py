"""Scans statiques d'invariants M1-M2 : 0 publish, 0 écriture, modules purs, journal borné."""
from __future__ import annotations

import ast
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

const = load_pure("const")

PY_FILES = sorted(PACKAGE_DIR.rglob("*.py"))
TEXT_SUFFIXES = {".py", ".json", ".yaml", ".yml", ".js"}
PURE_MODULES = (
    "alerts.py",
    "ui_strings.py",
    "flags.py",
    "gates.py",
    "commands.py",
    "gateway.py",
    "protocol.py",
    "redaction.py",
    "repairs.py",
    "const.py",
)
M3_ALL_SERVICES = {
    "set_capability_flags",
    "acknowledge_alert",
    "stop",
    "boost",
    "cancel_boost",
    "resume",
    "turn_on",
    "adjust",
    "set_profile",
    "set_manual",
    "return_to_program",
    "enable_program",
    "disable_program",
    "safe",
    "reset_alarm",
    "set_authority",
    "sync_time",
    "reload_diagnostics",
    "set_maintenance",
    "set_auto_ignite",
    "publish_schedule",
    # M4 admin locaux 0 publish
    "schedule_save_draft",
    "adopt_schedule",
}
FORBIDDEN_WRITE_PLATFORMS = (
    "climate.py",
    "button.py",
    "number.py",
    "time.py",
    "select.py",
    "fan.py",
    "water_heater.py",
)


def _text_files():
    return sorted(
        p for p in PACKAGE_DIR.rglob("*") if p.is_file() and p.suffix in TEXT_SUFFIXES
    )


class ZeroPublishStaticTest(unittest.TestCase):
    def test_no_publish_text_references_anywhere(self):
        patterns = (
            r"async_publish",
            r"mqtt\.publish",
            r"\bpaho\b",
            r"\baiomqtt\b",
            r"\bgmqtt\b",
            r"\bmosquitto\b",
            r"\.publish\s*\(",
        )
        for path in _text_files():
            text = path.read_text(encoding="utf-8", errors="ignore")
            for pattern in patterns:
                with self.subTest(file=path.relative_to(PACKAGE_DIR), pattern=pattern):
                    self.assertIsNone(re.search(pattern, text), f"{path.name}: {pattern}")

    def test_no_python_publish_import_or_attribute(self):
        for path in PY_FILES:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        with self.subTest(file=path.name, name=alias.name):
                            self.assertNotIn(
                                alias.name.split(".")[0],
                                {"paho", "aiomqtt", "gmqtt", "mosquitto"},
                            )
                elif isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        with self.subTest(file=path.name, name=alias.name):
                            self.assertNotEqual(alias.name, "async_publish")
                elif isinstance(node, ast.Attribute):
                    with self.subTest(file=path.name, attr=node.attr):
                        self.assertNotEqual(node.attr, "async_publish")
                        self.assertNotEqual(node.attr, "publish")
                elif isinstance(node, ast.Call):
                    func = node.func
                    if isinstance(func, ast.Attribute):
                        with self.subTest(file=path.name, call=func.attr):
                            self.assertNotIn(func.attr, {"async_publish", "publish"})
                    if isinstance(func, ast.Name):
                        with self.subTest(file=path.name, call=func.id):
                            self.assertNotIn(func.id, {"async_publish", "publish"})

    def test_publisher_injected_is_disabled_and_never_calls_network(self):
        source = (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("_m0_publish_disabled", source)
        self.assertIn("raise RuntimeError", source)
        self.assertIn("publisher=_m0_publish_disabled", source)
        # Aucun import homeassistant.components.mqtt.async_publish.
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                self.assertNotEqual(node.module, "homeassistant.components.mqtt")
        gateway_tests = load_pure("gateway")
        self.assertTrue(hasattr(gateway_tests, "CommandGateway"))


class NoWritePlatformStaticTest(unittest.TestCase):
    def test_forbidden_write_platform_files_absent(self):
        for filename in FORBIDDEN_WRITE_PLATFORMS:
            with self.subTest(filename=filename):
                self.assertFalse((PACKAGE_DIR / filename).exists())

    def test_platforms_are_read_only_subset(self):
        source = (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        platforms = set(re.findall(r"Platform\.([A-Z_]+)", source))
        self.assertEqual(platforms, {"SENSOR", "BINARY_SENSOR", "SWITCH"})

    def test_no_climate_string_in_package(self):
        for path in _text_files():
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            with self.subTest(file=path.relative_to(PACKAGE_DIR)):
                self.assertNotIn("climate", text)

    def test_services_registered_exact_m3_allowlist(self):
        source = (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        self.assertEqual(source.count("hass.services.async_register("), 2)
        self.assertIn("SERVICE_SET_CAPABILITY_FLAGS", source)
        self.assertIn("SERVICE_ACKNOWLEDGE_ALERT", source)
        self.assertIn("async_register_command_services", source)
        self.assertNotIn("hass.services.async_call(", source)
        command_services = (PACKAGE_DIR / "command_services.py").read_text(
            encoding="utf-8"
        )
        self.assertEqual(command_services.count("hass.services.async_register("), 1)
        # Les services enregistrés couvrent M3 + M4 sans doublon.
        self.assertIn("for service_name in REGISTERED_SERVICES", command_services)
        self.assertIn("M3_SERVICES", command_services)
        self.assertIn("M4_SERVICES", command_services)
        self.assertEqual(set(const.ALL_SERVICES), M3_ALL_SERVICES | {
            "schedule_save_draft",
            "adopt_schedule",
        })
        self.assertEqual(len(const.ALL_SERVICES), 23)
        # services.yaml expose exactement l'allowlist M3+M4 (2 locaux + M3 + 2 M4).
        yaml_text = (PACKAGE_DIR / "services.yaml").read_text(encoding="utf-8")
        top_keys = set(re.findall(r"(?m)^([a-z_]+):\s*$", yaml_text))
        self.assertEqual(
            top_keys,
            M3_ALL_SERVICES | {"schedule_save_draft", "adopt_schedule"},
        )

    def test_no_other_service_registration(self):
        allowed = {"__init__.py", "command_services.py"}
        for path in PY_FILES:
            source = path.read_text(encoding="utf-8")
            if path.name in allowed:
                continue
            with self.subTest(file=path.name):
                self.assertNotIn("services.async_register", source)


class PureModulesNoHaTest(unittest.TestCase):
    def test_pure_modules_have_no_homeassistant_import(self):
        for name in PURE_MODULES:
            path = PACKAGE_DIR / name
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        with self.subTest(module=name, imported=alias.name):
                            self.assertNotEqual(
                                alias.name.split(".")[0], "homeassistant"
                            )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    with self.subTest(module=name, imported=node.module):
                        self.assertNotEqual(node.module.split(".")[0], "homeassistant")

    def test_pure_modules_load_without_homeassistant(self):
        # load_pure n'exécute pas __init__.py et n'importe jamais homeassistant.
        for module in (
            "alerts",
            "ui_strings",
            "flags",
            "gateway",
            "protocol",
            "redaction",
            "repairs",
        ):
            with self.subTest(module=module):
                loaded = load_pure(module)
                self.assertIsNotNone(loaded)

    def test_repairs_homeassistant_import_is_lazy_only(self):
        source = (PACKAGE_DIR / "repairs.py").read_text(encoding="utf-8")
        # Import dynamique dans la glue async uniquement, jamais au chargement.
        self.assertIn('import_module("homeassistant.helpers.issue_registry")', source)
        self.assertNotIn("from homeassistant", source)
        self.assertNotIn("import homeassistant", source)

    def test_no_http_network_imports_in_any_module(self):
        forbidden = {"aiohttp", "requests", "urllib", "httpx", "socket", "websockets"}
        for path in PY_FILES:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        with self.subTest(file=path.name, name=alias.name):
                            self.assertNotIn(alias.name.split(".")[0], forbidden)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    with self.subTest(file=path.name, name=node.module):
                        self.assertNotIn(node.module.split(".")[0], forbidden)


class BoundedJournalStaticTest(unittest.TestCase):
    def test_journal_constants_bounded(self):
        self.assertEqual(const.JOURNAL_MAX_EVENTS, 200)
        self.assertLessEqual(const.DIAGNOSTICS_JOURNAL_LIMIT, const.JOURNAL_MAX_EVENTS)
        self.assertGreater(const.JOURNAL_MAX_EVENTS, 0)

    def test_coordinator_and_gateway_use_bounded_deque(self):
        coordinator = (PACKAGE_DIR / "coordinator.py").read_text(encoding="utf-8")
        gateway = (PACKAGE_DIR / "gateway.py").read_text(encoding="utf-8")
        self.assertIn("deque(maxlen=JOURNAL_MAX_EVENTS)", coordinator)
        self.assertIn("deque(maxlen=JOURNAL_MAX_EVENTS)", gateway)
        self.assertIn("JOURNAL_MAX_EVENTS", coordinator)
        self.assertIn("JOURNAL_MAX_EVENTS", gateway)

    def test_no_unbounded_journal_list_append(self):
        coordinator = (PACKAGE_DIR / "coordinator.py").read_text(encoding="utf-8")
        gateway = (PACKAGE_DIR / "gateway.py").read_text(encoding="utf-8")
        # Les journaux sont des deque bornés; les append passent par eux.
        self.assertIn("self.journal.append(entry)", coordinator)
        self.assertIn("self.journal.append(entry)", gateway)


class TranslationsAndServicesTest(unittest.TestCase):
    def test_translations_json_valid_and_strict_fr_en_parity(self):
        fr = json.loads(
            (PACKAGE_DIR / "translations" / "fr.json").read_text(encoding="utf-8")
        )
        en = json.loads(
            (PACKAGE_DIR / "translations" / "en.json").read_text(encoding="utf-8")
        )

        def _keys(node, prefix=""):
            keys = []
            if isinstance(node, dict):
                for key, value in node.items():
                    keys.extend(
                        _keys(value, prefix + "." + key if prefix else key)
                    )
            else:
                keys.append(prefix)
            return keys

        fr_keys = set(_keys(fr))
        en_keys = set(_keys(en))
        self.assertEqual(fr_keys - en_keys, set())
        self.assertEqual(en_keys - fr_keys, set())
        self.assertFalse((PACKAGE_DIR / "strings.json").exists())

    def test_translations_cover_services_entities_issues(self):
        for lang in ("fr", "en"):
            data = json.loads(
                (PACKAGE_DIR / "translations" / "{lang}.json".format(lang=lang)).read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(
                set(data["services"]),
                M3_ALL_SERVICES | {"schedule_save_draft", "adopt_schedule"},
            )
            self.assertIn("active_alerts", data["entity"]["sensor"])
            self.assertIn("alert_active", data["entity"]["binary_sensor"])
            self.assertIn("alert_p1_active", data["entity"]["binary_sensor"])
            self.assertIn("observation_mode", data["entity"]["switch"])
            repairs = load_pure("repairs")
            self.assertEqual(set(data["issues"]), set(repairs.ISSUE_KEYS))

    def test_manifest_and_hacs_basic_fields(self):
        manifest = json.loads(
            (PACKAGE_DIR / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["domain"], "edilkamin_heat")
        self.assertEqual(manifest["dependencies"], ["mqtt", "http"])
        self.assertIs(manifest["config_flow"], True)
        hacs = json.loads(
            (PACKAGE_DIR.parents[1] / "hacs.json").read_text(encoding="utf-8")
        )
        self.assertEqual(hacs["name"], "Edilkamin Heat")


if __name__ == "__main__":
    unittest.main()
