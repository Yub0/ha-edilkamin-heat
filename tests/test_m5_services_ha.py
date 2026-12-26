"""Tests Home Assistant M5 : service set_auto_ignite gaté, kill-switch, diagnostics/entités.

pytest + pytest-homeassistant (CI). Skippés proprement hors CI. Aucun réseau :
faux MQTT mémoire + SpyPublisher mémoire uniquement.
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
    from datetime import datetime, timezone
    from types import SimpleNamespace

    import pytest

    from homeassistant.core import Context, HomeAssistant
    from homeassistant.exceptions import ServiceValidationError, Unauthorized

    from custom_components.edilkamin_heat import gates as gates_mod
    from custom_components.edilkamin_heat.const import CONF_FLAGS, DOMAIN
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

    def _snapshot(**overrides):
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
            "stove_reachable": True,
            "planner_state": "auto",
            "last_result": "confirmed",
            "override": {},
            "override_state": {},
            "override_mode": None,
            "heating_state": "off",
            "uncertain": False,
            "alarm_active": False,
            "safe_active": False,
            "maintenance": False,
            "time_valid": "ON",
            "schedule_valid": True,
            "command_result": {},
            "command_in_flight": False,
            "bridge_alert": None,
            "auto_ignite_capability": True,
            "u1_resolved": True,
            "auto_ignite_kill_switch": False,
            "auto_ignite_current": False,
            "ignition_count_today": 0,
            "diag_fresh": True,
            "diag_provenance": "ok",
            "firmware_supported": True,
        }
        snap.update(overrides)
        return snap

    def _iso_now_plus(seconds=1):
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace(
            "+00:00", "Z"
        )

    def _enable_m5_test_runtime(runtime, *, kill_switch=False):
        runtime.gates = gates_mod.m5_unlocked_gates()
        runtime.gateway.gates = runtime.gates
        runtime.flags.observe = False
        runtime.flags.auto_ignite = not kill_switch
        runtime.flags.auto_ignite_kill_switch = kill_switch
        runtime.gateway.flags = runtime.flags
        runtime.gateway._authority_mode = "esp"

    class _Assertions:
        def assertEqual(self, left, right, msg=None):
            assert left == right, msg or f"{left!r} != {right!r}"

        def assertNotEqual(self, left, right, msg=None):
            assert left != right, msg or f"{left!r} == {right!r}"

        def assertIs(self, left, right, msg=None):
            assert left is right, msg or f"{left!r} is not {right!r}"

        def assertIn(self, needle, haystack, msg=None):
            assert needle in haystack, msg or f"{needle!r} not in {haystack!r}"

        def assertTrue(self, value, msg=None):
            assert value, msg or f"{value!r} is not true"

        def assertFalse(self, value, msg=None):
            assert not value, msg or f"{value!r} is not false"

        def assertLessEqual(self, left, right, msg=None):
            assert left <= right, msg or f"{left!r} > {right!r}"

    class TestM5ServicesHA(_Assertions):
        async def test_live_service_refuses_true_authorized_and_atomic_zero_publish(
            self, hass: HomeAssistant, monkeypatch
        ):
            fake = prepare_hass(hass, monkeypatch)
            patch_probe(monkeypatch)
            entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
            _fake_auth(hass, monkeypatch)
            runtime = entry.runtime_data
            calls = _spy_publisher(runtime)
            data = {"config_entry_id": entry.entry_id, "auto_ignite": True, "confirmed": True}
            for user_id in (None, "parent-1", "ghost"):
                with pytest.raises(Unauthorized):
                    await _call(hass, "set_auto_ignite", data, user_id=user_id)
            for confirmed in (False, True, "true", 1):
                with pytest.raises(ServiceValidationError) as excinfo:
                    await _call(
                        hass,
                        "set_auto_ignite",
                        {
                            "config_entry_id": entry.entry_id,
                            "auto_ignite": True,
                            "confirmed": confirmed,
                        },
                        user_id="admin-1",
                    )
                self.assertIn("auto_ignite_locked", str(excinfo.value))
            refused = (
                {"auto_ignite": "true"},
                {"auto_ignite": 1},
                {"auto_ignite": [True]},
                {"auto_ignite": {"v": True}},
                {"auto_ignite": None},
                {"enabled": "false"},
                {"value": 0},
                {"auto_ignite": True, "enabled": False},
                {"auto_ignite": False, "enabled": True},
            )
            for payload in refused:
                with pytest.raises(ServiceValidationError):
                    await _call(
                        hass,
                        "set_auto_ignite",
                        {"config_entry_id": entry.entry_id, "confirmed": True, **payload},
                        user_id="admin-1",
                    )
            # false is an explicit local refusal in live (0 publish, never ambiguous success).
            for payload in (
                {"auto_ignite": False},
                {"enabled": False},
                {"value": False},
            ):
                with pytest.raises(ServiceValidationError) as excinfo:
                    await _call(
                        hass,
                        "set_auto_ignite",
                        {"config_entry_id": entry.entry_id, **payload},
                        user_id="admin-1",
                    )
                self.assertIn("noop_local_firmware_unchanged", str(excinfo.value))
            await hass.async_block_till_done()
            self.assertEqual(calls, [])
            self.assertEqual(fake.publish_calls, [])
            self.assertEqual(runtime.gateway.publishes, 0)
            self.assertIs(runtime.flags.auto_ignite, False)
            self.assertIs(runtime.flags.observe, True)
            self.assertTrue(
                any("auto_ignite_locked_noop" in repr(e) for e in runtime.coordinator.journal)
            )

        async def test_kill_switch_local_admin_persists_blocks_true_zero_publish(
            self, hass: HomeAssistant, monkeypatch
        ):
            fake = prepare_hass(hass, monkeypatch)
            patch_probe(monkeypatch)
            entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
            _fake_auth(hass, monkeypatch)
            calls = _spy_publisher(entry.runtime_data)
            # Non-admin / system refused for the local kill-switch flag.
            for user_id in (None, "parent-1"):
                with pytest.raises(Unauthorized):
                    await _call(
                        hass,
                        "set_capability_flags",
                        {
                            "config_entry_id": entry.entry_id,
                            "flags": {"auto_ignite_kill_switch": True},
                        },
                        user_id=user_id,
                    )
            await _call(
                hass,
                "set_capability_flags",
                {
                    "config_entry_id": entry.entry_id,
                    "flags": {"auto_ignite_kill_switch": True},
                },
                user_id="admin-1",
            )
            await hass.async_block_till_done()
            runtime = entry.runtime_data
            self.assertIs(entry.options[CONF_FLAGS]["auto_ignite_kill_switch"], True)
            self.assertIs(entry.options[CONF_FLAGS]["auto_ignite"], False)
            self.assertIs(runtime.flags.auto_ignite_kill_switch, True)
            self.assertIs(runtime.flags.auto_ignite, False)
            self.assertIs(runtime.flags.observe, True)
            self.assertTrue(
                any(
                    "auto_ignite_kill_switch_engaged" in repr(e)
                    for e in runtime.coordinator.journal
                )
            )
            # true stays blocked with explicit kill-switch token (0 publish).
            calls2 = _spy_publisher(runtime)
            with pytest.raises(ServiceValidationError) as excinfo:
                await _call(
                    hass,
                    "set_auto_ignite",
                    {
                        "config_entry_id": entry.entry_id,
                        "auto_ignite": True,
                        "confirmed": True,
                    },
                    user_id="admin-1",
                )
            self.assertIn("auto_ignite_kill_switch_active", str(excinfo.value))
            # false with kill-switch in live stays local 0 publish (explicit refusal).
            with pytest.raises(ServiceValidationError) as excinfo:
                await _call(
                    hass,
                    "set_auto_ignite",
                    {"config_entry_id": entry.entry_id, "auto_ignite": False, "confirmed": True},
                    user_id="admin-1",
                )
            self.assertIn("noop_local_firmware_unchanged", str(excinfo.value))
            await hass.async_block_till_done()
            self.assertEqual(calls, [])
            self.assertEqual(calls2, [])
            self.assertEqual(fake.publish_calls, [])
            self.assertEqual(runtime.gateway.publishes, 0)
            # Releasing the kill-switch is also admin local and journalised.
            await _call(
                hass,
                "set_capability_flags",
                {
                    "config_entry_id": entry.entry_id,
                    "flags": {"auto_ignite_kill_switch": False},
                },
                user_id="admin-1",
            )
            await hass.async_block_till_done()
            self.assertIs(entry.options[CONF_FLAGS]["auto_ignite_kill_switch"], False)
            self.assertIs(entry.runtime_data.flags.auto_ignite_kill_switch, False)
            self.assertIs(entry.runtime_data.flags.auto_ignite, False)
            self.assertTrue(
                any(
                    "auto_ignite_kill_switch_released" in repr(e)
                    for e in entry.runtime_data.coordinator.journal
                )
            )
            self.assertEqual(fake.publish_calls, [])
            self.assertEqual(entry.runtime_data.gateway.publishes, 0)

        async def test_m5_test_only_service_success_single_publish_authority_set(
            self, hass: HomeAssistant, monkeypatch
        ):
            fake = prepare_hass(hass, monkeypatch)
            patch_probe(monkeypatch)
            entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
            _fake_auth(hass, monkeypatch)
            runtime = entry.runtime_data
            _enable_m5_test_runtime(runtime)
            snap = _snapshot()
            runtime.coordinator.command_snapshot = lambda: snap
            runtime.gateway.state_provider = lambda: snap
            calls = []

            def _publisher(topic_called, payload, **kwargs):
                calls.append((topic_called, payload, kwargs))
                parsed = json.loads(payload)
                snap["authority_state"] = {
                    "v": 1,
                    "mode": "esp",
                    "auto_ignite": parsed["auto_ignite"],
                    "at": _iso_now_plus(1),
                }

            runtime.gateway.publisher = _publisher
            await _call(
                hass,
                "set_auto_ignite",
                {
                    "config_entry_id": entry.entry_id,
                    "auto_ignite": True,
                    "confirmed": True,
                },
                user_id="admin-1",
            )
            await hass.async_block_till_done()
            self.assertEqual(len(calls), 1)
            topic_called, payload, kwargs = calls[0]
            self.assertEqual(topic_called, "edilkamin/322707E4/authority/set")
            parsed = json.loads(payload)
            self.assertIs(parsed["auto_ignite"], True)
            self.assertEqual(parsed["mode"], "esp")
            self.assertLessEqual(len(payload.encode("utf-8")), 96)
            self.assertEqual(kwargs.get("qos"), 0)
            self.assertIs(kwargs.get("retain"), False)
            self.assertEqual(runtime.gateway.publishes, 1)
            self.assertEqual(runtime.gateway.timeouts, 0)
            self.assertFalse(runtime.gateway.uncertain_locked)
            self.assertTrue(
                any(
                    "auto_ignite_enabled" in repr(e)
                    for e in runtime.coordinator.journal
                )
            )
            self.assertEqual(fake.publish_calls, [])
            self.assertTrue(
                all("override/set" not in call[0] for call in calls),
                "aucun ordre override/allumage",
            )

        async def test_m5_rejected_u1_unresolved_mapped_fr_never_success_no_retry(
            self, hass: HomeAssistant, monkeypatch
        ):
            fake = prepare_hass(hass, monkeypatch)
            patch_probe(monkeypatch)
            entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
            _fake_auth(hass, monkeypatch)
            runtime = entry.runtime_data
            _enable_m5_test_runtime(runtime)
            snap = _snapshot()
            runtime.coordinator.command_snapshot = lambda: snap
            runtime.gateway.state_provider = lambda: snap
            calls = []

            def _publisher(topic_called, payload, **kwargs):
                calls.append((topic_called, payload, kwargs))
                parsed = json.loads(payload)
                snap["command_result"] = {
                    "v": 1,
                    "id": parsed["id"],
                    "status": "rejected:u1_unresolved",
                    "at": _iso_now_plus(1),
                }

            runtime.gateway.publisher = _publisher
            with pytest.raises(ServiceValidationError) as excinfo:
                await _call(
                    hass,
                    "set_auto_ignite",
                    {
                        "config_entry_id": entry.entry_id,
                        "auto_ignite": True,
                        "confirmed": True,
                    },
                    user_id="admin-1",
                )
            text = str(excinfo.value)
            self.assertIn("rejected:u1_unresolved", text)
            self.assertIn("U1 non résolu", text)
            await hass.async_block_till_done()
            self.assertEqual(len(calls), 1)
            self.assertEqual(runtime.gateway.publishes, 1)
            self.assertEqual(runtime.gateway.timeouts, 0)
            self.assertFalse(runtime.gateway.uncertain_locked)
            self.assertTrue(
                any("auto_ignite_rejected" in repr(e) for e in runtime.coordinator.journal)
            )
            self.assertEqual(fake.publish_calls, [])

        async def test_m5_kill_switch_deactivation_confirmed_single_publish_false(
            self, hass: HomeAssistant, monkeypatch
        ):
            fake = prepare_hass(hass, monkeypatch)
            patch_probe(monkeypatch)
            entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
            _fake_auth(hass, monkeypatch)
            runtime = entry.runtime_data
            _enable_m5_test_runtime(runtime, kill_switch=True)
            snap = _snapshot(
                auto_ignite_kill_switch=True,
                authority_state={
                    "v": 1,
                    "mode": "esp",
                    "auto_ignite": True,
                    "at": "2026-12-26T10:00:00Z",
                },
            )
            runtime.coordinator.command_snapshot = lambda: snap
            runtime.gateway.state_provider = lambda: snap
            calls = []

            def _publisher(topic_called, payload, **kwargs):
                calls.append((topic_called, payload, kwargs))
                parsed = json.loads(payload)
                snap["authority_state"] = {
                    "v": 1,
                    "mode": "esp",
                    "auto_ignite": parsed["auto_ignite"],
                    "at": _iso_now_plus(1),
                }

            runtime.gateway.publisher = _publisher
            with pytest.raises(ServiceValidationError) as excinfo:
                await _call(
                    hass,
                    "set_auto_ignite",
                    {
                        "config_entry_id": entry.entry_id,
                        "auto_ignite": False,
                    },
                    user_id="admin-1",
                )
            self.assertIn("confirm_required", str(excinfo.value))
            self.assertEqual(calls, [])
            await _call(
                hass,
                "set_auto_ignite",
                {
                    "config_entry_id": entry.entry_id,
                    "auto_ignite": False,
                    "confirmed": True,
                },
                user_id="admin-1",
            )
            await hass.async_block_till_done()
            self.assertEqual(len(calls), 1)
            topic_called, payload, kwargs = calls[0]
            self.assertEqual(topic_called, "edilkamin/322707E4/authority/set")
            parsed = json.loads(payload)
            self.assertIs(parsed["auto_ignite"], False)
            self.assertEqual(parsed["mode"], "esp")
            self.assertLessEqual(len(payload.encode("utf-8")), 96)
            self.assertEqual(kwargs.get("qos"), 0)
            self.assertIs(kwargs.get("retain"), False)
            self.assertEqual(runtime.gateway.publishes, 1)
            self.assertFalse(runtime.gateway.uncertain_locked)
            self.assertTrue(
                any(
                    "auto_ignite_kill_switch_deactivated" in repr(e)
                    for e in runtime.coordinator.journal
                )
            )
            self.assertEqual(fake.publish_calls, [])

        async def test_live_sensor_diagnostics_auto_ignite_read_only_and_forged_clamped(
            self, hass: HomeAssistant, monkeypatch
        ):
            fake = prepare_hass(hass, monkeypatch)
            patch_probe(monkeypatch)
            entry = await create_entry_via_flow(hass, bridge_id=DEFAULT_BRIDGE_ID)
            _fake_auth(hass, monkeypatch)
            runtime = entry.runtime_data
            calls = _spy_publisher(runtime)
            fake.feed(
                topic(DEFAULT_BRIDGE_ID, "planner/diag/state"),
                json.dumps(
                    {
                        "ignition_count_today": 1,
                        "auto_ignite_capability": True,
                        "u1_resolved": True,
                        "double_writer_count": 0,
                        "diag_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                        "firmware_version": "2026.12.26-schedRC1f",
                    }
                ),
            )
            fake.feed(
                topic(DEFAULT_BRIDGE_ID, "authority/state"),
                '{"v":1,"mode":"esp","auto_ignite":false,"at":"2026-12-26T10:00:00Z","by":"ha"}',
            )
            await hass.async_block_till_done()
            # Auto-ignite sensor remains locked in live with read-only counter.
            states = {
                state.attributes.get("edilkamin_key"): state
                for state in hass.states.async_all()
                if state.attributes.get("edilkamin_key")
            }
            auto_state = states["auto_ignite"]
            self.assertIs(auto_state.attributes.get("locked"), True)
            self.assertEqual(auto_state.attributes.get("lock_reason"), "auto_ignite_locked")
            self.assertIs(auto_state.attributes.get("m0_forced_off"), True)
            self.assertIs(auto_state.attributes.get("firmware_capability"), True)
            self.assertIs(auto_state.attributes.get("u1_resolved"), True)
            self.assertIs(auto_state.attributes.get("kill_switch_active"), False)
            self.assertIs(auto_state.attributes.get("retroactive_ignition"), False)
            self.assertIs(auto_state.attributes.get("immediate_ignition_on_enable"), False)
            self.assertEqual(auto_state.attributes.get("max_ignitions_per_day"), 1)
            self.assertIs(auto_state.attributes.get("read_only"), True)
            self.assertEqual(auto_state.attributes.get("ignition_count_today"), 1)
            count_state = states["planner_ignition_count_today"]
            self.assertEqual(count_state.state, "1")
            self.assertEqual(count_state.attributes.get("max_per_day"), 1)
            self.assertIs(count_state.attributes.get("read_only"), True)
            diagnostics = await async_get_config_entry_diagnostics(hass, entry)
            auto_diag = diagnostics["auto_ignite"]
            self.assertIs(auto_diag["locked"], True)
            self.assertEqual(auto_diag["reason"], "auto_ignite_locked")
            self.assertIs(auto_diag["gates_ready"], False)
            self.assertIs(auto_diag["firmware_capability"], True)
            self.assertIs(auto_diag["u1_resolved"], True)
            self.assertIs(auto_diag["kill_switch_active"], False)
            self.assertIs(auto_diag["retroactive_ignition"], False)
            self.assertIs(auto_diag["immediate_ignition_on_enable"], False)
            self.assertEqual(auto_diag["max_ignitions_per_day"], 1)
            self.assertEqual(auto_diag["ignition_count_today"], 1)
            self.assertIs(auto_diag["read_only"], True)
            self.assertEqual(
                diagnostics["locked_capabilities"]["auto_ignite"],
                {"value": False, "reason": "auto_ignite_locked"},
            )
            self.assertIs(diagnostics["flags"]["auto_ignite"], False)
            # Forged options reloaded: auto_ignite/observe clamped, 0 publish.
            forged = dict(entry.options)
            forged[CONF_FLAGS] = {
                "observe": False,
                "alerts": True,
                "parent_actions": True,
                "admin_planning": True,
                "deadman": True,
                "safe_reset_admin": True,
                "auto_ignite": True,
                "auto_ignite_kill_switch": False,
            }
            hass.config_entries.async_update_entry(entry, options=forged)
            await hass.config_entries.async_reload(entry.entry_id)
            await hass.async_block_till_done()
            runtime2 = entry.runtime_data
            self.assertIs(runtime2.flags.observe, True)
            self.assertIs(runtime2.flags.auto_ignite, False)
            self.assertIs(runtime2.flags.auto_ignite_kill_switch, False)
            with pytest.raises(ServiceValidationError):
                await _call(
                    hass,
                    "set_auto_ignite",
                    {
                        "config_entry_id": entry.entry_id,
                        "auto_ignite": True,
                        "confirmed": True,
                    },
                    user_id="admin-1",
                )
            self.assertEqual(calls, [])
            self.assertEqual(fake.publish_calls, [])
            self.assertEqual(runtime.gateway.publishes, 0)
            self.assertEqual(runtime2.gateway.publishes, 0)
            self.assertEqual(len(fake.active_subscriptions), 18)


if __name__ == "__main__":
    unittest.main()
