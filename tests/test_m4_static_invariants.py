"""Scans statiques M4 : 0 réseau/publish, allowlist 23 services, gates live, diagnostics, docs, version."""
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
TEXT_SUFFIXES = {".py", ".json", ".yaml", ".yml", ".js"}
FORBIDDEN_WRITE_PLATFORMS = (
    "climate.py",
    "button.py",
    "number.py",
    "time.py",
    "select.py",
    "fan.py",
    "water_heater.py",
)
NETWORK_ROOTS = {
    "socket",
    "aiohttp",
    "requests",
    "urllib",
    "urllib3",
    "httpx",
    "websockets",
    "paho",
    "aiomqtt",
    "gmqtt",
    "mosquitto",
}
PURE_MODULES = (
    "schedule.py",
    "gates.py",
    "flags.py",
    "gateway.py",
    "commands.py",
    "protocol.py",
    "redaction.py",
    "ui_strings.py",
)
M4_SERVICES = {
    # M1-M2 admin locaux
    "set_capability_flags",
    "acknowledge_alert",
    # Parent M3 (11)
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
    # Admin M3 (8, publish_schedule inclus)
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
ADMIN_SERVICES = {
    "set_capability_flags",
    "acknowledge_alert",
    "safe",
    "reset_alarm",
    "set_authority",
    "sync_time",
    "reload_diagnostics",
    "set_maintenance",
    "set_auto_ignite",
    "publish_schedule",
    "schedule_save_draft",
    "adopt_schedule",
}


def _text_files():
    return sorted(
        p for p in PACKAGE_DIR.rglob("*") if p.is_file() and p.suffix in TEXT_SUFFIXES
    )


def _py_files():
    return sorted(PACKAGE_DIR.rglob("*.py"))


def _package_source():
    return "\n".join(path.read_text(encoding="utf-8") for path in _py_files())


def _service_keys_yaml():
    yaml_text = (PACKAGE_DIR / "services.yaml").read_text(encoding="utf-8")
    return set(re.findall(r"(?m)^([a-z_]+):\s*$", yaml_text))


class ZeroPublishNetworkM4Test(unittest.TestCase):
    def test_no_async_publish_mqtt_publish_or_network_clients_anywhere(self):
        forbidden_words = (
            r"async_publish",
            r"mqtt\.publish",
            r"\bpaho\b",
            r"\baiomqtt\b",
            r"\bgmqtt\b",
            r"\bmosquitto\b",
            r"\baiohttp\b",
            r"\brequests\b",
            r"\burllib\b",
            r"\bhttpx\b",
            r"\bsocket\b",
            r"\bwebsockets\b",
        )
        for path in _text_files():
            text = path.read_text(encoding="utf-8", errors="ignore")
            for pattern in forbidden_words:
                with self.subTest(file=path.relative_to(PACKAGE_DIR), pattern=pattern):
                    self.assertIsNone(
                        re.search(pattern, text),
                        f"{path.relative_to(PACKAGE_DIR)}: {pattern}",
                    )

    def test_no_python_network_import_or_async_publish_symbol(self):
        for path in _py_files():
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root = alias.name.split(".")[0]
                        with self.subTest(file=path.name, name=alias.name):
                            self.assertNotIn(root, NETWORK_ROOTS)
                elif isinstance(node, ast.ImportFrom):
                    root = (node.module or "").split(".")[0]
                    with self.subTest(file=path.name, module=node.module):
                        self.assertNotIn(root, NETWORK_ROOTS)
                    for alias in node.names:
                        with self.subTest(file=path.name, imported=alias.name):
                            self.assertNotEqual(alias.name, "async_publish")
                elif isinstance(node, ast.Attribute):
                    with self.subTest(file=path.name, attr=node.attr):
                        self.assertNotEqual(node.attr, "async_publish")
                elif isinstance(node, ast.Name):
                    with self.subTest(file=path.name, name=node.id):
                        self.assertNotEqual(node.id, "async_publish")

    def test_only_mqtt_subscribe_in_coordinator_and_config_flow(self):
        for path in _py_files():
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    if node.module == "homeassistant.components.mqtt":
                        imported = {alias.name for alias in node.names}
                        with self.subTest(file=path.name):
                            self.assertEqual(imported, {"async_subscribe"})
                            self.assertIn(path.name, {"coordinator.py", "config_flow.py"})
                elif isinstance(node, ast.ImportFrom) and node.module in (
                    "homeassistant.components",
                ):
                    imported = {alias.name for alias in node.names}
                    if "mqtt" in imported:
                        with self.subTest(file=path.name, module="mqtt"):
                            self.assertIn(path.name, {"coordinator.py", "config_flow.py"})
        for path in _py_files():
            text = path.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"mqtt\.(?:async_)?publish")

    def test_only_gateway_calls_publisher_and_never_publishes_raw(self):
        for path in _py_files():
            if path.name == "gateway.py":
                continue
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertNotRegex(text, r"\.publisher\s*\(")
            if path.name not in ("__init__.py",):
                with self.subTest(file=path.name, publisher="assignment"):
                    self.assertNotRegex(text, r"\bpublisher\s*=")
        init_source = (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"\bpublisher\s*=", init_source)), 1)
        self.assertIn("_m0_publish_disabled", init_source)
        self.assertIn("publisher=_m0_publish_disabled", init_source)
        self.assertIn("raise RuntimeError", init_source)
        self.assertNotIn("hass.services.async_call(", init_source)

    def test_zero_write_platform_and_zero_climate_substring(self):
        for filename in FORBIDDEN_WRITE_PLATFORMS:
            with self.subTest(filename=filename):
                self.assertFalse((PACKAGE_DIR / filename).exists())
        for path in _text_files():
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            with self.subTest(file=path.relative_to(PACKAGE_DIR)):
                self.assertNotIn("climate", text)
        init_source = (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        platforms = set(re.findall(r"Platform\.([A-Z_]+)", init_source))
        self.assertEqual(platforms, {"SENSOR", "BINARY_SENSOR", "SWITCH"})

    def test_no_draft_or_schedule_module_calls_publisher_or_network(self):
        for name in ("schedule.py", "gates.py", "flags.py", "commands.py"):
            path = PACKAGE_DIR / name
            text = path.read_text(encoding="utf-8")
            with self.subTest(module=name):
                self.assertNotRegex(text, r"\.publisher\s*\(")
                self.assertNotRegex(text, r"\basync_send\b|\basync_execute\b")


class PureModulesM4StaticTest(unittest.TestCase):
    def test_pure_modules_have_no_homeassistant_import(self):
        for name in PURE_MODULES:
            path = PACKAGE_DIR / name
            with self.subTest(module=name):
                self.assertTrue(path.is_file(), f"{name} manquant")
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            self.assertNotEqual(
                                alias.name.split(".")[0], "homeassistant"
                            )
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        self.assertNotEqual(
                            node.module.split(".")[0], "homeassistant"
                        )

    def test_pure_modules_load_without_homeassistant(self):
        for module in (
            "schedule",
            "gates",
            "flags",
            "gateway",
            "commands",
            "protocol",
            "redaction",
            "ui_strings",
        ):
            with self.subTest(load=module):
                self.assertIsNotNone(load_pure(module))


class LiveGatesM4StaticTest(unittest.TestCase):
    def test_live_init_uses_locked_gates_only_and_never_m4_unlocked(self):
        init_source = (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("locked_gates()", init_source)
        self.assertNotIn("gate_status_from_mapping", init_source)
        self.assertNotIn("m4_unlocked_gates", init_source)
        cfg = (PACKAGE_DIR / "config_flow.py").read_text(encoding="utf-8")
        self.assertNotIn("m4_unlocked_gates", cfg)
        self.assertNotIn("m3_unlocked_gates", cfg)
        self.assertNotIn("gate_status_from_mapping", cfg)
        self.assertNotRegex(cfg, r"vol\.(?:Optional|Required)\(\s*[\"']gates[\"']")
        # Aucun helper de test de déverrouillage utilisé par le code de prod.
        for path in _py_files():
            if path.name == "gates.py":
                continue
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertNotIn("m4_unlocked_gates", text)
                self.assertNotIn("m3_unlocked_gates", text)
                self.assertNotIn("gate_status_from_mapping", text)

    def test_live_init_loads_schedule_draft_without_publish(self):
        init_source = (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("async_load_schedule_draft", init_source)
        self.assertIn("async_flush_schedule_draft", init_source)
        self.assertIn("schedule_draft", init_source)
        # Le chargement/flush du brouillon ne publie jamais.
        for needle in ("async_load_schedule_draft", "async_flush_schedule_draft"):
            self.assertIn(needle, init_source)
        coordinator = (PACKAGE_DIR / "coordinator.py").read_text(encoding="utf-8")
        self.assertIn("{domain}.{bridge}.schedule_draft", coordinator)
        for method in (
            "async_load_schedule_draft",
            "async_save_schedule_draft",
            "async_adopt_schedule",
            "on_schedule_published",
            "async_flush_schedule_draft",
        ):
            with self.subTest(method=method):
                self.assertIn(method, coordinator)
        # Les méthodes brouillon/adoption ne publient jamais.
        for method in (
            "async_load_schedule_draft",
            "async_save_schedule_draft",
            "async_adopt_schedule",
        ):
            match = re.search(
                r"async def " + method + r"\(.*?(?=\n    (?:async def |def |@)|\Z)",
                coordinator,
                re.S,
            )
            self.assertIsNotNone(match, method)
            body = match.group(0)
            with self.subTest(method=method):
                self.assertNotIn(".publisher(", body)
                self.assertNotIn("async_execute(", body)
                self.assertNotIn("async_send(", body)


class ServicesAllowlistM4Test(unittest.TestCase):
    def test_services_yaml_exact_23_allowlist(self):
        self.assertEqual(_service_keys_yaml(), M4_SERVICES)
        self.assertEqual(len(M4_SERVICES), 23)
        const = load_pure("const")
        self.assertEqual(set(const.ALL_SERVICES), M4_SERVICES)
        self.assertTrue(
            {"schedule_save_draft", "adopt_schedule"} <= set(getattr(const, "M4_SERVICES", ())) | set(M4_SERVICES)
        )
        # Chaque service de l'allowlist existe dans le code de production.
        combined = _package_source()
        for service in sorted(M4_SERVICES):
            with self.subTest(service=service):
                self.assertRegex(
                    combined,
                    r"['\"]" + re.escape(service) + r"['\"]",
                    f"service {service} absent du code",
                )
        # Aucun service hors allowlist.
        self.assertEqual(_service_keys_yaml() - M4_SERVICES, set())

    def test_m4_service_contract_tokens_and_no_async_call_in_services(self):
        combined = _package_source()
        for token in (
            "no_schedule_draft",
            "invalid_schedule",
            "schedule_state_invalid",
            "schedule_draft_saved",
            "schedule_adopted",
            "schedule_published",
            "schedule_rejected",
            "schedule_uncertain",
            "config_entry_id_required",
            "no_matching_config_entry",
        ):
            with self.subTest(token=token):
                self.assertIn(token, combined)
        # Aucun hass.services.async_call hors coordinator (notify historique).
        allowed = {"coordinator.py"}
        for path in _py_files():
            if path.name in allowed:
                continue
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertNotIn("hass.services.async_call(", text)

    def test_services_yaml_m4_blocks_document_gating(self):
        yaml_text = (PACKAGE_DIR / "services.yaml").read_text(encoding="utf-8")
        for service in ("publish_schedule", "schedule_save_draft", "adopt_schedule"):
            with self.subTest(service=service):
                match = re.search(
                    r"(?ms)^" + re.escape(service) + r":\s*$.*?(?=^[a-z_]+:\s*$|\Z)",
                    yaml_text,
                )
                self.assertIsNotNone(match, service)
                block = match.group(0)
                self.assertTrue(len(block) > 80)
                low = block.lower()
                self.assertTrue("admin" in low)
                self.assertTrue(
                    "publish" in low or "publication" in low or "0 publish" in low
                )
        publish_block = re.search(
            r"(?ms)^publish_schedule:\s*$.*?(?=^[a-z_]+:\s*$|\Z)", yaml_text
        ).group(0)
        self.assertIn("confirmed", publish_block.lower())
        self.assertTrue("schedule" in publish_block.lower())
        for service in ("schedule_save_draft", "adopt_schedule"):
            block = re.search(
                r"(?ms)^" + service + r":\s*$.*?(?=^[a-z_]+:\s*$|\Z)", yaml_text
            ).group(0)
            self.assertIn("admin", block.lower())
            self.assertRegex(block.lower(), r"0 publish|aucune publication|no publish")

    def test_services_registration_only_init_and_command_services(self):
        allowed = {"__init__.py", "command_services.py"}
        for path in _py_files():
            source = path.read_text(encoding="utf-8")
            if path.name in allowed:
                continue
            with self.subTest(file=path.name):
                self.assertNotIn("services.async_register", source)
        command_services = (PACKAGE_DIR / "command_services.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("hass.services.async_register(", command_services)
        init_source = (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("async_register_command_services", init_source)
        self.assertIn("SERVICE_SET_CAPABILITY_FLAGS", init_source)
        self.assertIn("SERVICE_ACKNOWLEDGE_ALERT", init_source)


class TranslationsM4Test(unittest.TestCase):
    def _keys(self, node, prefix=""):
        keys = []
        if isinstance(node, dict):
            for key, value in node.items():
                keys.extend(self._keys(value, prefix + "." + key if prefix else key))
        else:
            keys.append(prefix)
        return keys

    def test_strict_fr_en_parity_and_valid_json(self):
        fr = json.loads(
            (PACKAGE_DIR / "translations" / "fr.json").read_text(encoding="utf-8")
        )
        en = json.loads(
            (PACKAGE_DIR / "translations" / "en.json").read_text(encoding="utf-8")
        )
        self.assertEqual(set(self._keys(fr)), set(self._keys(en)))
        self.assertFalse((PACKAGE_DIR / "strings.json").exists())

    def test_translations_cover_all_23_services(self):
        for lang in ("fr", "en"):
            data = json.loads(
                (PACKAGE_DIR / "translations" / f"{lang}.json").read_text(
                    encoding="utf-8"
                )
            )
            services = data.get("services", {})
            self.assertEqual(set(services), M4_SERVICES, lang)
            for name, entry in services.items():
                with self.subTest(lang=lang, service=name):
                    self.assertIsInstance(entry, dict)
                    self.assertTrue(
                        str(entry.get("name", "")).strip()
                        or str(entry.get("service_name", "")).strip()
                    )
                    fields = entry.get("fields")
                    if isinstance(fields, dict):
                        for field_name, field in fields.items():
                            self.assertTrue(
                                str(field.get("name", "")).strip()
                                or str(field.get("description", "")).strip(),
                                f"{lang} {name}.{field_name}: libellé manquant",
                            )


class DiagnosticsEntitiesStaticM4Test(unittest.TestCase):
    def test_diagnostics_schedule_section_redacted_and_bounded(self):
        source = (PACKAGE_DIR / "diagnostics.py").read_text(encoding="utf-8")
        self.assertIn("async_redact_data", source)
        self.assertIn("redact_data", source)
        self.assertIn("REDACT_KEYS", source)
        self.assertIn("MAX_DIAGNOSTICS_BYTES", source)
        self.assertIn("locked_capabilities", source)
        for token in (
            "schedule",
            "schedule/status",
            "schedule_draft",
            "esp",
            "accepted_at",
            "diverges",
            "persisted",
            "m4_planning_validated",
            "m4_ready",
            "admin_planning",
            "lock_reason",
        ):
            with self.subTest(token=token):
                self.assertIn(token, source)
        # Section schedule : bornée (pas de payload brut recopié hors states bornés).
        self.assertIn("_bounded_value", source)
        # Aucune trace de secrets dans les diagnostics (redaction conservée).
        self.assertIn("contact_phone", load_pure("redaction").REDACT_KEYS)
        self.assertIn("notify_service", load_pure("redaction").REDACT_KEYS)

    def test_sensor_binary_sensor_expose_draft_divergence_read_only(self):
        sensor = (PACKAGE_DIR / "sensor.py").read_text(encoding="utf-8")
        binary = (PACKAGE_DIR / "binary_sensor.py").read_text(encoding="utf-8")
        for token in ("schedule_hash", "draft_hash", "draft_divergent", "schedule"):
            with self.subTest(sensor=token):
                self.assertIn(token, sensor)
        for token in ("draft_divergent", "draft_available", "esp_hash", "reason"):
            with self.subTest(binary_sensor=token):
                self.assertIn(token, binary)

    def test_journal_and_recent_bounded_unchanged(self):
        gateway = (PACKAGE_DIR / "gateway.py").read_text(encoding="utf-8")
        coordinator = (PACKAGE_DIR / "coordinator.py").read_text(encoding="utf-8")
        self.assertIn("JOURNAL_MAX_EVENTS", gateway)
        self.assertIn("RECENT_COMMANDS_MAX", gateway)
        self.assertEqual(load_pure("const").JOURNAL_MAX_EVENTS, 200)
        self.assertIn("deque(maxlen=JOURNAL_MAX_EVENTS)", coordinator)
        self.assertRegex(gateway, r"RECENT_COMMANDS_MAX\s*=\s*50")


class DocsVersionM4Test(unittest.TestCase):
    def test_version_0_4_0_and_phase_m4_locked_offline(self):
        const = load_pure("const")
        self.assertEqual(const.INTEGRATION_VERSION, "0.6.1")
        self.assertEqual(const.INTEGRATION_PHASE, "M5-locked-offline")
        manifest = json.loads(
            (PACKAGE_DIR / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["version"], "0.6.1")
        self.assertEqual(manifest["domain"], "edilkamin_heat")
        self.assertEqual(manifest["dependencies"], ["mqtt", "http"])
        self.assertIs(manifest["config_flow"], True)

    def test_readme_changelog_docs_m4_offline_locked_zero_publish_cutover(self):
        readme = (INTEGRATION_ROOT / "README.md").read_text(encoding="utf-8")
        changelog = (INTEGRATION_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        docs_dir = INTEGRATION_ROOT / "docs"
        docs_text = "\n".join(
            path.read_text(encoding="utf-8")
            for path in sorted(docs_dir.glob("*.md"))
            if path.is_file()
        )
        for name, text in (("README.md", readme), ("CHANGELOG.md", changelog)):
            low = text.lower()
            with self.subTest(doc=name):
                self.assertIn("m4", low)
                self.assertRegex(
                    low,
                    r"0 publish|aucune publication|zéro publication|zero publication",
                )
                self.assertRegex(low, r"verrouill|locked|hors ligne|offline")
        self.assertIn("0.4.0", changelog)
        self.assertIn("0.5.0", changelog)
        self.assertIn("0.5.2", changelog)
        self.assertIn("0.6.1", changelog)
        self.assertIn("m4", changelog.lower())
        # Cutover / rollback documentés (README/CHANGELOG et/ou docs/M4_CUTOVER.md).
        combined = "\n".join((readme, changelog, docs_text)).lower()
        for needle in (
            "cutover",
            "rollback",
            "chauffage_planning_publication",
            "chauffage_planning_comparer",
            "planning_esp_actif",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, combined)
        # A/B payload/CRC dry-run et 203/c32cac64 mentionnés.
        self.assertTrue(
            "c32cac64" in combined,
            "CRC par défaut c32cac64 non documenté",
        )
        self.assertTrue("203" in combined, "canonique 203 octets non documenté")
        # Documentation UI kit mise à jour pour le panneau Planning M4.
        ui_doc = (docs_dir / "UI_KIT.md").read_text(encoding="utf-8")
        self.assertRegex(ui_doc.lower(), r"m4|planning")
        self.assertIn("ha-form", ui_doc)
        self.assertIn("ha-selector", ui_doc)


if __name__ == "__main__":
    unittest.main()
