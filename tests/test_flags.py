"""Tests unitaires purs de flags.py (contrat M1-M2 : observation seule, verrous)."""
from __future__ import annotations

import ast
import dataclasses
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

flags = load_pure("flags")

EXPECTED_FIELDS = {
    "observe",
    "alerts",
    "parent_actions",
    "admin_planning",
    "deadman",
    "safe_reset_admin",
    "auto_ignite",
    "auto_ignite_kill_switch",
}

OBSERVATION_CAPABILITIES = ["alerts"]
ACTIVE_CAPABILITIES = ["parent_actions", "admin_planning", "safe_reset_admin"]
DEFERRED_CAPABILITIES = ["deadman"]
CLAMPED_CAPABILITIES = ACTIVE_CAPABILITIES + DEFERRED_CAPABILITIES


class CapabilityFlagsDefaultsTest(unittest.TestCase):
    def test_is_dataclass(self):
        self.assertTrue(dataclasses.is_dataclass(flags.CapabilityFlags))

    def test_contract_constants(self):
        self.assertEqual(tuple(flags.OBSERVATION_CAPABILITIES), ("alerts",))
        self.assertEqual(
            tuple(flags.ACTIVE_CAPABILITIES),
            ("parent_actions", "admin_planning", "safe_reset_admin"),
        )
        self.assertEqual(tuple(flags.DEFERRED_CAPABILITIES), ("deadman",))
        self.assertEqual(
            set(flags.NON_M0_CAPABILITIES),
            set(ACTIVE_CAPABILITIES) | set(DEFERRED_CAPABILITIES),
        )

    def test_default_flags_safe(self):
        default = flags.default_flags()
        self.assertIsInstance(default, flags.CapabilityFlags)
        data = dataclasses.asdict(default)
        self.assertEqual(set(data), EXPECTED_FIELDS)
        self.assertIs(data["observe"], True)
        for name in EXPECTED_FIELDS - {"observe"}:
            with self.subTest(flag=name):
                self.assertIs(data[name], False)

    def test_capability_flags_direct_defaults(self):
        instance = flags.CapabilityFlags()
        self.assertTrue(instance.observe)
        self.assertFalse(instance.auto_ignite)
        self.assertFalse(instance.alerts)
        for name in CLAMPED_CAPABILITIES:
            self.assertFalse(getattr(instance, name))

    def test_default_flags_returns_fresh_instances(self):
        first = flags.default_flags()
        second = flags.default_flags()
        self.assertIsNot(first, second)
        first.alerts = True
        self.assertFalse(second.alerts)


class FromOptionsTest(unittest.TestCase):
    def test_empty_mapping_gives_defaults(self):
        parsed = flags.from_options({})
        self.assertIsInstance(parsed, flags.CapabilityFlags)
        self.assertTrue(parsed.observe)
        self.assertFalse(parsed.auto_ignite)
        for name in EXPECTED_FIELDS - {"observe"}:
            with self.subTest(flag=name):
                self.assertFalse(getattr(parsed, name))

    def test_observe_forced_true_even_if_option_false(self):
        parsed = flags.from_options({"observe": False})
        self.assertTrue(parsed.observe)

    def test_auto_ignite_forced_false_even_if_option_true(self):
        parsed = flags.from_options({"auto_ignite": True})
        self.assertFalse(parsed.auto_ignite)

    def test_alerts_observation_accepted_strict_bool(self):
        parsed = flags.from_options({"alerts": True})
        self.assertTrue(parsed.alerts)
        for value in ("true", "yes", 1, [True], {"x": 1}):
            with self.subTest(value=value):
                self.assertFalse(flags.from_options({"alerts": value}).alerts)
        self.assertFalse(flags.from_options({"alerts": False}).alerts)

    def test_active_capabilities_clamped_false_even_if_forged(self):
        mapping = {name: True for name in ACTIVE_CAPABILITIES}
        parsed = flags.from_options(mapping)
        for name in ACTIVE_CAPABILITIES:
            with self.subTest(flag=name):
                self.assertIs(getattr(parsed, name), False)

    def test_deadman_clamped_false_even_if_forged(self):
        parsed = flags.from_options({"deadman": True})
        self.assertIs(parsed.deadman, False)
        parsed = flags.from_options({"alerts": True, "deadman": True})
        self.assertTrue(parsed.alerts)
        self.assertIs(parsed.deadman, False)

    def test_none_mapping_is_tolerated(self):
        parsed = flags.from_options(None)  # type: ignore[arg-type]
        self.assertTrue(parsed.observe)
        self.assertFalse(parsed.auto_ignite)
        self.assertFalse(parsed.alerts)

    def test_known_flags_roundtrip_through_to_dict(self):
        parsed = flags.from_options({"observe": True, "alerts": True})
        data = parsed.to_dict()
        self.assertIsInstance(data, dict)
        self.assertEqual(set(data), EXPECTED_FIELDS)
        self.assertTrue(data["observe"])
        self.assertTrue(data["alerts"])
        self.assertFalse(data["auto_ignite"])
        for name in CLAMPED_CAPABILITIES:
            self.assertFalse(data[name])

    def test_to_dict_is_a_copy(self):
        instance = flags.default_flags()
        data = instance.to_dict()
        data["observe"] = False
        data["alerts"] = True
        self.assertTrue(instance.observe)
        self.assertFalse(instance.alerts)

    def test_to_dict_mapping_normalizes_clamps(self):
        data = flags.to_dict(
            {
                "observe": False,
                "alerts": True,
                "deadman": True,
                "parent_actions": True,
                "auto_ignite": True,
                "unknown": True,
            }
        )
        self.assertEqual(set(data), EXPECTED_FIELDS)
        self.assertIs(data["observe"], True)
        self.assertIs(data["alerts"], True)
        self.assertIs(data["deadman"], False)
        self.assertIs(data["parent_actions"], False)
        self.assertIs(data["auto_ignite"], False)
        self.assertNotIn("unknown", data)


class ValidateFlagsTest(unittest.TestCase):
    def test_default_mapping_accepted(self):
        self.assertIsNone(flags.validate_flags({}))

    def test_observe_true_accepted(self):
        self.assertIsNone(flags.validate_flags({"observe": True}))

    def test_observation_capability_alerts_accepted(self):
        for value in (True, False):
            with self.subTest(value=value):
                self.assertIsNone(flags.validate_flags({"alerts": value}))
        self.assertIsNone(
            flags.validate_flags({"observe": True, "alerts": True, "deadman": False})
        )

    def test_deadman_true_refused_with_deferred_token(self):
        self.assertEqual(
            flags.validate_flags({"deadman": True}),
            "capability_deferred_deadman",
        )

    def test_deadman_false_accepted(self):
        self.assertIsNone(flags.validate_flags({"deadman": False}))

    def test_active_capabilities_refused_with_locked_until_m3_token(self):
        for name in ACTIVE_CAPABILITIES:
            with self.subTest(flag=name):
                self.assertEqual(
                    flags.validate_flags({name: True}),
                    "capability_locked_until_m3:{key}".format(key=name),
                )

    def test_active_capabilities_false_accepted(self):
        for name in ACTIVE_CAPABILITIES:
            with self.subTest(flag=name):
                self.assertIsNone(flags.validate_flags({name: False}))

    def test_auto_ignite_true_rejected(self):
        self.assertEqual(
            flags.validate_flags({"auto_ignite": True}), "auto_ignite_locked"
        )

    def test_observe_false_rejected(self):
        self.assertEqual(flags.validate_flags({"observe": False}), "observe_locked")

    def test_auto_ignite_lock_has_priority_over_other_locks(self):
        self.assertEqual(
            flags.validate_flags({"auto_ignite": True, "parent_actions": True}),
            "auto_ignite_locked",
        )

    def test_invalid_mapping_and_types(self):
        self.assertEqual(flags.validate_flags(None), "invalid_mapping")
        self.assertEqual(flags.validate_flags([]), "invalid_mapping")
        self.assertEqual(flags.validate_flags({"alerts": "true"}), "invalid_type:alerts")
        self.assertEqual(
            flags.validate_flags({"deadman": 1}), "invalid_type:deadman"
        )
        self.assertEqual(
            flags.validate_flags({"parent_actions": "yes"}),
            "invalid_type:parent_actions",
        )
        self.assertEqual(
            flags.validate_flags({"observe": 1}), "invalid_type:observe"
        )

    def test_unknown_flag_rejected_with_token(self):
        self.assertEqual(
            flags.validate_flags({"unknown_capability": True}),
            "unknown_flag:unknown_capability",
        )

    def test_from_options_never_enables_auto_ignite_or_locked_flags(self):
        for mapping in (
            {"auto_ignite": True},
            {"auto_ignite": "true"},
            {"auto_ignite": 1},
            {"observe": False, "auto_ignite": True},
            {"parent_actions": True, "admin_planning": True, "safe_reset_admin": True},
            {"deadman": True},
        ):
            with self.subTest(mapping=mapping):
                parsed = flags.from_options(mapping)
                self.assertFalse(parsed.auto_ignite)
                self.assertTrue(parsed.observe)
                for name in CLAMPED_CAPABILITIES:
                    self.assertFalse(getattr(parsed, name))


class PureFlagsNoHaTest(unittest.TestCase):
    def test_no_homeassistant_import(self):
        source = (PACKAGE_DIR / "flags.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotEqual(node.module.split(".")[0], "homeassistant")


if __name__ == "__main__":
    unittest.main()
