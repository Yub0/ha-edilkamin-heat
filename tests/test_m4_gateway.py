"""Tests purs M4 de gateway.async_execute("publish_schedule") : gardes, 1 publish, timeout 45 s, 0 retry."""
from __future__ import annotations

import asyncio
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import load_pure  # noqa: E402

gateway_mod = load_pure("gateway")
flags_mod = load_pure("flags")
gates_mod = load_pure("gates")
commands = load_pure("commands")
schedule_mod = load_pure("schedule")

CommandGateway = gateway_mod.CommandGateway
GatewayResult = gateway_mod.GatewayResult
CapabilityFlags = flags_mod.CapabilityFlags

ROLE_ADMIN = commands.ROLE_ADMIN
ROLE_PARENT = commands.ROLE_PARENT
ROLE_SYSTEM = commands.ROLE_SYSTEM
ROLE_ANONYMOUS = commands.ROLE_ANONYMOUS

START_EPOCH = datetime(2026, 12, 26, 14, 30, 0, tzinfo=timezone.utc).timestamp()
EXPECTED_CANONICAL = (
    '{"version":1,"slots":[{"id":"jour","start":"07:00","end":"21:00",'
    '"temperature_dc":200},{"id":"nuit","start":"21:00","end":"07:00",'
    '"temperature_dc":170}],"fallback":{"temperature_dc":170},"outside":"eco"}'
)
EXPECTED_HASH = "c32cac64"
DEFAULT_MAPPING = {
    "version": 1,
    "slots": [
        {
            "id": "jour",
            "start": "07:00",
            "end": "21:00",
            "temperature_dc": 200,
        },
        {
            "id": "nuit",
            "start": "21:00",
            "end": "07:00",
            "temperature_dc": 170,
        },
    ],
    "fallback": {"temperature_dc": 170},
    "outside": "eco",
}
ALT_MAPPING = {
    "version": 1,
    "slots": [
        {
            "id": "jour",
            "start": "06:30",
            "end": "21:00",
            "temperature_dc": 210,
        },
        {
            "id": "nuit",
            "start": "21:00",
            "end": "06:30",
            "temperature_dc": 180,
        },
    ],
    "fallback": {"temperature_dc": 180},
    "outside": "eco",
}


def _mapping(
    jour=("07:00", "21:00", 200),
    nuit=("21:00", "07:00", 170),
    fallback=170,
    outside="eco",
    slots_count=None,
):
    slots = [
        {"id": "jour", "start": jour[0], "end": jour[1], "temperature_dc": jour[2]},
        {"id": "nuit", "start": nuit[0], "end": nuit[1], "temperature_dc": nuit[2]},
    ]
    if slots_count is not None:
        slots = slots[:slots_count]
    return {
        "version": 1,
        "slots": slots,
        "fallback": {"temperature_dc": fallback},
        "outside": outside,
    }


def _fresh_mapping(mapping=None):
    return json.loads(json.dumps(DEFAULT_MAPPING if mapping is None else mapping))


def _canonical_hash(mapping):
    sched, error = schedule_mod.from_mapping(mapping)
    assert error is None, error
    return schedule_mod.canonicalize(sched), schedule_mod.schedule_hash_hex(sched), sched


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
    """Spy mémoire synchrone/awaitable : aucun réseau, 0 publish réel."""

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
        "maintenance_active": False,
        "time_valid": "ON",
        "schedule_valid": True,
        "command_result": {},
        "command_in_flight": False,
        "bridge_alert": None,
        "schedule_status": None,
        "schedule_state": None,
    }
    snap.update(overrides)
    return snap


def _call_parts(call):
    args, kwargs = call
    topic_called = args[0] if len(args) > 0 else kwargs.get("topic")
    payload = args[1] if len(args) > 1 else kwargs.get("payload")
    qos = kwargs.get("qos", args[2] if len(args) > 2 else None)
    retain = kwargs.get("retain", args[3] if len(args) > 3 else None)
    return topic_called, payload, qos, retain


def _confirm_callback(snap, clock, mapping=None, status="validated"):
    mapping = DEFAULT_MAPPING if mapping is None else mapping

    def _on_publish(topic_called, payload, kwargs):
        if not isinstance(topic_called, str) or not topic_called.endswith(
            "schedule/set"
        ):
            return
        _, hash_value, sched = _canonical_hash(mapping)
        at = _iso(clock.now + 1)
        snap["schedule_status"] = {
            "v": 1,
            "status": status,
            "reason": "",
            "hash": hash_value,
            "at": at,
        }
        snap["schedule_state"] = {
            "version": 1,
            "valid": True,
            "hash": hash_value,
            "accepted_at": at,
            "schedule": sched.to_mapping(),
        }
        snap["fresh"] = True
        snap["stale"] = False

    return _on_publish


def _reject_callback(snap, clock, status="rejected:overlap", reason="overlap"):
    def _on_publish(topic_called, payload, kwargs):
        if not isinstance(topic_called, str) or not topic_called.endswith(
            "schedule/set"
        ):
            return
        snap["schedule_status"] = {
            "v": 1,
            "status": status,
            "reason": reason,
            "hash": "",
            "at": _iso(clock.now + 1),
        }

    return _on_publish


def _stop_confirm_callback(snap, clock):
    def _on_publish(topic_called, payload, kwargs):
        if not isinstance(topic_called, str) or not topic_called.endswith(
            "override/set"
        ):
            return
        parsed = json.loads(payload)
        cid = parsed.get("id")
        snap["command_result"] = {
            "v": 1,
            "id": cid,
            "status": "applied",
            "at": _iso(clock.now + 1),
        }
        snap["fresh"] = True
        snap["stale"] = False

    return _on_publish


class M4GatewayFactory:
    def __init__(self, testcase):
        self.tc = testcase

    def make(
        self,
        *,
        observe=False,
        admin_planning=True,
        parent_actions=True,
        safe_reset_admin=True,
        alerts=False,
        auto_ignite=False,
        gates=None,
        flags=None,
        authority="esp",
        snapshot=None,
        state_provider=None,
        on_publish=None,
        publisher=None,
        no_publisher=False,
        journal=None,
        clock=None,
        confirmation_timeout_s=30.0,
        schedule_confirmation_timeout_s=45.0,
        poll_interval_s=5.0,
        bridge_id="322707E4",
    ):
        if flags is None:
            flags = CapabilityFlags(
                observe=observe,
                alerts=alerts,
                parent_actions=parent_actions,
                admin_planning=admin_planning,
                deadman=False,
                safe_reset_admin=safe_reset_admin,
                auto_ignite=auto_ignite,
            )
        if gates is None:
            gates = gates_mod.m4_unlocked_gates()
        if clock is None:
            clock = FakeClock()
        snap = snapshot if snapshot is not None else _base_snapshot()
        if state_provider is None:
            def state_provider():
                return snap
        if no_publisher:
            spy = None
            raw_publisher = None
        else:
            spy = publisher if publisher is not None else SpyPublisher(
                on_publish=on_publish
            )
            raw_publisher = spy
        gateway = CommandGateway(
            flags=flags,
            authority_mode=authority,
            publisher=raw_publisher,
            bridge_id=bridge_id,
            journal=journal,
            gates=gates,
            state_provider=state_provider,
            clock=clock,
            confirmation_timeout_s=confirmation_timeout_s,
            schedule_confirmation_timeout_s=schedule_confirmation_timeout_s,
            poll_interval_s=poll_interval_s,
            sleep=clock.sleep,
        )
        return gateway, spy, snap, clock


class M4GatewayContractTest(unittest.TestCase):
    def test_gateway_result_schedule_hash_default_none(self):
        result = GatewayResult(ok=False, reason="observe_read_only")
        self.assertTrue(hasattr(result, "schedule_hash"))
        self.assertIsNone(result.schedule_hash)

    def test_schedule_confirmation_timeout_default_45(self):
        gateway = CommandGateway()
        self.assertEqual(gateway.confirmation_timeout_s, 30.0)
        self.assertEqual(gateway.schedule_confirmation_timeout_s, 45.0)
        custom = CommandGateway(schedule_confirmation_timeout_s=12.5)
        self.assertEqual(custom.schedule_confirmation_timeout_s, 12.5)


class M4PublishScheduleRefusalsTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.factory = M4GatewayFactory(self)

    async def _attempt(
        self,
        gateway,
        *,
        action="publish_schedule",
        role=ROLE_ADMIN,
        confirmed=True,
        params=None,
        snapshot=None,
    ):
        if params is None:
            params = {"schedule": _fresh_mapping()}
        if snapshot is None:
            snapshot = {}
        return await gateway.async_execute(
            action,
            role=role,
            confirmed=confirmed,
            params=params,
            snapshot=snapshot,
        )

    async def _assert_refused(
        self,
        *,
        reason,
        role=ROLE_ADMIN,
        confirmed=True,
        params=None,
        snapshot=None,
        **factory_kwargs,
    ):
        gateway, spy, snap, clock = self.factory.make(
            snapshot=snapshot, **factory_kwargs
        )
        result = await self._attempt(
            gateway,
            role=role,
            confirmed=confirmed,
            params=params,
            snapshot=snap,
        )
        self.assertFalse(result.ok, result)
        self.assertEqual(result.reason, reason)
        self.assertFalse(result.published)
        self.assertEqual(spy.calls, [])
        self.assertEqual(gateway.publishes, 0)
        return result

    async def test_roles_parent_system_anonymous_unknown_forbidden(self):
        for role in (
            ROLE_PARENT,
            ROLE_SYSTEM,
            ROLE_ANONYMOUS,
            "guest",
            None,
        ):
            with self.subTest(role=role):
                await self._assert_refused(reason="role_forbidden", role=role)

    async def test_confirm_required_missing_or_non_strict(self):
        for confirmed in (False, None, "true", 1, 0, "yes"):
            with self.subTest(confirmed=repr(confirmed)):
                await self._assert_refused(
                    reason="confirm_required", confirmed=confirmed
                )

    async def test_observe_read_only(self):
        await self._assert_refused(reason="observe_read_only", observe=True)

    async def test_gates_locked_and_m3_only(self):
        await self._assert_refused(
            reason="capability_locked_until_gates",
            gates=gates_mod.locked_gates(),
        )
        await self._assert_refused(
            reason="capability_locked_until_m4:admin_planning",
            gates=gates_mod.m3_unlocked_gates(),
        )

    async def test_admin_planning_flag_off(self):
        await self._assert_refused(
            reason="capability_disabled:admin_planning",
            admin_planning=False,
        )

    async def test_params_outside_schedule_invalid_params(self):
        for params in (
            {},
            {"foo": 1},
            {"schedule": _fresh_mapping(), "extra": 1},
            {"other": _fresh_mapping()},
            {"schedule": _fresh_mapping(), "draft": _fresh_mapping()},
        ):
            with self.subTest(params=list(params)):
                await self._assert_refused(
                    reason="invalid_params", params=params
                )

    async def test_invalid_schedule_tokens(self):
        cases = [
            (
                _mapping(jour=("07:00", "21:00", 200), nuit=("20:00", "07:00", 170)),
                "overlap",
            ),
            (
                _mapping(nuit=("21:00", "02:30", 170)),
                "boundary_dst_gap",
            ),
            (
                _mapping(jour=("03:30", "21:00", 200), nuit=("21:00", "03:30", 170)),
                "unsafe_ignition_time",
            ),
            (_mapping(fallback=169), "temperature_range"),
            (_mapping(fallback=231), "temperature_range"),
            (_mapping(fallback=205), "temperature_step"),
            (_mapping(outside="off"), "outside_mode"),
            (_mapping(slots_count=1), "slot_count"),
        ]
        for mapping, token in cases:
            with self.subTest(token=token):
                await self._assert_refused(
                    reason="invalid_schedule:{token}".format(token=token),
                    params={"schedule": mapping},
                )
        # Charge JSON (chaîne) : parse strict borné 1536 octets, jamais d'exception.
        await self._assert_refused(
            reason="invalid_schedule:payload_too_large",
            params={"schedule": EXPECTED_CANONICAL + " " * (1537 - len(EXPECTED_CANONICAL))},
        )
        await self._assert_refused(
            reason="invalid_schedule:invalid_json",
            params={"schedule": "not json"},
        )
        await self._assert_refused(
            reason="invalid_schedule:invalid_type",
            params={"schedule": 123},
        )

    async def test_authority_shadow_ha_other_refused(self):
        for authority, reason in (
            ("shadow", "shadow_read_only"),
            ("ha", "authority_ha"),
            ("other", "authority_not_esp"),
        ):
            with self.subTest(authority=authority):
                await self._assert_refused(
                    reason=reason, authority=authority
                )
        # Autorité lue depuis le snapshot si le gateway n'en porte pas.
        for mode, reason in (
            ("shadow", "shadow_read_only"),
            ("ha", "authority_ha"),
            ("other", "authority_not_esp"),
        ):
            with self.subTest(snapshot_authority=mode):
                snap = _base_snapshot(authority_mode=mode)
                await self._assert_refused(
                    reason=reason, authority="", snapshot=snap
                )

    async def test_concurrency_in_flight_and_planner_busy(self):
        await self._assert_refused(
            reason="command_in_flight",
            snapshot=_base_snapshot(command_in_flight=True),
        )
        for planner in ("applying:verify", "applying:write"):
            with self.subTest(planner=planner):
                await self._assert_refused(
                    reason="planner_busy",
                    snapshot=_base_snapshot(planner_state=planner),
                )

    async def test_maintenance_safe_alarm_uncertain_suspended_refused(self):
        cases = [
            ("maintenance_active", {"maintenance": True, "maintenance_active": True}),
            ("safe_active", {"safe_active": True}),
            ("alarm_active", {"alarm_active": True}),
            ("uncertain", {"uncertain": True}),
            ("suspended", {"planner_state": "suspended:chrono_on"}),
        ]
        for reason, overrides in cases:
            with self.subTest(reason=reason):
                await self._assert_refused(
                    reason=reason, snapshot=_base_snapshot(**overrides)
                )

    async def test_failsafe_variants_refused(self):
        cases = [
            ("failsafe:state_corrupt", "safe_active"),
            ("failsafe:uncertain", "uncertain"),
            ("failsafe:alarm", "alarm_active"),
        ]
        for planner, reason in cases:
            with self.subTest(planner=planner):
                await self._assert_refused(
                    reason=reason,
                    snapshot=_base_snapshot(planner_state=planner),
                )

    async def test_bridge_offline_stale_stove_unreachable_refused(self):
        await self._assert_refused(
            reason="bridge_offline",
            snapshot=_base_snapshot(bridge_online=False),
        )
        await self._assert_refused(
            reason="stale_state",
            snapshot=_base_snapshot(fresh=False, stale=True),
        )
        await self._assert_refused(
            reason="stove_unreachable",
            snapshot=_base_snapshot(stove_reachable=False),
        )
        await self._assert_refused(
            reason="stove_unreachable",
            snapshot=_base_snapshot(stove_reachable=None),
        )

    async def test_missing_snapshot_keys_fail_closed_zero_publish(self):
        # P2-01: absent freshness/maintenance/in-flight keys are not a green light.
        cases = (
            ("fresh", "stale_state"),
            ("maintenance", "maintenance_active"),
            ("command_in_flight", "command_in_flight"),
        )
        for key, reason in cases:
            with self.subTest(key=key):
                snap = _base_snapshot()
                if key == "maintenance":
                    snap.pop("maintenance", None)
                    snap.pop("maintenance_active", None)
                else:
                    snap.pop(key, None)
                await self._assert_refused(reason=reason, snapshot=snap)

    async def test_command_uncertain_locked_refused_zero_publish(self):
        gateway, spy, snap, clock = self.factory.make()
        self.assertTrue(gateway.restore_state({"uncertain_locked": True}))
        result = await self._attempt(
            gateway, params={"schedule": _fresh_mapping()}, snapshot=snap
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "command_uncertain_locked")
        self.assertFalse(result.published)
        self.assertEqual(spy.calls, [])
        self.assertEqual(gateway.publishes, 0)

    async def test_publisher_absent_and_publisher_raises_no_retry(self):
        gateway, _spy, snap, _clock = self.factory.make(no_publisher=True)
        result = await self._attempt(
            gateway, params={"schedule": _fresh_mapping()}, snapshot=snap
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "publisher_unavailable")
        self.assertFalse(result.published)
        self.assertEqual(gateway.publishes, 0)

        spy = SpyPublisher(exc=RuntimeError("broker down"))
        gateway2, spy2, snap2, _clock2 = self.factory.make(publisher=spy)
        result2 = await self._attempt(
            gateway2, params={"schedule": _fresh_mapping()}, snapshot=snap2
        )
        self.assertFalse(result2.ok)
        self.assertEqual(result2.reason, "publish_failed")
        self.assertFalse(result2.published)
        self.assertEqual(len(spy2.calls), 1)
        self.assertEqual(gateway2.publishes, 0)

    async def test_set_auto_ignite_always_locked_even_m4(self):
        gateway, spy, snap, _clock = self.factory.make(
            observe=False, admin_planning=True
        )
        for params in ({}, {"auto_ignite": True}, {"enabled": True}, {"auto_ignite": False}):
            with self.subTest(params=params):
                result = await gateway.async_execute(
                    "set_auto_ignite",
                    role=ROLE_ADMIN,
                    confirmed=True,
                    params=params,
                    snapshot=snap,
                )
                self.assertFalse(result.ok)
                self.assertEqual(result.reason, "auto_ignite_locked")
                self.assertFalse(result.published)
        self.assertEqual(spy.calls, [])
        self.assertEqual(gateway.publishes, 0)


class M4PublishScheduleAcceptedTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.factory = M4GatewayFactory(self)

    async def _publish(self, gateway, snap, mapping=None):
        return await gateway.async_execute(
            "publish_schedule",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"schedule": _fresh_mapping(mapping)},
            snapshot=snap,
        )

    async def test_default_schedule_single_publish_canonical_203_crc_confirmed(self):
        gateway, spy, snap, clock = self.factory.make()
        spy._on_publish = _confirm_callback(snap, clock, DEFAULT_MAPPING)
        result = await self._publish(gateway, snap)
        self.assertTrue(result.ok, result)
        self.assertEqual(result.reason, "confirmed")
        self.assertEqual(result.status, "confirmed")
        self.assertEqual(result.firmware_status, "validated")
        self.assertEqual(result.schedule_hash, EXPECTED_HASH)
        self.assertTrue(result.published)
        self.assertTrue(result.confirmed)
        self.assertFalse(result.uncertain)
        self.assertEqual(result.action, "publish_schedule")
        self.assertEqual(result.topic, "edilkamin/322707E4/schedule/set")
        self.assertEqual(gateway.publishes, 1)
        self.assertEqual(gateway.timeouts, 0)
        self.assertFalse(gateway.uncertain_locked)
        self.assertEqual(len(spy.calls), 1)
        topic_called, payload, qos, retain = _call_parts(spy.calls[0])
        self.assertEqual(topic_called, "edilkamin/322707E4/schedule/set")
        self.assertEqual(payload, EXPECTED_CANONICAL)
        self.assertEqual(len(payload.encode("utf-8")), 203)
        self.assertEqual(schedule_mod.canonical_hash_hex(payload), EXPECTED_HASH)
        self.assertEqual(qos, 0)
        self.assertIs(retain, False)
        self.assertEqual(json.loads(payload), DEFAULT_MAPPING)

    async def test_validated_unchanged_confirmed(self):
        gateway, spy, snap, clock = self.factory.make()
        spy._on_publish = _confirm_callback(
            snap, clock, DEFAULT_MAPPING, status="validated:unchanged"
        )
        result = await self._publish(gateway, snap)
        self.assertTrue(result.ok, result)
        self.assertEqual(result.reason, "confirmed")
        self.assertEqual(result.status, "confirmed")
        self.assertEqual(result.firmware_status, "validated:unchanged")
        self.assertEqual(result.schedule_hash, EXPECTED_HASH)
        self.assertTrue(result.published)
        self.assertEqual(len(spy.calls), 1)
        self.assertEqual(gateway.publishes, 1)

    async def test_modified_valid_schedule_payload_canonical_and_hash(self):
        alt_canonical, alt_hash, _ = _canonical_hash(ALT_MAPPING)
        self.assertNotEqual(alt_hash, EXPECTED_HASH)
        gateway, spy, snap, clock = self.factory.make()
        spy._on_publish = _confirm_callback(snap, clock, ALT_MAPPING)
        result = await self._publish(gateway, snap, ALT_MAPPING)
        self.assertTrue(result.ok, result)
        self.assertEqual(result.reason, "confirmed")
        self.assertEqual(result.status, "confirmed")
        self.assertEqual(result.firmware_status, "validated")
        self.assertEqual(result.schedule_hash, alt_hash)
        self.assertEqual(len(spy.calls), 1)
        topic_called, payload, qos, retain = _call_parts(spy.calls[0])
        self.assertEqual(topic_called, "edilkamin/322707E4/schedule/set")
        self.assertEqual(payload, alt_canonical)
        self.assertEqual(payload, schedule_mod.build_schedule_payload(ALT_MAPPING))
        self.assertEqual(qos, 0)
        self.assertIs(retain, False)
        self.assertEqual(gateway.publishes, 1)

    async def test_multi_bridge_topic_uses_gateway_bridge_id(self):
        gateway, spy, snap, clock = self.factory.make(bridge_id="BBBBBBBB")
        spy._on_publish = _confirm_callback(snap, clock, DEFAULT_MAPPING)
        result = await self._publish(gateway, snap)
        self.assertTrue(result.ok, result)
        self.assertEqual(len(spy.calls), 1)
        topic_called, payload, qos, retain = _call_parts(spy.calls[0])
        self.assertEqual(topic_called, "edilkamin/BBBBBBBB/schedule/set")
        self.assertEqual(payload, EXPECTED_CANONICAL)
        self.assertEqual(qos, 0)
        self.assertIs(retain, False)

    async def test_flags_mapping_reflected_with_m4_gates(self):
        gateway, spy, snap, clock = self.factory.make(
            flags={
                "observe": False,
                "alerts": False,
                "parent_actions": True,
                "safe_reset_admin": True,
                "admin_planning": True,
                "deadman": False,
                "auto_ignite": False,
            }
        )
        spy._on_publish = _confirm_callback(snap, clock, DEFAULT_MAPPING)
        result = await self._publish(gateway, snap)
        self.assertTrue(result.ok, result)
        self.assertEqual(result.reason, "confirmed")
        self.assertEqual(len(spy.calls), 1)

    async def test_rejected_overlap_never_success_no_lock_single_publish(self):
        gateway, spy, snap, clock = self.factory.make()
        spy._on_publish = _reject_callback(snap, clock)
        result = await self._publish(gateway, snap)
        self.assertFalse(result.ok)
        self.assertTrue(result.published)
        self.assertEqual(result.status, "rejected")
        self.assertFalse(result.confirmed)
        self.assertFalse(result.uncertain)
        self.assertEqual(result.firmware_status, "rejected:overlap")
        self.assertEqual(result.reason, "rejected:overlap")
        self.assertFalse(gateway.uncertain_locked)
        self.assertEqual(gateway.timeouts, 0)
        self.assertEqual(gateway.publishes, 1)
        self.assertEqual(len(spy.calls), 1)
        # Aucun verrou ajouté : un nouvel essai n'est pas bloqué par l'incertain
        # (il republierait une fois, ce que l'on ne déclenche pas ici).
        self.assertFalse(gateway.export_state().get("uncertain_locked", False))

    async def test_nonconforming_confirmation_pending_until_timeout_45s(self):
        cases = []

        def _case(label, mutate):
            cases.append((label, mutate))

        def _set_status(snap, clock, **overrides):
            status = {
                "v": 1,
                "status": "validated",
                "reason": "",
                "hash": EXPECTED_HASH,
                "at": _iso(clock.now + 1),
            }
            status.update(overrides)
            snap["schedule_status"] = status

        def _set_state(snap, clock, **overrides):
            state = {
                "version": 1,
                "valid": True,
                "hash": EXPECTED_HASH,
                "accepted_at": _iso(clock.now + 1),
                "schedule": _fresh_mapping(),
            }
            state.update(overrides)
            snap["schedule_state"] = state

        _case(
            "hash_status_different",
            lambda snap, clock: (
                _set_status(snap, clock, hash="deadbeef"),
                _set_state(snap, clock),
            ),
        )
        _case(
            "state_invalid",
            lambda snap, clock: (
                _set_status(snap, clock),
                _set_state(snap, clock, valid=False, reason="corrupt"),
            ),
        )
        _case(
            "hash_state_different",
            lambda snap, clock: (
                _set_status(snap, clock),
                _set_state(snap, clock, hash="deadbeef"),
            ),
        )
        _case(
            "schedule_state_different",
            lambda snap, clock: (
                _set_status(snap, clock),
                _set_state(
                    snap, clock, schedule=_fresh_mapping(_mapping(fallback=180))
                ),
            ),
        )
        _case(
            "restored_bak",
            lambda snap, clock: (
                _set_status(snap, clock, status="restored:bak", reason="bak"),
                _set_state(snap, clock),
            ),
        )
        _case(
            "at_naive",
            lambda snap, clock: (
                _set_status(snap, clock, at="2026-12-26T14:30:00"),
                _set_state(snap, clock),
            ),
        )
        _case(
            "at_old",
            lambda snap, clock: (
                _set_status(snap, clock, at=_iso(START_EPOCH - 120)),
                _set_state(snap, clock),
            ),
        )
        _case(
            "at_missing",
            lambda snap, clock: (
                _set_status(snap, clock),
                _set_state(snap, clock),
            ),
        )
        for label, mutate in cases:
            with self.subTest(case=label):
                gateway, spy, snap, clock = self.factory.make(
                    schedule_confirmation_timeout_s=45.0,
                    confirmation_timeout_s=30.0,
                    poll_interval_s=5.0,
                )

                def _on_publish(topic_called, payload, kwargs, _m=mutate, _s=snap, _c=clock, _l=label):
                    if not isinstance(topic_called, str) or not topic_called.endswith(
                        "schedule/set"
                    ):
                        return
                    if _l == "at_missing":
                        _m(_s, _c)
                        _s["schedule_status"].pop("at", None)
                    else:
                        _m(_s, _c)

                spy._on_publish = _on_publish
                result = await self._publish(gateway, snap)
                self.assertFalse(result.ok)
                self.assertEqual(result.reason, "uncertain_timeout")
                self.assertEqual(result.status, "uncertain")
                self.assertTrue(result.uncertain)
                self.assertFalse(result.confirmed)
                self.assertTrue(result.published)
                self.assertEqual(result.firmware_status, "uncertain_timeout")
                self.assertTrue(gateway.uncertain_locked)
                self.assertEqual(gateway.timeouts, 1)
                self.assertEqual(gateway.publishes, 1)
                self.assertEqual(len(spy.calls), 1)
                elapsed = clock.now - START_EPOCH
                # Timeout M4 = 45 s (pas le timeout M3 de 30 s).
                self.assertGreaterEqual(elapsed, 45.0 - 1e-6, elapsed)
                self.assertLessEqual(elapsed, 60.0, elapsed)
                journal = list(gateway.journal)
                self.assertTrue(
                    any("uncertain_timeout" in repr(entry) for entry in journal), journal
                )


class M4TimeoutLockAndRecoveryTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.factory = M4GatewayFactory(self)

    async def _publish(self, gateway, snap, mapping=None):
        return await gateway.async_execute(
            "publish_schedule",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"schedule": _fresh_mapping(mapping)},
            snapshot=snap,
        )

    async def test_timeout_then_refusal_then_stop_allows_new_publish(self):
        gateway, spy, snap, clock = self.factory.make(
            schedule_confirmation_timeout_s=45.0, poll_interval_s=5.0
        )
        # Aucune confirmation : état initial sans schedule_status/state.
        spy._on_publish = None
        first = await self._publish(gateway, snap)
        self.assertFalse(first.ok)
        self.assertEqual(first.reason, "uncertain_timeout")
        self.assertTrue(first.published)
        self.assertTrue(first.uncertain)
        self.assertEqual(first.status, "uncertain")
        self.assertEqual(first.firmware_status, "uncertain_timeout")
        self.assertTrue(gateway.uncertain_locked)
        self.assertEqual(gateway.timeouts, 1)
        self.assertEqual(gateway.publishes, 1)
        self.assertEqual(len(spy.calls), 1)
        self.assertGreaterEqual(clock.now - START_EPOCH, 45.0 - 1e-6)

        # Nouvel essai après timeout : refusé, 0 publish supplémentaire.
        spy._on_publish = _confirm_callback(snap, clock, DEFAULT_MAPPING)
        second = await self._publish(gateway, snap)
        self.assertFalse(second.ok)
        self.assertEqual(second.reason, "command_uncertain_locked")
        self.assertFalse(second.published)
        self.assertEqual(len(spy.calls), 1)
        self.assertEqual(gateway.publishes, 1)

        # Stop explicite admin confirmé : nouveau publish override/set, lève le verrou.
        spy._on_publish = _stop_confirm_callback(snap, clock)
        stop_result = await gateway.async_execute(
            "stop",
            role=ROLE_ADMIN,
            confirmed=True,
            params={},
            snapshot=snap,
        )
        self.assertTrue(stop_result.ok, stop_result)
        self.assertTrue(stop_result.published)
        self.assertFalse(gateway.uncertain_locked)
        self.assertEqual(gateway.publishes, 2)
        self.assertEqual(len(spy.calls), 2)
        stop_topic, _payload, qos, retain = _call_parts(spy.calls[-1])
        self.assertEqual(stop_topic, "edilkamin/322707E4/override/set")
        self.assertEqual(qos, 0)
        self.assertIs(retain, False)

        # Reprise possible : un nouveau publish_schedule confirmé publie une seule fois.
        spy._on_publish = _confirm_callback(snap, clock, ALT_MAPPING)
        resumed = await self._publish(gateway, snap, ALT_MAPPING)
        self.assertTrue(resumed.ok, resumed)
        self.assertEqual(resumed.reason, "confirmed")
        self.assertEqual(resumed.firmware_status, "validated")
        self.assertEqual(gateway.publishes, 3)
        self.assertEqual(len(spy.calls), 3)
        schedule_topics = [
            _call_parts(call)[0]
            for call in spy.calls
            if str(_call_parts(call)[0]).endswith("schedule/set")
        ]
        self.assertEqual(len(schedule_topics), 2)
        self.assertEqual(
            schedule_topics,
            [
                "edilkamin/322707E4/schedule/set",
                "edilkamin/322707E4/schedule/set",
            ],
        )

    async def test_restore_state_new_gateway_never_replays(self):
        gateway1, spy1, snap1, clock1 = self.factory.make(
            schedule_confirmation_timeout_s=45.0, poll_interval_s=5.0
        )
        spy1._on_publish = None
        first = await self._publish(gateway1, snap1)
        self.assertEqual(first.reason, "uncertain_timeout")
        self.assertTrue(gateway1.uncertain_locked)
        exported = gateway1.export_state()
        self.assertIs(exported.get("uncertain_locked"), True)
        self.assertEqual(len(spy1.calls), 1)

        # Redémarrage : nouveau gateway, nouveau spy, restore de l'état incertain.
        gateway2, spy2, snap2, clock2 = self.factory.make()
        self.assertTrue(gateway2.restore_state(exported))
        self.assertTrue(gateway2.uncertain_locked)
        await asyncio.sleep(0)
        self.assertEqual(spy2.calls, [])
        self.assertEqual(gateway2.publishes, 0)
        attempt = await self._publish(gateway2, snap2)
        self.assertFalse(attempt.ok)
        self.assertEqual(attempt.reason, "command_uncertain_locked")
        self.assertFalse(attempt.published)
        self.assertEqual(spy2.calls, [])
        self.assertEqual(gateway2.publishes, 0)
        # Aucun rejeu même avec des données forgées dans l'état persisté.
        gateway3, spy3, _snap3, _clock3 = self.factory.make()
        gateway3.restore_state(
            {
                "uncertain_locked": False,
                "pending": [
                    {
                        "id": "ord-20261226T143000-001",
                        "action": "publish_schedule",
                        "payload": EXPECTED_CANONICAL,
                    }
                ],
                "last_command": {"action": "publish_schedule"},
            }
        )
        await asyncio.sleep(0)
        self.assertEqual(spy3.calls, [])
        self.assertEqual(gateway3.publishes, 0)


class M4JournalRecentBoundedAndNoRawPayloadTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.factory = M4GatewayFactory(self)

    async def test_journal_200_recent_50_and_no_raw_payload(self):
        gateway, spy, snap, clock = self.factory.make()
        for _ in range(260):
            await gateway.async_execute(
                "publish_schedule",
                role=ROLE_ADMIN,
                confirmed=False,
                params={"schedule": _fresh_mapping()},
                snapshot=snap,
            )
        self.assertEqual(spy.calls, [])
        self.assertLessEqual(len(gateway.journal), 200)
        self.assertGreater(len(gateway.journal), 0)
        recent = getattr(gateway, "recent_commands")
        if callable(recent):
            recent = recent()
        recent = list(recent)
        self.assertLessEqual(len(recent), 50)
        blob = repr(list(gateway.journal)) + repr(recent)
        self.assertNotIn(EXPECTED_CANONICAL, blob)
        self.assertNotIn("temperature_dc", blob)

        # Publication acceptée : le journal/récent contient hash/bytes bornés,
        # jamais le payload brut.
        gateway2, spy2, snap2, clock2 = self.factory.make()
        spy2._on_publish = _confirm_callback(snap2, clock2, DEFAULT_MAPPING)
        result = await gateway2.async_execute(
            "publish_schedule",
            role=ROLE_ADMIN,
            confirmed=True,
            params={"schedule": _fresh_mapping()},
            snapshot=snap2,
        )
        self.assertTrue(result.ok, result)
        journal2 = list(gateway2.journal)
        recent_attr = getattr(gateway2, "recent_commands")
        if callable(recent_attr):
            recent_attr = recent_attr()
        recent2 = list(recent_attr)
        blob2 = repr(journal2) + repr(recent2) + repr(vars(gateway2))
        self.assertNotIn(EXPECTED_CANONICAL, blob2)
        self.assertNotIn("temperature_dc", blob2)
        self.assertIn(EXPECTED_HASH, blob2)
        publish_records = [
            record
            for record in recent2
            if isinstance(record, dict)
            and record.get("action") == "publish_schedule"
            and record.get("status") == "confirmed"
        ]
        self.assertTrue(publish_records, recent2)
        record = publish_records[-1]
        self.assertEqual(record.get("payload_bytes"), 203)
        self.assertIn(EXPECTED_HASH, repr(record))
        for entry in journal2 + recent2:
            if isinstance(entry, dict):
                self.assertLessEqual(len(repr(entry)), 1024)


if __name__ == "__main__":
    unittest.main()
