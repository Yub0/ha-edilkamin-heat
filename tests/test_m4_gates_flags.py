"""Tests purs M4 de gates.py et flags.py : verrou M4, admin_planning gaté, non-régression M3."""
from __future__ import annotations

import dataclasses
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import load_pure  # noqa: E402

gates_mod = load_pure("gates")
flags_mod = load_pure("flags")

GateStatus = gates_mod.GateStatus
CapabilityFlags = flags_mod.CapabilityFlags
M3_REQUIRED = ("l0_go", "p0_firmware_closed", "g_s1", "g_s2")
GATE_FIELDS = (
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
)


class M4PlanningGatesTest(unittest.TestCase):
    def _all_true(self, **overrides):
        values = {name: True for name in GATE_FIELDS}
        values.update(overrides)
        return GateStatus(**values)

    def test_locked_gates_all_false_and_m4_not_ready(self):
        locked = gates_mod.locked_gates()
        self.assertIsInstance(locked, GateStatus)
        for name in GATE_FIELDS:
            with self.subTest(field=name):
                self.assertIs(getattr(locked, name), False)
        self.assertFalse(locked.m3_actions_ready())
        self.assertFalse(locked.m4_planning_ready())
        self.assertFalse(locked.auto_ignite_gates_ready())

    def test_m4_planning_ready_requires_m3_and_m4_planning_validated(self):
        self.assertTrue(gates_mod.m4_unlocked_gates().m4_planning_ready())
        self.assertTrue(gates_mod.m4_unlocked_gates().m3_actions_ready())
        # M3 seul (m4_planning_validated faux) => pas prêt M4.
        m3_only = gates_mod.m3_unlocked_gates()
        self.assertTrue(m3_only.m3_actions_ready())
        self.assertFalse(m3_only.m4_planning_ready())
        self.assertFalse(gates_mod.m4_unlocked_gates(m4_planning_validated=False).m4_planning_ready())
        # M4 seul sans M3 => jamais prêt.
        m4_only = GateStatus(m4_planning_validated=True)
        self.assertFalse(m4_only.m4_planning_ready())
        # Chaque gate M3 manquant casse m4_planning_ready même avec m4 true.
        for missing in M3_REQUIRED:
            with self.subTest(missing=missing):
                self.assertFalse(
                    self._all_true(**{missing: False}).m4_planning_ready()
                )
        self.assertTrue(self._all_true().m4_planning_ready())
        # Un gate d'extension seul ne suffit pas.
        for name in (
            "g_s3a",
            "g_s3",
            "manual_contract_validated",
            "program_toggle_contract_validated",
            "reset_alarm_contract_validated",
        ):
            with self.subTest(extension=name):
                values = {field: False for field in GATE_FIELDS}
                values[name] = True
                values["m4_planning_validated"] = True
                self.assertFalse(GateStatus(**values).m4_planning_ready())

    def test_m4_unlocked_gates_helper_is_test_only_strict(self):
        unlocked = gates_mod.m4_unlocked_gates()
        for name in M3_REQUIRED:
            with self.subTest(field=name):
                self.assertIs(getattr(unlocked, name), True)
        self.assertIs(unlocked.m4_planning_validated, True)
        for extension in (
            "g_s3a",
            "g_s3",
            "u1_resolved",
            "manual_contract_validated",
            "program_toggle_contract_validated",
            "reset_alarm_contract_validated",
        ):
            with self.subTest(extension=extension):
                self.assertIs(getattr(unlocked, extension), False)
        override = gates_mod.m4_unlocked_gates(manual_contract_validated=True)
        self.assertIs(override.manual_contract_validated, True)
        self.assertIs(override.m4_planning_validated, True)
        # Les overrides restent stricts (nom connu, booléen strict).
        with self.assertRaises(ValueError):
            gates_mod.m4_unlocked_gates(unknown_gate=True)
        with self.assertRaises(ValueError):
            gates_mod.m4_unlocked_gates(m4_planning_validated=1)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            gates_mod.m4_unlocked_gates(m4_planning_validated="true")  # type: ignore[arg-type]
        # Helper n'altère pas locked_gates().
        self.assertFalse(gates_mod.locked_gates().m4_planning_ready())

    def test_auto_ignite_gates_never_ready_even_m4_unlocked(self):
        self.assertFalse(gates_mod.m4_unlocked_gates().auto_ignite_gates_ready())
        # M4 gates plus G-S3a/G-S3 but U1 unresolved stays locked.
        self.assertFalse(
            self._all_true(u1_resolved=False).auto_ignite_gates_ready()
        )
        self.assertFalse(gates_mod.auto_ignite_gates_ready())
        # Only the test-only M5 helper opens M5, never m4_unlocked_gates.
        self.assertTrue(gates_mod.m5_unlocked_gates().auto_ignite_gates_ready())
        self.assertFalse(gates_mod.m5_unlocked_gates(u1_resolved=False).auto_ignite_gates_ready())

    def test_gate_status_from_mapping_strict_includes_m4(self):
        mapped = gates_mod.gate_status_from_mapping(
            {
                "l0_go": True,
                "p0_firmware_closed": True,
                "g_s1": True,
                "g_s2": True,
                "m4_planning_validated": True,
            }
        )
        self.assertTrue(mapped.m3_actions_ready())
        self.assertTrue(mapped.m4_planning_ready())
        for bad in ("true", 1, 0, None, [True], {"x": True}):
            with self.subTest(bad=bad):
                status = gates_mod.gate_status_from_mapping(
                    {
                        "l0_go": True,
                        "p0_firmware_closed": True,
                        "g_s1": True,
                        "g_s2": True,
                        "m4_planning_validated": bad,
                    }
                )
                self.assertIs(status.m4_planning_validated, False)
                self.assertFalse(status.m4_planning_ready())
        for bad in (None, ["m4_planning_validated"], "true"):
            with self.subTest(bad=repr(bad)):
                status = gates_mod.gate_status_from_mapping(bad)  # type: ignore[arg-type]
                for name in GATE_FIELDS:
                    self.assertIs(getattr(status, name), False)
                self.assertFalse(status.m4_planning_ready())

    def test_replace_gates_m4_strict_bool(self):
        updated = gates_mod.replace_gates(
            gates_mod.m3_unlocked_gates(), m4_planning_validated=True
        )
        self.assertTrue(updated.m4_planning_ready())
        with self.assertRaises(ValueError):
            gates_mod.replace_gates(
                gates_mod.m3_unlocked_gates(), m4_planning_validated=1  # type: ignore[arg-type]
            )
        frozen = gates_mod.m4_unlocked_gates()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            frozen.m4_planning_validated = False  # type: ignore[misc]

    def test_to_dict_and_lock_reasons_include_m4(self):
        locked = gates_mod.locked_gates()
        data = locked.to_dict()
        self.assertEqual(set(data), set(GATE_FIELDS))
        self.assertIs(data["m4_planning_validated"], False)
        reasons = locked.lock_reasons()
        self.assertTrue(
            any("m4_planning_validated" in reason for reason in reasons), reasons
        )


class AdminPlanningFlagGatesTest(unittest.TestCase):
    def test_validate_flags_admin_planning_m3_m4_locks_then_accept(self):
        # Sans gates M3 => verrou M3.
        for gates in (None, gates_mod.locked_gates()):
            with self.subTest(gates=gates):
                self.assertEqual(
                    flags_mod.validate_flags(
                        {"admin_planning": True}, gates=gates
                    ),
                    "capability_locked_until_m3:admin_planning",
                )
        # M3 prêtes mais M4 non validées => verrou M4 explicite.
        m3_only = gates_mod.m3_unlocked_gates()
        self.assertEqual(
            flags_mod.validate_flags(
                {"admin_planning": True}, gates=m3_only
            ),
            "capability_locked_until_m4:admin_planning",
        )
        partial = GateStatus(
            l0_go=True, p0_firmware_closed=True, g_s1=True, g_s2=False,
            m4_planning_validated=True,
        )
        self.assertEqual(
            flags_mod.validate_flags(
                {"admin_planning": True}, gates=partial
            ),
            "capability_locked_until_m3:admin_planning",
        )
        # Gates M4 prêtes => accepté.
        self.assertIsNone(
            flags_mod.validate_flags(
                {"admin_planning": True}, gates=gates_mod.m4_unlocked_gates()
            )
        )
        self.assertIsNone(
            flags_mod.validate_flags(
                {"admin_planning": False}, gates=gates_mod.locked_gates()
            )
        )
        # GateStatus construit strictement (m3+m4) => accepté.
        mapped = gates_mod.gate_status_from_mapping(
            {
                "l0_go": True,
                "p0_firmware_closed": True,
                "g_s1": True,
                "g_s2": True,
                "m4_planning_validated": True,
            }
        )
        self.assertIsNone(
            flags_mod.validate_flags({"admin_planning": True}, gates=mapped)
        )

    def test_validate_flags_combination_observe_parent_safe_with_m4(self):
        m4 = gates_mod.m4_unlocked_gates()
        mapping = {
            "observe": False,
            "alerts": True,
            "parent_actions": True,
            "safe_reset_admin": True,
            "admin_planning": True,
        }
        self.assertIsNone(flags_mod.validate_flags(mapping, gates=m4))
        # Types stricts conservés.
        self.assertEqual(
            flags_mod.validate_flags({"admin_planning": 1}, gates=m4),
            "invalid_type:admin_planning",
        )
        self.assertEqual(
            flags_mod.validate_flags({"admin_planning": "true"}, gates=m4),
            "invalid_type:admin_planning",
        )
        self.assertEqual(
            flags_mod.validate_flags({"unknown": True}, gates=m4),
            "unknown_flag:unknown",
        )
        self.assertEqual(
            flags_mod.validate_flags({"observe": "false"}, gates=m4),
            "invalid_type:observe",
        )

    def test_deadman_and_auto_ignite_always_refused_even_m4(self):
        for gates in (
            None,
            gates_mod.m3_unlocked_gates(),
            gates_mod.m4_unlocked_gates(),
            GateStatus(
                **{
                    name: (False if name == "u1_resolved" else True)
                    for name in GATE_FIELDS
                }
            ),
        ):
            with self.subTest(gates=gates):
                self.assertEqual(
                    flags_mod.validate_flags({"deadman": True}, gates=gates),
                    "capability_deferred_deadman",
                )
                self.assertEqual(
                    flags_mod.validate_flags({"auto_ignite": True}, gates=gates),
                    "auto_ignite_locked",
                )
                self.assertEqual(
                    flags_mod.validate_flags(
                        {"auto_ignite": True, "admin_planning": True}, gates=gates
                    ),
                    "auto_ignite_locked",
                )
        # from_options ne laisse jamais passer deadman/auto_ignite même M4.
        flags = flags_mod.from_options(
            {"deadman": True, "auto_ignite": True, "admin_planning": True},
            gates=gates_mod.m4_unlocked_gates(),
        )
        self.assertIs(flags.deadman, False)
        self.assertIs(flags.auto_ignite, False)
        self.assertIs(flags.admin_planning, True)

    def test_from_options_admin_planning_reflected_only_with_m4_gates(self):
        forged = {
            "observe": False,
            "alerts": True,
            "parent_actions": True,
            "safe_reset_admin": True,
            "admin_planning": True,
            "deadman": True,
            "auto_ignite": True,
        }
        m4 = flags_mod.from_options(forged, gates=gates_mod.m4_unlocked_gates())
        self.assertIsInstance(m4, CapabilityFlags)
        self.assertIs(m4.observe, False)
        self.assertIs(m4.alerts, True)
        self.assertIs(m4.parent_actions, True)
        self.assertIs(m4.safe_reset_admin, True)
        self.assertIs(m4.admin_planning, True)
        self.assertIs(m4.deadman, False)
        self.assertIs(m4.auto_ignite, False)
        # M3 seules => admin_planning clampé faux.
        locked = gates_mod.locked_gates()
        for gates in (
            None,
            locked,
            gates_mod.m3_unlocked_gates(),
        ):
            with self.subTest(gates=gates):
                parsed = flags_mod.from_options(forged, gates=gates)
                self.assertIs(parsed.admin_planning, False)
                if gates is None or gates is locked:
                    self.assertIs(parsed.observe, True)
                    self.assertIs(parsed.parent_actions, False)
                    self.assertIs(parsed.safe_reset_admin, False)
                else:
                    self.assertIs(parsed.observe, False)
                    self.assertIs(parsed.parent_actions, True)
                    self.assertIs(parsed.safe_reset_admin, True)
        # Strict booléen seulement avec M4.
        for bad in (1, "true", "1", None, [True], {"x": True}):
            with self.subTest(bad=bad):
                parsed = flags_mod.from_options(
                    {"admin_planning": bad},
                    gates=gates_mod.m4_unlocked_gates(),
                )
                self.assertIs(parsed.admin_planning, False)
        # Absent ou False => False.
        self.assertIs(
            flags_mod.from_options({}, gates=gates_mod.m4_unlocked_gates()).admin_planning,
            False,
        )
        self.assertIs(
            flags_mod.from_options(
                {"admin_planning": False}, gates=gates_mod.m4_unlocked_gates()
            ).admin_planning,
            False,
        )
        # Observe non booléen reste vrai même avec M4.
        self.assertIs(
            flags_mod.from_options(
                {"observe": "false"}, gates=gates_mod.m4_unlocked_gates()
            ).observe,
            True,
        )

    def test_m3_non_regression_locks_and_acceptance(self):
        # Sans gates : verrous M3 inchangés.
        for key in ("parent_actions", "safe_reset_admin"):
            self.assertEqual(
                flags_mod.validate_flags({key: True}),
                "capability_locked_until_m3:{key}".format(key=key),
            )
        self.assertEqual(
            flags_mod.validate_flags({"observe": False}), "observe_locked"
        )
        m3 = gates_mod.m3_unlocked_gates()
        self.assertIsNone(
            flags_mod.validate_flags(
                {
                    "parent_actions": True,
                    "safe_reset_admin": True,
                    "observe": False,
                    "alerts": True,
                },
                gates=m3,
            )
        )
        self.assertEqual(
            flags_mod.validate_flags({"observe": False}, gates=None), "observe_locked"
        )
        # Même avec M4, observe=False n'est pas accepté sans M3 (gates incomplètes).
        partial = GateStatus(m4_planning_validated=True)
        self.assertEqual(
            flags_mod.validate_flags({"observe": False}, gates=partial),
            "observe_locked",
        )
        # Défauts sûrs inchangés.
        default = flags_mod.default_flags()
        self.assertIs(default.observe, True)
        for key in (
            "alerts",
            "parent_actions",
            "admin_planning",
            "deadman",
            "safe_reset_admin",
            "auto_ignite",
        ):
            self.assertIs(getattr(default, key), False)

    def test_validate_flags_never_raises_on_weird_gates_object(self):
        class WeirdGates:
            def m3_actions_ready(self):
                raise RuntimeError("boom")

        self.assertEqual(
            flags_mod.validate_flags({"admin_planning": True}, gates=WeirdGates()),
            "capability_locked_until_m3:admin_planning",
        )
        self.assertIsNotNone(flags_mod.validate_flags(None))
        self.assertIsNotNone(flags_mod.validate_flags(["x"]))


if __name__ == "__main__":
    unittest.main()
