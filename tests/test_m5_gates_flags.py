"""Tests purs M5 : gates fortes, flags verrouillés, capability firmware/U1, kill-switch, messages."""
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
auto_mod = load_pure("auto_ignite")

GateStatus = gates_mod.GateStatus
CapabilityFlags = flags_mod.CapabilityFlags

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


class M5GatesTest(unittest.TestCase):
    def test_locked_gates_include_u1_and_m5_not_ready(self):
        locked = gates_mod.locked_gates()
        self.assertEqual(set(dataclasses.asdict(locked)), set(GATE_FIELDS))
        self.assertIs(locked.u1_resolved, False)
        self.assertFalse(locked.auto_ignite_gates_ready())
        self.assertFalse(gates_mod.auto_ignite_gates_ready())
        self.assertFalse(gates_mod.m3_unlocked_gates().auto_ignite_gates_ready())
        self.assertFalse(gates_mod.m4_unlocked_gates().auto_ignite_gates_ready())

    def test_m5_unlocked_gates_requires_every_gate(self):
        m5 = gates_mod.m5_unlocked_gates()
        self.assertTrue(m5.auto_ignite_gates_ready())
        self.assertTrue(m5.m3_actions_ready())
        self.assertIs(m5.g_s3a, True)
        self.assertIs(m5.g_s3, True)
        self.assertIs(m5.u1_resolved, True)
        # Each missing gate keeps M5 locked.
        for missing in ("l0_go", "p0_firmware_closed", "g_s1", "g_s2", "g_s3a", "g_s3", "u1_resolved"):
            with self.subTest(missing=missing):
                status = gates_mod.m5_unlocked_gates(**{missing: False})
                self.assertFalse(status.auto_ignite_gates_ready())
        # M4 planning flag is not part of M5 gates and does not open them alone.
        status = GateStatus(
            **{
                name: (name == "m4_planning_validated")
                for name in GATE_FIELDS
            }
        )
        self.assertFalse(status.auto_ignite_gates_ready())

    def test_m5_helper_strict_and_does_not_mutate_locked(self):
        with self.assertRaises(ValueError):
            gates_mod.m5_unlocked_gates(unknown=True)
        with self.assertRaises(ValueError):
            gates_mod.m5_unlocked_gates(u1_resolved=1)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            gates_mod.m5_unlocked_gates(g_s3="true")  # type: ignore[arg-type]
        self.assertFalse(gates_mod.locked_gates().auto_ignite_gates_ready())
        self.assertFalse(gates_mod.auto_ignite_gates_ready())


class M5FlagsTest(unittest.TestCase):
    def test_default_flags_include_kill_switch_false(self):
        default = flags_mod.default_flags()
        data = default.to_dict()
        self.assertIn("auto_ignite_kill_switch", data)
        self.assertIs(data["auto_ignite_kill_switch"], False)
        self.assertIs(data["auto_ignite"], False)
        self.assertIs(data["observe"], True)

    def test_auto_ignite_true_locked_live_m3_m4_and_accepted_m5(self):
        for gates in (
            None,
            gates_mod.locked_gates(),
            gates_mod.m3_unlocked_gates(),
            gates_mod.m4_unlocked_gates(),
        ):
            with self.subTest(gates=repr(gates)):
                self.assertEqual(
                    flags_mod.validate_flags({"auto_ignite": True}, gates=gates),
                    "auto_ignite_locked",
                )
                parsed = flags_mod.from_options(
                    {"observe": False, "auto_ignite": True},
                    gates=gates,
                )
                self.assertIs(parsed.auto_ignite, False)
        m5 = gates_mod.m5_unlocked_gates()
        self.assertIsNone(flags_mod.validate_flags({"auto_ignite": True}, gates=m5))
        parsed = flags_mod.from_options(
            {"observe": False, "auto_ignite": True}, gates=m5
        )
        self.assertIs(parsed.auto_ignite, True)
        self.assertIs(parsed.observe, False)
        # Strict bool only even with M5 gates.
        for bad in (1, "true", "1", None, [True], {"x": True}):
            with self.subTest(bad=bad):
                parsed = flags_mod.from_options(
                    {"auto_ignite": bad}, gates=m5
                )
                self.assertIs(parsed.auto_ignite, False)
                if bad is not True and not isinstance(bad, bool):
                    # validate_flags rejects bad types before gate checks.
                    self.assertEqual(
                        flags_mod.validate_flags({"auto_ignite": bad}, gates=m5),
                        "invalid_type:auto_ignite",
                    )

    def test_kill_switch_accepted_always_forces_false_and_blocks_true(self):
        for gates in (None, gates_mod.locked_gates(), gates_mod.m4_unlocked_gates()):
            self.assertIsNone(
                flags_mod.validate_flags({"auto_ignite_kill_switch": True}, gates=gates)
            )
        m5 = gates_mod.m5_unlocked_gates()
        self.assertIsNone(
            flags_mod.validate_flags({"auto_ignite_kill_switch": True}, gates=m5)
        )
        self.assertEqual(
            flags_mod.validate_flags(
                {"auto_ignite": True, "auto_ignite_kill_switch": True}, gates=m5
            ),
            "auto_ignite_kill_switch_active",
        )
        forged = flags_mod.from_options(
            {"auto_ignite": True, "auto_ignite_kill_switch": True, "observe": False},
            gates=m5,
        )
        self.assertIs(forged.auto_ignite_kill_switch, True)
        self.assertIs(forged.auto_ignite, False)
        # Live keeps the kill-switch flag but clamps everything else.
        live = flags_mod.from_options(
            {
                "observe": False,
                "auto_ignite": True,
                "auto_ignite_kill_switch": True,
                "parent_actions": True,
                "admin_planning": True,
                "safe_reset_admin": True,
                "deadman": True,
            },
            gates=gates_mod.locked_gates(),
        )
        self.assertIs(live.auto_ignite_kill_switch, True)
        self.assertIs(live.auto_ignite, False)
        self.assertIs(live.observe, True)
        for key in ("parent_actions", "admin_planning", "safe_reset_admin", "deadman"):
            self.assertIs(getattr(live, key), False)
        # Strict boolean only for kill switch.
        for bad in (1, "true", None, [True]):
            self.assertEqual(
                flags_mod.validate_flags(
                    {"auto_ignite_kill_switch": bad}, gates=m5
                ),
                "invalid_type:auto_ignite_kill_switch",
            )
            self.assertIs(
                flags_mod.from_options(
                    {"auto_ignite_kill_switch": bad}, gates=m5
                ).auto_ignite_kill_switch,
                False,
            )

    def test_kill_switch_default_false_when_absent(self):
        self.assertIs(
            flags_mod.from_options({}, gates=gates_mod.m5_unlocked_gates())
            .auto_ignite_kill_switch,
            False,
        )
        self.assertIs(
            CapabilityFlags().auto_ignite_kill_switch,
            False,
        )


class AutoIgnitePureHelpersTest(unittest.TestCase):
    def test_extract_firmware_state_absent_or_non_strict_is_false(self):
        for diag in (
            None,
            {},
            [],
            "x",
            {"auto_ignite_capability": 1, "u1_resolved": "true"},
            {"auto_ignite_capability": "true", "u1_resolved": 1},
            {"capabilities": {"auto_ignite": "true"}},
        ):
            with self.subTest(diag=repr(diag)):
                state = auto_mod.extract_auto_ignite_firmware_state(diag)
                self.assertEqual(
                    state,
                    {"auto_ignite_capability": False, "u1_resolved": False},
                )

    def test_extract_firmware_state_tolerates_documented_aliases(self):
        for diag in (
            {"auto_ignite_capability": True, "u1_resolved": True},
            {"auto_ignite_capable": True, "planner_u12_resolved": True},
            {"auto_ignite_supported": True, "u12_resolved": True},
            {
                "capabilities": {"auto_ignite": True},
                "u1_12_resolved": True,
            },
            {"capabilities": {"auto_ignite_allowed": True}, "u1": {"resolved": True}},
        ):
            with self.subTest(diag=diag):
                state = auto_mod.extract_auto_ignite_firmware_state(diag)
                self.assertEqual(
                    state,
                    {"auto_ignite_capability": True, "u1_resolved": True},
                )

    def test_lock_reason_default_live_and_m5_conditions(self):
        locked = gates_mod.locked_gates()
        flags_live = flags_mod.default_flags()
        self.assertEqual(
            auto_mod.auto_ignite_lock_reason(locked, flags_live, {}),
            "auto_ignite_locked",
        )
        m5 = gates_mod.m5_unlocked_gates()
        flags_m5 = flags_mod.from_options(
            {"observe": False, "auto_ignite": True}, gates=m5
        )
        snap_ok = {
            "authority_mode": "esp",
            "auto_ignite_capability": True,
            "u1_resolved": True,
            "auto_ignite_kill_switch": False,
            "diag_fresh": True,
            "diag_provenance": "ok",
            "firmware_supported": True,
        }
        self.assertIsNone(auto_mod.auto_ignite_lock_reason(m5, flags_m5, snap_ok))
        self.assertEqual(
            auto_mod.auto_ignite_lock_reason(
                m5, flags_m5, {**snap_ok, "u1_resolved": False}
            ),
            "u1_unresolved",
        )
        self.assertEqual(
            auto_mod.auto_ignite_lock_reason(
                m5, flags_m5, {**snap_ok, "auto_ignite_capability": False}
            ),
            "firmware_capability_missing",
        )
        self.assertEqual(
            auto_mod.auto_ignite_lock_reason(
                m5,
                flags_mod.from_options(
                    {"observe": False, "auto_ignite": True, "auto_ignite_kill_switch": True},
                    gates=m5,
                ),
                snap_ok,
            ),
            "auto_ignite_kill_switch_active",
        )
        self.assertEqual(
            auto_mod.auto_ignite_lock_reason(
                m5, flags_m5, {**snap_ok, "authority_mode": "shadow"}
            ),
            "shadow_read_only",
        )
        # Partial M5 gates give explicit tokens.
        self.assertEqual(
            auto_mod.auto_ignite_lock_reason(
                gates_mod.m5_unlocked_gates(u1_resolved=False), flags_m5, snap_ok
            ),
            "u1_unresolved",
        )
        self.assertEqual(
            auto_mod.auto_ignite_lock_reason(
                gates_mod.m5_unlocked_gates(g_s3=False), flags_m5, snap_ok
            ),
            "capability_locked_until_m5",
        )

    def test_rejection_messages_fr_en_and_u1_never_success(self):
        for token in (
            "auto_ignite_locked",
            "capability_locked_until_m5",
            "firmware_capability_missing",
            "u1_unresolved",
            "auto_ignite_kill_switch_active",
            "firmware_diag_unverified",
            "noop_local_firmware_unchanged",
            "confirm_required",
            "role_forbidden",
            "rejected:u1_unresolved",
            "rejected:overlap",
            "uncertain_timeout",
            "unknown_token",
        ):
            with self.subTest(token=token):
                fr = auto_mod.auto_ignite_refusal_message(token, "fr")
                en = auto_mod.auto_ignite_refusal_message(token, "en")
                self.assertTrue(fr.strip())
                self.assertTrue(en.strip())
                self.assertNotEqual(fr, en)
                for text in (fr.lower(), en.lower()):
                    self.assertNotIn("confirmé.", text)
                    self.assertNotRegex(text, r"^ok\b")
        self.assertIn(
            "rejected:u1_unresolved",
            auto_mod.auto_ignite_refusal_message("rejected:u1_unresolved", "fr"),
        )
        self.assertIn(
            "U1 unresolved",
            auto_mod.auto_ignite_refusal_message("rejected:u1_unresolved", "en"),
        )
        self.assertNotIn("rejected:u1_unresolved", load_pure("commands").SUCCESS_STATUSES)

    def test_ignition_count_strict_and_diagnostic_view_read_only(self):
        self.assertEqual(auto_mod.extract_ignition_count_today({"ignition_count_today": 0}), 0)
        self.assertEqual(auto_mod.extract_ignition_count_today({"ignition_count_today": 1}), 1)
        for bad in (True, False, -1, "1", 1.0, None):
            with self.subTest(bad=repr(bad)):
                self.assertIsNone(
                    auto_mod.extract_ignition_count_today({"ignition_count_today": bad})
                )
        m5 = gates_mod.m5_unlocked_gates()
        flags_m5 = flags_mod.from_options(
            {"observe": False, "auto_ignite": True}, gates=m5
        )
        snap = {
            "authority_mode": "esp",
            "fresh": True,
            "stale": False,
            "bridge_online": True,
            "authority_state": {"mode": "esp", "auto_ignite": True},
            "auto_ignite_capability": True,
            "u1_resolved": True,
            "diag_fresh": True,
            "diag_provenance": "ok",
            "firmware_supported": True,
        }
        view = auto_mod.auto_ignite_diagnostic_view(
            m5, flags_m5, snap, {"ignition_count_today": 1}
        )
        self.assertIs(view["retroactive_ignition"], False)
        self.assertIs(view["immediate_ignition_on_enable"], False)
        self.assertEqual(view["max_ignitions_per_day"], 1)
        self.assertIs(view["no_retry"], True)
        self.assertEqual(view["ignition_count_today"], 1)
        self.assertIs(view["locked"], False)
        # Missing announcement -> locked view.
        locked_view = auto_mod.auto_ignite_diagnostic_view(
            gates_mod.locked_gates(), flags_mod.default_flags(), {}, {}
        )
        self.assertIs(locked_view["locked"], True)
        self.assertEqual(locked_view["reason"], "auto_ignite_locked")
        self.assertIs(locked_view["retroactive_ignition"], False)


class PureModulesNoHaM5Test(unittest.TestCase):
    def test_auto_ignite_module_pure(self):
        path = PACKAGE_DIR / "auto_ignite.py"
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotEqual(node.module.split(".")[0], "homeassistant")


if __name__ == "__main__":
    unittest.main()
