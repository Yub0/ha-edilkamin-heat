"""Tests HA des diagnostics caviardés, bornés, déterministes (pytest-homeassistant).

Skippés proprement hors CI (homeassistant/pytest absents) pour ne pas casser la
découverte ``unittest`` locale. Spy publish = 0, aucune donnée perso en clair.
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
    from datetime import datetime, timezone
    from types import SimpleNamespace

    from homeassistant.core import HomeAssistant

    from custom_components.edilkamin_heat.const import (
        CONF_FLAGS,
        DIAGNOSTICS_JOURNAL_LIMIT,
        DIAGNOSTICS_MAX_VALUE_CHARS,
        DOMAIN,
        INTEGRATION_VERSION,
        MAX_DIAGNOSTICS_BYTES,
    )
    from custom_components.edilkamin_heat.diagnostics import (
        async_get_config_entry_diagnostics,
        async_get_device_diagnostics,
    )
    from custom_components.edilkamin_heat.protocol import topic
    from fixture_loader import golden_states
    from ha_helpers import (
        DEFAULT_BRIDGE_ID,
        create_entry_via_flow,
        patch_probe,
        prepare_hass,
    )

    REDACTED = "**REDACTED**"

    def _freeze_clock(entry):
        fixed = datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)
        coordinator = entry.runtime_data.coordinator
        coordinator._clock = lambda: fixed
        coordinator.store._clock = lambda: fixed
        return fixed

    async def test_diagnostics_redacted_valid_json_bounded_deterministic(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(
            hass,
            bridge_id=DEFAULT_BRIDGE_ID,
            options_input={
                "contact_name": "Maman Test",
                "contact_phone": "0601020304",
                "notify_service": "notify.mobile_app_secret",
            },
        )
        _freeze_clock(entry)
        secrets = [
            "https://hc-ping.com/SECRET-UUID",
            "https://kuma.example/SECRET-KUMA",
            "tok_live_SECRET",
            "0601020304",
            "0700000000",
            "Maman Test",
            "notify.mobile_app_secret",
            "https://nested.example/SECRET-NESTED",
            "user-secret-UUID-123",
            "context-user-SECRET-456",
            "journal-user-SECRET-789",
        ]
        hass.config_entries.async_update_entry(
            entry,
            options={
                **dict(entry.options),
                "deadman_url": secrets[0],
                "ping_url": secrets[1],
                "token": secrets[2],
                "user_id": secrets[8],
                "context_user_id": secrets[9],
                "Nested": {
                    "CONTACT_PHONE": secrets[4],
                    "Deadman-Url": secrets[7],
                    "USER-ID": secrets[8],
                    "safe": "visible-value",
                },
            },
        )
        coordinator = entry.runtime_data.coordinator
        coordinator.record_event("flags_updated", user_id=secrets[10], flags={"observe": True})
        # Rejoue des états golden + un refus gateway (0 publish).
        golden = golden_states()["topics"]
        fake.feed(
            topic(DEFAULT_BRIDGE_ID, "authority/state"),
            golden["authority/state"]["cases"][0]["payload"],
        )
        fake.feed(
            topic(DEFAULT_BRIDGE_ID, "schedule/state"),
            golden["schedule/state"]["cases"][0]["payload"],
        )
        fake.feed(
            topic(DEFAULT_BRIDGE_ID, "bridge/last_seen"),
            golden["bridge/last_seen"]["cases"][0]["payload"],
        )
        fake.feed(topic(DEFAULT_BRIDGE_ID, "time_valid/state"), "ON")
        fake.feed(topic(DEFAULT_BRIDGE_ID, "time_source/state"), "sntp")
        fake.feed(
            topic(DEFAULT_BRIDGE_ID, "time/last_sync/state"),
            "2026-12-25T10:00:00Z",
        )
        await hass.async_block_till_done()
        result = await entry.runtime_data.gateway.async_send(
            "override/set", '{"v":1,"id":"a","action":"stop"}'
        )
        assert result.ok is False
        assert result.reason == "observe_read_only"

        diagnostics = await async_get_config_entry_diagnostics(hass, entry)
        # Export JSON valide (sérialisable strictement, sans default=str).
        raw_json = json.dumps(diagnostics, sort_keys=True)
        assert json.loads(raw_json) == json.loads(raw_json)
        assert len(raw_json.encode("utf-8")) <= MAX_DIAGNOSTICS_BYTES
        assert REDACTED in raw_json
        for secret in secrets:
            assert secret not in raw_json, f"secret en clair: {secret}"

        assert diagnostics["integration"]["version"] == INTEGRATION_VERSION
        assert diagnostics["integration"]["read_only"] is True
        assert diagnostics["flags"]["observe"] is True
        assert diagnostics["flags"]["auto_ignite"] is False
        assert diagnostics["flags"]["deadman"] is False
        assert diagnostics["flags"]["alerts"] is False
        assert "alerts" in diagnostics
        assert set(diagnostics["alerts"]["keys"]) == {
            "alarm_active",
            "bridge_offline",
            "uncertain",
            "heating_expected_off",
            "target_day_missed",
            "cold_room",
            "invalid_program",
            "abnormal_reboot",
            "time_invalid",
            "planner_suspended",
            "plan_rejected",
        }
        assert len(diagnostics["alerts"]["severities"]) == 11
        assert diagnostics["alerts"]["summary"]["total"] == 0
        assert diagnostics["alerts"]["active"] == []
        assert diagnostics["locked_capabilities"]["observation"] == {"alerts": False}
        assert diagnostics["locked_capabilities"]["deadman"] == {
            "value": False,
            "reason": "capability_deferred_deadman",
        }
        assert diagnostics["locked_capabilities"]["auto_ignite"] == {
            "value": False,
            "reason": "auto_ignite_locked",
        }
        assert diagnostics["locked_capabilities"]["observe"] == {
            "value": True,
            "reason": "observe_locked",
        }
        for key in ("parent_actions", "admin_planning", "safe_reset_admin"):
            assert diagnostics["locked_capabilities"]["active_locked_until_m3"][key][
                "value"
            ] is False
            assert diagnostics["locked_capabilities"]["active_locked_until_m3"][key][
                "reason"
            ] == "capability_locked_until_m3:{key}".format(key=key)
        assert diagnostics["counters"]["publishes"] == 0
        assert diagnostics["counters"]["refused"] >= 1
        assert diagnostics["entry"]["options"]["contact_phone"] == REDACTED
        assert diagnostics["entry"]["options"]["contact_name"] == REDACTED
        assert diagnostics["entry"]["options"]["notify_service"] == REDACTED
        assert diagnostics["entry"]["options"]["deadman_url"] == REDACTED
        assert diagnostics["entry"]["options"]["ping_url"] == REDACTED
        assert diagnostics["entry"]["options"]["token"] == REDACTED
        assert diagnostics["entry"]["options"]["user_id"] == REDACTED
        assert diagnostics["entry"]["options"]["context_user_id"] == REDACTED
        assert diagnostics["entry"]["options"]["Nested"]["CONTACT_PHONE"] == REDACTED
        assert diagnostics["entry"]["options"]["Nested"]["Deadman-Url"] == REDACTED
        assert diagnostics["entry"]["options"]["Nested"]["USER-ID"] == REDACTED
        assert diagnostics["entry"]["options"]["Nested"]["safe"] == "visible-value"
        assert diagnostics["entry"]["options"][CONF_FLAGS]["observe"] is True

        # Cohérence états / fraîcheur / santé horloge (horloge figée 12:00:00Z,
        # heartbeat golden 10:00:00Z → périmé de 7200 s).
        assert diagnostics["states"]["schedule/state"]["value"]["hash"] == "c32cac64"
        assert diagnostics["states"]["authority/state"]["value"]["mode"] == "esp"
        assert diagnostics["states"]["bridge/last_seen"]["value"]["boot_count"] == 7
        freshness = diagnostics["freshness"]
        assert freshness["fresh"] is False
        assert freshness["stale"] is True
        assert freshness["online"] is False
        assert abs(float(freshness["age_s"]) - 7200.0) < 1.0
        assert diagnostics["clock_health"] == {
            "time_valid": "ON",
            "time_source": "sntp",
            "last_sync": "2026-12-25T10:00:00Z",
        }
        assert diagnostics["journal"]
        assert all("payload" not in item for item in diagnostics["journal"])

        # Déterministe avec horloge figée.
        diagnostics_2 = await async_get_config_entry_diagnostics(hass, entry)
        assert json.dumps(diagnostics_2, sort_keys=True) == raw_json
        assert fake.publish_calls == []
        assert entry.runtime_data.gateway.publishes == 0

    async def test_diagnostics_bounds_journal_and_long_values(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        _freeze_clock(entry)
        coordinator = entry.runtime_data.coordinator
        long_value = "L" * (DIAGNOSTICS_MAX_VALUE_CHARS + 200)
        # Écrit dans le store sans notifier les entités (valeur volontairement longue).
        coordinator.store.apply("bridge/alert/state", long_value)
        for index in range(260):
            coordinator.record_event("test_event", index=index, detail="é" * 100)
        assert len(coordinator.journal) <= 200
        diagnostics = await async_get_config_entry_diagnostics(hass, entry)
        dumped = json.dumps(diagnostics, sort_keys=True)
        assert len(dumped.encode("utf-8")) <= MAX_DIAGNOSTICS_BYTES
        assert len(diagnostics["journal"]) <= DIAGNOSTICS_JOURNAL_LIMIT
        assert diagnostics["counters"]["journal_total"] <= 200
        assert diagnostics["counters"]["journal_exported"] <= DIAGNOSTICS_JOURNAL_LIMIT
        alert_value = diagnostics["states"]["bridge/alert/state"]["value"]
        assert isinstance(alert_value, str)
        assert alert_value.endswith("...[truncated]")
        assert len(alert_value) <= DIAGNOSTICS_MAX_VALUE_CHARS + len("...[truncated]")
        assert long_value not in dumped
        assert fake.publish_calls == []

    async def test_device_diagnostics_redacted_and_zero_publish(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(
            hass,
            bridge_id=DEFAULT_BRIDGE_ID,
            options_input={"contact_phone": "0611223344"},
        )
        _freeze_clock(entry)
        entry.runtime_data.coordinator.record_event(
            "flags_updated", user_id="journal-user-SECRET-device"
        )
        device = SimpleNamespace(
            id="device-1",
            name="Poêle Salon",
            manufacturer="Edilkamin",
            model="ESP32 MQTT Bridge",
            sw_version=INTEGRATION_VERSION,
            identifiers={(DOMAIN, DEFAULT_BRIDGE_ID)},
        )
        diagnostics = await async_get_device_diagnostics(hass, entry, device)
        dumped = json.dumps(diagnostics, sort_keys=True)
        assert diagnostics["device"]["id"] == "device-1"
        assert f"{DOMAIN}:{DEFAULT_BRIDGE_ID}" in diagnostics["device"]["identifiers"]
        assert "0611223344" not in dumped
        assert "journal-user-SECRET-device" not in dumped
        assert REDACTED in dumped
        assert len(dumped.encode("utf-8")) <= MAX_DIAGNOSTICS_BYTES
        assert diagnostics["counters"]["publishes"] == 0
        assert fake.publish_calls == []
