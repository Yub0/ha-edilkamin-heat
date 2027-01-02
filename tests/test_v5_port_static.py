"""Tests statiques du portage v5 (v0.6.0) des panneaux parent/admin.

Contrat testé sans navigateur ni Home Assistant :

- version 0.6.0 partout et entrée CHANGELOG ``[0.6.0]`` (+ historique 0.5.x) ;
- copie parent v5 : messages canoniques exacts, interdiction stricte des
  phrases « ne redémarre(ra) pas », télécommande/contact uniquement en
  ``parent.incident.*``, parité FR/EN (``ui_strings`` + ``ui_strings_parent``
  toléré), alignement ``alerts.py``, parité des chaînes embarquées des JS ;
- fonctionnalités v5 parent : cadran borné 17–23, stepper compact sans select
  température, vues Mix + Thermostat, carte Programme en lecture seule,
  Grand confort local, chargement/démarrage impossible, hors-ligne/périmé,
  affichage seul sans bouton grisé, incidents uniques, dialogues 2 temps ;
- fonctionnalités v5 admin : 3 onglets accessibles, sections repliées,
  Planning deux mondes / poignées Jour-Nuit / validation horaire-DST-17–23 /
  erreurs accessibles / brouillon local vs publié / machine de publication /
  motif de publication désactivée, Sécurité (auto_ignite verrouillé, actions
  groupées, confirmations) ;
- thème/tokens HA uniquement (pas de hex/box-shadow/svg/canvas/emoji), cibles
  tactiles, ``prefers-reduced-motion``, focus visible, aria, zéro réseau/CDN/
  localStorage/getElementById ;
- invariants sécurité : allowlists exactes (11 parent / 9 admin), aucun
  ``set_auto_ignite``/``auto_ignite: true``/champ ``role:``, ``callService``
  uniquement dans ``_invokeService``, ``_invokeService`` uniquement depuis
  ``_run``, jamais au chargement, ``innerHTML`` unique échappé, ``require_admin``,
  flags strict ``=== true``, 0 publish/écriture/climate/plateforme.

Les assertions de fonctionnalités sont volontairement tolérantes aux noms
exacts de méthodes/clés (recherche par valeurs FR/EN et motifs structurels).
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

ui = load_pure("ui_strings")
alerts = load_pure("alerts")
panels = load_pure("panels")
const = load_pure("const")

FRONTEND_DIR = PACKAGE_DIR / "frontend"
PARENT_JS = FRONTEND_DIR / "edilkamin-parent-panel.js"
ADMIN_JS = FRONTEND_DIR / "edilkamin-admin-panel.js"
JS_FILES = (PARENT_JS, ADMIN_JS)
INTEGRATION_ROOT = PACKAGE_DIR.parents[1]
TRANSLATIONS_DIR = PACKAGE_DIR / "translations"

FORBIDDEN_EMOJIS = "🔥⚠🌡🏠⏹▶📞🛠"
HEX_COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")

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

BANNED_RESTART_PHRASES = (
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
    "will not restart on its own",
)


# ---------------------------------------------------------------------------
# Helpers statiques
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


def _extract_template_after(source: str, marker: str) -> str:
    index = source.find(marker)
    if index == -1:
        raise AssertionError(marker + " absent")
    start = source.find("`", index)
    if start == -1:
        raise AssertionError("template introuvable après " + marker)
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


def _style_css(source: str) -> str:
    return "\n".join(re.findall(r"<style>(.*?)</style>", source, re.S))


def _px_values_in_declarations(css: str, props):
    values = []
    for prop in props:
        for declaration in re.findall(
            r"(?m)(?:^|[;{\s])" + re.escape(prop) + r"\s*:\s*[^;]+;", css
        ):
            values.extend(int(v) for v in re.findall(r"(\d+)px", declaration))
    return values


def _norm(text: str) -> str:
    return (
        str(text)
        .replace("\u00a0", " ")
        .replace("\u202f", " ")
        .replace("’", "'")
        .replace("–", "-")
        .casefold()
    )


def _layout_compact(text: str) -> str:
    """Normalise espaces/apostrophes pour comparer de la copie."""
    return re.sub(r"\s+", " ", _norm(text)).strip()


def _keys_matching(lang: str, pattern: str, prefix=None):
    regex = re.compile(pattern, re.I)
    out = []
    for key, value in ui.PANEL_STRINGS[lang].items():
        if prefix is not None and not key.startswith(prefix):
            continue
        if isinstance(value, str) and regex.search(_layout_compact(value)):
            out.append(key)
    return out


def _prefixed_keys_match(pattern: str, prefix=None, lang="fr"):
    return _keys_matching(lang, pattern, prefix=prefix)


def _key_used_in_body(body: str, keys, values=None) -> bool:
    if any(key in body for key in keys):
        return True
    # Clés construites dynamiquement par préfixe ("admin.planning." + ...).
    for key in keys:
        head = key.rsplit(".", 1)[0] + "."
        if head in body:
            return True
    if values:
        flat_body = _layout_compact(body)
        for value in values:
            probe = _layout_compact(value)
            if len(probe) >= 12 and probe in flat_body:
                return True
    return False


def _assert_copy_used(testcase, body, fr_patterns, en_patterns=None, prefix=None, label=""):
    """Vérifie qu'une copie FR existe, a un pendant EN, et est utilisée par le JS."""
    fr_keys = set()
    if isinstance(fr_patterns, str):
        fr_patterns = (fr_patterns,)
    for pattern in fr_patterns:
        fr_keys |= set(_keys_matching("fr", pattern, prefix=prefix))
    testcase.assertTrue(fr_keys, "copie FR absente (%s): %s" % (label, fr_patterns))
    for key in sorted(fr_keys):
        with testcase.subTest(label=label, key=key):
            testcase.assertIn(key, ui.PANEL_STRINGS["en"], "parité EN manquante")
            testcase.assertTrue(ui.PANEL_STRINGS["en"][key].strip())
    en_ok = True
    if en_patterns:
        en_keys = set()
        if isinstance(en_patterns, str):
            en_patterns = (en_patterns,)
        for pattern in en_patterns:
            en_keys |= set(_keys_matching("en", pattern, prefix=prefix))
        en_ok = bool(en_keys)
    testcase.assertTrue(en_ok, "copie EN absente (%s): %s" % (label, en_patterns))
    values = [ui.PANEL_STRINGS["fr"].get(k, "") for k in fr_keys]
    testcase.assertTrue(
        _key_used_in_body(body, fr_keys, values),
        "copie %s non référencée dans le JS: %s" % (label, sorted(fr_keys)[:5]),
    )
    return fr_keys


def _method_body(source: str, name: str):
    """Extrait le corps ``{...}`` d'une méthode JS par comptage d'accolades."""
    match = re.search(
        r"(?<![\w$.])(?:async\s+)?(?:(?:set|get)\s+)?" + re.escape(name) + r"\s*\([^)]*\)\s*\{",
        source,
    )
    if match is None:
        return None
    start = match.end()
    index = start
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


def _all_methods(source: str):
    """Retourne les corps de toutes les méthodes de classe (nom -> corps)."""
    out = {}
    for match in re.finditer(
        r"(?m)^  (?:async\s+)?([A-Za-z_$][\w$]*)\s*\([^)]*\)\s*\{", source
    ):
        name = match.group(1)
        if name in out:
            continue
        body = _method_body(source[max(0, match.start() - 8) :], name)
        if body is not None:
            out[name] = body
    return out


def _service_array(source: str, preferred_names):
    for name in preferred_names:
        match = re.search(
            r"(?<![\w$])const\s+" + re.escape(name) + r"\s*=\s*\[(.*?)\]\s*;",
            source,
            re.S,
        )
        if match is not None:
            return re.findall(r"[\"']([a-z_]+)[\"']", match.group(1)), name
    # Repli : toute constante tableau contenant des services connus.
    candidates = []
    for match in re.finditer(
        r"(?<![\w$])const\s+([A-Z][A-Z0-9_]*SERVICES)\s*=\s*\[(.*?)\]\s*;",
        source,
        re.S,
    ):
        values = re.findall(r"[\"']([a-z_]+)[\"']", match.group(2))
        if values:
            candidates.append((values, match.group(1)))
    if len(candidates) == 1:
        return candidates[0]
    raise AssertionError("tableau de services introuvable: %r" % (preferred_names,))


def _flatten_json(node, prefix=""):
    out = []
    if isinstance(node, dict):
        for key, value in node.items():
            out.extend(_flatten_json(value, prefix + "." + key if prefix else key))
    else:
        out.append((prefix, node))
    return out


def _parent_js_body():
    source = PARENT_JS.read_text(encoding="utf-8")
    code = _strip_comments(source)
    return source, code, _strip_embedded_strings(code)


def _admin_js_body():
    source = ADMIN_JS.read_text(encoding="utf-8")
    code = _strip_comments(source)
    return source, code, _strip_embedded_strings(code)


# ---------------------------------------------------------------------------
# 1. Version 0.6.0 + historique
# ---------------------------------------------------------------------------


class VersionV6Test(unittest.TestCase):
    def test_version_0_6_0_everywhere_and_changelog_entry(self):
        self.assertEqual(const.INTEGRATION_VERSION, "0.6.0")
        manifest = json.loads((PACKAGE_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "0.6.0")
        pyproject = (INTEGRATION_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('version = "0.6.0"', pyproject)
        readme = (INTEGRATION_ROOT / "README.md").read_text(encoding="utf-8")
        changelog = (INTEGRATION_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("0.6.0", readme)
        self.assertIn("## [0.6.0]", changelog)
        # Historique 0.5.x conservé.
        for historical in ("0.5.2", "0.5.1", "0.5.0"):
            with self.subTest(historical=historical):
                self.assertIn(historical, changelog)
        self.assertIn("## [0.5.1]", changelog)
        self.assertIn("## [0.5.0]", changelog)
        # Phase verrouillée inchangée.
        self.assertEqual(const.INTEGRATION_PHASE, "M5-locked-offline")


# ---------------------------------------------------------------------------
# 2. Copie canonique v5 + parité
# ---------------------------------------------------------------------------


class CanonicalCopyV5Test(unittest.TestCase):
    def test_canonical_parent_messages_exact_ui_and_alerts(self):
        expected = {
            "unreachable": "Le chauffage ne répond pas. Utilisez la télécommande.",
            "security": "Le chauffage s'est arrêté. Utilisez la télécommande.",
            "stale": "Les informations ne sont pas à jour.",
        }
        self.assertEqual(ui.PARENT_MESSAGE_UNREACHABLE, expected["unreachable"])
        self.assertEqual(ui.PARENT_MESSAGE_SECURITY, expected["security"])
        self.assertEqual(ui.PARENT_MESSAGE_STALE, expected["stale"])
        self.assertFalse(hasattr(ui, "PARENT_MESSAGE_UNAVAILABLE"))
        self.assertEqual(alerts.PARENT_MESSAGE_UNREACHABLE, expected["unreachable"])
        self.assertEqual(alerts.PARENT_MESSAGE_SECURITY, expected["security"])
        self.assertEqual(ui.PARENT_MESSAGES["fr"], expected)
        self.assertEqual(
            set(alerts.PARENT_MESSAGES),
            {"alarm_active", "uncertain", "bridge_offline"},
        )
        self.assertEqual(
            alerts.PARENT_MESSAGES["alarm_active"], expected["security"]
        )
        self.assertEqual(alerts.PARENT_MESSAGES["uncertain"], expected["security"])
        self.assertEqual(
            alerts.PARENT_MESSAGES["bridge_offline"], expected["unreachable"]
        )
        # Le message sécurité n'invite jamais à rallumer.
        for message in (expected["security"], ui.PARENT_MESSAGES["en"]["security"]):
            low = _norm(message)
            for banned in ("rallumer", "rallumez", "relight", "turn it back on", "turn on"):
                with self.subTest(message=message, banned=banned):
                    self.assertNotIn(banned, low)

    def test_ui_incident_parts_compose_canonical_messages(self):
        fr = ui.PANEL_STRINGS["fr"]
        self.assertEqual(
            fr["parent.incident.unreachable"] + " " + fr["parent.incident.help_remote"],
            ui.PARENT_MESSAGE_UNREACHABLE,
        )
        self.assertEqual(
            fr["parent.incident.safety"] + " " + fr["parent.incident.safety_help"],
            ui.PARENT_MESSAGE_SECURITY,
        )
        self.assertEqual(fr["parent.incident.stale"], ui.PARENT_MESSAGE_STALE)
        for lang in ("fr", "en"):
            mapping = ui.PANEL_STRINGS[lang]
            self.assertEqual(
                mapping["parent.incident.unreachable"]
                + " "
                + mapping["parent.incident.help_remote"],
                ui.PARENT_MESSAGES[lang]["unreachable"],
            )
            self.assertEqual(
                mapping["parent.incident.safety"]
                + " "
                + mapping["parent.incident.safety_help"],
                ui.PARENT_MESSAGES[lang]["security"],
            )
            self.assertEqual(mapping["parent.incident.stale"], ui.PARENT_MESSAGES[lang]["stale"])

    def test_strings_parity_nonempty_and_sections(self):
        self.assertEqual(ui.parity_violations(), [])
        self.assertEqual(set(ui.PANEL_STRINGS), {"fr", "en"})
        self.assertEqual(set(ui.FR), set(ui.EN))
        for lang, mapping in ui.PANEL_STRINGS.items():
            self.assertTrue(any(k.startswith("parent.") for k in mapping))
            self.assertTrue(any(k.startswith("admin.") for k in mapping))
            for key, value in mapping.items():
                with self.subTest(lang=lang, key=key):
                    self.assertIsInstance(value, str)
                    self.assertTrue(value.strip())
                    self.assertTrue(
                        key.startswith("parent.") or key.startswith("admin."), key
                    )
        self.assertEqual(ui.get_strings("fr"), ui.FR)
        self.assertEqual(ui.get_strings("en"), ui.EN)
        self.assertEqual(ui.get_strings("EN-US"), ui.EN)
        js = ui.js_strings_object()
        js["fr"]["parent.title"] = "mutated"
        self.assertNotEqual(ui.FR["parent.title"], "mutated")

    def test_ui_strings_parent_tolerated_and_consistent_if_present(self):
        optional = PACKAGE_DIR / "ui_strings_parent.py"
        if not optional.is_file():
            self.skipTest("ui_strings_parent.py fusionné/supprimé")
        mod = load_pure("ui_strings_parent")
        fr = getattr(mod, "PARENT_FR", None)
        en = getattr(mod, "PARENT_EN", None)
        if fr is None or en is None:
            self.skipTest("ui_strings_parent sans PARENT_FR/PARENT_EN")
        self.assertEqual(set(fr), set(en))
        for lang, mapping in (("fr", fr), ("en", en)):
            self.assertTrue(mapping)
            for key, value in mapping.items():
                with self.subTest(lang=lang, key=key):
                    self.assertTrue(key.startswith("parent."), key)
                    self.assertIsInstance(value, str)
                    self.assertTrue(value.strip())
        # Une fois ui_strings.py composé, les clés parent sont identiques.
        ui_parent_fr = {k: v for k, v in ui.PANEL_STRINGS["fr"].items() if k.startswith("parent.")}
        ui_parent_en = {k: v for k, v in ui.PANEL_STRINGS["en"].items() if k.startswith("parent.")}
        self.assertEqual(fr, ui_parent_fr)
        self.assertEqual(en, ui_parent_en)

    def test_no_false_restart_phrase_in_any_surface(self):
        surfaces = []
        for lang, mapping in ui.PANEL_STRINGS.items():
            for key, value in mapping.items():
                if key.startswith("parent."):
                    surfaces.append(("ui_strings:" + lang + ":" + key, value))
        for table_name in (
            "ALERT_TITLES",
            "ALERT_TITLES_EN",
            "ALERT_ADMIN_MESSAGES",
            "ALERT_ADMIN_MESSAGES_EN",
        ):
            table = getattr(alerts, table_name, {})
            for key, value in table.items():
                surfaces.append(("alerts:" + table_name + ":" + key, value))
        for path in JS_FILES:
            source = path.read_text(encoding="utf-8")
            data, _ = _extract_embedded_strings(source)
            for lang, mapping in data.items():
                for key, value in mapping.items():
                    surfaces.append((path.name + ":" + lang + ":" + key, value))
            surfaces.append((path.name + ":body", _strip_comments(source)))
        for lang in ("fr", "en"):
            data = json.loads(
                (TRANSLATIONS_DIR / (lang + ".json")).read_text(encoding="utf-8")
            )
            for key, value in _flatten_json(data):
                if isinstance(value, str):
                    surfaces.append(("translations:" + lang + ":" + key, value))
        for (label, value), phrase in (
            (item, phrase)
            for item in surfaces
            for phrase in BANNED_RESTART_PHRASES
        ):
            normalized = _norm(value)
            # Les phrases anglaises ne concernent que les surfaces EN, mais la
            # recherche large évite toute réintroduction silencieuse.
            with self.subTest(surface=label, phrase=phrase):
                self.assertNotIn(phrase, normalized)

    def test_remote_contact_call_only_in_parent_incident_keys(self):
        for lang, mapping in ui.PANEL_STRINGS.items():
            for key, value in mapping.items():
                if not key.startswith("parent.") or key.startswith("parent.incident."):
                    continue
                low = _norm(value)
                for term in ("télécommande", "remote control", "appelez", "contact"):
                    with self.subTest(lang=lang, key=key, term=term):
                        self.assertNotIn(term, low)
                with self.subTest(lang=lang, key=key, term="call"):
                    self.assertNotRegex(low, r"\bcall\b")
        for lang, term in (("fr", "télécommande"), ("en", "remote control")):
            mapping = ui.PANEL_STRINGS[lang]
            self.assertIn(term, mapping["parent.incident.help_remote"].casefold())
            self.assertIn(term, mapping["parent.incident.safety_help"].casefold())
        for lang in ("fr", "en"):
            self.assertIn("contact", ui.PANEL_STRINGS[lang]["parent.incident.help_contact"].casefold())

    def test_parent_copy_anti_jargon_and_banned_phrases(self):
        self.assertEqual(ui.parent_text_violations(), [])
        self.assertEqual(ui.parent_text_violations("fr"), [])
        self.assertEqual(ui.parent_text_violations("en"), [])
        banned = (
            "en cas de doute",
            "votre fils",
            "appelez le fils",
            "le fils",
            "écran ne répond pas",
            "même demain matin",
            "merci de patienter",
            "aucune information particulière",
            "lecture seule",
            "indisponible — utilisez la télécommande",
            "fonction non disponible",
            "in case of doubt",
            "your son",
            "read only",
            "please wait",
        )
        for lang, mapping in ui.PANEL_STRINGS.items():
            for key, value in mapping.items():
                if not key.startswith("parent."):
                    continue
                low = _norm(value)
                for phrase in banned:
                    with self.subTest(lang=lang, key=key, phrase=phrase):
                        self.assertNotIn(phrase, low)
        # Garde anti-jargon aveugle aux mots interdits de base.
        expected = {
            "auto", "boost", "override", "latch", "failsafe", "mqtt",
            "hash", "shadow", "firmware", "broker", "payload", "qos",
        }
        self.assertTrue(expected <= set(ui.FORBIDDEN_PARENT_WORDS))
        # « incertain » n'est admis que dans le message d'incident dédié v5.
        for lang, mapping in ui.PANEL_STRINGS.items():
            for key, value in mapping.items():
                if not key.startswith("parent."):
                    continue
                if "incertain" in value.casefold() or "uncertain" in value.casefold():
                    with self.subTest(lang=lang, key=key):
                        self.assertEqual(key, "parent.incident.uncertain")

    def test_embedded_strings_exact_parity_with_ui_strings(self):
        for path, prefix in ((PARENT_JS, "parent."), (ADMIN_JS, "admin.")):
            source = path.read_text(encoding="utf-8")
            data, _ = _extract_embedded_strings(source)
            self.assertEqual(set(data), {"fr", "en"})
            for lang in ("fr", "en"):
                expected = {
                    key: value
                    for key, value in ui.PANEL_STRINGS[lang].items()
                    if key.startswith(prefix)
                }
                with self.subTest(file=path.name, lang=lang):
                    self.assertTrue(expected)
                    self.assertEqual(data[lang], expected)
                other = "admin." if prefix == "parent." else "parent."
                self.assertFalse(any(k.startswith(other) for k in data[lang]))
            # Toutes les clés littérales référencées existent dans ui_strings.
            body = _strip_embedded_strings(_strip_comments(source))
            referenced = set(
                re.findall(r"[\"']((?:parent|admin)\.[A-Za-z0-9_.]+)[\"']", body)
            )
            for key in sorted(referenced):
                if key.endswith("."):
                    continue
                with self.subTest(file=path.name, key=key):
                    self.assertTrue(key.startswith(prefix), key)
                    self.assertIn(key, ui.PANEL_STRINGS["fr"])
                    self.assertIn(key, ui.PANEL_STRINGS["en"])

    def test_js_source_no_banned_copy_or_old_messages(self):
        old_phrases = (
            "vous pouvez utiliser la télécommande",
            "vous pouvez le rallumer avec la télécommande",
            "impossible de joindre",
            "ou appelez …",
            "ou appelez ...",
            "indisponible — utilisez la télécommande",
            "0 publish garanti",
        )
        for path in JS_FILES:
            source = path.read_text(encoding="utf-8")
            normalized = _norm(source)
            for phrase in old_phrases + BANNED_RESTART_PHRASES:
                with self.subTest(file=path.name, phrase=phrase):
                    self.assertNotIn(phrase, normalized)


# ---------------------------------------------------------------------------
# 3. Fonctionnalités parent v5
# ---------------------------------------------------------------------------


class ParentV5FeaturesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.code, cls.body = _parent_js_body()
        cls.strings, _ = _extract_embedded_strings(cls.source)
        cls.css = _style_css(cls.source)
        cls.flags = _layout_compact(cls.body)

    def test_cadran_bounds_17_23_aria_and_states(self):
        self.assertRegex(self.body, r"(?<!\d)17(?!\d)")
        self.assertRegex(self.body, r"(?<!\d)23(?!\d)")
        self.assertRegex(
            self.body,
            r"(?:Math\.(?:min|max)|clamp)\([^)]*\b(?:17|23)\b"
            r"|(?:min|max|minTemp|maxTemp|MIN_TEMP|MAX_TEMP|LIMITE|LIMIT)\w*\s*[:=]\s*(?:17|23)\b"
            r"|(?:<=?|>=?)\s*(?:17|23)\b",
            "bornes 17–23 introuvables (clamp/limites)",
        )
        # ARIA du cadran : rôle image + libellé borné 17–23.
        self.assertRegex(self.body, r'role="img"')
        self.assertRegex(self.body, r"aria-label")
        _assert_copy_used(
            self,
            self.body,
            r"entre 17 et 23",
            r"between 17 and 23",
            prefix="parent.",
            label="aria cadran borné 17–23",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Limite atteinte|limite atteinte",
            r"limit reached|limit",
            prefix="parent.",
            label="limite bornes cadran",
        )
        # États Arrêté et Plus chaud.
        _assert_copy_used(
            self,
            self.body,
            r"Arrêté|arrêté|arrêt",
            r"Stopped|stopped|off",
            prefix="parent.",
            label="état arrêté",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Plus chaud",
            r"Warmer|warmer|Extra heat|Boost",
            prefix="parent.",
            label="Plus chaud",
        )
        for token in ("stopped", "boost"):
            self.assertIn(token, self.body)
        # État arrêté : le cadran affiche l'icône power/sans chiffre de consigne.
        self.assertRegex(
            self.body,
            r"(?is)stopped[\s\S]{0,1200}(?:power|aria-hidden|Chauffage arrêté|arrêt)",
            "état arrêté non câblé",
        )
        # Cadran 270° / 7 repères / bornes visibles.
        self.assertTrue(
            "270" in self.body or "17°" in self.body or "23°" in self.body,
            "repères/arc du cadran absents",
        )
        self.assertIn("17°", self.body)
        self.assertIn("23°", self.body)
        tick_array = re.search(r"tickAngles\s*=\s*\[([^\]]+)\]", self.body)
        self.assertIsNotNone(tick_array, "7 repères du cadran absents")
        self.assertEqual(len(re.findall(r"\d+", tick_array.group(1))), 7)

    def test_stepper_compact_no_temperature_select(self):
        # Le thermostat parent n'utilise ni <select>, ni slider/number input :
        # le stepper −/+ est l'unique réglage de température du panneau.
        # (Le dialogue manuel extensible peut conserver un ha-selector natif HA.)
        for forbidden in (
            r"<select\b",
            r"type=\"range\"",
            r"type=\"number\"",
            r"<input[^>]*type=\"range\"",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertIsNone(
                    re.search(forbidden, self.body, re.I),
                    "select/slider température interdit côté parent",
                )
        self.assertRegex(self.body, r'data-action="cooler"')
        self.assertRegex(self.body, r'data-action="warmer"')
        # Stepper −/+ et modes Confort/Éco avec aria-pressed.
        self.assertIn("aria-pressed", self.body)
        self.assertIn("set_profile", self.body)
        self.assertIn("adjust", self.body)
        self.assertTrue(
            "warmer" in self.body or "cooler" in self.body or "stepUp" in self.body or "increment" in self.body
        )
        _assert_copy_used(
            self,
            self.body,
            r"Confort",
            r"Comfort|Day",
            prefix="parent.",
            label="Confort",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Éco",
            r"Eco|Night",
            prefix="parent.",
            label="Éco",
        )
        # Plus chaud / Annuler Plus chaud contextuels.
        self.assertIn("cancel_boost", self.body)
        _assert_copy_used(
            self,
            self.body,
            r"Annuler Plus chaud",
            r"Cancel warmer|Cancel boost|Stop warmer",
            prefix="parent.",
            label="Annuler Plus chaud",
        )

    def test_mix_and_thermostat_views(self):
        self.assertRegex(self.body, r"(?i)\bmix\b")
        self.assertRegex(self.body, r"(?i)thermostat")
        self.assertRegex(
            self.body,
            r"data-action=\"view-|data-view|data-mode|setView|switchView"
            r"|\b_tab\b|this\._tab\s*=|view\s*===?\s*[\"']mix"
            r"|_view\b|currentView|activeView|viewMode",
            "sélecteur de vue Mix/Thermostat absent",
        )
        for needle in (
            'role="tablist"',
            'role="tab"',
            'role="tabpanel"',
            "aria-selected",
            "tabindex",
            "onkeydown",
            "ArrowRight",
            "ArrowLeft",
            "Home",
            "End",
        ):
            with self.subTest(parent_tabs=needle):
                self.assertIn(needle, self.body)
    def test_programme_card_read_only_parent(self):
        _assert_copy_used(
            self,
            self.body,
            r"Programme",
            r"Programme|Schedule",
            prefix="parent.",
            label="carte Programme",
        )
        # Lecture seule : aucun service de publication/planning côté parent.
        for forbidden in (
            "publish_schedule",
            "schedule_save_draft",
            "adopt_schedule",
            "schedule/set",
            "planning_publish",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, self.body)
        for forbidden in (
            r"<ha-form\b",
            r"type=\"time\"",
            r"<input[^>]*type=\"time\"",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertIsNone(re.search(forbidden, self.body, re.I))

    def test_grand_confort_local_toggle_without_service(self):
        _assert_copy_used(
            self,
            self.body,
            r"Grand confort",
            r"comfort|confort",
            prefix="parent.",
            label="Grand confort",
        )
        self.assertRegex(
            self.body,
            r"(?i)comfort|confort",
            "toggle Grand confort absent",
        )
        self.assertRegex(
            self.body,
            r"classList\.(?:toggle|add|remove)|toggleAttribute|data-comfort|:host\(\[comfort\]|_comfort\b|comfortMode|grandConfort",
            "activation locale Grand confort absente",
        )
        self.assertNotIn("set_comfort", self.body)
        self.assertNotIn("grand_confort", self.body)

    def test_loading_and_boot_error_states(self):
        self.assertIn("aria-busy", self.body)
        self.assertRegex(self.body, r"(?i)skeleton|squelette|aria-busy")
        _assert_copy_used(
            self,
            self.body,
            r"Chargement|Connexion au chauffage|Lecture du programme|Synchronisation",
            r"Loading|Connect|Reading|Sync",
            prefix="parent.",
            label="étapes de chargement",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Démarrage impossible|Impossible",
            r"Could not start|Unable to|Boot failed|Startup failed",
            prefix="parent.",
            label="démarrage impossible",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Réessayer",
            r"Try again|Retry",
            prefix="parent.",
            label="Réessayer",
        )
        # Le squelette de chargement n'affiche aucun chiffre de consigne.
        self.assertRegex(
            self.body,
            r"(?is)(?:loading|skeleton)[\s\S]{0,900}(?:aria-busy|skeleton)"
            r"|aria-busy[\s\S]{0,900}(?:loading|skeleton)",
            "branche chargement/squelette non câblée avec aria-busy",
        )
        for match in re.finditer(r"aria-busy", self.body):
            around = self.body[max(0, match.start() - 400) : match.end() + 400]
            self.assertNotRegex(
                around,
                r"targetText|tempText|roomText|température\s*:\s*\$\{",
                "chiffre interpolé dans la coquille de chargement",
            )

    def test_offline_stale_and_read_only_without_greyed_buttons(self):
        # Connectivité partagée : libellés disponibles FR/EN (parent/Planning/Admin).
        for lang, patterns in (
            ("fr", (r"Hors-ligne", r"Périmé|pas à jour", r"Poêle injoignable|ne répond pas")),
            ("en", (r"Offline", r"Stale|not up to date", r"Stove unreachable|not responding")),
        ):
            for pattern in patterns:
                with self.subTest(lang=lang, pattern=pattern):
                    self.assertTrue(_keys_matching(lang, pattern))
        _assert_copy_used(
            self,
            self.body,
            r"Hors-ligne|ne répond pas|indisponible",
            r"Offline|not respond|unavailable",
            prefix="parent.",
            label="hors-ligne",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Périmé|pas à jour",
            r"Stale|out of date|not up to date",
            prefix="parent.",
            label="périmé",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Poêle injoignable|poêle ne répond pas|ne répond pas",
            r"Stove unreachable|stove.*not respond|not responding",
            prefix="parent.",
            label="poêle injoignable",
        )
        self.assertIn("parent_actions_enabled === true", self.source)
        _assert_copy_used(
            self,
            self.body,
            r"Affichage seul",
            r"Display only|Read only|View only",
            prefix="parent.",
            label="affichage seul",
        )
        for forbidden in (
            "parent.actions.disabled_note",
            "parent.actions.contract_locked",
            "parent.actions.readonly_banner",
            "parent.remote_reminder",
            "parent.contact_reminder",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, self.source)
        # Les actions sont conditionnellement omises en lecture seule.
        guard = re.search(
            r"if\s*\([^)]*(?:actionsEnabled|parent_actions_enabled)[^)]*\)\s*\{?\s*return"
            r"|(?:actionsEnabled|parent_actions_enabled)[^;]{0,120}\?\s*[\s\S]{0,500}?:\s*[\"']{2}",
            self.body,
        )
        self.assertIsNotNone(
            guard, "aucune omission conditionnelle des actions en affichage seul"
        )
        for token in ("offline", "stale"):
            self.assertIn(token, self.body.lower())

    def test_single_honest_incident_no_duplicate(self):
        for key in (
            "parent.incident.stale",
            "parent.incident.unreachable",
            "parent.incident.safety",
            "parent.incident.help_remote",
            "parent.incident.help_contact",
        ):
            with self.subTest(key=key):
                self.assertIn(key, self.body)
        template = _extract_template_after(self.body, "shadowRoot.innerHTML =")
        self.assertNotIn(
            "<ha-alert",
            template,
            "alerte d'incident rendue en dur dans le template principal",
        )
        # Un seul rendu d'incident (pas de double alerte empilée).
        incident_blocks = re.findall(
            r"parent\.incident\.(?:stale|unreachable|safety)", self.body
        )
        self.assertGreaterEqual(len(incident_blocks), 3)
        self.assertNotRegex(
            self.body,
            r"<ha-alert[^>]*>[\s\S]{0,400}<ha-alert",
            "deux ha-alert incidents empilés",
        )
        # Le message sécurité n'invite pas à rallumer.
        for key in ("parent.incident.safety", "parent.state.safety"):
            if key in ui.FR:
                self.assertNotIn("rallumer", _norm(ui.FR[key]))
                self.assertNotIn("rallumez", _norm(ui.FR[key]))

    def test_two_step_dialogs_action_verbs(self):
        self.assertIn("<ha-dialog", self.body)
        for needle in (
            "data-confirm=\"yes\"",
            "data-confirm=\"no\"",
            "decision !== \"yes\"",
            "header-title=",
            "slot=\"primaryAction\"",
            "slot=\"secondaryAction\"",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.body.replace("'", '"'))
        # Le libellé de confirmation est un verbe d'action, jamais « Confirmer ».
        for lang in ("fr", "en"):
            for key, value in ui.PANEL_STRINGS[lang].items():
                if not key.startswith("parent."):
                    continue
                if key.endswith("confirm_action") or ".action.confirm" in key:
                    with self.subTest(lang=lang, key=key):
                        self.assertNotIn(
                            _layout_compact(value),
                            {"confirmer", "confirm", "ok", "oui", "yes"},
                        )
        for key in ("parent.action.cancel", "parent.confirm.stop_title"):
            self.assertIn(key, self.body)
        # Permission finale confirmée uniquement dans _run.
        confirmed_assign = re.findall(
            r"payload\.confirmed\s*=\s*true|payload\[[\"']confirmed[\"']\]\s*=\s*true"
            r"|confirmed\s*:\s*true",
            self.body,
        )
        self.assertGreaterEqual(len(confirmed_assign), 1)
        run_body = _method_body(self.body, "_run")
        self.assertIsNotNone(run_body, "_run absent")
        self.assertIn("confirmed", run_body)
        # Aucun contournement du dialogue : jamais d'appel direct à la
        # confirmation « yes ».
        self.assertNotRegex(
            self.body,
            r"_onConfirm\s*\(\s*[\"']yes[\"']\s*\)",
            "confirmation simulée sans clic utilisateur",
        )


# ---------------------------------------------------------------------------
# 4. Fonctionnalités admin v5
# ---------------------------------------------------------------------------


class AdminV5FeaturesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.code, cls.body = _admin_js_body()
        cls.strings, _ = _extract_embedded_strings(cls.source)
        cls.css = _style_css(cls.source)

    def test_three_tabs_roles_keyboard_and_collapsed_sections(self):
        for needle in ("role=\"tablist\"", "role=\"tab\"", "role=\"tabpanel\"", "aria-selected"):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.body)
        _assert_copy_used(
            self,
            self.body,
            r"Diagnostic",
            r"Diagnostic",
            prefix="admin.",
            label="onglet Diagnostic",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Planning",
            r"Planning|Schedule",
            prefix="admin.",
            label="onglet Planning",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Sécurité",
            r"Security",
            prefix="admin.",
            label="onglet Sécurité",
        )
        # Clavier tablist : flèches + Home/End (roving tabindex).
        self.assertRegex(self.body, r"keydown")
        self.assertRegex(self.body, r"ArrowRight|ArrowLeft|ArrowDown|ArrowUp")
        self.assertRegex(self.body, r"tabindex")
        # Sections repliées par défaut via ha-expansion-panel natif.
        self.assertIn("ha-expansion-panel", self.body)
        self.assertIn("expanded-changed", self.body)
        self.assertRegex(
            self.body,
            r"expanded|openSections|_expanded|collapsed|sectionState",
            "état de repliage des sections absent",
        )
        self.assertGreaterEqual(
            len(re.findall(r"ha-expansion-panel", self.body)), 2,
            "plusieurs sections repliées attendues",
        )

    def test_planning_two_worlds_and_linked_day_night_handles(self):
        _assert_copy_used(
            self,
            self.body,
            r"Chauffe maintenant",
            r"Heating now|Warm now|Heating|Now",
            prefix="admin.",
            label="monde Chauffe maintenant",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Programme",
            r"Schedule|Programme",
            prefix="admin.",
            label="monde Programme",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Début du Jour",
            r"Day start|Start of Day|Start",
            prefix="admin.",
            label="poignée Début du Jour",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Fin du Jour",
            r"Day end|End of Day|End",
            prefix="admin.",
            label="poignée Fin du Jour",
        )
        _assert_copy_used(
            self,
            self.body,
            r"\bNuit\b",
            r"\bNight\b",
            prefix="admin.",
            label="Nuit liée",
        )
        # Poignées solidaires : dayStart/dayEnd pilotent la Nuit liée.
        self.assertRegex(
            self.body,
            r"dayStart|day_start|jourStart|jour_start|startMinutes|slotStart",
        )
        self.assertRegex(
            self.body,
            r"dayEnd|day_end|jourEnd|jour_end|endMinutes|slotEnd",
        )
        self.assertRegex(self.body, r"(?:night|nuit)\w*", re.I)
        self.assertRegex(self.body, r"nuitStart|nuit_start|nightStart|night_start", re.I)

    def test_planning_validation_hours_dst_17_23_and_accessible_errors(self):
        _assert_copy_used(
            self,
            self.body,
            r"02:00|02:59|changement d'heure|heure d'été",
            r"02:00|02:59|daylight|DST|clock change",
            prefix="admin.",
            label="erreur DST",
        )
        _assert_copy_used(
            self,
            self.body,
            r"04:00|4\s*h",
            r"04:00|4:00|4\s*h",
            prefix="admin.",
            label="borne début Jour 04:00",
        )
        _assert_copy_used(
            self,
            self.body,
            r"12:00|12\s*h",
            r"12:00|12\s*h",
            prefix="admin.",
            label="borne fin matin 12:00",
        )
        self.assertRegex(self.body, r"\b17\b")
        self.assertRegex(self.body, r"\b23\b")
        self.assertRegex(self.body, r"min\s*:\s*17|min=\"17\"|\bMIN_TEMP\w*\s*=\s*17")
        self.assertRegex(self.body, r"max\s*:\s*23|max=\"23\"|\bMAX_TEMP\w*\s*=\s*23")
        # Erreurs de champ accessibles : aria-invalid, aria-describedby, role=alert.
        for needle in ("aria-invalid", "aria-describedby", "role=\"alert\""):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.body)
        self.assertRegex(self.body, r"\.focus\s*\(", "focus premier champ invalide absent")
        _assert_copy_used(
            self,
            self.body,
            r"corriger",
            r"correct|fix",
            prefix="admin.",
            label="résumé d'erreur à corriger",
        )
        self.assertTrue(
            "fieldErrors" in self.body or "errors[" in self.body or "errors." in self.body
            or "invalid" in self.body.lower(),
            "état d'erreurs de champs absent",
        )

    def test_planning_draft_local_vs_published_and_no_service_on_change(self):
        _assert_copy_used(
            self,
            self.body,
            r"Brouillon",
            r"Draft",
            prefix="admin.",
            label="brouillon",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Publié|À jour|Modifié",
            r"Published|Up to date|Modified|Saved",
            prefix="admin.",
            label="publié/à jour",
        )
        for service in ("schedule_save_draft", "adopt_schedule", "publish_schedule"):
            with self.subTest(service=service):
                self.assertIn(service, self.body)
        # Un changement de champ ne déclenche jamais de service (y compris
        # les handlers d'événements natifs input/blur/focusout/keydown).
        for name, method_body in _all_methods(self.body).items():
            if any(
                marker in method_body
                for marker in (
                    "value-changed",
                    "oninput",
                    "onblur",
                    "onfocusout",
                    "onkeydown",
                    "onchange",
                )
            ):
                with self.subTest(method=name):
                    self.assertNotIn("callService", method_body)
                    self.assertNotIn("_invokeService", method_body)
                    self.assertNotIn("_run(", method_body)
        for needle in ("draft", "published"):
            self.assertIn(needle, self.body.lower())
        # Reprendre le programme du poêle / brouillon local présents.
        _assert_copy_used(
            self,
            self.body,
            r"Reprendre le programme du poêle|Adopter",
            r"Use stove schedule|Adopt|Take stove",
            prefix="admin.",
            label="reprendre programme du poêle",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Brouillon local|sur cet appareil",
            r"local draft|on this device",
            prefix="admin.",
            label="brouillon local",
        )

    def test_planning_publish_state_machine(self):
        _assert_copy_used(
            self,
            self.body,
            r"Envoi au poêle",
            r"Sending to stove|Sending to the stove|Sending",
            prefix="admin.",
            label="envoi au poêle",
        )
        _assert_copy_used(
            self,
            self.body,
            r"En attente de confirmation du poêle",
            r"Waiting for.*stove|Awaiting.*stove|Waiting for confirmation",
            prefix="admin.",
            label="attente confirmation poêle",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Le poêle a refusé le programme",
            r"stove refused|stove rejected|refused the schedule|rejected the schedule",
            prefix="admin.",
            label="refus poêle",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Le poêle n'a pas confirmé à temps",
            r"did not confirm in time|timed out|timeout",
            prefix="admin.",
            label="délai dépassé",
        )
        _assert_copy_used(
            self,
            self.body,
            r"L'ancien programme reste actif",
            r"previous schedule (?:stays|remains) active|old schedule (?:stays|remains) active",
            prefix="admin.",
            label="ancien programme reste actif",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Vérifier l'état du poêle",
            r"Check.*stove|Verify.*stove",
            prefix="admin.",
            label="vérifier état poêle",
        )
        for state in ("sending", "awaiting", "confirmed", "refused", "timeout"):
            with self.subTest(state=state):
                self.assertIn(state, self.body)
        self.assertIn("aria-busy", self.body)
        self.assertRegex(
            self.body,
            r"publishBusy|publishing|publish\.phase|_publish\b|isPublishing|aria-busy",
            "verrouillage anti double-clic de publication absent",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Réessayer",
            r"Try again|Retry",
            prefix="admin.",
            label="Réessayer après refus/timeout",
        )

    def test_publish_disabled_reason_observation_offline_stale(self):
        _assert_copy_used(
            self,
            self.body,
            r"Publication impossible hors-ligne",
            r"offline|Offline",
            prefix="admin.",
            label="publication impossible hors-ligne",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Votre brouillon est conservé",
            r"draft is kept|draft is preserved|draft is saved",
            prefix="admin.",
            label="brouillon conservé",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Publication impossible\s*:\s*les informations ne sont pas à jour",
            r"not up to date|stale|information.*not",
            prefix="admin.",
            label="publication impossible périmé",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Observation",
            r"Observation|Read only|Read-only",
            prefix="admin.",
            label="motif observation",
        )
        self.assertRegex(self.body, r"observe|observation|admin_planning_enabled|offline|stale")
        for token in ("offline", "stale"):
            self.assertIn(token, self.body.lower())
        self.assertRegex(self.body, r"admin_planning_enabled\s*===\s*true")

    def test_admin_security_grouped_actions_confirmations_auto_ignite_locked(self):
        _assert_copy_used(
            self,
            self.body,
            r"Actions",
            r"Actions",
            prefix="admin.",
            label="groupe Actions",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Capacités|capacités",
            r"Capabilities|capabilities",
            prefix="admin.",
            label="groupe Capacités",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Maintenance",
            r"Maintenance",
            prefix="admin.",
            label="groupe Maintenance",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Commandes désactivées|Observation\s*·\s*aucune commande|aucune commande",
            r"Commands disabled|No commands|Observation",
            prefix="admin.",
            label="observation aucune commande",
        )
        _assert_copy_used(
            self,
            self.body,
            r"Recharger les diagnostics",
            r"Reload diagnostics|Refresh diagnostics",
            prefix="admin.",
            label="recharger diagnostics local",
        )
        # auto_ignite verrouillé sans contrôle actif.
        for forbidden in (
            "set_auto_ignite",
            'name="auto_ignite"',
            'id="auto_ignite"',
            'data-prepare="auto_ignite"',
            'data-action="auto_ignite"',
            "auto_ignite: true",
            "auto_ignite = true",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, self.body)
        self.assertNotRegex(self.body, r"auto_ignite[\"']?\s*:\s*true\b")
        self.assertNotRegex(
            self.body, r"<(?:ha-switch|input|select|ha-form|ha-selector)[^>]*auto_ignite"
        )
        self.assertIn("auto_ignite", self.source)
        locked_keys = [
            key
            for key in ui.PANEL_STRINGS["fr"]
            if key.startswith("admin.")
            and re.search(r"auto[_ ]?ignite|allumage automatique", key + " " + _layout_compact(ui.PANEL_STRINGS["fr"][key]), re.I)
            and re.search(r"verrouill|locked|indisponible|sans contrôle|aucun contrôle|bloqué", _layout_compact(ui.PANEL_STRINGS["fr"][key]) + " " + key, re.I)
        ]
        self.assertTrue(locked_keys, "libellé auto_ignite verrouillé absent FR")
        self.assertTrue(any(key in self.body for key in locked_keys), locked_keys)
        # Confirmations en deux temps présentes pour les actions sensibles.
        self.assertRegex(self.body, r"data-confirm=\"yes\"|data-confirm='yes'")
        self.assertRegex(self.body, r"decision\s*!==\s*[\"']yes[\"']")
        self.assertIn("reset_alarm", self.body)
        self.assertIn("set_authority", self.body)
        self.assertIn("sync_time", self.body)
        self.assertIn("set_maintenance", self.body)
        self.assertIn("safe", self.body)
        # Aperçu de date lisible pour l'horloge (epoch Unix secondes).
        _assert_copy_used(
            self,
            self.body,
            r"Date correspondante|Horodatage",
            r"corresponding date|date",
            prefix="admin.",
            label="aperçu date horloge",
        )
        self.assertRegex(self.body, r"_epochPreview|_formatDate")
        # Connectivité partagée affichée (Pont / Poêle / Informations).
        for key in (
            "admin.connectivity.offline",
            "admin.connectivity.degraded",
            "admin.connectivity.stale",
        ):
            with self.subTest(connectivity=key):
                self.assertIn(key, self.body)


# ---------------------------------------------------------------------------
# 5. Thème, tokens, accessibilité et hygiène JS
# ---------------------------------------------------------------------------


class ThemeTokensA11yV5Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent_source = PARENT_JS.read_text(encoding="utf-8")
        cls.admin_source = ADMIN_JS.read_text(encoding="utf-8")
        cls.parent_code = _strip_comments(cls.parent_source)
        cls.admin_code = _strip_comments(cls.admin_source)
        cls.parent_css = _style_css(cls.parent_source)
        cls.admin_css = _style_css(cls.admin_source)

    def test_tokens_only_no_hex_box_shadow_svg_canvas_emoji(self):
        tokens = (
            "--ha-space-",
            "--ha-border-radius-",
            "--ha-font-size-",
            "--ha-color-",
            "--ha-card-",
        )
        for source, code, name in (
            (self.parent_source, self.parent_code, "parent"),
            (self.admin_source, self.admin_code, "admin"),
        ):
            with self.subTest(panel=name):
                self.assertIsNone(HEX_COLOR_RE.search(code), "couleur hex interdite")
                self.assertNotIn("box-shadow:", code)
                self.assertNotRegex(code, r"\b(?:rgb|rgba|hsl|hsla)\s*\(", "couleur littérale interdite")
                self.assertNotIn("mwc-", code)
                self.assertNotIn("background: var(--card-background-color", code)
                self.assertNotRegex(code, r"(?m)^\s*\.card\s*\{")
                for needle in ("<svg", "<canvas", "getContext(", "new Chart", "Chart.js"):
                    with self.subTest(panel=name, needle=needle):
                        self.assertNotIn(needle, code)
                for char in FORBIDDEN_EMOJIS:
                    self.assertNotIn(char, source)
                self.assertNotRegex(source, r"[\U0001F300-\U0001FAFF]")
                for prefix in tokens:
                    with self.subTest(panel=name, token=prefix):
                        self.assertIn(prefix, code)
                        if prefix == "--ha-card-":
                            self.assertIn("--ha-card-border-radius", code)
                        else:
                            self.assertRegex(code, r"var\(" + re.escape(prefix))
                for plugin in ("mushroom", "card-mod", "hacs"):
                    self.assertIsNone(re.search(plugin, code, re.I), name + ":" + plugin)

    def test_native_ha_elements_and_no_cdn_network_storage(self):
        for source, code, name in (
            (self.parent_source, self.parent_code, "parent"),
            (self.admin_source, self.admin_code, "admin"),
        ):
            with self.subTest(panel=name):
                for tag in ("ha-card", "ha-icon", "ha-button", "ha-alert", "ha-dialog"):
                    self.assertIn("<" + tag, code)
                self.assertIn("ha-expansion-panel", code)
                self.assertIn("mdi:", code)
                self.assertGreaterEqual(len(re.findall(r"<ha-icon\b", code)), 3)
                for pattern in (
                    r"\bcallWS\b",
                    r"\bcall_ws\b",
                    r"hass\.callWS",
                    r"\bfetch\s*\(",
                    r"\bXMLHttpRequest\b",
                    r"\bWebSocket\b",
                    r"\bEventSource\b",
                    r"sendBeacon",
                    r"importScripts",
                    r"https?://",
                    r"//cdn",
                    r"\bimport\s*\(",
                    r"\bimport\s+from\b",
                    r"\brequire\s*\(",
                    r"localStorage",
                    r"sessionStorage",
                    r"document\.cookie",
                    r"getElementById",
                    r"\beval\s*\(",
                    r"\bnew\s+Function\b",
                ):
                    with self.subTest(panel=name, pattern=pattern):
                        self.assertIsNone(re.search(pattern, code, re.I))
        # Admin porte les composants de formulaire natifs ; le parent garde
        # ha-selector (dialogue manuel) et aucun formulaire de planning.
        self.assertIn("<ha-form", self.admin_code)
        self.assertIn("<ha-selector", self.admin_code)
        self.assertIn("<ha-selector", self.parent_code)

    def test_parent_has_no_temperature_select_native_elements(self):
        self.assertNotRegex(self.parent_code, r"<select\b")
        self.assertNotRegex(self.parent_code, r"type=\"range\"")
        self.assertNotIn("<ha-form", self.parent_code)
        # Le stepper −/+ est le réglage principal ; le dialogue manuel garde
        # un ha-selector natif borné 17–23 (extension verrouillée par contrat).
        self.assertRegex(self.parent_code, r'data-action="cooler"')
        self.assertRegex(self.parent_code, r'data-action="warmer"')
        if "<ha-selector" in self.parent_code:
            self.assertIn("min: 17", self.parent_code)
            self.assertIn("max: 23", self.parent_code)

    def test_focus_visible_no_outline_none_and_reduced_motion(self):
        for css, source, name in (
            (self.parent_css, self.parent_source, "parent"),
            (self.admin_css, self.admin_source, "admin"),
        ):
            with self.subTest(panel=name):
                self.assertIn(":focus-visible", css)
                self.assertNotRegex(css, r"outline\s*:\s*(?:none|0)\b", "outline:none interdit")
                has_motion = bool(
                    re.search(r"(?:transition|animation)\s*:|@keyframes", css)
                )
                if has_motion:
                    self.assertRegex(
                        css,
                        r"@media\s*\([^)]*prefers-reduced-motion\s*:\s*reduce",
                        "prefers-reduced-motion absent malgré des animations",
                    )
                for pref in ("prefers-contrast", "forced-colors"):
                    if pref in css:
                        self.assertRegex(
                            css,
                            r"@media[^{]*" + re.escape(pref),
                            "%s doit être dans un @media" % pref,
                        )
                self.assertIn("aria-label", source)

    def test_live_regions_aria_pressed_and_tab_roles(self):
        parent = self.parent_code
        admin = self.admin_code
        for code, name in ((parent, "parent"), (admin, "admin")):
            with self.subTest(panel=name):
                self.assertIn('role="status"', code)
                self.assertIn('role="main"', code)
                self.assertIn('aria-live="polite"', code)
        self.assertIn("aria-pressed", parent)
        self.assertIn("role=\"img\"", parent)
        for needle in ("role=\"tablist\"", "role=\"tab\"", "role=\"tabpanel\"", "aria-selected"):
            with self.subTest(admin=needle):
                self.assertIn(needle, admin)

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

    def test_touch_targets_parent_56_admin_48(self):
        parent_heights = self._interactive_heights(self.parent_css)
        self.assertTrue(parent_heights, "aucun repli px de cible parent")
        self.assertGreaterEqual(min(parent_heights), 56, parent_heights)
        admin_heights = self._interactive_heights(self.admin_css)
        self.assertTrue(admin_heights, "aucun repli px de cible admin")
        self.assertGreaterEqual(min(admin_heights), 48, admin_heights)

    def test_no_color_alone_and_chart_labels(self):
        # Le cadran a un rôle image/libellé ; graphiques natifs avec repli traduit.
        self.assertIn('role="img"', self.parent_code)
        self.assertTrue(
            'role="img"' in self.admin_code
            or re.search(r"aria-label[^\n]*(?:graph|chart|planning|programme|preview)", self.admin_code, re.I)
        )
        for source, code, name in (
            (self.parent_source, self.parent_code, "parent"),
            (self.admin_source, self.admin_code, "admin"),
        ):
            with self.subTest(panel=name):
                self.assertIn("window.loadCardHelpers", code)
                self.assertIn("createCardElement", code)
                self.assertIn("chart", code.lower())
                self.assertRegex(code, r"\(unavailable\)|indisponible|chart\.unavailable|no data")
        # Légendes/couleurs jamais seules : libellés Jour/Nuit présents.
        for lang, terms in (("fr", ("Jour", "Nuit")), ("en", ("Day", "Night"))):
            joined = " ".join(_layout_compact(v) for v in ui.PANEL_STRINGS[lang].values())
            for term in terms:
                with self.subTest(lang=lang, term=term):
                    self.assertIn(term.casefold(), joined)

    def test_innerhtml_unique_and_interpolations_escaped(self):
        for path, code, name in (
            (PARENT_JS, self.parent_code, "parent"),
            (ADMIN_JS, self.admin_code, "admin"),
        ):
            assignments = re.findall(r"innerHTML\s*=", code)
            with self.subTest(panel=name):
                self.assertEqual(len(assignments), 1, "innerHTML unique requis")
                self.assertRegex(code, r"function\s+escapeHtml|escapeHtml\s*=")
                self.assertIn("&lt;", code)
                self.assertIn("&quot;", code)
                template = _extract_template_after(code, "shadowRoot.innerHTML =")
                for expr in _top_level_interpolations(template):
                    with self.subTest(panel=name, expr=expr):
                        safe = (
                            expr.startswith("escapeHtml(")
                            or expr.startswith("this._row(")
                            or re.fullmatch(
                                r"[A-Za-z_$][\w$]*(?:Html|HTML|Part|Attr|Attrs|Icon|Icons|Buttons|Label|Text)",
                                expr,
                            )
                            is not None
                            or expr.startswith("this._render")
                            or re.fullmatch(r"this\._[A-Za-z0-9_]+(?:Html|HTML|Part|Attr|Attrs|Icon)", expr) is not None
                            or expr in (
                                "disabled",
                                "ariaDisabled",
                                "busyAttr",
                                "disabledAttr",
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
                            )
                            or re.fullmatch(r"this\._\w+\s*===?\s*[\"'][a-z_-]+[\"']", expr) is not None
                        )
                        self.assertTrue(
                            safe,
                            "%s: interpolation non échappée dans innerHTML: %s" % (name, expr),
                        )
                # Aucune interpolation directe t[...] hors escapeHtml dans le template.
                for match in re.finditer(r"\$\{[^}]*\bt\[[^}]*\}", template):
                    chunk = match.group(0)
                    self.assertIn(
                        "escapeHtml(",
                        chunk,
                        "%s: clé traduite non échappée: %s" % (name, chunk),
                    )


# ---------------------------------------------------------------------------
# 6. Invariants de sécurité (allowlists, confinement, flags, 0 publish)
# ---------------------------------------------------------------------------


class SecurityInvariantsV5Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent_source, cls.parent_code, cls.parent_body = _parent_js_body()
        cls.admin_source, cls.admin_code, cls.admin_body = _admin_js_body()

    def _assert_call_service_confined(self, code, name, allowlist):
        class_pos = code.find("class ")
        self.assertNotEqual(class_pos, -1, name)
        top_level = code[:class_pos]
        self.assertNotRegex(top_level, r"\bcallService\b")
        self.assertNotRegex(top_level, r"_invokeService\b")

        occurrences = len(re.findall(r"(?<![\w$])callService\s*\(", code))
        matches = re.findall(
            r"callService\(\s*[\"']([^\"']+)[\"']\s*,\s*[\"']([^\"']+)[\"']",
            code,
            re.S,
        )
        self.assertTrue(matches, name + ": aucun appel callService")
        self.assertEqual(len(matches), occurrences, name + ": callService hors format")
        for domain, service in matches:
            with self.subTest(file=name, service=service):
                self.assertEqual(domain, "edilkamin_heat")
                self.assertIn(service, allowlist)
                self.assertNotEqual(service, "set_auto_ignite")
        self.assertNotIn("set_auto_ignite", code)
        self.assertNotRegex(code, r"[\"']role[\"']\s*:")
        self.assertNotRegex(code, r"(?<![\w-])role\s*:")
        self.assertNotRegex(code, r"auto_ignite[\"']?\s*:\s*true\b")

        invoke_body = _method_body(code, "_invokeService")
        self.assertIsNotNone(invoke_body, name + ": _invokeService absent")
        self.assertIn("callService(", invoke_body)
        inside_calls = len(re.findall(r"(?<![\w$])callService\s*\(", invoke_body))
        self.assertEqual(
            occurrences, inside_calls, name + ": callService hors _invokeService"
        )

        run_body = _method_body(code, "_run")
        self.assertIsNotNone(run_body, name + ": _run absent")
        invoke_total = len(re.findall(r"(?<![\w$])_invokeService\s*\(", code))
        invoke_inside_run = len(
            re.findall(r"(?<![\w$])_invokeService\s*\(", run_body)
        )
        self.assertGreaterEqual(invoke_total, 1)
        self.assertEqual(
            invoke_total - 1,
            invoke_inside_run,
            name + ": _invokeService appelé hors _run",
        )
        # Jamais de service au chargement / rendu / setters / helpers.
        for method in (
            "constructor",
            "connectedCallback",
            "hass",
            "panel",
            "render",
            "_loadCardHelpers",
            "_configureForms",
            "_configureSelector",
            "_configureSelectors",
        ):
            body = _method_body(code, method)
            if body is None:
                continue
            with self.subTest(file=name, method=method):
                self.assertNotIn("callService", body)
                self.assertNotIn("_invokeService", body)
                self.assertNotIn("this._run(", body)
        # Aucun handler de formulaire ne déclenche de service.
        for method_name, method_body in _all_methods(code).items():
            if "value-changed" in method_body:
                with self.subTest(file=name, value_changed=method_name):
                    self.assertNotIn("callService", method_body)
                    self.assertNotIn("_invokeService", method_body)
                    self.assertNotIn("_run(", method_body)

    def test_allowlists_exact_parent_11_admin_9(self):
        parent_services, _ = _service_array(
            self.parent_body, ("PARENT_SERVICES", "PARENT_PANEL_SERVICES")
        )
        admin_services, _ = _service_array(
            self.admin_body, ("ADMIN_PANEL_SERVICES", "ADMIN_SERVICES")
        )
        self.assertEqual(set(parent_services), PARENT_SERVICE_ALLOWLIST)
        self.assertEqual(len(parent_services), 11)
        self.assertEqual(set(admin_services), ADMIN_SERVICE_ALLOWLIST)
        self.assertEqual(len(admin_services), 9)
        self.assertNotIn("set_auto_ignite", parent_services)
        self.assertNotIn("set_auto_ignite", admin_services)
        self.assertNotIn("set_capability_flags", parent_services + admin_services)
        self.assertNotIn("acknowledge_alert", parent_services + admin_services)
        # Le parent ne mentionne aucun service admin/planning.
        for forbidden in (
            "publish_schedule",
            "schedule_save_draft",
            "adopt_schedule",
            "set_authority",
            "set_maintenance",
            "reset_alarm",
            "reload_diagnostics",
            "set_auto_ignite",
        ):
            with self.subTest(parent_forbidden=forbidden):
                self.assertNotIn(forbidden, self.parent_body)

    def test_no_confirm_bypass_and_run_call_sites(self):
        """Aucune confirmation simulée ; _run uniquement depuis les handlers."""
        for body, name in (
            (self.parent_body, "parent"),
            (self.admin_body, "admin"),
        ):
            with self.subTest(panel=name):
                self.assertNotRegex(
                    body, r"_onConfirm\s*\(\s*[\"']yes[\"']\s*\)"
                )
                # Définition + un seul appel (listener data-confirm).
                self.assertEqual(
                    len(re.findall(r"(?<![\w$])_onConfirm\s*\(", body)), 2
                )
        # Admin : _run n'est appelé que depuis _onConfirm.
        admin_run_calls = re.findall(r"(?<![\w$])this\._run\s*\(", self.admin_body)
        self.assertEqual(len(admin_run_calls), 1)
        admin_confirm = _method_body(self.admin_body, "_onConfirm")
        self.assertIsNotNone(admin_confirm)
        self.assertIn("this._run(", admin_confirm)
        # Parent : _run(spec, true) uniquement dans _onConfirm ; les actions
        # sans confirmation appellent explicitement _run(spec, false).
        parent_confirm = _method_body(self.parent_body, "_onConfirm")
        self.assertIsNotNone(parent_confirm)
        self.assertIn("this._run(spec, true)", parent_confirm)
        for match in re.finditer(r"this\._run\s*\(([^)]*)\)", self.parent_body):
            args = match.group(1).strip()
            if args == "spec, true":
                continue
            self.assertEqual(args, "spec, false")

    def test_admin_fail_closed_freshness_observe_and_auto_ignite(self):
        """Fraîcheur admin fail-closed, observation par défaut, preuve M5."""
        fresh_body = _method_body(self.admin_body, "_isStateFresh")
        self.assertIsNotNone(fresh_body)
        self.assertIn("attrs.stale === false || attrs.fresh === true", fresh_body)
        self.assertIn("attrs.stale === true || attrs.fresh === false", fresh_body)
        planning_fresh = _method_body(self.admin_body, "_planningFresh")
        self.assertIsNotNone(planning_fresh)
        self.assertIn("_isStateFresh", planning_fresh)
        self.assertIn("info.known", planning_fresh)
        self.assertIn("info.fresh", planning_fresh)
        self.assertIn("schedule_hash", planning_fresh)
        observe_body = _method_body(self.admin_body, "_isObserve")
        self.assertIsNotNone(observe_body)
        self.assertIn("_isStateFresh", observe_body)
        self.assertRegex(observe_body, r"return\s+true\s*;\s*$")
        auto_body = _method_body(self.admin_body, "_autoIgniteView")
        self.assertIsNotNone(auto_body)
        self.assertIn("_isStateFresh", auto_body)
        self.assertIn("diag_provenance", auto_body)
        self.assertIn("provenanceOk", auto_body)
        # Parent : fraîcheur cible agrégée dans stale/valuesFresh.
        parent_view = _method_body(self.parent_body, "_computeView")
        self.assertIsNotNone(parent_view)
        self.assertIn("_isStateFresh(targetState)", parent_view)
        self.assertRegex(parent_view, r"stale\s*=\s*Boolean\([^;]*targetFresh")
        programme = _method_body(self.parent_body, "_programmeData")
        self.assertIsNotNone(programme)
        self.assertIn("schedule_hash", programme)
        self.assertIn("_isStateFresh", programme)
        # Contact parent jamais injecté dans la config admin.
        specs = panels.panel_specs(
            "322707E4", entry_id="e1", parent_contact="Maman — 0601020304"
        )
        parent = next(s for s in specs if s["webcomponent_name"] == panels.PARENT_ELEMENT)
        admin = next(s for s in specs if s["webcomponent_name"] == panels.ADMIN_ELEMENT)
        self.assertIn("parent_contact", parent["config"])
        self.assertNotIn("parent_contact", admin["config"])

    def test_call_service_confined_and_never_on_load(self):
        self._assert_call_service_confined(
            self.parent_body, "parent", PARENT_SERVICE_ALLOWLIST
        )
        self._assert_call_service_confined(
            self.admin_body, "admin", ADMIN_SERVICE_ALLOWLIST
        )
        # Les services planning admin sont bien câblés via callService.
        admin_matches = re.findall(
            r"callService\(\s*[\"']([^\"']+)[\"']\s*,\s*[\"']([^\"']+)[\"']",
            self.admin_body,
            re.S,
        )
        called = {service for _domain, service in admin_matches}
        for service in ("publish_schedule", "schedule_save_draft", "adopt_schedule"):
            self.assertIn(service, called)

    def test_flags_strict_true_require_admin_and_no_write_publish(self):
        self.assertIn("parent_actions_enabled === true", self.parent_source)
        self.assertIn("admin_actions_enabled === true", self.admin_source)
        self.assertIn("admin_planning_enabled === true", self.admin_source)
        # Les flags sont comparés strictement (jamais truthy) avant activation.
        for source, flag in (
            (self.parent_source, "parent_actions_enabled"),
            (self.admin_source, "admin_actions_enabled"),
            (self.admin_source, "admin_planning_enabled"),
        ):
            with self.subTest(flag=flag):
                self.assertRegex(
                    source,
                    re.escape(flag) + r"\s*(?:===?\s*true|!==\s*true|=\s*[^;]*===?\s*true)",
                )
        panels_source = (PACKAGE_DIR / "panels.py").read_text(encoding="utf-8")
        self.assertIn("require_admin=True", panels_source)
        self.assertIn("require_admin=False", panels_source)
        specs = panels.panel_specs("322707E4", entry_id="entry-1")
        parent = next(s for s in specs if s["webcomponent_name"] == panels.PARENT_ELEMENT)
        admin = next(s for s in specs if s["webcomponent_name"] == panels.ADMIN_ELEMENT)
        self.assertIs(parent["require_admin"], False)
        self.assertIs(admin["require_admin"], True)
        for spec in specs:
            self.assertIs(spec["config"]["parent_actions_enabled"], False)
            self.assertIs(spec["config"]["admin_actions_enabled"], False)
            self.assertIs(spec["config"]["admin_planning_enabled"], False)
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
        # 0 publish / écriture / climate / plateforme.
        for filename in (
            "climate.py", "button.py", "number.py", "time.py", "select.py",
            "fan.py", "water_heater.py",
        ):
            with self.subTest(platform=filename):
                self.assertFalse((PACKAGE_DIR / filename).exists())
        for path in sorted(PACKAGE_DIR.rglob("*")):
            if not path.is_file() or path.suffix not in {".py", ".json", ".yaml", ".yml", ".js"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            with self.subTest(file=path.name):
                self.assertNotIn("climate", text)
        for path in PACKAGE_DIR.rglob("*.py"):
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(
                            alias.name.split(".")[0],
                            {"socket", "aiohttp", "requests", "urllib", "urllib3",
                             "httpx", "websockets", "paho", "aiomqtt", "gmqtt",
                             "mosquitto"},
                        )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn(
                        node.module.split(".")[0],
                        {"socket", "aiohttp", "requests", "urllib", "urllib3",
                         "httpx", "websockets", "paho", "aiomqtt", "gmqtt",
                         "mosquitto"},
                    )
                elif isinstance(node, ast.Attribute):
                    self.assertNotEqual(node.attr, "async_publish")
        self.assertEqual(len(const.ALL_SERVICES), 23)

    def test_no_auto_ignite_true_role_payload_or_raw_innerhtml(self):
        for source, code, body, name in (
            (self.parent_source, self.parent_code, self.parent_body, "parent"),
            (self.admin_source, self.admin_code, self.admin_body, "admin"),
        ):
            with self.subTest(panel=name):
                self.assertNotIn("set_auto_ignite", source)
                self.assertNotRegex(body, r"auto_ignite[\"']?\s*:\s*true\b")
                self.assertNotRegex(body, r"[\"']role[\"']\s*:")
                self.assertNotRegex(body, r"(?<![\w-])role\s*:")
                self.assertNotIn("onclick=", code)
                self.assertRegex(code, r"escapeHtml")
                self.assertRegex(code, r"&lt;")
                self.assertRegex(code, r"&quot;")
                self.assertNotRegex(code, r"innerHTML\s*\+=")
        # Parent : aucune mention auto_ignite.
        self.assertNotIn("auto_ignite", self.parent_source)
        # Admin : auto_ignite uniquement en libellés verrouillés/lecture.
        for match in re.finditer(r"auto_ignite", self.admin_body):
            context = self.admin_body[max(0, match.start() - 140) : match.end() + 140]
            with self.subTest(context=context):
                allowed = (
                    re.search(
                        r"[\"'][a-z0-9_.]*(?:auto_ignite|auto-ignite)[a-z0-9_.]*[\"']",
                        context,
                    )
                    is not None
                    or "autoIgnite" in context
                    or "autoView" in context
                    or re.search(
                        r"auto_ignite_[a-z_]+|current_firmware_auto_ignite|"
                        r"_findState\(\s*[\"']auto_ignite[\"']\s*\)|"
                        r"_value\(\s*[\"']auto_ignite[\"']",
                        context,
                    )
                    is not None
                )
                self.assertTrue(allowed, context)


if __name__ == "__main__":
    unittest.main()
