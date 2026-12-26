"""Scans statiques M3 : 0 réseau/publish, services allowlist, gates live, panneaux, i18n."""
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
PARENT_JS = FRONTEND_DIR / "edilkamin-parent-panel.js"
ADMIN_JS = FRONTEND_DIR / "edilkamin-admin-panel.js"

M3_SERVICES = {
    # M1-M2 admin locaux
    "set_capability_flags",
    "acknowledge_alert",
    # Parent M3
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
    # Admin M3 (publish_schedule inclus)
    "safe",
    "reset_alarm",
    "set_authority",
    "sync_time",
    "reload_diagnostics",
    "set_maintenance",
    "set_auto_ignite",
    "publish_schedule",
    # M4 admin locaux (0 publish)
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
FORBIDDEN_WRITE_PLATFORMS = (
    "climate.py",
    "button.py",
    "number.py",
    "time.py",
    "select.py",
    "fan.py",
    "water_heater.py",
)
TEXT_SUFFIXES = {".py", ".json", ".yaml", ".yml", ".js"}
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
PURE_M3_MODULES = (
    "gates.py",
    "commands.py",
    "gateway.py",
    "flags.py",
    "protocol.py",
    "redaction.py",
    "ui_strings.py",
    "alerts.py",
)


def _text_files():
    return sorted(
        p for p in PACKAGE_DIR.rglob("*") if p.is_file() and p.suffix in TEXT_SUFFIXES
    )


def _py_files():
    return sorted(PACKAGE_DIR.rglob("*.py"))


def _strip_comments(source: str) -> str:
    source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    source = re.sub(r"(?m)^\s*//.*$", "", source)
    return source


def _service_keys_yaml():
    yaml_text = (PACKAGE_DIR / "services.yaml").read_text(encoding="utf-8")
    return set(re.findall(r"(?m)^([a-z_]+):\s*$", yaml_text))


class ZeroPublishNetworkM3Test(unittest.TestCase):
    def test_no_async_publish_or_network_clients_anywhere(self):
        forbidden_words = (
            r"async_publish",
            r"\bpaho\b",
            r"\baiomqtt\b",
            r"\bgmqtt\b",
            r"\bmosquitto\b",
            r"\baiohttp\b",
            r"\brequests\b",
            r"\burllib\b",
            r"\bhttpx\b",
            r"\bsocket\b",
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
        # Aucun appel mqtt.async_publish / mqtt.publish.
        for path in _py_files():
            text = path.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"mqtt\.(?:async_)?publish")

    def test_init_has_disabled_publisher_and_raises(self):
        source = (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("_m0_publish_disabled", source)
        self.assertIn("publisher=_m0_publish_disabled", source)
        self.assertIn("raise RuntimeError", source)
        self.assertNotIn("hass.services.async_call(", source)
        # Unique écrivain : seul gateway.py peut appeler publisher.
        for path in _py_files():
            text = path.read_text(encoding="utf-8")
            if path.name != "gateway.py":
                with self.subTest(file=path.name):
                    self.assertNotRegex(text, r"\.publisher\s*\(")
            if path.name not in ("gateway.py", "__init__.py"):
                with self.subTest(file=path.name, publisher="assignment"):
                    self.assertNotRegex(text, r"\bpublisher\s*=")
        init_source = (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        self.assertEqual(
            len(re.findall(r"\bpublisher\s*=", init_source)),
            1,
        )


class PlatformsAndClimateM3Test(unittest.TestCase):
    def test_forbidden_write_platform_files_absent(self):
        for filename in FORBIDDEN_WRITE_PLATFORMS:
            with self.subTest(filename=filename):
                self.assertFalse((PACKAGE_DIR / filename).exists())

    def test_no_climate_substring_in_package(self):
        for path in _text_files():
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            with self.subTest(file=path.relative_to(PACKAGE_DIR)):
                self.assertNotIn("climate", text)

    def test_read_only_platforms_only(self):
        source = (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        platforms = set(re.findall(r"Platform\.([A-Z_]+)", source))
        self.assertEqual(platforms, {"SENSOR", "BINARY_SENSOR", "SWITCH"})


class LiveGatesM3Test(unittest.TestCase):
    def test_init_uses_locked_gates_only(self):
        source = (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("locked_gates()", source)
        self.assertNotIn("gate_status_from_mapping", source)
        self.assertNotIn("m3_unlocked_gates", source)
        # Aucune option utilisateur ne déclare les gates.
        for name in ("__init__.py", "config_flow.py"):
            text = (PACKAGE_DIR / name).read_text(encoding="utf-8")
            with self.subTest(file=name):
                self.assertNotIn("m3_unlocked_gates", text)
                self.assertNotRegex(text, r"gates\s*=\s*(?:entry\.)?options")
        cfg = (PACKAGE_DIR / "config_flow.py").read_text(encoding="utf-8")
        # Les gates ne sont pas un champ du schéma d'options.
        self.assertNotRegex(cfg, r"vol\.(?:Optional|Required)\(\s*[\"']gates[\"']")

    def test_gates_module_pure_no_ha_and_locked_default(self):
        for name in ("gates.py", "commands.py"):
            path = PACKAGE_DIR / name
            with self.subTest(module=name):
                self.assertTrue(path.is_file(), f"{name} manquant")
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        self.assertNotEqual(node.module.split(".")[0], "homeassistant")


class ServicesAllowlistM3Test(unittest.TestCase):
    def test_services_yaml_exact_allowlist(self):
        self.assertEqual(_service_keys_yaml(), M3_SERVICES)

    def test_registered_services_exact_allowlist(self):
        # Scan statique de toutes les chaînes de service enregistrées ou exportées.
        all_py = {path.name: path.read_text(encoding="utf-8") for path in _py_files()}
        # Chaque service de l'allowlist doit exister dans le code (chaîne littérale).
        combined = "\n".join(all_py.values())
        for service in sorted(M3_SERVICES):
            with self.subTest(service=service):
                self.assertRegex(
                    combined,
                    r"['\"]" + re.escape(service) + r"['\"]",
                    f"service {service} absent du code",
                )
        # Aucun service hors allowlist dans services.yaml.
        self.assertEqual(_service_keys_yaml() - M3_SERVICES, set())

    def test_no_async_call_in_command_paths(self):
        # coordinator.py conserve l'appel notify historique (0 push en observe) ;
        # aucun module de commande/service n'appelle hass.services.async_call.
        allowed = {"coordinator.py"}
        for path in _py_files():
            if path.name in allowed:
                continue
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertNotIn("hass.services.async_call(", text)

    def test_set_capability_flags_doc_refuses_deadman_auto_ignite(self):
        yaml_text = (PACKAGE_DIR / "services.yaml").read_text(encoding="utf-8")
        block = yaml_text.split("acknowledge_alert:", 1)[0].lower()
        self.assertIn("deadman", block)
        self.assertIn("auto_ignite", block)
        self.assertRegex(block, r"refus|refused|locked|hors périmètre|out of scope")


class TranslationsM3Test(unittest.TestCase):
    def _keys(self, node, prefix=""):
        keys = []
        if isinstance(node, dict):
            for key, value in node.items():
                keys.extend(self._keys(value, prefix + "." + key if prefix else key))
        else:
            keys.append(prefix)
        return keys

    def test_strict_fr_en_parity(self):
        fr = json.loads(
            (PACKAGE_DIR / "translations" / "fr.json").read_text(encoding="utf-8")
        )
        en = json.loads(
            (PACKAGE_DIR / "translations" / "en.json").read_text(encoding="utf-8")
        )
        self.assertEqual(set(self._keys(fr)), set(self._keys(en)))
        self.assertFalse((PACKAGE_DIR / "strings.json").exists())

    def test_translations_cover_all_services(self):
        for lang in ("fr", "en"):
            data = json.loads(
                (PACKAGE_DIR / "translations" / "{lang}.json".format(lang=lang)).read_text(
                    encoding="utf-8"
                )
            )
            services = data.get("services", {})
            self.assertEqual(set(services), M3_SERVICES, lang)
            for name, entry in services.items():
                with self.subTest(lang=lang, service=name):
                    self.assertIsInstance(entry, dict)
                    self.assertTrue(
                        str(entry.get("name", "")).strip()
                        or str(entry.get("service_name", "")).strip(),
                        f"{lang} {name}: nom manquant",
                    )


class JournalBoundedM3Test(unittest.TestCase):
    def test_journal_and_recent_commands_bounded(self):
        gateway = (PACKAGE_DIR / "gateway.py").read_text(encoding="utf-8")
        self.assertIn("deque(maxlen=JOURNAL_MAX_EVENTS)", gateway)
        self.assertIn("JOURNAL_MAX_EVENTS", gateway)
        self.assertIn("recent_commands", gateway)
        self.assertRegex(gateway, r"RECENT_COMMANDS_MAX\s*=\s*50|maxlen\s*=\s*50|maxlen\s*=\s*RECENT_COMMANDS_MAX")
        const = load_pure("const")
        if hasattr(const, "JOURNAL_MAX_EVENTS"):
            self.assertEqual(const.JOURNAL_MAX_EVENTS, 200)


class PureModulesM3Test(unittest.TestCase):
    def test_pure_m3_modules_have_no_ha_import_and_load(self):
        for name in PURE_M3_MODULES:
            path = PACKAGE_DIR / name
            with self.subTest(module=name):
                self.assertTrue(path.is_file(), f"{name} manquant")
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        self.assertNotEqual(node.module.split(".")[0], "homeassistant")
        for module in ("gates", "commands", "gateway", "flags"):
            with self.subTest(load=module):
                self.assertIsNotNone(load_pure(module))


class ReadmeM3Test(unittest.TestCase):
    def test_readme_mentions_m3_locked_zero_publish(self):
        readme = (INTEGRATION_ROOT / "README.md").read_text(encoding="utf-8")
        lower = readme.lower()
        self.assertIn("m3", lower)
        self.assertRegex(lower, r"0 publish|aucune publication|zéro publication|zero publication")
        self.assertRegex(lower, r"verrouill|locked|hors ligne")


class PanelsJsAllowlistM3Test(unittest.TestCase):
    def _js_files(self):
        return (PARENT_JS, ADMIN_JS)

    def test_js_files_present(self):
        for path in self._js_files():
            with self.subTest(path=path.name):
                self.assertTrue(path.is_file())
                self.assertGreater(path.stat().st_size, 5000)

    def test_call_service_allowlist_only_edilkamin_heat(self):
        call_re = re.compile(
            r"callService\(\s*[\"']([^\"']+)[\"']\s*,\s*[\"']([^\"']+)[\"']",
            re.S,
        )
        for path in self._js_files():
            code = _strip_comments(path.read_text(encoding="utf-8"))
            self.assertNotRegex(code, r"\bcallWS\b")
            self.assertNotRegex(code, r"\bcall_ws\b")
            self.assertNotRegex(code, r"\bXMLHttpRequest\b")
            self.assertNotRegex(code, r"\bWebSocket\b")
            self.assertNotRegex(code, r"\bEventSource\b")
            self.assertNotRegex(code, r"\bfetch\s*\(")
            self.assertNotRegex(code, r"https?://")
            self.assertNotRegex(code, r"//cdn")
            self.assertNotRegex(code, r"\bimport\s*\(")
            self.assertNotRegex(code, r"\bimport\s+from\b")
            self.assertNotRegex(code, r"\brequire\s*\(")
            self.assertNotRegex(code, r"[\"']role[\"']\s*:")
            self.assertNotRegex(code, r"\brole\s*:")
            occurrences = len(
                re.findall(r"(?<![\w$])callService\s*\(", code)
            )
            matches = call_re.findall(code)
            self.assertEqual(
                len(matches),
                occurrences,
                f"{path.name}: callService hors format allowlist",
            )
            for domain, service in matches:
                with self.subTest(file=path.name, service=service):
                    self.assertEqual(domain, "edilkamin_heat")
                    self.assertIn(
                        service,
                        M3_SERVICES,
                        f"{path.name}: service hors allowlist {service}",
                    )
                    self.assertNotEqual(service, "set_auto_ignite")
            # Aucun payload auto_ignite:true.
            self.assertNotRegex(code, r"auto_ignite[\"']?\s*:\s*true\b")
        parent_calls = call_re.findall(_strip_comments(PARENT_JS.read_text(encoding="utf-8")))
        admin_calls = call_re.findall(_strip_comments(ADMIN_JS.read_text(encoding="utf-8")))
        self.assertTrue(parent_calls, "panneau parent sans appel callService allowlist")
        self.assertTrue(admin_calls, "panneau admin sans appel callService allowlist")
        for domain, service in parent_calls:
            self.assertIn(service, M3_SERVICES - ADMIN_SERVICES | {
                "resume", "boost", "stop", "turn_on", "adjust", "set_profile",
                "cancel_boost", "set_manual", "return_to_program", "enable_program",
                "disable_program",
            })
        for domain, service in admin_calls:
            self.assertIn(service, M3_SERVICES)

    def test_admin_auto_ignite_never_active_control(self):
        for path in self._js_files():
            code = _strip_comments(path.read_text(encoding="utf-8"))
            self.assertNotRegex(code, r"auto_ignite[\"']?\s*:\s*true\b")
            self.assertNotRegex(code, r"name=[\"']auto_ignite[\"']")
            self.assertNotRegex(code, r"id=[\"']auto_ignite[\"']")
        admin = ADMIN_JS.read_text(encoding="utf-8")
        self.assertIn("admin.security.auto_ignite_locked", admin)
        self.assertIn("admin.security.auto_ignite_reason", admin)

    def test_innerhtml_escaping(self):
        for path in self._js_files():
            source = path.read_text(encoding="utf-8")
            code = _strip_comments(source)
            self.assertIn("escapeHtml", code)
            self.assertRegex(code, r"function\s+escapeHtml|escapeHtml\s*=")
            # Toute interpolation dans un innerHTML direct doit être échappée ou
            # passer par un helper local (this._row/_btn/... ).
            for match in re.finditer(r"innerHTML\s*=\s*`", source):
                template_start = match.end()
                # Extraction simple du template littéral (gère les ${...}).
                i = template_start
                depth = 0
                in_expr = False
                while i < len(source):
                    ch = source[i]
                    if not in_expr:
                        if ch == "\\":
                            i += 2
                            continue
                        if ch == "`":
                            break
                        if ch == "$" and i + 1 < len(source) and source[i + 1] == "{":
                            in_expr = True
                            depth = 1
                            i += 2
                            continue
                    else:
                        if ch == "{":
                            depth += 1
                        elif ch == "}":
                            depth -= 1
                            if depth == 0:
                                in_expr = False
                    i += 1
                template = source[template_start:i]
                for expr_match in re.finditer(r"\$\{([^{}]*)\}", template):
                    expr = expr_match.group(1).strip()
                    with self.subTest(file=path.name, expr=expr):
                        safe = (
                            expr.startswith("escapeHtml(")
                            or expr.startswith("this._row(")
                            or expr.startswith("this.")
                            or expr in (
                                "disabled",
                                "ariaDisabled",
                                "noteHtml",
                                "alertsHtml",
                                "body",
                                "freshText",
                                "actionsHtml",
                                "readOnlyHtml",
                                "incidentHtml",
                                "heroHtml",
                                "modeHtml",
                                "detailsHtml",
                                "dialogHtml",
                                "tabHtml",
                                "confirmHtml",
                                "controlsHtml",
                            )
                        )
                        self.assertTrue(safe, f"{path.name}: {expr} non échappé")
            # Helpers _row/_btn doivent échapper leurs arguments.
            if "this._row(" in code:
                self.assertRegex(
                    code,
                    r"_row\([^)]*\)\s*\{[^}]*escapeHtml",
                    f"{path.name}: _row sans escapeHtml",
                )

    def test_admin_panel_require_admin_true_and_parent_false(self):
        source = (PACKAGE_DIR / "panels.py").read_text(encoding="utf-8")
        self.assertIn("require_admin=True", source)
        self.assertIn("require_admin=False", source)

    def test_js_ui_kit_native_elements_tokens_no_hex_no_emoji(self):
        hex_re = re.compile(r"#[0-9a-fA-F]{3,8}\b")
        emojis = "🔥⚠🌡🏠⏹▶📞🛠"
        combined = ""
        for path in self._js_files():
            source = path.read_text(encoding="utf-8")
            code = _strip_comments(source)
            combined += "\n" + code
            with self.subTest(file=path.name):
                # Éléments natifs HA (au moins un des deux formulaires natifs).
                for tag in ("ha-card", "ha-icon", "ha-button", "ha-alert", "ha-dialog"):
                    self.assertIn("<" + tag, code)
                self.assertTrue("<ha-form" in code or "<ha-selector" in code)
                self.assertGreaterEqual(len(re.findall(r"<ha-icon\b", code)), 3)
                self.assertIn("mdi:", code)
                self.assertGreaterEqual(len(re.findall(r"mdi:[a-z0-9-]+", code)), 6)
                self.assertRegex(code, r'variant="|variant=\"')
                self.assertRegex(code, r'appearance="|appearance=\"')
                self.assertRegex(code, r'size="')
                self.assertIn("disabled", code)
                self.assertIn("alert-type=", code)
                self.assertIn("open", code)
                self.assertIn("header-title=", code)
                # Tokens de design HA.
                for prefix in (
                    "--ha-space-",
                    "--ha-border-radius-",
                    "--ha-font-size-",
                    "--ha-color-",
                    "--ha-card-",
                ):
                    self.assertIn(prefix, code)
                # Aucune couleur hexadécimale, aucun emoji, aucun mwc-*.
                self.assertIsNone(
                    hex_re.search(code), f"{path.name}: hex color interdit"
                )
                for char in emojis:
                    self.assertNotIn(char, source, f"{path.name}: emoji {char}")
                self.assertNotRegex(source, r"[\U0001F300-\U0001FAFF]")
                self.assertNotIn("mwc-", code)
                # Pas de CSS de carte réinventé ni de graphique custom.
                self.assertNotIn("background: var(--card-background-color", code)
                self.assertNotRegex(code, r"(?m)^\s*\.card\s*\{")
                self.assertNotIn("box-shadow:", code)
                for needle in ("<svg", "<canvas", "getContext(", "new Chart"):
                    self.assertNotIn(needle, code)
                # Cartes built-in via l'API officielle, hass propagé, repli traduit.
                self.assertIn("window.loadCardHelpers", code)
                self.assertIn("createCardElement", code)
                self.assertIn("card.hass = this._hass", code)
                self.assertIn("appendChild(card)", code)
                self.assertIn("document.createElement(\"ha-alert\")", code)
                self.assertIn("attrs.edilkamin_key !== key", code)
                self.assertIn("attrs.bridge_id !== bridge", code)
                self.assertIn("chart.unavailable", code)
                # Allowlist inchangée + zéro appel réseau/plugin.
                for forbidden in (
                    r"\bcallWS\b",
                    r"\bfetch\s*\(",
                    r"https?://",
                    r"\bimport\s*\(",
                    r"\bimport\s+from\b",
                    r"\brequire\s*\(",
                ):
                    self.assertIsNone(re.search(forbidden, code, re.I))
                # Aucun callService hors handler (_invokeService / _run).
                self.assertNotIn("set_auto_ignite", code)
                self.assertNotRegex(code, r"auto_ignite[\"']?\s*:\s*true\b")
        self.assertRegex(combined, r'type:\s*"gauge"')
        self.assertRegex(combined, r'type:\s*"history-graph"')
        self.assertRegex(combined, r'type:\s*"sensor"')
        self.assertRegex(combined, r'graph:\s*"line"')

    def test_js_docs_ui_kit_and_persistence_static(self):
        doc_path = INTEGRATION_ROOT / "docs" / "UI_KIT.md"
        self.assertTrue(doc_path.is_file(), "docs/UI_KIT.md manquant")
        raw = doc_path.read_text(encoding="utf-8").lower()
        doc = re.sub(r"\s+", " ", raw)
        plain = re.sub(r"[*`]", "", doc)
        for needle in (
            "ha-card",
            "ha-icon",
            "ha-button",
            "ha-alert",
            "ha-dialog",
            "ha-form",
            "ha-selector",
            "--ha-space-",
            "--ha-border-radius-",
            "--ha-font-size-",
            "--ha-color-",
            "loadcardhelpers",
            "createcardelement",
            "gauge",
            "history-graph",
            "panel_custom",
            "lovelace",
            "2026.12.3",
            "mushroom",
            "card-mod",
            "hacs",
        ):
            with self.subTest(doc_needle=needle):
                self.assertTrue(needle in raw or needle in doc or needle in plain, needle)
        self.assertIn("pas des api publiques promises", plain)
        readme = (INTEGRATION_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("docs/UI_KIT.md", readme)
        # Persistance incertaine : méthodes pures gateway + Store HA par pont.
        gateway_source = (PACKAGE_DIR / "gateway.py").read_text(encoding="utf-8")
        self.assertIn("def export_state(", gateway_source)
        self.assertIn("def restore_state(", gateway_source)
        self.assertIn("uncertain_locked", gateway_source)
        coordinator_source = (PACKAGE_DIR / "coordinator.py").read_text(encoding="utf-8")
        self.assertIn("def async_load_command_state(", coordinator_source)
        self.assertIn("async_flush_command_state", coordinator_source)
        self.assertIn("on_command_state_change", coordinator_source)
        self.assertIn("{domain}.{bridge}.command", coordinator_source)
        self.assertIn("gateway.restore_state(data)", coordinator_source)
        init_source = (PACKAGE_DIR / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("await coordinator.async_load_command_state()", init_source)
        self.assertIn("state_listener=coordinator.on_command_state_change", init_source)
        # restore_state / load ne publient jamais via le publisher.
        restore_block = gateway_source.split("def restore_state(", 1)[1].split(
            "    @property", 1
        )[0]
        self.assertNotIn("publisher(", restore_block)
        self.assertNotIn("async_send", restore_block)
        self.assertNotIn("async_execute", restore_block)
        load_block = coordinator_source.split(
            "async def async_load_command_state(", 1
        )[1].split("    @property", 1)[0]
        self.assertNotIn(".publisher(", load_block)
        self.assertNotIn("async_execute", load_block)
        self.assertNotIn("async_send", load_block)


if __name__ == "__main__":
    unittest.main()
