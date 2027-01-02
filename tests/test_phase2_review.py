"""Tests phase 2 revue F-01..F-16 : UI statique, gateway, alertes, M5 provenance, M6 garde."""
from __future__ import annotations

import ast
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
INTEGRATION_ROOT = TESTS_DIR.parent
for _path in (str(INTEGRATION_ROOT), str(TESTS_DIR), str(INTEGRATION_ROOT / "tools")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

auto_mod = load_pure("auto_ignite")
alerts_mod = load_pure("alerts")
commands_mod = load_pure("commands")
flags_mod = load_pure("flags")
gates_mod = load_pure("gates")
gateway_mod = load_pure("gateway")
panels_mod = load_pure("panels")
repairs_mod = load_pure("repairs")
ui = load_pure("ui_strings")
import m6_common as m6  # noqa: E402

PARENT_JS = PACKAGE_DIR / "frontend" / "edilkamin-parent-panel.js"
ADMIN_JS = PACKAGE_DIR / "frontend" / "edilkamin-admin-panel.js"
PACKAGE_ROOT = PACKAGE_DIR


def _strip_comments(source: str) -> str:
    import re

    source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    source = re.sub(r"(?m)^\s*//.*$", "", source)
    return source


class Phase2ParentStaticTest(unittest.TestCase):
    def test_f01_state_aware_actions_only_stop_in_danger_and_contract_locked(self):
        source = PARENT_JS.read_text(encoding="utf-8")
        code = _strip_comments(source)
        self.assertIn("showOnlyStop", code)
        self.assertIn("stopEnabled", code)
        self.assertIn("otherActionsEnabled", code)
        self.assertIn("degradedSafety", code)
        self.assertIn("PARENT_CONTRACT_EXTENSION_ACTIONS", code)
        self.assertIn("_canExecuteAction", code)
        render = code[code.find("_renderActions(") : code.find("_renderConfirm(")]
        self.assertIn("stopEnabled", render)
        self.assertIn("otherActionsEnabled", render)
        self.assertIn("contractExtensionsEnabled", render)
        self.assertRegex(render, r"if\s*\(\s*!\s*view\.actionsEnabled\s*\)\s*return")
        # Stop is enabled while bridge online; non-stop require safe conditions.
        self.assertRegex(
            code,
            r"stopEnabled\s*=\s*Boolean\(actionsEnabled\s*&&\s*bridgeOnline\s*&&\s*!bridgeOffline\)",
        )
        self.assertRegex(
            code,
            r"otherActionsEnabled\s*=\s*Boolean\(\s*stopEnabled\s*&&\s*valuesFresh\s*&&\s*!degradedSafety",
        )
        # No greyed buttons / contract-locked notes on parent surface anymore.
        self.assertNotIn("parent.actions.contract_locked", source)
        self.assertNotIn("parent.actions.disabled_note", source)
        self.assertNotIn("parent.actions.stop_only_banner", source)
        self.assertNotIn("parent.actions.degraded_banner", source)
        self.assertIn("parent.incident.help_remote", source)
        self.assertIn("parent.action.stop", source)
        self.assertIn("parent.action.boost", source)
        # En état dégradé/incident, seul Arrêter est rendu (confirmation en incertain).
        self.assertRegex(
            render,
            r"if\s*\(\s*view\.incident\s*\)\s*\{[\s\S]{0,240}parent\.action\.stop",
        )
        self.assertRegex(
            render,
            r"if\s*\(\s*!otherActionsEnabled\s*\)\s*\{[\s\S]{0,260}parent\.action\.stop",
        )
        # Click handler guards server-side conditions before dispatching.
        click = code[code.find("async _onActionClick(") :]
        self.assertIn("_canExecuteAction(actionKey, view)", click)
        self.assertIn("if (!this._actionsEnabled()) return;", click)

    def test_f02_unified_valuesfresh_target_room_and_lwt_offline(self):
        source = PARENT_JS.read_text(encoding="utf-8")
        code = _strip_comments(source)
        end = code.find("_actionButton(")
        if end == -1:
            end = code.find("_renderIncident(")
        compute = code[code.find("_computeView(") : end]
        self.assertRegex(
            compute,
            r"valuesFresh\s*=\s*Boolean\([\s\S]{0,160}!stale\s*&&\s*bridgeOnline\s*&&\s*!bridgeOffline[\s\S]{0,80}heating\s*\)",
        )
        self.assertRegex(
            compute,
            r"bridgeOffline\s*=\s*alertKeys\.includes\(\"bridge_offline\"\)\s*\|\|\s*!bridgeOnline",
        )
        # Target and room are hidden (« — » / « Pièce — ») outside valuesFresh.
        self.assertRegex(
            compute,
            r"hideValues\s*=\s*Boolean\([^)]*incident[^)]*valuesFresh",
        )
        self.assertIn('t["parent.target.missing"]', compute)
        self.assertIn('t["parent.room.missing"]', compute)
        self.assertIn("_isRoomFresh(roomState)", compute)
        # Freshness requires explicit proof (stale === false or fresh === true).
        self.assertIn("attrs.stale === false || attrs.fresh === true", code)
        self.assertIn("last_reported || state.last_updated || state.last_changed", code)
        self.assertIn('state.state === "unavailable"', code)
        self.assertIn('state.state === "unknown"', code)
        # FR/EN stale/incident message parity.
        self.assertEqual(ui.FR["parent.state.stale"], "Informations pas à jour")
        self.assertEqual(ui.EN["parent.state.stale"], "Information not up to date")
        self.assertEqual(
            ui.FR["parent.incident.stale"], "Les informations ne sont pas à jour."
        )

    def test_f07_contact_parent_injected_or_remote_fallback(self):
        source = PARENT_JS.read_text(encoding="utf-8")
        self.assertIn("parent_contact", source)
        self.assertIn("parent.incident.help_contact", source)
        self.assertRegex(source, r'replace\(\s*"\{contact\}",\s*parentContact\s*\)')
        self.assertIn("parent.incident.help_remote", source)
        self.assertNotIn("parent.contact_reminder", source)
        self.assertNotIn("parent.remote_reminder", source)
        default = panels_mod.panel_specs("322707E4", entry_id="e1")
        self.assertEqual(default[0]["config"]["parent_contact"], "")
        with_contact = panels_mod.panel_specs(
            "322707E4", entry_id="e1", parent_contact="  Maman — 0601020304  "
        )
        self.assertEqual(
            with_contact[0]["config"]["parent_contact"], "Maman — 0601020304"
        )
        self.assertNotIn("contact_phone", source)
        self.assertNotIn("contact_name", source)
        self.assertEqual(ui.parity_violations(), [])
        self.assertEqual(ui.parent_text_violations(), [])


class Phase2AdminStaticTest(unittest.TestCase):
    def test_f04_runtime_driven_banners_locks_and_active_capabilities(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        code = _strip_comments(source)
        self.assertIn("_runtimeView()", code)
        self.assertIn("anyActive", code)
        self.assertIn("active_note", code)
        self.assertIn("publication_active", code)
        self.assertIn("title_active", code)
        self.assertRegex(code, r"activeList|activeItems|active_capabilities")
        self.assertRegex(code, r"lockedList|lockedItems|locked_capabilities|lock_parent_actions")
        self.assertRegex(
            code,
            r"\?\s*t\[\"admin\.security\.publication_active\"\]\s*:\s*t\[\"admin\.security\.publication_none\"\]",
        )
        # Header and security status are runtime-driven, without ha-alert.
        self.assertRegex(code, r"headerActive|runtimeHeader\.anyActive|runtime\.anyActive")
        self.assertIn("runtime.anyActive", code)
        header = code[code.find("_renderHeader(") : code.find("_renderConnectivity(")]
        self.assertNotIn("<ha-alert", header)
        self.assertNotIn(
            'if (runtime.anyActive) { t["admin.security.publication_none"] }',
            code,
        )
        self.assertRegex(code, r"admin\.security\.active_note")
        self.assertRegex(code, r"admin\.security\.observe")
        for lang in ("fr", "en"):
            strings = ui.PANEL_STRINGS[lang]
            for key in (
                "admin.security.active_note",
                "admin.security.publication_active",
                "admin.security.title_active",
                "admin.security.active_capabilities",
                "admin.security.parent_actions_active",
                "admin.security.admin_actions_active",
                "admin.security.admin_planning_active",
                "admin.security.auto_ignite_active",
            ):
                self.assertIn(key, strings)
                self.assertTrue(strings[key].strip())
            self.assertNotIn(
                "0 publish", strings["admin.security.publication_none"].lower()
            )
            self.assertIn(
                "aucune écriture" if lang == "fr" else "no write",
                strings["admin.security.publication_none"].lower(),
            )
            self.assertRegex(
                strings["admin.security.publication_active"].lower(),
                r"1\s+(?:seule\s+)?(?:publication|envoi)|1\s+(?:publish|send)",
            )
            self.assertNotIn(
                "retry", strings["admin.security.publication_active"].lower()
            )

    def test_f05_f12_honest_kill_switch_and_auto_ignite_display(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        code = _strip_comments(source)
        for token in (
            "killConfirmed",
            "currentFresh",
            "diag_fresh",
            "current_firmware_auto_ignite_fresh",
            "auto_ignite_kill_switch_confirmed_false",
            "auto_ignite_kill_switch_active",
            "auto_ignite_current",
            "auto_ignite_effective",
            "auto_ignite_diag",
        ):
            with self.subTest(token=token):
                self.assertIn(token, source)
        # No "forced false" wording without proof in FR/EN.
        for lang in ("fr", "en"):
            strings = ui.PANEL_STRINGS[lang]
            active = strings["admin.security.auto_ignite_kill_switch_active"].lower()
            confirmed = strings[
                "admin.security.auto_ignite_kill_switch_confirmed_false"
            ].lower()
            self.assertIn("firmware", active)
            self.assertIn("confirm", active)
            self.assertIn("confirm", confirmed)
            self.assertNotIn("forcé faux", active)
            self.assertNotIn("forced false", active)
        # No active control / no set_auto_ignite in JS body.
        self.assertIn('t["admin.action.auto_ignite_locked"]', source)
        self.assertNotIn("set_auto_ignite", code)

    def test_f08_freshness_explicit_proof_in_admin_diagnostic(self):
        source = ADMIN_JS.read_text(encoding="utf-8")
        code = _strip_comments(source)
        diag_start = code.find("\n  _renderDiagnostic(")
        if diag_start == -1:
            diag_start = code.find("_renderDiagnostic(")
        self.assertNotEqual(diag_start, -1)
        diag_end = code.find("\n  _", diag_start + len("\n  _renderDiagnostic("))
        diag = code[diag_start : diag_end if diag_end != -1 else len(code)]
        self.assertTrue(diag)
        # Fraîcheur explicite : preuve booléenne requise, sinon inconnu.
        self.assertIn("_freshnessInfo()", code)
        self.assertIn("freshInfo.known", diag)
        self.assertIn("freshInfo.fresh", diag)
        self.assertIn('t["admin.diag.unknown"]', diag)
        self.assertNotIn("freshness.stale === true ? no : yes", diag)
        self.assertNotIn("freshness.stale === true ? no : yes", code)

    def test_f09_f11_maintenance_localized_labels_and_i18n(self):
        binary = (PACKAGE_ROOT / "binary_sensor.py").read_text(encoding="utf-8")
        self.assertIn("coordinator", binary)
        self.assertIn("maintenance_mode", binary)
        self.assertIn("m3_actions_ready", binary)
        self.assertIn("observe", binary)
        self.assertIn("maintenance_locked", binary)
        switch = (PACKAGE_ROOT / "switch.py").read_text(encoding="utf-8")
        self.assertIn("read-only (M5 locked offline)", switch)
        self.assertIn("lecture seule (M5 hors ligne verrouillé)", switch)
        panels = (PACKAGE_ROOT / "panels.py").read_text(encoding="utf-8")
        self.assertIn('"Heating" if english else "Chauffage"', panels)
        self.assertIn("Heating — Administration", panels)
        self.assertEqual(ui.parity_violations(), [])


class Phase2AlertsTest(unittest.TestCase):
    def test_f11_alert_engine_english_titles_and_messages(self):
        snapshot = {"alarm_active": True, "condition_age_s": 61.0}
        fr = alerts_mod.AlertEngine(clock=lambda: 5000.0)
        en = alerts_mod.AlertEngine(clock=lambda: 5000.0, language="en")
        fr_events = fr.evaluate(snapshot)
        en_events = en.evaluate(snapshot)
        self.assertEqual(len(fr_events), 1)
        self.assertEqual(len(en_events), 1)
        self.assertTrue(fr_events[0].title)
        self.assertTrue(en_events[0].title)
        self.assertNotIn("Chauffage —", fr_events[0].title)
        self.assertNotIn("Heating —", en_events[0].title)
        self.assertIn("alarme", fr_events[0].title.lower())
        self.assertIn("alarm", en_events[0].title.lower())
        self.assertIn("Alarme", fr_events[0].admin_message)
        self.assertIn("alarm", en_events[0].admin_message.lower())
        en_active = en.active_alerts()[0]
        self.assertIn("alarm", en_active["title"].lower())
        self.assertNotIn("Alarme poêle", en_active["admin_message"])
        self.assertNotIn("Chauffage", en_active["title"])
        # Parent canonical messages aligned ui/alerts.
        self.assertEqual(
            alerts_mod.PARENT_MESSAGE_SECURITY, ui.PARENT_MESSAGE_SECURITY
        )

    def test_f14_acknowledgement_persists_across_restart_export_restore(self):
        snapshot = {"alarm_active": True, "condition_age_s": 61.0}
        healthy = {"alarm_active": False}
        clock = {"now": 5000.0}
        engine = alerts_mod.AlertEngine(clock=lambda: clock["now"])
        self.assertEqual(len(engine.evaluate(snapshot)), 1)
        self.assertTrue(engine.acknowledge("alarm_active"))
        self.assertTrue(engine.is_acknowledged("alarm_active"))
        exported = engine.export_state()
        self.assertIs(exported["active"]["alarm_active"]["acknowledged"], True)
        restored = alerts_mod.AlertEngine(clock=lambda: clock["now"])
        self.assertTrue(restored.restore_state(exported))
        self.assertTrue(restored.is_acknowledged("alarm_active"))
        # Restart-safe re-emission happens once, then acknowledgement cuts repeats.
        reemit = restored.evaluate(snapshot)
        self.assertEqual([e.key for e in reemit], ["alarm_active"])
        self.assertTrue(restored.is_acknowledged("alarm_active"))
        clock["now"] += 5000.0
        self.assertEqual(restored.evaluate(snapshot), [])
        resolved = restored.evaluate(healthy)
        self.assertEqual([e.event_type for e in resolved], ["resolved"])
        self.assertFalse(restored.is_acknowledged("alarm_active"))


class Phase2GatewayTest(unittest.IsolatedAsyncioTestCase):
    async def test_f13_async_send_gates_explicit_refused_and_auto_ignite_bounded(self):
        class Spy:
            def __init__(self):
                self.calls = []

            def __call__(self, *args, **kwargs):
                self.calls.append((args, kwargs))

        for gates in (
            gates_mod.locked_gates(),
            gates_mod.m3_unlocked_gates(),
            gates_mod.m4_unlocked_gates(),
        ):
            spy = Spy()
            gateway = gateway_mod.CommandGateway(
                flags=flags_mod.CapabilityFlags(observe=False),
                authority_mode="esp",
                publisher=spy,
                gates=gates,
            )
            result = await gateway.async_send(
                "override/set", '{"v":1,"id":"ord-1","action":"stop"}'
            )
            self.assertFalse(result.ok)
            self.assertEqual(result.reason, "capability_locked_until_gates")
            self.assertEqual(spy.calls, [])
        spy = Spy()
        gateway = gateway_mod.CommandGateway(
            flags=flags_mod.CapabilityFlags(observe=False, auto_ignite=True),
            authority_mode="esp",
            publisher=spy,
            gates=gates_mod.m5_unlocked_gates(),
        )
        for payload in (
            '{"v":1,"id":"ord-1","mode":"esp","auto_ignite":true}',
            '{"v":1,"id":"ord-1","mode":"esp","auto_ignite":"false"}',
            '{"v":1,"id":"ord-1","mode":"esp","auto_ignite":0}',
            '{"v":1,"id":"ord-1","action":"set_auto_ignite","auto_ignite":true}',
        ):
            result = await gateway.async_send("authority/set", payload)
            self.assertFalse(result.ok)
            self.assertIn(result.reason, ("auto_ignite_locked", "capability_locked_until_gates"))
        self.assertEqual(spy.calls, [])

    async def test_f13_set_authority_strict_bool_auto_ignite(self):
        class Spy:
            def __init__(self):
                self.calls = []

            def __call__(self, *args, **kwargs):
                self.calls.append((args, kwargs))

        flags = flags_mod.CapabilityFlags(
            observe=False, safe_reset_admin=True, parent_actions=True
        )
        gates = gates_mod.m4_unlocked_gates()
        snap = {
            "authority_mode": "shadow",
            "authority_state": {"v": 1, "mode": "shadow", "auto_ignite": False},
            "bridge_online": True,
            "fresh": True,
            "stale": False,
            "stove_reachable": True,
            "planner_state": "auto",
            "last_result": "confirmed",
            "uncertain": False,
            "alarm_active": False,
            "safe_active": False,
            "maintenance": False,
            "command_in_flight": False,
            "time_valid": "ON",
            "schedule_valid": True,
        }
        for bad in (0, "", None, [], {}):
            spy = Spy()
            gateway = gateway_mod.CommandGateway(
                flags=flags,
                authority_mode="shadow",
                publisher=spy,
                gates=gates,
                state_provider=lambda: snap,
            )
            result = await gateway.async_execute(
                "set_authority",
                role=commands_mod.ROLE_ADMIN,
                confirmed=True,
                params={"mode": "esp", "auto_ignite": bad},
                snapshot=snap,
            )
            self.assertFalse(result.ok, bad)
            self.assertEqual(result.reason, "invalid_params", bad)
            self.assertEqual(spy.calls, [])
        for truthy in (True, "true", 1):
            gateway = gateway_mod.CommandGateway(
                flags=flags,
                authority_mode="shadow",
                publisher=Spy(),
                gates=gates,
                state_provider=lambda: snap,
            )
            result = await gateway.async_execute(
                "set_authority",
                role=commands_mod.ROLE_ADMIN,
                confirmed=True,
                params={"mode": "esp", "auto_ignite": truthy},
                snapshot=snap,
            )
            self.assertEqual(result.reason, "auto_ignite_locked")

    async def test_f03_system_stop_uncertain_without_confirm(self):
        class Clock:
            def __init__(self):
                self.now = 1798295400.0

            def __call__(self):
                return self.now

            async def sleep(self, seconds):
                self.now += float(seconds)

        spy_calls = []

        def publisher(topic_called, payload, **kwargs):
            spy_calls.append((topic_called, payload, kwargs))
            parsed = json.loads(payload)
            snap["command_result"] = {
                "v": 1,
                "id": parsed["id"],
                "status": "confirmed",
                "at": datetime.fromtimestamp(
                    clock.now + 1, tz=timezone.utc
                ).isoformat(),
            }

        snap = {
            "authority_mode": "esp",
            "authority_state": {"v": 1, "mode": "esp", "auto_ignite": False},
            "bridge_online": True,
            "fresh": True,
            "stale": False,
            "stove_reachable": False,
            "planner_state": "failsafe:uncertain",
            "last_result": "uncertain",
            "uncertain": True,
            "alarm_active": False,
            "safe_active": False,
            "maintenance": True,
            "time_valid": "OFF",
            "schedule_valid": False,
            "override_mode": "stop",
            "command_in_flight": False,
        }
        clock = Clock()
        gateway = gateway_mod.CommandGateway(
            flags=flags_mod.CapabilityFlags(observe=False, parent_actions=True),
            authority_mode="esp",
            publisher=publisher,
            gates=gates_mod.m3_unlocked_gates(),
            state_provider=lambda: snap,
            clock=clock,
            poll_interval_s=5.0,
            sleep=clock.sleep,
        )
        result = await gateway.async_execute(
            "stop",
            role=commands_mod.ROLE_SYSTEM,
            confirmed=False,
            params={},
            snapshot=snap,
        )
        self.assertTrue(result.ok, result)
        self.assertEqual(len(spy_calls), 1)
        topic_called, payload, kwargs = spy_calls[0]
        self.assertEqual(topic_called, "edilkamin/322707E4/override/set")
        parsed = json.loads(payload)
        self.assertEqual(parsed["action"], "stop")
        self.assertNotIn("confirm", parsed)
        self.assertEqual(kwargs.get("qos"), 0)
        self.assertIs(kwargs.get("retain"), False)


class Phase2M5ProvenanceRepairTest(unittest.TestCase):
    def _diag(self, **overrides):
        diag = {
            "auto_ignite_capability": True,
            "u1_resolved": True,
            "diag_at": "2026-12-26T10:00:00Z",
            "firmware_version": "2026.12.26-schedRC1f",
        }
        diag.update(overrides)
        return diag

    def test_f15_diag_freshness_and_provenance_fail_closed(self):
        now = datetime(2026, 12, 26, 10, 1, 0, tzinfo=timezone.utc)
        ok = auto_mod.parse_auto_ignite_diag(self._diag(), now=now)
        self.assertIs(ok["diag_fresh"], True)
        self.assertEqual(ok["diag_provenance"], "ok")
        self.assertIs(ok["auto_ignite_capability"], True)
        self.assertIs(ok["u1_resolved"], True)
        self.assertEqual(ok["diag_age_s"], 60.0)
        cases = (
            (
                {"diag_at": None},
                "missing_timestamp",
            ),
            ({"diag_at": "2026-12-26T10:00:00"}, "invalid_timestamp"),
            ({"diag_at": "not-a-date"}, "invalid_timestamp"),
            ({"diag_at": "2026-12-26T09:00:00Z"}, "stale_diag"),
            ({"firmware_version": None}, "missing_firmware_version"),
            ({"firmware_version": "2025.01-legacy"}, "unsupported_firmware"),
        )
        for overrides, provenance in cases:
            with self.subTest(overrides=overrides):
                diag = self._diag(**overrides)
                if overrides.get("diag_at") is None and "diag_at" in overrides:
                    diag.pop("diag_at", None)
                if overrides.get("firmware_version") is None and "firmware_version" in overrides:
                    diag.pop("firmware_version", None)
                parsed = auto_mod.parse_auto_ignite_diag(diag, now=now)
                self.assertIs(parsed["diag_fresh"], False)
                self.assertEqual(parsed["diag_provenance"], provenance)
                self.assertIs(parsed["auto_ignite_capability"], False)
                self.assertIs(parsed["u1_resolved"], False)
        # External configured firmware version can provide the marker.
        parsed_ext = auto_mod.parse_auto_ignite_diag(
            self._diag(firmware_version=None),
            now=now,
            firmware_version="2026.12.26-schedRC1f",
        )
        self.assertIs(parsed_ext["diag_fresh"], True)
        # Malformed capability/U1 stay false even with fresh provenance.
        parsed_bad = auto_mod.parse_auto_ignite_diag(
            self._diag(auto_ignite_capability="true", u1_resolved=1), now=now
        )
        self.assertIs(parsed_bad["diag_fresh"], True)
        self.assertIs(parsed_bad["auto_ignite_capability"], False)
        self.assertIs(parsed_bad["u1_resolved"], False)
        # Diagnostic view shows freshness/provenance and fail-closed capability.
        m5 = gates_mod.m5_unlocked_gates()
        flags = flags_mod.from_options(
            {"observe": False, "auto_ignite": True}, gates=m5
        )
        stale_view = auto_mod.auto_ignite_diagnostic_view(
            m5,
            flags,
            {"diag_fresh": False, "diag_provenance": "stale_diag", "fresh": True, "bridge_online": True, "authority_mode": "esp"},
            {},
        )
        self.assertIs(stale_view["diag_fresh"], False)
        self.assertIs(stale_view["firmware_capability"], False)
        self.assertIs(stale_view["effective_auto_ignite"], False)

    def test_f15_repair_informative_u1_unresolved_and_translations(self):
        self.assertIn("auto_ignite_u1_unresolved", repairs_mod.ISSUE_KEYS)
        self.assertTrue(
            repairs_mod.has_auto_ignite_u1_unresolved(
                {"auto_ignite_u1_unresolved": True}
            )
        )
        self.assertTrue(
            repairs_mod.has_auto_ignite_u1_unresolved(
                {"auto_ignite_last_refusal_reason": "rejected:u1_unresolved"}
            )
        )
        self.assertFalse(repairs_mod.has_auto_ignite_u1_unresolved({}))
        decisions = repairs_mod.compute_repair_decisions(
            "322707E4",
            {"auto_ignite_last_refusal_reason": "rejected:u1_unresolved"},
        )
        self.assertEqual([d.key for d in decisions], ["auto_ignite_u1_unresolved"])
        self.assertEqual(decisions[0].severity, "info")
        for lang in ("fr", "en"):
            data = json.loads(
                (PACKAGE_ROOT / "translations" / f"{lang}.json").read_text(encoding="utf-8")
            )
            self.assertIn("auto_ignite_u1_unresolved", data["issues"])
            self.assertTrue(data["issues"]["auto_ignite_u1_unresolved"]["title"].strip())

    def test_f05_f12_view_honest_kill_switch_and_effective(self):
        m5 = gates_mod.m5_unlocked_gates()
        flags_kill = flags_mod.from_options(
            {"observe": False, "auto_ignite": True, "auto_ignite_kill_switch": True},
            gates=m5,
        )
        base_snap = {
            "fresh": True,
            "stale": False,
            "bridge_online": True,
            "authority_mode": "esp",
            "authority_state": {"mode": "esp", "auto_ignite": True},
            "diag_fresh": True,
            "diag_provenance": "ok",
            "firmware_supported": True,
            "auto_ignite_capability": True,
            "u1_resolved": True,
            "auto_ignite_kill_switch": True,
        }
        view_unconfirmed = auto_mod.auto_ignite_diagnostic_view(
            m5, flags_kill, base_snap, {}
        )
        self.assertEqual(
            view_unconfirmed["kill_switch_state"], "active_firmware_unconfirmed"
        )
        self.assertIs(view_unconfirmed["current_firmware_auto_ignite"], True)
        self.assertIs(view_unconfirmed["kill_switch_firmware_confirmed_false"], False)
        self.assertIs(view_unconfirmed["effective_auto_ignite"], False)
        # Fresh authority false proves kill-switch firmware confirmed false.
        confirmed_snap = dict(base_snap)
        confirmed_snap["authority_state"] = {"mode": "esp", "auto_ignite": False}
        view_confirmed = auto_mod.auto_ignite_diagnostic_view(
            m5, flags_kill, confirmed_snap, {}
        )
        self.assertEqual(
            view_confirmed["kill_switch_state"], "active_firmware_confirmed_false"
        )
        self.assertIs(view_confirmed["current_firmware_auto_ignite"], False)
        self.assertIs(view_confirmed["kill_switch_firmware_confirmed_false"], True)
        # Stale/missing authority proof never confirms false.
        stale_snap = dict(confirmed_snap)
        stale_snap["fresh"] = False
        stale_snap["stale"] = True
        view_stale = auto_mod.auto_ignite_diagnostic_view(
            m5, flags_kill, stale_snap, {}
        )
        self.assertEqual(
            view_stale["kill_switch_state"], "active_firmware_unconfirmed"
        )
        self.assertIs(view_stale["current_firmware_auto_ignite_fresh"], False)
        # Not capable / kill inactive / stale snapshot => effective false.
        for overrides in (
            {"auto_ignite_capability": False},
            {"u1_resolved": False},
            {"diag_fresh": False},
            {"authority_mode": "shadow"},
            {"fresh": False, "stale": True},
        ):
            snap = dict(base_snap)
            snap.update(overrides)
            snap["auto_ignite_kill_switch"] = False
            flags = flags_mod.from_options(
                {"observe": False, "auto_ignite": True}, gates=m5
            )
            view = auto_mod.auto_ignite_diagnostic_view(m5, flags, snap, {})
            self.assertIs(view["effective_auto_ignite"], False, overrides)
            self.assertNotIn("forced_false", view)


class Phase2M6GuardTest(unittest.TestCase):
    def test_f16_write_report_guards_and_manual_only_strings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = root / "report.json"
            written = m6.write_report(report, {"ok": True})
            self.assertEqual(written, report)
            self.assertEqual(json.loads(report.read_text(encoding="utf-8")), {"ok": True})
            # Overwrite refused without force.
            with self.assertRaises(m6.InputError) as exc:
                m6.write_report(report, {"ok": False})
            self.assertIn("report_exists_use_force", str(exc.exception))
            self.assertEqual(json.loads(report.read_text(encoding="utf-8")), {"ok": True})
            # Force allows overwrite.
            m6.write_report(report, {"ok": False}, force=True)
            self.assertEqual(json.loads(report.read_text(encoding="utf-8")), {"ok": False})
            # Extension controlled.
            with self.assertRaises(m6.InputError) as exc:
                m6.write_report(root / "report.txt", {})
            self.assertIn("report_extension_required", str(exc.exception))
            # Traversal refused.
            with self.assertRaises(m6.InputError) as exc:
                m6.write_report(root / ".." / "escape.json", {})
            self.assertIn("report_path_traversal", str(exc.exception))
            # Missing parent refused (never creates dirs).
            with self.assertRaises(m6.InputError) as exc:
                m6.write_report(root / "missing" / "report.json", {})
            self.assertIn("report_parent_missing", str(exc.exception))
            # Directory refused.
            (root / "dir.json").mkdir()
            with self.assertRaises(m6.InputError) as exc:
                m6.write_report(root / "dir.json", {})
            self.assertIn("report_path_not_file", str(exc.exception))
            # Symlink refused.
            link = root / "link.json"
            try:
                link.symlink_to(report)
            except OSError:
                link = None
            if link is not None:
                with self.assertRaises(m6.InputError) as exc:
                    m6.write_report(link, {}, force=True)
                self.assertIn("report_symlink_refused", str(exc.exception))
            # Protected tools directory refused (only --report in controlled path).
            tools_dir = root / "tools"
            tools_dir.mkdir()
            with self.assertRaises(m6.InputError) as exc:
                m6.write_report(tools_dir / "report.json", {})
            self.assertIn("report_path_protected", str(exc.exception))
            # No unexpected files created.
            expected_names = {"report.json", "dir.json", "tools"}
            if link is not None:
                expected_names.add("link.json")
            self.assertEqual({p.name for p in root.iterdir()}, expected_names)
        # Manual commands remain report strings only, never executed.
        report = m6.build_dry_run(
            config={
                "backup": {"verified": True, "restore_tested": True},
                "stability": {"stable_days": 14, "incidents": 0},
                "confirmation": {"explicit": True},
                "gates": {"m3_m4_stable": True, "rollback_ready": True},
                "integration": {"authority_mode": "esp", "esp_autonomous": True},
            },
            inventory=m6.default_inventory(),
            allowlist=m6.load_allowlist(),
            topics={"topics": [], "clear_candidates": []},
        )
        self.assertTrue(report["actions"])
        for action in report["actions"]:
            self.assertIs(action["manual_required"], True)
            self.assertIs(action["executes_now"], False)
            self.assertEqual(action["phase"], "M6-manual-only")
            if "command" in action:
                self.assertIsInstance(action["command"], str)
                self.assertNotEqual(action.get("action"), "execute")
        # Tools imports remain stdlib only, no subprocess/network execution.
        for path in sorted((INTEGRATION_ROOT / "tools").glob("m6_*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(
                            alias.name.split(".")[0],
                            {"subprocess", "socket", "requests", "urllib", "http", "paho"},
                        )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn(
                        node.module.split(".")[0],
                        {"subprocess", "socket", "requests", "urllib", "http", "paho"},
                    )


class Phase2DocsTest(unittest.TestCase):
    def test_f10_docs_version_m5_m6_prep_aligned(self):
        readme = (INTEGRATION_ROOT / "README.md").read_text(encoding="utf-8")
        security = (INTEGRATION_ROOT / "SECURITY.md").read_text(encoding="utf-8")
        ui_kit = (INTEGRATION_ROOT / "docs" / "UI_KIT.md").read_text(encoding="utf-8")
        m5 = (INTEGRATION_ROOT / "docs" / "M5_AUTO_IGNITE.md").read_text(encoding="utf-8")
        m6 = (INTEGRATION_ROOT / "docs" / "M6_DECOMMISSION.md").read_text(encoding="utf-8")
        changelog = (INTEGRATION_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("0.5.0", readme + security + m5 + m6 + changelog)
        self.assertIn("M5-locked-offline", security + m5)
        for needle in (
            "docs/M6_DECOMMISSION.md",
            "docs/M6_ENTITY_MAPPING.md",
            "tools/m6_legacy_allowlist.json",
            "tools/m6_audit.py",
            "m6_dry_run.py",
            "tests/test_m6_scripts.py",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, changelog)
        self.assertIn("## M6", readme)
        self.assertIn("docs/M6_DECOMMISSION.md", readme)
        self.assertIn("tools/m6_dry_run.py", readme)
        self.assertNotIn("v0.4.2", m6)
        self.assertIn("0.5.0", m6)
        self.assertIn("write_report", m6)
        self.assertIn("--force", m6)
        self.assertIn("M5", ui_kit)
        self.assertIn("valuesFresh", ui_kit)
        self.assertIn("capacité active", ui_kit)
        self.assertIn("auto_ignite_u1_unresolved", m5)
        self.assertIn("diag_at", m5)
        self.assertIn("noop_local_firmware_unchanged", m5)
        # M4 cutover untouched.
        self.assertTrue((INTEGRATION_ROOT / "docs" / "M4_CUTOVER.md").is_file())


if __name__ == "__main__":
    unittest.main()
