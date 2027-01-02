"""Tests statiques M4 du panneau admin (onglet Planning UI kit HA, allowlist, i18n) et panels.py.

Aucun navigateur/HA requis : analyse statique du JS et des chaînes embarquées.
"""
from __future__ import annotations

import ast
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

panels = load_pure("panels")
ui = load_pure("ui_strings")

FRONTEND_DIR = PACKAGE_DIR / "frontend"
PARENT_JS = FRONTEND_DIR / "edilkamin-parent-panel.js"
ADMIN_JS = FRONTEND_DIR / "edilkamin-admin-panel.js"
JS_FILES = (PARENT_JS, ADMIN_JS)
INTEGRATION_ROOT = PACKAGE_DIR.parents[1]
FORBIDDEN_EMOJIS = "🔥⚠🌡🏠⏹▶📞🛠"
HEX_COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")
FORBIDDEN_WRITE_PLATFORMS = (
    "climate.py",
    "button.py",
    "number.py",
    "time.py",
    "select.py",
    "fan.py",
    "water_heater.py",
)
M4_ADMIN_SERVICES = {"publish_schedule", "schedule_save_draft", "adopt_schedule"}
ADMIN_SERVICE_ALLOWLIST = {
    "safe",
    "reset_alarm",
    "set_authority",
    "sync_time",
    "set_maintenance",
    "reload_diagnostics",
    "publish_schedule",
    "schedule_save_draft",
    "adopt_schedule",
}
PARENT_SERVICE_ALLOWLIST = {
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
}


def _strip_comments(source: str) -> str:
    source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    source = re.sub(r"(?m)^\s*//.*$", "", source)
    return source


def _extract_embedded_strings(source: str):
    match = re.search(r"const EDILKAMIN_STRINGS = (\{.*?\n\});", source, re.S)
    assert match is not None, "EDILKAMIN_STRINGS absent du JS"
    return json.loads(match.group(1)), match.span()


def _extract_template_after(source: str, marker: str) -> str:
    index = source.find(marker)
    assert index != -1, marker
    start = source.find("`", index)
    assert start != -1
    i = start + 1
    depth = 0
    in_expr = False
    while i < len(source):
        char = source[i]
        if not in_expr:
            if char == "\\":
                i += 2
                continue
            if char == "`" and depth == 0:
                return source[start + 1 : i]
            if char == "$" and i + 1 < len(source) and source[i + 1] == "{":
                in_expr = True
                depth = 1
                i += 2
                continue
        else:
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    in_expr = False
        i += 1
    raise AssertionError("template literal non fermé")


def _top_level_interpolations(template: str):
    exprs = []
    i = 0
    while i < len(template):
        if template[i] == "\\":
            i += 2
            continue
        if template.startswith("${", i):
            start = i + 2
            j = start
            depth = 1
            in_backtick = False
            while j < len(template) and depth:
                ch = template[j]
                if ch == "`":
                    in_backtick = not in_backtick
                elif not in_backtick:
                    if ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                j += 1
            exprs.append(template[start : j - 1].strip())
            i = j
            continue
        i += 1
    return exprs


def _method_body(source: str, signature_regex: str) -> str:
    match = re.search(signature_regex + r"\s*\{(.*?)\n  \}", source, re.S)
    assert match is not None, signature_regex
    return match.group(1)


def _service_array(source: str, name: str):
    match = re.search(
        r"const " + name + r"\s*=\s*\[(.*?)\];", source, re.S
    )
    assert match is not None, name
    return re.findall(r"[\"']([a-z_]+)[\"']", match.group(1))


def _admin_keys(lang="fr"):
    return {
        key: value
        for key, value in ui.PANEL_STRINGS[lang].items()
        if key.startswith("admin.")
    }


def _keys_matching(pattern, language="fr"):
    regex = re.compile(pattern, re.I)
    return [
        key
        for key, value in _admin_keys(language).items()
        if regex.search(value) or regex.search(key)
    ]


class PanelSpecsM4Test(unittest.TestCase):
    def test_panel_specs_five_keys_defaults_false_strict_true(self):
        specs = panels.panel_specs("322707E4", entry_id="entry-1")
        self.assertEqual(len(specs), 2)
        parent = next(s for s in specs if s["webcomponent_name"] == panels.PARENT_ELEMENT)
        admin = next(s for s in specs if s["webcomponent_name"] == panels.ADMIN_ELEMENT)
        self.assertIs(parent["require_admin"], False)
        self.assertIs(admin["require_admin"], True)
        common_keys = {
            "bridge_id",
            "entry_id",
            "parent_actions_enabled",
            "admin_actions_enabled",
            "admin_planning_enabled",
        }
        for spec in specs:
            expected_keys = set(common_keys)
            if spec is parent:
                expected_keys.add("parent_contact")
            self.assertEqual(set(spec["config"]), expected_keys)
            self.assertIs(spec["config"]["parent_actions_enabled"], False)
            self.assertIs(spec["config"]["admin_actions_enabled"], False)
            self.assertIs(spec["config"]["admin_planning_enabled"], False)
            self.assertEqual(spec["config"]["bridge_id"], "322707E4")
            self.assertEqual(spec["config"]["entry_id"], "entry-1")
            self.assertIs(spec["embed_iframe"], False)
            self.assertNotIn("http://", spec["module_url"])
            self.assertNotIn("https://", spec["module_url"])
        # Minimisation : le contact parent n'est pas injecté dans la config admin.
        self.assertNotIn("parent_contact", admin["config"])
        self.assertEqual(
            {k: v for k, v in parent["config"].items() if k != "parent_contact"},
            admin["config"],
        )

        enabled = panels.panel_specs(
            "322707E4",
            entry_id="entry-1",
            parent_actions_enabled=True,
            admin_actions_enabled=True,
            admin_planning_enabled=True,
        )
        for spec in enabled:
            self.assertIs(spec["config"]["parent_actions_enabled"], True)
            self.assertIs(spec["config"]["admin_actions_enabled"], True)
            self.assertIs(spec["config"]["admin_planning_enabled"], True)
        # Seul True strict active admin_planning_enabled.
        for forged in ("true", "True", 1, [True], {"x": True}, None, 0):
            with self.subTest(forged=forged):
                specs_forged = panels.panel_specs(
                    "322707E4",
                    entry_id="entry-1",
                    admin_planning_enabled=forged,  # type: ignore[arg-type]
                )
                for spec in specs_forged:
                    self.assertIs(spec["config"]["admin_planning_enabled"], False)

    def test_panel_paths_isolated_per_bridge_and_require_admin(self):
        a = panels.panel_specs("AAAAAAAA")
        b = panels.panel_specs("BBBBBBBB")
        self.assertEqual(
            set(s["url_path"] for s in a) & set(s["url_path"] for s in b), set()
        )
        source = (PACKAGE_DIR / "panels.py").read_text(encoding="utf-8")
        self.assertIn("require_admin=True", source)
        self.assertIn("require_admin=False", source)
        # Activation runtime M4 uniquement si gates M4 + !observe + flag strict True.
        self.assertIn("m4_planning_ready", source)
        self.assertIn("admin_planning_enabled=", source)
        self.assertRegex(source, r"admin_planning")
        # Aucun import homeassistant au niveau module.
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotEqual(node.module.split(".")[0], "homeassistant")

    def test_no_forbidden_write_platform_files(self):
        for filename in FORBIDDEN_WRITE_PLATFORMS:
            with self.subTest(filename=filename):
                self.assertFalse((PACKAGE_DIR / filename).exists())


class PlanningTabUiKitTest(unittest.TestCase):
    def test_admin_js_has_native_ha_elements_and_tokens_no_hex_emoji(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        code = _strip_comments(source)
        for tag in (
            "ha-card",
            "ha-icon",
            "ha-button",
            "ha-alert",
            "ha-dialog",
            "ha-form",
            "ha-selector",
        ):
            with self.subTest(tag=tag):
                self.assertIn("<" + tag, code)
        self.assertIn("</ha-dialog>", code)
        self.assertIn("header-title=", code)
        self.assertRegex(code, r'variant="|variant=\"')
        self.assertRegex(code, r'appearance="|appearance=\"')
        self.assertIn("disabled", code)
        self.assertIn("alert-type=", code)
        for prefix in (
            "--ha-space-",
            "--ha-border-radius-",
            "--ha-font-size-",
            "--ha-color-",
            "--ha-card-",
        ):
            with self.subTest(token=prefix):
                self.assertIn(prefix, code)
        self.assertIsNone(HEX_COLOR_RE.search(code))
        for char in FORBIDDEN_EMOJIS:
            self.assertNotIn(char, source)
        self.assertNotRegex(source, r"[\U0001F300-\U0001FAFF]")
        self.assertNotIn("mwc-", code)
        self.assertNotIn("background: var(--card-background-color", code)
        self.assertNotRegex(code, r"(?m)^\s*\.card\s*\{")
        self.assertNotIn("box-shadow:", code)
        for needle in ("<svg", "<canvas", "getContext(", "new Chart", "Chart.js"):
            self.assertNotIn(needle, code)
        for plugin in ("mushroom", "card-mod", "hacs"):
            self.assertNotRegex(code, plugin, re.I)

    def test_planning_fields_hours_and_temperature_17_23_step_1(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        code = _strip_comments(source)
        # v5 : éditeur planning custom accessible (heures texte + stepper
        # température borné 17..23 pas 1) et composants de formulaire natifs.
        self.assertIn('data-planning-field=', code)
        self.assertIn('data-editor="planning"', code)
        self.assertIn('inputmode="numeric"', code)
        self.assertIn("aria-invalid", code)
        self.assertIn("aria-describedby", code)
        self.assertRegex(code, r"min\s*:\s*17\b")
        self.assertRegex(code, r"max\s*:\s*23\b")
        self.assertRegex(code, r"step\s*:\s*1\b")
        self.assertIn("<ha-form", code)
        self.assertIn("<ha-selector", code)
        # Les champs planning sont désactivés si admin_planning_enabled !== true.
        self.assertRegex(code, r"admin_planning_enabled\s*(?:===|!==)\s*true")
        # Formulaires configurés sans appel de service sur value-changed.
        self.assertIn("value-changed", code)
        self.assertIn("form.hass = this._hass", code)
        self.assertIn("form.schema = schema", code)
        self.assertIn("form.data = data", code)

    def test_planning_has_preview_24h_diff_warnings_divergence_banner(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        code = _strip_comments(source)
        # Aperçu 24 h et diff présents dans le code et les chaînes.
        self.assertIn("24", code)
        self.assertRegex(code, r"(?i)preview|apercu|aperçu")
        self.assertRegex(code, r"(?i)\bdiff\w*")
        # Bannière de divergence (phrase contrat) présente FR et référencée JS.
        fr_banner = _keys_matching(r"Modifications non appliquées")
        self.assertTrue(fr_banner, "bannière divergence absente FR")
        self.assertTrue(any(key in source for key in fr_banner), fr_banner)
        en_banner = _keys_matching(r"Unapplied changes|not applied|diverg", "en")
        self.assertTrue(en_banner, "bannière divergence absente EN")
        # Avertissements DST / chevauchement / trou / jour.start.
        self.assertTrue(
            _keys_matching(r"02:00|02:59|DST|heure d'été|changement d'heure"),
            "avertissement DST absent",
        )
        self.assertTrue(
            _keys_matching(r"chevauchement|overlap"), "avertissement chevauchement absent"
        )
        self.assertTrue(
            _keys_matching(r"trou|hole|hors créneau|free gap", "fr")
            or _keys_matching(r"trou|hole|gap", "en"),
            "avertissement trou absent",
        )
        self.assertTrue(
            _keys_matching(r"04:00") and _keys_matching(r"12:00"),
            "bornes jour.start 04:00–12:00 absentes",
        )
        combined = " ".join(_admin_keys("fr").values())
        self.assertIn("chevauchement", combined.lower())
        self.assertTrue("04:00" in combined and "12:00" in combined)
        self.assertTrue("02:00" in combined or "02:59" in combined)

    def test_buttons_save_draft_adopt_publish_and_disabled_publish_explained(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        # Libellés boutons FR (contrat) et référence JS.
        for pattern in (
            r"Enregistrer le brouillon",
            r"Adopter le poêle",
            r"Publier",
        ):
            keys = _keys_matching(pattern)
            with self.subTest(pattern=pattern):
                self.assertTrue(keys, f"libellé absent FR: {pattern}")
                self.assertTrue(any(key in source for key in keys), keys)
        # Explication lisible quand Publier est désactivé (flag/gates/observe/shadow).
        explanation = _keys_matching(
            r"désactiv|indisponible|verrou|gates|observation|admin_planning"
        )
        planning_explanation = [
            key
            for key in explanation
            if any(
                word in ui.PANEL_STRINGS["fr"][key].lower()
                for word in ("publier", "publication", "planning", "admin_planning")
            )
        ]
        self.assertTrue(planning_explanation, "explication Publier désactivé absente")
        self.assertTrue(any(key in source for key in planning_explanation))
        self.assertIn("admin_planning_enabled", source)
        self.assertIn("_adminPlanningEnabled", source)
        self.assertRegex(source, r"admin_planning_enabled\s*===\s*true")
        self.assertIn("publishDisabledPart", source)
        self.assertRegex(
            source,
            r"publishDisabledPart\s*=\s*[^;]*(?:adminPlanning|_adminPlanningEnabled)",
        )
        self.assertRegex(source, r"data-prepare=\"schedule_publish\"[^>]*\$\{publishDisabledPart\}")
        # Surface : motif court « conditions d'écriture non réunies » référencé.
        note_keys = _keys_matching(r"Publication désactivée")
        self.assertTrue(note_keys)
        note_text = " ".join(ui.PANEL_STRINGS["fr"][key] for key in note_keys).lower()
        self.assertIn("conditions d'écriture non réunies", note_text)
        self.assertTrue(any(key in source for key in note_keys))
        # Détail technique déplacé dans « Détails techniques » (flag/gates/observe/esp).
        detail_keys = _keys_matching(r"flag admin_planning|gates M4")
        self.assertTrue(detail_keys, "détail publication désactivée absent")
        detail_text = " ".join(ui.PANEL_STRINGS["fr"][key] for key in detail_keys).lower()
        for word in ("admin_planning", "gates", "observation", "esp"):
            self.assertIn(word, detail_text)
        self.assertTrue(any(key in source for key in detail_keys))

    def test_publish_confirmation_two_step_dialog_explicit_consequence(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        code = _strip_comments(source)
        for needle in (
            "ha-dialog",
            'header-title=',
            'slot="primaryAction"',
            'slot="secondaryAction"',
            'data-confirm="yes"',
            'data-confirm="no"',
            'decision !== "yes"',
            'addEventListener("closed"',
            "_onConfirm(decision)",
            "_pending",
            "escapeHtml(consequence)",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, code.replace("'", '"'))
        self.assertNotIn("admin.dialog.consequence", code)
        # Dialogue 2 temps : titre question + conséquence + bouton verbe d'action.
        self.assertIn('t["admin.action.confirm_question"].replace("{action}", label)', code)
        self.assertRegex(code, r'data-confirm="yes"[\s\S]{0,260}escapeHtml\(label\)')
        # Conséquence explicite courte : un seul envoi, ancien programme reste actif.
        consequence_keys = _keys_matching(
            r"un seul envoi|single send|one send"
        )
        self.assertTrue(consequence_keys, "conséquence un seul envoi absente")
        old_kept = _keys_matching(r"ancien programme")
        self.assertTrue(old_kept, "conséquence ancien programme conservée absente")
        self.assertTrue(any(key in source for key in consequence_keys + old_kept))
        fr_values = " ".join(_admin_keys("fr").values()).casefold()
        self.assertIn("un seul envoi", fr_values)
        self.assertIn("ancien programme", fr_values)
        self.assertIn("reste actif", fr_values)
        # Les conséquences Publier et Adopter sont bien câblées dans le dialogue.
        self.assertIn("admin.planning.publish_consequence", source)
        self.assertIn("admin.planning.adopt_consequence", source)
        fr_publish = ui.PANEL_STRINGS["fr"]["admin.planning.publish_consequence"].casefold()
        self.assertIn("un seul envoi", fr_publish)
        self.assertIn("ancien programme", fr_publish)
        self.assertIn("reste actif", fr_publish)
        en_publish = ui.PANEL_STRINGS["en"]["admin.planning.publish_consequence"].casefold()
        self.assertRegex(en_publish, r"single send|one send")
        self.assertIn("previous schedule", en_publish)
        # Adopter est aussi confirmé en 2 temps, sans envoi/publication.
        fr_adopt = ui.PANEL_STRINGS["fr"]["admin.planning.adopt_consequence"].casefold()
        self.assertIn("aucun envoi", fr_adopt)
        self.assertNotIn("aucune publication", fr_adopt)

    def test_messages_success_refused_mapped_unconfirmed_and_reject_keys(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        fr_values = " ".join(_admin_keys("fr").values()).casefold()
        en_values = " ".join(_admin_keys("en").values()).casefold()
        # Succès, refus mappé, non confirmé.
        self.assertTrue(
            "accepté" in fr_values or "confirmé" in fr_values,
            "message succès absent",
        )
        self.assertTrue("non confirmé" in fr_values, "message non confirmé absent")
        self.assertIn("ancien programme", fr_values)
        self.assertTrue(
            "refus" in fr_values or "refused" in en_values,
            "messages de refus absents",
        )
        self.assertTrue(
            "non confirmé" in fr_values or "not confirmed" in en_values
        )
        # Clés reject FR/EN paritaires et non vides.
        reject_keys = [
            key
            for key in ui.PANEL_STRINGS["fr"]
            if key.startswith("admin.")
            and ("reject" in key.lower() or "refus" in key.lower())
        ]
        self.assertTrue(reject_keys, "clés reject FR absentes")
        for key in reject_keys:
            with self.subTest(key=key):
                self.assertIn(key, ui.PANEL_STRINGS["en"])
                self.assertTrue(ui.PANEL_STRINGS["fr"][key].strip())
                self.assertTrue(ui.PANEL_STRINGS["en"][key].strip())
        # Couverture des tokens v2/rejet dans les chaînes admin (FR) ou clés.
        all_reject_text = " ".join(
            ui.PANEL_STRINGS["fr"].get(key, "") for key in reject_keys
        ).casefold()
        all_admin_text = fr_values
        for token in (
            "overlap",
            "temperature_range",
            "outside_mode",
            "invalid_json",
            "boundary_dst_gap",
            "temperature_step",
        ):
            with self.subTest(token=token):
                self.assertTrue(
                    token in all_reject_text
                    or token in all_admin_text
                    or token.replace("_", " ") in all_admin_text
                    or any(token in key for key in reject_keys),
                    f"token rejet non couvert: {token}",
                )
        # Le JS mappe au moins un rejet / message non confirmé vers les chaînes.
        self.assertIn("reject", source.lower())
        unconfirmed_keys = _keys_matching(r"Non confirmé")
        self.assertTrue(any(key in source for key in unconfirmed_keys), unconfirmed_keys)

    def test_ui_strings_parent_unchanged_and_reject_parity(self):
        self.assertEqual(ui.parent_text_violations(), [])
        self.assertEqual(ui.parity_violations(), [])
        for lang in ("fr", "en"):
            keys = ui.PANEL_STRINGS[lang]
            for key in (
                "admin.tab.planning",
                "admin.planning.title",
                "admin.planning.status",
                "admin.planning.hash",
                "admin.planning.valid",
                "admin.planning.accepted_at",
                "admin.planning.next_action",
                "admin.planning.active_slot",
                "admin.planning.schedule_state",
                "admin.planning.readonly_note",
                "admin.action.planning_publish",
                "admin.action.planning_locked",
            ):
                with self.subTest(lang=lang, key=key):
                    self.assertIn(key, keys)
                    self.assertTrue(keys[key].strip())


class AdminJsAllowlistAndSafetyM4Test(unittest.TestCase):
    def test_admin_and_parent_service_allowlists_extended_admin_only(self):
        admin_source = ADMIN_JS.read_text(encoding="utf-8")
        parent_source = PARENT_JS.read_text(encoding="utf-8")
        admin_list = set(_service_array(admin_source, "ADMIN_PANEL_SERVICES"))
        parent_list = set(_service_array(parent_source, "PARENT_SERVICES"))
        self.assertEqual(parent_list, PARENT_SERVICE_ALLOWLIST)
        self.assertTrue(M4_ADMIN_SERVICES <= admin_list, admin_list)
        self.assertTrue(admin_list <= ADMIN_SERVICE_ALLOWLIST, admin_list)
        self.assertNotIn("set_auto_ignite", admin_list)
        self.assertNotIn("set_auto_ignite", parent_list)
        # Aucun service M4 admin dans le panneau parent.
        for service in M4_ADMIN_SERVICES:
            self.assertNotIn(service, _strip_comments(parent_source))

    def test_call_service_only_edilkamin_heat_allowlist_and_never_set_auto_ignite(self):
        call_re = re.compile(
            r"(?:this\._hass|hass)\.callService\(\s*[\"']([^\"']+)[\"']\s*,\s*[\"']([^\"']+)[\"']",
            re.S,
        )
        for path, allowed in (
            (ADMIN_JS, ADMIN_SERVICE_ALLOWLIST),
            (PARENT_JS, PARENT_SERVICE_ALLOWLIST),
        ):
            source = path.read_text(encoding="utf-8")
            code = _strip_comments(source)
            for forbidden in (
                r"\bcallWS\b",
                r"\bcall_ws\b",
                r"\bXMLHttpRequest\b",
                r"\bWebSocket\b",
                r"\bEventSource\b",
                r"\bfetch\s*\(",
                r"https?://",
                r"//cdn",
                r"\bimport\s*\(",
                r"\bimport\s+from\b",
                r"\brequire\s*\(",
            ):
                with self.subTest(file=path.name, forbidden=forbidden):
                    self.assertIsNone(re.search(forbidden, code, re.I))
            self.assertNotRegex(code, r"[\"']role[\"']\s*:")
            self.assertNotRegex(code, r"\brole\s*:")
            self.assertNotRegex(code, r"auto_ignite[\"']?\s*:\s*true\b")
            self.assertNotIn("set_auto_ignite", code)
            occurrences = len(re.findall(r"(?<![\w$])callService\s*\(", code))
            matches = call_re.findall(code)
            self.assertEqual(
                len(matches), occurrences, f"{path.name}: callService hors allowlist"
            )
            self.assertTrue(matches)
            for domain, service in matches:
                with self.subTest(file=path.name, service=service):
                    self.assertEqual(domain, "edilkamin_heat")
                    self.assertIn(service, allowed)
                    self.assertNotEqual(service, "set_auto_ignite")
            if path is ADMIN_JS:
                called = {service for _domain, service in matches}
                self.assertTrue(
                    M4_ADMIN_SERVICES <= called,
                    f"services M4 non câblés dans callService: {called}",
                )

    def test_call_service_confined_to_invoke_service_and_never_on_load_or_render(self):
        for path in JS_FILES:
            source = path.read_text(encoding="utf-8")
            code = _strip_comments(source)
            class_pos = code.find("class ")
            self.assertNotEqual(class_pos, -1)
            top_level = code[:class_pos]
            self.assertNotRegex(top_level, r"\bcallService\b")
            self.assertNotRegex(top_level, r"_invokeService\b")
            invoke_body = _method_body(code, r"  _invokeService\([^)]*\)")
            self.assertIn("callService(", invoke_body)
            total_calls = len(re.findall(r"(?<![\w$])callService\s*\(", code))
            inside_calls = len(
                re.findall(r"(?<![\w$])callService\s*\(", invoke_body)
            )
            self.assertEqual(
                total_calls,
                inside_calls,
                f"{path.name}: callService hors _invokeService",
            )
            # Aucun appel de service depuis le rendu/chargement/setters.
            for method in (
                r"  constructor\(\)",
                r"  connectedCallback\(\)",
                r"  set hass\([^)]*\)",
                r"  set panel\([^)]*\)",
                r"  render\(\)",
                r"  _loadCardHelpers\([^)]*\)",
                r"  _configureForms\([^)]*\)",
            ):
                try:
                    body = _method_body(code, method)
                except AssertionError:
                    continue
                with self.subTest(file=path.name, method=method):
                    self.assertNotIn("callService", body)
                    self.assertNotIn("_invokeService", body)
            # _invokeService est appelé uniquement depuis le handler _run
            # (jamais depuis render/chargement/formulaires).
            invoke_calls = len(re.findall(r"(?<![\w$])_invokeService\s*\(", code))
            # 1 occurrence = définition (nom de méthode), le reste = appels.
            self.assertGreaterEqual(invoke_calls, 1)
            run_body = _method_body(code, r"  async _run\([^)]*\)")
            run_calls = len(
                re.findall(r"(?<![\w$])_invokeService\s*\(", run_body)
            )
            self.assertEqual(
                invoke_calls - 1,
                run_calls,
                f"{path.name}: _invokeService appelé hors _run",
            )
            # callService n'apparaît pas dans les méthodes planning de rendu/formulaires.
            for forbidden_method in re.finditer(
                r"\n  (_?[a-zA-Z][a-zA-Z0-9_]*)\(([^)]*)\)\s*\{", code
            ):
                name = forbidden_method.group(1)
                if name in ("_invokeService", "_run", "_onConfirm"):
                    continue
                if "render" not in name and "configure" not in name and name not in (
                    "constructor",
                    "connectedCallback",
                ):
                    continue
                start = forbidden_method.end()
                depth = 1
                index = start
                while index < len(code) and depth:
                    if code[index] == "{":
                        depth += 1
                    elif code[index] == "}":
                        depth -= 1
                    index += 1
                body = code[start:index]
                with self.subTest(file=path.name, render_method=name):
                    self.assertNotIn("callService", body)
                    self.assertNotIn("_invokeService", body)

    def test_innerhtml_escaping_and_escape_html_present(self):
        for path in JS_FILES:
            source = path.read_text(encoding="utf-8")
            code = _strip_comments(source)
            self.assertIn("escapeHtml", code)
            self.assertRegex(code, r"function\s+escapeHtml|escapeHtml\s*=")
            self.assertIn("&lt;", code)
            self.assertIn("&quot;", code)
            # Toute interpolation de template innerHTML est échappée ou passe
            # par un helper/rendu maîtrisé.
            for match in re.finditer(r"innerHTML\s*=\s*`", source):
                template = _extract_template_after(source, "innerHTML =")
                for expr in _top_level_interpolations(template):
                    with self.subTest(file=path.name, expr=expr):
                        safe = (
                            expr.startswith("escapeHtml(")
                            or expr.startswith("this._row(")
                            or expr.startswith("this.")
                            or re.fullmatch(r"[A-Za-z_$][\w$]*Html", expr) is not None
                            or expr
                            in (
                                "disabled",
                                "ariaDisabled",
                                "noteHtml",
                                "alertsHtml",
                                "body",
                                "freshText",
                                "actionsHtml",
                                "tabHtml",
                                "confirmHtml",
                                "controlsHtml",
                                "planningHtml",
                                "previewHtml",
                                "diffHtml",
                                "warningsHtml",
                                "divergenceHtml",
                                "statusHtml",
                            )
                            or re.match(r'^this\._tab === "[a-z]+"$', expr)
                        )
                        self.assertTrue(
                            safe, f"{path.name}: interpolation non échappée: {expr}"
                        )
            if "this._row(" in code:
                self.assertRegex(
                    code,
                    r"_row\([^)]*\)\s*\{[^}]*escapeHtml",
                    f"{path.name}: _row sans escapeHtml",
                )
        admin = ADMIN_JS.read_text(encoding="utf-8")
        # Sélection stricte par bridge_id toujours présente.
        self.assertIn("attrs.bridge_id !== bridge", admin)
        self.assertIn("attrs.edilkamin_key !== key", admin)
        self.assertIn("Number.isFinite(Number(raw))", admin)

    def test_embedded_strings_exact_parity_with_ui_strings(self):
        for path, prefix in ((PARENT_JS, "parent."), (ADMIN_JS, "admin.")):
            source = path.read_text(encoding="utf-8")
            data, _ = _extract_embedded_strings(source)
            self.assertEqual(set(data), {"fr", "en"})
            for lang in ("fr", "en"):
                expected = {
                    k: v
                    for k, v in ui.PANEL_STRINGS[lang].items()
                    if k.startswith(prefix)
                }
                self.assertEqual(
                    data[lang],
                    expected,
                    f"{path.name} {lang}: parité exacte rompue",
                )
                other = "admin." if prefix == "parent." else "parent."
                self.assertFalse(any(k.startswith(other) for k in data[lang]))
            referenced = set(re.findall(r't\["([^"]+)"\]', source))
            self.assertTrue(referenced, path.name)
            for key in sorted(referenced):
                with self.subTest(file=path.name, key=key):
                    self.assertTrue(key.startswith(prefix), key)
                    self.assertIn(key, ui.PANEL_STRINGS["fr"])
                    self.assertIn(key, ui.PANEL_STRINGS["en"])
            # Toutes les clés littérales t["..."] référencées existent déjà
            # dans ui_strings (vérifié ci-dessus).

    def test_admin_planning_strings_fr_en_reference_consistency(self):
        # Toutes les clés admin planning ajoutées existent FR/EN et sont non vides.
        for lang in ("fr", "en"):
            planning_keys = [
                k
                for k in ui.PANEL_STRINGS[lang]
                if k.startswith("admin.planning.")
            ]
            self.assertGreaterEqual(len(planning_keys), 12, lang)
            for key in planning_keys:
                with self.subTest(lang=lang, key=key):
                    self.assertTrue(ui.PANEL_STRINGS[lang][key].strip())
        admin = ADMIN_JS.read_text(encoding="utf-8")
        for key in ui.PANEL_STRINGS["fr"]:
            if key.startswith("admin.planning."):
                # Chaque clé planning est soit citée littéralement, soit dans
                # un dictionnaire de messages référencé par préfixe.
                if key not in admin:
                    self.assertRegex(
                        admin,
                        r"\"admin\.planning\.\"\s*\+|\"admin\.planning\.",
                        f"préfixe planning non référencé pour {key}",
                    )
                    break


if __name__ == "__main__":
    unittest.main()
