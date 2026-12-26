"""Tests purs M3 de gateway.async_execute : gardes, confirmations, timeout, zéro retry."""
from __future__ import annotations

import asyncio
import json
import sys
import unittest
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import load_pure  # noqa: E402

gateway_mod = load_pure("gateway")
flags_mod = load_pure("flags")
gates_mod = load_pure("gates")
commands = load_pure("commands")

CommandGateway = gateway_mod.CommandGateway
GatewayResult = gateway_mod.GatewayResult
CapabilityFlags = flags_mod.CapabilityFlags
GateStatus = gates_mod.GateStatus

ROLE_ADMIN = commands.ROLE_ADMIN
ROLE_PARENT = commands.ROLE_PARENT
ROLE_SYSTEM = commands.ROLE_SYSTEM
ROLE_ANONYMOUS = commands.ROLE_ANONYMOUS

START_EPOCH = datetime(2026, 12, 26, 14, 30, 0, tzinfo=timezone.utc).timestamp()


def _iso(epoch):
    return (
        datetime.fromtimestamp(epoch, tz=timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    )


class _Awaitable:
    def __init__(self, exc=None):
        self._exc = exc

    def __await__(self):
        if self._exc is not None:
            raise self._exc
        if False:  # pragma: no cover
            yield None
        return None


class SpyPublisher:
    """Spy synchrone (enregistre immédiatement) et awaitable."""

    def __init__(self, exc=None, on_publish=None):
        self.calls = []
        self._exc = exc
        self._on_publish = on_publish

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        topic_called = args[0] if args else kwargs.get("topic")
        payload = args[1] if len(args) > 1 else kwargs.get("payload")
        if self._on_publish is not None:
            self._on_publish(topic_called, payload, kwargs)
        return _Awaitable(self._exc)


class FakeClock:
    def __init__(self, start=START_EPOCH):
        self.now = start

    def __call__(self):
        return self.now

    async def sleep(self, seconds):
        self.now += float(seconds)
        await asyncio.sleep(0)


def _base_snapshot(**overrides):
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
    snap.update(overrides)
    return snap


def _heating_snapshot(**overrides):
    return _base_snapshot(
        heating_state="heating",
        override_mode="boost",
        override={"mode": "boost"},
        override_state={"mode": "boost"},
        **overrides,
    )


class GatewayFactory:
    def __init__(self, testcase):
        self.tc = testcase

    def make(
        self,
        *,
        observe=False,
        parent_actions=True,
        safe_reset_admin=True,
        alerts=False,
        auto_ignite=False,
        authority="esp",
        gates=None,
        snapshot=None,
        state_provider=None,
        on_publish=None,
        publisher=None,
        journal=None,
        clock=None,
        confirmation_timeout_s=30.0,
        poll_interval_s=0.25,
        bridge_id="322707E4",
        flags=None,
    ):
        if flags is None:
            flags = CapabilityFlags(
                observe=observe,
                alerts=alerts,
                parent_actions=parent_actions,
                safe_reset_admin=safe_reset_admin,
                admin_planning=False,
                deadman=False,
                auto_ignite=auto_ignite,
            )
        if gates is None:
            gates = gates_mod.m3_unlocked_gates()
        if clock is None:
            clock = FakeClock()
        snap = snapshot if snapshot is not None else _base_snapshot()
        if state_provider is None:
            state_provider = lambda: snap
        spy = publisher if publisher is not None else SpyPublisher(
            on_publish=on_publish
        )
        gateway = CommandGateway(
            flags=flags,
            authority_mode=authority,
            publisher=spy,
            bridge_id=bridge_id,
            journal=journal,
            gates=gates,
            state_provider=state_provider,
            clock=clock,
            confirmation_timeout_s=confirmation_timeout_s,
            poll_interval_s=poll_interval_s,
            sleep=clock.sleep,
        )
        return gateway, spy, snap, clock


def _auto_confirm_publisher(snap, clock, status="confirmed"):
    """Publisher qui met à jour le snapshot mutable avec une confirmation fraîche."""

    def _on_publish(topic_called, payload, kwargs):
        parsed = json.loads(payload)
        cid = parsed.get("id")
        at = _iso(clock.now + 1)
        if topic_called and topic_called.endswith("authority/set"):
            mode = parsed.get("mode")
            snap["authority_mode"] = mode
            snap["authority_state"] = {
                "v": 1,
                "mode": mode,
                "auto_ignite": False,
                "at": at,
            }
        elif topic_called and topic_called.endswith("time/set"):
            snap["time_valid"] = "ON"
        if cid:
            snap["command_result"] = {
                "v": 1,
                "id": cid,
                "status": status,
                "at": at,
            }
            if topic_called and topic_called.endswith("override/set"):
                mode = parsed.get("action")
                override = {
                    "v": 1,
                    "mode": mode,
                    "last_id": cid,
                    "status": "applied",
                    "at": at,
                }
                snap["override"] = override
                snap["override_state"] = override
                snap["override_mode"] = mode
        snap["fresh"] = True
        snap["stale"] = False

    return _on_publish


def _payload(result):
    return json.loads(result.payload)


def _qos_retain(call):
    args, kwargs = call
    qos = kwargs["qos"] if "qos" in kwargs else (args[2] if len(args) > 2 else None)
    retain = (
        kwargs["retain"]
        if "retain" in kwargs
        else (args[3] if len(args) > 3 else None)
    )
    return qos, retain


class GatewayResultContractTest(unittest.TestCase):
    def test_gateway_result_extended_defaults(self):
        result = GatewayResult(ok=False, reason="observe_read_only")
        for name in (
            "ok",
            "reason",
            "topic",
            "payload",
            "published",
            "id",
            "action",
            "status",
            "confirmed",
            "uncertain",
            "firmware_status",
            "role",
        ):
            with self.subTest(field=name):
                self.assertTrue(hasattr(result, name), name)
        self.assertFalse(result.ok)
        self.assertFalse(result.published)
        self.assertIsNone(result.topic)
        self.assertIsNone(result.payload)
        self.assertIs(result.uncertain, False)


class DefaultRefusalsTest(unittest.IsolatedAsyncioTestCase):
    async def test_observe_true_refused_spy_zero(self):
        for action, role, params, confirmed in (
            ("stop", ROLE_PARENT, None, False),
            ("boost", ROLE_PARENT, None, True),
            ("safe", ROLE_ADMIN, {"enabled": True}, True),
            ("set_authority", ROLE_ADMIN, {"mode": "esp"}, True),
        ):
            with self.subTest(action=action):
                gateway, spy, snap, clk = GatewayFactory(self).make(observe=True)
                result = await gateway.async_execute(
                    action,
                    role=role,
                    confirmed=confirmed,
                    params=params,
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "observe_read_only")
                self.assertEqual(spy.calls, [])
                self.assertEqual(gateway.publishes, 0)

    async def test_observe_false_but_gates_locked_refused(self):
        for gates in (None, gates_mod.locked_gates()):
            with self.subTest(gates=gates):
                gateway, spy, snap, clk = GatewayFactory(self).make(
                    observe=False, gates=gates if gates is not None else GateStatus()
                )
                result = await gateway.async_execute(
                    "stop", role=ROLE_PARENT, snapshot=snap
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "capability_locked_until_gates")
                self.assertEqual(spy.calls, [])

    async def test_gates_missing_one_required_refused(self):
        partial = gates_mod.m3_unlocked_gates(g_s2=False)
        gateway, spy, snap, clk = GatewayFactory(self).make(gates=partial)
        result = await gateway.async_execute("stop", role=ROLE_PARENT, snapshot=snap)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "capability_locked_until_gates")
        self.assertEqual(spy.calls, [])

    async def test_shadow_refused_except_set_authority(self):
        gateway, spy, snap, clk = GatewayFactory(self).make(
            authority="shadow", snapshot=_heating_snapshot()
        )
        for action, role, params, confirmed in (
            ("stop", ROLE_PARENT, None, False),
            ("boost", ROLE_PARENT, None, False),
            ("resume", ROLE_PARENT, None, False),
            ("safe", ROLE_ADMIN, {"enabled": True}, True),
            ("sync_time", ROLE_ADMIN, {"epoch": 1767000000}, True),
        ):
            with self.subTest(action=action):
                result = await gateway.async_execute(
                    action,
                    role=role,
                    confirmed=confirmed,
                    params=params,
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "shadow_read_only")
        self.assertEqual(spy.calls, [])

    async def test_authority_ha_refused(self):
        gateway, spy, snap, clk = GatewayFactory(self).make(authority="ha")
        result = await gateway.async_execute("stop", role=ROLE_PARENT, snapshot=snap)
        self.assertFalse(result.ok)
        self.assertFalse(result.published)
        self.assertEqual(result.reason, "authority_ha")
        self.assertEqual(spy.calls, [])

    async def test_auto_ignite_forged_flag_refused_even_admin_gates(self):
        gateway, spy, snap, clk = GatewayFactory(self).make(
            auto_ignite=True, observe=False, parent_actions=True, safe_reset_admin=True
        )
        for action, role, params, confirmed in (
            ("stop", ROLE_PARENT, None, False),
            ("boost", ROLE_PARENT, None, True),
            ("set_authority", ROLE_ADMIN, {"mode": "esp"}, True),
            ("sync_time", ROLE_ADMIN, {"epoch": 1767000000}, True),
        ):
            with self.subTest(action=action):
                result = await gateway.async_execute(
                    action,
                    role=role,
                    confirmed=confirmed,
                    params=params,
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "auto_ignite_locked")
        self.assertEqual(spy.calls, [])

    async def test_auto_ignite_true_in_params_or_payload_refused(self):
        gateway, spy, snap, clk = GatewayFactory(self).make()
        for params in (
            {"auto_ignite": True},
            {"mode": "esp", "auto_ignite": True},
            {"auto_ignite": "true"},
            {"auto_ignite": 1},
        ):
            with self.subTest(params=params):
                result = await gateway.async_execute(
                    "set_authority",
                    role=ROLE_ADMIN,
                    confirmed=True,
                    params=params,
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertEqual(result.reason, "auto_ignite_locked")
        self.assertEqual(spy.calls, [])

    async def test_unknown_action_refused(self):
        gateway, spy, snap, clk = GatewayFactory(self).make()
        for action in ("bogus", "", None, 123):
            with self.subTest(action=repr(action)):
                result = await gateway.async_execute(
                    action, role=ROLE_ADMIN, confirmed=True, snapshot=snap
                )
                self.assertFalse(result.ok)
                self.assertEqual(result.reason, "unknown_action")
        self.assertEqual(spy.calls, [])


class RoleMatrixTest(unittest.IsolatedAsyncioTestCase):
    async def test_parent_forbidden_admin_actions(self):
        gateway, spy, snap, clk = GatewayFactory(self).make()
        admin_calls = (
            ("safe", {"enabled": True}),
            ("reset_alarm", {"cause": "test"}),
            ("set_authority", {"mode": "esp"}),
            ("sync_time", {"epoch": 1767000000}),
            ("set_auto_ignite", {"enabled": False}),
            ("publish_schedule", {}),
        )
        for action, params in admin_calls:
            with self.subTest(action=action):
                result = await gateway.async_execute(
                    action,
                    role=ROLE_PARENT,
                    confirmed=True,
                    params=params,
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "role_forbidden")
        self.assertEqual(spy.calls, [])

    async def test_system_allowed_only_stop(self):
        gateway, spy, snap, clk = GatewayFactory(self).make()
        spy._on_publish = _auto_confirm_publisher(snap, clk)
        result = await gateway.async_execute(
            "stop", role=ROLE_SYSTEM, snapshot=snap
        )
        self.assertTrue(result.ok, result)
        self.assertEqual(len(spy.calls), 1)

        gateway2, spy2, snap2, clk2 = GatewayFactory(self).make()
        for action, params in (
            ("boost", None),
            ("resume", None),
            ("turn_on", None),
            ("adjust", {"value": 21.0}),
            ("set_profile", {"profile": "confort"}),
            ("safe", {"enabled": True}),
            ("reset_alarm", {"cause": "x"}),
            ("set_authority", {"mode": "esp"}),
            ("sync_time", {"epoch": 1767000000}),
            ("set_auto_ignite", {"enabled": True}),
            ("publish_schedule", {}),
        ):
            with self.subTest(action=action):
                res = await gateway2.async_execute(
                    action,
                    role=ROLE_SYSTEM,
                    confirmed=True,
                    params=params,
                    snapshot=snap2,
                )
                self.assertFalse(res.ok)
                self.assertEqual(res.reason, "role_forbidden")
        self.assertEqual(spy2.calls, [])

    async def test_anonymous_refused_all(self):
        gateway, spy, snap, clk = GatewayFactory(self).make()
        for action in ("stop", "boost", "safe"):
            with self.subTest(action=action):
                result = await gateway.async_execute(
                    action,
                    role=ROLE_ANONYMOUS,
                    confirmed=True,
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertEqual(result.reason, "role_forbidden")
        self.assertEqual(spy.calls, [])

    async def test_admin_allowed_parent_actions(self):
        snap_h = _heating_snapshot()
        gateway, spy, snap, clk = GatewayFactory(self).make(snapshot=snap_h)
        spy._on_publish = _auto_confirm_publisher(snap, clk)
        result = await gateway.async_execute(
            "boost",
            role=ROLE_ADMIN,
            confirmed=False,
            snapshot=snap,
        )
        self.assertTrue(result.ok, result)
        self.assertEqual(len(spy.calls), 1)

    async def test_parent_actions_flag_disabled(self):
        gateway, spy, snap, clk = GatewayFactory(self).make(parent_actions=False)
        for action, params in (
            ("boost", None),
            ("resume", None),
            ("turn_on", None),
            ("adjust", {"value": 21.0}),
            ("set_profile", {"profile": "confort"}),
            ("cancel_boost", None),
        ):
            with self.subTest(action=action):
                result = await gateway.async_execute(
                    action,
                    role=ROLE_PARENT,
                    confirmed=True,
                    params=params,
                    snapshot=_heating_snapshot(),
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "capability_disabled:parent_actions")
        self.assertEqual(spy.calls, [])

    async def test_safe_reset_admin_flag_disabled_for_admin_actions(self):
        gateway, spy, snap, clk = GatewayFactory(self).make(safe_reset_admin=False)
        for action, params in (
            ("safe", {"enabled": True}),
            ("reset_alarm", {"cause": "test"}),
            ("set_authority", {"mode": "esp"}),
            ("sync_time", {"epoch": 1767000000}),
        ):
            with self.subTest(action=action):
                result = await gateway.async_execute(
                    action,
                    role=ROLE_ADMIN,
                    confirmed=True,
                    params=params,
                    snapshot=_base_snapshot(),
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "capability_disabled:safe_reset_admin")
        self.assertEqual(spy.calls, [])

    async def test_stop_allowed_even_parent_actions_false(self):
        gateway, spy, snap, clk = GatewayFactory(self).make(
            parent_actions=False,
            on_publish=None,
        )
        # Confirmation immédiate du stop.
        clock = clk
        spy._on_publish = _auto_confirm_publisher(snap, clock)
        result = await gateway.async_execute(
            "stop", role=ROLE_PARENT, snapshot=snap
        )
        self.assertTrue(result.ok, result)
        self.assertEqual(len(spy.calls), 1)


class ConfirmationAndPayloadsTest(unittest.IsolatedAsyncioTestCase):
    async def test_unconfirmed_required_actions_refused_spy_zero(self):
        for action, role, params, snap in (
            ("turn_on", ROLE_PARENT, None, _base_snapshot()),
            ("boost", ROLE_PARENT, None, _base_snapshot(heating_state="stopped", override_mode="stop")),
            ("safe", ROLE_ADMIN, {"enabled": True}, _base_snapshot()),
            ("set_authority", ROLE_ADMIN, {"mode": "esp"}, _base_snapshot(authority_mode="shadow")),
            ("sync_time", ROLE_ADMIN, {"epoch": 1767000000}, _base_snapshot()),
            ("return_to_program", ROLE_PARENT, None, _base_snapshot()),
            ("stop", ROLE_PARENT, None, _base_snapshot(uncertain=True)),
        ):
            with self.subTest(action=action):
                gateway, spy, snap_mut, clk = GatewayFactory(self).make(
            snapshot=snap,
        )
                result = await gateway.async_execute(
                    action,
                    role=role,
                    confirmed=False,
                    params=params,
                    snapshot=snap_mut,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "confirm_required")
                self.assertEqual(spy.calls, [])

    async def test_unconfirmed_extension_actions_with_gates_require_confirm(self):
        from_gates = gates_mod.m3_unlocked_gates(
            manual_contract_validated=True,
            program_toggle_contract_validated=True,
            reset_alarm_contract_validated=True,
        )
        for action, role, params in (
            ("set_manual", ROLE_PARENT, {"value": 20.0}),
            ("enable_program", ROLE_PARENT, None),
            ("disable_program", ROLE_PARENT, None),
            ("reset_alarm", ROLE_ADMIN, {"cause": "x"}),
        ):
            with self.subTest(action=action):
                gateway, spy, snap, clk = GatewayFactory(self).make(gates=from_gates)
                result = await gateway.async_execute(
                    action,
                    role=role,
                    confirmed=False,
                    params=params,
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "confirm_required")
                self.assertEqual(spy.calls, [])
        # publish_schedule reste verrouillé M4 avant toute publication (0 publish).
        gateway, spy, snap, clk = GatewayFactory(self).make()
        result = await gateway.async_execute(
            "publish_schedule",
            role=ROLE_ADMIN,
            confirmed=True,
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertFalse(result.published)
        self.assertEqual(result.reason, "capability_locked_until_m4:admin_planning")
        self.assertEqual(spy.calls, [])

    async def test_non_strict_confirmed_refused(self):
        for action, role, params in (
            ("turn_on", ROLE_PARENT, None),
            ("safe", ROLE_ADMIN, {"enabled": True}),
        ):
            for confirmed in ("true", 1, "yes", [True], {"ok": True}):
                with self.subTest(action=action, confirmed=repr(confirmed)):
                    gateway, spy, snap, clk = GatewayFactory(self).make()
                    result = await gateway.async_execute(
                        action,
                        role=role,
                        confirmed=confirmed,
                        params=params,
                        snapshot=snap,
                    )
                    self.assertFalse(result.ok)
                    self.assertFalse(result.published)
                    self.assertEqual(result.reason, "confirm_required")
                    self.assertEqual(spy.calls, [])

    async def test_confirm_token_tied_to_id_and_role(self):
        for role, expected_confirm in (
            (ROLE_PARENT, "parent"),
            (ROLE_ADMIN, "admin"),
        ):
            with self.subTest(role=role):
                gateway, spy, snap, clock = GatewayFactory(self).make()
                spy._on_publish = _auto_confirm_publisher(snap, clock)
                result = await gateway.async_execute(
                    "turn_on",
                    role=role,
                    confirmed=True,
                    snapshot=snap,
                )
                self.assertTrue(result.ok, result)
                self.assertTrue(result.confirmed)
                self.assertEqual(len(spy.calls), 1)
                parsed = _payload(result)
                self.assertEqual(parsed["action"], "on")
                self.assertEqual(parsed["confirm"], expected_confirm)
                self.assertEqual(parsed["id"], result.id)
                self.assertEqual(result.role, role)

    async def test_stop_payload_has_no_confirm_field(self):
        gateway, spy, snap, clock = GatewayFactory(self).make()
        spy._on_publish = _auto_confirm_publisher(snap, clock)
        result = await gateway.async_execute(
            "stop", role=ROLE_PARENT, snapshot=snap
        )
        self.assertTrue(result.ok, result)
        parsed = _payload(result)
        self.assertEqual(parsed["action"], "stop")
        self.assertNotIn("confirm", parsed)
        self.assertEqual(len(spy.calls), 1)

    async def test_boost_heating_vs_off(self):
        gateway, spy, snap, clock = GatewayFactory(self).make(
            snapshot=_heating_snapshot()
        )
        spy._on_publish = _auto_confirm_publisher(snap, clock)
        result = await gateway.async_execute(
            "boost", role=ROLE_PARENT, confirmed=False, snapshot=snap
        )
        self.assertTrue(result.ok, result)
        parsed = _payload(result)
        self.assertEqual(parsed["action"], "boost")
        self.assertNotIn("confirm", parsed)

        for state in ("off", "stopped"):
            with self.subTest(state=state):
                snap_off = _base_snapshot(
                    heating_state=state,
                    override_mode="stop",
                    override={"mode": "stop"},
                    override_state={"mode": "stop"},
                )
                gateway2, spy2, snap2, clock2 = GatewayFactory(self).make(
            snapshot=snap_off,
        )
                spy2._on_publish = _auto_confirm_publisher(snap2, clock2)
                result = await gateway2.async_execute(
                    "boost",
                    role=ROLE_PARENT,
                    confirmed=True,
                    snapshot=snap2,
                )
                self.assertTrue(result.ok, result)
                parsed = _payload(result)
                self.assertEqual(parsed["action"], "boost_confirm")
                self.assertEqual(parsed["confirm"], "parent")
                self.assertEqual(parsed["id"], result.id)

    async def test_adjust_set_value_dc_bounds_and_types(self):
        for value, expected_dc in ((17, 170), (17.0, 170), (21.5, 215), (23, 230)):
            with self.subTest(value=value):
                gateway, spy, snap, clock = GatewayFactory(self).make()
                spy._on_publish = _auto_confirm_publisher(snap, clock)
                result = await gateway.async_execute(
                    "adjust",
                    role=ROLE_PARENT,
                    params={"value": value},
                    snapshot=snap,
                )
                self.assertTrue(result.ok, result)
                parsed = _payload(result)
                self.assertEqual(parsed["action"], "adjust_set")
                self.assertEqual(parsed["value_dc"], expected_dc)
                self.assertNotIn("confirm", parsed)
        for bad in (16.9, 23.1, float("nan"), "21", True, False, None):
            with self.subTest(bad=repr(bad)):
                gateway, spy, snap, clk = GatewayFactory(self).make()
                result = await gateway.async_execute(
                    "adjust",
                    role=ROLE_PARENT,
                    params={"value": bad},
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "invalid_params")
                self.assertEqual(spy.calls, [])

    async def test_set_profile_confort_eco(self):
        for profile, expected_action in (
            ("confort", "profile_confort"),
            ("eco", "profile_eco"),
        ):
            with self.subTest(profile=profile):
                gateway, spy, snap, clock = GatewayFactory(self).make()
                spy._on_publish = _auto_confirm_publisher(snap, clock)
                result = await gateway.async_execute(
                    "set_profile",
                    role=ROLE_PARENT,
                    params={"profile": profile},
                    snapshot=snap,
                )
                self.assertTrue(result.ok, result)
                self.assertEqual(_payload(result)["action"], expected_action)
        gateway, spy, snap, clk = GatewayFactory(self).make()
        for bad in ("manual", "", None, 1):
            with self.subTest(bad=repr(bad)):
                result = await gateway.async_execute(
                    "set_profile",
                    role=ROLE_PARENT,
                    params={"profile": bad},
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertEqual(result.reason, "invalid_params")
        self.assertEqual(spy.calls, [])

    async def test_resume_cancel_boost_and_safe_payloads(self):
        gateway, spy, snap, clock = GatewayFactory(self).make()
        spy._on_publish = _auto_confirm_publisher(snap, clock)
        result = await gateway.async_execute(
            "resume", role=ROLE_PARENT, snapshot=snap
        )
        self.assertTrue(result.ok, result)
        self.assertEqual(_payload(result)["action"], "auto")
        self.assertEqual(len(spy.calls), 1)

        gateway2, spy2, snap2, clock2 = GatewayFactory(self).make()
        spy2._on_publish = _auto_confirm_publisher(snap2, clock2)
        result = await gateway2.async_execute(
            "cancel_boost", role=ROLE_PARENT, snapshot=snap2
        )
        self.assertTrue(result.ok, result)
        self.assertEqual(_payload(result)["action"], "cancel_boost")

        for enabled in (True, False):
            with self.subTest(enabled=enabled):
                gateway3, spy3, snap3, clock3 = GatewayFactory(self).make()
                spy3._on_publish = _auto_confirm_publisher(snap3, clock3)
                result = await gateway3.async_execute(
                    "safe",
                    role=ROLE_ADMIN,
                    confirmed=True,
                    params={"enabled": enabled},
                    snapshot=snap3,
                )
                self.assertTrue(result.ok, result)
                parsed = _payload(result)
                self.assertEqual(parsed["action"], "safe")
                self.assertIs(parsed["value"], enabled)
                self.assertEqual(parsed["confirm"], "admin")

    async def test_manual_requires_contract_gate(self):
        gateway, spy, snap, clk = GatewayFactory(self).make()
        result = await gateway.async_execute(
            "set_manual",
            role=ROLE_PARENT,
            confirmed=True,
            params={"value": 20.0},
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertFalse(result.published)
        self.assertEqual(result.reason, "manual_contract_unavailable")
        self.assertEqual(spy.calls, [])

    async def test_manual_with_contract_gate_and_confirm(self):
        gates = gates_mod.m3_unlocked_gates(manual_contract_validated=True)
        gateway, spy, snap, clock = GatewayFactory(self).make(gates=gates)
        spy._on_publish = _auto_confirm_publisher(snap, clock)
        result = await gateway.async_execute(
            "set_manual",
            role=ROLE_PARENT,
            confirmed=True,
            params={"value": 20.5},
            snapshot=snap,
        )
        self.assertTrue(result.ok, result)
        parsed = _payload(result)
        self.assertEqual(parsed["action"], "manual")
        self.assertEqual(parsed["value_dc"], 205)
        self.assertEqual(parsed["confirm"], "parent")
        self.assertEqual(parsed["id"], result.id)
        self.assertLessEqual(len(result.payload.encode("utf-8")), 256)
        self.assertEqual(len(spy.calls), 1)

    async def test_return_to_program_emits_auto_with_confirm(self):
        gateway, spy, snap, clock = GatewayFactory(self).make()
        spy._on_publish = _auto_confirm_publisher(snap, clock)
        result = await gateway.async_execute(
            "return_to_program",
            role=ROLE_PARENT,
            confirmed=True,
            snapshot=snap,
        )
        self.assertTrue(result.ok, result)
        parsed = _payload(result)
        self.assertEqual(parsed["action"], "auto")
        self.assertEqual(parsed["confirm"], "parent")
        self.assertEqual(parsed["id"], result.id)

    async def test_program_toggle_requires_contract_gate(self):
        gateway, spy, snap, clk = GatewayFactory(self).make()
        for action in ("enable_program", "disable_program"):
            with self.subTest(action=action):
                result = await gateway.async_execute(
                    action,
                    role=ROLE_PARENT,
                    confirmed=True,
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "program_toggle_contract_unavailable")
        self.assertEqual(spy.calls, [])

    async def test_program_toggle_with_contract_gate(self):
        gates = gates_mod.m3_unlocked_gates(program_toggle_contract_validated=True)
        for action, token in (
            ("enable_program", "program_on"),
            ("disable_program", "program_off"),
        ):
            with self.subTest(action=action):
                gateway, spy, snap, clock = GatewayFactory(self).make(gates=gates)
                spy._on_publish = _auto_confirm_publisher(snap, clock)
                result = await gateway.async_execute(
                    action,
                    role=ROLE_PARENT,
                    confirmed=True,
                    snapshot=snap,
                )
                self.assertTrue(result.ok, result)
                parsed = _payload(result)
                self.assertEqual(parsed["action"], token)
                self.assertEqual(parsed["confirm"], "parent")
                self.assertEqual(parsed["id"], result.id)

    async def test_reset_alarm_requires_contract_gate(self):
        gateway, spy, snap, clk = GatewayFactory(self).make()
        result = await gateway.async_execute(
            "reset_alarm",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"cause": "test"},
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertFalse(result.published)
        self.assertEqual(result.reason, "reset_alarm_contract_unavailable")
        self.assertEqual(spy.calls, [])

    async def test_reset_alarm_with_gate_admin_confirm_cause(self):
        gates = gates_mod.m3_unlocked_gates(reset_alarm_contract_validated=True)
        gateway, spy, snap, clock = GatewayFactory(self).make(gates=gates)
        spy._on_publish = _auto_confirm_publisher(snap, clock)
        result = await gateway.async_execute(
            "reset_alarm",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"cause": "after cleaning"},
            snapshot=snap,
        )
        self.assertTrue(result.ok, result)
        parsed = _payload(result)
        self.assertEqual(parsed["action"], "reset_alarm")
        self.assertEqual(parsed["confirm"], "admin")
        self.assertEqual(parsed["id"], result.id)
        self.assertEqual(len(spy.calls), 1)

    async def test_reset_alarm_missing_or_empty_cause_invalid_params(self):
        gates = gates_mod.m3_unlocked_gates(reset_alarm_contract_validated=True)
        for params in (None, {}, {"cause": ""}, {"cause": "   "}, {"cause": None}):
            with self.subTest(params=params):
                gateway, spy, snap, clk = GatewayFactory(self).make(gates=gates)
                result = await gateway.async_execute(
                    "reset_alarm",
                    role=ROLE_ADMIN,
                    confirmed=True,
                    params=params,
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "invalid_params")
                self.assertEqual(spy.calls, [])


class StopBarrierTest(unittest.IsolatedAsyncioTestCase):
    async def _confirmed_stop(self, snapshot, **gw_kwargs):
        gateway, spy, snap, clock = GatewayFactory(self).make(snapshot=snapshot, 
            **gw_kwargs
        )
        spy._on_publish = _auto_confirm_publisher(snap, clock)
        result = await gateway.async_execute(
            "stop",
            role=ROLE_PARENT,
            confirmed=bool(snap.get("uncertain")),
            snapshot=snap,
        )
        return result, spy, gateway, snap

    async def test_stop_allowed_through_all_degraded_states(self):
        cases = (
            ("safe_active", {"safe_active": True}),
            ("uncertain", {"uncertain": True}),
            ("alarm", {"alarm_active": True}),
            ("suspended", {"planner_state": "suspended:chrono_on"}),
            ("failsafe", {"planner_state": "failsafe:alarm"}),
            ("maintenance", {"maintenance": True}),
            ("time_invalid", {"time_valid": "OFF"}),
            ("schedule_invalid", {"schedule_valid": False}),
            ("stove_unreachable", {"stove_reachable": False}),
            ("stale", {"fresh": False, "stale": True}),
        )
        for label, overrides in cases:
            with self.subTest(state=label):
                snap = _base_snapshot(**overrides)
                result, spy, gateway, _ = await self._confirmed_stop(snap)
                self.assertTrue(result.ok, f"{label}: {result}")
                self.assertEqual(len(spy.calls), 1)
                parsed = _payload(result)
                self.assertEqual(parsed["action"], "stop")

    async def test_stop_uncertain_requires_confirm_and_parent_stop_confirmed_ok(self):
        snap = _base_snapshot(uncertain=True)
        gateway, spy, snap_mut, clk = GatewayFactory(self).make(snapshot=snap, )
        without = await gateway.async_execute(
            "stop", role=ROLE_PARENT, confirmed=False, snapshot=snap_mut
        )
        self.assertFalse(without.ok)
        self.assertEqual(without.reason, "confirm_required")
        self.assertEqual(spy.calls, [])
        spy._on_publish = _auto_confirm_publisher(snap_mut, clk)
        with_confirm = await gateway.async_execute(
            "stop", role=ROLE_PARENT, confirmed=True, snapshot=snap_mut
        )
        self.assertTrue(with_confirm.ok, with_confirm)
        self.assertEqual(len(spy.calls), 1)
        self.assertEqual(_payload(with_confirm)["confirm"], "parent")

    async def test_parent_other_actions_refused_in_uncertain(self):
        snap = _base_snapshot(uncertain=True)
        for action, params in (
            ("boost", None),
            ("turn_on", None),
            ("resume", None),
            ("adjust", {"value": 21.0}),
            ("set_profile", {"profile": "confort"}),
            ("set_manual", {"value": 20.0}),
        ):
            for confirmed in (False, True):
                with self.subTest(action=action, confirmed=confirmed):
                    gateway, spy, snap_mut, clk = GatewayFactory(self).make(
            snapshot=dict(snap),
        )
                    result = await gateway.async_execute(
                        action,
                        role=ROLE_PARENT,
                        confirmed=confirmed,
                        params=params,
                        snapshot=snap_mut,
                    )
                    self.assertFalse(result.ok)
                    self.assertFalse(result.published)
                    self.assertEqual(spy.calls, [])

    async def test_stop_refused_bridge_offline_and_command_in_flight(self):
        for overrides, reason in (
            ({"bridge_online": False}, "bridge_offline"),
            ({"command_in_flight": True}, "command_in_flight"),
        ):
            with self.subTest(overrides=overrides):
                snap = _base_snapshot(**overrides)
                gateway, spy, snap_mut, clk = GatewayFactory(self).make(
            snapshot=snap,
        )
                result = await gateway.async_execute(
                    "stop", role=ROLE_PARENT, snapshot=snap_mut
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, reason)
                self.assertEqual(spy.calls, [])

    async def test_stop_never_blocked_by_maintenance(self):
        snap = _base_snapshot(maintenance=True)
        result, spy, gateway, _ = await self._confirmed_stop(snap)
        self.assertTrue(result.ok, result)
        self.assertEqual(len(spy.calls), 1)


class SafeAndAlarmTest(unittest.IsolatedAsyncioTestCase):
    async def test_safe_active_allows_only_stop_and_safe_admin(self):
        snap = _base_snapshot(safe_active=True)
        # stop parent
        gateway, spy, snap_mut, clock = GatewayFactory(self).make(snapshot=snap, )
        spy._on_publish = _auto_confirm_publisher(snap_mut, clock)
        stop_result = await gateway.async_execute(
            "stop", role=ROLE_PARENT, snapshot=snap_mut
        )
        self.assertTrue(stop_result.ok, stop_result)
        self.assertEqual(len(spy.calls), 1)
        # safe admin confirmé
        gateway2, spy2, snap2, clock2 = GatewayFactory(self).make(
            snapshot=dict(snap)
        )
        spy2._on_publish = _auto_confirm_publisher(snap2, clock2)
        safe_result = await gateway2.async_execute(
            "safe",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"enabled": False},
            snapshot=snap2,
        )
        self.assertTrue(safe_result.ok, safe_result)
        self.assertEqual(len(spy2.calls), 1)
        # actions parent refusées safe_active
        for action, params in (
            ("boost", None),
            ("turn_on", None),
            ("resume", None),
            ("adjust", {"value": 21.0}),
            ("set_profile", {"profile": "confort"}),
            ("set_manual", {"value": 20.0}),
        ):
            with self.subTest(action=action):
                gateway3, spy3, snap3, clk3 = GatewayFactory(self).make(
            snapshot=dict(snap),
        )
                result = await gateway3.async_execute(
                    action,
                    role=ROLE_PARENT,
                    confirmed=True,
                    params=params,
                    snapshot=snap3,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "safe_active")
                self.assertEqual(spy3.calls, [])

    async def test_alarm_active_blocks_boost_on_resume_manual_but_not_stop_safe_reset(self):
        snap = _base_snapshot(alarm_active=True)
        for action, role, params in (
            ("boost", ROLE_PARENT, None),
            ("turn_on", ROLE_PARENT, None),
            ("resume", ROLE_PARENT, None),
            ("set_manual", ROLE_PARENT, {"value": 20.0}),
            ("resume", ROLE_ADMIN, None),
        ):
            with self.subTest(action=action, role=role):
                gateway, spy, snap_mut, clk = GatewayFactory(self).make(
            snapshot=dict(snap),
        )
                result = await gateway.async_execute(
                    action,
                    role=role,
                    confirmed=True,
                    params=params,
                    snapshot=snap_mut,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "alarm_active")
                self.assertEqual(spy.calls, [])

        # stop passe
        gateway, spy, snap_mut, clock = GatewayFactory(self).make(
            snapshot=dict(snap),
        )
        spy._on_publish = _auto_confirm_publisher(snap_mut, clock)
        stop_result = await gateway.async_execute(
            "stop", role=ROLE_PARENT, snapshot=snap_mut
        )
        self.assertTrue(stop_result.ok, stop_result)
        self.assertEqual(len(spy.calls), 1)
        # safe admin passe
        gateway2, spy2, snap2, clock2 = GatewayFactory(self).make(
            snapshot=dict(snap),
        )
        spy2._on_publish = _auto_confirm_publisher(snap2, clock2)
        safe_result = await gateway2.async_execute(
            "safe",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"enabled": True},
            snapshot=snap2,
        )
        self.assertTrue(safe_result.ok, safe_result)
        self.assertEqual(len(spy2.calls), 1)
        # reset_alarm admin avec gate + confirm + cause passe
        gates = gates_mod.m3_unlocked_gates(reset_alarm_contract_validated=True)
        gateway3, spy3, snap3, clock3 = GatewayFactory(self).make(
            gates=gates, snapshot=dict(snap),
        )
        spy3._on_publish = _auto_confirm_publisher(snap3, clock3)
        reset_result = await gateway3.async_execute(
            "reset_alarm",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"cause": "alarm"},
            snapshot=snap3,
        )
        self.assertTrue(reset_result.ok, reset_result)
        self.assertEqual(len(spy3.calls), 1)


class UncertainTest(unittest.IsolatedAsyncioTestCase):
    async def test_uncertain_parent_stop_only_and_admin_resume_confirmed(self):
        snap_uncertain = _base_snapshot(uncertain=True)
        # parent resume/boost/on refusés
        for action, params in (
            ("resume", None),
            ("boost", None),
            ("turn_on", None),
        ):
            for confirmed in (False, True):
                with self.subTest(action=action, confirmed=confirmed):
                    gateway, spy, snap_mut, clk = GatewayFactory(self).make(
            snapshot=dict(snap_uncertain),
        )
                    result = await gateway.async_execute(
                        action,
                        role=ROLE_PARENT,
                        confirmed=confirmed,
                        params=params,
                        snapshot=snap_mut,
                    )
                    self.assertFalse(result.ok)
                    self.assertFalse(result.published)
        # admin resume avec confirm admin + fresh snapshot accepté
        gateway, spy, snap_mut, clock = GatewayFactory(self).make(
            snapshot=dict(snap_uncertain),
        )
        spy._on_publish = _auto_confirm_publisher(snap_mut, clock)
        result = await gateway.async_execute(
            "resume",
            role=ROLE_ADMIN,
            confirmed=True,
            snapshot=snap_mut,
        )
        self.assertTrue(result.ok, result)
        self.assertEqual(len(spy.calls), 1)
        parsed = _payload(result)
        self.assertEqual(parsed["action"], "auto")
        self.assertEqual(parsed["confirm"], "admin")
        self.assertEqual(parsed["id"], result.id)

    async def test_uncertain_admin_resume_requires_confirm(self):
        snap = _base_snapshot(uncertain=True)
        gateway, spy, snap_mut, clk = GatewayFactory(self).make(
            snapshot=snap,
        )
        result = await gateway.async_execute(
            "resume", role=ROLE_ADMIN, confirmed=False, snapshot=snap_mut
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "confirm_required")
        self.assertEqual(spy.calls, [])


class ConfirmationStatusAndTimeoutTest(unittest.IsolatedAsyncioTestCase):
    async def _run_with_status(self, status, *, uncertain_snapshot=None):
        snap = uncertain_snapshot or _base_snapshot()
        gateway, spy, snap_mut, clock = GatewayFactory(self).make(snapshot=snap, )
        spy._on_publish = _auto_confirm_publisher(snap_mut, clock, status=status)
        result = await gateway.async_execute(
            "stop", role=ROLE_PARENT, snapshot=snap_mut
        )
        return result, spy, gateway, snap_mut, clock

    async def test_confirmed_updates_snapshot_ok_single_call(self):
        result, spy, gateway, snap, clock = await self._run_with_status("confirmed")
        self.assertTrue(result.ok, result)
        self.assertTrue(result.confirmed)
        self.assertEqual(result.status, "confirmed")
        self.assertFalse(result.uncertain)
        self.assertEqual(len(spy.calls), 1)
        qos, retain = _qos_retain(spy.calls[0])
        self.assertEqual(qos, 0)
        self.assertIs(retain, False)
        self.assertEqual(gateway.publishes, 1)

    async def test_rejected_ignored_failed_never_success_and_no_retry(self):
        for status in (
            "rejected:confirm_required",
            "rejected:authority",
            "ignored:alarm",
            "ignored:stale",
            "failed:queue_full",
            "failed:expired",
        ):
            with self.subTest(status=status):
                result, spy, gateway, snap, clock = await self._run_with_status(status)
                self.assertFalse(result.ok)
                self.assertFalse(result.confirmed)
                self.assertEqual(len(spy.calls), 1)
                self.assertEqual(gateway.publishes, 1)
                self.assertEqual(result.status, "rejected")
                self.assertEqual(result.firmware_status, status)
                self.assertEqual(result.reason, status)
                self.assertNotEqual(result.status, "confirmed")

    async def test_uncertain_status_locks(self):
        result, spy, gateway, snap, clock = await self._run_with_status("uncertain")
        self.assertFalse(result.ok)
        self.assertTrue(result.uncertain)
        self.assertTrue(result.published)
        self.assertEqual(result.status, "uncertain")
        self.assertEqual(gateway.uncertain_locked, True)
        self.assertEqual(len(spy.calls), 1)

    async def test_timeout_incertain_locked_no_retry_stop_new_id_admin_resume(self):
        snap = _base_snapshot()
        clock = FakeClock()
        gateway, spy, snap_mut, clock = GatewayFactory(self).make(
            snapshot=snap, clock=clock,
        )
        result = await gateway.async_execute(
            "stop", role=ROLE_PARENT, snapshot=snap_mut
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "uncertain_timeout")
        self.assertTrue(result.uncertain)
        self.assertTrue(result.published)
        self.assertFalse(result.confirmed)
        self.assertEqual(result.status, "uncertain")
        self.assertEqual(gateway.timeouts, 1)
        self.assertEqual(len(spy.calls), 1)
        self.assertEqual(gateway.uncertain_locked, True)
        first_id = result.id
        self.assertTrue(first_id)

        # L'état du snapshot devient incertain (comme le coordinator).
        snap_mut["uncertain"] = True
        snap_mut["command_result"] = {
            "v": 1,
            "id": first_id,
            "status": "uncertain",
            "at": _iso(clock.now),
        }

        # Action suivante non-stop => verrouillée, aucun nouvel appel.
        for action, role, params in (
            ("boost", ROLE_PARENT, None),
            ("resume", ROLE_PARENT, None),
            ("safe", ROLE_ADMIN, {"enabled": True}),
        ):
            with self.subTest(action=action):
                res = await gateway.async_execute(
                    action,
                    role=role,
                    confirmed=True,
                    params=params,
                    snapshot=snap_mut,
                )
                self.assertFalse(res.ok)
                self.assertFalse(res.published)
                self.assertEqual(res.reason, "command_uncertain_locked")
        self.assertEqual(len(spy.calls), 1)

        # Stop explicite nouveau avec nouvel id => 2e appel autorisé, pas un retry.
        spy._on_publish = _auto_confirm_publisher(snap_mut, clock)
        snap_mut["uncertain"] = True
        stop2 = await gateway.async_execute(
            "stop", role=ROLE_PARENT, confirmed=True, snapshot=snap_mut
        )
        self.assertTrue(stop2.ok, stop2)
        self.assertNotEqual(stop2.id, first_id)
        self.assertEqual(len(spy.calls), 2)
        self.assertEqual(gateway.publishes, 2)

        # Admin resume confirmé après timeout => autorisé (nouveau gateway ou même ?).
        snap_resume = _base_snapshot(
            uncertain=True,
            command_result={
                "v": 1,
                "id": first_id,
                "status": "uncertain",
                "at": _iso(clock.now),
            },
        )
        gw2, spy2, snap2, clock2 = GatewayFactory(self).make(
            snapshot=snap_resume,
        )
        spy2._on_publish = _auto_confirm_publisher(snap2, clock2)
        resume = await gw2.async_execute(
            "resume",
            role=ROLE_ADMIN,
            confirmed=True,
            snapshot=snap2,
        )
        self.assertTrue(resume.ok, resume)
        self.assertEqual(_payload(resume)["action"], "auto")
        self.assertEqual(_payload(resume)["confirm"], "admin")
        self.assertEqual(len(spy2.calls), 1)

    async def test_stale_or_old_at_does_not_confirm_times_out(self):
        for overrides in (
            {"fresh": False, "stale": True},
            {"command_at": "2020-01-01T00:00:00Z"},
        ):
            with self.subTest(overrides=overrides):
                snap = _base_snapshot()
                clock = FakeClock()
                gateway, spy, snap_mut, clock = GatewayFactory(self).make(
            snapshot=snap, clock=clock,
        )

                def _on_publish(topic_called, payload, kwargs):
                    parsed = json.loads(payload)
                    at = overrides.get("command_at", _iso(clock.now + 1))
                    snap_mut["command_result"] = {
                        "v": 1,
                        "id": parsed["id"],
                        "status": "confirmed",
                        "at": at,
                    }
                    if "fresh" in overrides:
                        snap_mut["fresh"] = overrides["fresh"]
                        snap_mut["stale"] = overrides["stale"]

                spy._on_publish = _on_publish
                result = await gateway.async_execute(
                    "stop", role=ROLE_PARENT, snapshot=snap_mut
                )
                self.assertFalse(result.ok)
                self.assertEqual(result.reason, "uncertain_timeout")
                self.assertTrue(result.uncertain)
                self.assertEqual(len(spy.calls), 1)
                self.assertEqual(gateway.timeouts, 1)

    async def test_concurrent_double_click_in_flight_refused(self):
        snap = _base_snapshot()
        clock = FakeClock()
        started = asyncio.Event()
        gateway, spy, snap_mut, clock = GatewayFactory(self).make(
            snapshot=snap, clock=clock,
        )
        original_publish = spy._on_publish

        def _on_publish(topic_called, payload, kwargs):
            started.set()

        spy._on_publish = _on_publish
        first = asyncio.create_task(
            gateway.async_execute("stop", role=ROLE_PARENT, snapshot=snap_mut)
        )
        await started.wait()
        second = await gateway.async_execute(
            "boost",
            role=ROLE_PARENT,
            confirmed=True,
            snapshot=_heating_snapshot(),
        )
        self.assertFalse(second.ok)
        self.assertFalse(second.published)
        self.assertEqual(second.reason, "command_in_flight")
        self.assertEqual(len(spy.calls), 1)
        await first

    async def test_snapshot_command_in_flight_refused(self):
        snap = _base_snapshot(command_in_flight=True)
        gateway, spy, snap_mut, clk = GatewayFactory(self).make(snapshot=snap, )
        result = await gateway.async_execute(
            "boost",
            role=ROLE_PARENT,
            confirmed=True,
            snapshot=snap_mut,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "command_in_flight")
        self.assertEqual(spy.calls, [])

    async def test_restart_new_gateway_no_replay(self):
        snap = _heating_snapshot()
        gateway, spy, snap_mut, clock = GatewayFactory(self).make(
            snapshot=snap,
        )
        spy._on_publish = _auto_confirm_publisher(snap_mut, clock)
        # Commande publiée et confirmée sur un premier gateway.
        result = await gateway.async_execute(
            "boost",
            role=ROLE_PARENT,
            confirmed=False,
            snapshot=snap_mut,
        )
        self.assertTrue(result.ok, result)
        self.assertEqual(len(spy.calls), 1)
        # Redémarrage : nouveau gateway, aucun rejeu automatique du publisher.
        snap_restart = _heating_snapshot()
        gateway2, spy2, snap2, clock2 = GatewayFactory(self).make(
            snapshot=snap_restart,
        )
        self.assertEqual(spy2.calls, [])
        # Même après un premier timeout, un nouveau gateway ne rejoue pas.
        snap_to = _base_snapshot()
        clock_to = FakeClock()
        gw_to, spy_to, snap_to_mut, clock_to = GatewayFactory(self).make(
            snapshot=snap_to, clock=clock_to,
        )
        timed_out = await gw_to.async_execute(
            "boost",
            role=ROLE_PARENT,
            confirmed=False,
            snapshot=_heating_snapshot(uncertain=False),
        )
        # Le snapshot de boost heating confirme false mais aucun résultat -> timeout.
        self.assertEqual(timed_out.reason, "uncertain_timeout")
        self.assertEqual(len(spy_to.calls), 1)
        # Nouveau gateway après timeout avec snapshot incertain : pas de rejeu.
        snap_after = _base_snapshot(
            uncertain=True,
            command_result={
                "v": 1,
                "id": timed_out.id,
                "status": "uncertain",
                "at": _iso(clock_to.now),
            },
        )
        gw_restart, spy_restart, snap_r, clk_r = GatewayFactory(self).make(
            snapshot=snap_after,
        )
        self.assertEqual(spy_restart.calls, [])
        res = await gw_restart.async_execute(
            "boost",
            role=ROLE_PARENT,
            confirmed=True,
            snapshot=snap_r,
        )
        self.assertFalse(res.ok)
        self.assertFalse(res.published)
        self.assertIn(res.reason, ("command_uncertain_locked", "uncertain"))
        self.assertEqual(spy_restart.calls, [])

    async def test_never_two_publishes_for_same_id(self):
        snap = _base_snapshot()
        gateway, spy, snap_mut, clock = GatewayFactory(self).make(
            snapshot=snap,
        )
        spy._on_publish = _auto_confirm_publisher(snap_mut, clock, status="rejected:busy")
        r1 = await gateway.async_execute("stop", role=ROLE_PARENT, snapshot=snap_mut)
        r2 = await gateway.async_execute("stop", role=ROLE_PARENT, snapshot=snap_mut)
        self.assertFalse(r1.ok)
        self.assertFalse(r2.ok)
        self.assertEqual(r1.reason, "rejected:busy")
        self.assertEqual(r2.reason, "rejected:busy")
        self.assertNotEqual(r1.id, r2.id)
        # Un id de commande n'est publié qu'une seule fois (jamais de 2e publish).
        ids = [json.loads(call[0][1])["id"] for call in spy.calls]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), {r1.id, r2.id})


class SetAuthorityTest(unittest.IsolatedAsyncioTestCase):
    async def test_non_admin_forbidden(self):
        gateway, spy, snap, clk = GatewayFactory(self).make(authority="shadow", )
        result = await gateway.async_execute(
            "set_authority",
            role=ROLE_PARENT,
            confirmed=True,
            params={"mode": "esp"},
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "role_forbidden")
        self.assertEqual(spy.calls, [])

    async def test_requires_gates_flag_observe_false_confirm(self):
        # gates locked
        gateway, spy, snap, clk = GatewayFactory(self).make(
            authority="shadow", gates=gates_mod.locked_gates(),
        )
        result = await gateway.async_execute(
            "set_authority",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"mode": "esp"},
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "capability_locked_until_gates")
        self.assertEqual(spy.calls, [])
        # observe true
        gateway, spy, snap, clk = GatewayFactory(self).make(
            authority="shadow", observe=True,
        )
        result = await gateway.async_execute(
            "set_authority",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"mode": "esp"},
            snapshot=snap,
        )
        self.assertEqual(result.reason, "observe_read_only")
        # flag safe_reset_admin false
        gateway, spy, snap, clk = GatewayFactory(self).make(
            authority="shadow", safe_reset_admin=False,
        )
        result = await gateway.async_execute(
            "set_authority",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"mode": "esp"},
            snapshot=snap,
        )
        self.assertEqual(result.reason, "capability_disabled:safe_reset_admin")
        # sans confirm
        gateway, spy, snap, clk = GatewayFactory(self).make(authority="shadow", )
        result = await gateway.async_execute(
            "set_authority",
            role=ROLE_ADMIN,
            confirmed=False,
            params={"mode": "esp"},
            snapshot=snap,
        )
        self.assertEqual(result.reason, "confirm_required")
        self.assertEqual(spy.calls, [])

    async def test_target_ha_refused_and_auto_ignite_refused(self):
        gateway, spy, snap, clk = GatewayFactory(self).make(authority="shadow", )
        result = await gateway.async_execute(
            "set_authority",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"mode": "ha"},
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "authority_ha")
        result = await gateway.async_execute(
            "set_authority",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"mode": "esp", "auto_ignite": True},
            snapshot=snap,
        )
        self.assertEqual(result.reason, "auto_ignite_locked")
        self.assertEqual(spy.calls, [])

    async def test_shadow_to_esp_gated_success_payload_and_confirmation(self):
        snap = _base_snapshot(
            authority_mode="shadow",
            authority_state={"v": 1, "mode": "shadow", "auto_ignite": False},
        )
        gateway, spy, snap_mut, clock = GatewayFactory(self).make(
            authority="shadow", snapshot=snap,
        )
        spy._on_publish = _auto_confirm_publisher(snap_mut, clock)
        result = await gateway.async_execute(
            "set_authority",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"mode": "esp"},
            snapshot=snap_mut,
        )
        self.assertTrue(result.ok, result)
        self.assertTrue(result.confirmed)
        self.assertEqual(len(spy.calls), 1)
        parsed = _payload(result)
        self.assertEqual(parsed["mode"], "esp")
        self.assertIs(parsed["auto_ignite"], False)
        self.assertEqual(parsed["id"], result.id)
        self.assertLessEqual(len(result.payload.encode("utf-8")), 96)
        self.assertEqual(gateway.authority_mode, "esp")
        self.assertEqual(spy.calls[0][0][0], "edilkamin/322707E4/authority/set")

    async def test_command_in_flight_or_planner_applying_refused(self):
        for overrides, reason in (
            ({"command_in_flight": True}, "command_in_flight"),
            ({"planner_state": "applying:write"}, "planner_busy"),
        ):
            with self.subTest(overrides=overrides):
                snap = _base_snapshot(
                    authority_mode="shadow",
                    authority_state={"v": 1, "mode": "shadow", "auto_ignite": False},
                    **overrides,
                )
                gateway, spy, snap_mut, clk = GatewayFactory(self).make(
            authority="shadow", snapshot=snap,
        )
                result = await gateway.async_execute(
                    "set_authority",
                    role=ROLE_ADMIN,
                    confirmed=True,
                    params={"mode": "esp"},
                    snapshot=snap_mut,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, reason)
                self.assertEqual(spy.calls, [])

    async def test_authority_state_alone_confirms_and_updates_gateway(self):
        snap = _base_snapshot(
            authority_mode="shadow",
            authority_state={"v": 1, "mode": "shadow", "auto_ignite": False},
        )
        gateway, spy, snap_mut, clock = GatewayFactory(self).make(
            authority="shadow", snapshot=snap
        )

        def _on_publish(topic_called, payload, kwargs):
            snap_mut["authority_state"] = {
                "v": 1,
                "mode": "esp",
                "auto_ignite": False,
                "at": _iso(clock.now + 1),
            }
            snap_mut["authority_mode"] = "esp"
            snap_mut["fresh"] = True
            snap_mut["stale"] = False

        spy._on_publish = _on_publish
        result = await gateway.async_execute(
            "set_authority",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"mode": "esp"},
            snapshot=snap_mut,
        )
        self.assertTrue(result.ok, result)
        self.assertTrue(result.confirmed)
        self.assertEqual(result.status, "confirmed")
        self.assertEqual(gateway.authority_mode, "esp")
        self.assertEqual(len(spy.calls), 1)

    async def test_target_shadow_allowed_and_no_restart_reapply(self):
        snap = _base_snapshot(
            authority_mode="esp",
            authority_state={"v": 1, "mode": "esp", "auto_ignite": False},
        )
        gateway, spy, snap_mut, clock = GatewayFactory(self).make(
            authority="esp", snapshot=snap,
        )
        spy._on_publish = _auto_confirm_publisher(snap_mut, clock)
        result = await gateway.async_execute(
            "set_authority",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"mode": "shadow"},
            snapshot=snap_mut,
        )
        self.assertTrue(result.ok, result)
        self.assertEqual(_payload(result)["mode"], "shadow")
        self.assertEqual(len(spy.calls), 1)
        # Pas de réapplication au restart : nouveau gateway shadow par défaut.
        gateway2, spy2, snap2, clk2 = GatewayFactory(self).make(authority="shadow")
        self.assertEqual(gateway2.authority_mode, "shadow")
        self.assertEqual(spy2.calls, [])


class SyncTimeTest(unittest.IsolatedAsyncioTestCase):
    async def test_admin_confirm_gates_flags_esp_publishes_time_set(self):
        gateway, spy, snap, clock = GatewayFactory(self).make()

        def _confirm_time(topic_called, payload, kwargs):
            at = _iso(clock.now + 1)
            snap["command_result"] = {
                "v": 1,
                "id": gateway.last_command["id"],
                "status": "confirmed",
                "at": at,
            }
            snap["time_valid"] = "ON"

        spy._on_publish = _confirm_time
        result = await gateway.async_execute(
            "sync_time",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"epoch": 1767000000},
            snapshot=snap,
        )
        self.assertTrue(result.ok, result)
        self.assertTrue(result.confirmed)
        self.assertEqual(len(spy.calls), 1)
        parsed = _payload(result)
        self.assertEqual(parsed, {"epoch": 1767000000, "admin": True})
        self.assertLessEqual(len(result.payload.encode("utf-8")), 64)
        self.assertEqual(result.topic, "edilkamin/322707E4/time/set")
        self.assertEqual(_payload(result)["admin"], True)

    async def test_bounds_and_types_invalid_params(self):
        for epoch in (
            1599999999,
            4102444801,
            True,
            False,
            "1767000000",
            None,
        ):
            with self.subTest(epoch=repr(epoch)):
                gateway, spy, snap, clk = GatewayFactory(self).make()
                result = await gateway.async_execute(
                    "sync_time",
                    role=ROLE_ADMIN,
                    confirmed=True,
                    params={"epoch": epoch},
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "invalid_params")
                self.assertEqual(spy.calls, [])
        # Bornes acceptées
        for epoch in (1600000000, 4102444800):
            with self.subTest(epoch=epoch):
                gateway, spy, snap, clock = GatewayFactory(self).make()

                def _confirm_time(topic_called, payload, kwargs):
                    at = _iso(clock.now + 1)
                    snap["command_result"] = {
                        "v": 1,
                        "id": gateway.last_command["id"],
                        "status": "confirmed",
                        "at": at,
                    }
                    snap["time_valid"] = "ON"

                spy._on_publish = _confirm_time
                result = await gateway.async_execute(
                    "sync_time",
                    role=ROLE_ADMIN,
                    confirmed=True,
                    params={"epoch": epoch},
                    snapshot=snap,
                )
                self.assertTrue(result.ok, result)
                self.assertEqual(_payload(result)["epoch"], epoch)

    async def test_command_in_flight_and_planner_applying_refused_spy_zero(self):
        for overrides, reason in (
            ({"command_in_flight": True}, "command_in_flight"),
            ({"planner_state": "applying:write"}, "planner_busy"),
        ):
            with self.subTest(overrides=overrides):
                snap = _base_snapshot(**overrides)
                gateway, spy, snap_mut, clk = GatewayFactory(self).make(
                    snapshot=snap
                )
                result = await gateway.async_execute(
                    "sync_time",
                    role=ROLE_ADMIN,
                    confirmed=True,
                    params={"epoch": 1767000000},
                    snapshot=snap_mut,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, reason)
                self.assertEqual(spy.calls, [])

    async def test_non_admin_role_forbidden_and_never_observe_shadow(self):
        gateway, spy, snap, clk = GatewayFactory(self).make()
        result = await gateway.async_execute(
            "sync_time",
            role=ROLE_PARENT,
            confirmed=True,
            params={"epoch": 1767000000},
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "role_forbidden")
        self.assertEqual(spy.calls, [])
        for kwargs, reason in (
            ({"observe": True}, "observe_read_only"),
            ({"authority": "shadow"}, "shadow_read_only"),
            ({"authority": "ha"}, "authority_ha"),
        ):
            with self.subTest(kwargs=kwargs):
                gateway, spy, snap, clk = GatewayFactory(self).make(**kwargs, )
                result = await gateway.async_execute(
                    "sync_time",
                    role=ROLE_ADMIN,
                    confirmed=True,
                    params={"epoch": 1767000000},
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertEqual(result.reason, reason)
                self.assertEqual(spy.calls, [])


class AutoIgniteTest(unittest.IsolatedAsyncioTestCase):
    async def test_forged_flag_always_refused_even_gates_admin(self):
        gateway, spy, snap, clk = GatewayFactory(self).make(
            auto_ignite=True,
            observe=False,
            gates=gates_mod.m3_unlocked_gates(
                manual_contract_validated=True,
                program_toggle_contract_validated=True,
                reset_alarm_contract_validated=True,
            ),
        )
        result = await gateway.async_execute(
            "safe",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"enabled": True},
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "auto_ignite_locked")
        self.assertEqual(spy.calls, [])

    async def test_set_auto_ignite_true_refused_spy_zero(self):
        for params in (
            {"enabled": True},
            {"value": True},
            {"auto_ignite": True},
        ):
            with self.subTest(params=params):
                gateway, spy, snap, clk = GatewayFactory(self).make()
                result = await gateway.async_execute(
                    "set_auto_ignite",
                    role=ROLE_ADMIN,
                    confirmed=True,
                    params=params,
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "auto_ignite_locked")
                self.assertEqual(spy.calls, [])

    async def test_authority_payload_forces_auto_ignite_false(self):
        snap = _base_snapshot(
            authority_mode="shadow",
            authority_state={"v": 1, "mode": "shadow", "auto_ignite": False},
        )
        gateway, spy, snap_mut, clock = GatewayFactory(self).make(
            authority="shadow", snapshot=snap,
        )
        spy._on_publish = _auto_confirm_publisher(snap_mut, clock)
        result = await gateway.async_execute(
            "set_authority",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"mode": "esp"},
            snapshot=snap_mut,
        )
        self.assertTrue(result.ok, result)
        self.assertIs(_payload(result)["auto_ignite"], False)


class JournalAndRecentCommandsTest(unittest.IsolatedAsyncioTestCase):
    async def test_journal_bounded_200_and_recent_commands_bounded_50(self):
        gateway, spy, snap, clk = GatewayFactory(self).make(observe=True, )
        for i in range(260):
            await gateway.async_execute(
                "stop", role=ROLE_PARENT, snapshot=snap
            )
        self.assertEqual(spy.calls, [])
        journal = list(gateway.journal)
        self.assertLessEqual(len(journal), 200)
        self.assertGreater(len(journal), 0)
        recent = getattr(gateway, "recent_commands")
        if callable(recent):
            recent = recent()
        self.assertLessEqual(len(list(recent)), 50)

    async def test_recent_commands_stores_summary_not_payload_secrets(self):
        gates = gates_mod.m3_unlocked_gates(
            reset_alarm_contract_validated=True,
            manual_contract_validated=True,
        )
        snap = _base_snapshot()
        clock = FakeClock()
        gateway, spy, snap_mut, clock = GatewayFactory(self).make(
            gates=gates, snapshot=snap, clock=clock,
        )
        spy._on_publish = _auto_confirm_publisher(snap_mut, clock)
        secret_cause = "TOPSECRET-CAUSE-" + "q" * 100
        await gateway.async_execute(
            "reset_alarm",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"cause": secret_cause},
            snapshot=snap_mut,
        )
        # Refus avec marqueur dans un paramètre.
        await gateway.async_execute(
            "set_profile",
            role=ROLE_PARENT,
            params={"profile": "TOPSECRET-PROFILE-" + "z" * 100},
            snapshot=snap_mut,
        )
        # Commande acceptée avec un marqueur dans cause : le payload ne doit pas
        # être recopié dans le journal / recent_commands / vars.
        recent = getattr(gateway, "recent_commands")
        if callable(recent):
            recent = recent()
        blob = (
            repr(list(gateway.journal))
            + repr(list(recent))
            + repr(vars(gateway))
        )
        self.assertNotIn("TOPSECRET", blob)
        # Entrées récentes bornées en taille.
        self.assertLessEqual(len(list(recent)), 50)
        for item in recent:
            if isinstance(item, dict):
                self.assertLessEqual(len(repr(item)), 512)
        self.assertEqual(len(spy.calls), 1)


class PublishFailureNoRetryTest(unittest.IsolatedAsyncioTestCase):
    async def test_publish_failed_refused_no_retry_and_no_success(self):
        spy = SpyPublisher(exc=RuntimeError("broker down"))
        snap = _base_snapshot()
        gateway, spy, snap_mut, clk = GatewayFactory(self).make(
            snapshot=snap, publisher=spy,
        )
        result = await gateway.async_execute(
            "stop", role=ROLE_PARENT, snapshot=snap_mut
        )
        self.assertFalse(result.ok)
        self.assertFalse(result.published)
        self.assertEqual(result.reason, "publish_failed")
        self.assertEqual(len(spy.calls), 1)
        self.assertEqual(gateway.publishes, 0)


if __name__ == "__main__":
    unittest.main()
