"""Tests unitaires purs de alerts.py (11 règles, tri-état, cooldown, restart, 0 transport)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

alerts = load_pure("alerts")
ui_strings = load_pure("ui_strings")

AlertEngine = alerts.AlertEngine
AlertEvent = alerts.AlertEvent

EXPECTED_KEYS = (
    "alarm_active",
    "bridge_offline",
    "uncertain",
    "heating_expected_off",
    "target_day_missed",
    "cold_room",
    "invalid_program",
    "abnormal_reboot",
    "time_invalid",
    "planner_suspended",
    "plan_rejected",
)

P1_EXPECTED = {
    "alarm_active",
    "bridge_offline",
    "uncertain",
    "heating_expected_off",
    "target_day_missed",
    "cold_room",
    "invalid_program",
}
P2_EXPECTED = {
    "abnormal_reboot",
    "time_invalid",
    "planner_suspended",
    "plan_rejected",
}

ACTIVE_SNAPSHOTS = {
    "alarm_active": {"alarm_active": True},
    "bridge_offline": {"bridge_online": False, "availability": "OFFLINE"},
    "uncertain": {"uncertain": True},
    "heating_expected_off": {
        "heating_expected": True,
        "heating_state": "off",
        "override_mode": "auto",
        "authority_mode": "esp",
    },
    "target_day_missed": {
        "active_slot": "jour",
        "target_real": 18.0,
        "target_desired": 21.0,
        "override_mode": "auto",
        "authority_mode": "esp",
    },
    "cold_room": {
        "room_sensor_configured": True,
        "room_temperature": 9.0,
        "heating_expected": False,
    },
    "invalid_program": {
        "planner_state": "disabled",
        "authority_mode": "esp",
    },
    "abnormal_reboot": {
        "boot": {"reset_reason": "PANIC", "boot_count": 5},
    },
    "time_invalid": {"time_valid": False, "authority_mode": "esp"},
    "planner_suspended": {
        "planner_state": "suspended:override_rejected",
        "authority_mode": "esp",
    },
    "plan_rejected": {
        "schedule_status": {"status": "rejected:overlap"},
        "authority_mode": "esp",
    },
}

HEALTHY_SNAPSHOTS = {
    "alarm_active": {"alarm_active": False},
    "bridge_offline": {"bridge_online": True, "availability": "ONLINE"},
    "uncertain": {"uncertain": False},
    "heating_expected_off": {"heating_expected": False, "authority_mode": "esp"},
    "target_day_missed": {"active_slot": "nuit", "authority_mode": "esp"},
    "cold_room": {
        "room_sensor_configured": True,
        "room_temperature": 20.0,
        "heating_expected": False,
    },
    "invalid_program": {
        "planner_state": "auto",
        "last_result": "confirmed",
        "authority_mode": "esp",
    },
    "abnormal_reboot": {
        "boot": {"reset_reason": "POWERON", "boot_count": 1},
    },
    "time_invalid": {
        "time_valid": True,
        "planner_state": "auto",
        "authority_mode": "esp",
    },
    "planner_suspended": {
        "planner_state": "auto",
        "last_result": "confirmed",
        "authority_mode": "esp",
    },
    "plan_rejected": {
        "schedule_status": {"status": "validated"},
        "schedule": {"valid": True},
        "authority_mode": "esp",
    },
}


class FakeClock:
    def __init__(self, start=1000000.0):
        self.now = float(start)

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += float(seconds)
        return self.now


def _events_for(events, key):
    return [event for event in events if event.key == key]


def _poison(value):
    """Recursively replace scalar values with 'unavailable'."""
    if isinstance(value, dict):
        return {key: _poison(item) for key, item in value.items()}
    return "unavailable"


class ContractConstantsTest(unittest.TestCase):
    def test_alert_keys_exact_11(self):
        self.assertEqual(tuple(alerts.ALERT_KEYS), EXPECTED_KEYS)
        self.assertEqual(len(alerts.ALERT_KEYS), 11)

    def test_severities_match_contract(self):
        self.assertEqual(alerts.SEVERITY_P1, "p1")
        self.assertEqual(alerts.SEVERITY_P2, "p2")
        for key in P1_EXPECTED:
            self.assertEqual(alerts.ALERT_SEVERITIES[key], "p1", key)
        for key in P2_EXPECTED:
            self.assertEqual(alerts.ALERT_SEVERITIES[key], "p2", key)
        self.assertEqual(set(alerts.P1_KEYS), P1_EXPECTED)
        self.assertEqual(set(alerts.P2_KEYS), P2_EXPECTED)
        self.assertEqual(set(alerts.P1_KEYS) | set(alerts.P2_KEYS), set(EXPECTED_KEYS))

    def test_delays_non_negative_and_cooldown_30_to_60_minutes(self):
        for key in EXPECTED_KEYS:
            self.assertIn(key, alerts.ALERT_DELAYS)
            self.assertGreaterEqual(alerts.ALERT_DELAYS[key], 0.0)
        self.assertGreaterEqual(alerts.DEFAULT_COOLDOWN_S, 1800.0)
        self.assertLessEqual(alerts.DEFAULT_COOLDOWN_S, 3600.0)

    def test_event_dataclass_fields_and_to_dict(self):
        event = AlertEvent(
            key="alarm_active",
            severity="p1",
            event_type="triggered",
            at=123.0,
            title="t",
            admin_message="a",
            parent_message=None,
            data={"x": 1},
        )
        payload = event.to_dict()
        self.assertEqual(
            set(payload),
            {
                "key",
                "severity",
                "event_type",
                "at",
                "title",
                "admin_message",
                "parent_message",
                "data",
            },
        )
        self.assertEqual(payload["data"], {"x": 1})
        self.assertIsNot(payload["data"], event.data)


class RuleLifecycleTest(unittest.TestCase):
    def test_all_11_rules_trigger_after_delay_and_never_before(self):
        for key in EXPECTED_KEYS:
            with self.subTest(rule=key):
                clock = FakeClock()
                engine = AlertEngine(clock=clock)
                delay = engine.delays[key]
                active = ACTIVE_SNAPSHOTS[key]

                # Non-déclenchement avant le délai.
                events = engine.evaluate(active)
                if delay > 0:
                    self.assertEqual(_events_for(events, key), [])
                    self.assertFalse(engine.is_active(key))
                    clock.advance(delay - 1.0)
                    events = engine.evaluate(active)
                    self.assertEqual(_events_for(events, key), [])
                    self.assertFalse(engine.is_active(key))
                    clock.advance(1.0)
                    events = engine.evaluate(active)
                triggered = _events_for(events, key)
                self.assertEqual(len(triggered), 1, (key, events))
                event = triggered[0]
                self.assertEqual(event.event_type, "triggered")
                self.assertEqual(event.severity, alerts.ALERT_SEVERITIES[key])
                self.assertTrue(event.title)
                self.assertTrue(event.admin_message)
                self.assertTrue(engine.is_active(key))

    def test_all_11_rules_do_not_trigger_when_healthy(self):
        for key in EXPECTED_KEYS:
            with self.subTest(rule=key):
                engine = AlertEngine(clock=FakeClock())
                events = engine.evaluate(HEALTHY_SNAPSHOTS[key])
                self.assertEqual(_events_for(events, key), [])
                self.assertFalse(engine.is_active(key))

    def test_all_11_rules_resolve_on_explicit_healthy(self):
        for key in EXPECTED_KEYS:
            with self.subTest(rule=key):
                clock = FakeClock()
                engine = AlertEngine(clock=clock)
                engine.evaluate(ACTIVE_SNAPSHOTS[key])
                clock.advance(engine.delays[key] + 10.0)
                engine.evaluate(ACTIVE_SNAPSHOTS[key])
                self.assertTrue(engine.is_active(key))
                events = engine.evaluate(HEALTHY_SNAPSHOTS[key])
                resolved = _events_for(events, key)
                self.assertEqual(len(resolved), 1, (key, events))
                self.assertEqual(resolved[0].event_type, "resolved")
                self.assertFalse(engine.is_active(key))
                # Resolving a healthy rule again is a no-op.
                self.assertEqual(_events_for(engine.evaluate(HEALTHY_SNAPSHOTS[key]), key), [])

    def test_rule_specific_variants_from_v2(self):
        # alarm_active via planner tokens and planner last_result.
        for snapshot in (
            {"planner_state": "failsafe:alarm"},
            {"planner_state": "suspended:alarm"},
            {"last_result": "ignored:alarm"},
        ):
            with self.subTest(snapshot=snapshot):
                engine = AlertEngine(delays={"alarm_active": 0})
                events = engine.evaluate(snapshot)
                self.assertTrue(engine.is_active("alarm_active"), snapshot)
                self.assertTrue(_events_for(events, "alarm_active"))
        # uncertain via failsafe/ignored/command/reachable.
        for snapshot in (
            {"planner_state": "failsafe:uncertain"},
            {"planner_state": "failsafe:state_corrupt"},
            {"last_result": "ignored:chrono_on"},
            {"last_result": "uncertain"},
            {"command_status": "uncertain"},
            {"override_mode": "stop", "stove_reachable": False},
        ):
            with self.subTest(snapshot=snapshot):
                engine = AlertEngine(delays={"uncertain": 0})
                engine.evaluate(snapshot)
                self.assertTrue(engine.is_active("uncertain"), snapshot)
        # bridge_offline via stale heartbeat or age > 600.
        for snapshot in (
            {"stale": True},
            {"heartbeat_age_s": 601, "availability": "ONLINE"},
            {"bridge_online": False},
        ):
            with self.subTest(snapshot=snapshot):
                engine = AlertEngine(delays={"bridge_offline": 0})
                engine.evaluate(snapshot)
                self.assertTrue(engine.is_active("bridge_offline"), snapshot)
        # cold_room only if room sensor configured.
        engine = AlertEngine(delays={"cold_room": 0})
        engine.evaluate({"room_sensor_configured": False, "room_temperature": 5.0})
        self.assertFalse(engine.is_active("cold_room"))
        engine = AlertEngine(delays={"cold_room": 0})
        engine.evaluate(
            {"room_sensor_configured": True, "room_temperature": 14.0, "heating_expected": True}
        )
        self.assertTrue(engine.is_active("cold_room"))
        # invalid_program via schedule valid false (authority esp requise).
        engine = AlertEngine(delays={"invalid_program": 0})
        engine.evaluate({"schedule": {"valid": False}, "authority_mode": "esp"})
        self.assertTrue(engine.is_active("invalid_program"))
        # planner_suspended excludes alarm/time_stale; plan_rejected divergences.
        for snapshot in (
            {"planner_state": "suspended:chrono_unknown", "authority_mode": "esp"},
            {"last_result": "rejected:overlap", "authority_mode": "esp"},
        ):
            with self.subTest(snapshot=snapshot):
                engine = AlertEngine(delays={"planner_suspended": 0})
                engine.evaluate(snapshot)
                self.assertTrue(engine.is_active("planner_suspended"), snapshot)
        for snapshot in (
            {"planner_state": "suspended:alarm", "authority_mode": "esp"},
            {"planner_state": "suspended:time_stale", "authority_mode": "esp"},
            {"last_result": "rejected:planner_owner", "authority_mode": "esp"},
        ):
            with self.subTest(snapshot=snapshot):
                engine = AlertEngine(delays={"planner_suspended": 0})
                engine.evaluate(snapshot)
                self.assertFalse(engine.is_active("planner_suspended"), snapshot)
        for snapshot in (
            {"schedule_status": {"status": "non confirmé"}, "authority_mode": "esp"},
            {"planning_divergent": True, "authority_mode": "esp"},
            {"schedule_status": {"confirmed": False}, "authority_mode": "esp"},
        ):
            with self.subTest(snapshot=snapshot):
                engine = AlertEngine(delays={"plan_rejected": 0})
                engine.evaluate(snapshot)
                self.assertTrue(engine.is_active("plan_rejected"), snapshot)


class TriStateLatchTest(unittest.TestCase):
    def test_missing_snapshot_never_resolves_active_alert(self):
        for key in EXPECTED_KEYS:
            with self.subTest(rule=key):
                engine = AlertEngine(delays={key: 0})
                engine.evaluate(ACTIVE_SNAPSHOTS[key])
                self.assertTrue(engine.is_active(key))
                events = engine.evaluate({})
                self.assertEqual(_events_for(events, key), [])
                self.assertTrue(engine.is_active(key), f"{key} résolue sur snapshot vide")

    def test_none_and_unavailable_values_never_resolve_active_alert(self):
        for key in EXPECTED_KEYS:
            with self.subTest(rule=key):
                engine = AlertEngine(delays={key: 0})
                engine.evaluate(ACTIVE_SNAPSHOTS[key])
                poisoned = _poison(ACTIVE_SNAPSHOTS[key])
                events = engine.evaluate(poisoned)
                self.assertEqual(_events_for(events, key), [])
                self.assertTrue(engine.is_active(key), f"{key} résolue sur unavailable")
                mapped_none = {name: None for name in ACTIVE_SNAPSHOTS[key]}
                if "boot" in mapped_none:
                    mapped_none["boot"] = None
                events = engine.evaluate(mapped_none)
                self.assertEqual(_events_for(events, key), [])
                self.assertTrue(engine.is_active(key), f"{key} résolue sur None")

    def test_stale_snapshot_never_resolves_active_alert(self):
        for key in EXPECTED_KEYS:
            with self.subTest(rule=key):
                engine = AlertEngine(delays={key: 0})
                engine.evaluate(ACTIVE_SNAPSHOTS[key])
                stale_healthy = dict(HEALTHY_SNAPSHOTS[key])
                stale_healthy["stale"] = True
                events = engine.evaluate(stale_healthy)
                self.assertEqual(_events_for(events, key), [])
                self.assertTrue(engine.is_active(key), f"{key} résolue sur stale")
                fresh_false = dict(HEALTHY_SNAPSHOTS[key])
                fresh_false["fresh"] = False
                # bridge_offline est exempté du blocage stale uniquement quand
                # la condition est saine explicite; on vérifie stale=True ci-dessus.
                if key != "bridge_offline":
                    events = engine.evaluate(fresh_false)
                    self.assertEqual(_events_for(events, key), [])
                    self.assertTrue(engine.is_active(key))

    def test_cold_room_missing_configuration_does_not_resolve(self):
        engine = AlertEngine(delays={"cold_room": 0})
        engine.evaluate(ACTIVE_SNAPSHOTS["cold_room"])
        self.assertTrue(engine.is_active("cold_room"))
        for snapshot in (
            {},
            {"room_sensor_configured": None},
            {"room_sensor_configured": "unavailable"},
            {"room_sensor_configured": True, "room_temperature": "unavailable"},
        ):
            with self.subTest(snapshot=snapshot):
                events = engine.evaluate(snapshot)
                self.assertEqual(_events_for(events, "cold_room"), [])
                self.assertTrue(engine.is_active("cold_room"))

    def test_explicit_healthy_resolves_cold_room(self):
        engine = AlertEngine(delays={"cold_room": 0})
        engine.evaluate(ACTIVE_SNAPSHOTS["cold_room"])
        self.assertTrue(engine.is_active("cold_room"))
        events = engine.evaluate({"room_sensor_configured": True, "room_temperature": 20.0})
        self.assertEqual([e.event_type for e in _events_for(events, "cold_room")], ["resolved"])


class CooldownAcknowledgeTest(unittest.TestCase):
    def test_cooldown_idempotence_fixed_time_and_repetition(self):
        clock = FakeClock(5000.0)
        engine = AlertEngine(clock=clock)
        self.assertEqual(engine.evaluate(ACTIVE_SNAPSHOTS["alarm_active"]), [])
        clock.advance(60.0)
        events = engine.evaluate(ACTIVE_SNAPSHOTS["alarm_active"])
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].event_type, "triggered")
        # Idempotence à temps figé: une seule émission.
        self.assertEqual(engine.evaluate(ACTIVE_SNAPSHOTS["alarm_active"]), [])
        self.assertEqual(engine.evaluate(ACTIVE_SNAPSHOTS["alarm_active"]), [])
        # Cooldown 30 min: pas de répétition avant, répétition après.
        clock.advance(1799.0)
        self.assertEqual(engine.evaluate(ACTIVE_SNAPSHOTS["alarm_active"]), [])
        clock.advance(1.0)
        repeated = engine.evaluate(ACTIVE_SNAPSHOTS["alarm_active"])
        self.assertEqual(len(repeated), 1)
        self.assertEqual(repeated[0].event_type, "repeated")

    def test_acknowledge_keeps_active_cuts_repeats_and_clears_on_resolution(self):
        clock = FakeClock(5000.0)
        engine = AlertEngine(clock=clock)
        engine.evaluate(ACTIVE_SNAPSHOTS["alarm_active"])
        clock.advance(60.0)
        engine.evaluate(ACTIVE_SNAPSHOTS["alarm_active"])
        self.assertTrue(engine.is_active("alarm_active"))
        # Clé inconnue ou alerte inactive refusées.
        self.assertFalse(engine.acknowledge("unknown_key"))
        self.assertFalse(engine.acknowledge("cold_room"))
        self.assertFalse(engine.acknowledge(None))  # type: ignore[arg-type]
        # Acquittement: reste active, coupe les répétitions.
        self.assertTrue(engine.acknowledge("alarm_active"))
        self.assertTrue(engine.is_active("alarm_active"))
        self.assertTrue(engine.is_acknowledged("alarm_active"))
        engine.cooldown_s = 1.0
        clock.advance(3600.0)
        self.assertEqual(engine.evaluate(ACTIVE_SNAPSHOTS["alarm_active"]), [])
        self.assertTrue(engine.is_active("alarm_active"))
        # Résolution saine: efface l'alerte et l'acquittement.
        resolved = engine.evaluate(HEALTHY_SNAPSHOTS["alarm_active"])
        self.assertEqual(len(resolved), 1)
        self.assertEqual(resolved[0].event_type, "resolved")
        self.assertFalse(engine.is_active("alarm_active"))
        self.assertFalse(engine.is_acknowledged("alarm_active"))
        self.assertFalse(engine.acknowledge("alarm_active"))

    def test_custom_cooldown_and_summary_fields(self):
        clock = FakeClock(1000.0)
        engine = AlertEngine(bridge_id="BBBBBBBB", clock=clock, cooldown_s=3600.0)
        self.assertEqual(engine.cooldown_s, 3600.0)
        engine.evaluate(ACTIVE_SNAPSHOTS["alarm_active"])
        clock.advance(60.0)
        engine.evaluate(ACTIVE_SNAPSHOTS["alarm_active"])
        summary = engine.active_summary()
        self.assertEqual(summary["total"], 1)
        self.assertEqual(summary["p1"], 1)
        self.assertEqual(summary["p2"], 0)
        self.assertTrue(summary["p1_active"])
        self.assertEqual(summary["keys"], ["alarm_active"])
        item = summary["alerts"][0]
        self.assertEqual(item["key"], "alarm_active")
        self.assertEqual(item["severity"], "p1")
        self.assertFalse(item["acknowledged"])
        self.assertIn("admin", item["messages"])
        self.assertIn("parent", item["messages"])
        self.assertEqual(engine.stats()["last_boot_count"], None)


class RestartProofOfAgeTest(unittest.TestCase):
    def test_condition_age_proof_triggers_without_waiting_full_delay(self):
        engine = AlertEngine(clock=FakeClock(2000.0))
        self.assertEqual(engine.evaluate(ACTIVE_SNAPSHOTS["alarm_active"]), [])
        engine2 = AlertEngine(clock=FakeClock(2000.0))
        events = engine2.evaluate({"alarm_active": True, "condition_age_s": 61.0})
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].key, "alarm_active")
        self.assertEqual(events[0].event_type, "triggered")
        self.assertTrue(engine2.is_active("alarm_active"))

    def test_condition_age_mapping_is_per_rule(self):
        engine = AlertEngine(clock=FakeClock(2000.0))
        events = engine.evaluate(
            {
                "alarm_active": True,
                "uncertain": True,
                "condition_age_s": {"alarm_active": 61.0},
            }
        )
        self.assertEqual([e.key for e in events], ["alarm_active"])
        self.assertTrue(engine.is_active("alarm_active"))
        self.assertFalse(engine.is_active("uncertain"))

    def test_rule_specific_age_key_and_heartbeat_age_for_bridge(self):
        engine = AlertEngine(clock=FakeClock(2000.0))
        events = engine.evaluate({"alarm_active": True, "alarm_active_age_s": 61.0})
        self.assertEqual([e.key for e in events], ["alarm_active"])
        engine_bridge = AlertEngine(clock=FakeClock(2000.0))
        events = engine_bridge.evaluate(
            {
                "bridge_online": False,
                "availability": "OFFLINE",
                "heartbeat_age_s": 601.0,
            }
        )
        self.assertEqual([e.key for e in events], ["bridge_offline"])
        self.assertTrue(engine_bridge.is_active("bridge_offline"))

    def test_condition_age_proof_triggers_bridge_offline_restart(self):
        engine = AlertEngine(clock=FakeClock(2000.0))
        events = engine.evaluate(
            {
                "bridge_online": False,
                "availability": "OFFLINE",
                "condition_age_s": 601.0,
            }
        )
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].key, "bridge_offline")
        self.assertTrue(engine.is_active("bridge_offline"))

    def test_proof_age_below_delay_does_not_trigger(self):
        engine = AlertEngine(clock=FakeClock(2000.0))
        events = engine.evaluate({"alarm_active": True, "condition_age_s": 10.0})
        self.assertEqual(events, [])
        self.assertFalse(engine.is_active("alarm_active"))

    def test_heartbeat_age_alone_not_used_for_non_bridge_rule(self):
        engine = AlertEngine(clock=FakeClock(2000.0))
        events = engine.evaluate({"alarm_active": True, "heartbeat_age_s": 120.0})
        self.assertEqual(events, [])
        self.assertFalse(engine.is_active("alarm_active"))

    def test_export_restore_reemits_active_alert_immediately(self):
        clock = FakeClock(5000.0)
        engine = AlertEngine(clock=clock, delays={"alarm_active": 0})
        engine.evaluate(ACTIVE_SNAPSHOTS["alarm_active"])
        self.assertTrue(engine.is_active("alarm_active"))
        exported = engine.export_state()
        self.assertEqual(exported["version"], 1)
        self.assertIn("alarm_active", exported["active"])
        clock.advance(10.0)
        restored = AlertEngine(clock=clock)  # délai par défaut 60 s: rien écoulé
        self.assertTrue(restored.restore_state(exported))
        self.assertTrue(restored.is_active("alarm_active"))
        events = restored.evaluate(ACTIVE_SNAPSHOTS["alarm_active"])
        self.assertEqual(
            [(e.key, e.event_type) for e in events],
            [("alarm_active", "triggered")],
        )
        # Une seule réémission, puis latch/resolution normaux.
        self.assertEqual(restored.evaluate(ACTIVE_SNAPSHOTS["alarm_active"]), [])
        resolved = restored.evaluate(HEALTHY_SNAPSHOTS["alarm_active"])
        self.assertEqual(
            [(e.key, e.event_type) for e in resolved],
            [("alarm_active", "resolved")],
        )
        self.assertFalse(restored.is_active("alarm_active"))

    def test_restore_invalid_returns_false_and_boot_dedupe_persists(self):
        engine = AlertEngine(delays={"abnormal_reboot": 0})
        snapshot = {"boot": {"reset_reason": "PANIC", "boot_count": 9}}
        self.assertEqual(len(engine.evaluate(snapshot)), 1)
        exported = engine.export_state()
        self.assertEqual(exported["last_boot_count"], 9)
        restored = AlertEngine(delays={"abnormal_reboot": 0})
        self.assertTrue(restored.restore_state(exported))
        # Même boot_count après redémarrage: pas de nouvelle alerte.
        self.assertEqual(restored.evaluate(snapshot), [])
        self.assertFalse(restored.restore_state("invalid"))
        self.assertFalse(restored.restore_state({"active": "bad"}))


class MaintenanceTest(unittest.TestCase):
    def test_maintenance_suppresses_p2_triggers_and_repeats(self):
        clock = FakeClock(3000.0)
        engine = AlertEngine(clock=clock, cooldown_s=1.0)
        snapshot = dict(ACTIVE_SNAPSHOTS["plan_rejected"])
        snapshot["maintenance"] = True
        self.assertEqual(engine.evaluate(snapshot), [])
        clock.advance(30.0)
        self.assertEqual(engine.evaluate(snapshot), [])
        self.assertFalse(engine.is_active("plan_rejected"))

        # P2 actif puis maintenance: les répétitions sont coupées.
        clock2 = FakeClock(3000.0)
        engine2 = AlertEngine(clock=clock2, cooldown_s=1.0)
        engine2.evaluate(ACTIVE_SNAPSHOTS["plan_rejected"])
        clock2.advance(10.0)
        self.assertEqual(len(engine2.evaluate(ACTIVE_SNAPSHOTS["plan_rejected"])), 1)
        snapshot_maintenance = dict(ACTIVE_SNAPSHOTS["plan_rejected"])
        snapshot_maintenance["maintenance"] = True
        clock2.advance(5.0)
        self.assertEqual(engine2.evaluate(snapshot_maintenance), [])
        self.assertTrue(engine2.is_active("plan_rejected"))

    def test_maintenance_suppresses_all_p2_rules(self):
        for key in alerts.P2_KEYS:
            with self.subTest(rule=key):
                engine = AlertEngine(delays={key: 0}, clock=FakeClock(3000.0))
                snapshot = dict(ACTIVE_SNAPSHOTS[key])
                snapshot["maintenance"] = True
                events = engine.evaluate(snapshot)
                self.assertEqual(_events_for(events, key), [])
                self.assertFalse(engine.is_active(key))

    def test_maintenance_never_suppresses_p1(self):
        for key in alerts.P1_KEYS:
            with self.subTest(rule=key):
                engine = AlertEngine(delays={key: 0}, clock=FakeClock(3000.0))
                snapshot = dict(ACTIVE_SNAPSHOTS[key])
                snapshot["maintenance"] = True
                events = engine.evaluate(snapshot)
                triggered = _events_for(events, key)
                self.assertEqual(len(triggered), 1, (key, events))
                self.assertTrue(engine.is_active(key))
        # P1 sécurité actifs pendant maintenance (alarm/bridge/uncertain/cold).
        for key in ("alarm_active", "bridge_offline", "uncertain", "cold_room"):
            with self.subTest(security=key):
                engine = AlertEngine(delays={key: 0})
                snapshot = dict(ACTIVE_SNAPSHOTS[key])
                snapshot["maintenance"] = True
                engine.evaluate(snapshot)
                self.assertTrue(engine.is_active(key))


class ShadowMatrixTest(unittest.TestCase):
    def test_shadow_keeps_p1_security_active(self):
        for key in ("alarm_active", "bridge_offline", "uncertain", "cold_room"):
            with self.subTest(rule=key):
                engine = AlertEngine(delays={key: 0})
                snapshot = dict(ACTIVE_SNAPSHOTS[key])
                snapshot["authority_mode"] = "shadow"
                events = engine.evaluate(snapshot)
                self.assertEqual(len(_events_for(events, key)), 1, (key, events))
                self.assertTrue(engine.is_active(key))

    def test_shadow_pauses_heating_expected_off(self):
        engine = AlertEngine(delays={"heating_expected_off": 0})
        snapshot = dict(ACTIVE_SNAPSHOTS["heating_expected_off"])
        snapshot["authority_mode"] = "shadow"
        events = engine.evaluate(snapshot)
        self.assertEqual(_events_for(events, "heating_expected_off"), [])
        self.assertFalse(engine.is_active("heating_expected_off"))

    def test_shadow_pauses_target_day_missed(self):
        engine = AlertEngine(delays={"target_day_missed": 0})
        snapshot = dict(ACTIVE_SNAPSHOTS["target_day_missed"])
        snapshot["authority_mode"] = "shadow"
        events = engine.evaluate(snapshot)
        self.assertEqual(_events_for(events, "target_day_missed"), [])
        self.assertFalse(engine.is_active("target_day_missed"))

    def test_shadow_pauses_invalid_program(self):
        engine = AlertEngine(delays={"invalid_program": 0})
        snapshot = dict(ACTIVE_SNAPSHOTS["invalid_program"])
        snapshot["authority_mode"] = "shadow"
        events = engine.evaluate(snapshot)
        self.assertEqual(_events_for(events, "invalid_program"), [])
        self.assertFalse(engine.is_active("invalid_program"))

    def test_shadow_pauses_p2_rules(self):
        for key in ("time_invalid", "planner_suspended", "plan_rejected"):
            with self.subTest(rule=key):
                engine = AlertEngine(delays={key: 0})
                snapshot = dict(ACTIVE_SNAPSHOTS[key])
                snapshot["authority_mode"] = "shadow"
                events = engine.evaluate(snapshot)
                self.assertEqual(_events_for(events, key), [])
                self.assertFalse(engine.is_active(key))

    def test_invalid_program_inert_outside_esp_authority(self):
        for authority in ("shadow", "ha", None):
            with self.subTest(authority=authority):
                engine = AlertEngine(delays={"invalid_program": 0})
                snapshot = dict(ACTIVE_SNAPSHOTS["invalid_program"])
                if authority is None:
                    snapshot.pop("authority_mode", None)
                else:
                    snapshot["authority_mode"] = authority
                events = engine.evaluate(snapshot)
                self.assertEqual(_events_for(events, "invalid_program"), [])
                self.assertFalse(engine.is_active("invalid_program"))

    def test_unknown_authority_latches_authority_dependent_rules(self):
        for key in (
            "heating_expected_off",
            "target_day_missed",
            "invalid_program",
            "time_invalid",
            "planner_suspended",
            "plan_rejected",
        ):
            with self.subTest(rule=key):
                engine = AlertEngine(delays={key: 0})
                snapshot = dict(ACTIVE_SNAPSHOTS[key])
                snapshot.pop("authority_mode", None)
                events = engine.evaluate(snapshot)
                self.assertEqual(_events_for(events, key), [])
                self.assertFalse(engine.is_active(key))


class AbnormalRebootTest(unittest.TestCase):
    def test_same_boot_count_emits_once(self):
        engine = AlertEngine(delays={"abnormal_reboot": 0})
        snapshot = {"boot": {"reset_reason": "BROWNOUT", "boot_count": 8}}
        first = engine.evaluate(snapshot)
        self.assertEqual(len([e for e in first if e.key == "abnormal_reboot"]), 1)
        self.assertTrue(engine.is_active("abnormal_reboot"))
        for _ in range(5):
            events = engine.evaluate(snapshot)
            self.assertEqual([e for e in events if e.key == "abnormal_reboot"], [])
        # Nouveau boot_count => nouvelle alerte unique.
        newer = {"boot": {"reset_reason": "PANIC", "boot_count": 9}}
        events = engine.evaluate(newer)
        triggered = [e for e in events if e.key == "abnormal_reboot"]
        self.assertEqual(len(triggered), 1)
        self.assertEqual(triggered[0].event_type, "triggered")
        self.assertEqual(engine.evaluate(newer), [])
        # Résolution explicite sur heartbeat sain.
        resolved = engine.evaluate(
            {"boot": {"reset_reason": "POWERON", "boot_count": 9}}
        )
        self.assertEqual(
            [e.event_type for e in resolved if e.key == "abnormal_reboot"],
            ["resolved"],
        )
        self.assertFalse(engine.is_active("abnormal_reboot"))

    def test_normal_boot_never_alerts(self):
        engine = AlertEngine(clock=FakeClock())
        events = engine.evaluate(
            {"boot": {"reset_reason": "POWERON", "boot_count": 12}}
        )
        self.assertEqual(events, [])
        self.assertFalse(engine.is_active("abnormal_reboot"))

    def test_abnormal_boot_without_count_emits_once(self):
        engine = AlertEngine(delays={"abnormal_reboot": 0})
        snapshot = {"boot": {"reset_reason": "WDT"}}
        self.assertEqual(len(engine.evaluate(snapshot)), 1)
        self.assertEqual(engine.evaluate(snapshot), [])


class ParentMessagesTest(unittest.TestCase):
    def test_parent_messages_only_security_uncertain_and_unreachable(self):
        expected = {
            "alarm_active": alerts.PARENT_MESSAGE_SECURITY,
            "uncertain": alerts.PARENT_MESSAGE_SECURITY,
            "bridge_offline": alerts.PARENT_MESSAGE_UNREACHABLE,
        }
        for key in EXPECTED_KEYS:
            with self.subTest(rule=key):
                engine = AlertEngine(delays={key: 0})
                events = engine.evaluate(ACTIVE_SNAPSHOTS[key])
                triggered = _events_for(events, key)
                self.assertEqual(len(triggered), 1)
                event = triggered[0]
                self.assertEqual(event.parent_message, expected.get(key))
                if key not in expected:
                    self.assertIsNone(event.parent_message)
                active = engine.active_alerts()
                self.assertEqual(len(active), 1)
                self.assertEqual(active[0]["parent_message"], expected.get(key))

    def test_canonical_messages_exact_and_no_jargon(self):
        self.assertEqual(
            alerts.PARENT_MESSAGE_UNREACHABLE,
            "Le chauffage ne répond pas. Utilisez la télécommande.",
        )
        self.assertEqual(
            alerts.PARENT_MESSAGE_UNREACHABLE,
            ui_strings.PARENT_MESSAGE_UNREACHABLE,
        )
        self.assertEqual(
            alerts.PARENT_MESSAGE_SECURITY,
            "Le chauffage s'est arrêté. Utilisez la télécommande.",
        )
        self.assertEqual(
            alerts.PARENT_MESSAGE_SECURITY, ui_strings.PARENT_MESSAGE_SECURITY
        )
        self.assertEqual(
            alerts.PARENT_MESSAGE_STALE if hasattr(alerts, "PARENT_MESSAGE_STALE") else ui_strings.PARENT_MESSAGE_STALE,
            "Les informations ne sont pas à jour.",
        )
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
            alerts.PARENT_MESSAGES["bridge_offline"], alerts.PARENT_MESSAGE_UNREACHABLE
        )
        forbidden = [word.casefold() for word in ui_strings.FORBIDDEN_PARENT_WORDS]
        forbidden += [
            "ne redémarre pas tout seul",
            "il ne redémarre pas",
            "ne redémarrera pas",
            "ne redémarra pas",
            "it will not restart",
            "it won't restart",
            "restart by itself",
            "rallumer",
            "rallumez",
            "relight",
        ]
        for message in (
            alerts.PARENT_MESSAGE_SECURITY,
            alerts.PARENT_MESSAGE_UNREACHABLE,
        ):
            lower = message.casefold().replace("’", "'")
            for word in forbidden:
                with self.subTest(message=message, word=word):
                    self.assertNotIn(word, lower)
        # Aucune table d'alertes (FR/EN) ne reprend la phrase fausse.
        alerts_source = (PACKAGE_DIR / "alerts.py").read_text(encoding="utf-8")
        normalized_source = alerts_source.casefold().replace("’", "'")
        for phrase in (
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
        ):
            with self.subTest(alerts_source=phrase):
                self.assertNotIn(phrase, normalized_source)

    def test_alert_titles_short_and_admin_messages_bounded(self):
        self.assertEqual(set(alerts.ALERT_TITLES), set(alerts.ALERT_KEYS))
        self.assertEqual(set(alerts.ALERT_TITLES_EN), set(alerts.ALERT_KEYS))
        for key in alerts.ALERT_KEYS:
            with self.subTest(key=key):
                self.assertTrue(alerts.ALERT_TITLES[key].strip())
                self.assertTrue(alerts.ALERT_TITLES_EN[key].strip())
                self.assertNotIn("chauffage —", alerts.ALERT_TITLES[key].lower())
                self.assertNotIn("heating —", alerts.ALERT_TITLES_EN[key].lower())
                self.assertLessEqual(len(alerts.ALERT_ADMIN_MESSAGES[key]), 140)
                self.assertLessEqual(len(alerts.ALERT_ADMIN_MESSAGES_EN[key]), 140)
                self.assertNotIn("None", alerts.ALERT_ADMIN_MESSAGES[key])
                self.assertNotIn("None", alerts.ALERT_ADMIN_MESSAGES_EN[key])

    def test_admin_messages_and_titles_present_without_placeholders(self):
        for key in EXPECTED_KEYS:
            with self.subTest(rule=key):
                engine = AlertEngine(delays={key: 0})
                events = engine.evaluate(ACTIVE_SNAPSHOTS[key])
                event = _events_for(events, key)[0]
                self.assertTrue(event.title.strip())
                self.assertTrue(event.admin_message.strip())
                self.assertNotIn("{reason}", event.admin_message)
                self.assertNotIn("None", event.admin_message)


class PureAlertsNoHaTest(unittest.TestCase):
    def test_alerts_module_has_no_homeassistant_import(self):
        import ast

        source = (PACKAGE_DIR / "alerts.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotEqual(node.module.split(".")[0], "homeassistant")


if __name__ == "__main__":
    unittest.main()
