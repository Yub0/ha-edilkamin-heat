"""Tests Home Assistant phase 2 : F-03 stop système, F-09 maintenance, F-11 EN, F-12/F-15 M5.

pytest + pytest-homeassistant (CI). Skippés proprement hors CI. Aucun réseau :
faux MQTT mémoire + SpyPublisher mémoire uniquement.
"""
from __future__ import annotations

import json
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
    from datetime import datetime, timezone
    from types import SimpleNamespace

    import pytest

    from homeassistant.core import Context, HomeAssistant
    from homeassistant.exceptions import ServiceValidationError

    from custom_components.edilkamin_heat import gates as gates_mod
    from custom_components.edilkamin_heat import repairs as repairs_mod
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
            DOMAIN, service, data or {}, blocking=True, context=context
        )

    def _states_by_key(hass):
        return {
            state.attributes.get("edilkamin_key"): state
            for state in hass.states.async_all()
            if state.attributes.get("edilkamin_key")
        }

    def _iso_now_plus(seconds=1):
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace(
            "+00:00", "Z"
        )

    def _base_snapshot(**overrides):
        snap = {
            "authority_mode": "esp",
            "authority_state": {
                "v": 1,
                "mode": "esp",
                "auto_ignite": False,
                "at": "2026-12-26T10:00:00Z",
            },
            "bridge_online": True,
            "fresh": True,
            "stale": False,
            "stove_reachable": False,
            "planner_state": "failsafe:uncertain",
            "last_result": "uncertain",
            "override": {},
            "override_state": {},
            "override_mode": "stop",
            "heating_state": "uncertain",
            "uncertain": True,
            "alarm_active": False,
            "safe_active": False,
            "maintenance": True,
            "time_valid": "OFF",
            "schedule_valid": False,
            "command_result": {},
            "command_in_flight": False,
            "bridge_alert": None,
            "diag_fresh": True,
            "diag_provenance": "ok",
            "firmware_supported": True,
            "auto_ignite_capability": True,
            "u1_resolved": True,
            "auto_ignite_kill_switch": False,
            "auto_ignite_current": False,
            "ignition_count_today": 0,
        }
        snap.update(overrides)
        return snap

    async def test_f03_system_stop_uncertain_without_confirm_ha(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        runtime = entry.runtime_data
        runtime.gates = gates_mod.m3_unlocked_gates()
        runtime.gateway.gates = runtime.gates
        runtime.flags.observe = False
        runtime.flags.parent_actions = True
        runtime.gateway.flags = runtime.flags
        runtime.gateway._authority_mode = "esp"
        snap = _base_snapshot()
        runtime.coordinator.command_snapshot = lambda: snap
        runtime.gateway.state_provider = lambda: snap
        calls = []

        def _publisher(topic_called, payload, **kwargs):
            calls.append((topic_called, payload, kwargs))
            parsed = json.loads(payload)
            snap["command_result"] = {
                "v": 1,
                "id": parsed["id"],
                "status": "confirmed",
                "at": _iso_now_plus(1),
            }

        runtime.gateway.publisher = _publisher
        # System context (no context.user_id): allowed in uncertain without confirm token.
        await _call(
            hass,
            "stop",
            {"config_entry_id": entry.entry_id},
            user_id=None,
        )
        await hass.async_block_till_done()
        assert len(calls) == 1
        topic_called, payload, kwargs = calls[0]
        assert topic_called == "edilkamin/322707E4/override/set"
        parsed = json.loads(payload)
        assert parsed["action"] == "stop"
        assert "confirm" not in parsed
        assert kwargs.get("qos") == 0
        assert kwargs.get("retain") is False
        assert runtime.gateway.publishes == 1
        assert runtime.gateway.timeouts == 0
        assert runtime.gateway.uncertain_locked is False
        assert any(
            event.get("event") == "command_confirmed"
            and event.get("role") == "system"
            and event.get("action") == "stop"
            for event in runtime.coordinator.journal
        )
        assert fake.publish_calls == []
        # Parent without explicit confirm is still refused in uncertain (0 extra publish).
        _fake_auth(hass, monkeypatch)
        with pytest.raises(ServiceValidationError) as excinfo:
            await _call(
                hass,
                "stop",
                {"config_entry_id": entry.entry_id},
                user_id="parent-1",
            )
        assert "confirm_required" in str(excinfo.value)
        assert len(calls) == 1
        assert fake.publish_calls == []

    async def test_f09_maintenance_binary_sensor_reflects_only_when_allowed(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        runtime = entry.runtime_data
        coordinator = runtime.coordinator
        by_key = _states_by_key(hass)
        maintenance = by_key["maintenance"]
        # Live locked: always false even if local coordinator flag were forced.
        coordinator.maintenance_mode = True
        coordinator.async_set_updated_data(coordinator._build_snapshot())
        await hass.async_block_till_done()
        maintenance = _states_by_key(hass)["maintenance"]
        assert maintenance.state == "off"
        assert maintenance.attributes.get("maintenance_mode_available") is False
        assert maintenance.attributes.get("reason") == "maintenance_locked"
        # Gates M3 + observe=false: entity reflects real coordinator flag.
        runtime.gates = gates_mod.m3_unlocked_gates()
        runtime.gateway.gates = runtime.gates
        runtime.flags.observe = False
        runtime.gateway.flags = runtime.flags
        coordinator.async_set_updated_data(coordinator._build_snapshot())
        await hass.async_block_till_done()
        maintenance = _states_by_key(hass)["maintenance"]
        assert maintenance.state == "on"
        assert maintenance.attributes.get("maintenance_mode_available") is True
        assert maintenance.attributes.get("reason") == "maintenance_enabled"
        assert maintenance.attributes.get("local_only") is True
        assert maintenance.attributes.get("affects_stop") is False
        coordinator.maintenance_mode = False
        coordinator.async_set_updated_data(coordinator._build_snapshot())
        await hass.async_block_till_done()
        maintenance = _states_by_key(hass)["maintenance"]
        assert maintenance.state == "off"
        assert maintenance.attributes.get("reason") == "maintenance_disabled"
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0

    async def test_f12_auto_ignite_sensor_effective_vs_firmware_and_kill_switch(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        runtime = entry.runtime_data
        fake.feed(
            topic(DEFAULT_BRIDGE_ID, "planner/diag/state"),
            json.dumps(
                {
                    "ignition_count_today": 1,
                    "auto_ignite_capability": True,
                    "u1_resolved": True,
                    "diag_at": _iso_now_plus(0),
                    "firmware_version": "2026.12.26-schedRC1f",
                    "double_writer_count": 0,
                }
            ),
        )
        fake.feed(
            topic(DEFAULT_BRIDGE_ID, "authority/state"),
            '{"v":1,"mode":"esp","auto_ignite":true,"at":"2026-12-26T10:00:00Z","by":"ha"}',
        )
        await hass.async_block_till_done()
        auto_state = _states_by_key(hass)["auto_ignite"]
        # Never display raw firmware true as an authorised "on" while locked.
        assert auto_state.state == "off"
        assert auto_state.attributes.get("current_firmware_auto_ignite") is True
        assert auto_state.attributes.get("firmware_auto_ignite") is True
        assert auto_state.attributes.get("effective_auto_ignite") is False
        assert auto_state.attributes.get("locked") is True
        assert auto_state.attributes.get("m0_forced_off") is not True
        assert auto_state.attributes.get("forced_false") is not True
        assert auto_state.attributes.get("diag_fresh") is True
        assert auto_state.attributes.get("firmware_capability") is True
        assert auto_state.attributes.get("u1_resolved") is True
        assert auto_state.attributes.get("kill_switch_active") is False
        # Kill-switch active: future true blocked, firmware true remains explicit.
        runtime.flags.auto_ignite_kill_switch = True
        runtime.gateway.flags = runtime.flags
        runtime.coordinator.async_set_updated_data(
            runtime.coordinator._build_snapshot()
        )
        await hass.async_block_till_done()
        auto_state = _states_by_key(hass)["auto_ignite"]
        assert auto_state.state == "off"
        assert auto_state.attributes.get("current_firmware_auto_ignite") is True
        assert auto_state.attributes.get("effective_auto_ignite") is False
        assert auto_state.attributes.get("kill_switch_active") is True
        assert (
            auto_state.attributes.get("kill_switch_state")
            == "active_firmware_unconfirmed"
        )
        assert (
            auto_state.attributes.get("kill_switch_firmware_confirmed_false")
            is False
        )
        assert auto_state.attributes.get("firmware_auto_ignite_confirmed_false") is False
        diagnostics = await async_get_config_entry_diagnostics(hass, entry)
        auto_diag = diagnostics["auto_ignite"]
        assert auto_diag["current_firmware_auto_ignite"] is True
        assert auto_diag["effective_auto_ignite"] is False
        assert auto_diag["kill_switch_state"] == "active_firmware_unconfirmed"
        assert auto_diag["diag_fresh"] is True
        assert fake.publish_calls == []
        assert runtime.gateway.publishes == 0

    async def test_f15_coordinator_diag_provenance_fresh_and_repair(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        coordinator = entry.runtime_data.coordinator
        fixed = datetime(2026, 12, 26, 10, 1, 0, tzinfo=timezone.utc)
        coordinator._clock = lambda: fixed
        diag_topic = topic(DEFAULT_BRIDGE_ID, "planner/diag/state")
        base = {
            "auto_ignite_capability": True,
            "u1_resolved": True,
            "diag_at": "2026-12-26T10:00:00Z",
            "firmware_version": "2026.12.26-schedRC1f",
        }
        fake.feed(diag_topic, json.dumps(base))
        snapshot = coordinator.command_snapshot()
        assert snapshot["diag_fresh"] is True
        assert snapshot["diag_provenance"] == "ok"
        assert snapshot["auto_ignite_capability"] is True
        assert snapshot["u1_resolved"] is True
        assert snapshot["diag_age_s"] == 60.0
        # Missing timestamp -> fail closed.
        fake.feed(
            diag_topic,
            json.dumps(
                {
                    "auto_ignite_capability": True,
                    "u1_resolved": True,
                    "firmware_version": "2026.12.26-schedRC1f",
                }
            ),
        )
        snapshot = coordinator.command_snapshot()
        assert snapshot["diag_fresh"] is False
        assert snapshot["diag_provenance"] == "missing_timestamp"
        assert snapshot["auto_ignite_capability"] is False
        assert snapshot["u1_resolved"] is False
        # Stale timestamp.
        fake.feed(
            diag_topic,
            json.dumps({**base, "diag_at": "2026-12-26T09:00:00Z"}),
        )
        snapshot = coordinator.command_snapshot()
        assert snapshot["diag_fresh"] is False
        assert snapshot["diag_provenance"] == "stale_diag"
        assert snapshot["auto_ignite_capability"] is False
        # Unsupported firmware marker.
        fake.feed(
            diag_topic,
            json.dumps({**base, "firmware_version": "2025.01-legacy"}),
        )
        snapshot = coordinator.command_snapshot()
        assert snapshot["diag_fresh"] is False
        assert snapshot["diag_provenance"] == "unsupported_firmware"
        # Fresh again + informative repair on refusal.
        fake.feed(diag_topic, json.dumps(base))
        coordinator.note_auto_ignite_refusal("rejected:u1_unresolved")
        repair_snapshot = coordinator._repair_snapshot()
        assert repair_snapshot["auto_ignite_u1_unresolved"] is True
        decisions = repairs_mod.compute_repair_decisions(
            DEFAULT_BRIDGE_ID, repair_snapshot
        )
        assert any(d.key == "auto_ignite_u1_unresolved" for d in decisions)
        coordinator.note_auto_ignite_refusal(None)
        assert (
            coordinator._repair_snapshot()["auto_ignite_u1_unresolved"] is False
        )
        assert not any(
            d.key == "auto_ignite_u1_unresolved"
            for d in repairs_mod.compute_repair_decisions(
                DEFAULT_BRIDGE_ID, coordinator._repair_snapshot()
            )
        )
        assert fake.publish_calls == []

    async def test_f11_english_switch_reason_and_alert_engine_language(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        hass.config.language = "en"
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        switch = _states_by_key(hass)["observation_mode"]
        assert "read-only" in str(switch.attributes.get("locked_reason"))
        assert "lecture seule" not in str(switch.attributes.get("locked_reason"))
        coordinator = entry.runtime_data.coordinator
        assert coordinator.alert_engine.language == "en"
        # EN admin alert title/message (no French hardcoded residual).
        events = coordinator.alert_engine.evaluate(
            {"alarm_active": True, "condition_age_s": 61.0}
        )
        assert events
        assert events[0].title
        assert "Heating —" not in events[0].title
        assert "stove" in events[0].title.lower() or "alarm" in events[0].title.lower()
        assert "Heating" not in events[0].admin_message
        assert "alarm" in events[0].admin_message.lower()
        assert fake.publish_calls == []
