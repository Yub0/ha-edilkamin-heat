"""Tests purs M5 du CommandGateway : `set_auto_ignite` gaté, 0 publish réel, SpyPublisher."""
from __future__ import annotations

import asyncio
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import load_pure  # noqa: E402

commands = load_pure("commands")
flags_mod = load_pure("flags")
gates_mod = load_pure("gates")
gateway_mod = load_pure("gateway")

CommandGateway = gateway_mod.CommandGateway
CapabilityFlags = flags_mod.CapabilityFlags
ROLE_ADMIN = commands.ROLE_ADMIN
ROLE_PARENT = commands.ROLE_PARENT
ROLE_SYSTEM = commands.ROLE_SYSTEM
ROLE_ANONYMOUS = commands.ROLE_ANONYMOUS

START_EPOCH = 1798295400.0


def _iso(epoch: float) -> str:
    from datetime import datetime, timezone

    return datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat().replace(
        "+00:00", "Z"
    )


class FakeClock:
    def __init__(self, start: float = START_EPOCH):
        self.now = start

    def __call__(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.now += float(seconds)
        await asyncio.sleep(0)


class _Awaitable:
    def __init__(self, callback):
        self._callback = callback

    def __await__(self):
        if self._callback is not None:
            self._callback()
        if False:  # pragma: no cover
            yield None
        return None


class SpyPublisher:
    def __init__(self, on_publish=None):
        self.calls = []
        self._on_publish = on_publish

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        callback = None
        if self._on_publish is not None:
            on_publish = self._on_publish
            topic_arg = args[0] if args else kwargs.get("topic")
            payload_arg = args[1] if len(args) > 1 else kwargs.get("payload")

            def callback():
                return on_publish(topic_arg, payload_arg, kwargs)

        return _Awaitable(callback)


def _base_snapshot(**overrides):
    snap = {
        "authority_mode": "esp",
        "authority_state": {
            "v": 1,
            "mode": "esp",
            "auto_ignite": False,
            "at": _iso(START_EPOCH - 100),
        },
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
        "auto_ignite_capability": True,
        "u1_resolved": True,
        "auto_ignite_kill_switch": False,
        "auto_ignite_current": False,
        "ignition_count_today": 0,
        "diag_fresh": True,
        "diag_provenance": "ok",
        "firmware_supported": True,
    }
    snap.update(overrides)
    return snap


def _confirm_authority(snap, clock, *, auto_ignite=True, mode="esp", status=None):
    def _on_publish(topic_called, payload, kwargs):
        parsed = json.loads(payload)
        cid = parsed["id"]
        at = _iso(clock.now + 1)
        snap["authority_state"] = {
            "v": 1,
            "mode": mode,
            "auto_ignite": auto_ignite,
            "at": at,
        }
        if status is not None:
            snap["command_result"] = {
                "v": 1,
                "id": cid,
                "status": status,
                "at": at,
            }

    return _on_publish


def _reject_callback(snap, clock, status="rejected:u1_unresolved"):
    def _on_publish(topic_called, payload, kwargs):
        parsed = json.loads(payload)
        snap["command_result"] = {
            "v": 1,
            "id": parsed["id"],
            "status": status,
            "at": _iso(clock.now + 1),
        }

    return _on_publish


class M5Factory:
    def __init__(self, testcase):
        self.tc = testcase

    def make(
        self,
        *,
        observe=False,
        auto_ignite=True,
        auto_ignite_kill_switch=False,
        parent_actions=True,
        safe_reset_admin=True,
        admin_planning=True,
        gates=None,
        authority="esp",
        snapshot=None,
        flags=None,
        on_publish=None,
        publisher=None,
        clock=None,
        poll_interval_s=5.0,
        confirmation_timeout_s=30.0,
        bridge_id="322707E4",
    ):
        if flags is None:
            flags = CapabilityFlags(
                observe=observe,
                parent_actions=parent_actions,
                safe_reset_admin=safe_reset_admin,
                admin_planning=admin_planning,
                auto_ignite=auto_ignite,
                auto_ignite_kill_switch=auto_ignite_kill_switch,
            )
        if gates is None:
            gates = gates_mod.m5_unlocked_gates()
        if clock is None:
            clock = FakeClock()
        snap = snapshot if snapshot is not None else _base_snapshot()
        spy = publisher if publisher is not None else SpyPublisher(on_publish=on_publish)
        gateway = CommandGateway(
            flags=flags,
            authority_mode=authority,
            publisher=spy,
            bridge_id=bridge_id,
            gates=gates,
            state_provider=lambda: snap,
            clock=clock,
            confirmation_timeout_s=confirmation_timeout_s,
            poll_interval_s=poll_interval_s,
            sleep=clock.sleep,
        )
        return gateway, spy, snap, clock


def _payload(call):
    _topic_called, payload, qos, retain = (
        call[0][0],
        call[0][1],
        call[1].get("qos"),
        call[1].get("retain"),
    )
    return payload, qos, retain


class AuthorityBuilderM5Test(unittest.TestCase):
    def test_auto_ignite_true_requires_explicit_test_gate_and_esp(self):
        cid = "ord-20261226T143000-001"
        with self.assertRaises(ValueError):
            commands.build_authority_payload("esp", cid, True)
        with self.assertRaises(ValueError):
            commands.build_authority_payload("esp", cid, "true", allow_auto_ignite=True)
        with self.assertRaises(ValueError):
            commands.build_authority_payload("shadow", cid, True, allow_auto_ignite=True)
        payload = commands.build_authority_payload(
            "esp", cid, True, allow_auto_ignite=True
        )
        parsed = json.loads(payload)
        self.assertEqual(
            parsed,
            {"v": 1, "id": cid, "mode": "esp", "auto_ignite": True},
        )
        self.assertLessEqual(len(payload.encode("utf-8")), 96)
        # Default stays false-only.
        self.assertEqual(
            json.loads(commands.build_authority_payload("esp", cid))["auto_ignite"],
            False,
        )


class M5GatewayRefusalLiveDefaultTest(unittest.IsolatedAsyncioTestCase):
    async def test_live_locked_gates_zero_publish_even_forged_flag_and_admin(self):
        for kwargs in (
            {"gates": gates_mod.locked_gates(), "observe": True, "auto_ignite": False},
            {"gates": gates_mod.locked_gates(), "observe": False, "auto_ignite": True},
            {"gates": gates_mod.m3_unlocked_gates(), "observe": False, "auto_ignite": True},
            {"gates": gates_mod.m4_unlocked_gates(), "observe": False, "auto_ignite": True},
        ):
            with self.subTest(kwargs=kwargs):
                for params in (
                    {"auto_ignite": True},
                    {"enabled": True},
                    {"value": True},
                    {"auto_ignite": False},
                    {},
                ):
                    gateway, spy, snap, _clk = self.factory.make(**kwargs)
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
                    self.assertEqual(gateway.publishes, 0)

    def setUp(self):
        self.factory = M5Factory(self)

    async def test_partial_m5_gates_typed_tokens_zero_publish(self):
        cases = (
            (gates_mod.m5_unlocked_gates(g_s3=False), "capability_locked_until_m5"),
            (gates_mod.m5_unlocked_gates(g_s3a=False), "capability_locked_until_m5"),
            (gates_mod.m5_unlocked_gates(u1_resolved=False), "u1_unresolved"),
        )
        for gates, token in cases:
            with self.subTest(token=token):
                gateway, spy, snap, _clk = self.factory.make(gates=gates)
                result = await gateway.async_execute(
                    "set_auto_ignite",
                    role=ROLE_ADMIN,
                    confirmed=True,
                    params={"auto_ignite": True},
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, token)
                self.assertEqual(spy.calls, [])

    async def test_role_guard_rejects_parent_system_anonymous_zero_publish(self):
        for role in (ROLE_PARENT, ROLE_SYSTEM, ROLE_ANONYMOUS, "bogus"):
            with self.subTest(role=role):
                gateway, spy, snap, _clk = self.factory.make()
                result = await gateway.async_execute(
                    "set_auto_ignite",
                    role=role,
                    confirmed=True,
                    params={"auto_ignite": True},
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "role_forbidden")
                self.assertEqual(spy.calls, [])

    async def test_confirmation_observe_flag_and_authority_refusals(self):
        cases = (
            ({"observe": True}, True, None, "observe_read_only"),
            ({}, False, None, "confirm_required"),
            ({}, "true", None, "confirm_required"),
            ({}, 1, None, "confirm_required"),
            ({"auto_ignite": False}, True, None, "capability_disabled:auto_ignite"),
            ({"authority": "shadow"}, True, None, "shadow_read_only"),
            ({"authority": "ha"}, True, None, "authority_ha"),
            ({"authority": "weird"}, True, None, "authority_not_esp"),
        )
        for kwargs, confirmed, _unused, token in cases:
            with self.subTest(kwargs=kwargs, confirmed=confirmed):
                gateway, spy, snap, _clk = self.factory.make(**kwargs)
                result = await gateway.async_execute(
                    "set_auto_ignite",
                    role=ROLE_ADMIN,
                    confirmed=confirmed,
                    params={"auto_ignite": True},
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, token)
                self.assertEqual(spy.calls, [])

    async def test_firmware_capability_and_u1_announcement_required_zero_publish(self):
        cases = (
            ({"diag_fresh": False}, "firmware_diag_unverified"),
            ({"diag_provenance": "stale_diag"}, "firmware_diag_unverified"),
            ({"auto_ignite_capability": False}, "firmware_capability_missing"),
            ({"auto_ignite_capability": None}, "firmware_capability_missing"),
            ({"u1_resolved": False}, "u1_unresolved"),
            ({"u1_resolved": None}, "u1_unresolved"),
        )
        for overrides, token in cases:
            with self.subTest(overrides=overrides):
                snap = _base_snapshot(**overrides)
                gateway, spy, snap_mut, _clk = self.factory.make(snapshot=snap)
                result = await gateway.async_execute(
                    "set_auto_ignite",
                    role=ROLE_ADMIN,
                    confirmed=True,
                    params={"auto_ignite": True},
                    snapshot=snap_mut,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, token)
                self.assertEqual(spy.calls, [])

    async def test_unsafe_states_and_invalid_params_refuse_zero_publish(self):
        cases = (
            ({}, {}, "invalid_params"),
            ({"auto_ignite": "true"}, {}, "invalid_params"),
            ({"auto_ignite": 1}, {}, "invalid_params"),
            ({"auto_ignite": True, "enabled": False}, {}, "invalid_params"),
            ({"auto_ignite": True}, {"command_in_flight": True}, "command_in_flight"),
            ({"auto_ignite": True}, {"command_in_flight": None}, "command_in_flight"),
            ({"auto_ignite": True}, {"planner_state": "applying:schedule"}, "planner_busy"),
            ({"auto_ignite": True}, {"bridge_online": False}, "bridge_offline"),
            ({"auto_ignite": True}, {"fresh": False}, "stale_state"),
            ({"auto_ignite": True}, {"fresh": None}, "stale_state"),
            ({"auto_ignite": True}, {"stove_reachable": False}, "stove_unreachable"),
            ({"auto_ignite": True}, {"safe_active": True}, "safe_active"),
            ({"auto_ignite": True}, {"alarm_active": True}, "alarm_active"),
            ({"auto_ignite": True}, {"uncertain": True}, "uncertain"),
            ({"auto_ignite": True}, {"planner_state": "suspended:double_writer"}, "suspended"),
            ({"auto_ignite": True}, {"planner_state": "failsafe:state_corrupt"}, "safe_active"),
            ({"auto_ignite": True}, {"maintenance": True}, "maintenance_active"),
            ({"auto_ignite": True}, {"time_valid": "OFF"}, "time_invalid"),
            ({"auto_ignite": True}, {"schedule_valid": False}, "schedule_invalid"),
        )
        for params, overrides, token in cases:
            with self.subTest(params=params, overrides=overrides):
                snap = _base_snapshot(**overrides)
                gateway, spy, snap_mut, _clk = self.factory.make(snapshot=snap)
                result = await gateway.async_execute(
                    "set_auto_ignite",
                    role=ROLE_ADMIN,
                    confirmed=True,
                    params=params,
                    snapshot=snap_mut,
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, token)
                self.assertEqual(spy.calls, [])

    async def test_kill_switch_blocks_true_zero_publish(self):
        # Live locked gates + kill-switch engaged: explicit kill-switch token.
        live_gateway, live_spy, live_snap, _clk = self.factory.make(
            auto_ignite_kill_switch=True,
            auto_ignite=False,
            observe=True,
            gates=gates_mod.locked_gates(),
        )
        live_result = await live_gateway.async_execute(
            "set_auto_ignite",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"auto_ignite": True},
            snapshot=live_snap,
        )
        self.assertFalse(live_result.ok)
        self.assertEqual(live_result.reason, "auto_ignite_kill_switch_active")
        self.assertEqual(live_spy.calls, [])
        gateway, spy, snap, _clk = self.factory.make(auto_ignite_kill_switch=True)
        result = await gateway.async_execute(
            "set_auto_ignite",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"auto_ignite": True},
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertFalse(result.published)
        self.assertEqual(result.reason, "auto_ignite_kill_switch_active")
        self.assertEqual(spy.calls, [])
        # Snapshot kill-switch also blocks.
        snap2 = _base_snapshot(auto_ignite_kill_switch=True)
        gateway2, spy2, snap2_mut, _clk2 = self.factory.make(
            auto_ignite_kill_switch=False, snapshot=snap2
        )
        result2 = await gateway2.async_execute(
            "set_auto_ignite",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"auto_ignite": True},
            snapshot=snap2_mut,
        )
        self.assertEqual(result2.reason, "auto_ignite_kill_switch_active")
        self.assertEqual(spy2.calls, [])

    async def test_false_without_kill_switch_explicit_refusal_zero_publish(self):
        gateway, spy, snap, _clk = self.factory.make()
        result = await gateway.async_execute(
            "set_auto_ignite",
            role=ROLE_ADMIN,
            confirmed=False,
            params={"auto_ignite": False},
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "noop_local_firmware_unchanged")
        self.assertFalse(result.published)
        self.assertEqual(spy.calls, [])
        self.assertEqual(gateway.publishes, 0)
        self.assertTrue(
            any(
                e.get("reason") == "noop_local_firmware_unchanged"
                for e in gateway.journal
            )
        )


class M5GatewaySuccessTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.factory = M5Factory(self)

    async def test_m5_unlocked_single_publish_authority_set_confirmed(self):
        gateway, spy, snap, clock = self.factory.make()
        spy._on_publish = _confirm_authority(snap, clock, auto_ignite=True)
        result = await gateway.async_execute(
            "set_auto_ignite",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"auto_ignite": True},
            snapshot=snap,
        )
        self.assertTrue(result.ok, result)
        self.assertEqual(result.reason, "confirmed")
        self.assertEqual(result.status, "confirmed")
        self.assertTrue(result.published)
        self.assertTrue(result.confirmed)
        self.assertFalse(result.uncertain)
        self.assertEqual(result.action, "set_auto_ignite")
        self.assertEqual(result.topic, "edilkamin/322707E4/authority/set")
        self.assertEqual(len(spy.calls), 1)
        self.assertEqual(gateway.publishes, 1)
        self.assertEqual(gateway.timeouts, 0)
        self.assertFalse(gateway.uncertain_locked)
        payload, qos, retain = _payload(spy.calls[0])
        parsed = json.loads(payload)
        self.assertEqual(parsed["v"], 1)
        self.assertEqual(parsed["mode"], "esp")
        self.assertIs(parsed["auto_ignite"], True)
        self.assertEqual(parsed["id"], result.id)
        self.assertLessEqual(len(payload.encode("utf-8")), 96)
        self.assertEqual(qos, 0)
        self.assertIs(retain, False)
        # Only authority/set is published: no override/ignition command.
        topics = [call[0][0] for call in spy.calls]
        self.assertEqual(topics, ["edilkamin/322707E4/authority/set"])
        self.assertNotIn("action", parsed)
        # Journal has no raw payload and records auto_ignite bool.
        journal = list(gateway.journal)
        self.assertTrue(journal)
        for entry in journal:
            self.assertNotIn("payload", entry)
        self.assertTrue(
            any(e.get("event") == "command_confirmed" and e.get("auto_ignite") is True for e in journal)
        )

    async def test_multi_bridge_topic_uses_gateway_bridge_id(self):
        gateway, spy, snap, clock = self.factory.make(bridge_id="BBBBBBBB")
        spy._on_publish = _confirm_authority(snap, clock, auto_ignite=True)
        result = await gateway.async_execute(
            "set_auto_ignite",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"enabled": True},
            snapshot=snap,
        )
        self.assertTrue(result.ok, result)
        self.assertEqual(spy.calls[0][0][0], "edilkamin/BBBBBBBB/authority/set")

    async def test_confirmation_requires_matching_auto_ignite_value(self):
        gateway, spy, snap, clock = self.factory.make()
        # Authority state stays auto_ignite=false even with fresh at/mode esp:
        # must not confirm, must time out uncertain without retry.
        spy._on_publish = _confirm_authority(snap, clock, auto_ignite=False)
        result = await gateway.async_execute(
            "set_auto_ignite",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"auto_ignite": True},
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "uncertain_timeout")
        self.assertTrue(result.uncertain)
        self.assertTrue(result.published)
        self.assertTrue(gateway.uncertain_locked)
        self.assertEqual(gateway.timeouts, 1)
        self.assertEqual(len(spy.calls), 1)
        # A second attempt is refused (no retry).
        result2 = await gateway.async_execute(
            "set_auto_ignite",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"auto_ignite": True},
            snapshot=_base_snapshot(),
        )
        self.assertFalse(result2.ok)
        self.assertEqual(result2.reason, "command_uncertain_locked")
        self.assertEqual(len(spy.calls), 1)

    async def test_rejected_u1_unresolved_never_success_no_retry_no_lock(self):
        gateway, spy, snap, clock = self.factory.make()
        spy._on_publish = _reject_callback(snap, clock, "rejected:u1_unresolved")
        result = await gateway.async_execute(
            "set_auto_ignite",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"auto_ignite": True},
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertFalse(result.confirmed)
        self.assertTrue(result.published)
        self.assertEqual(result.status, "rejected")
        self.assertEqual(result.reason, "rejected:u1_unresolved")
        self.assertEqual(result.firmware_status, "rejected:u1_unresolved")
        self.assertFalse(result.uncertain)
        self.assertFalse(gateway.uncertain_locked)
        self.assertEqual(gateway.timeouts, 0)
        self.assertEqual(gateway.publishes, 1)
        self.assertEqual(len(spy.calls), 1)
        self.assertTrue(
            any(
                e.get("event") == "command_rejected"
                and e.get("reason") == "rejected:u1_unresolved"
                for e in gateway.journal
            )
        )

    async def test_timeout_uncertain_locked_single_publish_no_retry_replay(self):
        gateway, spy, snap, _clock = self.factory.make()
        # No publisher callback: confirmation never arrives.
        result = await gateway.async_execute(
            "set_auto_ignite",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"auto_ignite": True},
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "uncertain_timeout")
        self.assertTrue(result.uncertain)
        self.assertTrue(result.published)
        self.assertEqual(len(spy.calls), 1)
        self.assertEqual(gateway.publishes, 1)
        self.assertEqual(gateway.timeouts, 1)
        self.assertTrue(gateway.uncertain_locked)
        # New gateway restored uncertain: no replay, refuses before publish.
        restored = CommandGateway(
            flags=CapabilityFlags(
                observe=False,
                parent_actions=True,
                safe_reset_admin=True,
                auto_ignite=True,
            ),
            authority_mode="esp",
            publisher=SpyPublisher(),
            gates=gates_mod.m5_unlocked_gates(),
            state_provider=lambda: snap,
            clock=FakeClock(),
            poll_interval_s=5.0,
        )
        restored.restore_state(gateway.export_state())
        spy2 = restored.publisher
        result2 = await restored.async_execute(
            "set_auto_ignite",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"auto_ignite": True},
            snapshot=snap,
        )
        self.assertFalse(result2.ok)
        self.assertEqual(result2.reason, "command_uncertain_locked")
        self.assertEqual(spy2.calls, [])
        self.assertEqual(restored.publishes, 0)

    async def test_kill_switch_deactivation_requires_confirm_and_publishes_false_once(self):
        # Without confirmation: refused, 0 publish.
        gateway, spy, snap, clock = self.factory.make(auto_ignite_kill_switch=True)
        spy._on_publish = _confirm_authority(snap, clock, auto_ignite=False)
        result = await gateway.async_execute(
            "set_auto_ignite",
            role=ROLE_ADMIN,
            confirmed=False,
            params={"auto_ignite": False},
            snapshot=snap,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "confirm_required")
        self.assertEqual(spy.calls, [])
        # With confirmation: exactly one authority/set auto_ignite=false.
        snap2 = _base_snapshot(
            auto_ignite_kill_switch=True,
            authority_state={
                "v": 1,
                "mode": "esp",
                "auto_ignite": True,
                "at": _iso(START_EPOCH - 100),
            },
        )
        gateway2, spy2, snap2_mut, clock2 = self.factory.make(
            auto_ignite_kill_switch=True, snapshot=snap2
        )
        spy2._on_publish = _confirm_authority(snap2_mut, clock2, auto_ignite=False)
        result2 = await gateway2.async_execute(
            "set_auto_ignite",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"auto_ignite": False},
            snapshot=snap2_mut,
        )
        self.assertTrue(result2.ok, result2)
        self.assertEqual(result2.reason, "confirmed")
        self.assertEqual(len(spy2.calls), 1)
        payload, qos, retain = _payload(spy2.calls[0])
        parsed = json.loads(payload)
        self.assertIs(parsed["auto_ignite"], False)
        self.assertEqual(parsed["mode"], "esp")
        self.assertEqual(qos, 0)
        self.assertIs(retain, False)
        self.assertLessEqual(len(payload.encode("utf-8")), 96)
        journal = list(gateway2.journal)
        self.assertTrue(
            any(
                e.get("event") == "command_confirmed"
                and e.get("action") == "set_auto_ignite"
                and e.get("auto_ignite") is False
                for e in journal
            )
        )

    async def test_set_authority_still_forces_auto_ignite_false_under_m5(self):
        snap = _base_snapshot(
            authority_mode="shadow",
            authority_state={"v": 1, "mode": "shadow", "auto_ignite": False},
        )

        def _confirm(topic_called, payload, kwargs):
            parsed = json.loads(payload)
            snap["authority_mode"] = parsed["mode"]
            snap["authority_state"] = {
                "v": 1,
                "mode": parsed["mode"],
                "auto_ignite": parsed["auto_ignite"],
                "at": _iso(START_EPOCH + 1),
            }

        gateway, spy, snap_mut, _clock = self.factory.make(
            authority="shadow", snapshot=snap, on_publish=_confirm
        )
        result = await gateway.async_execute(
            "set_authority",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"mode": "esp"},
            snapshot=snap_mut,
        )
        self.assertTrue(result.ok, result)
        payload, _qos, _retain = _payload(spy.calls[0])
        self.assertIs(json.loads(payload)["auto_ignite"], False)


if __name__ == "__main__":
    unittest.main()
