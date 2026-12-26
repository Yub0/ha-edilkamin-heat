"""Tests purs M3 de commands.py : IDs, builders bornés, mode manuel, confirmations."""
from __future__ import annotations

import ast
import json
import math
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

commands = load_pure("commands")
gates = load_pure("gates")

ROLES = {
    "ROLE_ADMIN": "admin",
    "ROLE_PARENT": "parent",
    "ROLE_SYSTEM": "system",
    "ROLE_ANONYMOUS": "anonymous",
}
NOW = datetime(2026, 12, 26, 14, 30, 5, tzinfo=timezone.utc)
SENT_EPOCH = NOW.timestamp()


def _cid(seq=1):
    return commands.make_command_id(NOW, seq)


def _make_snapshot(**overrides):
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


def _command(cid, action="boost", **extra):
    command = {"id": cid, "action": action, "suffix": "override/set"}
    command.update(extra)
    return command


def _outcome(command, snapshot, sent_epoch=SENT_EPOCH, **kwargs):
    return commands.confirmation_outcome(command, snapshot, sent_epoch, **kwargs)


class RolesAndIdsTest(unittest.TestCase):
    def test_role_constants(self):
        for attr, value in ROLES.items():
            with self.subTest(attr=attr):
                self.assertTrue(hasattr(commands, attr), attr)
                self.assertEqual(getattr(commands, attr), value)

    def test_make_command_id_format_utc_and_valid_length_chars(self):
        cid = commands.make_command_id(NOW, 1)
        self.assertEqual(cid, "ord-20261226T143005-001")
        self.assertTrue(commands.is_valid_command_id(cid))
        self.assertLessEqual(len(cid.encode("utf-8")), 32)
        self.assertRegex(cid, r"^ord-\d{8}T\d{6}-\d{3}$")
        self.assertRegex(cid, r"^[A-Za-z0-9._:-]+$")

    def test_command_id_unique_per_attempt(self):
        ids = {commands.make_command_id(NOW, seq) for seq in range(1, 30)}
        self.assertEqual(len(ids), 29)
        self.assertNotEqual(
            commands.make_command_id(NOW, 1),
            commands.make_command_id(NOW, 2),
        )
        later = datetime(2026, 12, 26, 14, 30, 6, tzinfo=timezone.utc)
        self.assertNotEqual(
            commands.make_command_id(NOW, 1),
            commands.make_command_id(later, 1),
        )

    def test_is_valid_command_id_rejects_invalid_forms(self):
        invalid = [
            "",
            "ord-20261226T143005-001 extra",
            "ord-20261226T143005-001\n",
            "ord-20261226T143005-001\t",
            "ord-20261226T143005-001\x00",
            "bad/id",
            "x" * 40,
            None,
            123,
        ]
        for value in invalid:
            with self.subTest(value=repr(value)):
                self.assertIs(commands.is_valid_command_id(value), False)


class SetpointValidationTest(unittest.TestCase):
    def test_accepts_17_to_23_step_tenth(self):
        cases = {
            17: 170,
            17.0: 170,
            17.1: 171,
            20: 200,
            20.0: 200,
            21.3: 213,
            22.5: 225,
            23: 230,
            23.0: 230,
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(commands.validate_setpoint_c(value), expected)

    def test_rejects_out_of_bounds_bad_step_and_bad_types(self):
        invalid = [
            16.9,
            16.99,
            23.1,
            0,
            -20,
            17.05,
            20.25,
            float("nan"),
            float("inf"),
            float("-inf"),
            True,
            False,
            "21",
            "20.0",
            None,
            [20],
            {"value": 20},
        ]
        for value in invalid:
            with self.subTest(value=repr(value)):
                self.assertIsNone(commands.validate_setpoint_c(value))


class OverrideBuilderTest(unittest.TestCase):
    def _build(self, action, cid=None, **kwargs):
        cid = cid or _cid()
        payload = commands.build_override_payload(action, cid, **kwargs)
        self.assertIsInstance(payload, str)
        parsed = json.loads(payload)
        self.assertEqual(parsed["v"], 1)
        self.assertEqual(parsed["id"], cid)
        self.assertTrue(commands.is_valid_command_id(parsed["id"]))
        self.assertEqual(parsed["action"], action)
        # JSON compact et ordre stable.
        self.assertEqual(payload, json.dumps(parsed, separators=(",", ":")))
        self.assertEqual(
            payload, commands.build_override_payload(action, cid, **kwargs)
        )
        self.assertLessEqual(len(payload.encode("utf-8")), 256)
        return parsed, payload

    def test_contract_actions_build_canonical_payloads(self):
        for action in (
            "stop",
            "boost",
            "boost_confirm",
            "cancel_boost",
            "auto",
            "on",
            "adjust_up",
            "adjust_down",
            "adjust_clear",
            "profile_confort",
            "profile_eco",
        ):
            with self.subTest(action=action):
                parsed, _ = self._build(action)
                self.assertNotIn("confirm", parsed)
                self.assertNotIn("value_dc", parsed)
                self.assertNotIn("value", parsed)

    def test_adjust_set_requires_bounded_value_dc(self):
        parsed, _ = self._build("adjust_set", value_dc=210)
        self.assertEqual(parsed["value_dc"], 210)
        parsed_min, _ = self._build("adjust_set", value_dc=170)
        self.assertEqual(parsed_min["value_dc"], 170)
        parsed_max, _ = self._build("adjust_set", value_dc=230)
        self.assertEqual(parsed_max["value_dc"], 230)
        for bad in (169, 231, 0, -210, True, False, "210", 210.5, float("nan"), None):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises((ValueError, TypeError)):
                    commands.build_override_payload(
                        "adjust_set", _cid(), value_dc=bad
                    )

    def test_confirm_only_admin_or_parent_and_tied_to_id(self):
        for confirm in ("admin", "parent"):
            with self.subTest(confirm=confirm):
                cid = _cid()
                parsed, _ = self._build("boost", cid=cid, confirm=confirm)
                self.assertEqual(parsed["confirm"], confirm)
                self.assertEqual(parsed["id"], cid)
        for bad in (True, False, "system", "root", "ADMIN", "", 1, ["admin"]):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises((ValueError, TypeError)):
                    commands.build_override_payload("boost", _cid(), confirm=bad)

    def test_confirm_omitted_by_default(self):
        parsed, _ = self._build("stop")
        self.assertNotIn("confirm", parsed)
        parsed, _ = self._build("boost_confirm")
        self.assertNotIn("confirm", parsed)

    def test_safe_uses_strict_bool_value(self):
        for value in (True, False):
            with self.subTest(value=value):
                parsed, _ = self._build("safe", value_bool=value)
                self.assertIs(parsed["value"], value)
        for bad in ("true", 1, 0, None, [], {}):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises((ValueError, TypeError)):
                    commands.build_override_payload("safe", _cid(), value_bool=bad)
        with self.assertRaises((ValueError, TypeError)):
            commands.build_override_payload("safe", _cid())

    def test_extension_actions_payloads_if_built(self):
        parsed, _ = self._build("manual", value_dc=210, confirm="parent")
        self.assertEqual(parsed["action"], "manual")
        self.assertEqual(parsed["value_dc"], 210)
        self.assertEqual(parsed["confirm"], "parent")
        for bad in (169, 231, True, "210", None):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises((ValueError, TypeError)):
                    commands.build_override_payload("manual", _cid(), value_dc=bad)
        for action in ("program_on", "program_off"):
            with self.subTest(action=action):
                parsed, _ = self._build(action, confirm="parent")
                self.assertEqual(parsed["action"], action)
                self.assertEqual(parsed["confirm"], "parent")
        parsed, _ = self._build("reset_alarm", confirm="admin")
        self.assertEqual(parsed["action"], "reset_alarm")
        self.assertEqual(parsed["confirm"], "admin")

    def test_invalid_action_and_id_rejected(self):
        for action in ("", "bogus", "turn_on", "adjust", "reset", None, 1):
            with self.subTest(action=repr(action)):
                with self.assertRaises((ValueError, TypeError)):
                    commands.build_override_payload(action, _cid())
        for cid in ("", "bad id", "id\n", "x" * 40, None):
            with self.subTest(cid=repr(cid)):
                with self.assertRaises((ValueError, TypeError)):
                    commands.build_override_payload("stop", cid)


class AuthorityBuilderTest(unittest.TestCase):
    def test_shadow_and_esp_payloads(self):
        for mode in ("shadow", "esp"):
            with self.subTest(mode=mode):
                cid = _cid()
                payload = commands.build_authority_payload(mode, cid)
                parsed = json.loads(payload)
                self.assertEqual(parsed, {
                    "v": 1,
                    "id": cid,
                    "mode": mode,
                    "auto_ignite": False,
                })
                self.assertIs(parsed["auto_ignite"], False)
                self.assertEqual(payload, json.dumps(parsed, separators=(",", ":")))
                self.assertLessEqual(len(payload.encode("utf-8")), 96)
                self.assertEqual(
                    payload, commands.build_authority_payload(mode, cid)
                )

    def test_ha_and_unknown_modes_refused(self):
        for mode in ("ha", "owner", "", None, "ESP"):
            with self.subTest(mode=repr(mode)):
                with self.assertRaises((ValueError, TypeError)):
                    commands.build_authority_payload(mode, _cid())

    def test_auto_ignite_true_always_refused(self):
        for value in (True, "true", 1):
            with self.subTest(value=repr(value)):
                with self.assertRaises((ValueError, TypeError)):
                    commands.build_authority_payload("esp", _cid(), auto_ignite=value)

    def test_invalid_id_refused(self):
        for cid in ("", "bad id", "x" * 40, None):
            with self.subTest(cid=repr(cid)):
                with self.assertRaises((ValueError, TypeError)):
                    commands.build_authority_payload("esp", cid)


class TimeBuilderTest(unittest.TestCase):
    def test_valid_epoch_payload_admin_true_bounded(self):
        for epoch in (1600000000, 1767000000, 4102444800):
            with self.subTest(epoch=epoch):
                payload = commands.build_time_payload(epoch)
                parsed = json.loads(payload)
                self.assertEqual(parsed, {"epoch": epoch, "admin": True})
                self.assertIs(parsed["admin"], True)
                self.assertEqual(payload, json.dumps(parsed, separators=(",", ":")))
                self.assertLessEqual(len(payload.encode("utf-8")), 64)

    def test_invalid_epoch_and_admin_refused(self):
        for epoch in (
            1599999999,
            4102444801,
            0,
            -1,
            True,
            False,
            "1767000000",
            1767000000.5,
            float("nan"),
            None,
        ):
            with self.subTest(epoch=repr(epoch)):
                with self.assertRaises((ValueError, TypeError)):
                    commands.build_time_payload(epoch)
        with self.assertRaises((ValueError, TypeError)):
            commands.build_time_payload(1767000000, admin=False)


class RequiresConfirmationTest(unittest.TestCase):
    def test_always_confirm_actions(self):
        healthy = _make_snapshot()
        for action in (
            "turn_on",
            "set_manual",
            "return_to_program",
            "enable_program",
            "disable_program",
            "safe",
            "reset_alarm",
            "set_authority",
            "sync_time",
            "set_auto_ignite",
            "publish_schedule",
        ):
            with self.subTest(action=action):
                self.assertTrue(commands.requires_confirmation(action, healthy))

    def test_never_confirm_actions_in_healthy_state(self):
        healthy = _make_snapshot()
        for action in (
            "cancel_boost",
            "adjust",
            "set_profile",
            "resume",
            "stop",
        ):
            with self.subTest(action=action):
                self.assertFalse(commands.requires_confirmation(action, healthy))

    def test_stop_requires_confirm_only_when_uncertain(self):
        self.assertFalse(
            commands.requires_confirmation("stop", _make_snapshot(uncertain=False))
        )
        self.assertTrue(
            commands.requires_confirmation("stop", _make_snapshot(uncertain=True))
        )

    def test_boost_confirm_only_when_not_already_heating(self):
        heating = _make_snapshot(
            heating_state="heating",
            override_mode="boost",
            override={"mode": "boost"},
            override_state={"mode": "boost"},
            uncertain=False,
        )
        self.assertFalse(commands.requires_confirmation("boost", heating))
        for heating_state in ("off", "stopped", "disabled"):
            cold = _make_snapshot(
                heating_state=heating_state,
                override_mode="stop",
                override={"mode": "stop"},
                override_state={"mode": "stop"},
                uncertain=False,
            )
            with self.subTest(heating_state=heating_state):
                self.assertTrue(commands.requires_confirmation("boost", cold))

    def test_resume_requires_confirm_in_uncertain(self):
        self.assertTrue(
            commands.requires_confirmation(
                "resume", _make_snapshot(uncertain=True)
            )
        )
        self.assertFalse(
            commands.requires_confirmation(
                "resume", _make_snapshot(uncertain=False)
            )
        )


class ManualStateTest(unittest.TestCase):
    def _snapshot(self, mode, target=21.0):
        override = {"v": 1, "mode": mode, "target_temp": target, "last_id": _cid()}
        return _make_snapshot(
            override=override,
            override_state=override,
            override_mode=mode,
        )

    def test_manual_and_manual_on_active(self):
        for mode in ("manual", "manual_on"):
            with self.subTest(mode=mode):
                state = commands.manual_state(self._snapshot(mode, 21.5))
                self.assertIsInstance(state, dict)
                self.assertIs(state["active"], True)
                self.assertEqual(state["mode"], mode)
                self.assertEqual(float(state["setpoint_c"]), 21.5)

    def test_non_manual_modes_inactive(self):
        for mode in ("auto", "boost", "stop", "adjust", "safe"):
            with self.subTest(mode=mode):
                state = commands.manual_state(self._snapshot(mode))
                self.assertIs(state["active"], False)
                self.assertIn("setpoint_c", state)
                self.assertIn("mode", state)
        state = commands.manual_state(_make_snapshot())
        self.assertIs(state["active"], False)


class ConfirmationOutcomeTest(unittest.TestCase):
    def _snap(self, result=None, **overrides):
        snapshot = _make_snapshot(command_result=result or {})
        snapshot.update(overrides)
        return snapshot

    def _result(self, cid, status="confirmed", at="2026-12-26T14:30:10Z"):
        return {"v": 1, "id": cid, "status": status, "at": at}

    def test_pending_when_no_result_or_wrong_id(self):
        cid = _cid()
        for result in (
            {},
            self._result(_cid(99)),
            {"v": 1, "status": "confirmed", "at": "2026-12-26T14:30:10Z"},
        ):
            with self.subTest(result=result):
                state, reason = _outcome(_command(cid), self._snap(result))
                self.assertEqual(state, "pending")
                self.assertTrue(isinstance(reason, str) and reason)

    def test_confirmed_success_statuses(self):
        cid = _cid()
        for status in ("confirmed", "accepted", "already_in_state", "applied", "ok"):
            with self.subTest(status=status):
                state, reason = _outcome(
                    _command(cid), self._snap(self._result(cid, status=status))
                )
                self.assertEqual((state, reason), ("confirmed", status))

    def test_requires_fresh_snapshot(self):
        cid = _cid()
        for overrides in ({"fresh": False}, {"fresh": False, "stale": True}):
            with self.subTest(overrides=overrides):
                state, _ = _outcome(
                    _command(cid),
                    self._snap(self._result(cid), **overrides),
                )
                self.assertNotEqual(state, "confirmed")
                self.assertEqual(state, "pending")

    def test_requires_at_present_and_not_earlier_than_sent_skew(self):
        cid = _cid()
        for at in (None, "", "2026-12-26T14:29:50Z", "2026-12-26T14:30:00"):
            with self.subTest(at=repr(at)):
                result = self._result(cid)
                if at is None:
                    result.pop("at")
                else:
                    result["at"] = at
                state, _ = _outcome(_command(cid), self._snap(result))
                self.assertEqual(state, "pending")
        # Dans la tolérance skew (5 s) : accepté (sent 14:30:05 -> 14:30:00).
        state, _ = _outcome(
            _command(cid),
            self._snap(self._result(cid, at="2026-12-26T14:30:00Z")),
            sent_epoch=SENT_EPOCH,
        )
        self.assertEqual(state, "confirmed")
        # Hors tolérance : refusé (sent - 6 s).
        state, _ = _outcome(
            _command(cid),
            self._snap(self._result(cid, at="2026-12-26T14:29:59Z")),
            sent_epoch=SENT_EPOCH,
        )
        self.assertEqual(state, "pending")

    def test_rejected_ignored_failed_never_success(self):
        cid = _cid()
        for status in (
            "rejected:confirm_required",
            "rejected:authority",
            "rejected:override_syntax",
            "ignored:alarm",
            "ignored:stale",
            "ignored:late",
            "failed:queue_full",
            "failed:expired",
        ):
            with self.subTest(status=status):
                state, reason = _outcome(
                    _command(cid),
                    self._snap(self._result(cid, status=status)),
                )
                self.assertEqual(state, "rejected")
                self.assertNotEqual(state, "confirmed")
                self.assertEqual(reason, status)

    def test_uncertain_status_is_uncertain(self):
        cid = _cid()
        state, reason = _outcome(
            _command(cid),
            self._snap(self._result(cid, status="uncertain")),
        )
        self.assertEqual(state, "uncertain")
        self.assertEqual(reason, "uncertain")

    def test_rejection_wins_even_with_fresh_at_and_no_success(self):
        cid = _cid()
        result = self._result(cid, status="rejected:confirm_required")
        for fresh in (True, False):
            with self.subTest(fresh=fresh):
                state, _ = _outcome(
                    _command(cid), self._snap(result, fresh=fresh)
                )
                self.assertEqual(state, "rejected")

    def test_override_state_last_id_can_confirm_override_action(self):
        cid = _cid()
        override = {
            "v": 1,
            "mode": "boost",
            "last_id": cid,
            "status": "applied",
            "at": "2026-12-26T14:30:08Z",
        }
        snapshot = self._snap(
            {},
            override=override,
            override_state=override,
            override_mode="boost",
            heating_state="heating",
        )
        state, _ = _outcome(_command(cid, action="boost"), snapshot)
        self.assertEqual(state, "confirmed")
        # Mauvais id => pas de confirmation.
        other = dict(override, last_id=_cid(99))
        snapshot_other = self._snap(
            {}, override=other, override_state=other, override_mode="boost"
        )
        state, _ = _outcome(_command(cid, action="boost"), snapshot_other)
        self.assertEqual(state, "pending")
        # Stale => pas de confirmation.
        state, _ = _outcome(
            _command(cid, action="boost"),
            dict(snapshot, fresh=False, stale=True),
        )
        self.assertEqual(state, "pending")

    def test_authority_state_confirms_set_authority(self):
        cid = _cid()
        authority = {
            "v": 1,
            "mode": "esp",
            "auto_ignite": False,
            "at": "2026-12-26T14:30:08Z",
        }
        snapshot = self._snap({}, authority_state=authority, authority_mode="esp")
        state, _ = _outcome(
            _command(cid, action="set_authority", suffix="authority/set", target_mode="esp"),
            snapshot,
        )
        self.assertEqual(state, "confirmed")
        # Cible différente => pas confirmé.
        snapshot_shadow = self._snap(
            {},
            authority_state={"v": 1, "mode": "shadow", "at": "2026-12-26T14:30:08Z"},
            authority_mode="shadow",
        )
        state, _ = _outcome(
            _command(cid, action="set_authority", suffix="authority/set", target_mode="esp"),
            snapshot_shadow,
        )
        self.assertNotEqual(state, "confirmed")


class PureNoHomeAssistantTest(unittest.TestCase):
    def test_commands_module_pure_and_no_ha_import(self):
        path = PACKAGE_DIR / "commands.py"
        self.assertTrue(path.is_file(), "commands.py manquant")
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotEqual(node.module.split(".")[0], "homeassistant")


if __name__ == "__main__":
    unittest.main()
