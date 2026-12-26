"""Tests purs M3 du mode manuel : consigne fixe 17–23 °C, retour programme auto.

Contrat firmware RC1f : les intentions ``manual``/``program_on``/``program_off``
sont modélisées mais refusées avant publish sans gate de contrat explicite.
"""
from __future__ import annotations

import asyncio
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import load_pure  # noqa: E402

commands = load_pure("commands")
gateway_mod = load_pure("gateway")
flags_mod = load_pure("flags")
gates_mod = load_pure("gates")

START = datetime(2026, 12, 26, 14, 30, 0, tzinfo=timezone.utc).timestamp()


def _iso(epoch):
    return (
        datetime.fromtimestamp(epoch, tz=timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    )


class _Awaitable:
    def __await__(self):
        if False:  # pragma: no cover
            yield None
        return None


class SpyPublisher:
    def __init__(self, on_publish=None):
        self.calls = []
        self._on_publish = on_publish

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        if self._on_publish:
            payload = args[1] if len(args) > 1 else kwargs.get("payload")
            self._on_publish(args[0] if args else None, payload)
        return _Awaitable()


class FakeClock:
    def __init__(self):
        self.now = START

    def __call__(self):
        return self.now

    async def sleep(self, seconds):
        self.now += float(seconds)
        await asyncio.sleep(0)


def _snap(**overrides):
    base = {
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
        "heating_state": "off",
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
    base.update(overrides)
    return base


def _gateway(snap, gates=None, confirm=True):
    flags = flags_mod.CapabilityFlags(
        observe=False,
        parent_actions=True,
        safe_reset_admin=True,
    )
    clock = FakeClock()
    if gates is None:
        gates = gates_mod.m3_unlocked_gates()

    def _on_publish(topic_called, payload):
        parsed = json.loads(payload)
        cid = parsed.get("id")
        at = _iso(clock.now + 1)
        snap["command_result"] = {
            "v": 1,
            "id": cid,
            "status": "confirmed",
            "at": at,
        }
        override = {
            "v": 1,
            "mode": parsed.get("action"),
            "last_id": cid,
            "status": "applied",
            "at": at,
        }
        snap["override"] = override
        snap["override_state"] = override
        snap["override_mode"] = parsed.get("action")
        snap["fresh"] = True
        snap["stale"] = False

    spy = SpyPublisher(on_publish=_on_publish)
    gateway = gateway_mod.CommandGateway(
        flags=flags,
        authority_mode="esp",
        publisher=spy,
        bridge_id="322707E4",
        gates=gates,
        state_provider=lambda: snap,
        clock=clock,
        confirmation_timeout_s=30.0,
        poll_interval_s=0.25,
        sleep=clock.sleep,
    )
    return gateway, spy, clock


class ManualDefinitionTest(unittest.TestCase):
    def test_manual_state_models_fixed_setpoint_without_schedule_chrono(self):
        for mode in ("manual", "manual_on"):
            with self.subTest(mode=mode):
                override = {
                    "v": 1,
                    "mode": mode,
                    "target_temp": 20.0,
                    "last_id": "ord-20261226T143000-001",
                }
                snap = _snap(
                    override=override,
                    override_state=override,
                    override_mode=mode,
                )
                state = commands.manual_state(snap)
                self.assertIs(state["active"], True)
                self.assertEqual(state["mode"], mode)
                self.assertEqual(float(state["setpoint_c"]), 20.0)
                for forbidden in ("chrono", "schedule", "planning"):
                    self.assertNotIn(forbidden, json.dumps(state).lower())

    def test_setpoint_bounds_17_23_step_tenth(self):
        self.assertEqual(commands.validate_setpoint_c(17.0), 170)
        self.assertEqual(commands.validate_setpoint_c(23.0), 230)
        self.assertIsNone(commands.validate_setpoint_c(16.9))
        self.assertIsNone(commands.validate_setpoint_c(23.1))

    def test_manual_actions_require_two_step_confirmation(self):
        healthy = _snap()
        self.assertTrue(commands.requires_confirmation("set_manual", healthy))
        self.assertTrue(commands.requires_confirmation("return_to_program", healthy))
        self.assertTrue(commands.requires_confirmation("enable_program", healthy))
        self.assertTrue(commands.requires_confirmation("disable_program", healthy))

    def test_return_to_program_uses_existing_auto_contract(self):
        cid = commands.make_command_id(
            datetime(2026, 12, 26, 14, 30, 0, tzinfo=timezone.utc), 1
        )
        payload = commands.build_override_payload("auto", cid, confirm="parent")
        parsed = json.loads(payload)
        self.assertEqual(parsed["action"], "auto")
        self.assertEqual(parsed["confirm"], "parent")
        self.assertEqual(parsed["id"], cid)
        self.assertNotIn("value_dc", parsed)

    def test_manual_extension_payload_is_bounded(self):
        cid = commands.make_command_id(
            datetime(2026, 12, 26, 14, 30, 0, tzinfo=timezone.utc), 1
        )
        payload = commands.build_override_payload(
            "manual", cid, value_dc=205, confirm="parent"
        )
        parsed = json.loads(payload)
        self.assertEqual(parsed["action"], "manual")
        self.assertEqual(parsed["value_dc"], 205)
        self.assertEqual(parsed["confirm"], "parent")
        self.assertLessEqual(len(payload.encode("utf-8")), 256)
        for bad in (169, 231, True, "205", None):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises((ValueError, TypeError)):
                    commands.build_override_payload("manual", cid, value_dc=bad)


class ManualGatewayTest(unittest.IsolatedAsyncioTestCase):
    async def test_default_gates_locked_zero_publish(self):
        snap = _snap()
        gateway, spy, clock = _gateway(snap, gates=gates_mod.locked_gates())
        result = await gateway.async_execute(
            "set_manual",
            role=commands.ROLE_PARENT,
            confirmed=True,
            params={"value": 20.0},
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertFalse(result.published)
        self.assertEqual(result.reason, "capability_locked_until_gates")
        self.assertEqual(spy.calls, [])

    async def test_default_contract_unavailable_zero_publish(self):
        for action, role, params in (
            ("set_manual", commands.ROLE_PARENT, {"value": 20.0}),
            ("enable_program", commands.ROLE_PARENT, None),
            ("disable_program", commands.ROLE_PARENT, None),
        ):
            with self.subTest(action=action):
                snap = _snap()
                gateway, spy, clock = _gateway(snap)
                result = await gateway.async_execute(
                    action,
                    role=role,
                    confirmed=True,
                    params=params,
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                expected = (
                    "manual_contract_unavailable"
                    if action == "set_manual"
                    else "program_toggle_contract_unavailable"
                )
                self.assertEqual(result.reason, expected)
                self.assertEqual(spy.calls, [])

    async def test_confirmation_required_before_contract_refusal(self):
        for action, params in (
            ("set_manual", {"value": 20.0}),
            ("return_to_program", None),
            ("enable_program", None),
            ("disable_program", None),
        ):
            with self.subTest(action=action):
                snap = _snap()
                gateway, spy, clock = _gateway(snap)
                result = await gateway.async_execute(
                    action,
                    role=commands.ROLE_PARENT,
                    confirmed=False,
                    params=params,
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "confirm_required")
                self.assertEqual(spy.calls, [])

    async def test_simulated_manual_contract_gate_publishes_once(self):
        gates = gates_mod.m3_unlocked_gates(manual_contract_validated=True)
        snap = _snap()
        gateway, spy, clock = _gateway(snap, gates=gates)
        result = await gateway.async_execute(
            "set_manual",
            role=commands.ROLE_PARENT,
            confirmed=True,
            params={"value": 20.5},
            snapshot=snap,
        )
        self.assertTrue(result.ok, result)
        self.assertEqual(len(spy.calls), 1)
        parsed = json.loads(result.payload)
        self.assertEqual(parsed["action"], "manual")
        self.assertEqual(parsed["value_dc"], 205)
        self.assertEqual(parsed["confirm"], "parent")
        self.assertEqual(parsed["id"], result.id)
        self.assertNotIn("chrono", result.payload.lower())
        self.assertNotIn("schedule", result.payload.lower())
        self.assertLessEqual(len(result.payload.encode("utf-8")), 256)

    async def test_simulated_manual_gate_still_validates_setpoint(self):
        gates = gates_mod.m3_unlocked_gates(manual_contract_validated=True)
        for bad in (16.9, 23.1, float("nan"), "20", True, False, None):
            with self.subTest(bad=repr(bad)):
                snap = _snap()
                gateway, spy, clock = _gateway(snap, gates=gates)
                result = await gateway.async_execute(
                    "set_manual",
                    role=commands.ROLE_PARENT,
                    confirmed=True,
                    params={"value": bad},
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "invalid_params")
                self.assertEqual(spy.calls, [])

    async def test_return_to_program_always_available_with_confirmation(self):
        snap = _snap()
        gateway, spy, clock = _gateway(snap)
        result = await gateway.async_execute(
            "return_to_program",
            role=commands.ROLE_PARENT,
            confirmed=True,
            snapshot=snap,
        )
        self.assertTrue(result.ok, result)
        self.assertEqual(len(spy.calls), 1)
        parsed = json.loads(result.payload)
        self.assertEqual(parsed["action"], "auto")
        self.assertEqual(parsed["confirm"], "parent")
        self.assertEqual(parsed["id"], result.id)

    async def test_simulated_program_toggle_gate_publishes_extension_tokens(self):
        gates = gates_mod.m3_unlocked_gates(program_toggle_contract_validated=True)
        for action, expected in (
            ("enable_program", "program_on"),
            ("disable_program", "program_off"),
        ):
            with self.subTest(action=action):
                snap = _snap()
                gateway, spy, clock = _gateway(snap, gates=gates)
                result = await gateway.async_execute(
                    action,
                    role=commands.ROLE_PARENT,
                    confirmed=True,
                    snapshot=snap,
                )
                self.assertTrue(result.ok, result)
                self.assertEqual(len(spy.calls), 1)
                parsed = json.loads(result.payload)
                self.assertEqual(parsed["action"], expected)
                self.assertEqual(parsed["confirm"], "parent")
                self.assertEqual(parsed["id"], result.id)

    async def test_manual_on_state_after_simulated_publish(self):
        gates = gates_mod.m3_unlocked_gates(manual_contract_validated=True)
        snap = _snap()
        gateway, spy, clock = _gateway(snap, gates=gates)
        result = await gateway.async_execute(
            "set_manual",
            role=commands.ROLE_PARENT,
            confirmed=True,
            params={"value": 21.0},
            snapshot=snap,
        )
        self.assertTrue(result.ok, result)
        # L'état override reçu est un mode manuel; manual_state reste cohérent.
        snap["override_mode"] = "manual"
        override = {"v": 1, "mode": "manual", "target_temp": 21.0}
        snap["override"] = override
        snap["override_state"] = override
        state = commands.manual_state(snap)
        self.assertIs(state["active"], True)
        self.assertEqual(state["mode"], "manual")


if __name__ == "__main__":
    unittest.main()
