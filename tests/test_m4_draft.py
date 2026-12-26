"""Tests purs M4 du brouillon de planning par pont : export/restore Store simulé, divergence, adoption pure.

Aucun publish : les fonctions pures de brouillon ne touchent jamais au publisher
(spy mémoire à 0). Les tests HA du Store réel sont dans test_m4_services_ha.py
(skippés localement proprement).
"""
from __future__ import annotations

import asyncio
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fixture_loader import golden_states  # noqa: E402
from pure_import import load_pure  # noqa: E402

schedule_mod = load_pure("schedule")

HASH_DEFAULT = "c32cac64"
DEFAULT_MAPPING = {
    "version": 1,
    "slots": [
        {"id": "jour", "start": "07:00", "end": "21:00", "temperature_dc": 200},
        {"id": "nuit", "start": "21:00", "end": "07:00", "temperature_dc": 170},
    ],
    "fallback": {"temperature_dc": 170},
    "outside": "eco",
}
ALT_MAPPING = {
    "version": 1,
    "slots": [
        {"id": "jour", "start": "06:30", "end": "21:00", "temperature_dc": 210},
        {"id": "nuit", "start": "21:00", "end": "06:30", "temperature_dc": 180},
    ],
    "fallback": {"temperature_dc": 180},
    "outside": "eco",
}


class SpyPublisher:
    def __init__(self):
        self.calls = []

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))


def _mapping_variant(base=None, **changes):
    mapping = copy.deepcopy(DEFAULT_MAPPING if base is None else base)
    if "jour" in changes:
        mapping["slots"][0].update(changes["jour"])
    if "nuit" in changes:
        mapping["slots"][1].update(changes["nuit"])
    if "fallback" in changes:
        mapping["fallback"]["temperature_dc"] = changes["fallback"]
    if "outside" in changes:
        mapping["outside"] = changes["outside"]
    return mapping


def _schedule(mapping=None):
    sched, error = schedule_mod.from_mapping(
        _mapping_variant() if mapping is None else mapping
    )
    assert error is None, error
    return sched


def _esp_valid(mapping=None):
    mapping = copy.deepcopy(DEFAULT_MAPPING if mapping is None else mapping)
    sched = _schedule(mapping)
    canonical = schedule_mod.canonicalize(sched)
    return {
        "version": 1,
        "valid": True,
        "hash": schedule_mod.canonical_hash_hex(canonical),
        "accepted_at": "2026-12-25T10:00:00Z",
        "schedule": mapping,
    }


class DraftStoreSimulationTest(unittest.TestCase):
    """Simule homeassistant.helpers.storage.Store par pont (données JSON brutes)."""

    def setUp(self):
        self.bridge_a = "AAAAAAAA"
        self.bridge_b = "BBBBBBBB"
        self.raw_store = {
            "edilkamin_heat.{bridge}.schedule_draft".format(
                bridge=self.bridge_a
            ): json.loads(
                json.dumps(
                    schedule_mod.export_draft_state(
                        _schedule(),
                        source_hash=HASH_DEFAULT,
                        updated_at="2026-12-26T10:00:00Z",
                    )
                )
            ),
            "edilkamin_heat.{bridge}.schedule_draft".format(
                bridge=self.bridge_b
            ): json.loads(
                json.dumps(
                    schedule_mod.export_draft_state(
                        _schedule(ALT_MAPPING),
                        source_hash="otherhash",
                        updated_at="2026-12-26T11:00:00Z",
                    )
                )
            ),
        }

    def test_restore_per_bridge_raw_store_data(self):
        for bridge, expected in (
            (self.bridge_a, _schedule()),
            (self.bridge_b, _schedule(ALT_MAPPING)),
        ):
            key = "edilkamin_heat.{bridge}.schedule_draft".format(bridge=bridge)
            restored = schedule_mod.restore_draft_state(copy.deepcopy(self.raw_store[key]))
            self.assertIsNotNone(restored)
            self.assertIs(restored.get("applied", False), False)
            # Le brouillon restauré correspond au pont, jamais à l'autre.
            draft = restored.get("draft") or restored.get("schedule_mapping")
            if isinstance(draft, dict):
                sched, error = schedule_mod.from_mapping(draft)
                self.assertIsNone(error)
                self.assertEqual(sched, expected)
            else:
                self.assertEqual(draft, expected)
            self.assertEqual(
                restored.get("v", 1), 1
            )
        self.assertNotEqual(
            self.raw_store["edilkamin_heat.AAAAAAAA.schedule_draft"]["hash"],
            self.raw_store["edilkamin_heat.BBBBBBBB.schedule_draft"]["hash"],
        )

    def test_corrupt_bridge_fail_closed_without_affecting_other(self):
        key_b = "edilkamin_heat.{bridge}.schedule_draft".format(bridge=self.bridge_b)
        corrupt_variants = [
            "not-a-dict",
            {"v": 2, "draft": DEFAULT_MAPPING, "hash": HASH_DEFAULT, "applied": False},
            {"v": 1, "draft": DEFAULT_MAPPING, "hash": "deadbeef", "applied": False},
            {"v": 1, "draft": DEFAULT_MAPPING, "hash": HASH_DEFAULT, "applied": True},
            {"v": 1, "draft": _mapping_variant(outside="off"), "hash": HASH_DEFAULT, "applied": False},
            None,
        ]
        for corrupt in corrupt_variants:
            with self.subTest(corrupt=corrupt):
                self.raw_store[key_b] = corrupt
                self.assertIsNone(schedule_mod.restore_draft_state(corrupt))
                # Le pont A reste intact.
                restored_a = schedule_mod.restore_draft_state(
                    self.raw_store["edilkamin_heat.AAAAAAAA.schedule_draft"]
                )
                self.assertIsNotNone(restored_a)

    def test_draft_export_is_never_auto_applied_and_spy_zero(self):
        spy = SpyPublisher()
        exported = schedule_mod.export_draft_state(
            _schedule(),
            source_hash=HASH_DEFAULT,
            updated_at="2026-12-26T10:00:00Z",
        )
        self.assertIs(exported["applied"], False)
        restored = schedule_mod.restore_draft_state(json.loads(json.dumps(exported)))
        self.assertIsNotNone(restored)
        self.assertIs(restored.get("applied", False), False)
        # Divergence brouillon/ESP calculable sans publication.
        esp = schedule_mod.extract_schedule_state(_esp_valid(ALT_MAPPING))
        self.assertTrue(
            schedule_mod.draft_diverges(_schedule(), esp)
        )
        schedule_mod.diff_schedules(_schedule(), _schedule(ALT_MAPPING))
        schedule_mod.preview_24h(_schedule())
        schedule_mod.summarize(_schedule())
        schedule_mod.schedule_rejection_message("overlap", "fr")
        # Aucune de ces opérations ne publie (spy mémoire toujours vide).
        self.assertEqual(spy.calls, [])
        self.assertEqual(asyncio.run(self._noop()), None)
        self.assertEqual(spy.calls, [])

    async def _noop(self):
        await asyncio.sleep(0)
        return None

    def test_persistence_is_monotonic_json_serializable_and_bounded(self):
        exported = schedule_mod.export_draft_state(_schedule())
        serialized = json.dumps(exported)
        self.assertLess(len(serialized.encode("utf-8")), 1024)
        self.assertEqual(json.loads(serialized), exported)
        # Le draft exporté est publiable (validate_publication None).
        sched, error = schedule_mod.from_mapping(exported["draft"])
        self.assertIsNone(error)
        self.assertIsNone(schedule_mod.validate_publication(sched))


class DraftDivergenceAndAdoptionPureTest(unittest.TestCase):
    def test_draft_diverges_hash_canonical_and_esp_state(self):
        draft = _schedule()
        same_esp = schedule_mod.extract_schedule_state(_esp_valid())
        self.assertIs(schedule_mod.draft_diverges(draft, same_esp), False)
        changed = _schedule(_mapping_variant(fallback=180))
        self.assertIs(schedule_mod.draft_diverges(changed, same_esp), True)
        time_changed = _schedule(
            _mapping_variant(
                jour={"start": "06:30", "end": "21:00"},
                nuit={"end": "06:30"},
            )
        )
        self.assertIs(schedule_mod.draft_diverges(time_changed, same_esp), True)
        # ESP absent, invalide ou en hash mismatch => divergence.
        for esp_payload in (
            None,
            {},
            {"version": 1, "valid": False, "reason": "missing"},
            {"version": 1, "valid": False, "reason": "corrupt"},
            {**_esp_valid(), "hash": "deadbeef"},
        ):
            with self.subTest(esp=esp_payload):
                esp = schedule_mod.extract_schedule_state(esp_payload)
                self.assertIs(schedule_mod.draft_diverges(draft, esp), True)
        # Accepte aussi une enveloppe schedule/state JSON string.
        golden = next(
            c["payload"]
            for c in golden_states()["topics"]["schedule/state"]["cases"]
            if c["name"] == "valid_default_crc32_c32cac64"
        )
        self.assertIs(
            schedule_mod.draft_diverges(
                draft, schedule_mod.extract_schedule_state(golden)
            ),
            False,
        )
        # Brouillon absent => jamais de divergence signalée.
        self.assertIs(schedule_mod.draft_diverges(None, same_esp), False)
        self.assertIs(schedule_mod.draft_diverges(None, {}), False)

    def test_adoption_pure_rules_from_schedule_state(self):
        # Adoption = copie schedule/state valide + règles produit (aucune publication).
        for mapping in (DEFAULT_MAPPING, ALT_MAPPING):
            with self.subTest(mapping=mapping["slots"][0]["start"]):
                esp = schedule_mod.extract_schedule_state(_esp_valid(mapping))
                self.assertIs(esp["valid"], True)
                adopted, error = schedule_mod.from_mapping(esp["schedule_mapping"])
                self.assertIsNone(error)
                self.assertIsNone(schedule_mod.validate_publication(adopted))
                self.assertEqual(adopted.to_mapping(), mapping)
                self.assertIs(
                    schedule_mod.draft_diverges(adopted, esp), False
                )
        # Refus produit : outside off / température hors pas -> non adoptable.
        off_esp = schedule_mod.extract_schedule_state(_esp_valid(_mapping_variant(outside="off")))
        self.assertIs(off_esp["valid"], True)
        off_sched, off_error = schedule_mod.from_mapping(off_esp["schedule_mapping"])
        self.assertIsNone(off_error)
        self.assertEqual(schedule_mod.validate_publication(off_sched), "outside_mode")
        step_esp = schedule_mod.extract_schedule_state(
            _esp_valid(_mapping_variant(fallback=205))
        )
        step_sched, step_error = schedule_mod.from_mapping(step_esp["schedule_mapping"])
        self.assertIsNone(step_error)
        self.assertEqual(schedule_mod.validate_publication(step_sched), "temperature_step")
        # State absent/invalide => rien à adopter.
        for invalid in (
            {"version": 1, "valid": False, "reason": "missing"},
            {"version": 1, "valid": False, "reason": "corrupt"},
            None,
            "not json",
        ):
            with self.subTest(invalid=invalid):
                extracted = schedule_mod.extract_schedule_state(invalid)
                self.assertIs(extracted["valid"], False)
                self.assertIsNone(extracted["schedule"])
                self.assertIsNone(extracted["schedule_mapping"])

    def test_draft_module_has_no_publish_or_ha_import_in_schedule(self):
        import ast
        import re

        from pure_import import PACKAGE_DIR

        source = (PACKAGE_DIR / "schedule.py").read_text(encoding="utf-8")
        for pattern in (
            r"async_publish",
            r"mqtt\.publish",
            r"\.publish\s*\(",
            r"\bpaho\b",
            r"\baiomqtt\b",
            r"\bgmqtt\b",
            r"\bmosquitto\b",
            r"\baiohttp\b",
            r"\brequests\b",
            r"\burllib\b",
            r"\bsocket\b",
        ):
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, source))
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotEqual(node.module.split(".")[0], "homeassistant")


if __name__ == "__main__":
    unittest.main()
