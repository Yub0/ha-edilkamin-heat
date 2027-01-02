"""QA/pentest independants des invariants M0-M4 (hors ligne, aucune nouvelle API M5).

Ces tests completent la suite existante sans dependre des interfaces M5 en cours :

* scan AST/statique du paquet : aucun client reseau, primitive dangereuse,
  ecriture fichier, publish MQTT direct ni ``auto_ignite=True`` litteral ;
* allowlist services UI JS, aucun controle actif ``auto_ignite``, pas de
  ``auto_ignite:true`` ni de service interdit, zero reseau/eval dans le JS ;
* jargon parent interdit et messages canoniques ;
* redaction des cles sensibles (variantes casse/espaces/camelCase) ;
* ``rejected:u1_unresolved`` n'est jamais un succes (override/authority/schedule) ;
* gateway : flags/gates forgees = 0 publish ; timeout = 1 publish max,
  incertain verrouille, aucun retry ni rejeu apres restauration ;
* HA : services admin refusent explicitement ``Unauthorized`` pour
  non-admin/system/inconnu (0 publish), ``set_auto_ignite`` refuse toutes les
  formes positives/ambigues (0 publish), ``set_capability_flags`` refuse les
  flags imbriques/non stricts sans effet de bord, options forgees rechargees
  sont clampees en live, multi-pont cible, diagnostics runtime absent caviardes.

Aucun reseau, aucun broker, aucun appel HA live, aucun publish reel.
"""
from __future__ import annotations

import ast
import copy
import json
import re
import sys
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
for _path in (str(TESTS_DIR.parent), str(TESTS_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from ha_guard import HAS_HA, SKIP_REASON  # noqa: E402
from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

FRONTEND_DIR = PACKAGE_DIR / "frontend"
PARENT_JS = FRONTEND_DIR / "edilkamin-parent-panel.js"
ADMIN_JS = FRONTEND_DIR / "edilkamin-admin-panel.js"
JS_FILES = (PARENT_JS, ADMIN_JS)
PY_FILES = sorted(PACKAGE_DIR.rglob("*.py"))
TEXT_FILES = sorted(
    p
    for p in PACKAGE_DIR.rglob("*")
    if p.is_file() and p.suffix in {".py", ".json", ".yaml", ".yml", ".js"}
)

FORBIDDEN_IMPORT_ROOTS = {
    "aiohttp",
    "aiomqtt",
    "ctypes",
    "ftplib",
    "gmqtt",
    "http",
    "httpx",
    "marshal",
    "mosquitto",
    "paho",
    "pickle",
    "requests",
    "shutil",
    "smtplib",
    "socket",
    "ssl",
    "subprocess",
    "telnetlib",
    "urllib",
    "urllib3",
    "webbrowser",
    "websockets",
}


def _strip_js_comments(source: str) -> str:
    source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    source = re.sub(r"(?m)^\s*//.*$", "", source)
    return source


def _strip_embedded_strings(source: str) -> str:
    return re.sub(
        r"const EDILKAMIN_STRINGS = \{.*?\n\};", "", source, flags=re.S
    )


def _js_call_service_matches(code: str):
    call_re = re.compile(
        r"callService\(\s*[\"']([^\"']+)[\"']\s*,\s*[\"']([^\"']+)[\"']",
        re.S,
    )
    return call_re.findall(code)


class StaticSupplyChainSafetyTest(unittest.TestCase):
    """Scans independants : reseau, primitives dangereuses, ecritures, auto_ignite."""

    def test_no_network_client_or_dangerous_primitive_in_production_python(self):
        for path in PY_FILES:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            rel = path.relative_to(PACKAGE_DIR)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root = alias.name.split(".")[0]
                        with self.subTest(file=str(rel), import_=alias.name):
                            self.assertNotIn(root, FORBIDDEN_IMPORT_ROOTS)
                elif isinstance(node, ast.ImportFrom):
                    root = (node.module or "").split(".")[0]
                    with self.subTest(file=str(rel), module=node.module):
                        self.assertNotIn(root, FORBIDDEN_IMPORT_ROOTS)
                    for alias in node.names:
                        with self.subTest(file=str(rel), imported=alias.name):
                            self.assertNotIn(alias.name, {"async_publish", "publish"})
                elif isinstance(node, ast.Attribute):
                    with self.subTest(file=str(rel), attr=node.attr):
                        self.assertNotIn(node.attr, {"async_publish"})
                    if isinstance(node.value, ast.Name) and node.value.id == "os":
                        with self.subTest(file=str(rel), os_attr=node.attr):
                            self.assertNotIn(
                                node.attr,
                                {"system", "popen", "remove", "unlink", "rmdir"},
                            )
                elif isinstance(node, ast.Name):
                    with self.subTest(file=str(rel), name=node.id):
                        self.assertNotEqual(node.id, "async_publish")
                elif isinstance(node, ast.Call):
                    func = node.func
                    if isinstance(func, ast.Name):
                        with self.subTest(file=str(rel), call=func.id):
                            self.assertNotIn(
                                func.id, {"eval", "exec", "compile", "open"}
                            )
                        if func.id == "__import__":
                            allowed = (
                                path.name == "panels.py"
                                and node.args
                                and isinstance(node.args[0], ast.Constant)
                                and node.args[0].value
                                == "homeassistant.components.panel_custom"
                            )
                            with self.subTest(file=str(rel), call="__import__"):
                                self.assertTrue(allowed)
                    elif isinstance(func, ast.Attribute):
                        if func.attr in {
                            "write_text",
                            "write_bytes",
                            "unlink",
                            "rmtree",
                        }:
                            with self.subTest(file=str(rel), call=func.attr):
                                self.fail(f"{rel}: ecriture/suppression fichier interdite")

    def test_no_direct_mqtt_publish_or_retained_command_or_forbidden_topic(self):
        for path in TEXT_FILES:
            text = path.read_text(encoding="utf-8", errors="ignore")
            rel = path.relative_to(PACKAGE_DIR)
            with self.subTest(file=str(rel)):
                self.assertNotRegex(text, r"\basync_publish\b")
                self.assertNotRegex(text, r"mqtt\.(?:async_)?publish")
                self.assertNotRegex(text, r"retain\s*[=:]\s*true\b", )
                self.assertNotIn("homeassistant/status", text)
                self.assertNotIn("homeassistant/discovery", text)
                self.assertNotIn("homeassistant/config", text)

    def test_no_literal_auto_ignite_true_in_production_python(self):
        for path in PY_FILES:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(path))
            rel = path.relative_to(PACKAGE_DIR)
            for node in ast.walk(tree):
                if isinstance(node, ast.Dict):
                    for key, value in zip(node.keys, node.values):
                        if (
                            isinstance(key, ast.Constant)
                            and key.value == "auto_ignite"
                            and isinstance(value, ast.Constant)
                            and value.value is True
                        ):
                            self.fail(f"{rel}: dict auto_ignite=True interdit")
                elif isinstance(node, ast.Assign):
                    if isinstance(node.value, ast.Constant) and node.value.value is True:
                        for target in node.targets:
                            name = (
                                target.id
                                if isinstance(target, ast.Name)
                                else target.attr
                                if isinstance(target, ast.Attribute)
                                else ""
                            )
                            if name == "auto_ignite":
                                self.fail(f"{rel}: assignation auto_ignite=True")
                elif isinstance(node, ast.AnnAssign):
                    if (
                        isinstance(node.target, ast.Name)
                        and node.target.id == "auto_ignite"
                        and isinstance(node.value, ast.Constant)
                        and node.value.value is True
                    ):
                        self.fail(f"{rel}: annotation auto_ignite=True")
                elif isinstance(node, ast.keyword):
                    if (
                        node.arg == "auto_ignite"
                        and isinstance(node.value, ast.Constant)
                        and node.value.value is True
                    ):
                        self.fail(f"{rel}: keyword auto_ignite=True")

    def test_command_contract_allowlist_and_topic_injection_rejected(self):
        protocol = load_pure("protocol")
        self.assertEqual(
            set(protocol.COMMAND_SUFFIXES),
            {"schedule/set", "override/set", "authority/set", "time/set"},
        )
        self.assertTrue(
            set(protocol.STATE_SUFFIXES).isdisjoint(protocol.COMMAND_SUFFIXES)
        )
        for suffix in protocol.COMMAND_SUFFIXES:
            self.assertNotIn("*", suffix)
            self.assertNotIn("#", suffix)
            self.assertTrue((PACKAGE_DIR).is_dir())
        for bad_bridge in ("322707E4/../x", "322707E4/#", "322707E4/+", " 322707E4", "322707E4 "):
            with self.subTest(bridge=bad_bridge):
                with self.assertRaises(ValueError):
                    protocol.topic(bad_bridge, "override/set")
        self.assertIsNone(
            protocol.suffix_from_topic("322707E4", "homeassistant/status")
        )
        self.assertIsNone(
            protocol.suffix_from_topic(
                "322707E4", "edilkamin/322707E4/homeassistant/status"
            )
        )
        self.assertIsNone(
            protocol.suffix_from_topic("322707E4", "edilkamin/OTHER/planner/state")
        )


class UiJavascriptSafetyTest(unittest.TestCase):
    """Allowlist JS, auto_ignite verrouille sans controle actif, zero reseau/eval."""

    def test_js_no_network_dynamic_eval_and_service_allowlist(self):
        const = load_pure("const")
        allowed_services = set(const.ALL_SERVICES)
        admin_only = set(const.ADMIN_SERVICES) | {
            "schedule_save_draft",
            "adopt_schedule",
        }
        parent_allowed = set(const.PARENT_SERVICES)
        forbidden_patterns = (
            r"\bfetch\s*\(",
            r"\bXMLHttpRequest\b",
            r"\bWebSocket\b",
            r"\bEventSource\b",
            r"sendBeacon",
            r"\bimportScripts\b",
            r"\beval\s*\(",
            r"\bnew\s+Function\b",
            r"document\.cookie",
            r"localStorage",
            r"sessionStorage",
            r"https?://",
            r"//cdn",
            r"\bimport\s*\(",
            r"\bimport\s+from\b",
            r"\brequire\s*\(",
        )
        for path in JS_FILES:
            source = path.read_text(encoding="utf-8")
            code = _strip_js_comments(source)
            for pattern in forbidden_patterns:
                with self.subTest(file=path.name, pattern=pattern):
                    self.assertIsNone(re.search(pattern, code, re.I))
            self.assertNotRegex(code, r"auto_ignite[\"']?\s*:\s*true\b")
            matches = _js_call_service_matches(code)
            self.assertTrue(matches, path.name)
            occurrences = len(re.findall(r"(?<![\w$])callService\s*\(", code))
            self.assertEqual(len(matches), occurrences, path.name)
            for domain, service in matches:
                with self.subTest(file=path.name, service=service):
                    self.assertEqual(domain, "edilkamin_heat")
                    self.assertIn(service, allowed_services)
                    self.assertNotEqual(service, "set_auto_ignite")
                    self.assertNotIn(service, {"set_capability_flags", "acknowledge_alert"})
                    if path is PARENT_JS:
                        self.assertIn(service, parent_allowed)
                        self.assertNotIn(service, admin_only)
        parent_code = _strip_js_comments(PARENT_JS.read_text(encoding="utf-8"))
        parent_source = PARENT_JS.read_text(encoding="utf-8")
        self.assertNotIn("auto_ignite", parent_source)
        for forbidden in (
            "set_authority",
            "publish_schedule",
            "schedule_save_draft",
            "adopt_schedule",
            "set_maintenance",
            "reset_alarm",
            "reload_diagnostics",
        ):
            with self.subTest(parent_forbidden=forbidden):
                self.assertNotIn(forbidden, parent_code)

    def test_admin_auto_ignite_is_display_only_and_locked(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        code = _strip_js_comments(_strip_embedded_strings(source))
        for forbidden in (
            "set_auto_ignite",
            'name="auto_ignite"',
            "id=\"auto_ignite\"",
            'data-prepare="auto_ignite"',
            'data-action="auto_ignite"',
            "auto_ignite:",
            "auto_ignite =",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, code)
        self.assertNotRegex(code, r"auto_ignite[\"']?\s*:\s*true\b")
        # Toute mention restante est un libelle verrouille ou une lecture d'etat
        # (les cles de traduction M5 verrouillees du type lock_auto_ignite sont admises).
        for match in re.finditer(r"auto_ignite", code):
            start = max(0, match.start() - 120)
            end = min(len(code), match.end() + 120)
            context = code[start:end]
            with self.subTest(context=context):
                allowed = (
                    re.search(
                        r't\["admin\.[a-z0-9_.]*auto_ignite[a-z0-9_.]*"\]', context
                    )
                    is not None
                    or re.search(r'_(?:value|findState)\("auto_ignite"', context) is not None
                    or "_autoIgniteView" in context
                    or "autoView" in context
                    or re.search(
                        r'auto_ignite_(?:[a-z_]+)|current_firmware_auto_ignite',
                        context,
                    )
                    is not None
                )
                self.assertTrue(allowed, context)
        self.assertNotRegex(code, r"<(?:ha-switch|input|select)[^>]*auto_ignite")
        self.assertIn("admin.security.auto_ignite_locked", source)
        self.assertIn("admin.security.auto_ignite_reason", source)
        self.assertIn("admin.action.auto_ignite_locked", source)
        self.assertIn('t["admin.action.auto_ignite_locked"]', source)
        # Le verrou reste un texte/état, jamais un contrôle actif.
        self.assertNotIn("data-prepare=\"auto_ignite\"", code)
        self.assertNotIn("data-action=\"auto_ignite\"", code)

    def test_parent_strings_zero_jargon_and_canonical_messages(self):
        ui = load_pure("ui_strings")
        self.assertEqual(ui.parent_text_violations(), [])
        self.assertEqual(ui.parity_violations(), [])
        for lang in ("fr", "en"):
            for key, value in ui.PANEL_STRINGS[lang].items():
                if not key.startswith("parent."):
                    continue
                low = value.casefold()
                for word in ui.FORBIDDEN_PARENT_WORDS:
                    if key == "parent.incident.uncertain" and word.casefold() in (
                        "incertain",
                        "uncertain",
                    ):
                        continue
                    with self.subTest(lang=lang, key=key, word=word):
                        self.assertNotIn(word.casefold(), low)
        fr = ui.PANEL_STRINGS["fr"]
        self.assertEqual(
            fr["parent.incident.unreachable"]
            + " "
            + fr["parent.incident.help_remote"],
            ui.PARENT_MESSAGE_UNREACHABLE,
        )
        self.assertEqual(fr["parent.incident.stale"], ui.PARENT_MESSAGE_STALE)
        self.assertEqual(
            fr["parent.incident.safety"]
            + " "
            + fr["parent.incident.safety_help"],
            ui.PARENT_MESSAGE_SECURITY,
        )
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
        for phrase in (
            "ne redémarre pas tout seul",
            "il ne redémarre pas",
            "ne redémarrera pas",
            "ne redémarrera pas tout seul",
            "ne redémarra pas",
            "it will not restart",
            "it won't restart",
            "restart by itself",
        ):
            for lang in ("fr", "en"):
                for key, value in ui.PANEL_STRINGS[lang].items():
                    if key.startswith("parent."):
                        with self.subTest(phrase=phrase, lang=lang, key=key):
                            self.assertNotIn(
                                phrase, value.casefold().replace("’", "'")
                            )
        self.assertFalse(hasattr(ui, "PARENT_MESSAGE_UNAVAILABLE"))
        for old_key in (
            "parent.state.unavailable",
            "parent.state.safety_call",
            "parent.messages.unreachable",
            "parent.messages.security",
            "parent.messages.stale",
            "parent.messages.none",
            "parent.actions.disabled_note",
            "parent.remote_reminder",
            "parent.contact_reminder",
        ):
            with self.subTest(old_key=old_key):
                self.assertNotIn(old_key, ui.FR)
                self.assertNotIn(old_key, ui.EN)
        # Règle d'or : télécommande / contact uniquement dans parent.incident.*.
        for lang, mapping in ui.PANEL_STRINGS.items():
            for key, value in mapping.items():
                if not key.startswith("parent.") or key.startswith("parent.incident."):
                    continue
                with self.subTest(lang=lang, key=key):
                    low = value.casefold()
                    for term in ("télécommande", "remote control", "appelez", "contact"):
                        self.assertNotIn(term, low)


class RedactionAndRejectionTest(unittest.TestCase):
    """Caviardage independant + refus firmware u1 jamais transforme en succes."""

    def test_redaction_covers_sensitive_options_and_normalized_variants(self):
        const = load_pure("const")
        redaction = load_pure("redaction")
        sensitive = {
            const.CONF_NOTIFY_SERVICE,
            const.CONF_CONTACT_NAME,
            const.CONF_CONTACT_PHONE,
            "deadman_url",
            "ping_url",
            "webhook_url",
            "token",
            "api_key",
            "password",
            "user_id",
            "context_user_id",
        }
        self.assertTrue(sensitive <= set(redaction.REDACT_KEYS))
        payload = {
            "ContactPhone": "0611223344",
            "contact phone": "0622334455",
            "DEADMAN-URL": "https://hc-ping.com/SECRET-QA",
            "pingUrl": "https://kuma/SECRET-QA2",
            "API-KEY": "tok_SECRET_QA",
            "Context User Id": "user-SECRET-QA",
            "nested": [
                {"NotifyService": "notify.mobile_app_SECRET_QA"},
                {"ContactName": "Maman SECRET-QA"},
                {"safe": "visible"},
            ],
            "flags": {"observe": True},
        }
        snapshot = copy.deepcopy(payload)
        result = redaction.redact_data(payload)
        self.assertEqual(payload, snapshot)
        dumped = json.dumps(result, sort_keys=True)
        for secret in (
            "0611223344",
            "0622334455",
            "SECRET-QA",
            "SECRET_QA",
        ):
            self.assertNotIn(secret, dumped)
        self.assertEqual(result["nested"][2], {"safe": "visible"})
        self.assertEqual(result["flags"], {"observe": True})
        self.assertEqual(dumped.count(redaction.REDACTED), 8)

    def test_rejected_u1_unresolved_is_never_success(self):
        commands = load_pure("commands")
        schedule = load_pure("schedule")
        cid = "ord-20261226T143000-001"
        sent = 1798295400.0
        at = "2026-12-26T14:30:02Z"
        rejected_raw = (
            "rejected:u1_unresolved",
            " REJECTED:U1_UNRESOLVED ",
            "rejected:u1_unresolved_extra",
            "rejected",
            "ignored:u1_unresolved",
            "failed:u1_unresolved",
        )
        for action in ("set_authority", "boost"):
            for raw in rejected_raw:
                snap = {
                    "fresh": True,
                    "command_result": {
                        "v": 1,
                        "id": cid,
                        "status": raw,
                        "at": at,
                    },
                }
                state, reason = commands.confirmation_outcome(
                    {"id": cid, "action": action, "suffix": "override/set"},
                    snap,
                    sent,
                )
                with self.subTest(action=action, status=raw):
                    self.assertEqual(state, "rejected")
                    self.assertEqual(reason, raw.strip())
        for status_text, reason_text in (
            ("rejected:u1_unresolved", "u1_unresolved"),
            ("validated", "rejected:u1_unresolved"),
        ):
            state, detail = schedule.schedule_publish_outcome(
                {
                    "action": "publish_schedule",
                    "suffix": "schedule/set",
                    "hash": "c32cac64",
                    "canonical": "{}",
                },
                {
                    "fresh": True,
                    "schedule_status": {
                        "status": status_text,
                        "reason": reason_text,
                        "at": at,
                    },
                },
                sent,
            )
            with self.subTest(schedule=status_text, reason=reason_text):
                self.assertEqual(state, "rejected")
                self.assertTrue(detail)
        self.assertNotIn("rejected:u1_unresolved", commands.SUCCESS_STATUSES)


class IndependentGatewaySafetyTest(unittest.IsolatedAsyncioTestCase):
    """Gateway pur : flags/gates forgees 0 publish, timeout incertain sans retry."""

    @staticmethod
    def _snapshot(**overrides):
        snap = {
            "authority_mode": "esp",
            "authority_state": {"v": 1, "mode": "esp", "auto_ignite": False},
            "bridge_online": True,
            "fresh": True,
            "stale": False,
            "stove_reachable": True,
            "planner_state": "auto",
            "last_result": "confirmed",
            "override": {},
            "override_state": {},
            "override_mode": None,
            "heating_state": "heating",
            "uncertain": False,
            "alarm_active": False,
            "safe_active": False,
            "maintenance": False,
            "time_valid": "ON",
            "schedule_valid": True,
            "command_result": {},
            "command_in_flight": False,
            "bridge_alert": None,
        }
        snap.update(overrides)
        return snap

    @staticmethod
    def _spy(calls):
        def _publisher(*args, **kwargs):
            calls.append((args, kwargs))

        return _publisher

    async def test_forged_flags_gates_and_auto_ignite_publish_zero(self):
        gateway_mod = load_pure("gateway")
        flags_mod = load_pure("flags")
        gates_mod = load_pure("gates")
        commands = load_pure("commands")
        snapshot = self._snapshot()
        # 1) Flag auto_ignite forge a True : refuse avant tout publish.
        calls = []
        gateway = gateway_mod.CommandGateway(
            flags=flags_mod.CapabilityFlags(
                observe=False,
                auto_ignite=True,
                parent_actions=True,
                safe_reset_admin=True,
                admin_planning=True,
            ),
            authority_mode="esp",
            publisher=self._spy(calls),
            gates=gates_mod.m3_unlocked_gates(),
            state_provider=lambda: snapshot,
        )
        for action, role, params, confirmed in (
            ("boost", commands.ROLE_PARENT, {}, True),
            ("set_authority", commands.ROLE_ADMIN, {"mode": "esp"}, True),
            ("stop", commands.ROLE_PARENT, {}, False),
        ):
            result = await gateway.async_execute(
                action,
                role=role,
                confirmed=confirmed,
                params=params,
                snapshot=snapshot,
            )
            with self.subTest(action=action):
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "auto_ignite_locked")
        self.assertEqual(calls, [])
        self.assertEqual(gateway.publishes, 0)

        # 2) Observe False force mais gates live verrouillees : 0 publish.
        calls = []
        gateway = gateway_mod.CommandGateway(
            flags=flags_mod.CapabilityFlags(
                observe=False,
                parent_actions=True,
                safe_reset_admin=True,
                admin_planning=True,
            ),
            authority_mode="shadow",
            publisher=self._spy(calls),
            gates=gates_mod.locked_gates(),
            state_provider=lambda: snapshot,
        )
        result = await gateway.async_execute(
            "set_authority",
            role=commands.ROLE_ADMIN,
            confirmed=True,
            params={"mode": "esp"},
            snapshot=snapshot,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "capability_locked_until_gates")
        self.assertEqual(calls, [])
        self.assertEqual(gateway.publishes, 0)

        # 3) Low-level async_send respecte observe/shadow/ha/auto_ignite.
        accepted = {"schedule/set", "override/set", "authority/set", "time/set"}
        payload = '{"v":1,"id":"ord-20261226T143000-001","action":"stop"}'
        for kwargs, expected in (
            ({"observe": True}, "observe_read_only"),
            ({"observe": False, "authority": "shadow"}, "shadow_read_only"),
            ({"observe": False, "authority": "ha"}, "authority_ha"),
            ({"observe": False, "authority": "esp", "auto_ignite": True}, "auto_ignite_locked"),
        ):
            calls = []
            flags = flags_mod.CapabilityFlags(
                observe=kwargs.get("observe", True),
                auto_ignite=kwargs.get("auto_ignite", False),
            )
            gateway = gateway_mod.CommandGateway(
                flags=flags,
                authority_mode=kwargs.get("authority", "shadow"),
                publisher=self._spy(calls),
            )
            for suffix in accepted:
                result = await gateway.async_send(suffix, payload)
                with self.subTest(kwargs=kwargs, suffix=suffix):
                    self.assertFalse(result.ok)
                    self.assertFalse(result.published)
                    self.assertEqual(result.reason, expected)
            self.assertEqual(calls, [])
            self.assertEqual(gateway.publishes, 0)

    async def test_timeout_locks_uncertain_single_publish_no_retry_no_replay(self):
        gateway_mod = load_pure("gateway")
        flags_mod = load_pure("flags")
        gates_mod = load_pure("gates")
        commands = load_pure("commands")
        snapshot = self._snapshot()
        calls = []
        now = [1798295400.0]

        async def _noop_sleep(_seconds):
            return None

        gateway = gateway_mod.CommandGateway(
            flags=flags_mod.CapabilityFlags(
                observe=False, parent_actions=True, safe_reset_admin=True
            ),
            authority_mode="esp",
            publisher=self._spy(calls),
            gates=gates_mod.m3_unlocked_gates(),
            state_provider=lambda: snapshot,
            clock=lambda: now[0],
            confirmation_timeout_s=0.0,
            poll_interval_s=0.0,
            sleep=_noop_sleep,
        )
        result = await gateway.async_execute(
            "boost",
            role=commands.ROLE_PARENT,
            confirmed=True,
            params={},
            snapshot=snapshot,
        )
        self.assertFalse(result.ok)
        self.assertFalse(result.confirmed)
        self.assertTrue(result.uncertain)
        self.assertTrue(result.published)
        self.assertEqual(result.status, "uncertain")
        self.assertEqual(result.reason, "uncertain_timeout")
        self.assertEqual(len(calls), 1)
        args, kwargs = calls[0]
        self.assertTrue(args[0].endswith("/override/set"))
        self.assertEqual(kwargs.get("qos"), 0)
        self.assertIs(kwargs.get("retain"), False)
        self.assertEqual(gateway.publishes, 1)
        self.assertEqual(gateway.timeouts, 1)
        self.assertTrue(gateway.uncertain_locked)
        # Aucun retry tant que le verrou incertain est actif.
        again = await gateway.async_execute(
            "boost",
            role=commands.ROLE_PARENT,
            confirmed=True,
            params={},
            snapshot=snapshot,
        )
        self.assertFalse(again.ok)
        self.assertFalse(again.published)
        self.assertEqual(again.reason, "command_uncertain_locked")
        self.assertEqual(len(calls), 1)
        # Restauration sur une nouvelle instance : verrou seul, aucun rejeu.
        restored_calls = []
        restored = gateway_mod.CommandGateway(
            flags=flags_mod.CapabilityFlags(
                observe=False, parent_actions=True, safe_reset_admin=True
            ),
            authority_mode="esp",
            publisher=self._spy(restored_calls),
            gates=gates_mod.m3_unlocked_gates(),
            state_provider=lambda: snapshot,
            clock=lambda: now[0],
            confirmation_timeout_s=0.0,
            poll_interval_s=0.0,
            sleep=_noop_sleep,
        )
        self.assertTrue(restored.restore_state(gateway.export_state()))
        self.assertTrue(restored.uncertain_locked)
        replay = await restored.async_execute(
            "boost",
            role=commands.ROLE_PARENT,
            confirmed=True,
            params={},
            snapshot=snapshot,
        )
        self.assertFalse(replay.ok)
        self.assertFalse(replay.published)
        self.assertEqual(replay.reason, "command_uncertain_locked")
        self.assertEqual(restored_calls, [])
        self.assertEqual(restored.publishes, 0)


if not HAS_HA:

    class TestRequiresHomeAssistant(unittest.TestCase):
        @unittest.skip(SKIP_REASON)
        def test_requires_homeassistant(self):
            self.assertTrue(True)

else:
    from types import SimpleNamespace

    import pytest
    from homeassistant.core import Context, HomeAssistant
    from homeassistant.exceptions import ServiceValidationError, Unauthorized

    from custom_components.edilkamin_heat.const import (
        ALL_SERVICES,
        CONF_FLAGS,
        DOMAIN,
    )
    from custom_components.edilkamin_heat.diagnostics import (
        async_get_config_entry_diagnostics,
    )
    from ha_helpers import (
        DEFAULT_BRIDGE_ID,
        create_entry_via_flow,
        patch_probe,
        prepare_hass,
    )

    REDACTED = "**REDACTED**"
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

    def _fake_auth(hass, monkeypatch):
        async def _fake_get_user(user_id):
            if user_id == "admin-1":
                return SimpleNamespace(id=user_id, is_admin=True)
            if user_id == "parent-1":
                return SimpleNamespace(id=user_id, is_admin=False)
            return None

        monkeypatch.setattr(hass.auth, "async_get_user", _fake_get_user)

    async def _call(hass, service, data=None, user_id=None):
        context = Context(user_id=user_id) if user_id is not None else Context()
        await hass.services.async_call(
            DOMAIN,
            service,
            data or {},
            blocking=True,
            context=context,
        )

    def _spy_gateway(runtime):
        calls = []

        def _publisher(*args, **kwargs):
            calls.append((args, kwargs))

        runtime.gateway.publisher = _publisher
        return calls

    async def test_admin_services_require_real_admin_unauthorized_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        _fake_auth(hass, monkeypatch)
        runtime = entry.runtime_data
        calls = _spy_gateway(runtime)
        fields = {
            "acknowledge_alert": {"key": "alarm_active"},
            "schedule_save_draft": {"schedule": {}},
            "publish_schedule": {"schedule": {}, "confirmed": True},
            "safe": {"enabled": True, "confirmed": True},
            "reset_alarm": {"cause": "test", "confirmed": True},
            "set_authority": {"mode": "esp", "confirmed": True},
            "sync_time": {"epoch": 1767000000, "confirmed": True},
            "set_maintenance": {"enabled": True},
            "set_auto_ignite": {"auto_ignite": True, "confirmed": True},
            "set_capability_flags": {"flags": {"alerts": False}},
            "adopt_schedule": {},
            "reload_diagnostics": {},
        }
        assert ADMIN_SERVICES == set(fields)
        assert ADMIN_SERVICES <= set(ALL_SERVICES)
        for service in sorted(ADMIN_SERVICES):
            payload = {"config_entry_id": entry.entry_id, **fields[service]}
            for user_id in (None, "parent-1", "ghost"):
                with pytest.raises(Unauthorized):
                    await _call(hass, service, payload, user_id=user_id)
        assert calls == []
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0
        assert runtime.flags.observe is True
        assert runtime.flags.auto_ignite is False

    async def test_set_auto_ignite_admin_matrix_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        _fake_auth(hass, monkeypatch)
        runtime = entry.runtime_data
        calls = _spy_gateway(runtime)
        before_options = copy.deepcopy(dict(entry.options))
        refused = (
            {"auto_ignite": True},
            {"auto_ignite": True, "confirmed": True},
            {"enabled": True, "confirmed": True},
            {"value": True},
            {"auto_ignite": "true"},
            {"auto_ignite": 1},
            {"auto_ignite": [True]},
            {"auto_ignite": {"v": True}},
            {"auto_ignite": "false"},
            {"auto_ignite": None},
            {"enabled": "false"},
            {"value": 0},
            {"auto_ignite": True, "enabled": False},
        )
        for data in refused:
            with pytest.raises(ServiceValidationError):
                await _call(
                    hass,
                    "set_auto_ignite",
                    {"config_entry_id": entry.entry_id, **data},
                    user_id="admin-1",
                )
        noop = (
            {"auto_ignite": False},
            {"enabled": False},
            {"value": False},
        )
        for data in noop:
            # F-05: no ambiguous success; explicit refusal with firmware unchanged.
            with pytest.raises(ServiceValidationError) as excinfo:
                await _call(
                    hass,
                    "set_auto_ignite",
                    {"config_entry_id": entry.entry_id, **data},
                    user_id="admin-1",
                )
            assert "noop_local_firmware_unchanged" in str(excinfo.value)
        # Alias contradictoires : jamais de publish ni d'activation, quel que
        # soit le resultat (refus strict ou noop) selon l'implementation.
        for data in (
            {"auto_ignite": False, "enabled": True},
            {"auto_ignite": False, "value": True},
        ):
            try:
                await _call(
                    hass,
                    "set_auto_ignite",
                    {"config_entry_id": entry.entry_id, **data},
                    user_id="admin-1",
                )
            except ServiceValidationError:
                pass
        await hass.async_block_till_done()
        assert calls == []
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0
        assert runtime.flags.auto_ignite is False
        assert runtime.gateway.flags.auto_ignite is False
        assert dict(entry.options) == before_options
        assert entry.options[CONF_FLAGS]["auto_ignite"] is False

    async def test_set_capability_flags_nested_forgery_refused_no_side_effect(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        _fake_auth(hass, monkeypatch)
        runtime = entry.runtime_data
        calls = _spy_gateway(runtime)
        before_options = copy.deepcopy(dict(entry.options))
        refused = (
            {"flags": {"auto_ignite": True}},
            {"flags": {"auto_ignite": "true"}},
            {"flags": {"observe": False}},
            {"flags": {"observe": 0}},
            {"flags": {"parent_actions": True}},
            {"flags": {"admin_planning": True}},
            {"flags": {"safe_reset_admin": True}},
            {"flags": {"deadman": True}},
            {"flags": {"alerts": "true"}},
            {"flags": {"alerts": 1}},
            {"flags": {"unknown_flag": True}},
        )
        for data in refused:
            with pytest.raises(ServiceValidationError):
                await _call(
                    hass,
                    "set_capability_flags",
                    {"config_entry_id": entry.entry_id, **data},
                    user_id="admin-1",
                )
            assert dict(entry.options) == before_options
            assert runtime.flags.observe is True
            assert runtime.flags.auto_ignite is False
        await hass.async_block_till_done()
        assert calls == []
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0
        assert runtime.flags.observe is True
        assert runtime.flags.auto_ignite is False

    async def test_live_entry_forged_options_clamped_after_reload_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        forged = {
            "capability_flags": {
                "observe": False,
                "alerts": True,
                "parent_actions": True,
                "admin_planning": True,
                "deadman": True,
                "safe_reset_admin": True,
                "auto_ignite": True,
            },
            "observe": False,
            "auto_ignite": True,
            "parent_actions": True,
            "admin_planning": True,
            "safe_reset_admin": True,
            "deadman": True,
            "alerts": True,
            "contact_phone": "0600000000",
        }
        hass.config_entries.async_update_entry(entry, options=forged)
        assert await hass.config_entries.async_reload(entry.entry_id) is True
        await hass.async_block_till_done()
        runtime = entry.runtime_data
        flags = runtime.flags
        assert flags.observe is True
        assert flags.alerts is True
        assert flags.auto_ignite is False
        assert flags.parent_actions is False
        assert flags.admin_planning is False
        assert flags.deadman is False
        assert flags.safe_reset_admin is False
        assert runtime.gateway.flags.observe is True
        assert runtime.gateway.flags.auto_ignite is False
        assert runtime.gateway.gates.m3_actions_ready() is False
        assert runtime.gateway.gates.m4_planning_ready() is False
        assert runtime.gateway.authority_mode == "shadow"
        assert runtime.gateway.publishes == 0
        assert fake.publish_calls == []
        assert len(fake.active_subscriptions) == 18
        # Publisher live toujours volontairement desactive.
        with pytest.raises(RuntimeError):
            await runtime.gateway.publisher(
                "edilkamin/x/override/set", "{}", qos=0, retain=False
            )
        diagnostics = await async_get_config_entry_diagnostics(hass, entry)
        dumped = json.dumps(diagnostics, default=str)
        assert "0600000000" not in dumped
        assert diagnostics["flags"]["observe"] is True
        assert diagnostics["flags"]["auto_ignite"] is False
        assert diagnostics["counters"]["publishes"] == 0

    async def test_multi_bridge_ack_alert_targeted_and_diagnostics_runtime_missing(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry_a = await create_entry_via_flow(hass, bridge_id="AAAAAAAA")
        entry_b = await create_entry_via_flow(hass, bridge_id="BBBBBBBB")
        _fake_auth(hass, monkeypatch)
        with pytest.raises(ServiceValidationError) as excinfo:
            await _call(
                hass,
                "acknowledge_alert",
                {"key": "alarm_active"},
                user_id="admin-1",
            )
        assert "config_entry_id_required" in str(excinfo.value)
        journal_a_before = len(entry_a.runtime_data.coordinator.journal)
        journal_b_before = len(entry_b.runtime_data.coordinator.journal)
        await _call(
            hass,
            "acknowledge_alert",
            {"config_entry_id": entry_a.entry_id, "key": "alarm_active"},
            user_id="admin-1",
        )
        await hass.async_block_till_done()
        assert len(entry_a.runtime_data.coordinator.journal) > journal_a_before
        assert len(entry_b.runtime_data.coordinator.journal) == journal_b_before
        assert fake.publish_calls == []

        fake_entry = SimpleNamespace(
            entry_id="qa-entry",
            title="Poêle",
            runtime_data=None,
            data={
                "bridge_id": "322707E4",
                "room": "Salon",
                "contact_phone": "0699887766",
            },
            options={
                "ContactPhone": "0611223344",
                "DeadmanUrl": "https://hc-ping.com/SECRET-DIAG",
                "nested": [{"notify_service": "notify.mobile_app_SECRET_DIAG"}],
            },
        )
        diagnostics = await async_get_config_entry_diagnostics(None, fake_entry)
        dumped = json.dumps(diagnostics, sort_keys=True)
        for secret in (
            "0699887766",
            "0611223344",
            "SECRET-DIAG",
            "SECRET_DIAG",
        ):
            assert secret not in dumped
        assert REDACTED in dumped
        assert diagnostics["error"] == "runtime_not_loaded"
        assert diagnostics["counters"]["publishes"] == 0
        assert diagnostics["gates"]["ready"] is False
        assert diagnostics["gates"]["auto_ignite_gates_ready"] is False
        assert all(value is False for value in diagnostics["gates"]["values"].values())
        assert (
            diagnostics["schedule"]["lock_reason"]
            == "capability_locked_until_m3:admin_planning"
        )


if __name__ == "__main__":
    unittest.main()
