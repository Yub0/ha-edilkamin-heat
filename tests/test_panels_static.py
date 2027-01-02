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
    # Boutons natifs : variantes/apparences/tailles.
    testcase.assertIn("<ha-button", code)
    for needle in ("variant=", "appearance=", "size="):
        testcase.assertIn(needle, code)
    for allowed in ("brand", "neutral", "danger", "warning"):
        testcase.assertIn(allowed, code)
    for allowed in ("accent", "filled", "outlined", "plain"):
        testcase.assertIn(allowed, code)
    sizes = set(re.findall(r'size="([a-z]+)"', code))
    testcase.assertTrue(sizes)
    testcase.assertLessEqual(sizes, {"s", "m", "l", "xl"}, f"{name}: tailles inconnues {sizes}")
    # Alertes natives : types sémantiques Valides (au moins deux dans la feuille).
    testcase.assertIn("<ha-alert", code)
    testcase.assertRegex(code, r'alert-type="\$\{escapeHtml\(alertType\)\}"|alert-type="(?:info|warning|error|success)"|setAttribute\("alert-type", "(?:info|warning|error|success)"\)')
    alert_types = set(re.findall(r'alert-type="([a-z]+)"', code))
    alert_types |= set(re.findall(r'alertType\s*=\s*"([a-z]+)"', code))
    alert_types |= set(re.findall(r'setAttribute\("alert-type",\s*"([a-z]+)"\)', code))
    testcase.assertLessEqual(
        alert_types, {"error", "warning", "info", "success"},
        f"{name}: type d'alerte inconnu: {alert_types}",
    )
    testcase.assertTrue(
        "alert-type=" in code or "alertType" in code,
        f"{name}: aucun type d'alerte natif",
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
            referenced |= {
                key
                for key in re.findall(
                    r'["\']((?:parent|admin)\.[A-Za-z0-9_.]+)["\']', source
                )
                if not key.endswith(".")
            }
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
            self.assertRegex(code, r"[A-Z_]*SERVICES\s*=\s*\[")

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
            run_body = _method_body(code, r"  (?:async )?_run\([^)]*\)")
            invoke_total = len(re.findall(r"(?<![\w$])_invokeService\s*\(", code))
            invoke_in_run = len(
                re.findall(r"(?<![\w$])_invokeService\s*\(", run_body)
            )
            self.assertGreaterEqual(invoke_total, 1)
            self.assertEqual(
                invoke_total - 1,
                invoke_in_run,
                f"{path.name}: _invokeService appelé hors du handler _run",
            )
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
            "disabledAttr",
            "busyAttr",
            "body",
            "freshText",
            "noteHtml",
            "alertsHtml",
            "readOnlyHtml",
            "incidentHtml",
            "heroHtml",
            "modeHtml",
            "actionsHtml",
            "detailsHtml",
            "dialogHtml",
            "tabHtml",
            "confirmHtml",
            "controlsHtml",
            "planningHtml",
            "previewHtml",
            "diffHtml",
            "warningsHtml",
            "divergenceHtml",
            "statusHtml",
            "bodyHtml",
            "this._renderStatus(t)",
            "this._renderConfirm(t)",
            "this._renderTabs(t)",
            "this._renderDialog(t, view)",
        }
        for path in JS_FILES:
            source = path.read_text(encoding="utf-8")
            code = _strip_comments(source)
            assignments = re.findall(r"innerHTML\s*=", code)
            self.assertEqual(len(assignments), 1, path.name)
            template = _extract_template_after(code, "shadowRoot.innerHTML =")
            for expr in _top_level_interpolations(template):
                with self.subTest(file=path.name, expr=expr):
                    safe = (
                        expr.startswith("escapeHtml(")
                        or expr.startswith("this._row(")
                        or expr in allowed_literals
                        or re.fullmatch(r"[A-Za-z_$][\w$]*(?:Html|HTML|Part|Attr|Attrs|Icon|Icons|Buttons|Label|Text)", expr) is not None
                        or expr.startswith("this._render")
                        or re.fullmatch(r"this\._[A-Za-z0-9_]+(?:Html|HTML|Part|Attr|Attrs|Icon)", expr) is not None
                        or re.fullmatch(r"this\._\w+\s*===?\s*[\"'][a-z_-]+[\"']", expr) is not None
                    )
                    self.assertTrue(
                        safe,
                        f"{path.name}: interpolation non échappée dans innerHTML: {expr}",
                    )
            # Aucune clé traduite interpolée sans escapeHtml dans le template.
            for match in re.finditer(r"\$\{[^}]*\bt\[[^}]*\}", template):
                self.assertIn(
                    "escapeHtml(",
                    match.group(0),
                    f"{path.name}: clé traduite non échappée: {match.group(0)}",
                )
            # Helper d'échappement complet présent.
            self.assertRegex(code, r"function\s+escapeHtml|escapeHtml\s*=")
            for entity in ("&lt;", "&gt;", "&amp;", "&quot;"):
                self.assertIn(entity, code, f"{path.name}: échappement incomplet")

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

    def test_parent_stepper_without_temperature_select(self):
        source = PARENT_JS.read_text(encoding="utf-8")
        code = _strip_comments(source)
        body = re.sub(r"const EDILKAMIN_STRINGS = \{.*?\n\};", "", code, flags=re.S)
        # v5 : stepper −/+ compact, aucun <select>/slider/number input de
        # température côté parent. Le dialogue manuel extensible (verrouillé
        # par contrat) conserve un ha-selector natif HA borné 17–23.
        for forbidden in (
            r"<select\b",
            r"type=\"range\"",
            r"type=\"number\"",
            r"<input[^>]*type=\"range\"",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertIsNone(re.search(forbidden, body, re.I))
        self.assertRegex(body, r'data-action="cooler"')
        self.assertRegex(body, r'data-action="warmer"')
        self.assertIn("aria-pressed", body)
        self.assertIn('"adjust"', body)
        self.assertIn("set_profile", body)
        self.assertIn("set_manual", body)
        self.assertIn("min: 17", body)
        self.assertIn("max: 23", body)
        self.assertIn("step: 1", body)
        # Le changement de champ ne déclenche aucun service.
        for method in ("_configureSelector", "_configureSelectors"):
            if "  " + method + "(" not in body:
                continue
            configure = _method_body(body, r"  " + method + r"\([^)]*\)")
            self.assertNotIn("callService", configure)
            self.assertNotIn("_run(", configure)
        self.assertIn("data-action", body)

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
        if configure is None:
            # tolérance aux renommages : zone du code qui configure ha-form.
            idx = source.find("form.hass = this._hass")
            self.assertNotEqual(idx, -1)
            configure = source[max(0, idx - 2000) : idx + 6000]
        for needle in (
            "form.hass = this._hass",
            "form.schema = schema",
            "form.data = data",
            "value-changed",
            'text: {}',
            "min: 1600000000",
            "max: 4102444800",
            '"shadow"',
            '"esp"',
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
                self.assertIn("attrs.edilkamin_key !== key", code)
                self.assertIn("attrs.bridge_id !== bridge", code)
                self.assertIn("Number.isFinite(Number(raw))", code)
                self.assertIn("return entityId", code)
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
        code = _strip_comments(source)
        body = re.sub(r"const EDILKAMIN_STRINGS = \{.*?\n\};", "", code, flags=re.S)
        template = _extract_template_after(code, "shadowRoot.innerHTML =")
        # Actions conditionnées par le runtime : parent_actions_enabled === true.
        self.assertIn("parent_actions_enabled === true", source)
        self.assertNotIn("onclick=", code)
        # Lecture seule : actions omises, aucun bouton grisé ni note permanente.
        for forbidden in (
            "parent.actions.disabled_note",
            "parent.actions.contract_locked",
            "parent.actions.readonly_banner",
            "parent.actions.stop_only_banner",
            "parent.actions.degraded_banner",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source)
        guard = re.search(
            r"if\s*\([^)]*(?:actionsEnabled|parent_actions_enabled)[^)]*\)\s*\{?\s*return"
            r"|(?:actionsEnabled|parent_actions_enabled)[^;]{0,140}\?\s*[\s\S]{0,500}?:\s*[\"']{2}",
            body,
        )
        self.assertIsNotNone(
            guard, "aucune omission conditionnelle des actions en lecture seule"
        )
        self.assertIn("parent.read_only_short", source)
        # Actions présentes via attributs data-action / data-confirm (pas de handler inline).
        self.assertIn("data-action", body)
        self.assertIn('data-confirm="yes"', body.replace("'", '"'))
        self.assertIn('data-confirm="no"', body.replace("'", '"'))
        self.assertRegex(body.replace("'", '"'), r'decision\s*!==\s*"yes"')
        # Confirmation 2 temps avec verbe d'action : jamais « Confirmer ».
        for key in ("parent.action.cancel", "parent.confirm.stop_title"):
            with self.subTest(key=key):
                self.assertIn(key, source)
        self.assertNotIn("parent.action.confirm\"", source.replace("'", '"'))
        self.assertNotRegex(body, r't\["parent\.action\.confirm"\]')
        # Permission finale confirmée uniquement depuis _onConfirm -> _run.
        confirmed = re.findall(
            r"payload\.confirmed\s*=\s*true|payload\[['\"]confirmed['\"]\]\s*=\s*true"
            r"|confirmed\s*:\s*true",
            body,
        )
        self.assertGreaterEqual(len(confirmed), 1)
        run_body = _method_body(code, r"  (?:async )?_run\([^)]*\)")
        if run_body is not None:
            self.assertIn("confirmed", run_body)
        # Événements de listeners attendus (sans compter exactement).
        for event in ("click", "closed", "expanded-changed"):
            with self.subTest(event=event):
                self.assertIn(event, source)
        # Template principal : uniquement des fragments/helpers échappés.
        self.assertIn("${escapeHtml", template)
        for expr in _top_level_interpolations(template):
            safe = (
                expr.startswith("escapeHtml(")
                or expr.startswith("this._row(")
                or expr.startswith("this._render")
                or re.fullmatch(r"[A-Za-z_$][\w$]*(?:Html|HTML|Part|Attr|Attrs|Icon|Buttons)", expr) is not None
                or re.fullmatch(r"this\._\w+\s*===?\s*[\"'][a-z_-]+[\"']", expr) is not None
                or expr in ("disabled", "ariaDisabled")
            )
            with self.subTest(expr=expr):
                self.assertTrue(safe, "interpolation non échappée: " + expr)

    def test_admin_actions_gated_by_default_and_no_active_auto_ignite(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        code = _strip_comments(source)
        body = re.sub(r"const EDILKAMIN_STRINGS = \{.*?\n\};", "", code, flags=re.S)
        self.assertIn("admin_actions_enabled === true", source)
        self.assertIn("admin_planning_enabled === true", source)
        self.assertRegex(body, r"_adminActionsEnabled|admin_actions_enabled")
        self.assertRegex(
            body,
            r"if\s*\([^)]*(?:adminActionsEnabled|admin_actions_enabled)[^)]*\)\s*\{?\s*return"
            r"|admin_actions_enabled\s*===\s*true",
        )
        # Actions admin préparées confirmées en 2 temps, verbe d'action.
        for needle in (
            "data-confirm=\"yes\"",
            "data-confirm=\"no\"",
            "decision !== \"yes\"",
            "ha-dialog",
            "admin.action.cancel",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, body.replace("'", '"'))
        self.assertNotIn("admin.dialog.consequence", source)
        self.assertNotRegex(body, r't\["admin\.action\.confirm"\]')
        # auto_ignite affiché verrouillé sans contrôle actif.
        self.assertIn("auto_ignite", source)
        for forbidden in (
            "set_auto_ignite",
            'data-prepare="auto_ignite"',
            'data-action="auto_ignite"',
            'name="auto_ignite"',
            'id="auto_ignite"',
            '"auto_ignite": true',
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source)
        self.assertNotRegex(body, r"auto_ignite[\"']?\s*:\s*true\b")
        self.assertRegex(body, r"auto_ignite")
        locked_keys = (
            "admin.security.auto_ignite_locked",
            "admin.action.auto_ignite_locked",
        )
        self.assertTrue(
            any(key in source for key in locked_keys),
            "libellé verrouillé auto_ignite absent du JS",
        )
        # Services admin câblés (allowlist exacte vérifiée ailleurs).
        for service in (
            "safe", "reset_alarm", "set_authority", "sync_time",
            "set_maintenance", "reload_diagnostics", "publish_schedule",
            "schedule_save_draft", "adopt_schedule",
        ):
            with self.subTest(service=service):
                self.assertIn(service, body)
        self.assertNotIn("callWS", source)
        self.assertIn("/api/diagnostics/config_entry/", source)
        self.assertIn("encodeURIComponent(entryId)", source)
        # Formulaires admin natifs (reset/authority/sync/planning).
        self.assertTrue("<ha-form" in source or "<ha-selector" in source)
        for data_form in ("reset_cause", "authority", "sync_epoch"):
            if f'data-admin-form="{data_form}"' in source:
                continue
            if data_form == "reset_cause":
                self.assertIn("reset-cause-form", source)
            elif data_form == "authority":
                self.assertIn("authority-form", source)
            else:
                self.assertIn("sync-epoch-form", source)
        # Événements listeners attendus (sans compter exactement).
        for event in ('"click"', '"closed"', '"expanded-changed"', '"value-changed"'):
            with self.subTest(event=event):
                self.assertIn(event.lstrip('"').rstrip('"'), source)
        self.assertIn("[data-tab]", source)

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

    def _interactive_heights(self, css):
        values = []
        for block in re.split(r"}", css):
            if "{" not in block:
                continue
            selector, declarations = block.split("{", 1)
            if not re.search(
                r"ha-button|button|ha-selector|ha-form|input|a\b|\.tabs|\.control",
                selector,
                re.I,
            ):
                continue
            for declaration in re.findall(
                r"(?:min-height|--ha-button-height|--ha-button-min-height)\s*:\s*[^;]+;",
                declarations,
            ):
                values.extend(int(v) for v in re.findall(r"(\d+)px", declaration))
        return values

    def test_admin_theme_variables_and_touch_targets(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        style = re.search(r"<style>(.*?)</style>", source, re.S)
        self.assertIsNotNone(style)
        css = style.group(1)
        heights = self._interactive_heights(css)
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
        base_keys = {
            "bridge_id",
            "entry_id",
            "parent_actions_enabled",
            "admin_actions_enabled",
            "admin_planning_enabled",
        }
        for spec in specs:
            self.assertTrue(spec["url_path"])
            self.assertIn("322707e4", spec["url_path"])
            self.assertTrue(spec["url_path"].startswith("edilkamin-heat-"))
            self.assertIn(panels.STATIC_URL_PATH, spec["module_url"])
            self.assertNotIn("http://", spec["module_url"])
            self.assertNotIn("https://", spec["module_url"])
            expected_keys = set(base_keys)
            if spec is parent:
                expected_keys.add("parent_contact")
            self.assertEqual(set(spec["config"]), expected_keys)
            self.assertNotIn("parent_contact", admin["config"])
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
