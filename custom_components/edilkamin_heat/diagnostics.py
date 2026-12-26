"""Diagnostics export for Edilkamin Heat (redacted, bounded, deterministic)."""
from __future__ import annotations

import json
from typing import Any, Dict, List

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .alerts import ALERT_KEYS, ALERT_SEVERITIES
from .auto_ignite import (
    MAX_IGNITIONS_PER_DAY,
    auto_ignite_diagnostic_view,
)
from .const import (
    DIAGNOSTICS_JOURNAL_LIMIT,
    DIAGNOSTICS_MAX_VALUE_CHARS,
    DOMAIN,
    INTEGRATION_PHASE,
    INTEGRATION_VERSION,
    LOGGER,
    MAX_DIAGNOSTICS_BYTES,
)
from .flags import ACTIVE_CAPABILITIES, OBSERVATION_CAPABILITIES
from .gates import locked_gates
from .redaction import REDACT_KEYS, redact_data


def _bounded_value(value: Any) -> Any:
    if isinstance(value, str) and len(value) > DIAGNOSTICS_MAX_VALUE_CHARS:
        return value[:DIAGNOSTICS_MAX_VALUE_CHARS] + "...[truncated]"
    if isinstance(value, dict):
        return {key: _bounded_value(val) for key, val in value.items()}
    if isinstance(value, list):
        return [_bounded_value(item) for item in value]
    return value


def _bounded_states(store: Any) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    snapshot = store.snapshot() if hasattr(store, "snapshot") else {}
    for suffix in sorted(snapshot):
        record = snapshot[suffix]
        if not isinstance(record, dict):
            continue
        result[suffix] = {
            "kind": record.get("kind"),
            "valid": record.get("valid"),
            "received_at": record.get("received_at"),
            "value": _bounded_value(record.get("value")),
        }
    return result


def _json_size(payload: Dict[str, Any]) -> int:
    try:
        return len(json.dumps(payload, default=str, sort_keys=True).encode("utf-8"))
    except (TypeError, ValueError):
        return 0


def _build_entry_diagnostics(entry: ConfigEntry) -> Dict[str, Any]:
    runtime = getattr(entry, "runtime_data", None)
    if runtime is None:
        return {
            "integration": {
                "domain": DOMAIN,
                "version": INTEGRATION_VERSION,
                "phase": INTEGRATION_PHASE,
            },
            "entry": {
                "entry_id": entry.entry_id,
                "title": entry.title,
                "options": redact_data(dict(entry.options or {})),
            },
            "error": "runtime_not_loaded",
            "gates": {
                "ready": False,
                "auto_ignite_gates_ready": False,
                "values": locked_gates().to_dict(),
                "lock_reasons": locked_gates().lock_reasons(),
            },
            "commands": {
                "recent_commands": [],
                "uncertain_locked": False,
                "persisted": False,
                "uncertain_state_store": False,
                "in_flight": False,
                "last_command": None,
                "double_writer_count": 0,
            },
            "counters": {
                "publishes": 0,
                "refused": 0,
                "timeouts": 0,
                "double_writer_count": 0,
            },
            "schedule": {
                "esp": {
                    "valid": False,
                    "hash": None,
                    "accepted_at": None,
                    "error": "runtime_not_loaded",
                },
                "status": {
                    "status": None,
                    "reason": None,
                    "hash": None,
                    "at": None,
                },
                "draft": {
                    "available": False,
                    "hash": None,
                    "source_hash": None,
                    "applied": False,
                    "diverges": False,
                    "persisted": False,
                    "updated_at": None,
                },
                "m4_planning_validated": False,
                "m4_ready": False,
                "admin_planning": False,
                "lock_reason": "capability_locked_until_m3:admin_planning",
                "publish_timeout_s": 45.0,
            },
            "auto_ignite": {
                "locked": True,
                "reason": "auto_ignite_locked",
                "lock_reason": "auto_ignite_locked",
                "gates_ready": False,
                "flag": False,
                "kill_switch_active": False,
                "kill_switch_state": "inactive",
                "kill_switch_firmware_confirmed_false": False,
                "observe": True,
                "diag_fresh": False,
                "diag_provenance": "runtime_not_loaded",
                "diag_age_s": None,
                "firmware_version_supported": False,
                "firmware_capability": False,
                "auto_ignite_capability": False,
                "firmware_capability_announced": False,
                "u1_resolved": False,
                "u1_resolved_announced": False,
                "current_firmware_auto_ignite": None,
                "current_firmware_auto_ignite_fresh": False,
                "current_firmware_auto_ignite_stale": True,
                "firmware_auto_ignite_confirmed_false": False,
                "effective_auto_ignite": False,
                "ignition_count_today": None,
                "max_ignitions_per_day": MAX_IGNITIONS_PER_DAY,
                "retroactive_ignition": False,
                "immediate_ignition_on_enable": False,
                "no_retry": True,
                "read_only": True,
            },
        }
    coordinator = runtime.coordinator
    gateway = runtime.gateway
    gates = getattr(runtime, "gates", None)
    if gates is None:
        gates = locked_gates()
    try:
        gates_ready = bool(gates.m3_actions_ready())
    except Exception:  # pragma: no cover - defensive
        gates_ready = False
    try:
        m4_ready = bool(gates.m4_planning_ready())
    except Exception:  # pragma: no cover - defensive
        m4_ready = False
    m4_planning_validated = bool(
        getattr(gates, "m4_planning_validated", False) is True
    )
    try:
        command_snapshot = coordinator.command_snapshot()
    except Exception:  # pragma: no cover - defensive
        command_snapshot = {}
    journal = list(coordinator.journal)[-DIAGNOSTICS_JOURNAL_LIMIT:]
    try:
        snapshot = coordinator._build_snapshot()
    except Exception:  # pragma: no cover - defensive
        LOGGER.debug("Snapshot build failed for diagnostics", exc_info=True)
        snapshot = {}
    flags_dict = runtime.flags.to_dict()
    planner_diag_raw = coordinator.store.json_value("planner/diag/state") or {}
    raw_double_writer = planner_diag_raw.get("double_writer_count", 0)
    double_writer_count = (
        int(raw_double_writer)
        if isinstance(raw_double_writer, int) and not isinstance(raw_double_writer, bool)
        else 0
    )
    data: Dict[str, Any] = {
        "integration": {
            "domain": DOMAIN,
            "version": INTEGRATION_VERSION,
            "phase": INTEGRATION_PHASE,
            "read_only": True,
            "observe": bool(flags_dict.get("observe", True)),
        },
        "entry": {
            "entry_id": entry.entry_id,
            "title": entry.title,
            "data": dict(entry.data or {}),
            "options": dict(entry.options or {}),
        },
        "bridge_id": runtime.bridge_id,
        "firmware_version": getattr(coordinator, "firmware_version", None),
        "flags": runtime.flags.to_dict(),
        "freshness": snapshot.get("freshness", coordinator.freshness()),
        "bridge_online": snapshot.get("bridge_online", coordinator.bridge_online),
        "authority_mode": snapshot.get("authority_mode"),
        "states": _bounded_states(runtime.store),
        "last_result": coordinator.store.token_value("planner/last_result/state"),
        "last_command": _bounded_value(coordinator.store.json_value("command_result/state")),
        "clock_health": {
            "time_valid": coordinator.store.token_value("time_valid/state"),
            "time_source": coordinator.store.token_value("time_source/state"),
            "last_sync": coordinator.store.token_value("time/last_sync/state"),
        },
        "journal": _bounded_value(journal),
        "gates": {
            "ready": gates_ready,
            "auto_ignite_gates_ready": bool(gates.auto_ignite_gates_ready()),
            "values": gates.to_dict(),
            "lock_reasons": list(gates.lock_reasons()),
        },
        "commands": {
            "recent_commands": _bounded_value(
                list(getattr(gateway, "recent_commands", []))[-50:]
            ),
            "uncertain_locked": bool(getattr(gateway, "uncertain_locked", False)),
            "persisted": bool(
                getattr(coordinator, "command_state_persisted", False)
            ),
            "uncertain_state_store": bool(
                getattr(coordinator, "command_state_persisted", False)
            ),
            "in_flight": bool(getattr(gateway, "in_flight", False)),
            "last_command": _bounded_value(getattr(gateway, "last_command", None)),
            "double_writer_count": double_writer_count,
        },
        "capabilities": dict(flags_dict),
        "safe_active": bool(command_snapshot.get("safe_active", False)),
        "maintenance": {
            "enabled": bool(command_snapshot.get("maintenance", False)),
            "local_only": True,
            "affects_stop": False,
        },
        "counters": {
            "publishes": int(getattr(gateway, "publishes", 0)),
            "refused": int(getattr(gateway, "refused", 0)),
            "timeouts": int(getattr(gateway, "timeouts", 0)),
            "uncertain_locked": bool(getattr(gateway, "uncertain_locked", False)),
            "journal_total": len(coordinator.journal),
            "journal_exported": len(journal),
            "double_writer_count": double_writer_count,
        },
    }
    alert_engine = getattr(coordinator, "alert_engine", None)
    if alert_engine is not None:
        summary = alert_engine.active_summary()
        stats = alert_engine.stats() if hasattr(alert_engine, "stats") else {}
        data["alerts"] = {
            "active": summary.get("alerts", []),
            "summary": {
                "total": summary.get("total", 0),
                "p1": summary.get("p1", 0),
                "p2": summary.get("p2", 0),
                "p1_active": summary.get("p1_active", False),
                "keys": summary.get("keys", []),
            },
            "severities": dict(ALERT_SEVERITIES),
            "keys": list(ALERT_KEYS),
            "stats": stats,
            "last_events": [
                event.to_dict() if hasattr(event, "to_dict") else event
                for event in list(getattr(coordinator, "last_alert_events", []))[-10:]
            ],
        }
        data["counters"]["alert_evaluations"] = int(stats.get("evaluations", 0))
    # Section schedule (ESP + statut borné + brouillon + verrou M4, sans payload).
    try:
        esp_schedule = coordinator.schedule_esp_state()
    except Exception:  # pragma: no cover - defensive
        esp_schedule = {}
    try:
        divergence = coordinator.schedule_divergence_info()
    except Exception:  # pragma: no cover - defensive
        divergence = {}
    status_raw = coordinator.store.json_value("schedule/status")
    status_map = status_raw if isinstance(status_raw, dict) else {}

    def _bounded_text(value: Any) -> Any:
        if isinstance(value, str):
            return _bounded_value(value)
        return None

    admin_planning_flag = bool(flags_dict.get("admin_planning", False))
    if not gates_ready:
        schedule_lock_reason: Any = "capability_locked_until_m3:admin_planning"
    elif not m4_ready:
        schedule_lock_reason = "capability_locked_until_m4:admin_planning"
    elif not admin_planning_flag:
        schedule_lock_reason = "capability_disabled:admin_planning"
    elif bool(flags_dict.get("observe", True)):
        schedule_lock_reason = "observe_read_only"
    else:
        schedule_lock_reason = None
    try:
        publish_timeout_s = float(
            getattr(gateway, "schedule_confirmation_timeout_s", 45.0)
        )
    except (TypeError, ValueError):
        publish_timeout_s = 45.0
    data["schedule"] = {
        "esp": {
            "valid": bool(esp_schedule.get("valid", False)),
            "hash": _bounded_text(esp_schedule.get("hash")),
            "accepted_at": _bounded_text(esp_schedule.get("accepted_at")),
            "error": _bounded_text(esp_schedule.get("error")),
        },
        "status": {
            "status": _bounded_text(status_map.get("status")),
            "reason": _bounded_text(status_map.get("reason")),
            "hash": _bounded_text(status_map.get("hash")),
            "at": _bounded_text(status_map.get("at")),
        },
        "draft": {
            "available": bool(divergence.get("draft_available", False)),
            "hash": _bounded_text(divergence.get("draft_hash")),
            "source_hash": _bounded_text(
                getattr(coordinator, "schedule_draft_source_hash", None)
            ),
            "applied": bool(divergence.get("draft_applied", False)),
            "diverges": bool(divergence.get("diverges", False)),
            "persisted": bool(
                getattr(coordinator, "schedule_draft_persisted", False)
            ),
            "updated_at": _bounded_value(divergence.get("draft_updated_at")),
        },
        "m4_planning_validated": m4_planning_validated,
        "m4_ready": m4_ready,
        "admin_planning": admin_planning_flag,
        "lock_reason": schedule_lock_reason,
        "publish_timeout_s": publish_timeout_s,
    }
    # M5 auto_ignite read-only view: gates, firmware capability/U1, flag,
    # kill-switch, lock reasons and the read-only daily counter. No secret.
    diag_state_auto = coordinator.store.json_value("planner/diag/state") or {}
    clock = getattr(coordinator, "_clock", None)
    try:
        now_auto = clock() if callable(clock) else None
    except Exception:  # pragma: no cover - defensive
        now_auto = None
    auto_view = auto_ignite_diagnostic_view(
        gates,
        runtime.flags,
        command_snapshot,
        diag_state_auto,
        now=now_auto,
        firmware_version=getattr(coordinator, "firmware_version", None),
    )
    try:
        m5_gates_ready = bool(gates.auto_ignite_gates_ready())
    except Exception:  # pragma: no cover - defensive
        m5_gates_ready = False
    data["auto_ignite"] = {
        "locked": bool(auto_view.get("locked", True)),
        "reason": auto_view.get("reason"),
        "lock_reason": auto_view.get("lock_reason"),
        "gates_ready": m5_gates_ready,
        "flag": bool(auto_view.get("flag", False)),
        "kill_switch_active": bool(auto_view.get("kill_switch_active", False)),
        "kill_switch_state": auto_view.get("kill_switch_state"),
        "kill_switch_firmware_confirmed_false": bool(
            auto_view.get("kill_switch_firmware_confirmed_false", False)
        ),
        "observe": bool(auto_view.get("observe", True)),
        "diag_fresh": bool(auto_view.get("diag_fresh", False)),
        "diag_provenance": auto_view.get("diag_provenance"),
        "diag_age_s": auto_view.get("diag_age_s"),
        "firmware_version_supported": bool(
            auto_view.get("firmware_version_supported", False)
        ),
        "firmware_capability": bool(auto_view.get("firmware_capability", False)),
        "auto_ignite_capability": bool(
            auto_view.get("auto_ignite_capability", False)
        ),
        "firmware_capability_announced": bool(
            auto_view.get("firmware_capability_announced", False)
        ),
        "u1_resolved": bool(auto_view.get("u1_resolved", False)),
        "u1_resolved_announced": bool(
            auto_view.get("u1_resolved_announced", False)
        ),
        "current_firmware_auto_ignite": auto_view.get(
            "current_firmware_auto_ignite"
        ),
        "current_firmware_auto_ignite_fresh": bool(
            auto_view.get("current_firmware_auto_ignite_fresh", False)
        ),
        "current_firmware_auto_ignite_stale": bool(
            auto_view.get("current_firmware_auto_ignite_stale", True)
        ),
        "firmware_auto_ignite_confirmed_false": bool(
            auto_view.get("firmware_auto_ignite_confirmed_false", False)
        ),
        "effective_auto_ignite": bool(
            auto_view.get("effective_auto_ignite", False)
        ),
        "last_refusal_reason": getattr(
            coordinator, "auto_ignite_last_refusal_reason", None
        ),
        "ignition_count_today": auto_view.get("ignition_count_today"),
        "max_ignitions_per_day": MAX_IGNITIONS_PER_DAY,
        "retroactive_ignition": False,
        "immediate_ignition_on_enable": False,
        "no_retry": True,
        "read_only": True,
    }
    # M3/M4/M5 split: explicit locks with reasons, no secret.
    flags = flags_dict if runtime is not None else {}
    auto_ignite_value = bool(flags.get("auto_ignite", False))
    auto_ignite_reason = (
        "auto_ignite_locked" if not m5_gates_ready else auto_view.get("reason")
    )
    data["locked_capabilities"] = {
        "observation": {key: bool(flags.get(key, False)) for key in OBSERVATION_CAPABILITIES},
        "active_locked_until_m3": {
            key: {
                "value": bool(flags.get(key, False)),
                "reason": (
                    (
                        "capability_disabled:admin_planning"
                        if m4_ready
                        else "capability_locked_until_m4:admin_planning"
                    )
                    if gates_ready and key == "admin_planning" and not flags.get(key, False)
                    else (
                        "capability_locked_until_m3:{key}".format(key=key)
                        if not flags.get(key, False)
                        else None
                    )
                ),
            }
            for key in ACTIVE_CAPABILITIES
        },
        "deadman": {"value": False, "reason": "capability_deferred_deadman"},
        "auto_ignite": {
            "value": auto_ignite_value,
            "reason": auto_ignite_reason,
        },
        "observe": {
            "value": bool(flags.get("observe", True)),
            "reason": "observe_locked" if bool(flags.get("observe", True)) else None,
        },
        "gates": {
            "ready": gates_ready,
            "reason": None if gates_ready else "capability_locked_until_gates",
            "lock_reasons": list(gates.lock_reasons()),
        },
        "m3_m4_prepared": True,
    }
    # Redact recursively (pure helper) then with HA helper as defense in depth.
    data = redact_data(data)
    data = async_redact_data(data, set(REDACT_KEYS))
    # Bound total size: drop oldest journal entries first.
    while _json_size(data) > MAX_DIAGNOSTICS_BYTES and data.get("journal"):
        journal_list: List[Any] = list(data["journal"])
        if len(journal_list) <= 1:
            data["journal"] = []
            break
        data["journal"] = journal_list[len(journal_list) // 2 :]
    return data


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> Dict[str, Any]:
    """Return redacted, bounded diagnostics for a config entry."""
    return _build_entry_diagnostics(entry)


async def async_get_device_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry, device: Any
) -> Dict[str, Any]:
    """Return redacted diagnostics scoped to a device (one bridge)."""
    data = _build_entry_diagnostics(entry)
    device_data = {
        "id": getattr(device, "id", None),
        "name": getattr(device, "name", None),
        "manufacturer": getattr(device, "manufacturer", None),
        "model": getattr(device, "model", None),
        "sw_version": getattr(device, "sw_version", None),
        "identifiers": sorted(
            "{first}:{second}".format(first=item[0], second=item[1])
            for item in (getattr(device, "identifiers", None) or set())
            if isinstance(item, tuple) and len(item) == 2
        ),
    }
    result = dict(data)
    result["device"] = device_data
    result = redact_data(result)
    result = async_redact_data(result, set(REDACT_KEYS))
    return result
