"""Read-only sensors for Edilkamin Heat (M0 observation phase).

No sensor in this module writes anything: values are derived from the retained
MQTT state snapshot. Stale values are never presented as current (state becomes
``unknown`` with ``stale: true`` attributes).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    CONF_UNIT_OF_MEASUREMENT,
    EntityCategory,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event

from .auto_ignite import (
    MAX_IGNITIONS_PER_DAY,
    auto_ignite_diagnostic_view,
)
from .const import CONF_ROOM_TEMPERATURE_SENSOR
from .coordinator import EdilkaminCoordinator
from .entity import EdilkaminEntity
from .protocol import parse_iso_offset

OVERRIDE_MODES = [
    "auto",
    "boost",
    "stop",
    "adjust",
    "profile_confort",
    "profile_eco",
    "manual_on",
    "safe",
    "hold",
]
ACTIVE_SLOTS = ["jour", "nuit", "fallback", "none"]
AUTHORITY_MODES = ["ha", "shadow", "esp"]
TIME_SOURCES = ["sntp", "lan", "ha", "rtc", "none"]
ON_OFF = ["on", "off"]
HEATING_STATES = [
    "heating",
    "boost",
    "stopped",
    "manual",
    "safe",
    "suspended",
    "uncertain",
    "disabled",
    "off",
]


def _merge_attrs(base: Dict[str, Any], extra: Dict[str, Any]) -> Dict[str, Any]:
    merged = dict(base)
    merged.update(extra)
    return merged


def _number(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _timestamp(value: Any) -> Optional[datetime]:
    if isinstance(value, datetime):
        return value
    return parse_iso_offset(value)


class EdilkaminSensor(EdilkaminEntity, SensorEntity):
    """Base read-only sensor."""

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        return super().extra_state_attributes


class HeatingStateSensor(EdilkaminSensor):
    """Human-readable heating state (never a stale value presented as true)."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = HEATING_STATES
    _attr_icon = "mdi:radiator"

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "heating_state")

    @property
    def native_value(self) -> Optional[str]:
        if not self.is_fresh:
            return None
        planner = self._token("planner/state") or ""
        last_result = self._token("planner/last_result/state") or ""
        override = self._json("override/state")
        mode = override.get("mode") if isinstance(override.get("mode"), str) else None
        if planner == "failsafe:uncertain" or last_result == "uncertain":
            return "uncertain"
        if planner.startswith("failsafe:"):
            return "safe"
        if planner.startswith("suspended:"):
            return "suspended"
        if mode == "stop":
            return "stopped"
        if mode == "boost":
            return "boost"
        if mode == "manual_on":
            return "manual"
        if mode == "safe":
            return "safe"
        if mode == "adjust":
            return "heating"
        if override.get("chauffage_attendu") is True:
            return "heating"
        if planner == "disabled":
            return "disabled"
        if planner:
            return "off"
        return None

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        override = self._json("override/state")
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "planner_state": self._token("planner/state"),
                "override_mode": override.get("mode"),
                "active_slot": self._token("active_slot/state"),
                "last_result": self._token("planner/last_result/state"),
            },
        )


class TargetTemperatureSensor(EdilkaminSensor):
    """Active target temperature (°C) from ESP state."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "target_temperature")

    @property
    def native_value(self) -> Optional[float]:
        if not self.is_fresh:
            return None
        override = self._json("override/state")
        value = _number(override.get("target_temp"))
        if value is not None:
            return round(value, 1)
        schedule_state = self._json("schedule/state")
        schedule = schedule_state.get("schedule")
        slot = self._token("active_slot/state")
        if isinstance(schedule, dict):
            slots = schedule.get("slots")
            if isinstance(slots, list):
                for item in slots:
                    if isinstance(item, dict) and item.get("id") == slot:
                        temp_dc = _number(item.get("temperature_dc"))
                        if temp_dc is not None:
                            return round(temp_dc / 10.0, 1)
            fallback = schedule.get("fallback")
            if slot == "fallback" and isinstance(fallback, dict):
                temp_dc = _number(fallback.get("temperature_dc"))
                if temp_dc is not None:
                    return round(temp_dc / 10.0, 1)
        return None

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        override = self._json("override/state")
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "override_mode": override.get("mode"),
                "profile": override.get("profile"),
                "until": override.get("until"),
                "active_slot": self._token("active_slot/state"),
            },
        )


class RoomTemperatureSensor(EdilkaminSensor):
    """Room temperature read from the configured HA sensor (optional)."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    def __init__(self, coordinator, config_entry, source_entity_id: str):
        super().__init__(coordinator, config_entry, "room_temperature")
        self._source_entity_id = source_entity_id

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        @callback
        def _source_changed(event: Any) -> None:
            self.async_write_ha_state()

        self.async_on_remove(
            async_track_state_change_event(
                self.hass, [self._source_entity_id], _source_changed
            )
        )

    @property
    def native_value(self) -> Optional[float]:
        state = self.hass.states.get(self._source_entity_id)
        if state is None or state.state in ("unknown", "unavailable", ""):
            return None
        try:
            return round(float(state.state), 1)
        except (TypeError, ValueError):
            return None

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        state = self.hass.states.get(self._source_entity_id)
        unit = None
        if state is not None:
            unit = state.attributes.get(CONF_UNIT_OF_MEASUREMENT)
        return _merge_attrs(
            super().extra_state_attributes,
            {"source_entity_id": self._source_entity_id, "source_unit": unit},
        )


class OverrideModeSensor(EdilkaminSensor):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = OVERRIDE_MODES

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "override_mode")

    @property
    def native_value(self) -> Optional[str]:
        if not self.is_fresh:
            return None
        mode = self._json("override/state").get("mode")
        if isinstance(mode, str) and mode in OVERRIDE_MODES:
            return mode
        return None

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        override = self._json("override/state")
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "profile": override.get("profile"),
                "target_temp": override.get("target_temp"),
                "until": override.get("until"),
                "status": override.get("status"),
                "last_id": override.get("last_id"),
                "at": override.get("at"),
            },
        )


class ActiveSlotSensor(EdilkaminSensor):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ACTIVE_SLOTS

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "active_slot")

    @property
    def native_value(self) -> Optional[str]:
        if not self.is_fresh:
            return None
        token = self._token("active_slot/state")
        if token in ACTIVE_SLOTS:
            return token
        return None


class NextActionSensor(EdilkaminSensor):
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "next_action")

    @property
    def native_value(self) -> Optional[datetime]:
        if not self.is_fresh:
            return None
        value = self._json("next_action/state")
        at = value.get("at")
        if not isinstance(at, str) or at == "none":
            return None
        return _timestamp(at)

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        value = self._json("next_action/state")
        return _merge_attrs(
            super().extra_state_attributes,
            {"profile": value.get("profile"), "temp": value.get("temp")},
        )


class ScheduleStatusSensor(EdilkaminSensor):
    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "schedule_status",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[str]:
        status = self._json("schedule/status").get("status")
        return status if isinstance(status, str) and status else None

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        value = self._json("schedule/status")
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "reason": value.get("reason"),
                "hash": value.get("hash"),
                "at": value.get("at"),
            },
        )


class ScheduleHashSensor(EdilkaminSensor):
    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "schedule_hash",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    def _divergence(self) -> Dict[str, Any]:
        getter = getattr(self.coordinator, "schedule_divergence_info", None)
        if callable(getter):
            try:
                value = getter()
                if isinstance(value, dict):
                    return value
            except Exception:  # pragma: no cover - defensive
                pass
        return {}

    @property
    def native_value(self) -> Optional[str]:
        esp_hash = getattr(self.coordinator, "schedule_esp_hash", None)
        if isinstance(esp_hash, str) and esp_hash:
            return esp_hash
        value = self._json("schedule/state")
        digest = value.get("hash")
        if isinstance(digest, str) and digest:
            return digest
        return None

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        value = self._json("schedule/state")
        info = self._divergence()
        schedule_mapping = info.get("schedule")
        if not isinstance(schedule_mapping, dict):
            raw_schedule = value.get("schedule")
            schedule_mapping = raw_schedule if isinstance(raw_schedule, dict) else None
        draft_mapping = info.get("draft")
        if not isinstance(draft_mapping, dict):
            draft_mapping = None
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "valid": value.get("valid"),
                "reason": value.get("reason"),
                "accepted_at": value.get("accepted_at"),
                "schedule": schedule_mapping,
                "draft": draft_mapping,
                "draft_hash": info.get("draft_hash"),
                "draft_divergent": bool(info.get("diverges", False)),
            },
        )


class ScheduleAcceptedAtSensor(EdilkaminSensor):
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "schedule_accepted_at",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[datetime]:
        value = self._json("schedule/state")
        return _timestamp(value.get("accepted_at"))


class OverrideUntilSensor(EdilkaminSensor):
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "override_until",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[datetime]:
        token = self._token("override/until/state")
        if not token or token == "none":
            return None
        return _timestamp(token)


class AuthorityModeSensor(EdilkaminSensor):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = AUTHORITY_MODES

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "authority_mode")

    @property
    def native_value(self) -> Optional[str]:
        mode = self._json("authority/state").get("mode")
        if isinstance(mode, str) and mode in AUTHORITY_MODES:
            return mode
        return None

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        value = self._json("authority/state")
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "auto_ignite": value.get("auto_ignite"),
                "at": value.get("at"),
                "by": value.get("by"),
            },
        )


class AutoIgniteSensor(EdilkaminSensor):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ON_OFF

    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "auto_ignite",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[str]:
        """Effective/authorised state only; raw firmware is exposed in attrs."""
        view = self._m5_view()
        return "on" if view.get("effective_auto_ignite") is True else "off"

    def _m5_view(self) -> Dict[str, Any]:
        runtime = getattr(self._config_entry, "runtime_data", None)
        gates = getattr(runtime, "gates", None) if runtime is not None else None
        flags = (
            getattr(runtime, "flags", None)
            if runtime is not None
            else getattr(self.coordinator, "flags", None)
        )
        snapshot: Dict[str, Any] = {}
        builder = getattr(self.coordinator, "command_snapshot", None)
        if callable(builder):
            try:
                candidate = builder()
                if isinstance(candidate, dict):
                    snapshot = candidate
            except Exception:  # pragma: no cover - defensive read-only view
                snapshot = {}
        diag = self._json("planner/diag/state")
        clock = getattr(self.coordinator, "_clock", None)
        try:
            now = clock() if callable(clock) else None
        except Exception:  # pragma: no cover - defensive
            now = None
        return auto_ignite_diagnostic_view(
            gates,
            flags,
            snapshot,
            diag,
            now=now,
            firmware_version=getattr(self.coordinator, "firmware_version", None),
        )

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        view = self._m5_view()
        current = view.get("current_firmware_auto_ignite")
        reason = view.get("lock_reason") or "auto_ignite_locked"
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "locked": bool(view.get("locked", True)),
                "lock_reason": reason,
                # Historical attribute kept only for the live M0/M5-locked proof.
                "m0_forced_off": bool(
                    view.get("locked", True)
                    and reason == "auto_ignite_locked"
                    and not view.get("kill_switch_active", False)
                    and view.get("current_firmware_auto_ignite") is not True
                ),
                "capability_locked": bool(view.get("locked", True)),
                "diag_fresh": bool(view.get("diag_fresh", False)),
                "diag_provenance": view.get("diag_provenance"),
                "diag_age_s": view.get("diag_age_s"),
                "firmware_version_supported": bool(
                    view.get("firmware_version_supported", False)
                ),
                "firmware_capability": bool(view.get("firmware_capability", False)),
                "auto_ignite_capability": bool(
                    view.get("auto_ignite_capability", False)
                ),
                "firmware_capability_announced": bool(
                    view.get("firmware_capability_announced", False)
                ),
                "u1_resolved": bool(view.get("u1_resolved", False)),
                "u1_resolved_announced": bool(
                    view.get("u1_resolved_announced", False)
                ),
                "kill_switch_active": bool(view.get("kill_switch_active", False)),
                "kill_switch_state": view.get("kill_switch_state", "inactive"),
                "kill_switch_firmware_confirmed_false": bool(
                    view.get("kill_switch_firmware_confirmed_false", False)
                ),
                "current_firmware_auto_ignite": current,
                "firmware_auto_ignite": current,
                "current_firmware_auto_ignite_fresh": bool(
                    view.get("current_firmware_auto_ignite_fresh", False)
                ),
                "current_firmware_auto_ignite_stale": bool(
                    view.get("current_firmware_auto_ignite_stale", True)
                ),
                "firmware_auto_ignite_confirmed_false": bool(
                    view.get("firmware_auto_ignite_confirmed_false", False)
                ),
                "effective_auto_ignite": bool(
                    view.get("effective_auto_ignite", False)
                ),
                "retroactive_ignition": False,
                "immediate_ignition_on_enable": False,
                "ignition_count_today": view.get("ignition_count_today"),
                "max_ignitions_per_day": MAX_IGNITIONS_PER_DAY,
                "read_only": True,
            },
        )


class TimeValidSensor(EdilkaminSensor):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ON_OFF

    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "time_valid",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[str]:
        token = self._token("time_valid/state")
        if token == "ON":
            return "on"
        if token == "OFF":
            return "off"
        return None


class TimeSourceSensor(EdilkaminSensor):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = TIME_SOURCES

    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "time_source",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[str]:
        token = self._token("time_source/state")
        if token in TIME_SOURCES:
            return token
        return None


class TimeLastSyncSensor(EdilkaminSensor):
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "time_last_sync",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[datetime]:
        token = self._token("time/last_sync/state")
        if not token or token == "none":
            return None
        return _timestamp(token)


class LastResultSensor(EdilkaminSensor):
    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "last_result",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[str]:
        return self._token("planner/last_result/state")


class PlannerStateSensor(EdilkaminSensor):
    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "planner_state",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[str]:
        return self._token("planner/state")


class LastCommandSensor(EdilkaminSensor):
    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "last_command",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[str]:
        value = self._json("command_result/state")
        status = value.get("status")
        return status if isinstance(status, str) and status else None

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        value = self._json("command_result/state")
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "id": value.get("id"),
                "origin": value.get("origin"),
                "field": value.get("field"),
                "status": value.get("status"),
                "reason": value.get("reason"),
                "at": value.get("at"),
            },
        )


class PlannerIgnitionCountSensor(EdilkaminSensor):
    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "planner_ignition_count_today",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[int]:
        value = self._json("planner/diag/state").get("ignition_count_today")
        if isinstance(value, bool) or not isinstance(value, int):
            return None
        return value

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        value = self._json("planner/diag/state")
        count = value.get("ignition_count_today")
        read_only_count = (
            count
            if isinstance(count, int) and not isinstance(count, bool) and count >= 0
            else None
        )
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "last_ignition_date": value.get("last_ignition_date"),
                "max_per_day": MAX_IGNITIONS_PER_DAY,
                "max_ignitions_per_day": MAX_IGNITIONS_PER_DAY,
                "read_only": True,
                "firmware_counter": True,
                "auto_ignite_does_not_trigger_immediate_ignition": True,
                "ignition_count_today": read_only_count,
                "retroactive_ignition": False,
            },
        )


class PlannerDoubleWriterSensor(EdilkaminSensor):
    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "planner_double_writer_count",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[int]:
        value = self._json("planner/diag/state").get("double_writer_count")
        if isinstance(value, bool) or not isinstance(value, int):
            return None
        return value


class PlannerBootSensor(EdilkaminSensor):
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "planner_boot",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[datetime]:
        value = self._json("planner/diag/state").get("boot_epoch")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        if value <= 0:
            return None
        try:
            return datetime.fromtimestamp(float(value), tz=timezone.utc)
        except (ValueError, OverflowError, OSError):
            return None

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        value = self._json("planner/diag/state")
        return _merge_attrs(
            super().extra_state_attributes,
            {"time_valid_since": value.get("time_valid_since")},
        )


class BridgeLastSeenSensor(EdilkaminSensor):
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "bridge_last_seen",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[datetime]:
        value = self._json("bridge/last_seen")
        return _timestamp(value.get("at"))

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        value = self._json("bridge/last_seen")
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "uptime_s": value.get("uptime_s"),
                "heap": value.get("heap"),
                "rssi": value.get("rssi"),
                "reset_reason": value.get("reset_reason"),
                "boot_count": value.get("boot_count"),
            },
        )


class FirmwareVersionSensor(EdilkaminSensor):
    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "firmware_version",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[str]:
        # firmware_version/state is outside the frozen 18-topic M0 contract;
        # exposed as unknown until a later story wires it.
        return getattr(self.coordinator, "firmware_version", None)

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        return _merge_attrs(
            super().extra_state_attributes,
            {"contract_frozen_18_topics": True, "firmware_topic_wired": False},
        )


class BridgeAlertSensor(EdilkaminSensor):
    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "bridge_alert",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[str]:
        return self._token("bridge/alert/state")


class ActiveAlertsSensor(EdilkaminSensor):
    """Diagnostic count of active alerts with secret-free attributes."""

    _attr_icon = "mdi:alert-circle-outline"

    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "active_alerts",
            entity_category=EntityCategory.DIAGNOSTIC,
        )

    @property
    def native_value(self) -> Optional[int]:
        return int(self.coordinator.alert_engine.active_summary().get("total", 0))

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        summary = self.coordinator.alert_engine.active_summary()
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "alerts": summary.get("alerts", []),
                "count": summary.get("total", 0),
                "p1": summary.get("p1", 0),
                "p2": summary.get("p2", 0),
                "p1_active": summary.get("p1_active", False),
                "keys": summary.get("keys", []),
            },
        )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up read-only Edilkamin Heat sensors."""
    runtime = entry.runtime_data
    coordinator: EdilkaminCoordinator = runtime.coordinator
    entities: List[EdilkaminEntity] = [
        HeatingStateSensor(coordinator, entry),
        TargetTemperatureSensor(coordinator, entry),
        OverrideModeSensor(coordinator, entry),
        ActiveSlotSensor(coordinator, entry),
        NextActionSensor(coordinator, entry),
        ScheduleStatusSensor(coordinator, entry),
        ScheduleHashSensor(coordinator, entry),
        ScheduleAcceptedAtSensor(coordinator, entry),
        OverrideUntilSensor(coordinator, entry),
        AuthorityModeSensor(coordinator, entry),
        AutoIgniteSensor(coordinator, entry),
        TimeValidSensor(coordinator, entry),
        TimeSourceSensor(coordinator, entry),
        TimeLastSyncSensor(coordinator, entry),
        LastResultSensor(coordinator, entry),
        PlannerStateSensor(coordinator, entry),
        LastCommandSensor(coordinator, entry),
        PlannerIgnitionCountSensor(coordinator, entry),
        PlannerDoubleWriterSensor(coordinator, entry),
        PlannerBootSensor(coordinator, entry),
        BridgeLastSeenSensor(coordinator, entry),
        FirmwareVersionSensor(coordinator, entry),
        BridgeAlertSensor(coordinator, entry),
        ActiveAlertsSensor(coordinator, entry),
    ]
    room_sensor = entry.options.get(CONF_ROOM_TEMPERATURE_SENSOR)
    if isinstance(room_sensor, str) and room_sensor.strip():
        entities.append(RoomTemperatureSensor(coordinator, entry, room_sensor.strip()))
    async_add_entities(entities)
