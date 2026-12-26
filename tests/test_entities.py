"""Tests HA des entités lecture seule, device, noms FR, stale/âge et service admin.

pytest + pytest-homeassistant. Skippés proprement hors CI (homeassistant/pytest
absents) pour ne pas casser la découverte ``unittest`` locale. Spy publish = 0.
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
    import json
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace

    import pytest

    from homeassistant.core import Context, HomeAssistant
    from homeassistant.exceptions import ServiceValidationError, Unauthorized
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers import entity_registry as er

    from custom_components.edilkamin_heat.const import (
        CONF_FLAGS,
        DOMAIN,
        INTEGRATION_VERSION,
        MANUFACTURER,
        SERVICE_ACKNOWLEDGE_ALERT,
        SERVICE_SET_CAPABILITY_FLAGS,
    )
    from custom_components.edilkamin_heat.protocol import topic
    from fixture_loader import golden_states
    from ha_helpers import (
        DEFAULT_BRIDGE_ID,
        DEFAULT_NAME,
        create_entry_via_flow,
        patch_probe,
        prepare_hass,
    )

    SENSOR_KEYS = {
        "heating_state",
        "target_temperature",
        "override_mode",
        "active_slot",
        "next_action",
        "schedule_status",
        "schedule_hash",
        "schedule_accepted_at",
        "override_until",
        "authority_mode",
        "auto_ignite",
        "time_valid",
        "time_source",
        "time_last_sync",
        "last_result",
        "planner_state",
        "last_command",
        "planner_ignition_count_today",
        "planner_double_writer_count",
        "planner_boot",
        "bridge_last_seen",
        "firmware_version",
        "bridge_alert",
        "active_alerts",
    }
    BINARY_KEYS = {
        "bridge_online",
        "stove_reachable",
        "heating_expected",
        "uncertain",
        "alarm_active",
        "schedule_valid",
        "draft_divergent",
        "maintenance",
        "safe_active",
        "planner_suspended",
        "alert_active",
        "alert_p1_active",
    }
    SWITCH_KEYS = {"observation_mode"}
    FORBIDDEN_DOMAINS = {
        "climate",
        "number",
        "time",
        "select",
        "button",
        "fan",
        "water_heater",
    }

    def _fr_translations():
        path = (
            INTEGRATION_ROOT
            / "custom_components"
            / "edilkamin_heat"
            / "translations"
            / "fr.json"
        )
        return json.loads(path.read_text(encoding="utf-8"))

    def _entries(hass: HomeAssistant, entry):
        registry = er.async_get(hass)
        return er.async_entries_for_config_entry(registry, entry.entry_id)

    def _by_key(hass: HomeAssistant, entry):
        prefix = "edilkamin_heat_{bridge}_".format(
            bridge=entry.runtime_data.bridge_id
        )
        return {
            reg.unique_id[len(prefix) :]: reg for reg in _entries(hass, entry)
        }

    async def test_entities_read_only_unique_ids_domains_and_device(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        registry_entries = _entries(hass, entry)
        domains = {reg.domain for reg in registry_entries}
        assert domains == {"sensor", "binary_sensor", "switch"}
        assert domains.isdisjoint(FORBIDDEN_DOMAINS)
        switch_entries = [reg for reg in registry_entries if reg.domain == "switch"]
        assert len(switch_entries) == 1
        assert switch_entries[0].unique_id.endswith("_observation_mode")
        assert len(registry_entries) == 37

        prefix = "edilkamin_heat_{bridge}_".format(bridge=DEFAULT_BRIDGE_ID)
        unique_ids = [reg.unique_id for reg in registry_entries]
        assert len(unique_ids) == len(set(unique_ids))
        for reg in registry_entries:
            assert reg.unique_id.startswith(prefix), reg.unique_id
            assert reg.platform == DOMAIN
            # Aucune collision avec la discovery firmware legacy.
            assert not reg.unique_id.startswith(f"{DEFAULT_BRIDGE_ID}_edilkamin_")
        keys = {reg.unique_id[len(prefix) :] for reg in registry_entries}
        assert SENSOR_KEYS <= keys
        assert BINARY_KEYS <= keys
        assert SWITCH_KEYS <= keys

        device_registry = dr.async_get(hass)
        devices = [
            device
            for device in device_registry.devices.values()
            if entry.entry_id in getattr(device, "config_entries", set())
        ]
        assert len(devices) == 1
        device = devices[0]
        assert (DOMAIN, DEFAULT_BRIDGE_ID) in device.identifiers
        assert device.manufacturer == MANUFACTURER
        assert device.model
        assert device.sw_version == INTEGRATION_VERSION
        assert device.configuration_url
        assert device.name == DEFAULT_NAME
        # DeviceInfo doit être la dataclass HA (pas un dict/constantes).
        from homeassistant.helpers.device_registry import DeviceInfo

        assert hasattr(DeviceInfo, "__dataclass_fields__")
        assert fake.publish_calls == []

    async def test_french_names_and_safe_initial_states(hass: HomeAssistant, monkeypatch):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        translations = _fr_translations()
        prefix = "edilkamin_heat_{bridge}_".format(bridge=DEFAULT_BRIDGE_ID)
        for reg in _entries(hass, entry):
            key = reg.unique_id[len(prefix) :]
            domain_translations = translations["entity"][reg.domain]
            assert key in domain_translations, f"traduction FR manquante {reg.domain}.{key}"
            expected_name = domain_translations[key]["name"]
            state = hass.states.get(reg.entity_id)
            assert state is not None, reg.entity_id
            friendly = state.attributes.get("friendly_name", "")
            assert expected_name in friendly, (reg.entity_id, friendly, expected_name)

        by_key = _by_key(hass, entry)
        for key in ("uncertain", "alarm_active", "alert_active", "alert_p1_active"):
            state = hass.states.get(by_key[key].entity_id)
            assert state.state not in ("unknown", "unavailable")
            assert state.state == "off"
        active_alerts_state = hass.states.get(by_key["active_alerts"].entity_id)
        assert active_alerts_state.state not in ("unknown", "unavailable")
        assert active_alerts_state.state == "0"
        assert active_alerts_state.attributes.get("alerts") == []
        assert active_alerts_state.attributes.get("p1_active") is False
        heat_state = hass.states.get(by_key["heating_state"].entity_id)
        assert heat_state.state == "unknown"
        assert heat_state.attributes.get("stale") is True
        assert "age_s" in heat_state.attributes
        assert heat_state.attributes.get("age_s") is None
        auto_ignite_state = hass.states.get(by_key["auto_ignite"].entity_id)
        assert auto_ignite_state.attributes.get("locked") is True
        assert auto_ignite_state.attributes.get("m0_forced_off") is True
        switch_state = hass.states.get(by_key["observation_mode"].entity_id)
        assert switch_state.state == "on"
        assert switch_state.attributes.get("locked") is True
        assert switch_state.attributes.get("publish_enabled") is False
        assert "M0" in str(switch_state.attributes.get("locked_reason"))
        assert fake.publish_calls == []

    async def test_stale_and_age_attributes_with_frozen_clock(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        coordinator = entry.runtime_data.coordinator
        clock = {"now": datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)}
        coordinator._clock = lambda: clock["now"]
        coordinator.store._clock = lambda: clock["now"]
        golden = golden_states()["topics"]
        fake.feed(
            topic(DEFAULT_BRIDGE_ID, "bridge/last_seen"),
            '{"at":"2026-12-25T11:59:30Z","uptime_s":30,"heap":1000,'
            '"rssi":-55,"reset_reason":"POWERON","boot_count":3}',
        )
        fake.feed(topic(DEFAULT_BRIDGE_ID, "bridge/availability"), "ONLINE")
        fake.feed(
            topic(DEFAULT_BRIDGE_ID, "planner/state"),
            golden["planner/state"]["cases"][0]["payload"],
        )
        await hass.async_block_till_done()
        by_key = _by_key(hass, entry)
        target_state = hass.states.get(by_key["target_temperature"].entity_id)
        assert target_state.attributes.get("stale") is False
        assert abs(float(target_state.attributes.get("age_s")) - 30.0) < 0.5
        online_state = hass.states.get(by_key["bridge_online"].entity_id)
        assert online_state.state == "on"
        assert online_state.attributes.get("heartbeat_fresh") is True

        # Horloge avancée au-delà du seuil : la valeur n'est plus présentée fraîche.
        clock["now"] = clock["now"] + timedelta(seconds=200)
        coordinator.async_set_updated_data(coordinator._build_snapshot())
        await hass.async_block_till_done()
        target_state = hass.states.get(by_key["target_temperature"].entity_id)
        assert target_state.attributes.get("stale") is True
        assert abs(float(target_state.attributes.get("age_s")) - 230.0) < 1.0
        heating_state = hass.states.get(by_key["heating_state"].entity_id)
        assert heating_state.state == "unknown"
        online_state = hass.states.get(by_key["bridge_online"].entity_id)
        assert online_state.state == "off"
        assert fake.publish_calls == []

    async def test_observation_switch_locked_and_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        switch = next(
            reg
            for reg in _entries(hass, entry)
            if reg.unique_id.endswith("observation_mode")
        )
        assert hass.states.get(switch.entity_id).state == "on"
        await hass.services.async_call(
            "switch",
            "turn_off",
            {"entity_id": switch.entity_id},
            blocking=True,
        )
        await hass.async_block_till_done()
        assert hass.states.get(switch.entity_id).state == "on"
        await hass.services.async_call(
            "switch",
            "turn_on",
            {"entity_id": switch.entity_id},
            blocking=True,
        )
        await hass.async_block_till_done()
        assert hass.states.get(switch.entity_id).state == "on"
        assert entry.runtime_data.flags.observe is True
        assert entry.runtime_data.gateway.publishes == 0
        assert fake.publish_calls == []
        services = hass.services.async_services().get(DOMAIN, {})
        assert set(services) == {
            SERVICE_SET_CAPABILITY_FLAGS,
            SERVICE_ACKNOWLEDGE_ALERT,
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

    async def test_admin_service_refuses_non_admin_and_system_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        before_options = dict(entry.options)

        async def _fake_get_user(user_id):
            if user_id == "admin-1":
                return SimpleNamespace(id=user_id, is_admin=True)
            if user_id == "parent-1":
                return SimpleNamespace(id=user_id, is_admin=False)
            return None

        monkeypatch.setattr(hass.auth, "async_get_user", _fake_get_user)

        async def _call(data, user_id):
            context = Context(user_id=user_id) if user_id is not None else Context()
            await hass.services.async_call(
                DOMAIN,
                SERVICE_SET_CAPABILITY_FLAGS,
                data,
                blocking=True,
                context=context,
            )

        # Appel système / automatisation (sans user_id) : refus par défaut.
        with pytest.raises(Unauthorized):
            await _call({"observe": True}, None)
        with pytest.raises(Unauthorized):
            await _call({"observe": True}, "parent-1")
        with pytest.raises(Unauthorized):
            await _call({"observe": True}, "ghost")
        # Verrous M1-M2 : auto_ignite/observe + capacités actives + deadman refusés.
        refused_cases = [
            ({"auto_ignite": True}, "auto_ignite_locked"),
            ({"observe": False}, "observe_locked"),
            ({"flags": {"parent_actions": True}}, "capability_locked_until_m3:parent_actions"),
            ({"flags": {"admin_planning": True}}, "capability_locked_until_m3:admin_planning"),
            ({"flags": {"safe_reset_admin": True}}, "capability_locked_until_m3:safe_reset_admin"),
            ({"flags": {"deadman": True}}, "capability_deferred_deadman"),
            ({"deadman": True}, "capability_deferred_deadman"),
        ]
        for data, token in refused_cases:
            with pytest.raises(ServiceValidationError) as excinfo:
                await _call(data, "admin-1")
            assert token in str(excinfo.value)
        assert dict(entry.options) == before_options
        assert fake.publish_calls == []
        assert entry.runtime_data.gateway.publishes == 0

        # Admin authentifié : observe=true accepté, options locales, 0 publish.
        await _call({"observe": True}, "admin-1")
        await hass.async_block_till_done()
        assert entry.options[CONF_FLAGS]["observe"] is True
        assert entry.options[CONF_FLAGS]["auto_ignite"] is False
        assert entry.options[CONF_FLAGS]["deadman"] is False
        assert len(fake.active_subscriptions) == 18
        assert fake.publish_calls == []
        assert entry.runtime_data.gateway.publishes == 0

        # Capacité d'observation alerts activable (admin, reload local, 0 publish).
        await _call(
            {"flags": {"observe": True, "alerts": True, "auto_ignite": False}},
            "admin-1",
        )
        await hass.async_block_till_done()
        assert entry.options[CONF_FLAGS]["alerts"] is True
        assert entry.options[CONF_FLAGS]["deadman"] is False
        assert entry.runtime_data.flags.alerts is True
        assert entry.runtime_data.flags.observe is True
        assert len(fake.active_subscriptions) == 18
        assert fake.publish_calls == []
        assert entry.runtime_data.gateway.publishes == 0

        await _call(
            {"flags": {"observe": True, "alerts": False, "auto_ignite": False}},
            "admin-1",
        )
        await hass.async_block_till_done()
        assert entry.options[CONF_FLAGS]["alerts"] is False
        assert fake.publish_calls == []

    async def test_multi_bridge_entities_no_collision(hass: HomeAssistant, monkeypatch):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry_a = await create_entry_via_flow(hass, bridge_id="AAAAAAAA")
        entry_b = await create_entry_via_flow(hass, bridge_id="BBBBBBBB")
        regs_a = _entries(hass, entry_a)
        regs_b = _entries(hass, entry_b)
        assert len(regs_a) == 37
        assert len(regs_b) == 37
        ids_a = {reg.unique_id for reg in regs_a}
        ids_b = {reg.unique_id for reg in regs_b}
        assert ids_a.isdisjoint(ids_b)
        assert all(uid.startswith("edilkamin_heat_AAAAAAAA_") for uid in ids_a)
        assert all(uid.startswith("edilkamin_heat_BBBBBBBB_") for uid in ids_b)
        device_registry = dr.async_get(hass)
        devices = [
            device
            for device in device_registry.devices.values()
            if entry_a.entry_id in getattr(device, "config_entries", set())
            or entry_b.entry_id in getattr(device, "config_entries", set())
        ]
        assert len(devices) == 2
        assert any((DOMAIN, "AAAAAAAA") in device.identifiers for device in devices)
        assert any((DOMAIN, "BBBBBBBB") in device.identifiers for device in devices)
        fake.feed(
            "edilkamin/AAAAAAAA/authority/state",
            '{"v":1,"mode":"esp","auto_ignite":false,"at":"2026-12-25T10:00:00Z","by":"ha"}',
        )
        fake.feed(
            "edilkamin/BBBBBBBB/authority/state",
            '{"v":1,"mode":"shadow","auto_ignite":false,"at":"2026-12-25T10:00:00Z","by":"ha"}',
        )
        await hass.async_block_till_done()
        assert entry_a.runtime_data.coordinator.authority_mode == "esp"
        assert entry_b.runtime_data.coordinator.authority_mode == "shadow"
        assert fake.publish_calls == []
