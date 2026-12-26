"""Tests purs M3 de persistance du verrou incertain (export/restore gateway, zéro rejeu).

Vérifie que ``CommandGateway.export_state()`` / ``restore_state()`` :
- n'exporte que l'état minimal sérialisable (dont ``uncertain_locked``) ;
- ne restaure le verrou que si ``uncertain_locked is True`` (booléen strict) ;
- ignore toute commande en attente / ``last_command`` / ``in_flight`` ;
- n'appelle jamais le publisher (spy 0) et ne rejoue aucune commande ;
- après restauration, refuse les actions non-stop ``command_uncertain_locked``,
  autorise un ``stop`` explicite (nouvel id) puis efface le verrou.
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

gateway_mod = load_pure("gateway")
flags_mod = load_pure("flags")
gates_mod = load_pure("gates")
commands = load_pure("commands")

CommandGateway = gateway_mod.CommandGateway
CapabilityFlags = flags_mod.CapabilityFlags

ROLE_ADMIN = commands.ROLE_ADMIN
ROLE_PARENT = commands.ROLE_PARENT

START_EPOCH = datetime(2026, 12, 26, 14, 30, 0, tzinfo=timezone.utc).timestamp()


def _iso(epoch):
    return (
        datetime.fromtimestamp(epoch, tz=timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    )


class _Awaitable:
    def __init__(self):
        pass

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
        topic_called = args[0] if args else kwargs.get("topic")
        payload = args[1] if len(args) > 1 else kwargs.get("payload")
        if self._on_publish is not None:
            self._on_publish(topic_called, payload, kwargs)
        return _Awaitable()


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


def _auto_confirm_publisher(snap, clock):
    def _on_publish(topic_called, payload, kwargs):
        parsed = json.loads(payload)
        cid = parsed.get("id")
        at = _iso(clock.now + 1)
        if cid:
            snap["command_result"] = {
                "v": 1,
                "id": cid,
                "status": "confirmed",
                "at": at,
            }
            if topic_called and topic_called.endswith("override/set"):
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

    return _on_publish


def _make_gateway(
    *,
    snapshot=None,
    confirmation_timeout_s=30.0,
    poll_interval_s=0.25,
    listener=None,
    clock=None,
):
    flags = CapabilityFlags(
        observe=False,
        alerts=False,
        parent_actions=True,
        safe_reset_admin=True,
        admin_planning=False,
        deadman=False,
        auto_ignite=False,
    )
    if clock is None:
        clock = FakeClock()
    snap = snapshot if snapshot is not None else _base_snapshot()
    spy = SpyPublisher()
    gateway = CommandGateway(
        flags=flags,
        authority_mode="esp",
        publisher=spy,
        bridge_id="322707E4",
        gates=gates_mod.m3_unlocked_gates(),
        state_provider=lambda: snap,
        clock=clock,
        confirmation_timeout_s=confirmation_timeout_s,
        poll_interval_s=poll_interval_s,
        sleep=clock.sleep,
        state_listener=listener,
    )
    return gateway, spy, snap, clock


def _payload(result):
    return json.loads(result.payload)


class ExportStateTest(unittest.IsolatedAsyncioTestCase):
    async def test_export_initial_is_minimal_json_no_payload(self):
        gateway, spy, snap, clock = _make_gateway()
        state = gateway.export_state()
        self.assertIsInstance(state, dict)
        self.assertIs(state["uncertain_locked"], False)
        self.assertNotIn("pending", state)
        self.assertNotIn("payload", state)
        self.assertEqual(json.loads(json.dumps(state)), state)
        self.assertEqual(spy.calls, [])

    async def test_timeout_exports_uncertain_locked_true_without_pending_or_secret(self):
        gateway, spy, snap, clock = _make_gateway(confirmation_timeout_s=0.0)
        result = await gateway.async_execute(
            "stop", role=ROLE_PARENT, snapshot=snap
        )
        self.assertEqual(result.reason, "uncertain_timeout")
        self.assertTrue(result.uncertain)
        self.assertEqual(gateway.uncertain_locked, True)
        self.assertEqual(len(spy.calls), 1)
        state = gateway.export_state()
        self.assertIs(state["uncertain_locked"], True)
        self.assertNotIn("pending", state)
        self.assertNotIn("in_flight", state)
        self.assertNotIn("payload", state)
        safe_last = state.get("last_command")
        if isinstance(safe_last, dict):
            for forbidden in ("payload", "payload_raw", "secret", "token"):
                self.assertNotIn(forbidden, safe_last)
        self.assertEqual(json.loads(json.dumps(state)), state)


class RestoreStateTest(unittest.IsolatedAsyncioTestCase):
    async def test_restore_requires_strict_bool_true(self):
        invalid_values = (
            None,
            0,
            1,
            -1,
            "true",
            "True",
            "1",
            [True],
            {"value": True},
            b"true",
            False,
        )
        for value in invalid_values:
            with self.subTest(value=value):
                gateway, spy, snap, clock = _make_gateway()
                restored = gateway.restore_state({"uncertain_locked": value})
                self.assertIs(restored, False)
                self.assertIs(gateway.uncertain_locked, False)
                self.assertEqual(spy.calls, [])
                self.assertEqual(gateway.publishes, 0)
                self.assertEqual(gateway.timeouts, 0)
                self.assertEqual(gateway.refused, 0)
                self.assertIs(gateway.in_flight, False)
                self.assertEqual(list(gateway.recent_commands), [])
                self.assertIsNone(gateway.last_command)

    async def test_restore_malformed_data_is_ignored_without_crash_or_publish(self):
        for data in (None, "invalid", 42, [], [True], {}, {"v": 1}, {"uncertain_locked": None}):
            with self.subTest(data=data):
                gateway, spy, snap, clock = _make_gateway()
                restored = gateway.restore_state(data)
                self.assertIs(restored, False)
                self.assertIs(gateway.uncertain_locked, False)
                self.assertEqual(spy.calls, [])
                self.assertEqual(gateway.publishes, 0)

    async def test_restore_true_locks_without_any_publish(self):
        for data in (
            {"uncertain_locked": True},
            {"v": 1, "uncertain_locked": True, "bridge_id": "322707E4"},
        ):
            with self.subTest(data=data):
                gateway, spy, snap, clock = _make_gateway()
                restored = gateway.restore_state(data)
                self.assertIs(restored, True)
                self.assertIs(gateway.uncertain_locked, True)
                self.assertEqual(spy.calls, [])
                self.assertEqual(gateway.publishes, 0)
                self.assertEqual(gateway.timeouts, 0)
                self.assertIs(gateway.in_flight, False)
                self.assertEqual(list(gateway.recent_commands), [])
                self.assertIsNone(gateway.last_command)
                self.assertIs(gateway.export_state()["uncertain_locked"], True)

    async def test_restore_ignores_pending_commands_and_last_command(self):
        exported = {
            "v": 1,
            "uncertain_locked": True,
            "pending": [
                {
                    "id": "ord-20261226T143000-001",
                    "action": "boost",
                    "payload": '{"action":"boost"}',
                }
            ],
            "recent_commands": [
                {
                    "id": "ord-20261226T143000-001",
                    "action": "boost",
                    "status": "pending",
                }
            ],
            "in_flight": True,
            "last_command": {
                "id": "ord-20261226T143000-001",
                "action": "boost",
                "status": "uncertain",
                "payload": '{"action":"boost"}',
            },
            "command": {"id": "ord-20261226T143000-001", "action": "boost"},
            "secret": "TOPSECRET",
        }
        gateway, spy, snap, clock = _make_gateway()
        restored = gateway.restore_state(json.loads(json.dumps(exported)))
        self.assertIs(restored, True)
        self.assertIs(gateway.uncertain_locked, True)
        self.assertEqual(spy.calls, [])
        self.assertEqual(gateway.publishes, 0)
        self.assertIs(gateway.in_flight, False)
        self.assertEqual(list(gateway.recent_commands), [])
        self.assertIsNone(gateway.last_command)
        self.assertNotIn("pending", gateway.export_state())
        self.assertNotIn("TOPSECRET", json.dumps(gateway.export_state()))
        # Même mapping avec uncertain_locked False : rien n'est rejoué.
        gateway2, spy2, snap2, clock2 = _make_gateway()
        exported["uncertain_locked"] = False
        restored2 = gateway2.restore_state(exported)
        self.assertIs(restored2, False)
        self.assertEqual(spy2.calls, [])
        self.assertIs(gateway2.in_flight, False)
        self.assertEqual(list(gateway2.recent_commands), [])
        self.assertIsNone(gateway2.last_command)

    async def test_state_listener_gets_export_dict_not_publisher(self):
        seen = []
        gateway, spy, snap, clock = _make_gateway(listener=seen.append)
        gateway.restore_state({"uncertain_locked": True})
        self.assertEqual(len(seen), 1)
        self.assertIs(seen[0]["uncertain_locked"], True)
        self.assertEqual(spy.calls, [])
        gateway.restore_state({"uncertain_locked": False})
        self.assertEqual(len(seen), 2)
        self.assertIs(seen[1]["uncertain_locked"], False)
        self.assertEqual(spy.calls, [])


class RestoreEnforcementTest(unittest.IsolatedAsyncioTestCase):
    async def test_after_restore_non_stop_refused_stop_explicit_allowed_clears(self):
        gateway, spy, snap, clock = _make_gateway()
        self.assertIs(gateway.restore_state({"uncertain_locked": True}), True)
        self.assertEqual(spy.calls, [])

        for action, role, params in (
            ("boost", ROLE_PARENT, {}),
            ("adjust", ROLE_PARENT, {"value": 21}),
            ("safe", ROLE_ADMIN, {"enabled": True}),
        ):
            with self.subTest(action=action):
                result = await gateway.async_execute(
                    action,
                    role=role,
                    confirmed=True,
                    params=params,
                    snapshot=snap,
                )
                self.assertIs(result.ok, False)
                self.assertEqual(result.reason, "command_uncertain_locked")
                self.assertIs(result.published, False)
                self.assertEqual(spy.calls, [])

        # Stop en incertain : confirmation explicite requise, aucun publish sans elle.
        unconfirmed = await gateway.async_execute(
            "stop", role=ROLE_PARENT, confirmed=False, snapshot=snap
        )
        self.assertIs(unconfirmed.ok, False)
        self.assertEqual(unconfirmed.reason, "confirm_required")
        self.assertEqual(spy.calls, [])

        # Stop explicite confirmé : nouvel id, 1 seul publish.
        spy._on_publish = _auto_confirm_publisher(snap, clock)
        stop = await gateway.async_execute(
            "stop", role=ROLE_PARENT, confirmed=True, snapshot=snap
        )
        self.assertIs(stop.ok, True, stop)
        self.assertIs(stop.confirmed, True)
        self.assertEqual(stop.status, "confirmed")
        self.assertEqual(len(spy.calls), 1)
        self.assertEqual(_payload(stop)["action"], "stop")
        self.assertEqual(_payload(stop)["confirm"], "parent")
        self.assertIs(gateway.uncertain_locked, False)
        self.assertIs(gateway.export_state()["uncertain_locked"], False)
        # L'état exporté après stop confirmé est immédiatement déverrouillé.
        exported = gateway.export_state()
        self.assertIs(exported["uncertain_locked"], False)

    async def test_timeout_then_restore_fresh_gateway_no_replay_then_stop_clears(self):
        gateway, spy, snap, clock = _make_gateway(confirmation_timeout_s=0.0)
        timed_out = await gateway.async_execute(
            "stop", role=ROLE_PARENT, snapshot=snap
        )
        self.assertEqual(timed_out.reason, "uncertain_timeout")
        self.assertIs(timed_out.uncertain, True)
        self.assertIs(gateway.uncertain_locked, True)
        self.assertEqual(len(spy.calls), 1)
        first_id = timed_out.id
        exported = gateway.export_state()
        self.assertIs(exported["uncertain_locked"], True)
        serialized = json.dumps(exported)

        # Redémarrage/reload simulé : gateway neuf, snapshot sain non incertain.
        gateway2, spy2, snap2, clock2 = _make_gateway()
        restored = gateway2.restore_state(json.loads(serialized))
        self.assertIs(restored, True)
        self.assertIs(gateway2.uncertain_locked, True)
        self.assertEqual(spy2.calls, [])
        self.assertEqual(gateway2.publishes, 0)
        self.assertEqual(list(gateway2.recent_commands), [])
        self.assertIsNone(gateway2.last_command)
        self.assertIs(gateway2.in_flight, False)
        self.assertNotIn(first_id, json.dumps(gateway2.export_state()))

        # Non-stop refusé par le verrou restauré, aucun rejeu.
        boost = await gateway2.async_execute(
            "boost",
            role=ROLE_PARENT,
            confirmed=True,
            params={},
            snapshot=snap2,
        )
        self.assertIs(boost.ok, False)
        self.assertEqual(boost.reason, "command_uncertain_locked")
        self.assertEqual(spy2.calls, [])

        # Stop explicite avec nouvel id : 1 publish, pas un rejeu de l'ancien id.
        spy2._on_publish = _auto_confirm_publisher(snap2, clock2)
        stop = await gateway2.async_execute(
            "stop", role=ROLE_PARENT, confirmed=True, snapshot=snap2
        )
        self.assertIs(stop.ok, True, stop)
        self.assertNotEqual(stop.id, first_id)
        self.assertEqual(len(spy2.calls), 1)
        self.assertNotEqual(_payload(stop)["id"], first_id)
        self.assertEqual(_payload(stop)["action"], "stop")
        self.assertIs(gateway2.uncertain_locked, False)
        self.assertIs(gateway2.export_state()["uncertain_locked"], False)


if __name__ == "__main__":
    unittest.main()
