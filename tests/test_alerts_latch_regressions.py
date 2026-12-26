"""Non-regression tests for the P1 residual latch findings (review final).

Pure stdlib unittest, no Home Assistant. Each active alert must stay latched
when a source that was known while active becomes None/unavailable; it resolves
only once that source is explicitly known healthy again (P1-R1/R2/R3).
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import load_pure  # noqa: E402

alerts = load_pure("alerts")


def _events(events, key):
    return [event for event in events if event.key == key]


class LatchRegressionTest(unittest.TestCase):
    def test_alarm_latches_when_bridge_alert_or_planner_disappears(self):
        engine = alerts.AlertEngine(delays={"alarm_active": 0})
        active = {
            "fresh": True,
            "stale": False,
            "authority_mode": "shadow",
            "planner_state": "failsafe:alarm",
            "last_result": "confirmed",
            "bridge_alert": "alarm_stove",
        }
        events = engine.evaluate(active)
        self.assertEqual(len(_events(events, "alarm_active")), 1)
        self.assertTrue(engine.is_active("alarm_active"))

        # Source known during the active alert disappears => never resolves.
        latched = dict(active)
        latched["bridge_alert"] = None
        events = engine.evaluate(latched)
        self.assertEqual(_events(events, "alarm_active"), [])
        self.assertTrue(engine.is_active("alarm_active"))

        # Explicit known healthy token resolves.
        resolved = dict(latched)
        resolved["planner_state"] = "auto"
        resolved["bridge_alert"] = "ble_scan_failed"
        events = engine.evaluate(resolved)
        self.assertEqual(
            [event.event_type for event in _events(events, "alarm_active")],
            ["resolved"],
        )
        self.assertFalse(engine.is_active("alarm_active"))

    def test_uncertain_latches_when_command_status_disappears(self):
        engine = alerts.AlertEngine(delays={"uncertain": 0})
        active = {
            "fresh": True,
            "stale": False,
            "authority_mode": "esp",
            "planner_state": "auto",
            "last_result": "confirmed",
            "command_status": "uncertain",
            "stove_reachable": True,
            "override": {"mode": "auto"},
        }
        events = engine.evaluate(active)
        self.assertEqual(len(_events(events, "uncertain")), 1)
        self.assertTrue(engine.is_active("uncertain"))

        latched = dict(active)
        latched["command_status"] = None
        events = engine.evaluate(latched)
        self.assertEqual(_events(events, "uncertain"), [])
        self.assertTrue(engine.is_active("uncertain"))

        resolved = dict(latched)
        resolved["command_status"] = "confirmed"
        events = engine.evaluate(resolved)
        self.assertEqual(
            [event.event_type for event in _events(events, "uncertain")],
            ["resolved"],
        )
        self.assertFalse(engine.is_active("uncertain"))

    def test_time_invalid_latches_when_planner_disappears(self):
        engine = alerts.AlertEngine(delays={"time_invalid": 0})
        active = {
            "fresh": True,
            "stale": False,
            "authority_mode": "esp",
            "planner_state": "suspended:time_stale",
            "last_result": "confirmed",
            "time_valid": "ON",
            "maintenance": False,
        }
        events = engine.evaluate(active)
        self.assertEqual(len(_events(events, "time_invalid")), 1)
        self.assertTrue(engine.is_active("time_invalid"))

        latched = dict(active)
        latched["planner_state"] = None
        events = engine.evaluate(latched)
        self.assertEqual(_events(events, "time_invalid"), [])
        self.assertTrue(engine.is_active("time_invalid"))

        resolved = dict(latched)
        resolved["planner_state"] = "auto"
        events = engine.evaluate(resolved)
        self.assertEqual(
            [event.event_type for event in _events(events, "time_invalid")],
            ["resolved"],
        )
        self.assertFalse(engine.is_active("time_invalid"))


if __name__ == "__main__":
    unittest.main()
