"""Tests unitaires purs de ui_strings.py (parité FR/EN, anti-jargon, messages canoniques)."""
from __future__ import annotations

import ast
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

ui = load_pure("ui_strings")


class ParityTest(unittest.TestCase):
    def test_panel_strings_languages(self):
        self.assertEqual(set(ui.PANEL_STRINGS), {"fr", "en"})
        self.assertIs(ui.PANEL_STRINGS["fr"], ui.FR)
        self.assertIs(ui.PANEL_STRINGS["en"], ui.EN)

    def test_strict_fr_en_key_parity(self):
        self.assertEqual(ui.parity_violations(), [])
        self.assertEqual(set(ui.FR), set(ui.EN))

    def test_keys_and_values_are_non_empty_strings(self):
        for lang, mapping in ui.PANEL_STRINGS.items():
            for key, value in mapping.items():
                with self.subTest(lang=lang, key=key):
                    self.assertIsInstance(value, str)
                    self.assertTrue(value.strip())
                    self.assertTrue(
                        key.startswith("parent.") or key.startswith("admin."), key
                    )

    def test_parent_and_admin_sections_present(self):
        for lang in ("fr", "en"):
            keys = set(ui.PANEL_STRINGS[lang])
            self.assertTrue(any(k.startswith("parent.") for k in keys))
            self.assertTrue(any(k.startswith("admin.") for k in keys))

    def test_get_strings_and_js_object(self):
        self.assertEqual(ui.get_strings("fr"), ui.FR)
        self.assertEqual(ui.get_strings("en"), ui.EN)
        self.assertEqual(ui.get_strings("EN-US"), ui.EN)
        self.assertEqual(ui.get_strings("de"), ui.FR)
        js = ui.js_strings_object()
        self.assertEqual(js, {"fr": ui.FR, "en": ui.EN})
        js["fr"]["parent.title"] = "mutated"
        self.assertEqual(ui.FR["parent.title"], "Chauffage")


class AntiJargonTest(unittest.TestCase):
    def test_parent_text_violations_empty_both_languages(self):
        self.assertEqual(ui.parent_text_violations(), [])
        self.assertEqual(ui.parent_text_violations("fr"), [])
        self.assertEqual(ui.parent_text_violations("en"), [])
        self.assertEqual(ui.parent_text_violations(ui.PANEL_STRINGS), [])

    def test_forbidden_words_list_contains_contract_terms(self):
        expected = {
            "auto",
            "boost",
            "override",
            "latch",
            "failsafe",
            "mqtt",
            "hash",
            "incertain",
            "shadow",
            "firmware",
            "broker",
            "payload",
            "qos",
        }
        self.assertTrue(expected <= set(ui.FORBIDDEN_PARENT_WORDS))

    def test_garde_detects_injected_jargon(self):
        bad = {"fr": {"parent.title": "Mode auto MQTT"}, "en": {"parent.title": "ok"}}
        violations = ui.parent_text_violations(bad)
        self.assertTrue(any("parent.title:auto" in item for item in violations))
        self.assertTrue(any("parent.title:mqtt" in item for item in violations))

    def test_each_parent_string_has_no_forbidden_word(self):
        for lang in ("fr", "en"):
            for key, text in ui.PANEL_STRINGS[lang].items():
                if not key.startswith("parent."):
                    continue
                with self.subTest(lang=lang, key=key):
                    lower = text.casefold()
                    for word in ui.FORBIDDEN_PARENT_WORDS:
                        self.assertNotIn(word.casefold(), lower)


class CanonicalMessagesTest(unittest.TestCase):
    def test_exact_french_canonical_messages(self):
        self.assertEqual(
            ui.PARENT_MESSAGE_UNREACHABLE,
            "Impossible de joindre le chauffage. Utilisez la télécommande.",
        )
        self.assertEqual(
            ui.PARENT_MESSAGE_SECURITY,
            "Le chauffage s'est arrêté en sécurité. Il ne redémarrera pas tout seul. "
            "Utilisez la télécommande ou appelez …",
        )
        self.assertEqual(ui.PARENT_MESSAGE_STALE, "Information pas à jour")
        self.assertEqual(
            ui.PARENT_MESSAGE_UNAVAILABLE, "Indisponible — utilisez la télécommande"
        )

    def test_parent_strings_embed_canonical_values(self):
        self.assertEqual(ui.FR["parent.state.unreachable"], ui.PARENT_MESSAGE_UNREACHABLE)
        self.assertEqual(ui.FR["parent.messages.unreachable"], ui.PARENT_MESSAGE_UNREACHABLE)
        self.assertEqual(ui.FR["parent.state.safety_call"], ui.PARENT_MESSAGE_SECURITY)
        self.assertEqual(ui.FR["parent.messages.security"], ui.PARENT_MESSAGE_SECURITY)
        self.assertEqual(ui.FR["parent.state.stale"], "Information pas à jour")
        self.assertEqual(ui.FR["parent.messages.stale"], ui.PARENT_MESSAGE_STALE)
        self.assertEqual(
            ui.FR["parent.state.unavailable"], "Indisponible — utilisez la télécommande"
        )
        self.assertEqual(
            ui.FR["parent.actions.disabled_note"],
            "Indisponible — utilisez la télécommande",
        )
        self.assertEqual(
            ui.FR["parent.target.missing"], "Indisponible — utilisez la télécommande"
        )
        self.assertEqual(
            ui.EN["parent.state.unreachable"],
            "Cannot reach heating. Use the remote control.",
        )
        self.assertEqual(
            ui.EN["parent.state.unavailable"], "Unavailable — use the remote control"
        )
        self.assertEqual(ui.EN["parent.state.stale"], "Information not up to date")

    def test_parent_messages_table_matches_constants(self):
        self.assertEqual(
            ui.PARENT_MESSAGES["fr"],
            {
                "unreachable": ui.PARENT_MESSAGE_UNREACHABLE,
                "security": ui.PARENT_MESSAGE_SECURITY,
                "stale": ui.PARENT_MESSAGE_STALE,
                "unavailable": ui.PARENT_MESSAGE_UNAVAILABLE,
            },
        )
        for lang in ("fr", "en"):
            self.assertEqual(
                set(ui.PARENT_MESSAGES[lang]),
                {"unreachable", "security", "stale", "unavailable"},
            )

    def test_parent_messages_aligned_with_alerts_module(self):
        alerts = load_pure("alerts")
        self.assertEqual(alerts.PARENT_MESSAGE_UNREACHABLE, ui.PARENT_MESSAGE_UNREACHABLE)
        self.assertEqual(alerts.PARENT_MESSAGE_SECURITY, ui.PARENT_MESSAGE_SECURITY)
        self.assertEqual(ui.parent_text_violations(), [])

    def test_m2_actions_visible_but_disabled_strings_present(self):
        for lang in ("fr", "en"):
            keys = ui.PANEL_STRINGS[lang]
            for key in (
                "parent.action.stop",
                "parent.action.warmer",
                "parent.action.resume",
                "parent.actions.disabled_note",
                "parent.actions.readonly_banner",
                "parent.remote_reminder",
            ):
                with self.subTest(lang=lang, key=key):
                    self.assertIn(key, keys)
            if lang == "fr":
                self.assertIn("télécommande", keys["parent.actions.disabled_note"].lower())
                self.assertIn("lecture seule", keys["parent.read_only"].lower())
            else:
                self.assertIn("remote control", keys["parent.actions.disabled_note"].lower())
                self.assertIn("read only", keys["parent.read_only"].lower())

    def test_admin_readonly_and_locked_strings_present(self):
        for lang in ("fr", "en"):
            keys = ui.PANEL_STRINGS[lang]
            for key in (
                "admin.readonly",
                "admin.tab.diagnostic",
                "admin.tab.planning",
                "admin.tab.security",
                "admin.planning.readonly_note",
                "admin.security.auto_ignite_locked",
                "admin.security.auto_ignite_reason",
                "admin.security.no_secret",
                "admin.security.publication_none",
                "admin.security.lock_parent_actions",
                "admin.security.lock_admin_planning",
                "admin.security.lock_safe_reset_admin",
            ):
                with self.subTest(lang=lang, key=key):
                    self.assertIn(key, keys)
                    self.assertTrue(keys[key].strip())


    def test_ui_kit_chart_dialog_and_form_strings_present(self):
        parent_keys = (
            "parent.chart.title",
            "parent.chart.target_title",
            "parent.chart.room_title",
            "parent.chart.history_title",
            "parent.chart.sparkline_title",
            "parent.chart.unavailable",
            "parent.chart.no_data",
            "parent.dialog.title",
            "parent.dialog.consequence",
            "parent.confirm.stop_consequence",
            "parent.confirm.boost_consequence",
            "parent.confirm.resume_consequence",
            "parent.confirm.turn_on_consequence",
            "parent.confirm.manual_consequence",
            "parent.confirm.return_program_consequence",
            "parent.confirm.enable_program_consequence",
            "parent.confirm.disable_program_consequence",
            "parent.action.manual_temperature",
            "parent.action.manual_apply",
            "parent.action.manual_help",
            "parent.action.temperature_invalid",
            "parent.remote_reminder",
        )
        admin_keys = (
            "admin.chart.title",
            "admin.chart.gauge_title",
            "admin.chart.target_title",
            "admin.chart.room_title",
            "admin.chart.history_title",
            "admin.chart.sparkline_title",
            "admin.chart.unavailable",
            "admin.chart.no_data",
            "admin.dialog.title",
            "admin.dialog.consequence",
            "admin.confirm.safe_on_consequence",
            "admin.confirm.safe_off_consequence",
            "admin.confirm.reset_alarm_consequence",
            "admin.confirm.authority_consequence",
            "admin.confirm.sync_time_consequence",
            "admin.confirm.maintenance_on_consequence",
            "admin.confirm.maintenance_off_consequence",
            "admin.confirm.reload_diagnostics_consequence",
            "admin.action.reset_cause",
            "admin.action.reset_cause_required",
            "admin.action.reset_cause_help",
            "admin.action.authority_mode",
            "admin.action.authority_shadow",
            "admin.action.authority_esp",
            "admin.action.authority_help",
            "admin.action.sync_time",
            "admin.action.sync_epoch",
            "admin.action.sync_epoch_help",
            "admin.action.sync_epoch_invalid",
        )
        for lang in ("fr", "en"):
            keys = ui.PANEL_STRINGS[lang]
            for key in parent_keys + admin_keys:
                with self.subTest(lang=lang, key=key):
                    self.assertIn(key, keys)
                    self.assertTrue(keys[key].strip())
            # Messages de repli graphique/confirmation compréhensibles.
            if lang == "fr":
                self.assertIn("indisponible", keys["parent.chart.unavailable"].lower())
                self.assertIn("indisponible", keys["admin.chart.unavailable"].lower())
                self.assertIn("ce qui va se passer", keys["parent.dialog.consequence"].lower())
                self.assertIn("conséquence", keys["admin.dialog.consequence"].lower())
                self.assertIn("télécommande", keys["parent.remote_reminder"].lower())
            else:
                self.assertIn("unavailable", keys["parent.chart.unavailable"].lower())
                self.assertIn("unavailable", keys["admin.chart.unavailable"].lower())
                self.assertIn("consequence", keys["admin.dialog.consequence"].lower())
                self.assertIn("remote control", keys["parent.remote_reminder"].lower())

    def test_parent_confirm_consequences_are_consequence_language(self):
        for lang in ("fr", "en"):
            keys = ui.PANEL_STRINGS[lang]
            for key in (
                "parent.confirm.stop_consequence",
                "parent.confirm.boost_consequence",
                "parent.confirm.resume_consequence",
                "parent.confirm.turn_on_consequence",
                "parent.confirm.manual_consequence",
                "parent.confirm.return_program_consequence",
                "parent.confirm.enable_program_consequence",
                "parent.confirm.disable_program_consequence",
            ):
                with self.subTest(lang=lang, key=key):
                    self.assertGreaterEqual(len(keys[key].strip()), 15)
                    # Le message de conséquence ne réintroduit aucun jargon.
                    self.assertFalse(
                        any(
                            word.casefold() in keys[key].casefold()
                            for word in ui.FORBIDDEN_PARENT_WORDS
                        ),
                        f"{lang} {key}",
                    )

    def test_pure_no_homeassistant_import(self):
        source = (PACKAGE_DIR / "ui_strings.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotEqual(node.module.split(".")[0], "homeassistant")


if __name__ == "__main__":
    unittest.main()
