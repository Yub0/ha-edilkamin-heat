"""Tests statiques purs des panneaux parent/admin (JS + panels.py).

Contrat M3 + UI kit Home Assistant (E04-UIKIT) : composants natifs `ha-*`,
tokens `--ha-*`, zéro CSS de carte réinventé, zéro couleur hexadécimale,
zéro emoji, cartes built-in HA via `window.loadCardHelpers().createCardElement`,
allowlist `hass.callService("edilkamin_heat", ...)` inchangée, 0 réseau/plugin.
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
UI_KIT_DOC = INTEGRATION_ROOT / "docs" / "UI_KIT.md"

FORBIDDEN_EMOJIS = "🔥⚠🌡🏠⏹▶📞🛠"
HEX_COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")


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


def _px_values_in_declarations(css: str, prop: str):
    """Return all px fallback values used in ``prop: ...;`` declarations."""
    values = []
    for declaration in re.findall(r"(?m)" + re.escape(prop) + r"\s*:\s*[^;]+;", css):
        values.extend(int(v) for v in re.findall(r"(\d+)px", declaration))
    return values


def _assert_js_ui_kit(testcase: unittest.TestCase, source: str, name: str):
    code = _strip_comments(source)
    # Composants natifs HA.
    for tag in ("ha-card", "ha-icon", "ha-button", "ha-alert", "ha-dialog"):
        with testcase.subTest(file=name, tag=tag):
            testcase.assertIn("<" + tag, code)
    testcase.assertIn("</ha-dialog>", code)
    testcase.assertIn("open", re.search(r"<ha-dialog[^>]*>", code).group(0))
    # Icônes MDI multiples, aucun emoji.
    testcase.assertGreaterEqual(len(re.findall(r"<ha-icon\b", code)), 3)
    testcase.assertGreaterEqual(len(re.findall(r"mdi:[a-z0-9-]+", code)), 6)
    for literal_icon in re.findall(r'icon="([^"$]+)"', code):
        testcase.assertTrue(literal_icon.startswith("mdi:"), literal_icon)
    for icon_value in re.findall(r':\s*"(mdi:[a-z0-9-]+)"', code):
        testcase.assertTrue(icon_value.startswith("mdi:"))
    for char in FORBIDDEN_EMOJIS:
        testcase.assertNotIn(char, source, f"{name}: emoji interdit {char}")
    testcase.assertNotRegex(source, r"[\U0001F300-\U0001FAFF]")
    # Boutons natifs : variantes/apparences/tailles/disabled.
    testcase.assertIn("<ha-button", code)
    for needle in ("variant=", "appearance=", "size=", "disabled"):
        testcase.assertIn(needle, code)
    for allowed in ("brand", "neutral", "danger", "warning"):
        testcase.assertIn(allowed, code)
    for allowed in ("accent", "filled", "outlined", "plain"):
        testcase.assertIn(allowed, code)
    sizes = set(re.findall(r'size="([a-z]+)"', code))
    testcase.assertTrue(sizes)
    testcase.assertLessEqual(sizes, {"l", "xl"}, f"{name}: tailles inconnues {sizes}")
    testcase.assertRegex(code, r"\$\{disabledPart\}|\$\{inputDisabled\}")
    # Alertes natives : les quatre types sémantiques sont utilisés.
    testcase.assertIn("<ha-alert", code)
    testcase.assertRegex(code, r'alert-type="\$\{escapeHtml\(alertType\)\}"|alert-type="(?:info|warning|error|success)"')
    alert_types = set(re.findall(r'alert-type="([a-z]+)"', code))
    alert_types |= set(re.findall(r'alertType\s*=\s*"([a-z]+)"', code))
    testcase.assertLessEqual(
        alert_types, {"error", "warning", "info", "success"},
        f"{name}: type d'alerte inconnu: {alert_types}",
    )
    testcase.assertTrue(
        {"error", "warning", "info", "success"} <= alert_types,
        f"{name}: types d'alerte disponibles incomplets: {alert_types}",
    )
    # Dialogue de confirmation 2 temps natif.
    for needle in (
        'header-title=',
        'slot="primaryAction"',
        'slot="secondaryAction"',
        'data-confirm="yes"',
        'data-confirm="no"',
        'decision !== "yes"',
        "ha-dialog",
        'addEventListener("closed"',
    ):
        testcase.assertIn(needle, code.replace("'", '"'))
    # Tokens de design HA (espacement, rayon, typographie, couleurs, carte).
    for prefix in (
        "--ha-space-",
        "--ha-border-radius-",
        "--ha-font-size-",
        "--ha-color-",
        "--ha-card-",
    ):
        with testcase.subTest(file=name, token=prefix):
            testcase.assertIn(prefix, code)
            if prefix == "--ha-card-":
                testcase.assertIn("--ha-card-border-radius", code)
            else:
                testcase.assertRegex(code, r"var\(" + re.escape(prefix))
    # Pas de CSS de carte/bouton/alerte réinventé, pas de couleur hexadécimale.
    testcase.assertIsNone(HEX_COLOR_RE.search(code), f"{name}: couleur hexadécimale interdite")
    testcase.assertNotIn("background: var(--card-background-color", code)
    testcase.assertNotRegex(code, r"(?m)^\s*\.card\s*\{")
    testcase.assertNotIn("box-shadow:", code)
    testcase.assertNotRegex(code, r"\.confirm-box\s*\{")
    testcase.assertNotRegex(code, r"input\[type=\"number\"\]\s*\{")
    testcase.assertNotIn("mwc-", code, f"{name}: composant mwc-* interdit")
    # Pas de graphique SVG/canvas custom réinventé.
    for needle in ("<svg", "<canvas", "getContext(", "new Chart", "Chart.js"):
        with testcase.subTest(file=name, graph=needle):
            testcase.assertNotIn(needle, code)


class PanelFilesTest(unittest.TestCase):
    def test_js_files_present_non_empty(self):
        for path in JS_FILES:
            with self.subTest(path=path.name):
                self.assertTrue(path.is_file())
                text = path.read_text(encoding="utf-8")
                self.assertGreater(len(text), 5000)
                self.assertIn("class ", text)
                self.assertIn("customElements.define", text)

    def test_namespaced_elements_ids(self):
        parent = PARENT_JS.read_text(encoding="utf-8")
        admin = ADMIN_JS.read_text(encoding="utf-8")
        self.assertIn('customElements.get("edilkamin-parent-panel")', parent)
        self.assertIn('customElements.define("edilkamin-parent-panel"', parent)
        self.assertIn('customElements.get("edilkamin-admin-panel")', admin)
        self.assertIn('customElements.define("edilkamin-admin-panel"', admin)
        self.assertEqual(panels.PARENT_ELEMENT, "edilkamin-parent-panel")
        self.assertEqual(panels.ADMIN_ELEMENT, "edilkamin-admin-panel")


class EmbeddedStringsParityTest(unittest.TestCase):
    def _assert_subset(self, js_file: Path, prefix: str):
        text = js_file.read_text(encoding="utf-8")
        data, _ = _extract_embedded_strings(text)
        self.assertEqual(set(data), {"fr", "en"})
        for lang in ("fr", "en"):
            expected = {
                k: v for k, v in ui.PANEL_STRINGS[lang].items() if k.startswith(prefix)
            }
            actual = {
                k: v for k, v in data[lang].items() if k.startswith(prefix)
            }
            self.assertEqual(
                set(actual),
                set(expected),
                f"{js_file.name} {lang}: clés différentes",
            )
            for key in expected:
                self.assertEqual(
                    actual[key], expected[key], f"{js_file.name} {lang} {key}"
                )
            # Aucune chaîne d'une autre section ne doit fuiter dans ce panneau.
            other_prefix = "admin." if prefix == "parent." else "parent."
            self.assertFalse(any(k.startswith(other_prefix) for k in data[lang]))

    def test_parent_js_strings_parity_with_ui_strings(self):
        self._assert_subset(PARENT_JS, "parent.")

    def test_admin_js_strings_parity_with_ui_strings(self):
        self._assert_subset(ADMIN_JS, "admin.")

    def test_js_referenced_translation_keys_exist(self):
        for path, prefix in ((PARENT_JS, "parent."), (ADMIN_JS, "admin.")):
            source = path.read_text(encoding="utf-8")
            referenced = set(re.findall(r't\["([^"]+)"\]', source))
            self.assertTrue(referenced, path.name)
            for key in sorted(referenced):
                with self.subTest(file=path.name, key=key):
                    self.assertTrue(key.startswith(prefix), key)
                    self.assertIn(key, ui.PANEL_STRINGS["fr"])
                    self.assertIn(key, ui.PANEL_STRINGS["en"])


class NoWriteOrExternalCallsTest(unittest.TestCase):
    FORBIDDEN = (
        r"\bcallWS\b",
        r"\bcall_ws\b",
        r"hass\.callWS",
        r"\bfetch\s*\(",
        r"\bXMLHttpRequest\b",
        r"\bWebSocket\b",
        r"\bEventSource\b",
        r"https?://",
        r"//cdn",
        r"\bimport\s*\(",
        r"\bimport\s+from\b",
        r"\brequire\s*\(",
        r"\bmushroom\b",
        r"\bcard-mod\b",
        r"\bhacs\b",
        r"\bmwc-",
    )

    def test_no_service_call_write_or_external_resource(self):
        for path in JS_FILES:
            code = _strip_comments(path.read_text(encoding="utf-8"))
            for pattern in self.FORBIDDEN:
                with self.subTest(file=path.name, pattern=pattern):
                    self.assertIsNone(
                        re.search(pattern, code, re.I),
                        f"{path.name}: motif interdit {pattern}",
                    )

    def test_call_service_allowlist_only_edilkamin_heat(self):
        parent_services = {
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
        admin_services = {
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
        call_re = re.compile(
            r"hass\.callService\(\s*[\"']([^\"']+)[\"']\s*,\s*[\"']([^\"']+)[\"']",
            re.S,
        )
        for path, allowed in (
            (PARENT_JS, parent_services),
            (ADMIN_JS, admin_services),
        ):
            code = _strip_comments(path.read_text(encoding="utf-8"))
            occurrences = re.findall(r"(?<![\w$])callService\s*\(", code)
            matches = call_re.findall(code)
            with self.subTest(file=path.name):
                self.assertEqual(len(matches), len(occurrences))
                self.assertTrue(matches)
            for domain, service in matches:
                with self.subTest(file=path.name, service=service):
                    self.assertEqual(domain, "edilkamin_heat")
                    self.assertIn(service, allowed)
                    self.assertNotEqual(service, "set_auto_ignite")
            # Aucun champ role / auto_ignite true envoyé au service.
            self.assertNotRegex(code, r"[\"']role[\"']\s*:")
            self.assertNotRegex(code, r"auto_ignite[\"']?\s*:\s*true\b")
            self.assertNotIn("set_auto_ignite", code)
            # Allowlist JS explicite et vérifiée côté client.
            self.assertRegex(code, r"SERVICES\s*=\s*\[")

    def test_call_service_never_on_global_load_only_in_invoke_service(self):
        for path in JS_FILES:
            source = path.read_text(encoding="utf-8")
            code = _strip_comments(source)
            # Aucun appel au chargement global (avant/après la classe).
            class_pos = code.find("class ")
            self.assertNotEqual(class_pos, -1)
            top_level = code[:class_pos]
            self.assertNotRegex(top_level, r"\bcallService\b")
            self.assertNotRegex(top_level, r"_invokeService\b")
            # Tous les callService sont cantonnés à _invokeService.
            invoke_body = _method_body(code, r"  _invokeService\([^)]*\)")
            self.assertIn("callService(", invoke_body)
            self.assertEqual(
                len(re.findall(r"(?<![\w$])callService\s*\(", code)),
                len(re.findall(r"(?<![\w$])callService\s*\(", invoke_body)),
                f"{path.name}: callService hors _invokeService",
            )
            # _invokeService n'est appelé que depuis _run (handler après geste).
            self.assertEqual(
                len(re.findall(r"_invokeService\s*\(", code)),
                2,
                f"{path.name}: _invokeService appelé hors du handler _run",
            )
            run_body = _method_body(code, r"  async _run\([^)]*\)")
            self.assertIn("_invokeService(", run_body)
            for method in (
                r"  constructor\(\)",
                r"  connectedCallback\(\)",
                r"  set hass\([^)]*\)",
                r"  set panel\([^)]*\)",
                r"  render\(\)",
            ):
                body = _method_body(source, method)
                with self.subTest(file=path.name, method=method):
                    self.assertNotIn("callService", body)
                    self.assertNotIn("_invokeService", body)
                    self.assertNotIn("this._run(", body)
            # Le load global des cartes natives ne déclenche aucun service.
            loader_body = _method_body(code, r"  _loadCardHelpers\([^)]*\)")
            self.assertNotIn("callService", loader_body)

    def test_no_innerhtml_with_unescaped_state_data(self):
        allowed_literals = {
            "disabled",
            "ariaDisabled",
            "noteHtml",
            "alertsHtml",
            "body",
            "freshText",
            "readOnlyHtml",
            "incidentHtml",
            "heroHtml",
            "modeHtml",
            "actionsHtml",
            "detailsHtml",
            "dialogHtml",
            "this._renderStatus(t)",
            "this._renderConfirm(t)",
            "this._renderTabs(t)",
        }
        for path in JS_FILES:
            source = path.read_text(encoding="utf-8")
            assignments = re.findall(r"innerHTML\s*=", source)
            self.assertEqual(len(assignments), 1, path.name)
            template = _extract_template_after(source, "shadowRoot.innerHTML =")
            for expr in _top_level_interpolations(template):
                with self.subTest(file=path.name, expr=expr):
                    safe = (
                        expr.startswith("escapeHtml(")
                        or expr.startswith("this._row(")
                        or expr in allowed_literals
                        or re.match(r'^this\._tab === "[a-z]+"$', expr)
                    )
                    self.assertTrue(
                        safe,
                        f"{path.name}: interpolation non échappée dans innerHTML: {expr}",
                    )
        parent = PARENT_JS.read_text(encoding="utf-8")
        admin = ADMIN_JS.read_text(encoding="utf-8")
        # Fragments pré-échappés: vérifier leurs constructeurs (UX v0.5.1).
        self.assertIn("escapeHtml(view.incidentTitle)", parent)
        self.assertIn("escapeHtml(view.incidentHelp)", parent)
        self.assertIn("escapeHtml(view.incidentContact)", parent)
        self.assertIn("escapeHtml(view.stateText)", parent)
        self.assertIn("escapeHtml(view.targetText)", parent)
        self.assertIn("escapeHtml(text)", parent)
        self.assertIn("escapeHtml(consequence)", parent)
        self.assertIn("escapeHtml(question)", parent)
        self.assertIn("escapeHtml(confirmLabel)", parent)
        self.assertIn("escapeHtml(String(manualValue))", parent)
        self.assertIn("escapeHtml(actionLabel)", parent)
        self.assertIn("parent.manual.action", parent)
        self.assertIn('escapeHtml(t["parent.action.cancel"])', parent)
        self.assertIn("escapeHtml(icon)", parent)
        self.assertIn("escapeHtml(label)", parent)
        self.assertIn('escapeHtml(title)', admin)
        self.assertIn('item.title || item.key', admin)
        self.assertIn('escapeHtml(item.severity)', admin)
        self.assertIn('escapeHtml(item.admin_message || "")', admin)
        self.assertIn("escapeHtml(text)", admin)
        self.assertIn('escapeHtml(consequence)', admin)
        self.assertIn("escapeHtml(prepareKey)", admin)
        self.assertIn("escapeHtml(t[labelKey])", admin)
        self.assertIn('escapeHtml(question)', admin)
        self.assertIn("escapeHtml(label)", admin)
        self.assertIn('escapeHtml(t["admin.action.cancel"])', admin)
        self.assertIn("escapeHtml(icon)", admin)
        row_match = re.search(
            r"_row\(label, value\)\s*\{\s*return `([^`]*)`;", admin, re.S
        )
        self.assertIsNotNone(row_match)
        self.assertIn("escapeHtml(label)", row_match.group(1))
        self.assertIn("escapeHtml(value)", row_match.group(1))
        # Toutes les valeurs d'état affichées via _row/_value passent par _row.
        self.assertTrue(admin.count("this._row(") >= 20)

    def test_no_hardcoded_untranslated_parent_text(self):
        source = _strip_comments(PARENT_JS.read_text(encoding="utf-8"))
        template = _extract_template_after(source, "shadowRoot.innerHTML =")
        # Le template ne doit contenir que du CSS, des balises, des symboles et
        # des interpolations escapeHtml(...) / variables; pas de texte en dur.
        stripped = re.sub(r"<style>.*?</style>", "", template, flags=re.S)
        stripped = re.sub(r"<[^>]*>", "", stripped)
        stripped = re.sub(r"\$\{[^}]*\}", "", stripped)
        letters = re.sub(r"[^A-Za-zÀ-ÿ]", "", stripped)
        self.assertEqual(letters, "")


class UIKitNativeElementsTest(unittest.TestCase):
    def test_native_ha_components_and_tokens_used(self):
        sizes = set()
        for path in JS_FILES:
            source = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                _assert_js_ui_kit(self, source, path.name)
            sizes |= set(re.findall(r'size="([a-z]+)"', _strip_comments(source)))
        self.assertEqual(sizes, {"l", "xl"})

    def test_parent_has_ha_selector_manual_form(self):
        source = PARENT_JS.read_text(encoding="utf-8")
        self.assertIn('<ha-selector id="manual-temp"', source)
        self.assertIn('data-manual-input', source)
        configure = _method_body(source, r"  _configureSelector\([^)]*\)")
        for needle in (
            "selector.selector",
            "selector.hass",
            "min: 17",
            "max: 23",
            "step: 1",
            "unit_of_measurement",
            "value-changed",
            "selector.value = value",
            "selector.disabled = !view.actionsEnabled",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, configure)
        # Le changement de valeur ne déclenche aucun service.
        self.assertNotIn("callService", configure)
        self.assertNotIn("_run(", configure)
        # Le bouton d'application manuelle est gaté par parent_actions_enabled.
        self.assertIn('data-action="manual"', source)

    def test_admin_has_ha_forms_reset_authority_sync(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        for form_id, data_name in (
            ("reset-cause-form", "reset_cause"),
            ("authority-form", "authority"),
            ("sync-epoch-form", "sync_epoch"),
        ):
            with self.subTest(form=form_id):
                self.assertIn('id="' + form_id + '"', source)
                self.assertIn('data-admin-form="' + data_name + '"', source)
        configure = _method_body(source, r"  _configureForms\([^)]*\)")
        for needle in (
            "form.hass = this._hass",
            "form.schema = schema",
            "form.data = data",
            "form.computeLabel",
            "form.disabled = !enabled",
            "value-changed",
            'selector: { text: {} }',
            "min: 1600000000",
            "max: 4102444800",
            'value: "shadow"',
            'value: "esp"',
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, configure)
        # Les formulaires admin ne déclenchent aucun service sur value-changed.
        self.assertNotIn("callService", configure)
        self.assertNotIn("_run(", configure)
        for prepare_key in ("reset_alarm", "authority", "sync_time"):
            with self.subTest(prepare_key=prepare_key):
                self.assertIn(
                    'this._adminButton(t, "admin.action.', source
                )
                self.assertRegex(
                    source,
                    r'_adminButton\(t, "admin\.action\.[a-z_]+", "'
                    + prepare_key
                    + r'"',
                )

    def test_builtin_lovelace_cards_via_load_card_helpers(self):
        combined = ""
        for path in JS_FILES:
            source = path.read_text(encoding="utf-8")
            code = _strip_comments(source)
            combined += "\n" + code
            with self.subTest(file=path.name):
                self.assertIn("window.loadCardHelpers", code)
                self.assertIn("loadCardHelpers()", code)
                self.assertIn("createCardElement", code)
                self.assertIn("card.hass = this._hass", code)
                self.assertIn("appendChild(card)", code)
                self.assertIn("_updateNativeCardHass", code)
                self.assertIn('document.createElement("ha-alert")', code)
                self.assertIn('setAttribute("alert-type", "info")', code)
                self.assertIn("alert.textContent = text", code)
                # Sélection d'entité stricte : edilkamin_key + bridge_id exacts.
                finder = _method_body(code, r"  _findEntityId\([^)]*\)")
                self.assertIn("attrs.edilkamin_key !== key", finder)
                self.assertIn("attrs.bridge_id !== bridge", finder)
                self.assertIn("Number.isFinite(Number(raw))", finder)
                self.assertIn("return entityId", finder)
                # Repli traduit si helpers/entités indisponibles.
                self.assertIn("chart.unavailable", code)
                self.assertIn("chart.no_data", code)
                self.assertIn("!helpers || typeof helpers.createCardElement !== \"function\"", code)
        self.assertRegex(combined, r'type:\s*"gauge"')
        self.assertRegex(combined, r'type:\s*"history-graph"')
        self.assertRegex(combined, r'type:\s*"sensor"')
        self.assertRegex(combined, r'graph:\s*"line"')
        self.assertIn("hours_to_show: 24", combined)
        # L'admin monte les trois familles de cartes dans des conteneurs dédiés.
        admin = _strip_comments(ADMIN_JS.read_text(encoding="utf-8"))
        for kind in ('type: "gauge"', 'type: "history-graph"', 'type: "sensor"'):
            self.assertIn(kind, admin)
        self.assertIn('graph: "line"', admin)
        self.assertIn("data-native-card=", admin)
        # Le parent utilise au moins sparkline sensor et gauge conditionnelle.
        parent = _strip_comments(PARENT_JS.read_text(encoding="utf-8"))
        self.assertIn('type: "sensor"', parent)
        self.assertIn('graph: "line"', parent)
        self.assertIn('type: "gauge"', parent)
        self.assertIn("data-native-card=", parent)

    def test_no_custom_card_css_or_hex_or_emoji(self):
        for path in JS_FILES:
            source = path.read_text(encoding="utf-8")
            code = _strip_comments(source)
            with self.subTest(file=path.name):
                self.assertIsNone(HEX_COLOR_RE.search(code))
                self.assertNotIn("mwc-", code)
                for char in FORBIDDEN_EMOJIS:
                    self.assertNotIn(char, source)
                self.assertNotRegex(source, r"[\U0001F300-\U0001FAFF]")
                self.assertNotIn("background: var(--card-background-color", code)
                self.assertNotRegex(code, r"(?m)^\s*\.card\s*\{")
                for plugin in ("mushroom", "card-mod", "hacs"):
                    self.assertNotRegex(code, plugin, re.I)

    def test_ui_kit_doc_present_and_honest_limits(self):
        self.assertTrue(UI_KIT_DOC.is_file(), "docs/UI_KIT.md manquant")
        doc = UI_KIT_DOC.read_text(encoding="utf-8")
        # Normalise retours de ligne + Markdown pour les phrases.
        lower_raw = re.sub(r"\s+", " ", doc.lower())
        lower = re.sub(r"[*`]", "", lower_raw)
        for component in (
            "ha-card",
            "ha-icon",
            "ha-button",
            "ha-alert",
            "ha-dialog",
            "ha-form",
            "ha-selector",
        ):
            with self.subTest(component=component):
                self.assertIn(component, doc)
        for needle in (
            "--ha-space-",
            "--ha-border-radius-",
            "--ha-font-size-",
            "--ha-color-",
            "loadcardhelpers",
            "createcardelement",
            "gauge",
            "history-graph",
            "graph: \"line\"",
            "panel_custom",
            "lovelace",
            "ha-*",
            "pas des api publiques promises",
            "2026.12.3",
            "mushroom",
            "card-mod",
            "hacs",
            "validation visuelle",
        ):
            with self.subTest(needle=needle):
                self.assertTrue(
                    needle in lower_raw or needle in lower,
                    f"docs/UI_KIT.md: mention manquante: {needle}",
                )
        # README renvoie vers docs/UI_KIT.md.
        readme = (INTEGRATION_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("docs/UI_KIT.md", readme)


class ButtonsAndAccessibilityTest(unittest.TestCase):
    def test_parent_actions_visible_and_disabled_by_default(self):
        source = PARENT_JS.read_text(encoding="utf-8")
        template = _extract_template_after(source, "shadowRoot.innerHTML =")
        # Actions rendues par _renderActions et conditionnées par le runtime :
        # le runtime doit fournir parent_actions_enabled === true.
        self.assertIn("parent_actions_enabled === true", source)
        self.assertIn("_actionsEnabled()", source)
        self.assertIn("if (!this._actionsEnabled()) return;", source)
        self.assertNotIn("onclick", source)
        # Les actions M3 sont présentes via des attributs data-action gatés.
        for action in (
            "stop",
            "boost",
            "cancel_boost",
            "cooler",
            "warmer",
            "confort",
            "eco",
            "resume",
            "turn_on",
            "manual",
            "return_program",
        ):
            with self.subTest(action=action):
                self.assertIn(f'data-action="{action}"', source)
        # Les extensions verrouillées ne sont plus rendues sur la surface parent.
        self.assertNotIn('data-action="enable_program"', source)
        self.assertNotIn('data-action="disable_program"', source)
        # Plus de boutons grisés avec motif : actions omises en lecture seule.
        self.assertIn("if (!view.actionsEnabled) return", source)
        self.assertNotIn("parent.actions.disabled_note", source)
        self.assertNotIn("parent.actions.contract_locked", source)
        self.assertNotIn("this._button(", source)
        self.assertIn("_actionButton(", source)
        self.assertIn("const disabled = \"disabled\";", source)
        self.assertIn("""const ariaDisabled = 'aria-disabled="true"';""", source)
        # Le helper _actionButton échappe libellé/icône et n'émet pas de note grisée.
        button_match = re.search(
            r"_actionButton\(t, action, labelKey, variant, appearance\)\s*\{(.*?)\n  \}",
            source,
            re.S,
        )
        self.assertIsNotNone(button_match)
        body = button_match.group(1)
        self.assertIn("escapeHtml(", body)
        self.assertIn("<ha-button", body)
        self.assertIn("<ha-icon", body)
        self.assertNotIn("disabled_note", body)
        self.assertNotIn("contract_locked", body)
        # En lecture seule, mention discrète « Affichage seul », aucune barre d'actions.
        self.assertIn("parent.read_only_short", source)
        self.assertIn('data-confirm="yes"', source)
        self.assertIn('data-confirm="no"', source)
        # Sélecteur manuel natif dans son dialogue conditionnel, borné 17..23.
        self.assertIn('<ha-selector id="manual-temp"', source)
        self.assertIn("min: 17", source)
        self.assertIn("max: 23", source)
        self.assertIn("step: 1", source)
        self.assertIn("contractExtensionsEnabled", source)
        self.assertIn("parent.details.manual", source)
        self.assertIn("parent.manual.confirm_title", source)
        # Confirmation 2 temps native avec verbe d'action (plus de « Confirmer »).
        self.assertIn("needsConfirm", source)
        self.assertIn("_pending", source)
        self.assertIn("parent.action.cancel", source)
        self.assertIn("parent.confirm.stop_title", source)
        self.assertIn("parent.confirm.stop_consequence", source)
        self.assertIn("payload.confirmed = true", source)
        self.assertIn("_onConfirm(decision)", source)
        self.assertIn("ha-dialog", source)
        self.assertNotIn("parent.action.confirm\"", source.replace("'", '"'))
        self.assertNotIn('t["parent.action.confirm"]', source)
        # Nouveaux textes/incidents présents, anciens textes supprimés.
        for key in (
            "parent.action.stop",
            "parent.action.boost",
            "parent.action.boost_cancel",
            "parent.action.manual",
            "parent.action.return_program",
            "parent.action.cancel",
            "parent.action.turn_on",
            "parent.action.resume",
            "parent.confirm.stop_title",
            "parent.incident.help_remote",
            "parent.incident.help_contact",
            "parent.incident.unreachable",
            "parent.incident.safety",
            "parent.details.temperatures",
        ):
            self.assertIn(key, source)
        for old_key in (
            "parent.action.enable_program",
            "parent.action.disable_program",
            "parent.action.confirm\"",
            "parent.actions.disabled_note",
            "parent.actions.enabled_banner",
            "parent.actions.readonly_banner",
            "parent.dialog.consequence",
            "parent.remote_reminder",
            "parent.contact_reminder",
        ):
            normalized = old_key.replace('"', "")
            self.assertNotIn(normalized + '"', source.replace("'", '"'))
        # 5 listeners : actions, confirmation, sélecteur, dialogue, dépliage.
        listeners = re.findall(r"addEventListener\(([^,]*),", source)
        self.assertEqual(len(listeners), 5, listeners)
        self.assertEqual(
            sorted(listeners),
            sorted(
                [
                    '"value-changed"',
                    '"click"',
                    '"click"',
                    '"closed"',
                    '"expanded-changed"',
                ]
            ),
        )
        self.assertIn('querySelectorAll("[data-action]")', source)
        self.assertIn('querySelectorAll("[data-confirm]")', source)
        self.assertIn('querySelector("ha-dialog")', source)
        self.assertIn('querySelectorAll("ha-expansion-panel")', source)
        # Le template principal ne contient que des helpers/HTML échappés.
        self.assertIn("${escapeHtml", template)
        for expr in (
            "${readOnlyHtml}",
            "${incidentHtml}",
            "${heroHtml}",
            "${modeHtml}",
            "${actionsHtml}",
            "${detailsHtml}",
            "${dialogHtml}",
            "${this._renderStatus(t)}",
        ):
            self.assertIn(expr, template)

    def test_admin_actions_gated_by_default_and_no_active_auto_ignite(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        self.assertIn("admin_actions_enabled === true", source)
        self.assertIn("_adminActionsEnabled()", source)
        self.assertIn("if (!this._adminActionsEnabled()) return;", source)
        self.assertIn("disabled aria-disabled=\"true\"", source)
        self.assertIn("const disabledPart = enabled ? \"\" : `${disabledAttr} ${ariaDisabled}`;", source)
        # Boutons admin désactivés par défaut via _adminButton.
        self.assertRegex(
            source,
            r"_adminButton\(t, labelKey, prepareKey, enabled, disabledAttr, ariaDisabled\)\s*\{[^}]*disabledPart",
            re.S,
        )
        for prepare in (
            "safe_on",
            "safe_off",
            "reset_alarm",
            "authority",
            "sync_time",
            "maintenance_on",
            "maintenance_off",
            "reload_diagnostics",
        ):
            with self.subTest(prepare=prepare):
                self.assertIn(f'"{prepare}"', source)
            self.assertRegex(
                source,
                r'_adminButton\(t, "admin\.action\.[a-z_]+", "(?:safe_on|safe_off|reset_alarm|authority|sync_time|maintenance_on|maintenance_off|reload_diagnostics)"',
            )
        # Confirmation 2 temps pour actions dangereuses, bouton verbe d'action.
        for needle in (
            "admin.action.cancel",
            "admin.action.confirm_question",
            'data-confirm="yes"',
            'data-confirm="no"',
            "confirmed: true",
            "_onConfirm(decision)",
            "reset_cause_required",
            "ha-dialog",
            "admin.confirm.safe_on_consequence",
            "escapeHtml(label)",
        ):
            self.assertIn(needle, source)
        self.assertNotIn("admin.dialog.consequence", source)
        self.assertNotIn('t["admin.action.confirm"]', source)
        # auto_ignite affiché verrouillé sans contrôle actif.
        self.assertIn("admin.security.auto_ignite_locked", source)
        self.assertIn("admin.action.auto_ignite_locked", source)
        self.assertNotIn('data-prepare="auto_ignite"', source)
        self.assertNotIn('data-action="auto_ignite"', source)
        self.assertNotIn('name="auto_ignite"', source)
        self.assertNotIn('id="auto_ignite"', source)
        self.assertNotIn("set_auto_ignite", source)
        # Planning M4 verrouillé : motif court + détail replié, pas de publication.
        self.assertIn("admin.action.planning_locked", source)
        self.assertIn("admin.planning.no_edit", source)
        self.assertIn("admin.planning.publish_disabled_detail", source)
        # Listeners limités aux onglets, actions préparées, confirmation,
        # formulaires, dialogue et dépliage des sections.
        listeners = re.findall(r"addEventListener\(([^,]*),", source)
        self.assertEqual(len(listeners), 6, listeners)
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
        for selector in (
            'querySelectorAll("[data-tab]")',
            'querySelectorAll("[data-prepare]")',
            'querySelectorAll("[data-confirm]")',
            'querySelector("ha-dialog")',
        ):
            self.assertIn(selector, source)
        self.assertNotIn("callWS", source)
        self.assertIn("/api/diagnostics/config_entry/", source)
        self.assertIn("encodeURIComponent(entryId)", source)
        # Formulaire admin natif et téléchargement conservé.
        self.assertIn("<ha-form", source)
        for data_form in ("reset_cause", "authority", "sync_epoch"):
            self.assertIn(f'data-admin-form="{data_form}"', source)

    def test_parent_typography_and_theme_variables(self):
        source = PARENT_JS.read_text(encoding="utf-8")
        style = re.search(r"<style>(.*?)</style>", source, re.S)
        self.assertIsNotNone(style)
        css = style.group(1)
        # Fallbacks px des tokens : texte >= 20 px, cibles >= 56 px (parent).
        font_sizes = _px_values_in_declarations(css, "font-size")
        self.assertTrue(font_sizes)
        self.assertGreaterEqual(min(font_sizes), 20, font_sizes)
        self.assertRegex(
            css, r"font-size:\s*var\(--ha-font-size-[a-z0-9-]+,\s*\d+px\)"
        )
        heights = _px_values_in_declarations(css, "min-height")
        self.assertTrue(heights)
        self.assertGreaterEqual(min(heights), 56, heights)
        self.assertRegex(
            css, r"min-height:\s*var\(--ha-button-min-height,\s*56px\)"
        )
        for prefix in (
            "--ha-space-",
            "--ha-border-radius-",
            "--ha-font-size-",
            "--ha-color-",
            "--ha-card-",
        ):
            if prefix == "--ha-card-":
                self.assertIn("--ha-card-border-radius", css)
            else:
                self.assertRegex(css, r"var\(" + re.escape(prefix))
        self.assertIn("grid-template-columns: 1fr", css)
        self.assertIn("aria-label", source)
        self.assertIn('role="main"', source)
        self.assertIn('role="status"', source)
        self.assertIn('aria-live="polite"', source)
        self.assertIn("aria-disabled", source)
        self.assertIn("aria-pressed", source)
        # Télécommande uniquement en incident, plus de rappel permanent.
        self.assertNotIn("parent.remote_reminder", source)
        self.assertIn("parent.incident.help_remote", source)
        self.assertIn("télécommande", source.lower())
        self.assertIn("remote control", source.lower())

    def test_admin_theme_variables_and_touch_targets(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        style = re.search(r"<style>(.*?)</style>", source, re.S)
        self.assertIsNotNone(style)
        css = style.group(1)
        heights = _px_values_in_declarations(css, "min-height")
        self.assertTrue(heights)
        self.assertGreaterEqual(min(heights), 48, heights)
        for prefix in (
            "--ha-space-",
            "--ha-border-radius-",
            "--ha-font-size-",
            "--ha-color-",
            "--ha-card-",
        ):
            if prefix == "--ha-card-":
                self.assertIn("--ha-card-border-radius", css)
            else:
                self.assertRegex(css, r"var\(" + re.escape(prefix))
        self.assertIn("grid-template-columns: 1fr", css)
        self.assertIn('role="tablist"', source)
        self.assertIn("aria-selected", source)
        self.assertIn('role="tabpanel"', source)
        self.assertIn('role="main"', source)
        self.assertIn('aria-label', source)
        self.assertIn('role="status"', source)
        self.assertIn('aria-live="polite"', source)


class PanelsMetadataTest(unittest.TestCase):
    def test_panel_specs_parent_and_admin_require_admin(self):
        specs = panels.panel_specs("322707E4", entry_id="entry-1")
        self.assertEqual(len(specs), 2)
        parent = next(s for s in specs if s["webcomponent_name"] == panels.PARENT_ELEMENT)
        admin = next(s for s in specs if s["webcomponent_name"] == panels.ADMIN_ELEMENT)
        self.assertIs(parent["require_admin"], False)
        self.assertIs(admin["require_admin"], True)
        for spec in specs:
            self.assertTrue(spec["url_path"])
            self.assertIn("322707e4", spec["url_path"])
            self.assertTrue(spec["url_path"].startswith("edilkamin-heat-"))
            self.assertIn(panels.STATIC_URL_PATH, spec["module_url"])
            self.assertNotIn("http://", spec["module_url"])
            self.assertNotIn("https://", spec["module_url"])
            self.assertEqual(
                set(spec["config"]),
                {
                    "bridge_id",
                    "entry_id",
                    "parent_actions_enabled",
                    "admin_actions_enabled",
                    "admin_planning_enabled",
                    "parent_contact",
                },
            )
            self.assertIs(spec["config"]["parent_actions_enabled"], False)
            self.assertIs(spec["config"]["admin_actions_enabled"], False)
            self.assertIs(spec["config"]["admin_planning_enabled"], False)
            self.assertEqual(spec["config"]["bridge_id"], "322707E4")
            self.assertEqual(spec["config"]["entry_id"], "entry-1")
            self.assertIs(spec["embed_iframe"], False)

    def test_panel_specs_actions_flags_disabled_by_default_and_strict_true(self):
        default = panels.panel_specs("322707E4", entry_id="entry-1")
        for spec in default:
            self.assertIs(spec["config"]["parent_actions_enabled"], False)
            self.assertIs(spec["config"]["admin_actions_enabled"], False)
            self.assertIs(spec["config"]["admin_planning_enabled"], False)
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
        forged = panels.panel_specs(
            "322707E4",
            entry_id="entry-1",
            parent_actions_enabled="true",  # type: ignore[arg-type]
            admin_actions_enabled=1,  # type: ignore[arg-type]
            admin_planning_enabled="true",  # type: ignore[arg-type]
        )
        for spec in forged:
            self.assertIs(spec["config"]["parent_actions_enabled"], False)
            self.assertIs(spec["config"]["admin_actions_enabled"], False)
            self.assertIs(spec["config"]["admin_planning_enabled"], False)

    def test_panel_paths_isolated_per_bridge(self):
        a = panels.panel_specs("AAAAAAAA")
        b = panels.panel_specs("BBBBBBBB")
        self.assertEqual(
            set(s["url_path"] for s in a) & set(s["url_path"] for s in b), set()
        )
        self.assertEqual(panels.parent_panel_path("AABB"), "edilkamin-heat-parent-aabb")
        self.assertEqual(panels.admin_panel_path("AABB"), "edilkamin-heat-admin-aabb")

    def test_source_passes_require_admin_true_for_admin_panel(self):
        source = (PACKAGE_DIR / "panels.py").read_text(encoding="utf-8")
        self.assertIn("require_admin=True", source)
        self.assertIn("require_admin=False", source)
        tree = ast.parse(source)
        # Aucun import homeassistant au niveau module (imports paresseux seulement).
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotEqual(node.module.split(".")[0], "homeassistant")

    def test_admin_js_contains_admin_tabs_and_download(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        for key in (
            "admin.tab.diagnostic",
            "admin.tab.planning",
            "admin.tab.security",
            "admin.diag.download",
            "admin.planning.readonly_note",
            "admin.security.auto_ignite_reason",
            "admin.security.lock_parent_actions",
            "admin.security.lock_admin_planning",
            "admin.security.lock_safe_reset_admin",
        ):
            self.assertIn(key, source)
        # Aucune donnée sensible statique (URL/token/téléphone).
        self.assertNotIn("contact_phone", source)
        self.assertNotIn("contact_name", source)
        self.assertNotIn("notify_service", source)


if __name__ == "__main__":
    unittest.main()
