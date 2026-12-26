"""Tests unitaires purs de protocol.py (stdlib uniquement, hors ligne)."""
from __future__ import annotations

import ast
import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fixture_loader import boundaries, golden_states, invalid_payloads  # noqa: E402
from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

protocol = load_pure("protocol")

EXPECTED_STATE_SUFFIXES = {
    "schedule/state",
    "schedule/status",
    "authority/state",
    "override/state",
    "override/until/state",
    "planner/state",
    "active_slot/state",
    "next_action/state",
    "planner/last_result/state",
    "planner/diag/state",
    "time_valid/state",
    "time_source/state",
    "time/last_sync/state",
    "bridge/last_seen",
    "bridge/availability",
    "bridge/alert/state",
    "stove_reachable/state",
    "command_result/state",
}

EXPECTED_COMMAND_SUFFIXES = {
    "schedule/set",
    "override/set",
    "authority/set",
    "time/set",
}

EXPECTED_MAX_COMMAND_BYTES = {
    "schedule/set": 1536,
    "override/set": 256,
    "authority/set": 96,
    "time/set": 64,
}


class ContractConstantsTest(unittest.TestCase):
    def test_default_bridge_id(self):
        self.assertEqual(protocol.DEFAULT_BRIDGE_ID, "322707E4")

    def test_state_suffixes_exact_18(self):
        suffixes = set(protocol.STATE_SUFFIXES)
        self.assertEqual(len(suffixes), 18)
        self.assertEqual(suffixes, EXPECTED_STATE_SUFFIXES)

    def test_command_suffixes_exact_4(self):
        suffixes = set(protocol.COMMAND_SUFFIXES)
        self.assertEqual(len(suffixes), 4)
        self.assertEqual(suffixes, EXPECTED_COMMAND_SUFFIXES)

    def test_max_command_bytes_exact(self):
        self.assertEqual(dict(protocol.MAX_COMMAND_BYTES), EXPECTED_MAX_COMMAND_BYTES)

    def test_topic_builder_default_and_custom_bridge(self):
        self.assertEqual(
            protocol.topic("322707E4", "authority/state"),
            "edilkamin/322707E4/authority/state",
        )
        self.assertEqual(
            protocol.topic("A1B2C3D4", "schedule/set"),
            "edilkamin/A1B2C3D4/schedule/set",
        )

    def test_topic_all_state_and_command_suffixes(self):
        for suffix in EXPECTED_STATE_SUFFIXES | EXPECTED_COMMAND_SUFFIXES:
            with self.subTest(suffix=suffix):
                self.assertEqual(
                    protocol.topic(protocol.DEFAULT_BRIDGE_ID, suffix),
                    f"edilkamin/322707E4/{suffix}",
                )

    def test_no_homeassistant_import_in_pure_module(self):
        source = (PACKAGE_DIR / "protocol.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertNotIn("homeassistant", imported)
        self.assertNotIn("paho", imported)


class GoldenFixtureParsingTest(unittest.TestCase):
    def setUp(self):
        self.golden = golden_states()

    def test_golden_fixture_covers_all_18_state_suffixes(self):
        topics = set(self.golden["topics"])
        self.assertEqual(topics, EXPECTED_STATE_SUFFIXES)
        self.assertEqual(self.golden["bridge_id"], "322707E4")

    def test_each_golden_payload_parses_to_expected_kind(self):
        for suffix, spec in self.golden["topics"].items():
            expected_kind = spec["kind"]
            self.assertIn(expected_kind, ("json", "token"))
            for case in spec["cases"]:
                with self.subTest(suffix=suffix, case=case["name"]):
                    parsed = protocol.parse_message(suffix, case["payload"])
                    self.assertIsNotNone(parsed)
                    self.assertIsInstance(parsed, dict)
                    self.assertEqual(parsed["suffix"], suffix)
                    self.assertEqual(parsed["kind"], expected_kind)
                    self.assertIn("value", parsed)
                    if expected_kind == "json":
                        self.assertIsInstance(parsed["value"], dict)
                        self.assertEqual(parsed["value"], json.loads(case["payload"]))
                    else:
                        self.assertIsInstance(parsed["value"], str)
                        self.assertEqual(parsed["value"], case["payload"])

    def test_fixtures_zero_secret_or_personal_data(self):
        raw = json.dumps(self.golden)
        for forbidden in ("password", "token_secret", "10.0.0.", "192.168."):
            self.assertNotIn(forbidden, raw.lower())


class InvalidPayloadsTest(unittest.TestCase):
    def test_invalid_fixture_cases(self):
        data = invalid_payloads()
        self.assertGreaterEqual(len(data["cases"]), 10)
        for case in data["cases"]:
            suffix = case["suffix"]
            payload = case["payload"]
            expected = case["expected"]
            with self.subTest(name=case["name"], suffix=suffix):
                try:
                    parsed = protocol.parse_message(suffix, payload)
                except Exception as exc:  # pragma: no cover - failure message
                    self.fail(f"parse_message raised {exc!r} for {case['name']}")
                if expected == "none":
                    self.assertIsNone(parsed)
                elif expected == "timestamp_none":
                    self.assertIsNone(protocol.parse_iso_offset(payload))
                elif expected == "parsed_with_tolerant_fields":
                    if parsed is not None:
                        self.assertEqual(parsed["kind"], "json")
                        self.assertIsInstance(parsed["value"], dict)
                else:  # pragma: no cover
                    self.fail(f"unknown expected value {expected}")

    def test_empty_payload_on_every_state_suffix_returns_none(self):
        for suffix in EXPECTED_STATE_SUFFIXES:
            with self.subTest(suffix=suffix):
                self.assertIsNone(protocol.parse_message(suffix, ""))
                self.assertIsNone(protocol.parse_message(suffix, "   "))

    def test_unknown_suffix_returns_none(self):
        self.assertIsNone(protocol.parse_message("unknown/state", "auto"))
        self.assertIsNone(protocol.parse_message("planner/set", "{}"))
        self.assertIsNone(protocol.parse_message("", "auto"))

    def test_json_non_object_returns_none_for_json_suffixes(self):
        non_objects = ["[]", "[1,2]", '"text"', "42", "-1", "true", "false", "null", "1.5"]
        json_suffixes = [
            suffix
            for suffix in EXPECTED_STATE_SUFFIXES
            if suffix
            not in {
                "override/until/state",
                "planner/state",
                "active_slot/state",
                "planner/last_result/state",
                "time_valid/state",
                "time_source/state",
                "time/last_sync/state",
                "bridge/availability",
                "bridge/alert/state",
                "stove_reachable/state",
            }
        ]
        for suffix in json_suffixes:
            for payload in non_objects:
                with self.subTest(suffix=suffix, payload=payload):
                    self.assertIsNone(protocol.parse_message(suffix, payload))

    def test_broken_json_returns_none(self):
        for payload in ["{", "}", '{"v":1,', "not json", '{"a":}', "{'a':1}"]:
            with self.subTest(payload=payload):
                self.assertIsNone(protocol.parse_message("authority/state", payload))

    def test_parser_never_raises_on_garbage(self):
        garbage = [
            "\x00",
            "\xff\xfe",
            "é" * 5000,
            "{" * 500,
            "[" * 500,
            '{"a":' * 100,
            "NaN",
            "Infinity",
            "{}{}",
        ]
        for suffix in EXPECTED_STATE_SUFFIXES:
            for payload in garbage:
                with self.subTest(suffix=suffix, payload=payload[:20]):
                    try:
                        result = protocol.parse_message(suffix, payload)
                    except Exception as exc:  # pragma: no cover
                        self.fail(f"raised {exc!r} for {suffix}")
                    self.assertTrue(result is None or isinstance(result, dict))


class TimestampOffsetTest(unittest.TestCase):
    def test_timestamp_fixture(self):
        data = invalid_payloads()
        for case in data["timestamps"]:
            value = case["value"]
            with self.subTest(name=case["name"], value=value):
                parsed = protocol.parse_iso_offset(value)
                if case["expected"] == "valid":
                    self.assertIsInstance(parsed, datetime)
                    self.assertIsNotNone(parsed.tzinfo)
                    self.assertIsNotNone(parsed.utcoffset())
                else:
                    self.assertIsNone(parsed)

    def test_offset_aware_instants(self):
        parsed = protocol.parse_iso_offset("2026-12-25T21:00:00+01:00")
        self.assertIsInstance(parsed, datetime)
        self.assertEqual(parsed.astimezone(timezone.utc).hour, 20)
        self.assertEqual(parsed.utcoffset(), timedelta(hours=1))

        parsed_summer = protocol.parse_iso_offset("2026-07-15T14:00:00+02:00")
        self.assertIsInstance(parsed_summer, datetime)
        self.assertEqual(parsed_summer.utcoffset(), timedelta(hours=2))

        parsed_utc = protocol.parse_iso_offset("2026-12-25T10:00:00Z")
        self.assertIsInstance(parsed_utc, datetime)
        self.assertEqual(parsed_utc.utcoffset(), timedelta(0))
        self.assertEqual(parsed_utc.hour, 10)

    def test_naive_timestamp_rejected(self):
        self.assertIsNone(protocol.parse_iso_offset("2026-12-25T21:00:00"))
        self.assertIsNone(protocol.parse_iso_offset("2026-12-25T21:00:00.000"))
        self.assertIsNone(protocol.parse_iso_offset("2026-12-25"))

    def test_invalid_inputs_return_none(self):
        for value in ("", "none", "None", "null", 123, None):
            with self.subTest(value=value):
                self.assertIsNone(protocol.parse_iso_offset(value))  # type: ignore[arg-type]


class PayloadBoundsTest(unittest.TestCase):
    def test_boundaries_fixture_lengths(self):
        data = boundaries()
        self.assertEqual(set(data["command_suffixes"]), EXPECTED_COMMAND_SUFFIXES)
        for case in data["cases"]:
            suffix = case["suffix"]
            limit = case["limit"]
            with self.subTest(suffix=suffix):
                self.assertEqual(limit, EXPECTED_MAX_COMMAND_BYTES[suffix])
                self.assertEqual(len(case["at_limit"].encode("utf-8")), limit)
                self.assertEqual(len(case["above_limit"].encode("utf-8")), limit + 1)
                self.assertTrue(
                    protocol.is_payload_within_limit(suffix, case["at_limit"])
                )
                self.assertFalse(
                    protocol.is_payload_within_limit(suffix, case["above_limit"])
                )

    def test_plain_epoch_16_17_boundary(self):
        extra = boundaries()["extra"]
        self.assertTrue(
            protocol.is_payload_within_limit("time/set", extra["time/set_plain_epoch_16"])
        )
        self.assertFalse(
            protocol.is_payload_within_limit("time/set", extra["time/set_plain_epoch_17"])
        )

    def test_utf8_bytes_not_characters(self):
        at_limit = "é" * 128  # 256 bytes, 128 chars
        above = "é" * 129  # 258 bytes
        self.assertEqual(len(at_limit), 128)
        self.assertTrue(protocol.is_payload_within_limit("override/set", at_limit))
        self.assertFalse(protocol.is_payload_within_limit("override/set", above))

    def test_empty_payload_within_limit_but_gateway_rejects(self):
        for suffix in EXPECTED_COMMAND_SUFFIXES:
            with self.subTest(suffix=suffix):
                self.assertTrue(protocol.is_payload_within_limit(suffix, ""))


class FreshnessTest(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)

    def test_fresh_heartbeat(self):
        heartbeat = self.now - timedelta(seconds=10)
        result = protocol.compute_freshness(heartbeat, self.now)
        self.assertEqual(
            set(result),
            {"age_s", "fresh", "stale", "online"},
        )
        self.assertAlmostEqual(float(result["age_s"]), 10.0, delta=0.5)
        self.assertTrue(result["fresh"])
        self.assertFalse(result["stale"])
        self.assertTrue(result["online"])

    def test_stale_heartbeat(self):
        heartbeat = self.now - timedelta(seconds=120)
        result = protocol.compute_freshness(heartbeat, self.now)
        self.assertAlmostEqual(float(result["age_s"]), 120.0, delta=0.5)
        self.assertFalse(result["fresh"])
        self.assertTrue(result["stale"])
        self.assertFalse(result["online"])

    def test_timeout_threshold_configurable(self):
        heartbeat = self.now - timedelta(seconds=50)
        fresh = protocol.compute_freshness(heartbeat, self.now, timeout_s=90)
        stale = protocol.compute_freshness(heartbeat, self.now, timeout_s=30)
        self.assertTrue(fresh["fresh"])
        self.assertFalse(stale["fresh"])
        self.assertTrue(stale["stale"])

    def test_online_availability_combination(self):
        fresh_hb = self.now - timedelta(seconds=5)
        stale_hb = self.now - timedelta(seconds=300)
        offline = protocol.compute_freshness(fresh_hb, self.now, online=False)
        self.assertFalse(offline["online"])
        self.assertTrue(offline["fresh"])
        self.assertFalse(offline["stale"])
        online_stale = protocol.compute_freshness(stale_hb, self.now, online=True)
        self.assertFalse(online_stale["online"])
        self.assertFalse(online_stale["fresh"])
        self.assertTrue(online_stale["stale"])
        online_fresh = protocol.compute_freshness(fresh_hb, self.now, online=True)
        self.assertTrue(online_fresh["online"])
        self.assertTrue(online_fresh["fresh"])

    def test_missing_heartbeat(self):
        result = protocol.compute_freshness(None, self.now)
        self.assertEqual(set(result), {"age_s", "fresh", "stale", "online"})
        self.assertFalse(result["fresh"])
        self.assertTrue(result["stale"])
        self.assertFalse(result["online"])

    def test_injected_clock_not_system_clock(self):
        far_future = datetime(2030, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
        heartbeat = datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)
        result = protocol.compute_freshness(heartbeat, far_future)
        self.assertFalse(result["fresh"])
        self.assertTrue(result["stale"])
        self.assertGreater(float(result["age_s"]), 90.0)


if __name__ == "__main__":
    unittest.main()
