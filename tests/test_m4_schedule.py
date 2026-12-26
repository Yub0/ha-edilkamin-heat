"""Tests purs M4 de schedule.py : parité firmware, règles produit, brouillon, outcome.

Référence lecture seule : ``tests/schedule_model_test.cpp`` et
``src/ScheduleModel.h`` (canonique 203 octets, CRC32 ``c32cac64``).
Exécutables sans Home Assistant :
``PYTHONPATH=. python3 -m unittest discover -s tests``.
"""
from __future__ import annotations

import dataclasses
import inspect
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fixture_loader import golden_states  # noqa: E402
from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

schedule_mod = load_pure("schedule")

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


def _mapping(
    jour=("07:00", "21:00", 200),
    nuit=("21:00", "07:00", 170),
    fallback=170,
    outside="eco",
):
    return {
        "version": 1,
        "slots": [
            {
                "id": "jour",
                "start": jour[0],
                "end": jour[1],
                "temperature_dc": jour[2],
            },
            {
                "id": "nuit",
                "start": nuit[0],
                "end": nuit[1],
                "temperature_dc": nuit[2],
            },
        ],
        "fallback": {"temperature_dc": fallback},
        "outside": outside,
    }


def _json_payload(
    jour=("07:00", "21:00", 200),
    nuit=("21:00", "07:00", 170),
    fallback=170,
    outside="eco",
    include_outside=True,
):
    return json.dumps(
        _mapping(jour, nuit, fallback, outside) if include_outside else _mapping_without_outside(jour, nuit, fallback),
        separators=(",", ":"),
    )


def _mapping_without_outside(jour, nuit, fallback):
    mapping = _mapping(jour, nuit, fallback)
    mapping.pop("outside")
    return mapping


def _sched(jour=("07:00", "21:00", 200), nuit=("21:00", "07:00", 170), fallback=170, outside="eco"):
    schedule, error = schedule_mod.from_mapping(_mapping(jour, nuit, fallback, outside))
    assert error is None, error
    assert schedule is not None
    return schedule


def _golden_schedule_state():
    cases = golden_states()["topics"]["schedule/state"]["cases"]
    return next(c for c in cases if c["name"] == "valid_default_crc32_c32cac64")[
        "payload"
    ]


def _iso(epoch):
    return (
        datetime.fromtimestamp(epoch, tz=timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    )


START_EPOCH = datetime(2026, 12, 26, 14, 30, 0, tzinfo=timezone.utc).timestamp()


class ConstantsAndFirmwareCanonicalParityTest(unittest.TestCase):
    def test_constants_match_firmware_contract(self):
        expected = {
            "SCHEMA_VERSION": 1,
            "MAX_INPUT_BYTES": 1536,
            "MAX_CANONICAL_BYTES": 512,
            "MINUTE_COUNT": 1440,
            "FIRMWARE_TEMP_MIN_DC": 50,
            "FIRMWARE_TEMP_MAX_DC": 350,
            "DRAFT_TEMP_MIN_DC": 170,
            "DRAFT_TEMP_MAX_DC": 230,
            "DST_GAP_START_MINUTE": 120,
            "DST_GAP_END_MINUTE": 179,
            "IGNITION_START_MIN_MINUTE": 240,
            "IGNITION_START_MAX_MINUTE": 720,
            "SLOT_JOUR": "jour",
            "SLOT_NUIT": "nuit",
            "DEFAULT_HASH": "c32cac64",
        }
        for name, value in expected.items():
            with self.subTest(constant=name):
                self.assertTrue(hasattr(schedule_mod, name), name)
                self.assertEqual(getattr(schedule_mod, name), value)

    def test_default_canonical_exact_203_bytes_and_crc32(self):
        default = schedule_mod.Schedule.default()
        canonical = schedule_mod.canonicalize(default)
        self.assertEqual(canonical, EXPECTED_CANONICAL)
        self.assertEqual(len(canonical.encode("utf-8")), 203)
        self.assertEqual(schedule_mod.schedule_hash_hex(default), EXPECTED_HASH)
        self.assertEqual(schedule_mod.canonical_hash_hex(canonical), EXPECTED_HASH)
        # CRC32 réfléchi standard (zlib.crc32) : vecteur "123456789".
        self.assertEqual(
            schedule_mod.canonical_hash_hex("123456789"), "cbf43926"
        )
        self.assertEqual(schedule_mod.build_schedule_payload(default), EXPECTED_CANONICAL)
        self.assertEqual(
            schedule_mod.build_schedule_payload(DEFAULT_MAPPING), EXPECTED_CANONICAL
        )

    def test_default_schedule_values_and_active_slot(self):
        default = schedule_mod.Schedule.default()
        self.assertEqual(default.slots[0].id, "jour")
        self.assertEqual(default.slots[1].id, "nuit")
        self.assertEqual(default.slots[0].start_minute, 7 * 60)
        self.assertEqual(default.slots[0].end_minute, 21 * 60)
        self.assertEqual(default.slots[0].temperature_dc, 200)
        self.assertEqual(default.slots[1].start_minute, 21 * 60)
        self.assertEqual(default.slots[1].end_minute, 7 * 60)
        self.assertEqual(default.slots[1].temperature_dc, 170)
        self.assertEqual(default.fallback_dc, 170)
        self.assertEqual(default.outside, "eco")
        self.assertEqual(default.to_mapping(), DEFAULT_MAPPING)
        for minute in (0, 3 * 60, 6 * 60 + 59, 21 * 60, 23 * 60 + 59):
            with self.subTest(night_minute=minute):
                self.assertEqual(default.active_slot(minute), "nuit")
                self.assertEqual(default.active_temperature_dc(minute), 170)
        for minute in (7 * 60, 12 * 60, 20 * 60 + 59):
            with self.subTest(day_minute=minute):
                self.assertEqual(default.active_slot(minute), "jour")
                self.assertEqual(default.active_temperature_dc(minute), 200)

    def test_parse_roundtrip_and_equality_hash_stability(self):
        parsed, error = schedule_mod.parse_schedule(EXPECTED_CANONICAL)
        self.assertIsNone(error)
        self.assertEqual(parsed, schedule_mod.Schedule.default())
        self.assertEqual(schedule_mod.schedule_hash_hex(parsed), EXPECTED_HASH)
        canonical2 = schedule_mod.canonicalize(parsed)
        self.assertEqual(canonical2, EXPECTED_CANONICAL)

    def test_outside_absent_defaults_eco_and_off_kept_then_rejected_by_product(self):
        without = _json_payload(include_outside=False)
        parsed, error = schedule_mod.parse_schedule(without)
        self.assertIsNone(error)
        self.assertEqual(parsed.outside, "eco")
        self.assertEqual(schedule_mod.schedule_hash_hex(parsed), EXPECTED_HASH)

        parsed_off, error = schedule_mod.parse_schedule(
            _json_payload(outside="off")
        )
        self.assertIsNone(error)
        self.assertEqual(parsed_off.outside, "off")
        self.assertNotEqual(schedule_mod.schedule_hash_hex(parsed_off), EXPECTED_HASH)
        canonical_off = schedule_mod.canonicalize(parsed_off)
        self.assertIn('"outside":"off"', canonical_off)
        # Règle produit : seul outside="eco" est publiable.
        self.assertEqual(schedule_mod.validate_publication(parsed_off), "outside_mode")

    def test_slots_reversed_or_spaced_canonicalized_jour_then_nuit(self):
        reversed_payload = (
            ' { "outside" : "eco", "fallback" : { "temperature_dc" : 170 }, '
            '"slots" : [ {"temperature_dc":170,"end":"07:00","start":"21:00","id":"nuit"}, '
            '{"end":"21:00","temperature_dc":200,"id":"jour","start":"07:00"} ], '
            '"version" : 1 } '
        )
        parsed, error = schedule_mod.parse_schedule(reversed_payload)
        self.assertIsNone(error)
        self.assertEqual(parsed, schedule_mod.Schedule.default())
        self.assertEqual(schedule_mod.canonicalize(parsed), EXPECTED_CANONICAL)

    def test_slot_frozen_and_active_at_wraps_midnight(self):
        slot = schedule_mod.ScheduleSlot(
            id="nuit", start_minute=21 * 60, end_minute=7 * 60, temperature_dc=170
        )
        self.assertTrue(dataclasses.is_dataclass(slot))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            slot.start_minute = 0  # type: ignore[misc]
        for minute in (21 * 60, 23 * 60 + 59, 0, 6 * 60 + 59):
            with self.subTest(active=minute):
                self.assertTrue(slot.active_at(minute))
        for minute in (7 * 60, 12 * 60, 20 * 60 + 59):
            with self.subTest(inactive=minute):
                self.assertFalse(slot.active_at(minute))
        zero = schedule_mod.ScheduleSlot(
            id="jour", start_minute=60, end_minute=60, temperature_dc=200
        )
        self.assertFalse(zero.active_at(60))

    def test_time_parsing_strict_and_dst_helpers(self):
        self.assertEqual(schedule_mod.parse_time("00:00"), 0)
        self.assertEqual(schedule_mod.parse_time("07:00"), 420)
        self.assertEqual(schedule_mod.parse_time("23:59"), 1439)
        for bad in ("24:00", "07:5", "07:00 ", "7:00", "21:60", "07:00x", "", None, 700):
            with self.subTest(bad=bad):
                self.assertIsNone(schedule_mod.parse_time(bad))
        self.assertEqual(schedule_mod.format_time(0), "00:00")
        self.assertEqual(schedule_mod.format_time(420), "07:00")
        self.assertEqual(schedule_mod.format_time(1439), "23:59")
        self.assertTrue(schedule_mod.is_dst_gap_minute(120))
        self.assertTrue(schedule_mod.is_dst_gap_minute(179))
        self.assertFalse(schedule_mod.is_dst_gap_minute(119))
        self.assertFalse(schedule_mod.is_dst_gap_minute(180))
        self.assertTrue(schedule_mod.is_valid_ignition_start(240))
        self.assertTrue(schedule_mod.is_valid_ignition_start(720))
        self.assertFalse(schedule_mod.is_valid_ignition_start(239))
        self.assertFalse(schedule_mod.is_valid_ignition_start(721))

    def test_canonicalize_rejects_invalid_schedule_with_token(self):
        bad = schedule_mod.Schedule(
            slots=(
                schedule_mod.ScheduleSlot(
                    id="jour", start_minute=420, end_minute=1260, temperature_dc=200
                ),
                schedule_mod.ScheduleSlot(
                    id="nuit", start_minute=1200, end_minute=420, temperature_dc=170
                ),
            ),
            fallback_dc=170,
            outside="eco",
        )
        with self.assertRaises(ValueError) as ctx:
            schedule_mod.canonicalize(bad)
        self.assertIn("overlap", str(ctx.exception))

    def test_schedule_too_large_token_when_canonical_cap_exceeded(self):
        default = schedule_mod.Schedule.default()
        sig = inspect.signature(schedule_mod.canonicalize)
        cap_kwargs = [
            name
            for name in ("max_canonical_bytes", "max_bytes", "max_size")
            if name in sig.parameters
        ]
        if cap_kwargs:
            kwargs = {cap_kwargs[0]: 100}
            with self.assertRaises(ValueError) as ctx:
                schedule_mod.canonicalize(default, **kwargs)
            self.assertIn("schedule_too_large", str(ctx.exception))
        else:
            with mock.patch.object(schedule_mod, "MAX_CANONICAL_BYTES", 100):
                with self.assertRaises(ValueError) as ctx:
                    schedule_mod.canonicalize(default)
                self.assertIn("schedule_too_large", str(ctx.exception))


class FirmwareParseParityTest(unittest.TestCase):
    """Miroir strict de tests/schedule_model_test.cpp (tokens exacts)."""

    def _expect(self, payload, token, **kwargs):
        schedule, error = schedule_mod.parse_schedule(payload, **kwargs)
        self.assertIsNone(schedule, f"schedule should be None for {token}")
        self.assertEqual(error, token)

    def test_temperature_firmware_bounds_50_350_and_refusals_49_351(self):
        edge = _sched(
            jour=("07:00", "21:00", 50),
            nuit=("21:00", "07:00", 350),
            fallback=350,
        )
        canonical = schedule_mod.canonicalize(edge)
        parsed, error = schedule_mod.parse_schedule(canonical)
        self.assertIsNone(error)
        self.assertEqual(parsed, edge)
        # Refus firmware <50 / >350 (token temperature_range dès le parse).
        for sched in (
            _mapping(jour=("07:00", "21:00", 49)),
            _mapping(nuit=("21:00", "07:00", 351)),
            _mapping(fallback=49),
            _mapping(fallback=351),
        ):
            with self.subTest(mapping=sched):
                _, error = schedule_mod.parse_schedule(
                    json.dumps(sched, separators=(",", ":"))
                )
                self.assertEqual(error, "temperature_range")

    def test_overlap_adjacent_and_hole(self):
        for mapping in (
            _mapping(jour=("07:00", "21:00", 200), nuit=("20:00", "07:00", 170)),
            _mapping(jour=("07:00", "22:00", 200), nuit=("21:00", "07:00", 170)),
        ):
            with self.subTest(mapping=mapping):
                _, error = schedule_mod.parse_schedule(
                    json.dumps(mapping, separators=(",", ":"))
                )
                self.assertEqual(error, "overlap")
        adjacent = _sched(jour=("07:00", "21:00", 200), nuit=("21:00", "07:00", 170))
        self.assertIsNone(schedule_mod.validate_publication(adjacent))
        hole = _sched(jour=("07:00", "20:00", 200), nuit=("22:00", "06:00", 170))
        self.assertIsNone(schedule_mod.validate_publication(hole))
        self.assertEqual(hole.active_temperature_dc(6 * 60), 170)

    def test_zero_length_rejected(self):
        self._expect(
            _json_payload(jour=("07:00", "07:00", 200)), "zero_length"
        )
        self._expect(
            _json_payload(nuit=("21:00", "21:00", 170)), "zero_length"
        )

    def test_time_format_cases(self):
        for start in ("7:00", "24:00", "07:5", "07:00 "):
            with self.subTest(start=start):
                self._expect(
                    _json_payload(jour=(start, "21:00", 200)), "time_format"
                )
        self._expect(
            _json_payload(jour=("07:00", "21:60", 200)), "time_format"
        )
        self._expect(
            _json_payload(jour=("07:00x", "21:00", 200)), "time_format"
        )

    def test_dst_gap_0200_0259_rejected_0159_0300_accepted(self):
        for mapping in (
            _mapping(jour=("02:00", "21:00", 200)),
            _mapping(jour=("07:00", "02:59", 200)),
            _mapping(nuit=("21:00", "02:30", 170)),
        ):
            with self.subTest(mapping=mapping):
                _, error = schedule_mod.parse_schedule(
                    json.dumps(mapping, separators=(",", ":"))
                )
                self.assertEqual(error, "boundary_dst_gap")
        ok_nuit = _sched(nuit=("21:00", "01:59", 170))
        self.assertIsNone(schedule_mod.validate_publication(ok_nuit))
        ok_end = _sched(nuit=("21:00", "03:00", 170))
        self.assertIsNone(schedule_mod.validate_publication(ok_end))

    def test_jour_start_ignition_bounds(self):
        for start in ("03:59", "12:01"):
            with self.subTest(start=start):
                _, error = schedule_mod.parse_schedule(
                    _json_payload(jour=(start, "21:00", 200))
                )
                self.assertEqual(error, "unsafe_ignition_time")
        for start, nuit in (
            ("04:00", ("21:00", "04:00", 170)),
            ("12:00", ("21:00", "12:00", 170)),
        ):
            with self.subTest(start=start):
                sched = _sched(jour=(start, "21:00", 200), nuit=nuit)
                self.assertIsNone(schedule_mod.validate_publication(sched))

    def test_duplicate_key_root_slot_fallback(self):
        base = _mapping()
        root_dup = (
            '{"version":1,"version":1,"slots":'
            + json.dumps(base["slots"], separators=(",", ":"))
            + ',"fallback":{"temperature_dc":170}}'
        )
        slot_dup = (
            '{"version":1,"slots":[{"id":"jour","start":"07:00","start":"08:00",'
            '"end":"21:00","temperature_dc":200},'
            '{"id":"nuit","start":"21:00","end":"07:00","temperature_dc":170}],'
            '"fallback":{"temperature_dc":170}}'
        )
        fallback_dup = (
            '{"version":1,"slots":'
            + json.dumps(base["slots"], separators=(",", ":"))
            + ',"fallback":{"temperature_dc":170,"temperature_dc":170}}'
        )
        for payload in (root_dup, slot_dup, fallback_dup):
            with self.subTest(payload=payload[:50]):
                self._expect(payload, "duplicate_key")

    def test_unknown_and_missing_fields(self):
        base = _mapping()
        root_extra = dict(base)
        root_extra["extra"] = 1
        self._expect(json.dumps(root_extra), "unknown_field")
        slot_extra = _mapping()
        slot_extra["slots"][0]["x"] = 1
        self._expect(json.dumps(slot_extra), "unknown_field")
        self._expect(
            '{"version":1,"slots":[{"id":"jour","start":"07:00","end":"21:00"},'
            '{"id":"nuit","start":"21:00","end":"07:00","temperature_dc":170}],'
            '"fallback":{"temperature_dc":170}}',
            "missing_field",
        )
        self._expect(
            '{"version":1,"slots":[{"id":"jour","start":"07:00","end":"21:00",'
            '"temperature_dc":200},{"id":"nuit","start":"21:00","end":"07:00",'
            '"temperature_dc":170}]}',
            "missing_field",
        )
        self._expect(
            '{"version":1,"slots":'
            + json.dumps(base["slots"], separators=(",", ":"))
            + ',"fallback":{}}',
            "missing_field",
        )

    def test_invalid_type_and_version(self):
        self._expect(
            '{"version":"1","slots":'
            + json.dumps(_mapping()["slots"], separators=(",", ":"))
            + ',"fallback":{"temperature_dc":170}}',
            "invalid_type",
        )
        self._expect(
            '{"version":1,"slots":[{"id":"jour","start":"07:00","end":"21:00",'
            '"temperature_dc":200.0},{"id":"nuit","start":"21:00","end":"07:00",'
            '"temperature_dc":170}],"fallback":{"temperature_dc":170}}',
            "invalid_type",
        )
        self._expect(
            '{"version":2,"slots":'
            + json.dumps(_mapping()["slots"], separators=(",", ":"))
            + ',"fallback":{"temperature_dc":170}}',
            "unsupported_version",
        )
        self._expect("[]", "invalid_type")

    def test_slot_count_slot_id_outside_mode_invalid_json_trailing(self):
        self._expect(
            '{"version":1,"slots":[{"id":"jour","start":"07:00","end":"21:00",'
            '"temperature_dc":200}],"fallback":{"temperature_dc":170}}',
            "slot_count",
        )
        self._expect(
            '{"version":1,"slots":[{"id":"jour","start":"07:00","end":"21:00",'
            '"temperature_dc":200},{"id":"nuit","start":"21:00","end":"07:00",'
            '"temperature_dc":170},{"id":"jour","start":"07:00","end":"21:00",'
            '"temperature_dc":200}],"fallback":{"temperature_dc":170}}',
            "slot_count",
        )
        self._expect(
            '{"version":1,"slots":[],"fallback":{"temperature_dc":170}}',
            "slot_count",
        )
        duo = _mapping()
        duo["slots"][1]["id"] = "jour"
        self._expect(json.dumps(duo), "slot_id")
        day = _mapping()
        day["slots"][0]["id"] = "day"
        self._expect(json.dumps(day), "slot_id")
        self._expect(_json_payload(outside="on"), "outside_mode")
        self._expect("", "invalid_json")
        self._expect("not json", "invalid_json")
        self._expect(EXPECTED_CANONICAL + " trailing", "invalid_json")

    def test_input_size_1536_ok_1537_too_large(self):
        base = EXPECTED_CANONICAL
        padded_ok = base + " " * (1536 - len(base))
        self.assertEqual(len(padded_ok.encode("utf-8")), 1536)
        parsed, error = schedule_mod.parse_schedule(padded_ok)
        self.assertIsNone(error)
        self.assertEqual(parsed, schedule_mod.Schedule.default())
        padded_too_large = base + " " * (1537 - len(base))
        self.assertEqual(len(padded_too_large.encode("utf-8")), 1537)
        self._expect(padded_too_large, "payload_too_large")
        # max_input_bytes explicite respecté.
        self._expect(base, "payload_too_large", max_input_bytes=100)

    def test_parse_schedule_never_raises_on_garbage(self):
        for value in (
            None,
            "",
            "{}",
            "{",
            "[]",
            b"\xff\xfe",
            123,
            [],
            "null",
            "true",
        ):
            with self.subTest(value=repr(value)):
                schedule, error = schedule_mod.parse_schedule(value)
                self.assertIsNone(schedule)
                self.assertIsInstance(error, str)
                self.assertTrue(error)


class ProductPublicationRulesTest(unittest.TestCase):
    def test_valid_publication_default_and_step_1_bounds(self):
        self.assertIsNone(schedule_mod.validate_publication(schedule_mod.Schedule.default()))
        for value in (170, 180, 190, 200, 210, 220, 230):
            with self.subTest(temp=value):
                sched = _sched(
                    jour=("07:00", "21:00", value),
                    nuit=("21:00", "07:00", value),
                    fallback=value,
                )
                self.assertIsNone(schedule_mod.validate_publication(sched))

    def test_out_of_range_and_step_tokens(self):
        for temp in (169, 231):
            with self.subTest(temp=temp):
                sched = _sched(fallback=temp)
                self.assertEqual(
                    schedule_mod.validate_publication(sched), "temperature_range"
                )
        # Hors bornes firmware (parse refuse déjà), et valeurs 171/205 hors pas.
        for temp in (171, 205, 229):
            with self.subTest(step=temp):
                sched = _sched(fallback=temp)
                self.assertEqual(
                    schedule_mod.validate_publication(sched), "temperature_step"
                )
        sched = _sched(jour=("07:00", "21:00", 205))
        self.assertEqual(
            schedule_mod.validate_publication(sched), "temperature_step"
        )

    def test_outside_mode_product_only_eco(self):
        self.assertEqual(
            schedule_mod.validate_publication(_sched(outside="off")),
            "outside_mode",
        )
        self.assertIsNone(schedule_mod.validate_publication(_sched(outside="eco")))

    def test_build_schedule_payload_raises_product_tokens(self):
        for mapping, token in (
            (_mapping(fallback=169), "temperature_range"),
            (_mapping(fallback=231), "temperature_range"),
            (_mapping(fallback=205), "temperature_step"),
            (_mapping(outside="off"), "outside_mode"),
            (_mapping(jour=("07:00", "21:00", 200), nuit=("20:00", "07:00", 170)), "overlap"),
        ):
            with self.subTest(token=token):
                with self.assertRaises(ValueError) as ctx:
                    schedule_mod.build_schedule_payload(mapping)
                self.assertIn(token, str(ctx.exception))

    def test_parse_accepts_two_slots_in_any_order_and_rejects_wrong_count(self):
        mapping = _mapping()
        mapping["slots"] = list(reversed(mapping["slots"]))
        parsed, error = schedule_mod.parse_schedule(json.dumps(mapping))
        self.assertIsNone(error)
        self.assertEqual(parsed, schedule_mod.Schedule.default())
        self.assertEqual(schedule_mod.canonicalize(parsed), EXPECTED_CANONICAL)


class FromMappingStrictTest(unittest.TestCase):
    def test_valid_mapping_and_roundtrip(self):
        sched, error = schedule_mod.from_mapping(DEFAULT_MAPPING)
        self.assertIsNone(error)
        self.assertEqual(sched.to_mapping(), DEFAULT_MAPPING)
        # outside optionnel défaut eco (parité firmware).
        mapping = _mapping()
        mapping.pop("outside")
        sched, error = schedule_mod.from_mapping(mapping)
        self.assertIsNone(error)
        self.assertEqual(sched.outside, "eco")

    def test_bool_and_float_rejected_as_invalid_type(self):
        for mutate in (
            lambda m: m.__setitem__("version", True),
            lambda m: m["slots"][0].__setitem__("temperature_dc", True),
            lambda m: m["slots"][0].__setitem__("temperature_dc", 200.0),
            lambda m: m["fallback"].__setitem__("temperature_dc", 170.0),
            lambda m: m["fallback"].__setitem__("temperature_dc", False),
            lambda m: m.__setitem__("slots", "not-a-list"),
        ):
            mapping = _mapping()
            mutate(mapping)
            with self.subTest(mapping=mapping):
                sched, error = schedule_mod.from_mapping(mapping)
                self.assertIsNone(sched)
                self.assertEqual(error, "invalid_type")

    def test_extra_and_missing_keys(self):
        extra_root = _mapping()
        extra_root["extra"] = 1
        self.assertEqual(schedule_mod.from_mapping(extra_root), (None, "unknown_field"))
        extra_slot = _mapping()
        extra_slot["slots"][0]["x"] = 1
        self.assertEqual(schedule_mod.from_mapping(extra_slot), (None, "unknown_field"))
        extra_fallback = _mapping()
        extra_fallback["fallback"]["x"] = 1
        self.assertEqual(schedule_mod.from_mapping(extra_fallback), (None, "unknown_field"))
        for key in ("version", "slots", "fallback"):
            missing = _mapping()
            missing.pop(key)
            with self.subTest(missing=key):
                sched, error = schedule_mod.from_mapping(missing)
                self.assertIsNone(sched)
                self.assertEqual(error, "missing_field")
        missing_slot = _mapping()
        missing_slot["slots"][0].pop("temperature_dc")
        self.assertEqual(schedule_mod.from_mapping(missing_slot), (None, "missing_field"))
        missing_fallback = _mapping()
        missing_fallback["fallback"] = {}
        self.assertEqual(schedule_mod.from_mapping(missing_fallback), (None, "missing_field"))

    def test_invalid_values_tokens(self):
        for bad in (None, {}, [], "x"):
            with self.subTest(bad=repr(bad)):
                sched, error = schedule_mod.from_mapping(bad)
                self.assertIsNone(sched)
                self.assertIsInstance(error, str)
                self.assertTrue(error)
        slot_bad_time = _mapping()
        slot_bad_time["slots"][0]["start"] = "7:00"
        self.assertEqual(schedule_mod.from_mapping(slot_bad_time), (None, "time_format"))
        slot_bad_id = _mapping()
        slot_bad_id["slots"][0]["id"] = "day"
        self.assertEqual(schedule_mod.from_mapping(slot_bad_id), (None, "slot_id"))
        dup_id = _mapping()
        dup_id["slots"][1]["id"] = "jour"
        self.assertEqual(schedule_mod.from_mapping(dup_id), (None, "slot_id"))
        slot_count = _mapping()
        slot_count["slots"] = slot_count["slots"][:1]
        self.assertEqual(schedule_mod.from_mapping(slot_count), (None, "slot_count"))
        overlap = _mapping(jour=("07:00", "21:00", 200), nuit=("20:00", "07:00", 170))
        self.assertEqual(schedule_mod.from_mapping(overlap), (None, "overlap"))
        dst = _mapping(nuit=("21:00", "02:30", 170))
        self.assertEqual(schedule_mod.from_mapping(dst), (None, "boundary_dst_gap"))
        unsafe = _mapping(jour=("03:30", "21:00", 200), nuit=("21:00", "03:30", 170))
        self.assertEqual(schedule_mod.from_mapping(unsafe), (None, "unsafe_ignition_time"))
        temp_low = _mapping(jour=("07:00", "21:00", 49))
        self.assertEqual(schedule_mod.from_mapping(temp_low), (None, "temperature_range"))
        temp_high = _mapping(fallback=351)
        self.assertEqual(schedule_mod.from_mapping(temp_high), (None, "temperature_range"))
        outside = _mapping(outside="on")
        self.assertEqual(schedule_mod.from_mapping(outside), (None, "outside_mode"))

    def test_from_mapping_never_raises(self):
        for bad in (None, 1, "x", [], {"version": 1}, object()):
            with self.subTest(bad=repr(bad)):
                result = schedule_mod.from_mapping(bad)
                self.assertEqual(len(result), 2)


class ExtractScheduleStateTest(unittest.TestCase):
    def test_valid_golden_payload(self):
        payload = _golden_schedule_state()
        extracted = schedule_mod.extract_schedule_state(payload)
        self.assertEqual(
            set(extracted),
            {
                "valid",
                "hash",
                "accepted_at",
                "schedule",
                "schedule_mapping",
                "error",
            },
        )
        self.assertIs(extracted["valid"], True)
        self.assertEqual(extracted["hash"], EXPECTED_HASH)
        self.assertEqual(extracted["accepted_at"], "2026-12-25T10:00:00Z")
        self.assertEqual(extracted["schedule"], schedule_mod.Schedule.default())
        self.assertEqual(extracted["schedule_mapping"], DEFAULT_MAPPING)
        self.assertIsNone(extracted["error"])
        # Accepte aussi le dict déjà parsé.
        dict_result = schedule_mod.extract_schedule_state(json.loads(payload))
        self.assertIs(dict_result["valid"], True)
        self.assertEqual(dict_result["hash"], EXPECTED_HASH)

    def test_valid_false_missing_and_corrupt(self):
        cases = golden_states()["topics"]["schedule/state"]["cases"]
        for name, reason in (
            ("valid_invalid_schedule_missing", "missing"),
            ("valid_invalid_schedule_corrupt", "corrupt"),
        ):
            payload = next(c for c in cases if c["name"] == name)["payload"]
            with self.subTest(reason=reason):
                extracted = schedule_mod.extract_schedule_state(payload)
                self.assertIs(extracted["valid"], False)
                self.assertIsNone(extracted["schedule"])
                self.assertIsNone(extracted["schedule_mapping"])
                self.assertEqual(extracted["error"], reason)

    def test_hash_mismatch_detected(self):
        envelope = json.loads(_golden_schedule_state())
        envelope["hash"] = "deadbeef"
        extracted = schedule_mod.extract_schedule_state(envelope)
        self.assertIs(extracted["valid"], False)
        self.assertIsNone(extracted["schedule"])
        self.assertEqual(extracted["error"], "hash_mismatch")

    def test_invalid_schedule_inside_valid_envelope(self):
        envelope = json.loads(_golden_schedule_state())
        envelope["schedule"] = _mapping(
            jour=("07:00", "21:00", 200), nuit=("20:00", "07:00", 170)
        )
        extracted = schedule_mod.extract_schedule_state(envelope)
        self.assertIs(extracted["valid"], False)
        self.assertIn("overlap", extracted["error"])

    def test_malformed_input_never_raises(self):
        for value in (None, "", "not json", "[]", 123, [], {}, {"valid": True}):
            with self.subTest(value=repr(value)):
                extracted = schedule_mod.extract_schedule_state(value)
                self.assertIs(extracted["valid"], False)
                self.assertIsNone(extracted["schedule"])
                self.assertIsInstance(extracted["error"], str)


class DiffPreviewSummarizeTest(unittest.TestCase):
    def test_diff_schedules_structured_changes(self):
        a = schedule_mod.Schedule.default()
        b = _sched(
            jour=("07:00", "21:00", 210),
            nuit=("22:00", "06:00", 170),
            fallback=180,
        )
        diff = schedule_mod.diff_schedules(a, b)
        self.assertIsInstance(diff, list)
        self.assertEqual(diff, schedule_mod.diff_schedules(a, b))
        for change in diff:
            self.assertEqual(set(change), {"slot", "field", "before", "after"})
        keys = {(c["slot"], c["field"]) for c in diff}
        self.assertIn(("jour", "temperature_dc"), keys)
        self.assertIn(("nuit", "start"), keys)
        self.assertIn(("nuit", "end"), keys)
        self.assertIn(("fallback", "temperature_dc"), keys)
        temp_change = next(
            c for c in diff if c["slot"] == "jour" and c["field"] == "temperature_dc"
        )
        self.assertEqual(temp_change["before"], 200)
        self.assertEqual(temp_change["after"], 210)
        self.assertEqual(schedule_mod.diff_schedules(a, a), [])

    def test_preview_24h_default_and_hole_overnight(self):
        default = schedule_mod.Schedule.default()
        preview = schedule_mod.preview_24h(default)
        self.assertTrue(preview)
        self.assertEqual(preview[0]["start_minute"], 0)
        self.assertEqual(preview[-1]["end_minute"], 1440)
        for previous, following in zip(preview, preview[1:]):
            self.assertEqual(previous["end_minute"], following["start_minute"])
        covered = sum(seg["end_minute"] - seg["start_minute"] for seg in preview)
        self.assertEqual(covered, 1440)
        for seg in preview:
            self.assertEqual(
                set(seg),
                {"start_minute", "end_minute", "slot", "temperature_dc"},
            )
            self.assertGreater(seg["end_minute"], seg["start_minute"])
        self.assertEqual(
            [(s["start_minute"], s["end_minute"], s["slot"], s["temperature_dc"]) for s in preview],
            [
                (0, 420, "nuit", 170),
                (420, 1260, "jour", 200),
                (1260, 1440, "nuit", 170),
            ],
        )
        # Trou autorisé + créneau nuit à cheval minuit : 24 h couvertes via fallback.
        hole = _sched(jour=("07:00", "20:00", 200), nuit=("22:00", "06:00", 170), fallback=180)
        preview_hole = schedule_mod.preview_24h(hole)
        self.assertEqual(preview_hole[0]["start_minute"], 0)
        self.assertEqual(preview_hole[-1]["end_minute"], 1440)
        for previous, following in zip(preview_hole, preview_hole[1:]):
            self.assertEqual(previous["end_minute"], following["start_minute"])
        self.assertEqual(
            sum(seg["end_minute"] - seg["start_minute"] for seg in preview_hole), 1440
        )
        slots = {seg["slot"] for seg in preview_hole}
        self.assertIn("fallback", slots)
        self.assertIn("jour", slots)
        self.assertIn("nuit", slots)
        # 06:00-07:00 est un trou à fallback 180 ; minuit est nuit 170.
        def _at(preview, minute):
            return next(
                s
                for s in preview
                if s["start_minute"] <= minute < s["end_minute"]
            )

        self.assertEqual(_at(preview_hole, 0)["slot"], "nuit")
        self.assertEqual(_at(preview_hole, 6 * 60 + 30)["slot"], "fallback")
        self.assertEqual(_at(preview_hole, 6 * 60 + 30)["temperature_dc"], 180)
        self.assertEqual(_at(preview_hole, 23 * 60)["slot"], "nuit")

    def test_summarize_contains_contract_fields(self):
        summary = schedule_mod.summarize(schedule_mod.Schedule.default())
        self.assertIsInstance(summary, dict)
        self.assertEqual(len(summary["slots"]), 2)
        fallback = summary["fallback"]
        self.assertTrue(fallback == 170 or fallback == {"temperature_dc": 170})
        self.assertEqual(summary["outside"], "eco")
        values = list(summary.values())
        self.assertIn(203, values)
        self.assertIn(EXPECTED_HASH, values)


class DraftStatePureTest(unittest.TestCase):
    def test_export_draft_state_strict_shape(self):
        default = schedule_mod.Schedule.default()
        exported = schedule_mod.export_draft_state(default)
        self.assertEqual(exported["v"], 1)
        self.assertEqual(exported["draft"], DEFAULT_MAPPING)
        self.assertEqual(exported["hash"], EXPECTED_HASH)
        self.assertIs(exported["applied"], False)
        self.assertIsNone(exported["source_hash"])
        self.assertIsNone(exported["updated_at"])
        custom = schedule_mod.export_draft_state(
            default,
            source_hash="deadbeef",
            updated_at="2026-12-26T10:00:00Z",
        )
        self.assertEqual(custom["source_hash"], "deadbeef")
        self.assertEqual(custom["updated_at"], "2026-12-26T10:00:00Z")
        self.assertIs(custom["applied"], False)

    def test_restore_draft_state_valid_and_json_roundtrip(self):
        default = schedule_mod.Schedule.default()
        exported = schedule_mod.export_draft_state(default)
        restored = schedule_mod.restore_draft_state(exported)
        self.assertIsNotNone(restored)
        self.assertIsInstance(restored, dict)
        raw = json.loads(json.dumps(exported))
        restored_json = schedule_mod.restore_draft_state(raw)
        self.assertIsNotNone(restored_json)
        # Le brouillon restauré est publiable et marqué non appliqué.
        draft_mapping = restored.get("draft") if isinstance(restored, dict) else None
        if draft_mapping is None:
            draft_mapping = restored.get("schedule_mapping")
        if draft_mapping is None:
            draft_mapping = restored.get("schedule")
        if isinstance(draft_mapping, dict):
            sched, error = schedule_mod.from_mapping(draft_mapping)
            self.assertIsNone(error)
            self.assertEqual(sched, default)
        elif draft_mapping is not None:
            self.assertEqual(draft_mapping, default)
        self.assertIs(restored.get("applied", False), False)

    def test_restore_draft_state_rejects_malformed_without_exception(self):
        base = schedule_mod.export_draft_state(schedule_mod.Schedule.default())
        cases = [None, {}, [], "x", 123, True]
        # v != 1 / mauvais type.
        for v in (0, 2, True, "1", None):
            bad = dict(base)
            bad["v"] = v
            cases.append(bad)
        # applied pas strictement False.
        for applied in (True, None, 0, "false"):
            bad = dict(base)
            bad["applied"] = applied
            cases.append(bad)
        missing_applied = dict(base)
        missing_applied.pop("applied")
        cases.append(missing_applied)
        # hash absent / incohérent.
        for h in (None, "", "deadbeef", 123):
            bad = dict(base)
            bad["hash"] = h
            cases.append(bad)
        missing_hash = dict(base)
        missing_hash.pop("hash")
        cases.append(missing_hash)
        # draft non publiable / non conforme.
        for draft in (
            None,
            [],
            _mapping(outside="off"),
            _mapping(fallback=205),
            _mapping(fallback=169),
            _mapping(jour=("07:00", "21:00", 200), nuit=("20:00", "07:00", 170)),
            _mapping(outside="on"),
        ):
            bad = dict(base)
            bad["draft"] = draft
            cases.append(bad)
        # Combinaison : hash recalculé valide mais draft altéré -> mismatch.
        tampered = json.loads(json.dumps(base))
        tampered["draft"]["fallback"]["temperature_dc"] = 180
        cases.append(tampered)
        for index, case in enumerate(cases):
            with self.subTest(case=index):
                result = schedule_mod.restore_draft_state(case)
                self.assertIsNone(result)

    def test_draft_diverges_hash_canonical_missing_invalid(self):
        default = schedule_mod.Schedule.default()
        esp_valid = schedule_mod.extract_schedule_state(_golden_schedule_state())
        self.assertIs(schedule_mod.draft_diverges(default, esp_valid), False)
        other = _sched(fallback=180)
        self.assertIs(schedule_mod.draft_diverges(other, esp_valid), True)
        # ESP absent / invalide / hash mismatch => divergence.
        for esp in (
            None,
            {},
            schedule_mod.extract_schedule_state({"version": 1, "valid": False, "reason": "missing"}),
            schedule_mod.extract_schedule_state({"version": 1, "valid": False, "reason": "corrupt"}),
            schedule_mod.extract_schedule_state(
                {**json.loads(_golden_schedule_state()), "hash": "deadbeef"}
            ),
        ):
            with self.subTest(esp=esp):
                self.assertIs(schedule_mod.draft_diverges(default, esp), True)
        # Brouillon absent => pas de divergence.
        self.assertIs(schedule_mod.draft_diverges(None, esp_valid), False)
        self.assertIs(schedule_mod.draft_diverges(None, None), False)


class SchedulePublishOutcomeTest(unittest.TestCase):
    def setUp(self):
        self.command = {
            "action": "publish_schedule",
            "hash": EXPECTED_HASH,
            "canonical": EXPECTED_CANONICAL,
            "id": "ord-20261226T143000-001",
            "suffix": "schedule/set",
        }
        self.state_envelope = {
            "version": 1,
            "valid": True,
            "hash": EXPECTED_HASH,
            "accepted_at": _iso(START_EPOCH + 1),
            "schedule": json.loads(json.dumps(DEFAULT_MAPPING)),
        }

    def _snapshot(
        self,
        *,
        status="validated",
        reason="",
        hash_value=EXPECTED_HASH,
        at=None,
        state=None,
        fresh=True,
        include_fresh=True,
        bridge_online=True,
    ):
        snapshot = {
            "bridge_online": bridge_online,
            "schedule_status": {
                "v": 1,
                "status": status,
                "reason": reason,
                "hash": hash_value,
                "at": _iso(START_EPOCH + 1) if at is None else at,
            },
            "schedule_state": (
                json.loads(json.dumps(self.state_envelope)) if state is None else state
            ),
        }
        if include_fresh:
            snapshot["fresh"] = fresh
        return snapshot

    def test_confirmed_validated_and_unchanged_fresh(self):
        for status in ("validated", "validated:unchanged"):
            with self.subTest(status=status):
                outcome = schedule_mod.schedule_publish_outcome(
                    self.command, self._snapshot(status=status), START_EPOCH
                )
                self.assertEqual(outcome, ("confirmed", status))

    def test_fresh_at_boundary_skew_5s(self):
        ok = self._snapshot(at=_iso(START_EPOCH - 5.0))
        self.assertEqual(
            schedule_mod.schedule_publish_outcome(self.command, ok, START_EPOCH),
            ("confirmed", "validated"),
        )
        too_old = self._snapshot(at=_iso(START_EPOCH - 5.01))
        self.assertEqual(
            schedule_mod.schedule_publish_outcome(self.command, too_old, START_EPOCH)[0],
            "pending",
        )
        future = self._snapshot(at=_iso(START_EPOCH + 30))
        self.assertEqual(
            schedule_mod.schedule_publish_outcome(self.command, future, START_EPOCH)[0],
            "confirmed",
        )

    def test_freshness_sources(self):
        snap_no_fresh = self._snapshot(include_fresh=False, bridge_online=True)
        self.assertEqual(
            schedule_mod.schedule_publish_outcome(
                self.command, snap_no_fresh, START_EPOCH
            )[0],
            "confirmed",
        )
        stale = self._snapshot(fresh=False, bridge_online=True)
        self.assertEqual(
            schedule_mod.schedule_publish_outcome(self.command, stale, START_EPOCH)[0],
            "pending",
        )

    def test_at_naive_missing_or_old_stays_pending(self):
        for at in (
            "2026-12-26T14:30:00",  # naïf sans offset
            "",
            None,
            "not-a-date",
            _iso(START_EPOCH - 60),
        ):
            with self.subTest(at=repr(at)):
                snap = self._snapshot()
                if at is None:
                    snap["schedule_status"].pop("at", None)
                else:
                    snap["schedule_status"]["at"] = at
                self.assertEqual(
                    schedule_mod.schedule_publish_outcome(
                        self.command, snap, START_EPOCH
                    )[0],
                    "pending",
                )

    def test_hash_or_state_mismatch_never_confirmed(self):
        cases = []
        # Hash status différent.
        cases.append(self._snapshot(hash_value="deadbeef"))
        # Schedule state invalide.
        state = json.loads(json.dumps(self.state_envelope))
        state["valid"] = False
        state["reason"] = "corrupt"
        cases.append(self._snapshot(state=state))
        # Hash état différent.
        state = json.loads(json.dumps(self.state_envelope))
        state["hash"] = "deadbeef"
        cases.append(self._snapshot(state=state))
        # Planning état différent (canonique différente), même hash d'enveloppe.
        state = json.loads(json.dumps(self.state_envelope))
        state["schedule"] = _mapping(fallback=180)
        cases.append(self._snapshot(state=state))
        for index, snap in enumerate(cases):
            with self.subTest(case=index):
                outcome = schedule_mod.schedule_publish_outcome(
                    self.command, snap, START_EPOCH
                )
                self.assertEqual(outcome[0], "pending")

    def test_restored_and_missing_state_stay_pending(self):
        for status in ("restored:bak", "pending", "", "validated:other"):
            with self.subTest(status=status):
                outcome = schedule_mod.schedule_publish_outcome(
                    self.command, self._snapshot(status=status), START_EPOCH
                )
                self.assertEqual(outcome[0], "pending")
        for snap in (
            {"fresh": True, "schedule_status": None, "schedule_state": self.state_envelope},
            {"fresh": True, "schedule_status": self._snapshot()["schedule_status"], "schedule_state": None},
            {},
        ):
            with self.subTest(snap=snap):
                self.assertEqual(
                    schedule_mod.schedule_publish_outcome(
                        self.command, snap, START_EPOCH
                    )[0],
                    "pending",
                )
        bad_command = dict(self.command)
        bad_command.pop("hash")
        self.assertEqual(
            schedule_mod.schedule_publish_outcome(
                bad_command, self._snapshot(), START_EPOCH
            )[0],
            "pending",
        )

    def test_rejected_status_or_reason_never_success(self):
        for status, reason in (
            ("rejected:overlap", "overlap"),
            ("rejected:temperature_range", "temperature_range"),
            ("validated", "rejected:overlap"),
        ):
            with self.subTest(status=status, reason=reason):
                snap = self._snapshot(status=status, reason=reason, hash_value="")
                outcome = schedule_mod.schedule_publish_outcome(
                    self.command, snap, START_EPOCH
                )
                self.assertEqual(outcome[0], "rejected")
                self.assertIn("rejected", outcome[1])
        # Overlap token présent dans la raison mappée.
        outcome = schedule_mod.schedule_publish_outcome(
            self.command,
            self._snapshot(status="rejected:overlap", reason="overlap", hash_value=""),
            START_EPOCH,
        )
        self.assertIn("overlap", outcome[1])


class RejectionMessageV2ParityTest(unittest.TestCase):
    FR_EXPECTED = {
        "invalid_json": "Refusé : programme illisible — ancien programme conservé",
        "duplicate_key": "Refusé : clé JSON dupliquée — ancien programme conservé",
        "unknown_field": "Refusé : champ inconnu — ancien programme conservé",
        "unsupported_version": "Refusé : version de programme non supportée — ancien programme conservé",
        "missing_field": "Refusé : champ manquant — ancien programme conservé",
        "invalid_type": "Refusé : type de champ invalide — ancien programme conservé",
        "slot_count": "Refusé : 2 créneaux requis — ancien programme conservé",
        "slot_id": "Refusé : identifiants de créneaux invalides — ancien programme conservé",
        "time_format": "Refusé : format d'heure invalide — ancien programme conservé",
        "zero_length": "Refusé : créneau de durée nulle — ancien programme conservé",
        "overlap": "Refusé : chevauchement — ancien programme conservé",
        "boundary_dst_gap": "Refusé : borne 02:00–02:59 interdite — ancien programme conservé",
        "unsafe_ignition_time": "Refusé : début Jour hors 04:00–12:00 — ancien programme conservé",
        "temperature_range": "Refusé : température hors 17–23 °C — ancien programme conservé",
        "outside_mode": "Refusé : mode hors créneau invalide — ancien programme conservé",
        "payload_too_large": "Refusé : programme trop grand",
        "schedule_too_large": "Refusé : programme trop grand",
        "write_in_flight": "Refusé : écriture en cours — réessayez",
        "busy": "Refusé : écriture en cours — réessayez",
        "store_failed": "Refusé : stockage poêle — ancien programme conservé",
        "authority": "Refusé : autorité — ancien programme conservé",
        "safe": "Refusé : mode safe — ancien programme conservé",
        "rejected": "Refusé : programme refusé — ancien programme conservé",
    }

    def test_french_messages_match_v2_script_exactly(self):
        for token, expected in self.FR_EXPECTED.items():
            with self.subTest(token=token):
                message = schedule_mod.schedule_rejection_message(token, "fr")
                self.assertEqual(message.strip(), expected)
                self.assertNotIn("c'est noté", message.casefold())

    def test_english_messages_non_empty_and_never_success(self):
        tokens = list(self.FR_EXPECTED) + ["temperature_step", "unknown_token_xyz"]
        for token in tokens:
            with self.subTest(token=token):
                message = schedule_mod.schedule_rejection_message(token, "en")
                self.assertIsInstance(message, str)
                self.assertTrue(message.strip())
                self.assertNotIn("c'est noté", message.casefold())
                self.assertNotIn("programme accepté", message.casefold())
                self.assertFalse(
                    message.casefold().startswith("programme accepté"),
                    message,
                )

    def test_generic_message_for_unknown_or_rejected_composite(self):
        generic = schedule_mod.schedule_rejection_message("totally_unknown", "fr")
        self.assertEqual(generic.strip(), "Non confirmé — Réessayer")
        en_generic = schedule_mod.schedule_rejection_message("totally_unknown", "en")
        self.assertTrue(en_generic.strip())
        # Statut composite rejected:overlap => message de refus explicite, jamais succès.
        composite = schedule_mod.schedule_rejection_message("rejected:overlap", "fr")
        self.assertIn("Refus", composite)
        self.assertNotIn("Programme accepté", composite)

    def test_new_temperature_step_token_has_fr_en_messages(self):
        for lang in ("fr", "en"):
            with self.subTest(lang=lang):
                message = schedule_mod.schedule_rejection_message(
                    "temperature_step", lang
                )
                self.assertTrue(message.strip())
                if lang == "fr":
                    self.assertIn("Refus", message)
                    self.assertNotIn("C'est noté", message)

    def test_fallback_language_and_non_string_token_never_raise(self):
        self.assertEqual(
            schedule_mod.schedule_rejection_message("overlap", "de").strip(),
            self.FR_EXPECTED["overlap"],
        )
        for token in (None, 123, "", "  "):
            with self.subTest(token=repr(token)):
                message = schedule_mod.schedule_rejection_message(token)
                self.assertTrue(message.strip())

    def test_schedule_module_is_pure_no_homeassistant_import(self):
        import ast

        path = PACKAGE_DIR / "schedule.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotEqual(node.module.split(".")[0], "homeassistant")


if __name__ == "__main__":
    unittest.main()
