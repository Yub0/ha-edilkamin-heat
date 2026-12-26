"""Tests Home Assistant M3 : services gatés, rôles serveur, multi-pont, panneaux, diagnostics.

pytest + pytest-homeassistant (CI Python 3.14.2 / HA 2026.12.3). Skippés
proprement hors CI (homeassistant/pytest absents) pour ne pas casser la
découverte ``unittest`` locale. Aucun publish réel : spy mémoire uniquement.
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

    from custom_components.edilkamin_heat import panels
    from custom_components.edilkamin_heat.const import DOMAIN
    from custom_components.edilkamin_heat.diagnostics import (
        async_get_config_entry_diagnostics,
    )
    from ha_helpers import (
        DEFAULT_BRIDGE_ID,
        create_entry_via_flow,
        patch_probe,
        prepare_hass,
    )

    M3_SERVICES = {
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
    ADMIN_ONLY_SERVICES = {
        "set_capability_flags",
        "acknowledge_alert",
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
    PARENT_SERVICES = {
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

    def _install_command_store_fake(monkeypatch, seeded):
        """Remplace homeassistant.helpers.storage.Store par un faux en mémoire."""
        store_data = {key: copy.deepcopy(value) for key, value in seeded.items()}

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

        saved = []
        monkeypatch.setattr(storage, "Store", _FakeStore)
        return {"data": store_data, "saved": saved}

    async def test_m3_services_registered_exact_allowlist(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        services = hass.services.async_services().get(DOMAIN, {})
        assert set(services) == M3_SERVICES
        assert fake.publish_calls == []

    async def test_non_admin_and_system_refused_unauthorized_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        _fake_auth(hass, monkeypatch)
        runtime = entry.runtime_data
        # Remplace le publisher par un spy mémoire (aucun réseau).
        calls = []
        runtime.gateway.publisher = lambda *a, **k: calls.append((a, k))

        required_fields = {
            "acknowledge_alert": {"key": "alarm_active"},
            "set_maintenance": {"enabled": True},
            "schedule_save_draft": {"schedule": {}},
        }
        for service in sorted(ADMIN_ONLY_SERVICES):
            data = {"config_entry_id": entry.entry_id}
            data.update(required_fields.get(service, {}))
            for user_id in (None, "parent-1", "ghost"):
                with pytest.raises((Unauthorized, ServiceValidationError)):
                    await _call(hass, service, data, user_id=user_id)
        # system / anonyme refusé aussi sur les services parent (sauf stop si
        # documenté, mais ici service gaté observe/role : refus).
        for service in ("boost", "turn_on", "adjust", "set_profile"):
            with pytest.raises((Unauthorized, ServiceValidationError)):
                await _call(
                    hass,
                    service,
                    {"config_entry_id": entry.entry_id, "value": 21.0, "profile": "confort"},
                    user_id=None,
                )
        assert calls == []
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0

    async def test_admin_calls_refused_gates_locked_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        _fake_auth(hass, monkeypatch)
        runtime = entry.runtime_data
        calls = []
        runtime.gateway.publisher = lambda *a, **k: calls.append((a, k))
        assert runtime.gateway.flags.observe is True
        assert runtime.gateway.publishes == 0

        admin_calls = [
            ("safe", {"enabled": True, "confirmed": True}),
            ("reset_alarm", {"cause": "test", "confirmed": True}),
            ("set_authority", {"mode": "esp", "confirmed": True}),
            ("sync_time", {"epoch": 1767000000, "confirmed": True}),
            ("set_auto_ignite", {"enabled": True, "confirmed": True}),
            ("publish_schedule", {"confirmed": True}),
            ("set_maintenance", {"enabled": True}),
            ("reload_diagnostics", {}),
        ]
        for service, data in admin_calls:
            payload = {"config_entry_id": entry.entry_id}
            payload.update(data)
            with pytest.raises(ServiceValidationError) as excinfo:
                await _call(hass, service, payload, user_id="admin-1")
            text = str(excinfo.value)
            assert any(
                token in text
                for token in (
                    "observe_read_only",
                    "capability_locked_until_gates",
                    "auto_ignite_locked",
                    "capability_locked_until_m4",
                    "command_refused",
                )
            ), text
        assert calls == []
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0
        # Même si observe était forcé faux (test seulement), les gates live
        # restent verrouillées : refus capability_locked_until_gates, 0 publish.
        runtime.flags.observe = False
        runtime.gateway.flags = runtime.flags
        try:
            for service, data, user in (
                ("stop", {}, "parent-1"),
                ("safe", {"enabled": True, "confirmed": True}, "admin-1"),
                ("sync_time", {"epoch": 1767000000, "confirmed": True}, "admin-1"),
            ):
                with pytest.raises(ServiceValidationError) as excinfo:
                    await _call(
                        hass,
                        service,
                        {"config_entry_id": entry.entry_id, **data},
                        user_id=user,
                    )
                assert "capability_locked_until_gates" in str(excinfo.value)
            assert calls == []
            assert fake.publish_calls == []
            assert runtime.gateway.publishes == 0
        finally:
            runtime.flags.observe = True

    async def test_parent_actions_refused_by_default_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        _fake_auth(hass, monkeypatch)
        runtime = entry.runtime_data
        calls = []
        runtime.gateway.publisher = lambda *a, **k: calls.append((a, k))
        parent_calls = [
            ("stop", {}),
            ("boost", {"confirmed": True}),
            ("cancel_boost", {}),
            ("resume", {"confirmed": True}),
            ("turn_on", {"confirmed": True}),
            ("adjust", {"value": 21.0}),
            ("set_profile", {"profile": "confort"}),
            ("set_manual", {"value": 20.0, "confirmed": True}),
            ("return_to_program", {"confirmed": True}),
            ("enable_program", {"confirmed": True}),
            ("disable_program", {"confirmed": True}),
        ]
        for service, data in parent_calls:
            payload = {"config_entry_id": entry.entry_id}
            payload.update(data)
            with pytest.raises(ServiceValidationError):
                await _call(hass, service, payload, user_id="parent-1")
        assert calls == []
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0

    async def test_multi_bridge_requires_explicit_config_entry_id(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry_a = await create_entry_via_flow(hass, bridge_id="AAAAAAAA")
        entry_b = await create_entry_via_flow(hass, bridge_id="BBBBBBBB")
        _fake_auth(hass, monkeypatch)
        for service, data in (
            ("stop", {}),
            ("boost", {"confirmed": True}),
            ("safe", {"enabled": True, "confirmed": True}),
            ("sync_time", {"epoch": 1767000000, "confirmed": True}),
            ("set_capability_flags", {"observe": True}),
        ):
            with pytest.raises(ServiceValidationError) as excinfo:
                await _call(hass, service, data, user_id="admin-1")
            assert "config_entry_id" in str(excinfo.value)
        # Ciblage explicite d'une seule entrée : jamais les deux en silence.
        for entry in (entry_a, entry_b):
            with pytest.raises(ServiceValidationError):
                await _call(
                    hass,
                    "stop",
                    {"config_entry_id": entry.entry_id},
                    user_id="parent-1",
                )
        assert fake.publish_calls == []

    async def test_panels_runtime_flags_default_false_require_admin(
        hass: HomeAssistant, monkeypatch
    ):
        prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        specs = panels.panel_specs(
            DEFAULT_BRIDGE_ID,
            entry_id=entry.entry_id,
            parent_actions_enabled=False,
            admin_actions_enabled=False,
        )
        parent = next(s for s in specs if s["webcomponent_name"] == panels.PARENT_ELEMENT)
        admin = next(s for s in specs if s["webcomponent_name"] == panels.ADMIN_ELEMENT)
        assert parent["require_admin"] is False
        assert admin["require_admin"] is True
        for spec in (parent, admin):
            assert spec["config"].get("parent_actions_enabled") is False
            assert spec["config"].get("admin_actions_enabled") is False
            assert spec["config"].get("admin_planning_enabled") is False
            assert spec["config"].get("entry_id") == entry.entry_id
            assert spec["config"].get("bridge_id") == DEFAULT_BRIDGE_ID

    async def test_diagnostics_redacted_gates_commands_counters(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(
            hass,
            bridge_id=DEFAULT_BRIDGE_ID,
            options_input={
                "contact_name": "Maman Secret",
                "contact_phone": "0601020304",
                "notify_service": "notify.mobile_app_secret",
            },
        )
        data = await async_get_config_entry_diagnostics(hass, entry)
        blob = json.dumps(data, default=str).lower()
        for secret in ("maman secret", "0601020304", "notify.mobile_app_secret"):
            assert secret not in blob
        serialized = json.dumps(data, default=str)
        # Les nouvelles sections M3 sont présentes et caviardées.
        assert "gates" in serialized.lower() or "locked_capabilities" in serialized
        assert "recent_commands" in serialized or "commands" in serialized.lower()
        assert "uncertain_locked" in serialized
        assert "counters" in data
        assert data["counters"]["publishes"] == 0
        assert fake.publish_calls == []

    async def test_observe_zero_publish_zero_notify(hass: HomeAssistant, monkeypatch):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(
            hass,
            bridge_id=DEFAULT_BRIDGE_ID,
            options_input={"alerts": True},
        )
        _fake_auth(hass, monkeypatch)
        notify_calls = []

        async def _spy_notify(call):
            notify_calls.append(call)

        hass.services.async_register("notify", "spy", _spy_notify)
        for service, data in (
            ("stop", {}),
            ("boost", {"confirmed": True}),
            ("safe", {"enabled": True, "confirmed": True}),
        ):
            payload = {"config_entry_id": entry.entry_id}
            payload.update(data)
            with pytest.raises((Unauthorized, ServiceValidationError)):
                await _call(hass, service, payload, user_id="parent-1")
        await hass.async_block_till_done()
        assert fake.publish_calls == []
        assert notify_calls == []
        assert entry.runtime_data.gateway.publishes == 0
        assert entry.runtime_data.flags.observe is True
        assert entry.runtime_data.flags.auto_ignite is False


    async def test_command_uncertain_store_loaded_written_diagnostics_redacted(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        command_key = "edilkamin_heat.{bridge}.command".format(
            bridge=DEFAULT_BRIDGE_ID
        )
        store = _install_command_store_fake(
            monkeypatch,
            {
                command_key: {
                    "v": 1,
                    "uncertain_locked": True,
                    "pending": [
                        {
                            "id": "ord-20261226T143000-001",
                            "action": "boost",
                            "payload": "SECRET_PENDING_PAYLOAD",
                        }
                    ],
                    "secret": "STORE_SECRET",
                }
            },
        )
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        runtime = entry.runtime_data
        gateway = runtime.gateway
        coordinator = runtime.coordinator
        # Le verrou incertain est restauré depuis Store sans rejeu ni publish.
        assert gateway.uncertain_locked is True
        assert gateway.export_state()["uncertain_locked"] is True
        assert coordinator.command_state_persisted is True
        assert gateway.publishes == 0
        assert fake.publish_calls == []
        assert store["saved"] == []

        diagnostics = await async_get_config_entry_diagnostics(hass, entry)
        assert diagnostics["commands"]["uncertain_locked"] is True
        assert diagnostics["commands"]["persisted"] is True
        assert diagnostics["commands"]["uncertain_state_store"] is True
        assert diagnostics["counters"]["uncertain_locked"] is True
        blob = json.dumps(diagnostics, default=str)
        assert "SECRET_PENDING_PAYLOAD" not in blob
        assert "STORE_SECRET" not in blob
        assert fake.publish_calls == []

        # Toute transition du verrou écrit l'état minimal dans le Store du pont.
        restored_clear = gateway.restore_state(
            {
                "uncertain_locked": False,
                "pending": [
                    {
                        "id": "ord-20261226T143000-002",
                        "action": "boost",
                        "payload": "SECRET_PENDING_PAYLOAD",
                    }
                ],
            }
        )
        assert restored_clear is False
        await hass.async_block_till_done()
        assert store["saved"], "aucune écriture du Store sur changement du verrou"
        key, saved_state = store["saved"][-1]
        assert key == command_key
        assert saved_state["uncertain_locked"] is False
        assert "pending" not in saved_state
        assert "SECRET_PENDING_PAYLOAD" not in json.dumps(saved_state)
        assert "STORE_SECRET" not in json.dumps(saved_state)
        assert gateway.publishes == 0
        assert fake.publish_calls == []

        # Re-verrouillage puis unload : flush final du Store, 0 publish.
        assert gateway.restore_state({"uncertain_locked": True}) is True
        await hass.async_block_till_done()
        assert store["saved"][-1][1]["uncertain_locked"] is True
        assert await hass.config_entries.async_unload(entry.entry_id) is True
        await hass.async_block_till_done()
        assert store["saved"][-1][0] == command_key
        assert store["saved"][-1][1]["uncertain_locked"] is True
        assert gateway.publishes == 0
        assert fake.publish_calls == []

    async def test_command_state_store_is_per_bridge(hass: HomeAssistant, monkeypatch):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        key_a = "edilkamin_heat.AAAAAAAA.command"
        key_b = "edilkamin_heat.BBBBBBBB.command"
        store = _install_command_store_fake(
            monkeypatch,
            {
                key_a: {"uncertain_locked": True},
                key_b: {"uncertain_locked": False},
            },
        )
        entry_a = await create_entry_via_flow(hass, bridge_id="AAAAAAAA")
        entry_b = await create_entry_via_flow(hass, bridge_id="BBBBBBBB")
        assert entry_a.runtime_data.gateway.uncertain_locked is True
        assert entry_b.runtime_data.gateway.uncertain_locked is False
        assert entry_a.runtime_data.coordinator.command_state_persisted is True
        assert entry_b.runtime_data.coordinator.command_state_persisted is True
        assert store["saved"] == []
        # Le déverrouillage de A n'écrit que la clé A, jamais celle de B.
        assert entry_a.runtime_data.gateway.restore_state(
            {"uncertain_locked": False}
        ) is False
        await hass.async_block_till_done()
        assert store["saved"]
        assert store["saved"][-1][0] == key_a
        assert store["saved"][-1][1]["uncertain_locked"] is False
        assert entry_b.runtime_data.gateway.uncertain_locked is False
        assert fake.publish_calls == []
        assert entry_a.runtime_data.gateway.publishes == 0
        assert entry_b.runtime_data.gateway.publishes == 0


if __name__ == "__main__":
    unittest.main()
