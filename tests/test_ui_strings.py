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
            "shadow",
            "firmware",
            "broker",
            "payload",
            "qos",
        }
        self.assertTrue(expected <= set(ui.FORBIDDEN_PARENT_WORDS))
        # v5 : « L'état du chauffage est incertain. » est un message honnête
        # autorisé uniquement en incident (parent.incident.uncertain).
        for lang, mapping in ui.PANEL_STRINGS.items():
            for key, value in mapping.items():
                if not key.startswith("parent."):
                    continue
                normalized = value.casefold()
                if "incertain" in normalized or "uncertain" in normalized:
                    with self.subTest(lang=lang, key=key):
                        self.assertEqual(key, "parent.incident.uncertain")

    def test_garde_detects_injected_jargon(self):
        bad = {"fr": {"parent.title": "Mode auto MQTT"}, "en": {"parent.title": "ok"}}
        violations = ui.parent_text_violations(bad)
        self.assertTrue(any("parent.title:auto" in item for item in violations))
        self.assertTrue(any("parent.title:mqtt" in item for item in violations))

    def test_no_false_restart_claim_anywhere_in_parent_copy(self):
        """Aucune promesse « ne redémarre(ra) pas » (fausse si chrono actif)."""
        variants = (
            "ne redémarre pas tout seul",
            "il ne redémarre pas",
            "ne redémarrera pas",
            "ne redémarrera pas tout seul",
            "ne redémarra pas",
            "it will not restart",
            "it won't restart",
            "does not restart by itself",
            "doesn't restart by itself",
            "will not restart by itself",
        )
        for lang, mapping in ui.PANEL_STRINGS.items():
            for key, value in mapping.items():
                if not key.startswith("parent."):
                    continue
                normalized = value.casefold().replace("’", "'")
                for variant in variants:
                    with self.subTest(lang=lang, key=key, variant=variant):
                        self.assertNotIn(variant, normalized)
        # La garde anti-jargon doit détecter les variantes injectées.
        for variant in variants[:5]:
            bad = {"fr": {"parent.incident.safety": "Le chauffage " + variant}, "en": {"parent.incident.safety": "ok"}}
            violations = ui.parent_text_violations(bad)
            with self.subTest(garde=variant):
                self.assertTrue(violations, "garde anti-jargon aveugle à: " + variant)

    def test_each_parent_string_has_no_forbidden_word(self):
        for lang in ("fr", "en"):
            for key, text in ui.PANEL_STRINGS[lang].items():
                if not key.startswith("parent."):
                    continue
                with self.subTest(lang=lang, key=key):
                    lower = text.casefold()
                    for word in ui.FORBIDDEN_PARENT_WORDS:
                        if key == "parent.incident.uncertain" and word.casefold() in (
                            "incertain",
                            "uncertain",
                        ):
                            continue
                        self.assertNotIn(word.casefold(), lower)


class CanonicalMessagesTest(unittest.TestCase):
    def test_exact_french_canonical_messages(self):
        self.assertEqual(
            ui.PARENT_MESSAGE_UNREACHABLE,
            "Le chauffage ne répond pas. Utilisez la télécommande.",
        )
        self.assertEqual(
            ui.PARENT_MESSAGE_SECURITY,
            "Le chauffage s'est arrêté. Utilisez la télécommande.",
        )
        self.assertEqual(
            ui.PARENT_MESSAGE_STALE,
            "Les informations ne sont pas à jour.",
        )
        self.assertFalse(hasattr(ui, "PARENT_MESSAGE_UNAVAILABLE"))
        # Sécurité factuelle : aucune invitation à rallumer.
        for text in (ui.PARENT_MESSAGE_SECURITY,):
            low = text.casefold()
            for banned in ("rallumer", "rallumez", "relight", "turn it back on"):
                self.assertNotIn(banned, low)

    def test_parent_strings_embed_canonical_values(self):
        self.assertEqual(
            ui.FR["parent.incident.unreachable"]
            + " "
            + ui.FR["parent.incident.help_remote"],
            ui.PARENT_MESSAGE_UNREACHABLE,
        )
        self.assertEqual(
            ui.FR["parent.incident.safety"]
            + " "
            + ui.FR["parent.incident.safety_help"],
            ui.PARENT_MESSAGE_SECURITY,
        )
        self.assertEqual(ui.FR["parent.incident.stale"], ui.PARENT_MESSAGE_STALE)
        self.assertEqual(ui.FR["parent.state.unreachable"], "Le chauffage ne répond pas.")
        self.assertEqual(ui.FR["parent.state.safety"], "Le chauffage s'est arrêté.")
        self.assertEqual(ui.FR["parent.target.missing"], "—")
        self.assertEqual(ui.FR["parent.room.missing"], "Pièce —")
        self.assertEqual(ui.FR["parent.read_only"], "Affichage seul")
        self.assertEqual(ui.FR["parent.read_only_short"], "Affichage seul")
        for old_key in (
            "parent.messages.unreachable",
            "parent.messages.security",
            "parent.messages.stale",
            "parent.messages.none",
            "parent.state.safety_call",
            "parent.state.unavailable",
            "parent.actions.disabled_note",
            "parent.actions.readonly_banner",
            "parent.remote_reminder",
            "parent.contact_reminder",
        ):
            with self.subTest(old_key=old_key):
                self.assertNotIn(old_key, ui.FR)
                self.assertNotIn(old_key, ui.EN)
        self.assertEqual(
            ui.EN["parent.incident.unreachable"]
            + " "
            + ui.EN["parent.incident.help_remote"],
            ui.PARENT_MESSAGES["en"]["unreachable"],
        )
        self.assertEqual(
            ui.EN["parent.incident.safety"]
            + " "
            + ui.EN["parent.incident.safety_help"],
            ui.PARENT_MESSAGES["en"]["security"],
        )
        self.assertEqual(
            ui.EN["parent.state.unreachable"], "Heating is not responding."
        )
        self.assertEqual(ui.EN["parent.read_only"], "Display only")
        self.assertIn("use the remote control", ui.PARENT_MESSAGES["en"]["security"].casefold())
        self.assertIn("use the remote control", ui.PARENT_MESSAGES["en"]["unreachable"].casefold())

    def test_parent_messages_table_matches_constants(self):
        self.assertEqual(
            ui.PARENT_MESSAGES["fr"],
            {
                "unreachable": ui.PARENT_MESSAGE_UNREACHABLE,
                "security": ui.PARENT_MESSAGE_SECURITY,
                "stale": ui.PARENT_MESSAGE_STALE,
            },
        )
        for lang in ("fr", "en"):
            self.assertEqual(
                set(ui.PARENT_MESSAGES[lang]),
                {"unreachable", "security", "stale"},
            )
            self.assertTrue(all(ui.PARENT_MESSAGES[lang].values()))

    def test_parent_messages_aligned_with_alerts_module(self):
        alerts = load_pure("alerts")
        self.assertEqual(alerts.PARENT_MESSAGE_UNREACHABLE, ui.PARENT_MESSAGE_UNREACHABLE)
        self.assertEqual(alerts.PARENT_MESSAGE_SECURITY, ui.PARENT_MESSAGE_SECURITY)
        self.assertEqual(
            set(alerts.PARENT_MESSAGES),
            {"alarm_active", "uncertain", "bridge_offline"},
        )
        self.assertEqual(
            alerts.PARENT_MESSAGES["alarm_active"], alerts.PARENT_MESSAGE_SECURITY
        )
        self.assertEqual(
            alerts.PARENT_MESSAGES["uncertain"], alerts.PARENT_MESSAGE_SECURITY
        )
        self.assertEqual(
            alerts.PARENT_MESSAGES["bridge_offline"],
            alerts.PARENT_MESSAGE_UNREACHABLE,
        )
        self.assertEqual(ui.parent_text_violations(), [])

    def test_m2_actions_visible_but_disabled_strings_present(self):
        for lang in ("fr", "en"):
            keys = ui.PANEL_STRINGS[lang]
            for key in (
                "parent.action.stop",
                "parent.action.warmer",
                "parent.action.cooler",
                "parent.action.resume",
                "parent.action.turn_on",
                "parent.action.boost",
                "parent.action.boost_cancel",
                "parent.action.confort",
                "parent.action.eco",
                "parent.read_only_short",
                "parent.incident.help_remote",
                "parent.incident.help_contact",
                "parent.details.temperatures",
                "parent.details.manual",
            ):
                with self.subTest(lang=lang, key=key):
                    self.assertIn(key, keys)
            for old_key in (
                "parent.actions.disabled_note",
                "parent.actions.readonly_banner",
                "parent.remote_reminder",
                "parent.contact_reminder",
            ):
                with self.subTest(lang=lang, old_key=old_key):
                    self.assertNotIn(old_key, keys)
        self.assertEqual(ui.FR["parent.read_only"], "Affichage seul")
        self.assertEqual(ui.EN["parent.read_only"], "Display only")
        self.assertIn("télécommande", ui.FR["parent.incident.help_remote"].lower())
        self.assertIn("remote control", ui.EN["parent.incident.help_remote"].lower())
        # Règle d'or : télécommande / contact uniquement en incident.
        for lang, keys in ui.PANEL_STRINGS.items():
            for key, value in keys.items():
                if not key.startswith("parent.") or key.startswith("parent.incident."):
                    continue
                with self.subTest(lang=lang, key=key):
                    low = value.lower()
                    for term in ("télécommande", "remote control", "appelez", "contact"):
                        self.assertNotIn(term, low)

    def test_new_parent_keys_and_absent_legacy_keys(self):
        required = (
            "parent.read_only_short",
            "parent.incident.stale",
            "parent.incident.unreachable",
            "parent.incident.help_remote",
            "parent.incident.help_contact",
            "parent.incident.safety",
            "parent.incident.safety_help",
            "parent.manual.title",
            "parent.manual.temperature",
            "parent.manual.help_dialog",
            "parent.manual.action",
            "parent.manual.confirm_title",
            "parent.manual.confirm_body",
            "parent.manual.confirm_action",
            "parent.manual.edit",
            "parent.details.temperatures",
            "parent.details.manual",
            "parent.aria.warmer",
            "parent.aria.cooler",
            "parent.aria.stop",
            "parent.aria.temperature",
            "parent.confirm.stop_title",
            "parent.confirm.boost_title",
            "parent.confirm.resume_title",
            "parent.confirm.turn_on_title",
            "parent.confirm.return_program_title",
            "parent.label.room",
            "parent.target.missing",
            "parent.action.boost_cancel",
        )
        for lang in ("fr", "en"):
            keys = ui.PANEL_STRINGS[lang]
            for key in required:
                with self.subTest(lang=lang, key=key):
                    self.assertIn(key, keys)
                    self.assertTrue(keys[key].strip())
            for key in (
                "parent.remote_reminder",
                "parent.contact_reminder",
                "parent.state.safety_call",
                "parent.state.unavailable",
                "parent.messages.none",
                "parent.actions.disabled_note",
                "parent.actions.enabled_banner",
                "parent.actions.contract_locked",
                "parent.action.confirm",
                "parent.action.enable_program",
                "parent.action.disable_program",
                "parent.dialog.title",
                "parent.dialog.consequence",
            ):
                with self.subTest(lang=lang, absent=key):
                    self.assertNotIn(key, keys)
        self.assertEqual(ui.FR["parent.label.room"], "Pièce")
        self.assertEqual(ui.FR["parent.target.missing"], "—")
        self.assertEqual(ui.FR["parent.action.boost"], "Plus chaud 2 h")
        self.assertEqual(ui.FR["parent.action.boost_cancel"], "Annuler Plus chaud")
        self.assertEqual(ui.FR["parent.state.stopped"], "Chauffage arrêté")
        self.assertEqual(ui.FR["parent.action.stop"], "Arrêter")

    def test_parent_string_lengths_and_confirmation_titles(self):
        for lang, keys in ui.PANEL_STRINGS.items():
            for key, value in keys.items():
                if key.startswith(
                    ("parent.state.", "parent.incident.", "parent.action.", "parent.status.")
                ):
                    with self.subTest(lang=lang, key=key):
                        self.assertLessEqual(len(value), 110)
                if (
                    key.startswith("parent.confirm.")
                    and key.endswith("_consequence")
                ) or key == "parent.manual.confirm_body":
                    with self.subTest(lang=lang, key=key, kind="consequence"):
                        self.assertLessEqual(len(value), 100)
            combined = (
                keys["parent.incident.safety"]
                + " "
                + keys["parent.incident.safety_help"]
            )
            with self.subTest(lang=lang, kind="incident_safety_combined"):
                self.assertLessEqual(len(combined), 110)
            for key in (
                "parent.confirm.stop_title",
                "parent.confirm.boost_title",
                "parent.confirm.resume_title",
                "parent.confirm.turn_on_title",
                "parent.confirm.return_program_title",
                "parent.manual.confirm_title",
            ):
                with self.subTest(lang=lang, key=key, kind="title"):
                    value = keys[key].strip()
                    self.assertIn("?", value)
                    self.assertNotIn(value.lower(), {"{action}", "{action} ?", "confirmation", "confirm"})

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
            "parent.confirm.stop_title",
            "parent.confirm.stop_consequence",
            "parent.confirm.boost_title",
            "parent.confirm.boost_consequence",
            "parent.confirm.resume_title",
            "parent.confirm.resume_consequence",
            "parent.confirm.turn_on_title",
            "parent.confirm.turn_on_consequence",
            "parent.confirm.manual_consequence",
            "parent.confirm.return_program_title",
            "parent.confirm.return_program_consequence",
            "parent.manual.title",
            "parent.manual.temperature",
            "parent.manual.help_dialog",
            "parent.manual.action",
            "parent.manual.confirm_title",
            "parent.manual.confirm_body",
            "parent.manual.confirm_action",
            "parent.action.manual_temperature",
            "parent.action.manual_apply",
            "parent.action.temperature_invalid",
            "parent.details.temperatures",
            "parent.details.manual",
            "parent.incident.help_remote",
            "parent.incident.help_contact",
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
            "admin.planning.publish_disabled_detail",
            "admin.planning.rules_title",
            "admin.planning.save_consequence",
            "admin.diag.section_health",
            "admin.diag.section_technical",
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
                self.assertIn("télécommande", keys["parent.incident.help_remote"].lower())
                self.assertNotIn("ce qui va se passer", keys["admin.action.confirm_question"].lower())
            else:
                self.assertIn("unavailable", keys["parent.chart.unavailable"].lower())
                self.assertIn("unavailable", keys["admin.chart.unavailable"].lower())
                self.assertIn("remote control", keys["parent.incident.help_remote"].lower())
        # Plus de libellé « Conséquence » / « Ce qui va se passer » de dialogue.
        for lang in ("fr", "en"):
            keys = ui.PANEL_STRINGS[lang]
            self.assertNotIn("admin.dialog.consequence", keys)
            self.assertFalse(
                any(
                    value.strip().lower()
                    in ("conséquence", "consequence", "ce qui va se passer", "what will happen")
                    for key, value in keys.items()
                    if key.startswith("admin.dialog.")
                )
            )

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
                "parent.manual.confirm_body",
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
                self.assertLessEqual(len(keys[key].strip()), 100)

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
