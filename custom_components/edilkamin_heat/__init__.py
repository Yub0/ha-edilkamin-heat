"""Edilkamin Heat custom integration — M5 offline, gates locked, 0 publish."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, Optional

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError, Unauthorized
from homeassistant.helpers import config_validation as cv
import voluptuous as vol

from .alerts import ALERT_KEYS, AlertEngine
from .command_services import (
    async_register_command_services,
    async_unregister_command_services,
)
from .const import (
    COMMAND_CONFIRMATION_TIMEOUT_S,
    CONF_BRIDGE_ID,
    CONF_CONFIG_ENTRY_ID,
    CONF_FLAGS,
    DEFAULT_BRIDGE_ID,
    DOMAIN,
    FLAG_KEYS,
    LOGGER,
    SCHEDULE_CONFIRMATION_TIMEOUT_S,
    SERVICE_ACKNOWLEDGE_ALERT,
    SERVICE_SET_CAPABILITY_FLAGS,
)
from .coordinator import EdilkaminCoordinator, RawStateStore
from .flags import CapabilityFlags, from_options, validate_flags
from .gates import GateStatus, locked_gates
from .gateway import CommandGateway
from .panels import async_register_panels, async_unregister_panels
from .repairs import async_delete_bridge_issues, async_sync_repairs

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.SWITCH]


@dataclass
class EdilkaminRuntimeData:
    """Typed runtime data stored on ``entry.runtime_data``."""

    coordinator: EdilkaminCoordinator
    gateway: CommandGateway
    flags: CapabilityFlags
    store: RawStateStore
    bridge_id: str
    alerts: AlertEngine
    gates: GateStatus = field(default_factory=locked_gates)

    @property
    def alert_engine(self) -> AlertEngine:
        return self.alerts


async def _m0_publish_disabled(*args: Any, **kwargs: Any) -> None:
    """Injected publisher: unreachable by construction, never publishes.

    In observe/shadow/locked gates the gateway refuses before ever calling the
    publisher. Even if the guard were bypassed, this function only raises:
    there is no MQTT publish API import anywhere in the integration.
    """
    raise RuntimeError("mqtt_publish_disabled_in_m0")


def _effective_flags(
    options: Mapping[str, Any], gates: Optional[GateStatus] = None
) -> CapabilityFlags:
    merged: Dict[str, Any] = {}
    if isinstance(options, Mapping):
        merged.update(options)
        nested = options.get(CONF_FLAGS)
        if isinstance(nested, Mapping):
            merged.update(nested)
    return from_options(merged, gates=gates)


def _service_schema() -> vol.Schema:
    fields: Dict[Any, Any] = {
        vol.Optional(CONF_CONFIG_ENTRY_ID): cv.string,
        vol.Optional("flags"): dict,
    }
    for key in FLAG_KEYS:
        fields[vol.Optional(key)] = cv.boolean
    return vol.Schema(fields)


async def _async_handle_set_capability_flags(hass: HomeAssistant, call: ServiceCall) -> None:
    """Admin-only local flags update. Never publishes; refuses non-M0 flags."""
    user_id = call.context.user_id
    if not user_id:
        raise Unauthorized(context=call.context)
    user = await hass.auth.async_get_user(user_id)
    if user is None or not getattr(user, "is_admin", False):
        raise Unauthorized(context=call.context)

    proposed: Dict[str, Any] = {}
    raw_flags = call.data.get("flags")
    if isinstance(raw_flags, Mapping):
        proposed.update(raw_flags)
    for key in FLAG_KEYS:
        if key in call.data:
            proposed[key] = call.data[key]
    if not proposed:
        raise ServiceValidationError("invalid_flags: no capability flag provided")

    gates = locked_gates()
    # Refuse any locked capability or auto_ignite=true before touching options.
    error = validate_flags(proposed, gates=gates)
    if error is not None:
        for config_entry in hass.config_entries.async_entries(DOMAIN):
            runtime = getattr(config_entry, "runtime_data", None)
            if runtime is not None and getattr(runtime, "coordinator", None) is not None:
                runtime.coordinator.record_event(
                    "flags_refused", reason=error, user_id=user_id
                )
        raise ServiceValidationError("capability_flags_refused: {error}".format(error=error))

    entries = list(hass.config_entries.async_entries(DOMAIN))
    target_entry_id = call.data.get(CONF_CONFIG_ENTRY_ID)
    if target_entry_id:
        entries = [entry for entry in entries if entry.entry_id == target_entry_id]
        if not entries:
            raise ServiceValidationError("no_matching_config_entry")
    elif len(entries) > 1:
        # Multi-bridge: never update all bridges silently.
        raise ServiceValidationError("config_entry_id_required")
    elif not entries:
        raise ServiceValidationError("no_matching_config_entry")

    for entry in entries:
        current_options = dict(getattr(entry, "options", {}) or {})
        current_flags = _effective_flags(current_options, gates=gates).to_dict()
        merged_flags = dict(current_flags)
        merged_flags.update(proposed)
        merged_error = validate_flags(merged_flags, gates=gates)
        if merged_error is not None:
            raise ServiceValidationError(
                "capability_flags_refused: {error}".format(error=merged_error)
            )
        new_flags = from_options(merged_flags, gates=gates).to_dict()
        kill_switched = (
            bool(new_flags.get("auto_ignite_kill_switch", False))
            != bool(current_flags.get("auto_ignite_kill_switch", False))
        )
        new_options = dict(current_options)
        new_options[CONF_FLAGS] = new_flags
        hass.config_entries.async_update_entry(entry, options=new_options)
        # Reload so the new local flags/gateway take effect (still 0 publish).
        await hass.config_entries.async_reload(entry.entry_id)
        runtime = getattr(entry, "runtime_data", None)
        if runtime is not None and getattr(runtime, "coordinator", None) is not None:
            runtime.coordinator.record_event(
                "flags_updated",
                flags=new_flags,
                user_id=user_id,
            )
            if kill_switched:
                runtime.coordinator.record_event(
                    "auto_ignite_kill_switch_engaged"
                    if new_flags.get("auto_ignite_kill_switch") is True
                    else "auto_ignite_kill_switch_released",
                    user_id=user_id,
                )


def _acknowledge_schema() -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(CONF_CONFIG_ENTRY_ID): cv.string,
            vol.Required("key"): cv.string,
        }
    )


async def _async_handle_acknowledge_alert(
    hass: HomeAssistant, call: ServiceCall
) -> None:
    """Admin-only local alert acknowledgement (no reset, 0 publish, 0 notify)."""
    user_id = call.context.user_id
    if not user_id:
        raise Unauthorized(context=call.context)
    user = await hass.auth.async_get_user(user_id)
    if user is None or not getattr(user, "is_admin", False):
        raise Unauthorized(context=call.context)
    raw_key = call.data.get("key")
    key = raw_key.strip() if isinstance(raw_key, str) else ""
    entries = list(hass.config_entries.async_entries(DOMAIN))
    if key not in ALERT_KEYS:
        for config_entry in entries:
            runtime = getattr(config_entry, "runtime_data", None)
            if runtime is not None and getattr(runtime, "coordinator", None) is not None:
                runtime.coordinator.record_event(
                    "alert_ack_refused", key=key, user_id=user_id
                )
        raise ServiceValidationError(
            "unknown_alert_key: {key}".format(key=key)
        )
    target_entry_id = call.data.get(CONF_CONFIG_ENTRY_ID)
    if target_entry_id:
        entries = [entry for entry in entries if entry.entry_id == target_entry_id]
        if not entries:
            raise ServiceValidationError("no_matching_config_entry")
    elif len(entries) > 1:
        # Multi-bridge: never acknowledge silently across all bridges.
        raise ServiceValidationError("config_entry_id_required")
    elif not entries:
        raise ServiceValidationError("no_matching_config_entry")
    for entry in entries:
        runtime = getattr(entry, "runtime_data", None)
        if runtime is None:
            continue
        acknowledged = runtime.alerts.acknowledge(key)
        if acknowledged:
            runtime.coordinator._schedule_alert_state_save()
        runtime.coordinator.record_event(
            "alert_acknowledged" if acknowledged else "alert_ack_noop",
            key=key,
            user_id=user_id,
        )


def _register_services(hass: HomeAssistant) -> None:
    if not hass.services.has_service(DOMAIN, SERVICE_SET_CAPABILITY_FLAGS):

        async def _handle(call: ServiceCall) -> None:
            await _async_handle_set_capability_flags(hass, call)

        hass.services.async_register(
            DOMAIN,
            SERVICE_SET_CAPABILITY_FLAGS,
            _handle,
            schema=_service_schema(),
        )
    if not hass.services.has_service(DOMAIN, SERVICE_ACKNOWLEDGE_ALERT):

        async def _handle_ack(call: ServiceCall) -> None:
            await _async_handle_acknowledge_alert(hass, call)

        hass.services.async_register(
            DOMAIN,
            SERVICE_ACKNOWLEDGE_ALERT,
            _handle_ack,
            schema=_acknowledge_schema(),
        )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up one bridge entry with locked M3 gates and 0 publish."""
    bridge_id = str(entry.data.get(CONF_BRIDGE_ID) or DEFAULT_BRIDGE_ID).strip().upper()
    gates = locked_gates()
    flags = _effective_flags(entry.options or {}, gates=gates)
    # Belt-and-suspenders: live gates locked => observe=True, active flags off.
    if not gates.m3_actions_ready():
        flags.observe = True
        flags.parent_actions = False
        flags.safe_reset_admin = False
        flags.admin_planning = False
        flags.deadman = False
    if not gates.m4_planning_ready():
        flags.admin_planning = False
    flags.auto_ignite = False

    coordinator = EdilkaminCoordinator(hass, entry, bridge_id, flags)
    gateway = CommandGateway(
        flags=flags,
        authority_mode="shadow",
        publisher=_m0_publish_disabled,
        bridge_id=bridge_id,
        journal=coordinator.journal,
        gates=gates,
        state_provider=coordinator.command_snapshot,
        confirmation_timeout_s=COMMAND_CONFIRMATION_TIMEOUT_S,
        schedule_confirmation_timeout_s=SCHEDULE_CONFIRMATION_TIMEOUT_S,
        state_listener=coordinator.on_command_state_change,
    )
    coordinator.attach_gateway(gateway)
    # Best effort: restore the uncertain lock and local schedule draft before
    # exposing runtime data (0 publish, no replay).
    try:
        await coordinator.async_load_command_state()
    except Exception:
        LOGGER.debug("Command state restore skipped", exc_info=True)
    try:
        await coordinator.async_load_schedule_draft()
    except Exception:
        LOGGER.debug("Schedule draft restore skipped", exc_info=True)
    entry.runtime_data = EdilkaminRuntimeData(
        coordinator=coordinator,
        gateway=gateway,
        flags=flags,
        store=coordinator.store,
        bridge_id=bridge_id,
        alerts=coordinator.alert_engine,
        gates=gates,
    )
    try:
        await coordinator.async_load_alert_state()
        await coordinator.async_detect_discovery_conflict()
        await coordinator.async_start()
        await coordinator.async_config_entry_first_refresh()
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except Exception as err:
        coordinator.setup_error = str(err) or "setup_failed"
        try:
            await async_sync_repairs(
                hass, entry, coordinator._repair_snapshot(), bridge_id
            )
        except Exception:
            LOGGER.debug("Setup error repair sync failed", exc_info=True)
        raise
    _register_services(hass)
    await async_register_command_services(hass)
    try:
        await async_register_panels(hass, entry)
    except Exception:
        LOGGER.debug("Panel registration failed", exc_info=True)
    # Reevaluate alerts at setup and again once HA is fully started.
    try:
        await coordinator.async_evaluate_alerts(reason="setup")
    except Exception:
        LOGGER.debug("Setup supervision tick failed", exc_info=True)
    coordinator.async_register_start_listener()
    try:
        coordinator._schedule_repair_sync(force=True)
    except Exception:
        LOGGER.debug("Repair sync failed", exc_info=True)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload cleanly: panels, platforms, MQTT subscriptions and timers."""
    try:
        await async_unregister_panels(hass, entry)
    except Exception:
        LOGGER.debug("Panel unregistration failed", exc_info=True)
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    runtime = getattr(entry, "runtime_data", None)
    if runtime is not None and getattr(runtime, "coordinator", None) is not None:
        await runtime.coordinator.async_shutdown()
        try:
            await runtime.coordinator.async_flush_command_state(
                getattr(runtime, "gateway", None)
            )
        except Exception:
            LOGGER.debug("Command state flush failed", exc_info=True)
        try:
            await runtime.coordinator.async_flush_schedule_draft()
        except Exception:
            LOGGER.debug("Schedule draft flush failed", exc_info=True)
    try:
        bridge_for_cleanup = (
            getattr(runtime, "bridge_id", None)
            if runtime is not None
            else None
        ) or str((entry.data or {}).get(CONF_BRIDGE_ID) or DEFAULT_BRIDGE_ID)
        await async_delete_bridge_issues(hass, bridge_for_cleanup)
    except Exception:
        LOGGER.debug("Repair cleanup failed", exc_info=True)
    if unload_ok:
        others = [
            other
            for other in hass.config_entries.async_entries(DOMAIN)
            if other.entry_id != entry.entry_id
            and other.state is ConfigEntryState.LOADED
        ]
        if not others:
            for service in (SERVICE_SET_CAPABILITY_FLAGS, SERVICE_ACKNOWLEDGE_ALERT):
                if hass.services.has_service(DOMAIN, service):
                    hass.services.async_remove(DOMAIN, service)
            await async_unregister_command_services(hass)
    LOGGER.debug("Unloaded edilkamin_heat entry %s", entry.entry_id)
    return unload_ok
