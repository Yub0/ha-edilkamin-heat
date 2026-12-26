"""Tests HA du coordinateur push / RawStateStore / fraîcheur (pytest-homeassistant).

Skippés proprement hors CI (homeassistant/pytest absents). Spy publish = 0.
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
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace

    import pytest

    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.update_coordinator import UpdateFailed

    try:
        from homeassistant.helpers.update_coordinator import UpdateFailedUnreachable
    except ImportError:  # pragma: no cover - compatibilité
        UpdateFailedUnreachable = UpdateFailed

    from custom_components.edilkamin_heat.coordinator import (
        EdilkaminCoordinator,
        RawStateStore,
    )
    from custom_components.edilkamin_heat.protocol import STATE_SUFFIXES, topic
    from fixture_loader import golden_states
    from ha_helpers import (
        DEFAULT_BRIDGE_ID,
        create_entry_via_flow,
        patch_probe,
        prepare_hass,
    )

    def _golden_cases():
        return golden_states()["topics"]

    async def test_subscriptions_all_18_topics_zero_publish(hass: HomeAssistant, monkeypatch):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        from homeassistant.core import HassJobType, get_hassjob_callable_job_type
        assert get_hassjob_callable_job_type(
            entry.runtime_data.coordinator._make_callback("authority/state")
        ) == HassJobType.Callback
        assert fake.active_topics == sorted(
            topic(DEFAULT_BRIDGE_ID, suffix) for suffix in STATE_SUFFIXES
        )
        assert len(fake.active_subscriptions) == 18
        assert all(rec["qos"] == 1 for rec in fake.active_subscriptions)
        assert all(rec["encoding"] == "utf-8" for rec in fake.active_subscriptions)
        assert fake.publish_calls == []
        assert entry.runtime_data.coordinator.store.states == {}

    async def test_retained_states_replayed_and_snapshot(hass: HomeAssistant, monkeypatch):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        coordinator = entry.runtime_data.coordinator
        topics = _golden_cases()
        for suffix, spec in topics.items():
            payload = spec["cases"][0]["payload"]
            delivered = fake.feed(topic(DEFAULT_BRIDGE_ID, suffix), payload)
            assert delivered == 1, suffix
        await hass.async_block_till_done()

        assert len(coordinator.store) == 18
        assert set(coordinator.store.states) == set(STATE_SUFFIXES)
        for suffix in STATE_SUFFIXES:
            record = coordinator.store.get(suffix)
            assert record is not None and record["valid"] is True, suffix
        assert coordinator.store.json_value("schedule/state")["hash"] == "c32cac64"
        assert coordinator.store.value("planner/state") == "auto"
        assert coordinator.store.value("bridge/availability") == "ONLINE"
        assert coordinator.authority_mode == "esp"
        assert coordinator.stove_reachable is True
        assert coordinator.data["states"]["schedule/status"]["value"]["status"] == "validated"
        assert entry.runtime_data.gateway.authority_mode == "esp"
        # Observe reste forcé : même avec autorité esp reçue, 0 publish.
        result = await entry.runtime_data.gateway.async_send(
            "override/set", '{"v":1,"id":"a","action":"stop"}'
        )
        assert result.reason == "observe_read_only"
        assert fake.publish_calls == []
        assert entry.runtime_data.gateway.publishes == 0

    async def test_reconnect_without_reload_reuses_subscriptions(
        hass: HomeAssistant, monkeypatch
    ):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        coordinator = entry.runtime_data.coordinator
        assert len(fake.subscribe_calls) == 18
        fake.feed(topic(DEFAULT_BRIDGE_ID, "planner/state"), "auto")
        fake.feed(topic(DEFAULT_BRIDGE_ID, "bridge/availability"), "OFFLINE")
        fake.feed(topic(DEFAULT_BRIDGE_ID, "bridge/availability"), "ONLINE")
        fake.feed(topic(DEFAULT_BRIDGE_ID, "stove_reachable/state"), "ON")
        await hass.async_block_till_done()
        assert entry.runtime_data.coordinator is coordinator
        assert len(fake.subscribe_calls) == 18
        assert len(fake.active_subscriptions) == 18
        assert coordinator.availability == "ONLINE"
        assert coordinator.stove_reachable is True
        assert coordinator.store.value("planner/state") == "auto"
        assert fake.publish_calls == []

    async def test_invalid_and_empty_payloads_tolerated(hass: HomeAssistant, monkeypatch):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        coordinator = entry.runtime_data.coordinator
        fake.feed(topic(DEFAULT_BRIDGE_ID, "planner/state"), "auto")
        fake.feed(topic(DEFAULT_BRIDGE_ID, "bridge/availability"), "ONLINE")
        fake.feed(topic(DEFAULT_BRIDGE_ID, "authority/state"), '{"v":1,"mode":"shadow"}')
        # Vide / espaces : ignorés, n'écrasent pas l'état valide.
        assert coordinator.store.apply("planner/state", "") is None
        assert coordinator.store.apply("planner/state", "   ") is None
        assert coordinator.store.apply("bridge/availability", "\t") is None
        fake.feed(topic(DEFAULT_BRIDGE_ID, "planner/state"), "")
        fake.feed(topic(DEFAULT_BRIDGE_ID, "planner/state"), "   ")
        await hass.async_block_till_done()
        assert coordinator.store.value("planner/state") == "auto"
        assert coordinator.store.value("bridge/availability") == "ONLINE"
        # JSON invalide : entrée inconnue (valid=False) sans crash.
        fake.feed(topic(DEFAULT_BRIDGE_ID, "authority/state"), "{broken")
        fake.feed(topic(DEFAULT_BRIDGE_ID, "planner/diag/state"), "[]")
        # Type trompeur sur topic token.
        fake.feed(topic(DEFAULT_BRIDGE_ID, "planner/state"), '{"state":"auto"}')
        await hass.async_block_till_done()
        bad = coordinator.store.get("authority/state")
        assert bad is not None and bad["valid"] is False and bad["value"] is None
        diag = coordinator.store.get("planner/diag/state")
        assert diag is not None and diag["valid"] is False and diag["value"] is None
        planner = coordinator.store.get("planner/state")
        assert planner is not None and planner["valid"] is False
        # Payload binaire invalide UTF-8 : ignoré sans exception.
        assert RawStateStore(DEFAULT_BRIDGE_ID).apply("planner/state", b"\xff\xfe") is None
        assert len(fake.active_subscriptions) == 18
        assert fake.publish_calls == []

    async def test_freshness_injected_clock_and_availability(
        hass: HomeAssistant, monkeypatch
    ):
        prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        clock = {"now": datetime(2026, 12, 25, 12, 0, 10, tzinfo=timezone.utc)}
        coordinator = EdilkaminCoordinator(
            hass, entry, DEFAULT_BRIDGE_ID, clock=lambda: clock["now"]
        )
        coordinator.store.apply(
            "bridge/last_seen",
            '{"at":"2026-12-25T12:00:00Z","uptime_s":10,"heap":1000,'
            '"rssi":-50,"reset_reason":"POWERON","boot_count":1}',
        )
        coordinator.store.apply("bridge/availability", "ONLINE")
        fresh = coordinator.freshness()
        assert fresh["fresh"] is True
        assert fresh["stale"] is False
        assert fresh["online"] is True
        assert abs(float(fresh["age_s"]) - 10.0) < 0.5
        assert coordinator.bridge_online is True

        clock["now"] = clock["now"] + timedelta(seconds=200)
        stale = coordinator.freshness()
        assert stale["fresh"] is False
        assert stale["stale"] is True
        assert stale["online"] is False
        assert coordinator.bridge_online is False

        # Heartbeat frais mais LWT OFFLINE => hors ligne.
        clock["now"] = datetime(2026, 12, 25, 12, 0, 20, tzinfo=timezone.utc)
        coordinator.store.apply("bridge/availability", "OFFLINE")
        offline = coordinator.freshness()
        assert offline["fresh"] is True
        assert offline["online"] is False
        assert coordinator.bridge_online is False

        # Timestamp naïf refusé -> inconnu/périmé.
        coordinator.store.apply(
            "bridge/last_seen", '{"at":"2026-12-25T12:00:00","uptime_s":10}'
        )
        naive = coordinator.freshness()
        assert naive["fresh"] is False
        assert naive["stale"] is True
        assert naive["online"] is False

        assert entry.runtime_data.coordinator._gateway is entry.runtime_data.gateway
        assert entry.runtime_data.gateway.publishes == 0

    async def test_periodic_update_pending_and_unreachable(hass: HomeAssistant, monkeypatch):
        prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        clock = {"now": datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)}
        coordinator = EdilkaminCoordinator(
            hass, entry, DEFAULT_BRIDGE_ID, clock=lambda: clock["now"]
        )
        pending = await coordinator._async_update_data()
        assert pending["pending"] is True
        assert pending["bridge_online"] is False

        coordinator.store.apply(
            "bridge/last_seen",
            '{"at":"2026-12-25T10:00:00Z","uptime_s":1,"heap":1,'
            '"rssi":-50,"reset_reason":"POWERON","boot_count":1}',
        )
        coordinator.store.apply("bridge/availability", "ONLINE")
        with pytest.raises(UpdateFailedUnreachable):
            await coordinator._async_update_data()

        coordinator.store.apply(
            "bridge/last_seen",
            '{"at":"2026-12-25T11:59:30Z","uptime_s":1,"heap":1,'
            '"rssi":-50,"reset_reason":"POWERON","boot_count":1}',
        )
        snapshot = await coordinator._async_update_data()
        assert snapshot["freshness"]["fresh"] is True
        assert snapshot["bridge_online"] is True

    async def test_journal_bounded_to_200_transitions(hass: HomeAssistant, monkeypatch):
        prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
        clock = {"now": datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)}
        coordinator = EdilkaminCoordinator(
            hass, entry, DEFAULT_BRIDGE_ID, clock=lambda: clock["now"]
        )
        for index in range(230):
            token = "OFFLINE" if index % 2 == 0 else "ONLINE"
            coordinator._handle_message(
                "bridge/availability", SimpleNamespace(payload=token)
            )
        assert len(coordinator.journal) > 0
        assert len(coordinator.journal) <= 200
        assert all("event" in item and "ts" in item for item in coordinator.journal)
        assert all("payload" not in item for item in coordinator.journal)

    async def test_multi_bridge_state_isolated(hass: HomeAssistant, monkeypatch):
        fake = prepare_hass(hass, monkeypatch)
        patch_probe(monkeypatch)
        entry_a = await create_entry_via_flow(hass, bridge_id="AAAAAAAA")
        entry_b = await create_entry_via_flow(hass, bridge_id="BBBBBBBB")
        assert entry_a.entry_id != entry_b.entry_id
        assert len(fake.active_subscriptions) == 36
        assert "edilkamin/AAAAAAAA/authority/state" in fake.active_topics
        assert "edilkamin/BBBBBBBB/authority/state" in fake.active_topics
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
        assert entry_a.runtime_data.coordinator is not entry_b.runtime_data.coordinator
        assert entry_a.runtime_data.gateway is not entry_b.runtime_data.gateway
        assert fake.publish_calls == []
