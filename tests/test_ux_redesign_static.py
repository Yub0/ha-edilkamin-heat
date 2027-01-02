"""Tests statiques anti-régression UX v0.5.1 (spec refonte UX Edilkamin Heat).

Nouveau fichier ciblé (phase 1) : il ne remplace pas les tests existants mais
verrouille le contrat de la refonte UX :

- chaînes ``ui_strings.py`` FR/EN : parité, zéro phrase bannie, clés
  obligatoires/supprimées, longueurs, ``parent_text_violations() == []`` ;
- alignement canonique ``ui_strings.py`` <-> ``alerts.py`` <-> blocs
  ``EDILKAMIN_STRINGS`` embarqués <-> traductions JSON ;
- copie ``alerts.py`` : titres courts, messages admin bornés, parité FR/EN ;
- panneau parent : hiérarchie thermostat, stepper, Profil, actions max 2,
  incidents uniques, mode manuel conditionnel, lecture seule sans boutons
  désactivés, graphiques natifs différés, accessibilité et invariants de
  sécurité inchangés ;
- panneau admin : onglets accessibles, en-tête compact sans ``ha-alert``,
  sections ``ha-expansion-panel`` repliées, dialogue non détruit au render,
  planning/ sécurité, ``auto_ignite`` verrouillé sans contrôle, allowlist et
  0 réseau ;
- ``docs/UI_KIT.md`` et version 0.5.1 (manifest/pyproject/const/CHANGELOG/README).

Aucun Home Assistant / réseau : imports purs via ``pure_import.load_pure``.
Python 3.9 compatible, style unittest comme les tests existants.
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

ui = load_pure("ui_strings")
alerts = load_pure("alerts")
panels = load_pure("panels")
const = load_pure("const")

FRONTEND_DIR = PACKAGE_DIR / "frontend"
PARENT_JS = FRONTEND_DIR / "edilkamin-parent-panel.js"
ADMIN_JS = FRONTEND_DIR / "edilkamin-admin-panel.js"
JS_FILES = (PARENT_JS, ADMIN_JS)
INTEGRATION_ROOT = PACKAGE_DIR.parents[1]
UI_KIT_DOC = INTEGRATION_ROOT / "docs" / "UI_KIT.md"
TRANSLATIONS_DIR = PACKAGE_DIR / "translations"

FORBIDDEN_EMOJIS = "🔥⚠🌡🏠⏹▶📞🛠"
HEX_COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")

#: Phrases interdites partout dans ``parent.*`` FR/EN et dans ``alerts.py``.
BANNED_PARENT_PHRASES = (
    "en cas de doute",
    "votre fils",
    "appelez le fils",
    "appelez votre fils",
    "le fils",
    "écran ne répond pas",
    "même demain matin",
    "ne redémarrer pas tout seul",
    "ne redémarre pas tout seul",
    "il ne redémarre pas",
    "ne redémarrera pas",
    "ne redémarrera pas tout seul",
    "ne redémarra pas",
    "merci de patienter",
    "aucune information particulière",
    "les commandes sont disponibles",
    "chrono",
    "failsafe",
    "shadow",
    "planner",
    "override",
    "mqtt",
    "hash",
    "payload",
    "gates",
    "retry",
    "publish",
    "auto_ignite",
    "u1",
    "schedule/state",
    "override/set",
    "lecture seule",
    "indisponible — utilisez la télécommande",
    "fonction non disponible",
)

#: Équivalents anglais interdits sur la surface parent (mêmes intentions).
BANNED_PARENT_EN_PHRASES = (
    "in case of doubt",
    "in doubt",
    "your son",
    "call your son",
    "screen does not respond",
    "even tomorrow morning",
    "it will not restart",
    "it won't restart",
    "does not restart by itself",
    "doesn't restart by itself",
    "will not restart by itself",
    "heating stopped for safety",
    "please wait",
    "nothing particular",
    "controls are available",
    "read only",
    "unavailable — use the remote control",
    "feature not available",
    "ou appelez …",
    "ou appelez ...",
    "impossible de joindre",
)

#: Termes banis dans les chaînes JS parent (hors identifiants internes tels
#: que ``payload`` ou ``override_mode`` qui ne sont pas du texte visible).
BANNED_PARENT_JS_PHRASES = (
    "en cas de doute",
    "votre fils",
    "appelez le fils",
    "appelez votre fils",
    "le fils",
    "écran ne répond pas",
    "même demain matin",
    "ne redémarre pas tout seul",
    "il ne redémarre pas",
    "ne redémarrera pas",
    "ne redémarrera pas tout seul",
    "ne redémarra pas",
    "it will not restart",
    "it won't restart",
    "restart by itself",
    "merci de patienter",
    "aucune information particulière",
    "les commandes sont disponibles",
    "failsafe",
    "planner",
    "mqtt",
    "gates",
    "publish",
    "auto_ignite",
    "schedule/state",
    "override/set",
    "lecture seule",
    "indisponible — utilisez la télécommande",
    "fonction non disponible",
)

#: Clés parent explicitement supprimées par la refonte.
ABSENT_PARENT_KEYS = (
    "parent.remote_reminder",
    "parent.contact_reminder",
    "parent.state.safety_call",
    "parent.state.unavailable",
    "parent.action.confirm",
    "parent.action.enable_program",
    "parent.action.disable_program",
    "parent.dialog.title",
    "parent.dialog.consequence",
    "parent.subtitle",
    "parent.subtitle_commands",
    "parent.label.state",
    "parent.label.until",
    "parent.label.messages",
)

#: Nouvelles clés parent et valeurs FR attendues par la spec §6.1/§3.5.
REQUIRED_PARENT_FR = {
    "parent.read_only_short": "Affichage seul",
    "parent.read_only": "Affichage seul",
    "parent.incident.stale": "Les informations ne sont pas à jour.",
    "parent.incident.unreachable": "Le chauffage ne répond pas.",
    "parent.incident.help_remote": "Utilisez la télécommande.",
    "parent.incident.help_contact": "Ou appelez {contact}.",
    "parent.incident.safety": "Le chauffage s'est arrêté.",
    "parent.incident.safety_help": "Utilisez la télécommande.",
    "parent.manual.title": "Chauffage en continu",
    "parent.manual.temperature": "Température",
    "parent.manual.help_dialog": "Le chauffage chauffe sans suivre le programme.",
    "parent.manual.action": "Chauffer à {value}°",
    "parent.manual.confirm_title": "Chauffer à {value}° en continu ?",
    "parent.manual.confirm_body": (
        "Le chauffage chauffe à {value} °C sans suivre le programme."
    ),
    "parent.manual.confirm_action": "Chauffer en continu",
    "parent.details.temperatures": "Températures",
    "parent.details.manual": "Mode manuel",
    "parent.aria.warmer": "Monter de 1 °C",
    "parent.aria.cooler": "Baisser de 1 °C",
    "parent.aria.stop": "Arrêter le chauffage",
    "parent.aria.temperature": "{value} degrés",
    "parent.confirm.stop_title": "Arrêter le chauffage ?",
    "parent.confirm.boost_title": "Plus chaud pendant 2 h ?",
    "parent.confirm.resume_title": "Reprendre le programme ?",
    "parent.confirm.turn_on_title": "Allumer le chauffage ?",
    "parent.confirm.return_program_title": "Revenir au programme ?",
    "parent.confirm.stop_consequence": (
        "Le chauffage s'arrête et reste arrêté jusqu'à ce que vous le relanciez."
    ),
    "parent.confirm.boost_consequence": (
        "Le chauffage reste plus chaud pendant 2 h."
    ),
    "parent.confirm.resume_consequence": (
        "Le chauffage suit à nouveau le programme."
    ),
    "parent.confirm.turn_on_consequence": "Le chauffage suit le programme.",
    "parent.confirm.manual_consequence": (
        "Le chauffage chauffe à {value} °C sans suivre le programme."
    ),
    "parent.confirm.return_program_consequence": (
        "Le chauffage suit à nouveau le programme."
    ),
    "parent.label.room": "Pièce",
    "parent.target.missing": "—",
    "parent.action.boost": "Plus chaud 2 h",
    "parent.action.boost_cancel": "Annuler Plus chaud",
    "parent.action.stop": "Arrêter",
    "parent.state.stopped": "Chauffage arrêté",
}

#: Termes interdits en surface admin (le jargon reste permis dans les sections
#: « Détails techniques », les messages d'erreur et les journaux).
ADMIN_SURFACE_FORBIDDEN = (
    "planner/state",
    "schedule/state",
    "override",
    "shadow",
    "gates",
    "admin_planning",
    "retry",
    "0 publish",
    "u1",
    "g-s3a",
    "mqtt",
    "appuyez sur confirmer",
    "press confirm",
    "ce qui va se passer",
    "what will happen",
    "conséquence",
    "consequence",
    "utilisez la télécommande si besoin",
    "use the remote control if needed",
    "aucune commande n'est envoyée",
    "no command is sent",
)

ADMIN_SURFACE_EXACT_KEYS = (
    "admin.title",
    "admin.readonly",
    "admin.security.title",
    "admin.security.title_active",
    "admin.security.active_note",
    "admin.security.publication_none",
    "admin.security.publication_active",
    "admin.security.publication",
    "admin.security.auto_ignite",
    "admin.security.auto_ignite_locked",
    "admin.security.no_secret",
    "admin.security.ack_note",
    "admin.planning.readonly_note",
    "admin.planning.no_edit",
    "admin.planning.publish_disabled_note",
    "admin.planning.esp_title",
    "admin.planning.draft_title",
    "admin.planning.editor_title",
    "admin.planning.form_title",
    "admin.planning.preview_title",
    "admin.planning.diff_title",
    "admin.planning.valid_status",
    "admin.planning.errors_title",
    "admin.planning.no_draft",
    "admin.planning.diff_none",
    "admin.planning.divergence_banner",
    "admin.diag.title",
    "admin.diag.active_alerts",
    "admin.diag.no_active_alerts",
    "admin.diag.bridge",
    "admin.diag.stove_reachable",
    "admin.diag.freshness",
    "admin.diag.authority",
    "admin.diag.time_valid",
    "admin.diag.planner_state",
    "admin.diag.journal",
    "admin.diag.raw_states",
    "admin.diag.raw_states_note",
    "admin.diag.download",
    "admin.diag.alert_ack",
    "admin.diag.alert_open",
    "admin.security.lock_parent_actions",
    "admin.security.lock_admin_planning",
    "admin.security.lock_safe_reset_admin",
    "admin.security.lock_auto_ignite",
)

#: Allowlists JS contractuelles (inchangées par la refonte).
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


# ---------------------------------------------------------------------------
# Helpers statiques (inspirés de test_panels_static.py sans redondance inutile)
# ---------------------------------------------------------------------------


def _strip_comments(source: str) -> str:
    source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    source = re.sub(r"(?m)^\s*//.*$", "", source)
    return source


def _extract_embedded_strings(source: str):
    match = re.search(r"const EDILKAMIN_STRINGS = (\{.*?\n\});", source, re.S)
    if match is None:
        raise AssertionError("EDILKAMIN_STRINGS absent du JS")
    return json.loads(match.group(1)), match.span()


def _strip_embedded_strings(source: str) -> str:
    return re.sub(r"const EDILKAMIN_STRINGS = \{.*?\n\};", "", source, flags=re.S)


def _method_body(source: str, name: str):
    """Extrait le corps ``{...}`` d'une méthode JS par comptage d'accolades.

    Ignore le contenu des chaînes et des littéraux template (hors
    interpolations ``${...}``), pour rester tolérant à la mise en forme CSS/HTML
    embarquée dans les rendus.
    """
    match = re.search(
        r"(?<![\w$.])" + re.escape(name) + r"\s*\([^)]*\)\s*\{",
        source,
    )
    if match is None:
        return None
    start = match.end()
    index = start
    # Pile : [kind, depth_or_unused, quote]
    stack = [["code", 1, None]]
    length = len(source)
    while index < length:
        kind, depth, quote = stack[-1]
        char = source[index]
        if kind == "code":
            if char in ("'", '"'):
                stack.append(["str", 0, char])
                index += 1
                continue
            if char == "`":
                stack.append(["tpl", 0, "`"])
                index += 1
                continue
            if char == "{":
                stack[-1][1] += 1
                index += 1
                continue
            if char == "}":
                stack[-1][1] -= 1
                index += 1
                if stack[-1][1] == 0:
                    stack.pop()
                    if not stack:
                        return source[start : index - 1]
                continue
            index += 1
            continue
        if kind == "str":
            if char == "\\":
                index += 2
                continue
            if char == quote:
                stack.pop()
            index += 1
            continue
        # template literal
        if char == "\\":
            index += 2
            continue
        if char == "`":
            stack.pop()
            index += 1
            continue
        if char == "$" and index + 1 < length and source[index + 1] == "{":
            stack.append(["code", 1, None])
            index += 2
            continue
        index += 1
    return None


def _js_service_array(source: str, name: str):
    match = re.search(
        r"(?<![\w$])const\s+" + re.escape(name) + r"\s*=\s*\[(.*?)\]\s*;",
        source,
        re.S,
    )
    if match is None:
        raise AssertionError("constante JS absente: " + name)
    return re.findall(r"[\"']([a-z_]+)[\"']", match.group(1))


def _px_values_in_declarations(css: str, props):
    values = []
    for prop in props:
        for declaration in re.findall(
            r"(?m)(?:^|[;{\s])" + re.escape(prop) + r"\s*:\s*[^;]+;", css
        ):
            values.extend(int(v) for v in re.findall(r"(\d+)px", declaration))
    return values


def _style_css(source: str) -> str:
    return "\n".join(re.findall(r"<style>(.*?)</style>", source, re.S))


def _assert_shared_css_and_a11y(testcase: unittest.TestCase, source: str, name: str):
    code = _strip_comments(source)
    css = _style_css(source)
    testcase.assertIsNone(HEX_COLOR_RE.search(code), name + ": couleur hex interdite")
    for char in FORBIDDEN_EMOJIS:
        testcase.assertNotIn(char, source, name + ": emoji interdit " + char)
    testcase.assertNotRegex(source, r"[\U0001F300-\U0001FAFF]")
    testcase.assertNotIn("box-shadow:", code)
    testcase.assertNotRegex(code, r"(?m)^\s*\.card\s*\{")
    testcase.assertNotIn("background: var(--card-background-color", code)
    testcase.assertNotIn("mwc-", code)
    for needle in ("<svg", "<canvas", "getContext(", "new Chart", "Chart.js"):
        testcase.assertNotIn(needle, code)
    for prefix in (
        "--ha-space-",
        "--ha-border-radius-",
        "--ha-font-size-",
        "--ha-color-",
        "--ha-card-",
    ):
        with testcase.subTest(file=name, token=prefix):
            testcase.assertIn(prefix, code)
    testcase.assertIn("--ha-card-border-radius", code)
    testcase.assertIn("grid-template-columns: 1fr", css)
    for plugin in ("mushroom", "card-mod", "hacs"):
        testcase.assertIsNone(re.search(plugin, code, re.I), name + ":" + plugin)
    # Composants natifs HA de base et dialogue 2 temps.
    for tag in ("ha-card", "ha-icon", "ha-button", "ha-dialog"):
        testcase.assertIn("<" + tag, code, name + ":" + tag)
    for needle in (
        'header-title=',
        'slot="primaryAction"',
        'slot="secondaryAction"',
        'data-confirm="yes"',
        'data-confirm="no"',
        "decision !== \"yes\"",
        'addEventListener("closed"',
    ):
        testcase.assertIn(needle, code.replace("'", '"'), name + ":" + needle)


def _assert_no_network_or_plugins(testcase: unittest.TestCase, code: str, name: str):
    forbidden = (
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
    for pattern in forbidden:
        with testcase.subTest(file=name, pattern=pattern):
            testcase.assertIsNone(re.search(pattern, code, re.I))


def _assert_call_service_confined(
    testcase: unittest.TestCase,
    code: str,
    name: str,
    allowlist,
):
    """Invariants sécurité : allowlist, _invokeService, _run, 0 chargement."""
    class_pos = code.find("class ")
    testcase.assertNotEqual(class_pos, -1, name)
    top_level = code[:class_pos]
    testcase.assertNotRegex(top_level, r"\bcallService\b")
    testcase.assertNotRegex(top_level, r"_invokeService\b")

    occurrences = len(re.findall(r"(?<![\w$])callService\s*\(", code))
    matches = re.findall(
        r"callService\(\s*[\"']([^\"']+)[\"']\s*,\s*[\"']([^\"']+)[\"']",
        code,
        re.S,
    )
    testcase.assertTrue(matches, name + ": aucun appel callService")
    testcase.assertEqual(len(matches), occurrences, name + ": callService hors format")
    for domain, service in matches:
        with testcase.subTest(file=name, service=service):
            testcase.assertEqual(domain, "edilkamin_heat")
            testcase.assertIn(service, allowlist)
            testcase.assertNotEqual(service, "set_auto_ignite")
    testcase.assertNotIn("set_auto_ignite", code)
    testcase.assertNotRegex(code, r"[\"']role[\"']\s*:")
    testcase.assertNotRegex(code, r"auto_ignite[\"']?\s*:\s*true\b")

    invoke_body = _method_body(code, "_invokeService")
    testcase.assertIsNotNone(invoke_body, name + ": _invokeService absent")
    testcase.assertIn("callService(", invoke_body)
    inside_calls = len(re.findall(r"(?<![\w$])callService\s*\(", invoke_body))
    testcase.assertEqual(
        occurrences, inside_calls, name + ": callService hors _invokeService"
    )

    run_body = _method_body(code, "_run")
    testcase.assertIsNotNone(run_body, name + ": _run absent")
    # Appels à _invokeService : définition + appels dans _run uniquement.
    invoke_total = len(re.findall(r"(?<![\w$])_invokeService\s*\(", code))
    invoke_inside_run = len(
        re.findall(r"(?<![\w$])_invokeService\s*\(", run_body)
    )
    testcase.assertGreaterEqual(invoke_total, 1)
    testcase.assertEqual(
        invoke_total - 1,
        invoke_inside_run,
        name + ": _invokeService appelé hors _run",
    )

    for method in (
        "constructor",
        "connectedCallback",
        "hass",
        "panel",
        "render",
    ):
        body = _method_body(code, method)
        if body is None:
            continue
        with testcase.subTest(file=name, method=method):
            testcase.assertNotIn("callService", body)
            testcase.assertNotIn("_invokeService", body)
            testcase.assertNotIn("this._run(", body)
    loader_body = _method_body(code, "_loadCardHelpers")
    if loader_body is not None:
        testcase.assertNotIn("callService", loader_body)
        testcase.assertNotIn("_run(", loader_body)


def _assert_deferred_charts(testcase: unittest.TestCase, code: str, name: str):
    """Graphiques natifs montés seulement au premier dépliage."""
    testcase.assertIn("window.loadCardHelpers", code)
    testcase.assertIn("createCardElement", code)
    testcase.assertIn("ha-expansion-panel", code)
    testcase.assertIn("expanded-changed", code)
    # Montage différé : flag/état de dépliage et abonnement à l'ouverture.
    expand_match = re.search(r"expanded-changed", code)
    window = code[max(0, expand_match.start() - 700) : expand_match.end() + 700]
    testcase.assertTrue(
        re.search(
            r"_mountNativeCards|mountNative|_mountChart|charts?Mounted|expanded",
            window,
            re.I,
        ),
        name + ": aucun montage conditionné au dépliage",
    )
    # Le chargement initial (constructor/connectedCallback) ne monte rien.
    for method in ("constructor", "connectedCallback"):
        body = _method_body(code, method)
        if body is None:
            continue
        with testcase.subTest(file=name, method=method):
            testcase.assertNotIn("_mountNativeCards", body)
            testcase.assertNotIn("createCardElement", body)
            testcase.assertNotIn("loadCardHelpers", body)
    render_body = _method_body(code, "render")
    if render_body is not None:
        for match in re.finditer(r"_mountNativeCards\s*\(", render_body):
            context = render_body[max(0, match.start() - 260) : match.end()]
            testcase.assertRegex(
                context,
                r"expanded|_chartsMounted|open|isOpen|chartsOpen",
                name + ": montage des graphiques dans le render initial",
            )


def _surface_admin_keys():
    keys = set()
    for key in ui.PANEL_STRINGS["fr"]:
        if not key.startswith("admin."):
            continue
        if key.startswith(
            (
                "admin.tab.",
                "admin.confirm.",
                "admin.action.",
                "admin.security.actions_",
                "admin.security.gates_",
            )
        ):
            keys.add(key)
        if key.startswith(
            ("admin.planning.save", "admin.planning.adopt", "admin.planning.publish")
        ) and not any(
            marker in key
            for marker in ("detail", "secondary", "rules", "help", "why")
        ):
            keys.add(key)
        if key in ADMIN_SURFACE_EXACT_KEYS:
            keys.add(key)
    return sorted(keys)


def _admin_keys_matching(pattern: str, lang: str = "fr"):
    regex = re.compile(pattern, re.I)
    return [
        key
        for key, value in ui.PANEL_STRINGS[lang].items()
        if key.startswith("admin.") and regex.search(value)
    ]


def _assert_admin_key_referenced(testcase: unittest.TestCase, body: str, key: str):
    testcase.assertIn(
        key,
        body,
        "clé admin non référencée dans le JS: " + key,
    )


# ---------------------------------------------------------------------------
# 1. Chaînes ui_strings.py
# ---------------------------------------------------------------------------


class ParentStringsRedesignTest(unittest.TestCase):
    def test_parity_and_parent_text_violations_empty(self):
        self.assertEqual(ui.parity_violations(), [])
        self.assertEqual(set(ui.FR), set(ui.EN))
        self.assertEqual(ui.parent_text_violations(), [])
        self.assertEqual(ui.parent_text_violations("fr"), [])
        self.assertEqual(ui.parent_text_violations("en"), [])
        self.assertEqual(ui.parent_text_violations(ui.PANEL_STRINGS), [])

    def test_no_banned_phrase_in_any_parent_string(self):
        banned = tuple(p.casefold() for p in BANNED_PARENT_PHRASES) + tuple(
            p.casefold() for p in BANNED_PARENT_EN_PHRASES
        )
        for lang, mapping in ui.PANEL_STRINGS.items():
            for key, value in mapping.items():
                if not key.startswith("parent."):
                    continue
                lower = value.casefold()
                for phrase in banned:
                    with self.subTest(lang=lang, key=key, phrase=phrase):
                        self.assertNotIn(phrase, lower)

    def test_remote_and_contact_only_in_parent_incident_keys(self):
        terms = ("télécommande", "remote control", "appelez", "contact")
        for lang, mapping in ui.PANEL_STRINGS.items():
            for key, value in mapping.items():
                if not key.startswith("parent."):
                    continue
                if key.startswith("parent.incident."):
                    continue
                lower = value.casefold()
                for term in terms:
                    with self.subTest(lang=lang, key=key, term=term):
                        self.assertNotIn(term, lower)
        # Les incidents portent bien l'aide télécommande/contact.
        self.assertIn(
            "télécommande", ui.FR["parent.incident.help_remote"].lower()
        )
        self.assertIn(
            "remote control", ui.EN["parent.incident.help_remote"].lower()
        )
        for lang in ("fr", "en"):
            mapping = ui.PANEL_STRINGS[lang]
            self.assertIn("contact", mapping["parent.incident.help_contact"].lower())

    def test_removed_parent_keys_absent_everywhere(self):
        for lang, mapping in ui.PANEL_STRINGS.items():
            for key in mapping:
                if not key.startswith("parent."):
                    continue
                with self.subTest(lang=lang, key=key):
                    self.assertNotIn(key, ABSENT_PARENT_KEYS)
                    self.assertFalse(key.startswith("parent.messages."))
                    self.assertFalse(key.startswith("parent.actions."))
                    self.assertFalse(
                        key.startswith("parent.action.") and key.endswith("_help")
                    )

    def test_new_parent_keys_present_fr_en(self):
        for lang in ("fr", "en"):
            mapping = ui.PANEL_STRINGS[lang]
            for key in REQUIRED_PARENT_FR:
                with self.subTest(lang=lang, key=key):
                    self.assertIn(key, mapping)
                    self.assertTrue(mapping[key].strip())

    def test_new_parent_french_values(self):
        fr = ui.PANEL_STRINGS["fr"]
        for key, expected in REQUIRED_PARENT_FR.items():
            with self.subTest(key=key):
                self.assertEqual(fr.get(key), expected)

    def test_parent_string_lengths_bounded(self):
        for lang, mapping in ui.PANEL_STRINGS.items():
            for key, value in mapping.items():
                if key.startswith(
                    (
                        "parent.state.",
                        "parent.incident.",
                        "parent.action.",
                        "parent.status.",
                    )
                ):
                    with self.subTest(lang=lang, key=key):
                        self.assertLessEqual(len(value), 110)
                if (
                    key.startswith("parent.confirm.")
                    and key.endswith("_consequence")
                ) or key == "parent.manual.confirm_body":
                    with self.subTest(lang=lang, key=key, kind="consequence"):
                        self.assertLessEqual(len(value), 100)
            if "parent.incident.safety" in mapping and "parent.incident.safety_help" in mapping:
                combined = (
                    mapping["parent.incident.safety"]
                    + " "
                    + mapping["parent.incident.safety_help"]
                )
                with self.subTest(lang=lang, kind="safety_combined"):
                    self.assertLessEqual(len(combined), 110)

    def test_confirmation_titles_are_questions_not_raw_action(self):
        for lang, mapping in ui.PANEL_STRINGS.items():
            titles = [
                (key, value)
                for key, value in mapping.items()
                if key.startswith("parent.confirm.") and key.endswith("_title")
            ]
            titles.append(("parent.manual.confirm_title", mapping.get("parent.manual.confirm_title", "")))
            for key, value in titles:
                with self.subTest(lang=lang, key=key):
                    stripped = value.strip()
                    self.assertTrue(stripped)
                    self.assertIn("?", stripped)
                    self.assertNotIn(stripped.casefold(), {"{action}", "{action} ?", "confirmation"})


class CanonicalAndAlertsCopyTest(unittest.TestCase):
    def test_ui_canonical_parent_messages_exact(self):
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

    def test_old_parent_messages_absent_from_sources(self):
        for path in (
            PACKAGE_DIR / "ui_strings.py",
            PACKAGE_DIR / "alerts.py",
        ):
            text = path.read_text(encoding="utf-8").casefold()
            with self.subTest(file=path.name):
                self.assertNotIn("impossible de joindre", text)
                self.assertNotIn("ou appelez …", text)
                self.assertNotIn("ou appelez ...", text)
                self.assertNotIn("indisponible — utilisez la télécommande", text)
                self.assertNotIn("vous pouvez utiliser la télécommande", text)
                self.assertNotIn("vous pouvez le rallumer avec la télécommande", text)

    def test_ui_incident_parts_compose_canonical_messages(self):
        fr = ui.PANEL_STRINGS["fr"]
        self.assertEqual(
            fr["parent.incident.unreachable"]
            + " "
            + fr["parent.incident.help_remote"],
            ui.PARENT_MESSAGE_UNREACHABLE,
        )
        self.assertEqual(
            fr["parent.incident.safety"]
            + " "
            + fr["parent.incident.safety_help"],
            ui.PARENT_MESSAGE_SECURITY,
        )
        self.assertEqual(fr["parent.incident.stale"], ui.PARENT_MESSAGE_STALE)

    def test_alerts_constants_and_parent_mapping_aligned(self):
        self.assertEqual(
            alerts.PARENT_MESSAGE_UNREACHABLE, ui.PARENT_MESSAGE_UNREACHABLE
        )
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
        if hasattr(ui, "PARENT_MESSAGES"):
            self.assertNotIn("unavailable", ui.PARENT_MESSAGES.get("fr", {}))
            self.assertEqual(
                ui.PARENT_MESSAGES["fr"].get("unreachable"),
                ui.PARENT_MESSAGE_UNREACHABLE,
            )
            self.assertEqual(
                ui.PARENT_MESSAGES["fr"].get("security"),
                ui.PARENT_MESSAGE_SECURITY,
            )
            self.assertEqual(
                ui.PARENT_MESSAGES["fr"].get("stale"), ui.PARENT_MESSAGE_STALE
            )

    def test_alerts_titles_short_without_heating_prefix(self):
        for table in (alerts.ALERT_TITLES, alerts.ALERT_TITLES_EN):
            for key, title in table.items():
                with self.subTest(table=table is alerts.ALERT_TITLES, key=key):
                    self.assertTrue(title.strip())
                    self.assertNotIn("chauffage —", title.casefold())
                    self.assertNotIn("heating —", title.casefold())

    def test_alerts_tables_parity_fr_en(self):
        self.assertEqual(set(alerts.ALERT_TITLES), set(alerts.ALERT_TITLES_EN))
        self.assertEqual(
            set(alerts.ALERT_ADMIN_MESSAGES), set(alerts.ALERT_ADMIN_MESSAGES_EN)
        )
        for table in (
            alerts.ALERT_TITLES,
            alerts.ALERT_TITLES_EN,
            alerts.ALERT_ADMIN_MESSAGES,
            alerts.ALERT_ADMIN_MESSAGES_EN,
        ):
            self.assertEqual(set(table), set(alerts.ALERT_KEYS))

    def test_alerts_admin_messages_short_and_banned_absent(self):
        banned = tuple(p.casefold() for p in BANNED_PARENT_PHRASES)
        for table in (alerts.ALERT_ADMIN_MESSAGES, alerts.ALERT_ADMIN_MESSAGES_EN):
            for key, message in table.items():
                lower = message.casefold()
                with self.subTest(is_fr=table is alerts.ALERT_ADMIN_MESSAGES, key=key):
                    self.assertLessEqual(len(message), 140)
                    self.assertNotIn("utilisez la télécommande si besoin", lower)
                    self.assertNotIn("use the remote control if needed", lower)
                    for phrase in banned:
                        self.assertNotIn(phrase, lower)
        for table in (alerts.ALERT_TITLES, alerts.ALERT_TITLES_EN):
            for key, title in table.items():
                lower = title.casefold()
                for phrase in banned:
                    with self.subTest(is_fr=table is alerts.ALERT_TITLES, key=key, phrase=phrase):
                        self.assertNotIn(phrase, lower)
        fr_messages = " ".join(alerts.ALERT_ADMIN_MESSAGES.values()).casefold()
        en_messages = " ".join(alerts.ALERT_ADMIN_MESSAGES_EN.values()).casefold()
        self.assertLessEqual(fr_messages.count("aucun reset automatique"), 1)
        self.assertLessEqual(en_messages.count("no automatic reset"), 1)
        self.assertLessEqual(fr_messages.count("télécommande"), 2)
        self.assertLessEqual(en_messages.count("remote control"), 2)


# ---------------------------------------------------------------------------
# 2. Parité JS / traductions
# ---------------------------------------------------------------------------


class EmbeddedStringsAndTranslationsParityTest(unittest.TestCase):
    def _assert_prefix_parity(self, js_file: Path, prefix: str):
        text = js_file.read_text(encoding="utf-8")
        data, _ = _extract_embedded_strings(text)
        self.assertEqual(set(data), {"fr", "en"})
        for lang in ("fr", "en"):
            expected = {
                key: value
                for key, value in ui.PANEL_STRINGS[lang].items()
                if key.startswith(prefix)
            }
            actual = {
                key: value for key, value in data[lang].items() if key.startswith(prefix)
            }
            self.assertEqual(set(actual), set(expected), js_file.name + " " + lang)
            self.assertEqual(actual, expected, js_file.name + " " + lang)
            other = "admin." if prefix == "parent." else "parent."
            self.assertFalse(any(key.startswith(other) for key in data[lang]))

    def test_parent_js_embedded_strings_exact_parity(self):
        self._assert_prefix_parity(PARENT_JS, "parent.")

    def test_admin_js_embedded_strings_exact_parity(self):
        self._assert_prefix_parity(ADMIN_JS, "admin.")

    def test_added_v051_keys_present_fr_en(self):
        for key in (
            "parent.manual.edit",
            "admin.diag.alerts_count",
            "admin.planning.publish_disabled_detail",
            "admin.planning.diff_count",
            "admin.planning.draft_in_sync",
            "admin.planning.save_consequence",
            "admin.security.auto_ignite_reason_detail",
            "admin.security.capabilities_summary",
        ):
            with self.subTest(key=key):
                self.assertIn(key, ui.FR)
                self.assertIn(key, ui.EN)
                self.assertTrue(ui.FR[key].strip())
                self.assertTrue(ui.EN[key].strip())

    def test_translations_fr_en_parity_and_contact_labels(self):
        fr = json.loads((TRANSLATIONS_DIR / "fr.json").read_text(encoding="utf-8"))
        en = json.loads((TRANSLATIONS_DIR / "en.json").read_text(encoding="utf-8"))

        def flatten(node, prefix=""):
            out = []
            if isinstance(node, dict):
                for key, value in node.items():
                    out.extend(flatten(value, prefix + "." + key if prefix else key))
            else:
                out.append((prefix, node))
            return out

        fr_items = dict(flatten(fr))
        en_items = dict(flatten(en))
        self.assertEqual(set(fr_items), set(en_items))
        contact_labels = []
        for lang, items in (("fr", fr_items), ("en", en_items)):
            for key, value in items.items():
                if not isinstance(value, str):
                    continue
                lower = value.casefold()
                with self.subTest(lang=lang, key=key):
                    self.assertNotIn("votre fils", lower)
                    self.assertNotIn("your son", lower)
                    if key.endswith("contact_name") or key.endswith("contact_phone"):
                        self.assertTrue(value.strip())
                        self.assertNotIn("fils", lower)
                        contact_labels.append((lang, key, value))
        self.assertTrue(contact_labels, "libellés contact absents des traductions")


# ---------------------------------------------------------------------------
# 3. Panneau parent JS
# ---------------------------------------------------------------------------


class ParentPanelUxTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = PARENT_JS.read_text(encoding="utf-8")
        cls.code = _strip_comments(cls.source)
        cls.body = _strip_embedded_strings(cls.code)
        cls.strings, _ = _extract_embedded_strings(cls.source)
        cls.css = _style_css(cls.source)

    def test_embedded_and_js_no_banned_phrase(self):
        banned = tuple(p.casefold() for p in BANNED_PARENT_PHRASES) + tuple(
            p.casefold() for p in BANNED_PARENT_EN_PHRASES
        )
        for lang in ("fr", "en"):
            for key, value in self.strings[lang].items():
                lower = value.casefold()
                for phrase in banned:
                    with self.subTest(lang=lang, key=key, phrase=phrase):
                        self.assertNotIn(phrase, lower)
        lower_body = self.body.casefold()
        for phrase in BANNED_PARENT_JS_PHRASES:
            with self.subTest(where="js", phrase=phrase):
                self.assertNotIn(phrase, lower_body)

    def test_removed_parent_keys_not_referenced_by_js(self):
        referenced = set(re.findall(r"[\"'](parent\.[^\"']+)[\"']", self.body))
        for key in sorted(referenced):
            with self.subTest(key=key):
                self.assertNotIn(key, ABSENT_PARENT_KEYS)
                self.assertFalse(key.startswith("parent.messages."))
                self.assertFalse(key.startswith("parent.actions."))
                self.assertFalse(
                    key.startswith("parent.action.") and key.endswith("_help")
                )

    def test_stepper_temperature_and_mode_with_aria_pressed(self):
        self.assertIn('"adjust"', self.body)
        self.assertIn("parent.aria.warmer", self.body)
        self.assertIn("parent.aria.cooler", self.body)
        self.assertIn("parent.aria.temperature", self.body)
        self.assertIn("17", self.body)
        self.assertIn("23", self.body)
        self.assertIn("set_profile", self.body)
        self.assertIn("parent.action.confort", self.body)
        self.assertIn("parent.action.eco", self.body)
        self.assertIn("aria-pressed", self.body)
        self.assertIn("parent.action.boost", self.body)
        self.assertIn("parent.action.boost_cancel", self.body)
        self.assertIn("cancel_boost", self.body)
        # Plus chaud / Annuler Plus chaud contextuel (jamais les deux à la fois).
        self.assertRegex(
            self.body,
            r"(?:heatingValue|overrideMode|boostActive|isBoost)[^\n]{0,120}"
            r"[\"']boost[\"']",
        )

    def test_stop_and_contextual_resume_or_turn_on_exclusive(self):
        self.assertIn("parent.action.stop", self.body)
        self.assertIn("parent.aria.stop", self.body)
        self.assertIn("parent.action.resume", self.body)
        self.assertIn("parent.action.turn_on", self.body)
        self.assertIn("turn_on", self.body)
        self.assertIn("resume", self.body)
        exclusive_patterns = (
            r"(?:heatingValue|state|isOff|offState|stopped)[\s\S]{0,260}"
            r"(?:===\s*[\"'](?:off|stopped)[\"']|[\"']off[\"']|[\"']stopped[\"'])"
            r"[\s\S]{0,320}(?:turn_on|resume)",
            r"(?:turn_on|resume)[\s\S]{0,260}(?:heatingValue|state|isOff|offState|stopped)"
            r"[\s\S]{0,200}(?:===\s*[\"'](?:off|stopped)[\"']|\?|if\s*\()",
        )
        self.assertTrue(
            any(re.search(pattern, self.body, re.S) for pattern in exclusive_patterns)
            or re.search(
                r"[\"']turn_on[\"'][\s\S]{0,120}\?[\s\S]{0,120}[\"']resume[\"']",
                self.body,
            )
            or re.search(
                r"[\"']resume[\"'][\s\S]{0,120}\?[\s\S]{0,120}[\"']turn_on[\"']",
                self.body,
            ),
            "aucune sélection exclusive Reprendre/Allumer détectée",
        )

    def test_expansion_panels_and_deferred_native_charts(self):
        self.assertIn("ha-expansion-panel", self.body)
        self.assertIn("expanded-changed", self.body)
        self.assertIn("parent.details.temperatures", self.body)
        self.assertIn("parent.details.manual", self.body)
        _assert_deferred_charts(self, self.body, "parent")
        # Repli local dans le panneau uniquement.
        self.assertIn("chart.unavailable", self.body)
        self.assertIn("chart.no_data", self.body)

    def test_incident_single_alert_and_no_permanent_reminder(self):
        for key in (
            "parent.incident.stale",
            "parent.incident.unreachable",
            "parent.incident.safety",
            "parent.incident.help_remote",
            "parent.incident.help_contact",
        ):
            with self.subTest(key=key):
                self.assertIn(key, self.body)
        self.assertIn("parent.read_only_short", self.body)
        self.assertIn("<ha-alert", self.body)
        # Silence nominal : le template principal ne rend pas d'alerte permanente ;
        # seuls _renderIncident (si incident) et _renderStatus (si retour d'action)
        # produisent un ha-alert.
        template_tail = self.body[self.body.find("shadowRoot.innerHTML") :]
        self.assertNotIn("<ha-alert", template_tail)
        # Pas de carte « À savoir », pas de bandeau permanent, pas de rappel.
        for forbidden in (
            "parent.label.messages",
            "parent.messages.none",
            "parent.actions.enabled_banner",
            "parent.remote_reminder",
            "parent.contact_reminder",
            "parent.actions.readonly_banner",
            "parent.actions.stop_only_banner",
            "parent.actions.degraded_banner",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, self.source)

    def test_read_only_omits_actions_instead_of_disabled_buttons(self):
        self.assertIn("parent_actions_enabled === true", self.source)
        self.assertIn("_actionsEnabled()", self.body)
        self.assertNotIn("parent.actions.disabled_note", self.source)
        self.assertNotIn("parent.actions.contract_locked", self.source)
        # La barre d'actions est conditionnellement omise en lecture seule.
        action_gate = (
            re.search(r"if\s*\(\s*!\s*(?:view\.)?actionsEnabled", self.body)
            or re.search(r"if\s*\(\s*!\s*this\._actionsEnabled\(\)", self.body)
            or re.search(r"if\s*\(\s*!\s*view\.actionsEnabled\s*\)\s*return", self.body)
            or re.search(
                r"(?:view\.)?actionsEnabled\s*\?\s*[\s\S]{0,400}?:\s*[\"']{2}",
                self.body,
            )
        )
        self.assertIsNotNone(
            action_gate,
            "aucune omission conditionnelle de la barre d'actions en lecture seule",
        )
        # Seul « Affichage seul » est rendu hors actions (pas de bouton grisé).
        self.assertIn("parent.read_only_short", self.body)
        actions_body = _method_body(self.body, "_renderActions")
        self.assertIsNotNone(actions_body, "_renderActions absent")
        self.assertIn("return", actions_body)
        # Le mot "disabled" peut être une valeur d'état (`heatingValue === "disabled"`),
        # jamais un attribut disabled/aria-disabled sur les boutons d'action.
        actions_no_state = actions_body.replace('"disabled"', "").replace("'disabled'", "")
        self.assertNotRegex(actions_no_state, r"\bdisabled\b|aria-disabled|disabledPart")
        button_body = _method_body(self.body, "_actionButton")
        if button_body is not None:
            self.assertNotRegex(button_body, r"\bdisabled\b|aria-disabled|disabledPart")
        # Les attributs disabled ne servent qu'aux bornes du stepper (17–23),
        # jamais à une note « indisponible » ou à des actions d'extension.
        hero_body = _method_body(self.body, "_renderHero")
        if hero_body is not None:
            self.assertIn("targetBase <= 17", hero_body)
            self.assertIn("targetBase >= 23", hero_body)
        self.assertNotIn("parent.action.manual_help", self.source)
        self.assertNotIn("fonction non disponible", self.source.casefold())

    def test_manual_mode_conditional_no_greyed_unavailable_button(self):
        self.assertIn("parent.manual.title", self.body)
        self.assertIn("parent.manual.temperature", self.body)
        self.assertIn("parent.manual.confirm_title", self.body)
        self.assertIn("parent.manual.confirm_action", self.body)
        self.assertNotIn("parent.action.manual_help", self.source)
        self.assertNotIn("parent.actions.contract_locked", self.source)
        self.assertNotIn("fonction non disponible", self.source.casefold())
        conditional = (
            re.search(
                r"(?:manualAvailable|manualEnabled|canManual|manualSupported|"
                r"contractExtensionsEnabled|extensionsEnabled|hasManual|"
                r"setManualAvailable)",
                self.body,
            )
            or re.search(
                r"includes\(\s*[\"']set_manual[\"']\s*\)|"
                r"[\"']set_manual[\"'][\s\S]{0,120}includes",
                self.body,
            )
        )
        self.assertIsNotNone(
            conditional,
            "le mode manuel n'est pas conditionné au contrat backend",
        )
        self.assertIn("return_to_program", self.body)

    def test_two_step_confirmation_with_action_verbs(self):
        self.assertIn("needsConfirm", self.body)
        self.assertIn("_pending", self.body)
        self.assertIn("data-confirm=\"yes\"", self.body.replace("'", '"'))
        self.assertIn("data-confirm=\"no\"", self.body.replace("'", '"'))
        self.assertRegex(
            self.body,
            r"payload\.confirmed\s*=\s*true|payload\[[\"']confirmed[\"']\]\s*=\s*true",
        )
        self.assertIn("_onConfirm(decision)", self.body)
        self.assertNotIn("parent.action.confirm\"", self.body)
        self.assertIn("parent.action.cancel", self.body)
        # Le titre de confirmation est une question spécifique, pas « Confirmer ».
        self.assertRegex(
            self.body,
            r"_title|parent\.confirm\.",
            "les titres de confirmation ne sont pas câblés",
        )
        confirm_body = _method_body(self.code, "_onConfirm")
        self.assertIsNotNone(confirm_body)
        self.assertRegex(
            confirm_body,
            r"if\s*\(\s*decision\s*!==\s*[\"']yes[\"']\s*\)",
        )
        run_body = _method_body(self.code, "_run")
        self.assertIsNotNone(run_body)
        self.assertIn("payload.confirmed = true", run_body)
        closed_body = _method_body(self.code, "_onDialogClosed")
        if closed_body is not None:
            self.assertNotIn("_run(", closed_body)
            self.assertNotIn("callService", closed_body)

    def test_parent_security_invariants_unchanged(self):
        _assert_no_network_or_plugins(self, self.body, "parent")
        self.assertIn("parent_actions_enabled === true", self.source)
        self.assertIn("if (!this._actionsEnabled()) return;", self.body)
        services = set(_js_service_array(self.body, "PARENT_SERVICES"))
        self.assertEqual(services, PARENT_SERVICE_ALLOWLIST)
        self.assertNotIn("set_auto_ignite", services)
        self.assertNotIn("auto_ignite", self.source)
        self.assertNotIn("set_auto_ignite", self.source)
        _assert_call_service_confined(
            self, self.body, "parent", PARENT_SERVICE_ALLOWLIST
        )
        # Permission finale : confirmed=true uniquement depuis _onConfirm -> _run.
        self.assertEqual(
            len(
                re.findall(
                    r"payload\.confirmed\s*=\s*true|"
                    r"payload\[[\"']confirmed[\"']\]\s*=\s*true",
                    self.body,
                )
            ),
            1,
        )
        # Sécurité de sélection d'entité par pont (contrat existant).
        finder = _method_body(self.body, "_findEntityId")
        if finder is not None:
            self.assertIn("attrs.edilkamin_key !== key", finder)
            self.assertIn("attrs.bridge_id !== bridge", finder)

    def test_parent_css_a11y_and_typography(self):
        _assert_shared_css_and_a11y(self, self.source, "parent")
        font_sizes = _px_values_in_declarations(self.css, ("font-size",))
        self.assertTrue(font_sizes, "aucun repli px de font-size parent")
        self.assertGreaterEqual(min(font_sizes), 20, font_sizes)
        heights = _px_values_in_declarations(
            self.css, ("min-height", "--ha-button-height")
        )
        self.assertTrue(heights, "aucun repli px de cible parent")
        self.assertGreaterEqual(min(heights), 56, heights)
        self.assertIn('role="main"', self.body)
        self.assertIn('role="status"', self.body)
        self.assertIn('aria-live="polite"', self.body)
        self.assertIn("aria-label", self.body)
        self.assertIn("aria-pressed", self.body)
        self.assertNotIn("parent.remote_reminder", self.source)
        # Télécommande uniquement via les clés parent.incident.* embarquées.
        self.assertIn("parent.incident.help_remote", self.source)


# ---------------------------------------------------------------------------
# 4. Panneau admin JS
# ---------------------------------------------------------------------------


class AdminPanelUxTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = ADMIN_JS.read_text(encoding="utf-8")
        cls.code = _strip_comments(cls.source)
        cls.body = _strip_embedded_strings(cls.code)
        cls.strings, _ = _extract_embedded_strings(cls.source)
        cls.css = _style_css(cls.source)
        cls.admin_fr = {
            key: value
            for key, value in ui.PANEL_STRINGS["fr"].items()
            if key.startswith("admin.")
        }
        cls.admin_en = {
            key: value
            for key, value in ui.PANEL_STRINGS["en"].items()
            if key.startswith("admin.")
        }
        cls.admin_fr_joined = " ".join(cls.admin_fr.values()).casefold()

    def test_surface_copy_no_banned_phrases_or_old_dialog_labels(self):
        for lang in ("fr", "en"):
            for key, value in self.strings[lang].items():
                lower = value.casefold()
                with self.subTest(lang=lang, key=key):
                    for phrase in (
                        "appuyez sur confirmer",
                        "press confirm",
                        "ce qui va se passer",
                        "what will happen",
                        "utilisez la télécommande si besoin",
                        "use the remote control if needed",
                        "0 publish garanti",
                        "impossible de joindre",
                        "ou appelez …",
                        "ou appelez ...",
                    ):
                        self.assertNotIn(phrase, lower)
                    self.assertNotIn(value.strip().casefold(), {"conséquence", "consequence"})
        for lang in ("fr", "en"):
            mapping = ui.PANEL_STRINGS[lang]
            with self.subTest(lang=lang):
                self.assertNotIn("admin.dialog.consequence", mapping)
                self.assertNotIn("admin.action.confirm_help", mapping)
        self.assertNotIn("admin.dialog.consequence", self.body)
        self.assertNotRegex(
            self.body, r"[\"']admin\.action\.confirm[\"']"
        )
        if "admin.action.confirm" in ui.PANEL_STRINGS["fr"]:
            self.assertNotIn(
                ui.PANEL_STRINGS["fr"]["admin.action.confirm"].strip().casefold(),
                {"confirmer", "confirm"},
            )

    def test_admin_surface_keys_contain_no_jargon(self):
        keys = _surface_admin_keys()
        self.assertTrue(keys)
        for lang, mapping in (("fr", ui.PANEL_STRINGS["fr"]), ("en", ui.PANEL_STRINGS["en"])):
            for key in keys:
                if key not in mapping:
                    continue
                lower = mapping[key].casefold()
                for term in ADMIN_SURFACE_FORBIDDEN:
                    with self.subTest(lang=lang, key=key, term=term):
                        self.assertNotIn(term, lower)
        # Statut compact explicite (pas de phrase « aucune commande envoyée »).
        self.assertEqual(ui.PANEL_STRINGS["fr"].get("admin.readonly"), "Lecture seule")
        self.assertEqual(ui.PANEL_STRINGS["en"].get("admin.readonly"), "Read only")
        self.assertEqual(
            ui.PANEL_STRINGS["fr"].get("admin.security.publication_none"),
            "Aucune écriture",
        )
        self.assertIn(
            "1 envoi",
            ui.PANEL_STRINGS["fr"].get("admin.security.active_note", "").casefold(),
        )
        self.assertIn(
            "1 envoi",
            ui.PANEL_STRINGS["fr"]
            .get("admin.security.publication_active", "")
            .casefold(),
        )

    def test_compact_header_no_permanent_alert_readonly_status(self):
        # v5 : statut compact sur une ligne (observation/actif), jamais ha-alert.
        self.assertIn("admin.status.observation_none", self.body)
        self.assertIn("admin.security.active_note", self.body)
        header = _method_body(self.body, "_renderHeader")
        self.assertIsNotNone(header, "_renderHeader absent")
        self.assertNotIn("<ha-alert", header)
        for match in re.finditer(
            r"admin\.status\.observation_none|admin\.security\.active_note",
            self.body,
        ):
            window = self.body[max(0, match.start() - 260) : match.end() + 260]
            with self.subTest(pos=match.start(), text=match.group(0)):
                self.assertNotIn(
                    "<ha-alert",
                    window,
                    "statut d'en-tête rendu en ha-alert permanent",
                )

    def test_tabs_accessibility_and_expansion_state_focus_guard(self):
        self.assertIn('role="tablist"', self.body)
        self.assertIn('role="tab"', self.body)
        self.assertIn('role="tabpanel"', self.body)
        self.assertIn("aria-selected", self.body)
        self.assertIn('role="main"', self.body)
        self.assertIn('role="status"', self.body)
        self.assertIn('aria-live="polite"', self.body)
        self.assertIn("ha-expansion-panel", self.body)
        self.assertIn("expanded-changed", self.body)
        self.assertIn("_expanded", self.body)
        self.assertRegex(
            self.body,
            r"activeElement|\.focus\s*\(|selectionStart|savedFocus|focusKey|restoreFocus",
            "conservation du focus absente",
        )
        guard = re.search(
            r"\b(?:_dialogOpen|_pendingRender|_isDialogOpen|_renderPending|"
            r"_dialogPending|_renderDeferred)\b",
            self.body,
        )
        self.assertIsNotNone(guard, "garde de re-render pendant dialogue absente")
        render_body = _method_body(self.body, "render")
        self.assertIsNotNone(render_body, "render() absent")
        self.assertIn(guard.group(0), render_body)
        closed_body = _method_body(self.body, "_onDialogClosed")
        if closed_body is not None:
            self.assertNotIn("_run(", closed_body)
            self.assertNotIn("callService", closed_body)

    def test_diagnostic_sections_and_deferred_charts(self):
        for needle in (
            "alertes actives",
            "santé du système",
            "graphiques",
            "états bruts",
            "journal",
            "détails techniques",
        ):
            with self.subTest(section=needle):
                self.assertIn(needle, self.admin_fr_joined)
        self.assertTrue(
            any(
                value.strip().casefold() == "aucune alerte"
                for value in self.admin_fr.values()
            ),
            "libellé « Aucune alerte » absent",
        )
        # Les libellés de section sont bien câblés via ui_strings.
        for pattern in (
            r"^Alertes actives$",
            r"Santé du système",
            r"^Graphiques$",
            r"États bruts",
            r"Détails techniques",
        ):
            keys = _admin_keys_matching(pattern)
            self.assertTrue(keys, "clé admin absente pour " + pattern)
            self.assertTrue(
                any(key in self.body for key in keys),
                "aucune clé câblée dans le JS pour " + pattern,
            )
        _assert_deferred_charts(self, self.body, "admin")

    def test_planning_summary_form_actions_details_and_confirmations(self):
        for needle in ("ha-form", "ha-selector"):
            self.assertIn("<" + needle, self.body)
        # Éditeur v5 : champs horaires texte (inputmode numérique) accessibles,
        # stepper température borné 17–23 pas 1, validation live.
        for needle in (
            'data-planning-field=',
            'data-editor="planning"',
            'inputmode="numeric"',
            "aria-invalid",
            "aria-describedby",
            'role="alert"',
        ):
            with self.subTest(planning_editor=needle):
                self.assertIn(needle, self.body.replace("'", '"'))
        self.assertRegex(self.body, r"min\s*:\s*17\b")
        self.assertRegex(self.body, r"max\s*:\s*23\b")
        self.assertRegex(self.body, r"step\s*:\s*1\b")
        self.assertIn('"eco"', self.body)
        self.assertIn("admin_planning_enabled", self.source)
        self.assertIn("_adminPlanningEnabled", self.body)
        self.assertRegex(self.body, r"admin_planning_enabled\s*===\s*true")
        self.assertIn("publishDisabledPart", self.body)
        self.assertRegex(
            self.body,
            r"publishDisabledPart\s*=\s*[^;]*(?:adminPlanning|_adminPlanningEnabled)",
        )
        for key in (
            "admin.planning.save_draft",
            "admin.planning.adopt",
            "admin.planning.publish",
        ):
            with self.subTest(key=key):
                self.assertIn(key, self.body)
        # Détails techniques (hash / schedule state) et règles repliées.
        self.assertIn("hash", self.admin_fr_joined)
        self.assertTrue(
            "schedule/state" in self.admin_fr_joined
            or "admin.planning.schedule_state" in ui.FR
        )
        rules_keys = [
            key
            for key in self.admin_fr
            if key.startswith("admin.planning.")
            and (
                "rules" in key
                or "regles" in key
                or key
                in (
                    "admin.planning.dst_note",
                    "admin.planning.outside_eco_note",
                    "admin.planning.hole_note",
                )
            )
        ]
        self.assertTrue(rules_keys, "section Règles du planning absente")
        self.assertTrue(any(key in self.body for key in rules_keys))
        for note_key in (
            "admin.planning.dst_note",
            "admin.planning.outside_eco_note",
            "admin.planning.hole_note",
        ):
            with self.subTest(note=note_key):
                self.assertNotRegex(
                    self.body,
                    r"<ha-alert[^>]*>\s*\$\{escapeHtml\(t\[\""
                    + re.escape(note_key)
                    + r"\"\]\)\}",
                    "note de planning encore en alerte permanente",
                )
        # Confirmation 2 temps Publier / Adopter avec conséquences courtes.
        for key in (
            "admin.planning.publish_consequence",
            "admin.planning.adopt_consequence",
        ):
            with self.subTest(key=key):
                self.assertIn(key, self.body)
                self.assertIn(key, ui.FR)
                self.assertIn(key, ui.EN)
        fr_publish = ui.FR.get("admin.planning.publish_consequence", "").casefold()
        en_publish = ui.EN.get("admin.planning.publish_consequence", "").casefold()
        fr_adopt = ui.FR.get("admin.planning.adopt_consequence", "").casefold()
        self.assertIn("ancien programme", fr_publish)
        self.assertIn("previous schedule", en_publish)
        self.assertIn("aucun envoi", fr_adopt)
        self.assertNotIn("aucune publication", fr_adopt)
        self.assertIn("admin.planning.publish_consequence", self.body)
        self.assertIn("admin.planning.adopt_consequence", self.body)
        # Rejets normalisés et mapping conservé.
        reject_keys = [
            key
            for key in self.admin_fr
            if key.startswith("admin.planning.reject.")
        ]
        self.assertGreaterEqual(len(reject_keys), 12)
        for key in reject_keys:
            with self.subTest(key=key):
                self.assertIn(key, ui.EN)
                value = ui.FR[key].casefold()
                if "ancien programme" in value:
                    self.assertIn("ancien programme conservé.", value)
                    self.assertNotIn("— ancien programme", value)
        self.assertRegex(self.body, r"admin\.planning\.reject\.")

    def test_planning_form_does_not_trigger_service_on_change(self):
        configure = _method_body(self.body, "_configureForms")
        if configure is not None:
            self.assertNotIn("callService", configure)
            self.assertNotIn("_run(", configure)
            self.assertNotIn("_invokeService", configure)

    def test_planning_reject_mapping_preserved(self):
        self.assertRegex(self.body, r"admin\.planning\.reject\.")
        reject_keys = [
            key
            for key in self.admin_fr
            if key.startswith("admin.planning.reject.")
        ]
        self.assertGreaterEqual(len(reject_keys), 12)

    def test_admin_security_actions_two_step_and_planning_lock(self):
        self.assertIn("admin_actions_enabled === true", self.source)
        self.assertIn("_adminActionsEnabled()", self.body)
        self.assertIn("if (!this._adminActionsEnabled()) return;", self.body)
        self.assertIn("confirmed: true", self.body)
        # confirmed:true uniquement dans _run (jamais render/chargement).
        run_body = _method_body(self.body, "_run")
        self.assertIsNotNone(run_body)
        self.assertEqual(
            len(re.findall(r"confirmed\s*:\s*true", self.body)),
            len(re.findall(r"confirmed\s*:\s*true", run_body)),
        )
        on_confirm = _method_body(self.body, "_onConfirm")
        self.assertIsNotNone(on_confirm)
        self.assertRegex(
            on_confirm,
            r"if\s*\(\s*decision\s*!==\s*[\"']yes[\"']\s*\)",
        )
        self.assertIn("_run(", on_confirm)
        self.assertTrue(
            "admin.planning.no_edit" in self.body
            or "admin.planning.publish_disabled_note" in self.body,
            "motif court de publication désactivée non référencé",
        )
        self.assertIn("admin.planning.publish_disabled_detail", self.body)

    def test_auto_ignite_locked_without_control(self):
        for needle in (
            "set_auto_ignite",
            'data-prepare="auto_ignite"',
            'data-action="auto_ignite"',
            'name="auto_ignite"',
            'id="auto_ignite"',
        ):
            with self.subTest(needle=needle):
                self.assertNotIn(needle, self.source)
        self.assertNotRegex(self.body, r"auto_ignite[\"']?\s*:\s*true\b")
        self.assertNotRegex(self.body, r"<(?:ha-switch|input|select)[^>]*auto_ignite")
        self.assertIn("auto_ignite", self.source)
        locked_keys = (
            "admin.security.auto_ignite_locked",
            "admin.action.auto_ignite_locked",
        )
        self.assertTrue(
            any(key in self.source for key in locked_keys),
            "libellé verrouillé auto_ignite absent du JS",
        )

    def test_admin_allowlist_and_security_invariants(self):
        _assert_no_network_or_plugins(self, self.body, "admin")
        services = set(_js_service_array(self.body, "ADMIN_PANEL_SERVICES"))
        self.assertEqual(services, ADMIN_SERVICE_ALLOWLIST)
        self.assertEqual(len(services), 9)
        self.assertNotIn("set_auto_ignite", services)
        self.assertNotIn("set_capability_flags", services)
        _assert_call_service_confined(
            self, self.body, "admin", ADMIN_SERVICE_ALLOWLIST
        )
        self.assertIn("/api/diagnostics/config_entry/", self.source)
        self.assertIn("admin.diag.download_url", self.body)
        self.assertIn("encodeURIComponent(entryId)", self.body)
        panels_source = (PACKAGE_DIR / "panels.py").read_text(encoding="utf-8")
        self.assertIn("require_admin=True", panels_source)
        self.assertIn("require_admin=False", panels_source)
        self.assertNotIn("0 publish garanti", self.source.casefold())

    def test_admin_forms_and_touch_targets_theme(self):
        configure = _method_body(self.body, "_configureForms")
        if configure is not None:
            for needle in (
                "form.hass = this._hass",
                "form.schema = schema",
                "form.data = data",
                "value-changed",
                "min: 1600000000",
                "max: 4102444800",
                '"shadow"',
                '"esp"',
            ):
                with self.subTest(needle=needle):
                    self.assertIn(needle, configure)
        # Bornes température de l'éditeur planning v5 (stepper + validation).
        self.assertRegex(self.body, r"TEMP_RANGE\s*=\s*\{\s*min:\s*17,\s*max:\s*23,\s*step:\s*1")
        _assert_shared_css_and_a11y(self, self.source, "admin")
        heights = []
        for block in re.split(r"}", self.css):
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
                heights.extend(int(v) for v in re.findall(r"(\d+)px", declaration))
        self.assertTrue(heights, "aucun repli px de cible admin")
        self.assertGreaterEqual(min(heights), 48, heights)
        self.assertIn("<ha-alert", self.body)


# ---------------------------------------------------------------------------
# 5. Documentation UI_KIT et version 0.5.1
# ---------------------------------------------------------------------------


class UiKitDocAndReleaseTest(unittest.TestCase):
    def test_ui_kit_doc_redesign_sections(self):
        self.assertTrue(UI_KIT_DOC.is_file(), "docs/UI_KIT.md manquant")
        raw = UI_KIT_DOC.read_text(encoding="utf-8")
        flat = re.sub(r"\s+", " ", raw).casefold()
        plain = re.sub(r"[*`]", "", flat)
        for needle in (
            "ha-expansion-panel",
            "ha-card",
            "ha-dialog",
            "ha-form",
            "ha-selector",
            "accessib",
            "incident",
            "télécommande",
            "ha-*",
            "loadcardhelpers",
            "createcardelement",
        ):
            with self.subTest(needle=needle):
                self.assertTrue(
                    needle in flat or needle in plain,
                    "docs/UI_KIT.md: mention manquante: " + needle,
                )
        # Règles de copie : incident unique, télécommande uniquement en incident.
        self.assertRegex(plain, r"incident")
        self.assertRegex(plain, r"uniquement|only|jamais")
        self.assertRegex(plain, r"copie|rédaction|voix")
        self.assertRegex(plain, r"chargement différé|différé|premier dépliage|premier déploiement")
        self.assertRegex(plain, r"aria|contraste|clavier")
        self.assertRegex(plain, r"2026\.12\.3|validation visuelle")

    def test_version_0_6_0_everywhere(self):
        self.assertEqual(const.INTEGRATION_VERSION, "0.6.0")
        manifest = json.loads(
            (PACKAGE_DIR / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["version"], "0.6.0")
        pyproject = (INTEGRATION_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('version = "0.6.0"', pyproject)
        changelog = (INTEGRATION_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## [0.6.0]", changelog)
        # Historique conservé.
        self.assertIn("## [0.5.1]", changelog)
        self.assertIn("## [0.5.0]", changelog)
        self.assertIn("0.5.2", changelog)
        self.assertIn("0.5.0", changelog)
        readme = (INTEGRATION_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("0.6.0", readme)
        self.assertIn("0.5.2", readme)


if __name__ == "__main__":
    unittest.main()
