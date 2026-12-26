"""Tests Home Assistant M4 : services planning admin, 0 publish par défaut, brouillon/adoption, multi-pont.

pytest + pytest-homeassistant (CI Python 3.14.2 / HA 2026.12.3). Skippés
proprement hors CI (homeassistant/pytest absents) pour ne pas casser la
découverte ``unittest`` locale. Aucun réseau, aucun broker : faux MQTT mémoire
et SpyPublisher en mémoire uniquement.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
INTEGRATION_ROOT = TESTS_DIR.parent
for _path in (str(INTEGRATION_ROOT), str(TESTS_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from ha_guard import HAS_HA, SKIP_REASON  # noqa: E402

if not HAS_HA:

    class TestRequiresHomeAssistant(unittest.TestCase):
        @unittest.skip(SKIP_REASON)
        def test_requires_homeassistant(self):
            self.assertTrue(True)

else:
    import copy
    import json
    from types import SimpleNamespace

    import pytest

    import homeassistant.helpers.storage as storage
    from homeassistant.core import Context, HomeAssistant
    from homeassistant.exceptions import ServiceValidationError, Unauthorized

    from custom_components.edilkamin_heat.const import DOMAIN
    from custom_components.edilkamin_heat.diagnostics import (
        async_get_config_entry_diagnostics,
    )
    from custom_components.edilkamin_heat.protocol import topic
    from ha_helpers import (
        DEFAULT_BRIDGE_ID,
        create_entry_via_flow,
        patch_probe,
        prepare_hass,
    )

    M4_SERVICES = {
        "set_capability_flags",
        "acknowledge_alert",
        "stop",
        "boost",
        "cancel_boost",
        "resume",
        "turn_on",
        "adjust",
        "set_profile",
        "set_manual",
        "return_to_program",
        "enable_program",
        "disable_program",
        "safe",
        "reset_alarm",
        "set_authority",
        "sync_time",
        "reload_diagnostics",
        "set_maintenance",
        "set_auto_ignite",
        "publish_schedule",
        "schedule_save_draft",
        "adopt_schedule",
    }
    M4_ADMIN_SERVICES = {
        "publish_schedule",
        "schedule_save_draft",
        "adopt_schedule",
    }
    DEFAULT_SCHEDULE = {
        "version": 1,
        "slots": [
            {"id": "jour", "start": "07:00", "end": "21:00", "temperature_dc": 200},
            {"id": "nuit", "start": "21:00", "end": "07:00", "temperature_dc": 170},
        ],
        "fallback": {"temperature_dc": 170},
        "outside": "eco",
    }
    ALT_SCHEDULE = {
        "version": 1,
        "slots": [
            {"id": "jour", "start": "06:30", "end": "21:00", "temperature_dc": 210},
            {"id": "nuit", "start": "21:00", "end": "06:30", "temperature_dc": 180},
        ],
        "fallback": {"temperature_dc": 180},
        "outside": "eco",
    }

    def _fake_auth(hass, monkeypatch):
        async def _fake_get_user(user_id):
            if user_id == "admin-1":
                return SimpleNamespace(id=user_id, is_admin=True)
            if user_id == "parent-1":
                return SimpleNamespace(id=user_id, is_admin=False)
            return None

        monkeypatch.setattr(hass.auth, "async_get_user", _fake_get_user)

    async def _call(hass, service, data=None, user_id=None):
        context = Context(user_id=user_id) if user_id is not None else Context()
        await hass.services.async_call(
            DOMAIN,
            service,
            data or {},
            blocking=True,
            context=context,
        )

    def _spy_publisher(runtime):
        calls = []

        def _publisher(*args, **kwargs):
            calls.append((args, kwargs))

        runtime.gateway.publisher = _publisher
        return calls

    def _install_store_fake(monkeypatch, seeded=None):
        store_data = {
            key: copy.deepcopy(value) for key, value in (seeded or {}).items()
        }
        saved = []

        class _FakeStore:
            def __init__(self, hass, version, key, *args, **kwargs):
                self.hass = hass
                self.version = version
                self.key = key
                self.load_calls = 0
                self.save_calls = 0

            async def async_load(self):
                self.load_calls += 1
                value = store_data.get(self.key)
                return copy.deepcopy(value)

            async def async_save(self, data):
                self.save_calls += 1
                saved.append((self.key, copy.deepcopy(data)))
                store_data[self.key] = copy.deepcopy(data)

            async def async_remove(self):
                store_data.pop(self.key, None)

        monkeypatch.setattr(storage, "Store", _FakeStore)
        try:
            import custom_components.edilkamin_heat.coordinator as coordinator_mod

            if hasattr(coordinator_mod, "Store"):
                monkeypatch.setattr(coordinator_mod, "Store", _FakeStore)
        except Exception:  # pragma: no cover - defensive
            pass
        return {"data": store_data, "saved": saved}

    def _schedule_state_payload(mapping=None, valid=True, hash_value="c32cac64"):
        if not valid:
            return json.dumps(
                {"version": 1, "valid": False, "reason": "missing"},
                separators=(",", ":"),
            )
        return json.dumps(
            {
                "version": 1,
                "valid": True,
                "hash": hash_value,
                "accepted_at": "2026-12-25T10:00:00Z",
                "schedule": DEFAULT_SCHEDULE if mapping is None else mapping,
            },
            separators=(",", ":"),
        )

    def _journal_events(coordinator):
        journal = getattr(coordinator, "journal", None)
        if journal is None:
            return []
        return list(journal)

    async def test_m4_services_registered_exact_allowlist(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        services = hass.services.async_services().get(DOMAIN, {})
        assert set(services) == M4_SERVICES
        assert M4_ADMIN_SERVICES <= set(services)
        assert fake.publish_calls == []
        assert entry.runtime_data.gateway.publishes == 0

    async def test_publish_schedule_non_admin_system_parent_unauthorized_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        _fake_auth(hass, monkeypatch)
        runtime = entry.runtime_data
        calls = _spy_publisher(runtime)
        data = {
            "config_entry_id": entry.entry_id,
            "confirmed": True,
            "schedule": copy.deepcopy(DEFAULT_SCHEDULE),
        }
        for user_id in (None, "parent-1", "ghost"):
            with pytest.raises(Unauthorized):
                await _call(hass, "publish_schedule", data, user_id=user_id)
        # Services locaux M4 également admin strict.
        for service, payload in (
            ("schedule_save_draft", {"schedule": copy.deepcopy(DEFAULT_SCHEDULE)}),
            ("adopt_schedule", {}),
        ):
            for user_id in (None, "parent-1", "ghost"):
                with pytest.raises(Unauthorized):
                    await _call(
                        hass,
                        service,
                        {"config_entry_id": entry.entry_id, **payload},
                        user_id=user_id,
                    )
        assert calls == []
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0

    async def test_publish_schedule_admin_confirm_required_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        _fake_auth(hass, monkeypatch)
        runtime = entry.runtime_data
        calls = _spy_publisher(runtime)
        for confirmed in (False, "true", 1, None):
            data = {
                "config_entry_id": entry.entry_id,
                "confirmed": confirmed,
                "schedule": copy.deepcopy(DEFAULT_SCHEDULE),
            }
            if confirmed is None:
                data.pop("confirmed")
            with pytest.raises(ServiceValidationError) as excinfo:
                await _call(hass, "publish_schedule", data, user_id="admin-1")
            assert "confirm_required" in str(excinfo.value)
        assert calls == []
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0

    async def test_publish_schedule_admin_live_gates_observe_refused_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        _fake_auth(hass, monkeypatch)
        runtime = entry.runtime_data
        calls = _spy_publisher(runtime)
        assert runtime.flags.observe is True
        assert runtime.gateway.gates.m4_planning_ready() is False
        data = {
            "config_entry_id": entry.entry_id,
            "confirmed": True,
            "schedule": copy.deepcopy(DEFAULT_SCHEDULE),
        }
        with pytest.raises(ServiceValidationError) as excinfo:
            await _call(hass, "publish_schedule", data, user_id="admin-1")
        text = str(excinfo.value)
        assert any(
            token in text
            for token in (
                "observe_read_only",
                "capability_locked_until_gates",
                "capability_locked_until_m4",
            )
        ), text
        assert calls == []
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0
        # Même observe forcé faux (test seulement) : gates live verrouillées.
        runtime.flags.observe = False
        runtime.gateway.flags = runtime.flags
        try:
            with pytest.raises(ServiceValidationError) as excinfo:
                await _call(hass, "publish_schedule", data, user_id="admin-1")
            assert "capability_locked_until_gates" in str(excinfo.value)
            assert calls == []
            assert fake.publish_calls == []
            assert runtime.gateway.publishes == 0
        finally:
            runtime.flags.observe = True
            runtime.gateway.flags = runtime.flags

    async def test_schedule_save_draft_admin_local_observe_ok_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        store = _install_store_fake(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        _fake_auth(hass, monkeypatch)
        runtime = entry.runtime_data
        calls = _spy_publisher(runtime)
        # Édition locale du brouillon autorisée en observe/shadow, 0 publish.
        await _call(
            hass,
            "schedule_save_draft",
            {
                "config_entry_id": entry.entry_id,
                "schedule": copy.deepcopy(DEFAULT_SCHEDULE),
            },
            user_id="admin-1",
        )
        await hass.async_block_till_done()
        key = "edilkamin_heat.{bridge}.schedule_draft".format(
            bridge=DEFAULT_BRIDGE_ID
        )
        assert any(saved_key == key for saved_key, _data in store["saved"]), store
        saved = next(data for saved_key, data in store["saved"] if saved_key == key)
        assert saved["v"] == 1
        assert saved["hash"] == "c32cac64"
        assert saved["applied"] is False
        events = _journal_events(runtime.coordinator)
        assert any("schedule_draft_saved" in repr(event) for event in events), events
        assert calls == []
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0
        # Brouillon invalide : refus strict, 0 publish, aucune écriture Store.
        saved_count = len(store["saved"])
        invalid = copy.deepcopy(DEFAULT_SCHEDULE)
        invalid["slots"][0]["start"] = "21:00"
        invalid["slots"][0]["end"] = "20:00"  # chevauche nuit 21:00-07:00
        with pytest.raises(ServiceValidationError) as excinfo:
            await _call(
                hass,
                "schedule_save_draft",
                {"config_entry_id": entry.entry_id, "schedule": invalid},
                user_id="admin-1",
            )
        assert "invalid_schedule" in str(excinfo.value)
        await hass.async_block_till_done()
        assert len(store["saved"]) == saved_count
        assert calls == []
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0

    async def test_adopt_schedule_admin_local_from_schedule_state_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        store = _install_store_fake(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        _fake_auth(hass, monkeypatch)
        runtime = entry.runtime_data
        calls = _spy_publisher(runtime)
        # State ESP invalide/absent => adoption refusée, 0 publish.
        with pytest.raises(ServiceValidationError) as excinfo:
            await _call(
                hass,
                "adopt_schedule",
                {"config_entry_id": entry.entry_id},
                user_id="admin-1",
            )
        assert "schedule_state_invalid" in str(excinfo.value)
        # State ESP valide => copie dans le brouillon, jamais d'écriture poêle.
        delivered = fake.feed(
            topic(DEFAULT_BRIDGE_ID, "schedule/state"),
            _schedule_state_payload(DEFAULT_SCHEDULE),
        )
        assert delivered == 1
        await hass.async_block_till_done()
        await _call(
            hass,
            "adopt_schedule",
            {"config_entry_id": entry.entry_id},
            user_id="admin-1",
        )
        await hass.async_block_till_done()
        key = "edilkamin_heat.{bridge}.schedule_draft".format(
            bridge=DEFAULT_BRIDGE_ID
        )
        assert any(saved_key == key for saved_key, _data in store["saved"]), store
        saved = next(data for saved_key, data in store["saved"] if saved_key == key)
        assert saved["hash"] == "c32cac64"
        assert saved["draft"]["slots"] == DEFAULT_SCHEDULE["slots"]
        assert saved["applied"] is False
        events = _journal_events(runtime.coordinator)
        assert any("schedule_adopted" in repr(event) for event in events), events
        assert calls == []
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0

    async def test_m4_services_multi_bridge_requires_config_entry_id(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        store = _install_store_fake(monkeypatch)
        entry_a = await create_entry_via_flow(hass, bridge_id="AAAAAAAA")
        entry_b = await create_entry_via_flow(hass, bridge_id="BBBBBBBB")
        _fake_auth(hass, monkeypatch)
        calls_a = _spy_publisher(entry_a.runtime_data)
        calls_b = _spy_publisher(entry_b.runtime_data)
        for service, payload in (
            (
                "publish_schedule",
                {"confirmed": True, "schedule": copy.deepcopy(DEFAULT_SCHEDULE)},
            ),
            ("schedule_save_draft", {"schedule": copy.deepcopy(DEFAULT_SCHEDULE)}),
            ("adopt_schedule", {}),
        ):
            with pytest.raises(ServiceValidationError) as excinfo:
                await _call(hass, service, payload, user_id="admin-1")
            assert "config_entry_id_required" in str(excinfo.value), str(excinfo.value)
            with pytest.raises(ServiceValidationError) as excinfo:
                await _call(
                    hass,
                    service,
                    {"config_entry_id": "unknown-entry", **payload},
                    user_id="admin-1",
                )
            assert "no_matching_config_entry" in str(excinfo.value)
        # Sauvegarde ciblée A : une seule clé A écrite, jamais B.
        saved_before = len(store["saved"])
        await _call(
            hass,
            "schedule_save_draft",
            {
                "config_entry_id": entry_a.entry_id,
                "schedule": copy.deepcopy(ALT_SCHEDULE),
            },
            user_id="admin-1",
        )
        await hass.async_block_till_done()
        new_saves = store["saved"][saved_before:]
        assert new_saves, store
        assert all(
            saved_key == "edilkamin_heat.AAAAAAAA.schedule_draft"
            for saved_key, _data in new_saves
        ), new_saves
        assert calls_a == []
        assert calls_b == []
        assert fake.publish_calls == []
        assert entry_a.runtime_data.gateway.publishes == 0
        assert entry_b.runtime_data.gateway.publishes == 0

    async def test_diagnostics_schedule_section_redacted_bounded_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        _install_store_fake(monkeypatch)
        entry = await create_entry_via_flow(
            hass,
            bridge_id=DEFAULT_BRIDGE_ID,
            options_input={
                "contact_name": "Maman Secret",
                "contact_phone": "0601020304",
                "notify_service": "notify.mobile_app_secret",
            },
        )
        _fake_auth(hass, monkeypatch)
        runtime = entry.runtime_data
        calls = _spy_publisher(runtime)
        fake.feed(
            topic(DEFAULT_BRIDGE_ID, "schedule/state"),
            _schedule_state_payload(DEFAULT_SCHEDULE),
        )
        await hass.async_block_till_done()
        await _call(
            hass,
            "schedule_save_draft",
            {
                "config_entry_id": entry.entry_id,
                "schedule": copy.deepcopy(ALT_SCHEDULE),
            },
            user_id="admin-1",
        )
        await hass.async_block_till_done()
        diagnostics = await async_get_config_entry_diagnostics(hass, entry)
        blob = json.dumps(diagnostics, default=str).lower()
        for secret in ("maman secret", "0601020304", "notify.mobile_app_secret"):
            assert secret not in blob
        assert diagnostics["counters"]["publishes"] == 0
        serialized = json.dumps(diagnostics, default=str)
        assert len(serialized.encode("utf-8")) <= 32768
        assert "schedule" in diagnostics
        schedule_section = diagnostics["schedule"]
        schedule_blob = json.dumps(schedule_section, default=str)
        for needle in (
            "valid",
            "hash",
            "accepted_at",
            "applied",
            "diverges",
            "persisted",
            "m4_planning_validated",
            "m4_ready",
            "admin_planning",
            "lock_reason",
        ):
            assert needle in schedule_blob, f"diagnostics.schedule sans {needle}"
        assert "c32cac64" in schedule_blob
        assert calls == []
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0
        # Aucun secret ni payload brut de commande dans la section schedule.
        assert "maman secret" not in schedule_blob.lower()
        assert "0601020304" not in schedule_blob


if __name__ == "__main__":
    unittest.main()
