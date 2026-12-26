"""Home Assistant glue for the M3/M4 command services (offline, 0 publish).

This module registers the parent and admin M3 services and enforces the
server-side authorization boundary:

* the role is resolved exclusively from ``call.context.user_id`` and
  ``hass.auth.async_get_user`` (never from service data);
* admin-only services require an existing Home Assistant admin user, otherwise
  ``Unauthorized`` is raised before any command logic;
* multi-bridge installations require an explicit ``config_entry_id``;
* every write-capable action goes through ``runtime.gateway.async_execute``,
  which is the single publication path and stays locked by default (live gates
  are locked, observe is true, and the live publisher raises).

No direct MQTT call, no network import and no Second writer exist here.
"""
from __future__ import annotations

import inspect
from typing import Any, Dict, Mapping, Optional, Tuple

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError, Unauthorized
from homeassistant.helpers import config_validation as cv

from .auto_ignite import auto_ignite_refusal_message
from .commands import (
    ROLE_ADMIN,
    ROLE_PARENT,
    ROLE_SYSTEM,
)
from .const import (
    ADMIN_SERVICES,
    CONF_CONFIG_ENTRY_ID,
    DOMAIN,
    LOGGER,
    M3_SERVICES,
    M4_SERVICES,
    PARENT_SERVICES,
    SERVICE_ADJUST,
    SERVICE_ADOPT_SCHEDULE,
    SERVICE_PUBLISH_SCHEDULE,
    SERVICE_RELOAD_DIAGNOSTICS,
    SERVICE_RESET_ALARM,
    SERVICE_SAFE,
    SERVICE_SCHEDULE_SAVE_DRAFT,
    SERVICE_SET_AUTHORITY,
    SERVICE_SET_AUTO_IGNITE,
    SERVICE_SET_MAINTENANCE,
    SERVICE_SET_MANUAL,
    SERVICE_SET_PROFILE,
    SERVICE_SYNC_TIME,
)
from .schedule import (
    extract_schedule_state,
    from_mapping as schedule_from_mapping,
    parse_schedule,
    schedule_hash_hex,
    validate_publication as validate_schedule_publication,
)

#: Service actions that only require an admin token (strict server check).
ADMIN_ONLY_ACTIONS = frozenset(ADMIN_SERVICES) | frozenset(M4_SERVICES)
PARENT_SERVICE_ACTIONS = frozenset(PARENT_SERVICES)
REGISTERED_SERVICES = tuple(dict.fromkeys(M3_SERVICES + M4_SERVICES))


def _raw_value(value: Any) -> Any:
    """Voluptuous pass-through validator; strict checks live in the gateway."""
    return value


def _base_schema_fields(include_parent_extras: bool = False) -> Dict[Any, Any]:
    fields: Dict[Any, Any] = {
        vol.Optional(CONF_CONFIG_ENTRY_ID): cv.string,
        vol.Optional("confirmed", default=False): _raw_value,
    }
    if include_parent_extras:
        # Accepted for cross-service payload ergonomics; ignored unless the
        # target service consumes them (the gateway validates real params).
        fields[vol.Optional("value")] = _raw_value
        fields[vol.Optional("temperature")] = _raw_value
        fields[vol.Optional("profile")] = _raw_value
    return fields


def service_schema(service_name: str) -> vol.Schema:
    """Return the strict voluptuous schema for one M3 service."""
    if service_name in PARENT_SERVICE_ACTIONS:
        return vol.Schema(_base_schema_fields(include_parent_extras=True))
    if service_name == SERVICE_SAFE:
        fields = _base_schema_fields()
        fields[vol.Optional("enabled")] = _raw_value
        fields[vol.Optional("value")] = _raw_value
        return vol.Schema(fields)
    if service_name == SERVICE_RESET_ALARM:
        fields = _base_schema_fields()
        fields[vol.Optional("cause")] = _raw_value
        return vol.Schema(fields)
    if service_name == SERVICE_SET_AUTHORITY:
        fields = _base_schema_fields()
        fields[vol.Optional("mode")] = _raw_value
        fields[vol.Optional("auto_ignite")] = _raw_value
        return vol.Schema(fields)
    if service_name == SERVICE_SYNC_TIME:
        fields = _base_schema_fields()
        fields[vol.Optional("epoch")] = _raw_value
        return vol.Schema(fields)
    if service_name == SERVICE_SET_AUTO_IGNITE:
        fields = _base_schema_fields()
        fields[vol.Optional("auto_ignite")] = _raw_value
        fields[vol.Optional("enabled")] = _raw_value
        fields[vol.Optional("value")] = _raw_value
        return vol.Schema(fields)
    if service_name == SERVICE_SET_MAINTENANCE:
        fields = _base_schema_fields()
        fields[vol.Optional("enabled")] = _raw_value
        return vol.Schema(fields)
    if service_name == SERVICE_PUBLISH_SCHEDULE:
        fields = _base_schema_fields()
        fields[vol.Optional("schedule")] = _raw_value
        fields[vol.Optional("draft")] = _raw_value
        return vol.Schema(fields)
    if service_name == SERVICE_SCHEDULE_SAVE_DRAFT:
        fields = _base_schema_fields()
        fields[vol.Required("schedule")] = _raw_value
        return vol.Schema(fields)
    if service_name == SERVICE_ADOPT_SCHEDULE:
        return vol.Schema(_base_schema_fields())
    # reload_diagnostics
    return vol.Schema(_base_schema_fields())


async def _resolve_identity(
    hass: HomeAssistant, call: ServiceCall
) -> Tuple[str, Optional[str], Any]:
    """Resolve the caller role strictly from the HA context user id."""
    user_id = call.context.user_id
    if not user_id:
        return ROLE_SYSTEM, None, None
    user = await hass.auth.async_get_user(user_id)
    if user is None:
        raise Unauthorized(context=call.context)
    if getattr(user, "is_admin", False) is True:
        return ROLE_ADMIN, user_id, user
    return ROLE_PARENT, user_id, user


def _audit_target_entry(hass: HomeAssistant, call: ServiceCall) -> Any:
    entries = list(hass.config_entries.async_entries(DOMAIN))
    target = call.data.get(CONF_CONFIG_ENTRY_ID)
    if target:
        for entry in entries:
            if entry.entry_id == target:
                return entry
        return None
    if len(entries) == 1:
        return entries[0]
    return None


def _record_denial(
    hass: HomeAssistant,
    call: ServiceCall,
    service_name: str,
    role: str,
    user_id: Optional[str],
) -> None:
    entry = _audit_target_entry(hass, call)
    if entry is None:
        return
    runtime = getattr(entry, "runtime_data", None)
    coordinator = getattr(runtime, "coordinator", None) if runtime is not None else None
    if coordinator is None:
        return
    try:
        coordinator.record_event(
            "command_refused",
            action=service_name,
            role=role,
            reason="unauthorized",
            user_id=user_id,
        )
    except Exception:  # pragma: no cover - defensive audit
        LOGGER.debug("Denied command audit failed", exc_info=True)


async def _require_admin(
    hass: HomeAssistant, call: ServiceCall, service_name: str
) -> Optional[str]:
    role, user_id, _user = await _resolve_identity(hass, call)
    if role != ROLE_ADMIN:
        _record_denial(hass, call, service_name, role, user_id)
        raise Unauthorized(context=call.context)
    return user_id


def _resolve_target_entry(hass: HomeAssistant, call: ServiceCall) -> Any:
    entries = list(hass.config_entries.async_entries(DOMAIN))
    target = call.data.get(CONF_CONFIG_ENTRY_ID)
    if target:
        for entry in entries:
            if entry.entry_id == target:
                return entry
        raise ServiceValidationError("no_matching_config_entry")
    if not entries:
        raise ServiceValidationError("no_matching_config_entry")
    if len(entries) > 1:
        raise ServiceValidationError("config_entry_id_required")
    return entries[0]


def _params_for_service(service_name: str, data: Mapping[str, Any]) -> Dict[str, Any]:
    if service_name in (SERVICE_ADJUST, SERVICE_SET_MANUAL):
        if "value" in data:
            return {"value": data.get("value")}
        if "temperature" in data:
            return {"value": data.get("temperature")}
        return {}
    if service_name == SERVICE_SET_PROFILE:
        if "profile" in data:
            return {"profile": data.get("profile")}
        return {}
    if service_name == SERVICE_SAFE:
        if "enabled" in data:
            return {"enabled": data.get("enabled")}
        if "value" in data:
            return {"enabled": data.get("value")}
        return {}
    if service_name == SERVICE_RESET_ALARM:
        if "cause" in data:
            return {"cause": data.get("cause")}
        return {}
    if service_name == SERVICE_SET_AUTHORITY:
        params: Dict[str, Any] = {}
        if "mode" in data:
            params["mode"] = data.get("mode")
        if "auto_ignite" in data:
            params["auto_ignite"] = data.get("auto_ignite")
        return params
    if service_name == SERVICE_SYNC_TIME:
        if "epoch" in data:
            return {"epoch": data.get("epoch")}
        return {}
    return {}


def _coordinator_event(
    coordinator: Any,
    event: str,
    **details: Any,
) -> None:
    if coordinator is None:
        return
    recorder = getattr(coordinator, "record_event", None)
    if callable(recorder):
        try:
            recorder(event, **details)
        except Exception:  # pragma: no cover - defensive audit
            LOGGER.debug("Coordinator event failed", exc_info=True)


def _refresh_coordinator(coordinator: Any) -> None:
    """Push a fresh snapshot to entities after a local schedule change."""
    if coordinator is None:
        return
    try:
        builder = getattr(coordinator, "_build_snapshot", None)
        if callable(builder):
            coordinator.async_set_updated_data(builder())
    except Exception:  # pragma: no cover - defensive refresh
        LOGGER.debug("Local schedule refresh failed", exc_info=True)


async def _execute_via_gateway(
    hass: HomeAssistant,
    call: ServiceCall,
    service_name: str,
    role: str,
    user_id: Optional[str],
) -> None:
    entry = _resolve_target_entry(hass, call)
    runtime = getattr(entry, "runtime_data", None)
    gateway = getattr(runtime, "gateway", None) if runtime is not None else None
    coordinator = (
        getattr(runtime, "coordinator", None) if runtime is not None else None
    )
    if gateway is None:
        raise ServiceValidationError("no_matching_config_entry")
    snapshot: Dict[str, Any] = {}
    if coordinator is not None:
        snapshot_builder = getattr(coordinator, "command_snapshot", None)
        if callable(snapshot_builder):
            try:
                snap = snapshot_builder()
                if isinstance(snap, Mapping):
                    snapshot = dict(snap)
            except Exception:  # pragma: no cover - defensive snapshot
                LOGGER.debug("Command snapshot failed", exc_info=True)
    params = _params_for_service(service_name, call.data)
    confirmed = call.data.get("confirmed", False) is True
    result = await gateway.async_execute(
        service_name,
        role=role,
        confirmed=confirmed,
        params=params,
        snapshot=snapshot,
    )
    if not result.ok:
        if getattr(result, "uncertain", False):
            event = "command_uncertain"
        elif getattr(result, "status", None) == "rejected":
            event = "command_rejected"
        else:
            event = "command_refused"
        _coordinator_event(
            coordinator,
            event,
            action=service_name,
            id=getattr(result, "id", None),
            role=role,
            reason=getattr(result, "reason", "refused"),
            user_id=user_id,
        )
        raise ServiceValidationError(
            "command_refused:{reason}".format(
                reason=getattr(result, "reason", "refused")
            )
        )
    _coordinator_event(
        coordinator,
        "command_confirmed",
        action=service_name,
        id=getattr(result, "id", None),
        role=role,
        user_id=user_id,
    )


def _local_actions_ready(
    runtime: Any,
    service_name: str,
    coordinator: Any,
    role: str,
    user_id: Optional[str],
) -> Tuple[bool, Optional[str]]:
    flags = getattr(runtime, "flags", None)
    gates = getattr(runtime, "gates", None)
    ready = False
    if gates is not None:
        method = getattr(gates, "m3_actions_ready", None)
        if callable(method):
            try:
                ready = method() is True
            except Exception:  # pragma: no cover - defensive
                ready = False
    observe = bool(getattr(flags, "observe", True)) if flags is not None else True
    reason: Optional[str] = None
    if observe:
        reason = "observe_read_only"
    elif not ready:
        reason = "capability_locked_until_gates"
    if reason is not None:
        _coordinator_event(
            coordinator,
            "command_refused",
            action=service_name,
            role=role,
            reason=reason,
            user_id=user_id,
        )
        return False, reason
    return True, None


async def _handle_local_diagnostics(
    hass: HomeAssistant, call: ServiceCall, user_id: Optional[str]
) -> None:
    entry = _resolve_target_entry(hass, call)
    runtime = getattr(entry, "runtime_data", None)
    coordinator = (
        getattr(runtime, "coordinator", None) if runtime is not None else None
    )
    allowed, reason = _local_actions_ready(
        runtime, SERVICE_RELOAD_DIAGNOSTICS, coordinator, ROLE_ADMIN, user_id
    )
    if not allowed:
        raise ServiceValidationError("command_refused:{reason}".format(reason=reason))
    _coordinator_event(
        coordinator,
        "diagnostics_reloaded",
        user_id=user_id,
    )
    if coordinator is not None:
        try:
            builder = getattr(coordinator, "_build_snapshot", None)
            if callable(builder):
                coordinator.async_set_updated_data(builder())
        except Exception:  # pragma: no cover - defensive refresh
            LOGGER.debug("Local diagnostics refresh failed", exc_info=True)


async def _handle_local_maintenance(
    hass: HomeAssistant, call: ServiceCall, user_id: Optional[str]
) -> None:
    entry = _resolve_target_entry(hass, call)
    runtime = getattr(entry, "runtime_data", None)
    coordinator = (
        getattr(runtime, "coordinator", None) if runtime is not None else None
    )
    allowed, reason = _local_actions_ready(
        runtime, SERVICE_SET_MAINTENANCE, coordinator, ROLE_ADMIN, user_id
    )
    if not allowed:
        raise ServiceValidationError("command_refused:{reason}".format(reason=reason))
    enabled = call.data.get("enabled")
    if not isinstance(enabled, bool):
        raise ServiceValidationError("command_refused:invalid_params")
    if coordinator is None:
        raise ServiceValidationError("no_matching_config_entry")
    coordinator.maintenance_mode = bool(enabled)
    _coordinator_event(
        coordinator,
        "maintenance_changed",
        enabled=bool(enabled),
        user_id=user_id,
    )
    try:
        builder = getattr(coordinator, "_build_snapshot", None)
        if callable(builder):
            coordinator.async_set_updated_data(builder())
    except Exception:  # pragma: no cover - defensive refresh
        LOGGER.debug("Local maintenance refresh failed", exc_info=True)


async def _maybe_await(value: Any) -> Any:
    if inspect.isawaitable(value):
        return await value
    return value


def _target_runtime(hass: HomeAssistant, call: ServiceCall) -> Tuple[Any, Any, Any]:
    entry = _resolve_target_entry(hass, call)
    runtime = getattr(entry, "runtime_data", None)
    coordinator = (
        getattr(runtime, "coordinator", None) if runtime is not None else None
    )
    gateway = getattr(runtime, "gateway", None) if runtime is not None else None
    return runtime, coordinator, gateway


async def _handle_publish_schedule(
    hass: HomeAssistant, call: ServiceCall, user_id: Optional[str]
) -> None:
    """Publie le planning via CommandGateway (1 publish max, 0 retry)."""
    _runtime, coordinator, gateway = _target_runtime(hass, call)
    if gateway is None:
        raise ServiceValidationError("no_matching_config_entry")
    raw_schedule: Any = None
    if "schedule" in call.data and call.data.get("schedule") is not None:
        raw_schedule = call.data.get("schedule")
    elif "draft" in call.data and call.data.get("draft") is not None:
        raw_schedule = call.data.get("draft")
    elif coordinator is not None:
        draft_mapping = getattr(coordinator, "schedule_draft", None)
        if isinstance(draft_mapping, Mapping):
            raw_schedule = draft_mapping
    if raw_schedule is None:
        _coordinator_event(
            coordinator,
            "command_refused",
            action=SERVICE_PUBLISH_SCHEDULE,
            role=ROLE_ADMIN,
            reason="no_schedule_draft",
            user_id=user_id,
        )
        raise ServiceValidationError("command_refused:no_schedule_draft")
    if not isinstance(raw_schedule, Mapping):
        _coordinator_event(
            coordinator,
            "command_refused",
            action=SERVICE_PUBLISH_SCHEDULE,
            role=ROLE_ADMIN,
            reason="invalid_schedule:invalid_type",
            user_id=user_id,
        )
        raise ServiceValidationError("command_refused:invalid_schedule:invalid_type")
    snapshot: Dict[str, Any] = {}
    if coordinator is not None:
        snapshot_builder = getattr(coordinator, "command_snapshot", None)
        if callable(snapshot_builder):
            try:
                snap = snapshot_builder()
                if isinstance(snap, Mapping):
                    snapshot = dict(snap)
            except Exception:  # pragma: no cover - defensive snapshot
                LOGGER.debug("Command snapshot failed", exc_info=True)
    confirmed = call.data.get("confirmed", False) is True
    result = await gateway.async_execute(
        SERVICE_PUBLISH_SCHEDULE,
        role=ROLE_ADMIN,
        confirmed=confirmed,
        params={"schedule": raw_schedule},
        snapshot=snapshot,
    )
    if not result.ok:
        reason = getattr(result, "reason", "refused")
        status = getattr(result, "status", None)
        uncertain = bool(getattr(result, "uncertain", False))
        if status == "rejected":
            event = "schedule_rejected"
        elif uncertain or status == "uncertain" or reason == "uncertain_timeout":
            event = "schedule_uncertain"
        else:
            event = "command_refused"
        _coordinator_event(
            coordinator,
            event,
            action=SERVICE_PUBLISH_SCHEDULE,
            id=getattr(result, "id", None),
            role=ROLE_ADMIN,
            reason=reason,
            user_id=user_id,
            hash=getattr(result, "schedule_hash", None),
        )
        raise ServiceValidationError(
            "command_refused:{reason}".format(reason=reason)
        )
    schedule_obj, _token = schedule_from_mapping(raw_schedule)
    published = schedule_obj if schedule_obj is not None else raw_schedule
    if coordinator is not None:
        on_published = getattr(coordinator, "on_schedule_published", None)
        if callable(on_published):
            try:
                await _maybe_await(on_published(published))
            except Exception:  # pragma: no cover - best effort persistence
                LOGGER.debug("Schedule published hook failed", exc_info=True)
    _coordinator_event(
        coordinator,
        "schedule_published",
        action=SERVICE_PUBLISH_SCHEDULE,
        id=getattr(result, "id", None),
        role=ROLE_ADMIN,
        user_id=user_id,
        hash=getattr(result, "schedule_hash", None),
        firmware_status=getattr(result, "firmware_status", None),
    )
    _refresh_coordinator(coordinator)


async def _handle_schedule_save_draft(
    hass: HomeAssistant, call: ServiceCall, user_id: Optional[str]
) -> None:
    """Enregistre un brouillon local validé (admin, 0 publish)."""
    _runtime, coordinator, _gateway = _target_runtime(hass, call)
    if coordinator is None:
        raise ServiceValidationError("no_matching_config_entry")
    raw_schedule = call.data.get("schedule")
    if raw_schedule is None:
        schedule = None
        token: Optional[str] = "missing_field"
    elif isinstance(raw_schedule, Mapping):
        schedule, token = schedule_from_mapping(raw_schedule)
    elif isinstance(raw_schedule, (str, bytes, bytearray)):
        schedule, token = parse_schedule(raw_schedule)
    else:
        schedule, token = None, "invalid_type"
    if schedule is None:
        reason = "invalid_schedule:{token}".format(token=token or "invalid_type")
        _coordinator_event(
            coordinator,
            "command_refused",
            action=SERVICE_SCHEDULE_SAVE_DRAFT,
            role=ROLE_ADMIN,
            reason=reason,
            user_id=user_id,
        )
        raise ServiceValidationError("command_refused:{reason}".format(reason=reason))
    publish_error = validate_schedule_publication(schedule)
    if publish_error is not None:
        reason = "invalid_schedule:{token}".format(token=publish_error)
        _coordinator_event(
            coordinator,
            "command_refused",
            action=SERVICE_SCHEDULE_SAVE_DRAFT,
            role=ROLE_ADMIN,
            reason=reason,
            user_id=user_id,
        )
        raise ServiceValidationError("command_refused:{reason}".format(reason=reason))
    saver = getattr(coordinator, "async_save_schedule_draft", None)
    if not callable(saver):
        raise ServiceValidationError("no_matching_config_entry")
    saved = await _maybe_await(saver(schedule))
    if saved is False:
        _coordinator_event(
            coordinator,
            "command_refused",
            action=SERVICE_SCHEDULE_SAVE_DRAFT,
            role=ROLE_ADMIN,
            reason="schedule_draft_save_failed",
            user_id=user_id,
        )
        raise ServiceValidationError("command_refused:schedule_draft_save_failed")
    _coordinator_event(
        coordinator,
        "schedule_draft_saved",
        action=SERVICE_SCHEDULE_SAVE_DRAFT,
        role=ROLE_ADMIN,
        user_id=user_id,
        hash=schedule_hash_hex(schedule),
        source_hash=getattr(coordinator, "schedule_draft_source_hash", None),
    )
    _refresh_coordinator(coordinator)


async def _handle_adopt_schedule(
    hass: HomeAssistant, call: ServiceCall, user_id: Optional[str]
) -> None:
    """Copie le planning ESP (schedule/state) dans le brouillon (0 publish)."""
    _runtime, coordinator, _gateway = _target_runtime(hass, call)
    if coordinator is None:
        raise ServiceValidationError("no_matching_config_entry")

    def _refuse() -> None:
        _coordinator_event(
            coordinator,
            "command_refused",
            action=SERVICE_ADOPT_SCHEDULE,
            role=ROLE_ADMIN,
            reason="schedule_state_invalid",
            user_id=user_id,
        )
        raise ServiceValidationError("command_refused:schedule_state_invalid")

    store = getattr(coordinator, "store", None)
    raw_state = None
    if store is not None and hasattr(store, "json_value"):
        try:
            raw_state = store.json_value("schedule/state")
        except Exception:
            raw_state = None
    extracted = extract_schedule_state(raw_state)
    schedule = extracted.get("schedule") if extracted.get("valid") is True else None
    if schedule is None:
        _refuse()
    publish_error = validate_schedule_publication(schedule)
    if publish_error is not None:
        _refuse()
    source_hash = extracted.get("hash")
    adopter = getattr(coordinator, "async_adopt_schedule", None)
    if not callable(adopter):
        raise ServiceValidationError("no_matching_config_entry")
    adopted = await _maybe_await(adopter(schedule, source_hash=source_hash))
    if adopted is False:
        _coordinator_event(
            coordinator,
            "command_refused",
            action=SERVICE_ADOPT_SCHEDULE,
            role=ROLE_ADMIN,
            reason="schedule_draft_save_failed",
            user_id=user_id,
        )
        raise ServiceValidationError("command_refused:schedule_draft_save_failed")
    _coordinator_event(
        coordinator,
        "schedule_adopted",
        action=SERVICE_ADOPT_SCHEDULE,
        role=ROLE_ADMIN,
        user_id=user_id,
        hash=schedule_hash_hex(schedule),
        source_hash=source_hash,
    )
    _refresh_coordinator(coordinator)


async def _handle_auto_ignite(
    hass: HomeAssistant, call: ServiceCall, user_id: Optional[str]
) -> None:
    """M5 auto_ignite admin service (strict admin, gateway, 0 publish live).

    * ``true`` is always routed through ``CommandGateway`` which refuses with a
      typed token unless every M5 condition is met (test-only gates, dedicated
      flag, observe=false, admin role, explicit ``confirmed=true``, esp
      authority, fresh online bridge, no in-flight/write, firmware capability
      and U1 announced, no safe/alarm/uncertain/suspended/failsafe/maintenance,
      kill-switch inactive). In live/default this is 0 publish.
    * ``false`` is a local no-op (0 publish) except when the explicit local
      kill-switch is engaged; under M5 test gates and ``confirmed=true`` it may
      publish a single ``authority/set`` with ``auto_ignite:false`` (never in
      live: gates locked and publisher disabled).
    * A firmware ``rejected:u1_unresolved`` is mapped to a clear FR/EN refusal
      message and is never returned as a success; no retry is ever attempted.
    """
    runtime, coordinator, gateway = _target_runtime(hass, call)
    if gateway is None or runtime is None:
        raise ServiceValidationError("no_matching_config_entry")

    present: list = []
    for key in ("auto_ignite", "enabled", "value"):
        if key in call.data:
            present.append(call.data.get(key))
    if not present:
        _coordinator_event(
            coordinator,
            "command_refused",
            action=SERVICE_SET_AUTO_IGNITE,
            role=ROLE_ADMIN,
            reason="invalid_params",
            user_id=user_id,
        )
        raise ServiceValidationError("command_refused:invalid_params")
    if any(not isinstance(value, bool) for value in present) or len(set(present)) != 1:
        _coordinator_event(
            coordinator,
            "command_refused",
            action=SERVICE_SET_AUTO_IGNITE,
            role=ROLE_ADMIN,
            reason="invalid_params",
            user_id=user_id,
        )
        raise ServiceValidationError("command_refused:invalid_params")
    requested = present[0]
    confirmed = call.data.get("confirmed", False) is True
    flags = getattr(runtime, "flags", None)
    kill_switch = bool(
        getattr(flags, "auto_ignite_kill_switch", False) is True
    )
    gates = getattr(runtime, "gates", None)
    m5_ready = False
    if gates is not None:
        method = getattr(gates, "auto_ignite_gates_ready", None)
        if callable(method):
            try:
                m5_ready = method() is True
            except Exception:  # pragma: no cover - defensive
                m5_ready = False

    if requested is False and not kill_switch:
        # Explicit refusal: never an ambiguous success while firmware may be true.
        _coordinator_event(
            coordinator,
            "auto_ignite_locked_noop",
            action=SERVICE_SET_AUTO_IGNITE,
            role=ROLE_ADMIN,
            user_id=user_id,
            reason="noop_local_firmware_unchanged",
        )
        language = getattr(getattr(hass, "config", None), "language", "fr") or "fr"
        raise ServiceValidationError(
            "command_refused:noop_local_firmware_unchanged: {message}".format(
                message=auto_ignite_refusal_message(
                    "noop_local_firmware_unchanged", language
                )
            )
        )
    if requested is False and kill_switch and not m5_ready:
        # Live/default: kill-switch keeps future commands blocked, 0 publish;
        # firmware remains unconfirmed (never claim forced false without proof).
        _coordinator_event(
            coordinator,
            "auto_ignite_kill_switch_local",
            action=SERVICE_SET_AUTO_IGNITE,
            role=ROLE_ADMIN,
            user_id=user_id,
            reason="noop_local_firmware_unchanged",
        )
        language = getattr(getattr(hass, "config", None), "language", "fr") or "fr"
        raise ServiceValidationError(
            "command_refused:noop_local_firmware_unchanged: {message}".format(
                message=auto_ignite_refusal_message(
                    "noop_local_firmware_unchanged", language
                )
            )
        )

    snapshot: Dict[str, Any] = {}
    if coordinator is not None:
        snapshot_builder = getattr(coordinator, "command_snapshot", None)
        if callable(snapshot_builder):
            try:
                snap = snapshot_builder()
                if isinstance(snap, Mapping):
                    snapshot = dict(snap)
            except Exception:  # pragma: no cover - defensive snapshot
                LOGGER.debug("Command snapshot failed", exc_info=True)
    result = await gateway.async_execute(
        SERVICE_SET_AUTO_IGNITE,
        role=ROLE_ADMIN,
        confirmed=confirmed,
        params={"auto_ignite": requested},
        snapshot=snapshot,
    )
    if not result.ok:
        reason = getattr(result, "reason", "refused")
        status = getattr(result, "status", None)
        uncertain = bool(getattr(result, "uncertain", False))
        if status == "rejected":
            event = "auto_ignite_rejected"
        elif uncertain or status == "uncertain" or reason == "uncertain_timeout":
            event = "auto_ignite_uncertain"
        else:
            event = "command_refused"
        _coordinator_event(
            coordinator,
            event,
            action=SERVICE_SET_AUTO_IGNITE,
            id=getattr(result, "id", None),
            role=ROLE_ADMIN,
            reason=reason,
            user_id=user_id,
            firmware_status=getattr(result, "firmware_status", None),
        )
        if coordinator is not None:
            notifier = getattr(coordinator, "note_auto_ignite_refusal", None)
            if callable(notifier):
                notifier(reason)
        language = getattr(getattr(hass, "config", None), "language", "fr") or "fr"
        message = auto_ignite_refusal_message(reason, language)
        raise ServiceValidationError(
            "command_refused:{reason}: {message}".format(
                reason=reason, message=message
            )
        )
    if coordinator is not None:
        notifier = getattr(coordinator, "note_auto_ignite_refusal", None)
        if callable(notifier):
            notifier(None)
    if requested is False:
        _coordinator_event(
            coordinator,
            "auto_ignite_kill_switch_deactivated",
            action=SERVICE_SET_AUTO_IGNITE,
            id=getattr(result, "id", None),
            role=ROLE_ADMIN,
            user_id=user_id,
            firmware_status=getattr(result, "firmware_status", None),
        )
    else:
        _coordinator_event(
            coordinator,
            "auto_ignite_enabled",
            action=SERVICE_SET_AUTO_IGNITE,
            id=getattr(result, "id", None),
            role=ROLE_ADMIN,
            user_id=user_id,
            firmware_status=getattr(result, "firmware_status", None),
        )
    _refresh_coordinator(coordinator)


async def async_handle_command_service(
    hass: HomeAssistant, call: ServiceCall, service_name: str
) -> None:
    """Dispatch one M3 service call with strict server-side authorization."""
    if service_name in ADMIN_ONLY_ACTIONS:
        user_id = await _require_admin(hass, call, service_name)
        if service_name == SERVICE_SET_AUTO_IGNITE:
            await _handle_auto_ignite(hass, call, user_id)
            return
        if service_name == SERVICE_RELOAD_DIAGNOSTICS:
            await _handle_local_diagnostics(hass, call, user_id)
            return
        if service_name == SERVICE_SET_MAINTENANCE:
            await _handle_local_maintenance(hass, call, user_id)
            return
        if service_name == SERVICE_PUBLISH_SCHEDULE:
            await _handle_publish_schedule(hass, call, user_id)
            return
        if service_name == SERVICE_SCHEDULE_SAVE_DRAFT:
            await _handle_schedule_save_draft(hass, call, user_id)
            return
        if service_name == SERVICE_ADOPT_SCHEDULE:
            await _handle_adopt_schedule(hass, call, user_id)
            return
        if service_name == SERVICE_RESET_ALARM:
            cause = call.data.get("cause")
            if not isinstance(cause, str) or not cause.strip():
                entry = _audit_target_entry(hass, call)
                runtime = getattr(entry, "runtime_data", None) if entry is not None else None
                coordinator = (
                    getattr(runtime, "coordinator", None)
                    if runtime is not None
                    else None
                )
                _coordinator_event(
                    coordinator,
                    "command_refused",
                    action=service_name,
                    id=None,
                    role=ROLE_ADMIN,
                    reason="invalid_params",
                    user_id=user_id,
                )
                raise ServiceValidationError("command_refused:invalid_params")
            await _execute_via_gateway(
                hass, call, service_name, ROLE_ADMIN, user_id
            )
            return
        await _execute_via_gateway(hass, call, service_name, ROLE_ADMIN, user_id)
        return

    # Parent services: admin or parent, system only for stop (gateway guard).
    role, user_id, _user = await _resolve_identity(hass, call)
    if role == ROLE_ADMIN:
        pass
    elif role == ROLE_PARENT:
        pass
    elif role == ROLE_SYSTEM:
        if service_name != "stop":
            # Let the gateway emit the typed role_forbidden refusal for audit.
            entry = _audit_target_entry(hass, call)
            runtime = getattr(entry, "runtime_data", None) if entry is not None else None
            coordinator = (
                getattr(runtime, "coordinator", None) if runtime is not None else None
            )
            _coordinator_event(
                coordinator,
                "command_refused",
                action=service_name,
                role=role,
                reason="role_forbidden",
                user_id=user_id,
            )
            raise ServiceValidationError("command_refused:role_forbidden")
    await _execute_via_gateway(hass, call, service_name, role, user_id)


async def async_register_command_services(hass: HomeAssistant) -> None:
    """Register all M3/M4 command services (idempotent)."""
    for service_name in REGISTERED_SERVICES:
        if hass.services.has_service(DOMAIN, service_name):
            continue

        async def _handler(call: ServiceCall, _service: str = service_name) -> None:
            await async_handle_command_service(hass, call, _service)

        hass.services.async_register(
            DOMAIN,
            service_name,
            _handler,
            schema=service_schema(service_name),
        )


async def async_unregister_command_services(hass: HomeAssistant) -> None:
    """Remove all M3/M4 command services (called when the last entry unloads)."""
    for service_name in REGISTERED_SERVICES:
        if hass.services.has_service(DOMAIN, service_name):
            hass.services.async_remove(DOMAIN, service_name)


__all__ = [
    "ADMIN_ONLY_ACTIONS",
    "PARENT_SERVICE_ACTIONS",
    "REGISTERED_SERVICES",
    "async_handle_command_service",
    "async_register_command_services",
    "async_unregister_command_services",
    "service_schema",
]
