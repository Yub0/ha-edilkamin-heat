"""Tests HA M1-M2 alertes : coordinateur, notifications, ack admin, panneaux, multi-poêle.

pytest + pytest-homeassistant. Skippés proprement hors CI (homeassistant/pytest
absents). Aucun réseau, aucun publish réel, aucun push notify en observe.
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
    import json
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace

    import pytest

    import homeassistant.components.frontend as frontend
    import homeassistant.components.panel_custom as panel_custom
    import homeassistant.components.persistent_notification as persistent_notification
    from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
    from homeassistant.core import Context, HomeAssistant
    from homeassistant.exceptions import ServiceValidationError, Unauthorized
    from homeassistant.helpers import entity_registry as er

    from custom_components.edilkamin_heat import panels as panels_module
    from custom_components.edilkamin_heat.const import (
        DOMAIN,
        SERVICE_ACKNOWLEDGE_ALERT,
        SERVICE_SET_CAPABILITY_FLAGS,
    )
    from custom_components.edilkamin_heat.protocol import topic
    from ha_helpers import (
        DEFAULT_BRIDGE_ID,
        create_entry_via_flow,
        patch_probe,
        prepare_hass,
    )

    ALERT_NOTIFICATION_IDS = {
        "AAAAAAAA": "edilkamin_heat_AAAAAAAA_alarm_active",
        "BBBBBBBB": "edilkamin_heat_BBBBBBBB_alarm_active",
    }

    def _install_notification_spies(monkeypatch):
        created = []
        dismissed = []

        async def _fake_create(hass, message, title=None, notification_id=None):
            created.append(
                {
                    "hass": hass,
                    "message": message,
                    "title": title,
                    "notification_id": notification_id,
                }
            )

        async def _fake_dismiss(hass, notification_id=None):
            dismissed.append({"hass": hass, "notification_id": notification_id})

        monkeypatch.setattr(persistent_notification, "async_create", _fake_create)
        monkeypatch.setattr(persistent_notification, "async_dismiss", _fake_dismiss)
        return {"created": created, "dismissed": dismissed}

    def _install_notify_spy(hass, monkeypatch):
        notify_calls = []
        original_call = hass.services.async_call

        async def _spy_call(domain, service, *args, **kwargs):
            if domain == "notify":
                notify_calls.append(
                    {"domain": domain, "service": service, "args": args, "kwargs": kwargs}
                )
                return None
            return await original_call(domain, service, *args, **kwargs)

        monkeypatch.setattr(hass.services, "async_call", _spy_call)
        return notify_calls

    def _install_auth_fake(hass, monkeypatch):
        async def _fake_get_user(user_id):
            if user_id == "admin-1":
                return SimpleNamespace(id=user_id, is_admin=True)
            if user_id == "parent-1":
                return SimpleNamespace(id=user_id, is_admin=False)
            return None

        monkeypatch.setattr(hass.auth, "async_get_user", _fake_get_user)

    def _set_clock(entry):
        fixed = datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)
        clock = {"now": fixed}
        coordinator = entry.runtime_data.coordinator
        coordinator._clock = lambda: clock["now"]
        coordinator.store._clock = lambda: clock["now"]
        coordinator.alert_engine._clock = lambda: clock["now"]
        return clock

    def _feed_fresh_heartbeat(entry, fake, clock, offset_s=10):
        bridge = entry.runtime_data.bridge_id
        at = (clock["now"] - timedelta(seconds=offset_s)).strftime("%Y-%m-%dT%H:%M:%SZ")
        payload = json.dumps(
            {
                "at": at,
                "uptime_s": 120,
                "heap": 100000,
                "rssi": -55,
                "reset_reason": "POWERON",
                "boot_count": 3,
            }
        )
        fake.feed(topic(bridge, "bridge/last_seen"), payload)
        fake.feed(topic(bridge, "bridge/availability"), "ONLINE")

    def _trigger_alarm(entry, fake, clock):
        coordinator = entry.runtime_data.coordinator
        coordinator.alert_engine.delays["alarm_active"] = 0.0
        _feed_fresh_heartbeat(entry, fake, clock)
        fake.feed(topic(entry.runtime_data.bridge_id, "planner/state"), "failsafe:alarm")

    def _resolve_alarm(entry, fake, clock):
        _feed_fresh_heartbeat(entry, fake, clock)
        bridge = entry.runtime_data.bridge_id
        fake.feed(topic(bridge, "planner/state"), "auto")
        fake.feed(topic(bridge, "planner/last_result/state"), "confirmed")

    def _entity_id(hass, entry, key):
        registry = er.async_get(hass)
        expected = "edilkamin_heat_{bridge}_{key}".format(
            bridge=entry.runtime_data.bridge_id, key=key
        )
        for reg in er.async_entries_for_config_entry(registry, entry.entry_id):
            if reg.unique_id == expected:
                return reg.entity_id
        raise AssertionError("entité introuvable: {key}".format(key=key))

    async def test_alert_engine_wired_snapshot_entities_and_notification_lifecycle(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        pn = _install_notification_spies(monkeypatch)
        notify_calls = _install_notify_spy(hass, monkeypatch)
        entry = await create_entry_via_flow(
            hass,
            bridge_id=DEFAULT_BRIDGE_ID,
            options_input={
                "alerts": True,
                "notify_service": "notify.mobile_app_parent",
            },
        )
        runtime = entry.runtime_data
        coordinator = runtime.coordinator
        engine = runtime.alerts
        assert engine is coordinator.alert_engine
        clock = _set_clock(entry)

        snapshot = coordinator.alert_snapshot()
        required_keys = {
            "fresh",
            "stale",
            "bridge_online",
            "availability",
            "heartbeat_age_s",
            "authority_mode",
            "planner_state",
            "last_result",
            "override",
            "override_mode",
            "heating_state",
            "heating_expected",
            "active_slot",
            "target_real",
            "target_desired",
            "room_temperature",
            "room_sensor_configured",
            "cold_room_threshold",
            "schedule",
            "schedule_status",
            "schedule_valid",
            "time_valid",
            "stove_reachable",
            "boot",
            "reset_reason",
            "boot_count",
            "maintenance",
            "alarm_active",
            "uncertain",
            "command_status",
            "alarm_code",
        }
        assert required_keys <= set(snapshot)
        assert snapshot["maintenance"] is False
        assert snapshot["room_sensor_configured"] is False
        assert snapshot["stove_reachable"] is None

        alert_active_id = _entity_id(hass, entry, "alert_active")
        alert_p1_id = _entity_id(hass, entry, "alert_p1_active")
        active_alerts_id = _entity_id(hass, entry, "active_alerts")
        assert hass.states.get(alert_active_id).state == "off"
        assert hass.states.get(alert_p1_id).state == "off"
        assert hass.states.get(active_alerts_id).state not in ("unknown", "unavailable")
        assert hass.states.get(active_alerts_id).state == "0"

        _trigger_alarm(entry, fake, clock)
        await hass.async_block_till_done()
        assert engine.is_active("alarm_active")
        assert hass.states.get(alert_active_id).state == "on"
        assert hass.states.get(alert_p1_id).state == "on"
        active_state = hass.states.get(active_alerts_id)
        assert active_state.state == "1"
        attrs = active_state.attributes
        assert attrs["keys"] == ["alarm_active"]
        assert attrs["p1"] == 1
        assert attrs["p1_active"] is True
        alert_item = attrs["alerts"][0]
        assert alert_item["key"] == "alarm_active"
        assert alert_item["severity"] == "p1"
        assert alert_item["acknowledged"] is False
        assert "messages" in alert_item
        assert "parent" in alert_item["messages"]

        assert len(pn["created"]) == 1
        call = pn["created"][0]
        notification_id = "edilkamin_heat_{bridge}_alarm_active".format(
            bridge=DEFAULT_BRIDGE_ID
        )
        assert call["notification_id"] == notification_id
        assert call["title"]
        assert "Alarme poêle active" in call["message"]
        assert "/edilkamin-heat-admin-{bridge}".format(
            bridge=DEFAULT_BRIDGE_ID.lower()
        ) in call["message"]
        parent_message = alert_item["messages"]["parent"]
        assert parent_message == (
            "Le chauffage s'est arrêté en sécurité. Il ne redémarrera pas tout "
            "seul. Utilisez la télécommande ou appelez …"
        )
        assert notify_calls == []

        # Répétition (cooldown forcé à 0) => mise à jour avec le même id stable.
        engine.cooldown_s = 0.0
        await coordinator.async_evaluate_alerts(reason="test")
        await hass.async_block_till_done()
        assert len(pn["created"]) == 2
        assert {item["notification_id"] for item in pn["created"]} == {notification_id}
        assert notify_calls == []

        # Résolution saine => alerte effacée et notification persistante supprimée.
        _resolve_alarm(entry, fake, clock)
        await hass.async_block_till_done()
        assert not engine.is_active("alarm_active")
        assert hass.states.get(alert_active_id).state == "off"
        assert hass.states.get(alert_p1_id).state == "off"
        assert hass.states.get(active_alerts_id).state == "0"
        assert len(pn["dismissed"]) == 1
        assert pn["dismissed"][0]["notification_id"] == notification_id
        assert notify_calls == []
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0

    async def test_alert_reevaluation_at_setup_and_homeassistant_started(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        _install_notification_spies(monkeypatch)
        notify_calls = _install_notify_spy(hass, monkeypatch)
        entry = await create_entry_via_flow(
            hass,
            bridge_id=DEFAULT_BRIDGE_ID,
            options_input={"alerts": True},
        )
        coordinator = entry.runtime_data.coordinator
        engine = coordinator.alert_engine
        # Setup + premier refresh ont déjà évalué les alertes.
        assert engine.stats()["evaluations"] >= 1
        clock = _set_clock(entry)
        engine.delays["alarm_active"] = 0.0
        _feed_fresh_heartbeat(entry, fake, clock)
        fake.feed(topic(DEFAULT_BRIDGE_ID, "planner/state"), "failsafe:alarm")
        await hass.async_block_till_done()
        assert engine.is_active("alarm_active")
        # État actif sérialisable pour la ré-émission au redémarrage.
        exported = engine.export_state()
        assert "alarm_active" in exported["active"]

        calls = []
        original_evaluate = engine.evaluate

        def _counting_evaluate(snapshot, now=None):
            calls.append(now)
            return original_evaluate(snapshot, now=now)

        monkeypatch.setattr(engine, "evaluate", _counting_evaluate)
        hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
        await hass.async_block_till_done()
        assert len(calls) >= 1
        assert notify_calls == []
        assert fake.publish_calls == []

    async def test_acknowledge_alert_service_admin_strict_unknown_key_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        pn = _install_notification_spies(monkeypatch)
        notify_calls = _install_notify_spy(hass, monkeypatch)
        _install_auth_fake(hass, monkeypatch)
        entry = await create_entry_via_flow(
            hass,
            bridge_id=DEFAULT_BRIDGE_ID,
            options_input={
                "alerts": True,
                "notify_service": "notify.mobile_app_parent",
            },
        )
        clock = _set_clock(entry)
        _trigger_alarm(entry, fake, clock)
        await hass.async_block_till_done()
        engine = entry.runtime_data.alerts
        coordinator = entry.runtime_data.coordinator
        assert engine.is_active("alarm_active")
        assert len(pn["created"]) == 1

        async def _call(data, user_id):
            context = Context(user_id=user_id) if user_id is not None else Context()
            await hass.services.async_call(
                DOMAIN,
                SERVICE_ACKNOWLEDGE_ALERT,
                data,
                blocking=True,
                context=context,
            )

        with pytest.raises(Unauthorized):
            await _call(
                {"key": "alarm_active", "config_entry_id": entry.entry_id}, None
            )
        with pytest.raises(Unauthorized):
            await _call(
                {"key": "alarm_active", "config_entry_id": entry.entry_id}, "parent-1"
            )
        with pytest.raises(Unauthorized):
            await _call(
                {"key": "alarm_active", "config_entry_id": entry.entry_id}, "ghost"
            )
        with pytest.raises(ServiceValidationError) as excinfo:
            await _call({"key": "not_an_alert", "config_entry_id": entry.entry_id}, "admin-1")
        assert "unknown_alert_key" in str(excinfo.value)
        with pytest.raises(ServiceValidationError):
            await _call({"key": "alarm_active", "config_entry_id": "missing"}, "admin-1")
        assert not engine.is_acknowledged("alarm_active")
        assert engine.is_active("alarm_active")

        await _call(
            {"key": "alarm_active", "config_entry_id": entry.entry_id}, "admin-1"
        )
        await hass.async_block_till_done()
        assert engine.is_active("alarm_active")
        assert engine.is_acknowledged("alarm_active")
        alert_active_id = _entity_id(hass, entry, "alert_active")
        assert hass.states.get(alert_active_id).state == "on"

        # L'acquittement coupe les répétitions sans effacer la cause.
        engine.cooldown_s = 0.0
        await coordinator.async_evaluate_alerts(reason="test")
        await hass.async_block_till_done()
        assert len(pn["created"]) == 1
        assert notify_calls == []

        # Résolution: efface l'alerte, l'ack et la notification persistante.
        _resolve_alarm(entry, fake, clock)
        await hass.async_block_till_done()
        assert not engine.is_active("alarm_active")
        assert not engine.is_acknowledged("alarm_active")
        assert len(pn["dismissed"]) == 1
        assert hass.states.get(alert_active_id).state == "off"
        assert notify_calls == []
        assert entry.runtime_data.gateway.publishes == 0
        assert fake.publish_calls == []

    async def test_panels_registered_parent_admin_require_admin_and_unregistered(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        registered = []
        removed = []

        def _fake_register(hass_arg, *args, **kwargs):
            registered.append({"args": args, "kwargs": dict(kwargs)})
            return None

        monkeypatch.setattr(panel_custom, "async_register_panel", _fake_register)
        monkeypatch.setattr(panels_module, "_register_static_path", lambda _hass: None)
        monkeypatch.setattr(
            frontend, "async_remove_panel", lambda _hass, path, **kwargs: removed.append(path)
        )
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        assert len(registered) == 2
        by_path = {item["kwargs"]["frontend_url_path"]: item["kwargs"] for item in registered}
        parent_path = "edilkamin-heat-parent-{bridge}".format(
            bridge=DEFAULT_BRIDGE_ID.lower()
        )
        admin_path = "edilkamin-heat-admin-{bridge}".format(
            bridge=DEFAULT_BRIDGE_ID.lower()
        )
        assert set(by_path) == {parent_path, admin_path}
        assert by_path[parent_path]["require_admin"] is False
        assert by_path[admin_path]["require_admin"] is True
        for kwargs in by_path.values():
            assert kwargs["module_url"].startswith("/edilkamin_heat/frontend/")
            assert kwargs["config"]["bridge_id"] == DEFAULT_BRIDGE_ID
            assert kwargs["config"]["entry_id"] == entry.entry_id
            assert kwargs["config"]["parent_actions_enabled"] is False
            assert kwargs["config"]["admin_actions_enabled"] is False
            assert kwargs["embed_iframe"] is False
        assert set(hass.services.async_services().get(DOMAIN, {})) == set(
            ALL_SERVICES
        )
        assert fake.publish_calls == []

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
        assert set(removed) == {parent_path, admin_path}
        assert not hass.data.get(DOMAIN, {}).get("panels")

    async def test_multi_bridge_notification_ids_and_ack_isolation(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        pn = _install_notification_spies(monkeypatch)
        notify_calls = _install_notify_spy(hass, monkeypatch)
        _install_auth_fake(hass, monkeypatch)
        entry_a = await create_entry_via_flow(
            hass,
            bridge_id="AAAAAAAA",
            options_input={
                "alerts": True,
                "notify_service": "notify.mobile_app_parent",
            },
        )
        entry_b = await create_entry_via_flow(
            hass,
            bridge_id="BBBBBBBB",
            options_input={
                "alerts": True,
                "notify_service": "notify.mobile_app_parent",
            },
        )
        clock_a = _set_clock(entry_a)
        clock_b = _set_clock(entry_b)
        _trigger_alarm(entry_a, fake, clock_a)
        await hass.async_block_till_done()
        _trigger_alarm(entry_b, fake, clock_b)
        await hass.async_block_till_done()
        engine_a = entry_a.runtime_data.alerts
        engine_b = entry_b.runtime_data.alerts
        assert engine_a.is_active("alarm_active")
        assert engine_b.is_active("alarm_active")
        ids = {item["notification_id"] for item in pn["created"]}
        assert ids == set(ALERT_NOTIFICATION_IDS.values())
        for item in pn["created"]:
            if item["notification_id"] == ALERT_NOTIFICATION_IDS["AAAAAAAA"]:
                assert "/edilkamin-heat-admin-aaaaaaaa" in item["message"]
                assert "/edilkamin-heat-admin-bbbbbbbb" not in item["message"]
            else:
                assert "/edilkamin-heat-admin-bbbbbbbb" in item["message"]
                assert "/edilkamin-heat-admin-aaaaaaaa" not in item["message"]
        assert notify_calls == []

        # Acquittement ciblé explicite de A seulement.
        await hass.services.async_call(
            DOMAIN,
            SERVICE_ACKNOWLEDGE_ALERT,
            {"key": "alarm_active", "config_entry_id": entry_a.entry_id},
            blocking=True,
            context=Context(user_id="admin-1"),
        )
        await hass.async_block_till_done()
        assert engine_a.is_acknowledged("alarm_active")
        assert engine_b.is_active("alarm_active")
        assert not engine_b.is_acknowledged("alarm_active")

        # Résolution de A seulement: suppression de la notification A uniquement.
        _resolve_alarm(entry_a, fake, clock_a)
        await hass.async_block_till_done()
        assert not engine_a.is_active("alarm_active")
        assert engine_b.is_active("alarm_active")
        dismissed_ids = {item["notification_id"] for item in pn["dismissed"]}
        assert dismissed_ids == {ALERT_NOTIFICATION_IDS["AAAAAAAA"]}
        assert fake.publish_calls == []
        assert entry_a.runtime_data.gateway.publishes == 0
        assert entry_b.runtime_data.gateway.publishes == 0
        assert notify_calls == []

    async def test_acknowledge_alert_requires_explicit_entry_target_multi_bridge(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        _install_notification_spies(monkeypatch)
        _install_auth_fake(hass, monkeypatch)
        entry_a = await create_entry_via_flow(
            hass, bridge_id="AAAAAAAA", options_input={"alerts": True}
        )
        entry_b = await create_entry_via_flow(
            hass, bridge_id="BBBBBBBB", options_input={"alerts": True}
        )
        clock_a = _set_clock(entry_a)
        clock_b = _set_clock(entry_b)
        _trigger_alarm(entry_a, fake, clock_a)
        await hass.async_block_till_done()
        _trigger_alarm(entry_b, fake, clock_b)
        await hass.async_block_till_done()
        with pytest.raises(ServiceValidationError) as excinfo:
            await hass.services.async_call(
                DOMAIN,
                SERVICE_ACKNOWLEDGE_ALERT,
                {"key": "alarm_active"},
                blocking=True,
                context=Context(user_id="admin-1"),
            )
        assert "config_entry_id_required" in str(excinfo.value)
        await hass.async_block_till_done()
        assert not entry_a.runtime_data.alerts.is_acknowledged("alarm_active")
        assert not entry_b.runtime_data.alerts.is_acknowledged("alarm_active")

    async def test_alerts_disabled_by_default_no_evaluation_no_notification(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        pn = _install_notification_spies(monkeypatch)
        notify_calls = _install_notify_spy(hass, monkeypatch)
        entry = await create_entry_via_flow(
            hass,
            bridge_id=DEFAULT_BRIDGE_ID,
            options_input={"alerts": False, "notify_service": "notify.mobile_app_parent"},
        )
        clock = _set_clock(entry)
        engine = entry.runtime_data.alerts
        _feed_fresh_heartbeat(entry, fake, clock)
        fake.feed(topic(DEFAULT_BRIDGE_ID, "planner/state"), "failsafe:alarm")
        await hass.async_block_till_done()
        assert entry.runtime_data.flags.alerts is False
        assert not engine.is_active("alarm_active")
        assert pn["created"] == []
        assert notify_calls == []
        assert fake.publish_calls == []
