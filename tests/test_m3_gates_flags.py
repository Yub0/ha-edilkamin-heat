"""Tests purs M3 de gates.py et flags.py : verrous par défaut, gates explicites.

Sans Home Assistant, exécutables ``PYTHONPATH=. python3 -m unittest discover -s tests``.
"""
from __future__ import annotations

import ast
import dataclasses
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

gates_mod = load_pure("gates")
flags_mod = load_pure("flags")

GateStatus = gates_mod.GateStatus
CapabilityFlags = flags_mod.CapabilityFlags

GATE_FIELDS = {
    "l0_go",
    "p0_firmware_closed",
    "g_s1",
    "g_s2",
    "g_s3a",
    "g_s3",
    "u1_resolved",
    "manual_contract_validated",
    "program_toggle_contract_validated",
    "reset_alarm_contract_validated",
    "m4_planning_validated",
}
M3_REQUIRED = ("l0_go", "p0_firmware_closed", "g_s1", "g_s2")
EXTENSION_GATES = (
    "manual_contract_validated",
    "program_toggle_contract_validated",
    "reset_alarm_contract_validated",
)


class GateStatusDefaultsTest(unittest.TestCase):
    def test_gate_status_is_frozen_dataclass_with_all_defaults_false(self):
        self.assertTrue(dataclasses.is_dataclass(GateStatus))
        instance = GateStatus()
        self.assertEqual(set(dataclasses.asdict(instance)), GATE_FIELDS)
        for name in GATE_FIELDS:
            with self.subTest(field=name):
                self.assertIs(getattr(instance, name), False)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            instance.l0_go = True  # type: ignore[misc]

    def test_locked_gates_all_false_and_not_ready(self):
        locked = gates_mod.locked_gates()
        self.assertIsInstance(locked, GateStatus)
        for name in GATE_FIELDS:
            with self.subTest(field=name):
                self.assertIs(getattr(locked, name), False)
        self.assertFalse(locked.m3_actions_ready())
        self.assertFalse(locked.auto_ignite_gates_ready())

    def test_to_dict_and_lock_reasons(self):
        locked = gates_mod.locked_gates()
        data = locked.to_dict()
        self.assertEqual(set(data), GATE_FIELDS)
        for value in data.values():
            self.assertIs(value, False)
        reasons = locked.lock_reasons()
        self.assertIsInstance(reasons, list)
        self.assertGreaterEqual(len(reasons), 4)
        self.assertTrue(all(isinstance(item, str) and item for item in reasons))
        # to_dict est une copie.
        data["l0_go"] = True
        self.assertIs(locked.l0_go, False)


class M3ActionsReadyTest(unittest.TestCase):
    def test_requires_all_four_gates(self):
        self.assertFalse(gates_mod.locked_gates().m3_actions_ready())
        full = gates_mod.m3_unlocked_gates()
        self.assertTrue(full.m3_actions_ready())
        for missing in M3_REQUIRED:
            values = {name: True for name in GATE_FIELDS}
            values[missing] = False
            with self.subTest(missing=missing):
                self.assertFalse(GateStatus(**values).m3_actions_ready())
        for only in M3_REQUIRED[:-1]:
            values = {name: False for name in GATE_FIELDS}
            values[only] = True
            with self.subTest(only=only):
                self.assertFalse(GateStatus(**values).m3_actions_ready())

    def test_extension_gates_alone_never_unlock_m3_actions(self):
        for name in EXTENSION_GATES + ("m4_planning_validated", "g_s3a", "g_s3"):
            values = {field: False for field in GATE_FIELDS}
            values[name] = True
            with self.subTest(gate=name):
                self.assertFalse(GateStatus(**values).m3_actions_ready())

    def test_m3_unlocked_gates_helper_defaults(self):
        unlocked = gates_mod.m3_unlocked_gates()
        for name in M3_REQUIRED:
            with self.subTest(field=name):
                self.assertIs(getattr(unlocked, name), True)
        for name in EXTENSION_GATES + ("m4_planning_validated",):
            with self.subTest(extension=name):
                self.assertIs(getattr(unlocked, name), False)
        override = gates_mod.m3_unlocked_gates(manual_contract_validated=True)
        self.assertIs(override.manual_contract_validated, True)
        self.assertTrue(override.m3_actions_ready())
        self.assertIs(gates_mod.m3_unlocked_gates().manual_contract_validated, False)


class AutoIgniteGatesNeverReadyTest(unittest.TestCase):
    def test_auto_ignite_gates_always_false(self):
        self.assertFalse(gates_mod.locked_gates().auto_ignite_gates_ready())
        self.assertFalse(gates_mod.m3_unlocked_gates().auto_ignite_gates_ready())
        m4 = gates_mod.m4_unlocked_gates()
        self.assertFalse(m4.auto_ignite_gates_ready())
        # Without the explicit U1 resolved gate, even all other gates open
        # never unlock auto_ignite (default/live stay locked).
        all_but_u1 = GateStatus(
            **{
                name: (False if name == "u1_resolved" else True)
                for name in GATE_FIELDS
            }
        )
        self.assertFalse(all_but_u1.auto_ignite_gates_ready())
        # Only the test-only M5 helper opens the M5 gate.
        self.assertTrue(gates_mod.m5_unlocked_gates().auto_ignite_gates_ready())


class GateStatusFromMappingTest(unittest.TestCase):
    def test_accepts_strict_bools_only(self):
        mapped = gates_mod.gate_status_from_mapping(
            {"l0_go": True, "p0_firmware_closed": True, "g_s1": True, "g_s2": True}
        )
        self.assertIsInstance(mapped, GateStatus)
        self.assertTrue(mapped.m3_actions_ready())
        for bad in ("true", "false", 1, 0, None, [True], {"x": True}):
            with self.subTest(bad=bad):
                status = gates_mod.gate_status_from_mapping(
                    {
                        "l0_go": bad,
                        "p0_firmware_closed": True,
                        "g_s1": True,
                        "g_s2": True,
                    }
                )
                self.assertIs(status.l0_go, False)
                self.assertFalse(status.m3_actions_ready())

    def test_non_mapping_yields_locked_gates(self):
        for bad in (None, ["l0_go"], "l0_go"):
            with self.subTest(bad=repr(bad)):
                status = gates_mod.gate_status_from_mapping(bad)  # type: ignore[arg-type]
                self.assertIsInstance(status, GateStatus)
                for name in GATE_FIELDS:
                    self.assertIs(getattr(status, name), False)


class FlagsRetrocompatWithoutGatesTest(unittest.TestCase):
    def test_validate_flags_without_gates_is_m1_m2_contract(self):
        self.assertEqual(
            flags_mod.validate_flags({"parent_actions": True}),
            "capability_locked_until_m3:parent_actions",
        )
        self.assertEqual(
            flags_mod.validate_flags({"safe_reset_admin": True}),
            "capability_locked_until_m3:safe_reset_admin",
        )
        self.assertEqual(
            flags_mod.validate_flags({"admin_planning": True}),
            "capability_locked_until_m3:admin_planning",
        )
        self.assertEqual(
            flags_mod.validate_flags({"observe": False}), "observe_locked"
        )
        self.assertEqual(
            flags_mod.validate_flags({"deadman": True}),
            "capability_deferred_deadman",
        )
        self.assertEqual(
            flags_mod.validate_flags({"auto_ignite": True}), "auto_ignite_locked"
        )
        self.assertEqual(
            flags_mod.validate_flags({"parent_actions": True}, gates=gates_mod.locked_gates()),
            "capability_locked_until_m3:parent_actions",
        )

    def test_validate_flags_with_incomplete_gates_stays_locked(self):
        partial = GateStatus(l0_go=True, p0_firmware_closed=True, g_s1=True, g_s2=False)
        for mapping, token in (
            ({"parent_actions": True}, "capability_locked_until_m3:parent_actions"),
            ({"safe_reset_admin": True}, "capability_locked_until_m3:safe_reset_admin"),
            ({"observe": False}, "observe_locked"),
            ({"admin_planning": True}, "capability_locked_until_m3:admin_planning"),
        ):
            with self.subTest(mapping=mapping):
                self.assertEqual(flags_mod.validate_flags(mapping, gates=partial), token)

    def test_from_options_without_gates_clamps_everything(self):
        forged = {
            "observe": False,
            "alerts": True,
            "parent_actions": True,
            "safe_reset_admin": True,
            "admin_planning": True,
            "deadman": True,
            "auto_ignite": True,
        }
        for gates in (None, gates_mod.locked_gates()):
            with self.subTest(gates=gates):
                parsed = flags_mod.from_options(forged, gates=gates)
                self.assertIsInstance(parsed, CapabilityFlags)
                self.assertIs(parsed.observe, True)
                self.assertIs(parsed.alerts, True)
                self.assertIs(parsed.parent_actions, False)
                self.assertIs(parsed.safe_reset_admin, False)
                self.assertIs(parsed.admin_planning, False)
                self.assertIs(parsed.deadman, False)
                self.assertIs(parsed.auto_ignite, False)


class FlagsWithM3GatesTest(unittest.TestCase):
    def setUp(self):
        self.gates = gates_mod.m3_unlocked_gates()

    def test_accepts_parent_actions_safe_reset_admin_observe_false(self):
        self.assertIsNone(
            flags_mod.validate_flags(
                {"parent_actions": True, "safe_reset_admin": True, "observe": False},
                gates=self.gates,
            )
        )
        self.assertIsNone(flags_mod.validate_flags({"parent_actions": True}, gates=self.gates))
        self.assertIsNone(flags_mod.validate_flags({"safe_reset_admin": True}, gates=self.gates))
        self.assertIsNone(flags_mod.validate_flags({"observe": False}, gates=self.gates))

    def test_admin_planning_still_refused_until_m4(self):
        self.assertEqual(
            flags_mod.validate_flags({"admin_planning": True}, gates=self.gates),
            "capability_locked_until_m4:admin_planning",
        )

    def test_deadman_and_auto_ignite_still_refused(self):
        self.assertEqual(
            flags_mod.validate_flags({"deadman": True}, gates=self.gates),
            "capability_deferred_deadman",
        )
        self.assertEqual(
            flags_mod.validate_flags({"auto_ignite": True}, gates=self.gates),
            "auto_ignite_locked",
        )
        self.assertEqual(
            flags_mod.validate_flags(
                {"auto_ignite": True, "parent_actions": True}, gates=self.gates
            ),
            "auto_ignite_locked",
        )

    def test_from_options_reflects_only_authorized_flags(self):
        parsed = flags_mod.from_options(
            {
                "observe": False,
                "alerts": True,
                "parent_actions": True,
                "safe_reset_admin": True,
                "admin_planning": True,
                "deadman": True,
                "auto_ignite": True,
            },
            gates=self.gates,
        )
        self.assertIs(parsed.observe, False)
        self.assertIs(parsed.alerts, True)
        self.assertIs(parsed.parent_actions, True)
        self.assertIs(parsed.safe_reset_admin, True)
        self.assertIs(parsed.admin_planning, False)
        self.assertIs(parsed.deadman, False)
        self.assertIs(parsed.auto_ignite, False)

    def test_from_options_defaults_stay_safe_with_gates(self):
        parsed = flags_mod.from_options({}, gates=self.gates)
        self.assertIs(parsed.observe, True)
        self.assertIs(parsed.parent_actions, False)
        self.assertIs(parsed.safe_reset_admin, False)
        self.assertIs(parsed.admin_planning, False)
        self.assertIs(parsed.deadman, False)
        self.assertIs(parsed.auto_ignite, False)

    def test_from_options_strict_bool_only_with_gates(self):
        parsed = flags_mod.from_options(
            {
                "alerts": "true",
                "parent_actions": 1,
                "safe_reset_admin": "true",
                "deadman": "true",
                "auto_ignite": 1,
                "admin_planning": 1,
            },
            gates=self.gates,
        )
        self.assertIs(parsed.observe, True)
        self.assertIs(parsed.alerts, False)
        self.assertIs(parsed.parent_actions, False)
        self.assertIs(parsed.safe_reset_admin, False)
        self.assertIs(parsed.admin_planning, False)
        self.assertIs(parsed.deadman, False)
        self.assertIs(parsed.auto_ignite, False)
        # Types non booléens refusés par validate_flags (jamais acceptés en écriture).
        self.assertEqual(
            flags_mod.validate_flags({"observe": "false"}, gates=self.gates),
            "invalid_type:observe",
        )

    def test_validate_flags_with_gates_still_rejects_unknown_and_bad_types(self):
        self.assertEqual(
            flags_mod.validate_flags({"unknown": True}, gates=self.gates),
            "unknown_flag:unknown",
        )
        self.assertEqual(
            flags_mod.validate_flags({"observe": 0}, gates=self.gates),
            "invalid_type:observe",
        )
        self.assertEqual(
            flags_mod.validate_flags({"parent_actions": "yes"}, gates=self.gates),
            "invalid_type:parent_actions",
        )


class PureNoHomeAssistantTest(unittest.TestCase):
    def test_gates_and_flags_modules_have_no_homeassistant_import(self):
        for name in ("gates.py", "flags.py"):
            path = PACKAGE_DIR / name
            with self.subTest(module=name):
                self.assertTrue(path.is_file(), f"{name} manquant")
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        self.assertNotEqual(node.module.split(".")[0], "homeassistant")

    def test_gates_module_loads_pure(self):
        self.assertIs(load_pure("gates"), gates_mod)
        self.assertIs(load_pure("flags"), flags_mod)


if __name__ == "__main__":
    unittest.main()
