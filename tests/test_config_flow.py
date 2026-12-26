"""Tests HA du config flow / options / reconfigure / unload (pytest + pytest-homeassistant).

Skippés proprement hors CI (homeassistant/pytest absents) pour ne pas casser la
découverte ``unittest`` locale. Aucun publish réel : spy = 0.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
for _path in (str(TESTS_DIR.parent), str(TESTS_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from ha_guard import HAS_HA, SKIP_REASON  # noqa: E402

if not HAS_HA:

    class TestRequiresHomeAssistant(unittest.TestCase):
        @unittest.skip(SKIP_REASON)
        def test_requires_homeassistant(self):
            self.assertTrue(True)

else:
    import asyncio

    import pytest

    from homeassistant.core import HomeAssistant

    from custom_components.edilkamin_heat import config_flow
    from custom_components.edilkamin_heat.const import (
        ALL_SERVICES,
        CONF_BRIDGE_ID,
        CONF_FLAGS,
        DOMAIN,
        SERVICE_ACKNOWLEDGE_ALERT,
        SERVICE_SET_CAPABILITY_FLAGS,
    )
    from custom_components.edilkamin_heat.protocol import STATE_SUFFIXES, topic
    from fixture_loader import golden_states
    from ha_helpers import (
        DEFAULT_BRIDGE_ID,
        DEFAULT_NAME,
        DEFAULT_ROOM,
        create_entry_via_flow,
        default_probe,
        flow_type,
        patch_probe,
        prepare_hass,
        wait_for_subscriptions,
    )

    def _golden_payload(suffix: str, case_name: str = "") -> str:
        topics = golden_states()["topics"]
        cases = topics[suffix]["cases"]
        if case_name:
            for case in cases:
                if case["name"] == case_name:
                    return case["payload"]
        return cases[0]["payload"]

    async def _start_user_to_test(hass: HomeAssistant, bridge_id: str = DEFAULT_BRIDGE_ID):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}
        )
        assert flow_type(result) == "form", result
        assert result["step_id"] == "user"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_BRIDGE_ID: bridge_id, "name": DEFAULT_NAME, "room": DEFAULT_ROOM},
        )
        return result

    async def test_abort_mqtt_required(hass: HomeAssistant, monkeypatch):
        prepare_hass(hass, monkeypatch)
        monkeypatch.setattr(config_flow, "_mqtt_available", lambda _hass: False)
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}
        )
        assert flow_type(result) == "abort"
        assert result["reason"] == "mqtt_required"
        assert hass.config_entries.async_entries(DOMAIN) == []

    async def test_probe_read_only_compatible_online(hass: HomeAssistant, monkeypatch):
        fake = prepare_hass(hass, monkeypatch)
        task = asyncio.create_task(
            config_flow.async_probe_bridge(hass, DEFAULT_BRIDGE_ID, timeout=0.5)
        )
        await wait_for_subscriptions(fake, 7)
        assert len(fake.subscribe_calls) == 7
        assert all(rec["qos"] == 1 for rec in fake.subscribe_calls)
        fake.feed(topic(DEFAULT_BRIDGE_ID, "authority/state"), _golden_payload("authority/state"))
        fake.feed(topic(DEFAULT_BRIDGE_ID, "schedule/state"), _golden_payload("schedule/state"))
        fake.feed(topic(DEFAULT_BRIDGE_ID, "bridge/last_seen"), _golden_payload("bridge/last_seen"))
        fake.feed(topic(DEFAULT_BRIDGE_ID, "bridge/availability"), "ONLINE")
        fake.feed(f"edilkamin/{DEFAULT_BRIDGE_ID}/firmware_version/state", "2026.12.26-schedRC1f")
        probe = await task
        assert probe["compatible"] is True
        assert probe["online"] is True
        assert probe["pending"] is False
        assert probe["authority_mode"] == "shadow"
        assert probe["firmware_version"] == "2026.12.26-schedRC1f"
        assert fake.publish_calls == []
        assert fake.active_subscriptions == []

    async def test_probe_detects_unsupported_firmware(hass: HomeAssistant, monkeypatch):
        fake = prepare_hass(hass, monkeypatch)
        task = asyncio.create_task(
            config_flow.async_probe_bridge(hass, DEFAULT_BRIDGE_ID, timeout=0.5)
        )
        await wait_for_subscriptions(fake, 7)
        fake.feed(topic(DEFAULT_BRIDGE_ID, "authority/state"), _golden_payload("authority/state"))
        fake.feed(topic(DEFAULT_BRIDGE_ID, "schedule/state"), _golden_payload("schedule/state"))
        fake.feed(topic(DEFAULT_BRIDGE_ID, "bridge/last_seen"), _golden_payload("bridge/last_seen"))
        fake.feed(f"edilkamin/{DEFAULT_BRIDGE_ID}/firmware_version/state", "2025.01-legacy")
        probe = await task
        assert probe["compatible"] is False
        assert fake.publish_calls == []
        assert fake.active_subscriptions == []

    async def test_abort_unsupported_firmware(hass: HomeAssistant, monkeypatch):
        prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch, compatible=False, received=["authority/state"])
        result = await _start_user_to_test(hass)
        assert flow_type(result) == "abort"
        assert result["reason"] == "unsupported_firmware"
        assert hass.config_entries.async_entries(DOMAIN) == []

    async def test_abort_cannot_connect_when_pending_refused(hass: HomeAssistant, monkeypatch):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch, compatible=True, online=False, pending=True, availability=None)
        result = await _start_user_to_test(hass)
        assert flow_type(result) == "form"
        assert result["step_id"] == "test"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"create_pending": False}
        )
        assert flow_type(result) == "abort"
        assert result["reason"] == "cannot_connect"
        assert hass.config_entries.async_entries(DOMAIN) == []
        assert fake.publish_calls == []

    async def test_pending_offline_entry_created(hass: HomeAssistant, monkeypatch):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch, compatible=True, online=False, pending=True, availability=None)
        entry = await create_entry_via_flow(
            hass, bridge_id=DEFAULT_BRIDGE_ID, create_pending=True
        )
        assert entry.unique_id == DEFAULT_BRIDGE_ID
        assert entry.runtime_data is not None
        assert entry.runtime_data.coordinator.data["pending"] is True
        assert entry.options[CONF_FLAGS]["observe"] is True
        assert entry.options[CONF_FLAGS]["auto_ignite"] is False
        assert fake.publish_calls == []

    async def test_abort_already_configured(hass: HomeAssistant, monkeypatch):
        prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        assert entry.unique_id == DEFAULT_BRIDGE_ID
        result = await _start_user_to_test(hass, bridge_id=DEFAULT_BRIDGE_ID)
        assert flow_type(result) == "abort"
        assert result["reason"] == "already_configured"
        assert len(hass.config_entries.async_entries(DOMAIN)) == 1

    async def test_unique_id_canonical_and_safe_default_options(hass: HomeAssistant, monkeypatch):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id="322707e4")
        assert entry.unique_id == "322707E4"
        assert entry.data[CONF_BRIDGE_ID] == "322707E4"
        flags = entry.options[CONF_FLAGS]
        assert flags["observe"] is True
        assert flags["auto_ignite"] is False
        for key in (
            "alerts",
            "parent_actions",
            "admin_planning",
            "deadman",
            "safe_reset_admin",
        ):
            assert flags[key] is False
        assert entry.options["freshness_timeout"] == 90
        runtime = entry.runtime_data
        assert runtime.bridge_id == "322707E4"
        assert runtime.flags.observe is True
        assert runtime.gateway.publishes == 0
        result = await runtime.gateway.async_send(
            "override/set", '{"v":1,"id":"a","action":"stop"}'
        )
        assert result.ok is False
        assert result.reason == "observe_read_only"
        assert fake.publish_calls == []

    async def test_invalid_bridge_id_rejected(hass: HomeAssistant, monkeypatch):
        prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        result = await _start_user_to_test(hass, bridge_id="bad/id")
        assert flow_type(result) == "form"
        assert result["step_id"] == "user"
        assert result["errors"][CONF_BRIDGE_ID] == "invalid_bridge_id"
        assert hass.config_entries.async_entries(DOMAIN) == []

    async def test_setup_subscriptions_and_unload_no_leak_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        coordinator = entry.runtime_data.coordinator
        expected_topics = sorted(
            topic(DEFAULT_BRIDGE_ID, suffix) for suffix in STATE_SUFFIXES
        )
        assert fake.active_topics == expected_topics
        assert len(fake.active_subscriptions) == 18
        assert fake.publish_calls == []
        assert coordinator._gateway is entry.runtime_data.gateway
        assert entry.runtime_data.gateway.authority_mode == "shadow"
        for key in (
            "alerts",
            "parent_actions",
            "admin_planning",
            "deadman",
            "safe_reset_admin",
            "auto_ignite",
        ):
            assert getattr(entry.runtime_data.flags, key) is False
        assert hass.services.has_service(DOMAIN, SERVICE_SET_CAPABILITY_FLAGS)
        assert hass.services.has_service(DOMAIN, SERVICE_ACKNOWLEDGE_ALERT)
        assert set(hass.services.async_services().get(DOMAIN, {})) == set(
            ALL_SERVICES
        )

        unloaded = await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
        assert unloaded is True
        assert coordinator._stopped is True
        assert fake.active_subscriptions == []
        assert not hass.services.has_service(DOMAIN, SERVICE_SET_CAPABILITY_FLAGS)
        assert not hass.services.has_service(DOMAIN, SERVICE_ACKNOWLEDGE_ALERT)
        assert set(hass.services.async_services().get(DOMAIN, {})) == set()
        # Double stop idempotent (aucun unsubscribe supplémentaire, aucune erreur).
        before = len(fake.subscribe_calls)
        coordinator.async_stop()
        assert len(fake.subscribe_calls) == before
        assert fake.publish_calls == []

    async def test_options_flow_reload_without_leak_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        old_coordinator = entry.runtime_data.coordinator
        assert len(fake.active_subscriptions) == 18
        assert list(getattr(entry, "update_listeners", [])) == []

        result = await hass.config_entries.options.async_init(entry.entry_id)
        assert flow_type(result) == "form"
        assert result["step_id"] == "init"
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                "room_temperature_sensor": "",
                "notify_service": "notify.mobile_app_test",
                "contact_name": "Parent Test",
                "contact_phone": "0601020304",
                "freshness_timeout": 120,
                "alerts": False,
                "parent_actions": False,
                "admin_planning": False,
                "deadman": False,
                "safe_reset_admin": False,
            },
        )
        assert flow_type(result) == "create_entry", result
        await hass.async_block_till_done()

        assert entry.options["freshness_timeout"] == 120
        assert entry.options["contact_phone"] == "0601020304"
        assert entry.options["notify_service"] == "notify.mobile_app_test"
        assert entry.options[CONF_FLAGS]["observe"] is True
        assert entry.options[CONF_FLAGS]["auto_ignite"] is False
        assert list(getattr(entry, "update_listeners", [])) == []
        assert old_coordinator._stopped is True
        assert entry.runtime_data.coordinator is not old_coordinator
        assert len(fake.active_subscriptions) == 18
        assert fake.publish_calls == []
        assert entry.runtime_data.gateway.publishes == 0

    async def test_options_flow_refuses_deadman_and_locked_capabilities(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        before_options = dict(entry.options)
        base_input = {
            "room_temperature_sensor": "",
            "notify_service": "",
            "contact_name": "",
            "contact_phone": "",
            "freshness_timeout": 90,
            "alerts": False,
            "parent_actions": False,
            "admin_planning": False,
            "deadman": False,
            "safe_reset_admin": False,
        }
        refused_cases = (
            ({"deadman": True}, "capability_deferred_deadman"),
            ({"parent_actions": True}, "capability_locked_until_m3:parent_actions"),
            ({"admin_planning": True}, "capability_locked_until_m3:admin_planning"),
            ({"safe_reset_admin": True}, "capability_locked_until_m3:safe_reset_admin"),
        )
        for overrides, token in refused_cases:
            with self.subTest(overrides=overrides):
                result = await hass.config_entries.options.async_init(entry.entry_id)
                result = await hass.config_entries.options.async_configure(
                    result["flow_id"], {**base_input, **overrides}
                )
                assert flow_type(result) == "form", result
                assert result["errors"]["base"] == "invalid_flags"
                placeholders = result.get("description_placeholders") or {}
                assert placeholders.get("error") == token
                assert dict(entry.options) == before_options
        assert fake.publish_calls == []

    async def test_options_flow_alerts_activable_no_url_option_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        # Le schéma d'options n'expose aucune option dead-man/URL/ping/intervalle.
        init = await hass.config_entries.options.async_init(entry.entry_id)
        assert flow_type(init) == "form"
        schema = init.get("data_schema")
        assert schema is not None
        field_names = " ".join(str(key) for key in getattr(schema, "schema", {}).keys())
        for forbidden in ("deadman_url", "deadman_interval", "ping_url", "http", "healthcheck"):
            assert forbidden not in field_names
        result = await hass.config_entries.options.async_configure(
            init["flow_id"],
            {
                "room_temperature_sensor": "",
                "notify_service": "notify.mobile_app_parent",
                "contact_name": "",
                "contact_phone": "",
                "freshness_timeout": 90,
                "cold_room_threshold": 14.5,
                "alerts": True,
                "parent_actions": False,
                "admin_planning": False,
                "deadman": False,
                "safe_reset_admin": False,
            },
        )
        assert flow_type(result) == "create_entry", result
        await hass.async_block_till_done()
        assert entry.options[CONF_FLAGS]["alerts"] is True
        assert entry.options[CONF_FLAGS]["observe"] is True
        assert entry.options[CONF_FLAGS]["deadman"] is False
        assert entry.options[CONF_FLAGS]["auto_ignite"] is False
        assert entry.options["cold_room_threshold"] == 14.5
        for key in entry.options:
            assert "deadman_url" not in key
            assert "deadman_interval" not in key
            assert "ping" not in key
            assert "url" not in key
        assert len(fake.active_subscriptions) == 18
        assert fake.publish_calls == []
        assert entry.runtime_data.gateway.publishes == 0

    async def test_reconfigure_reload_without_leak_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        old_coordinator = entry.runtime_data.coordinator
        new_bridge = "A1B2C3D4"
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": "reconfigure", "entry_id": entry.entry_id},
        )
        assert flow_type(result) == "form", result
        assert result["step_id"] == "reconfigure"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_BRIDGE_ID: new_bridge,
                "name": "Poêle Bureau",
                "room": "Bureau",
            },
        )
        await hass.async_block_till_done()
        assert flow_type(result) == "abort", result
        assert entry.data[CONF_BRIDGE_ID] == new_bridge
        assert entry.data["name"] == "Poêle Bureau"
        assert entry.data["room"] == "Bureau"
        assert entry.unique_id == new_bridge
        assert old_coordinator._stopped is True
        assert entry.runtime_data.coordinator is not old_coordinator
        assert entry.runtime_data.coordinator.bridge_id == new_bridge
        assert len(fake.active_subscriptions) == 18
        assert all(new_bridge in item for item in fake.active_topics)
        assert fake.publish_calls == []
        assert entry.runtime_data.gateway.publishes == 0

    async def test_reconfigure_same_bridge_keeps_unique_ids(
        hass: HomeAssistant, monkeypatch
    ):
        from homeassistant.helpers import entity_registry as er

        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        registry = er.async_get(hass)
        before = {
            reg.unique_id: reg.entity_id
            for reg in er.async_entries_for_config_entry(registry, entry.entry_id)
        }
        assert before
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": "reconfigure", "entry_id": entry.entry_id},
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_BRIDGE_ID: DEFAULT_BRIDGE_ID,
                "name": "Poêle Salon Renommé",
                "room": "Séjour",
            },
        )
        await hass.async_block_till_done()
        assert flow_type(result) == "abort", result
        after = {
            reg.unique_id: reg.entity_id
            for reg in er.async_entries_for_config_entry(registry, entry.entry_id)
        }
        assert after == before
        assert entry.data["name"] == "Poêle Salon Renommé"
        assert entry.data["room"] == "Séjour"
        assert entry.title == "Poêle Salon Renommé"
        assert entry.unique_id == DEFAULT_BRIDGE_ID
        assert len(fake.active_subscriptions) == 18
        assert fake.publish_calls == []

    async def test_reload_no_subscription_leak(hass: HomeAssistant, monkeypatch):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        old_coordinator = entry.runtime_data.coordinator
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert old_coordinator._stopped is True
        assert len(fake.active_subscriptions) == 18
        assert fake.publish_calls == []

    async def test_multi_entry_reload_unload_services_no_duplicate(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry_a = await create_entry_via_flow(hass, bridge_id="AAAAAAAA")
        entry_b = await create_entry_via_flow(hass, bridge_id="BBBBBBBB")
        expected_services = set(ALL_SERVICES)
        assert len(fake.active_subscriptions) == 36
        assert set(hass.services.async_services().get(DOMAIN, {})) == expected_services
        old_a = entry_a.runtime_data.coordinator
        assert await hass.config_entries.async_reload(entry_a.entry_id)
        await hass.async_block_till_done()
        assert old_a._stopped is True
        assert len(fake.active_subscriptions) == 36
        assert set(hass.services.async_services().get(DOMAIN, {})) == expected_services
        # Unload A: les abonnements et services de B restent actifs (pas de doublon).
        assert await hass.config_entries.async_unload(entry_a.entry_id)
        await hass.async_block_till_done()
        assert len(fake.active_subscriptions) == 18
        assert set(hass.services.async_services().get(DOMAIN, {})) == expected_services
        # Unload B: dernier pont => abonnements et services retirés proprement.
        assert await hass.config_entries.async_unload(entry_b.entry_id)
        await hass.async_block_till_done()
        assert fake.active_subscriptions == []
        assert not hass.services.has_service(DOMAIN, SERVICE_SET_CAPABILITY_FLAGS)
        assert not hass.services.has_service(DOMAIN, SERVICE_ACKNOWLEDGE_ALERT)
        assert set(hass.services.async_services().get(DOMAIN, {})) == set()
        assert fake.publish_calls == []
