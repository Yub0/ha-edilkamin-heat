"""Read-only binary sensors for Edilkamin Heat (M0 observation phase)."""
from __future__ import annotations

from typing import Any, Dict, Optional

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import EdilkaminCoordinator
from .entity import EdilkaminEntity
from .sensor import _merge_attrs


class EdilkaminBinarySensor(EdilkaminEntity, BinarySensorEntity):
    """Base read-only binary sensor."""


class BridgeOnlineBinarySensor(EdilkaminBinarySensor):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "bridge_online")

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.bridge_online)

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        fresh = self.freshness
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "availability": self.coordinator.availability,
                "heartbeat_fresh": fresh.get("fresh"),
                "heartbeat_age_s": fresh.get("age_s"),
            },
        )


class StoveReachableBinarySensor(EdilkaminBinarySensor):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "stove_reachable")

    @property
    def is_on(self) -> Optional[bool]:
        return self.coordinator.stove_reachable

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        return _merge_attrs(
            super().extra_state_attributes,
            {"raw": self._token("stove_reachable/state")},
        )


class HeatingExpectedBinarySensor(EdilkaminBinarySensor):
    _attr_icon = "mdi:fire"

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "heating_expected")

    @property
    def is_on(self) -> Optional[bool]:
        if not self.is_fresh:
            return None
        value = self._json("override/state").get("chauffage_attendu")
        return value if isinstance(value, bool) else None

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        override = self._json("override/state")
        return _merge_attrs(
            super().extra_state_attributes,
            {"mode": override.get("mode"), "active_slot": override.get("active_slot")},
        )


class UncertainBinarySensor(EdilkaminBinarySensor):
    """Never silently unknown: always returns a boolean with source attributes."""

    _attr_icon = "mdi:help-circle-outline"

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "uncertain")

    @property
    def is_on(self) -> bool:
        planner = self._token("planner/state") or ""
        last_result = self._token("planner/last_result/state") or ""
        command_status = self._json("command_result/state").get("status") or ""
        return (
            planner == "failsafe:uncertain"
            or last_result == "uncertain"
            or command_status == "uncertain"
        )

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "planner_state": self._token("planner/state"),
                "last_result": self._token("planner/last_result/state"),
                "command_status": self._json("command_result/state").get("status"),
                "stale_value_retained": bool(self.freshness.get("stale")),
            },
        )


class AlarmActiveBinarySensor(EdilkaminBinarySensor):
    """Never silently unknown: always returns a boolean with source attributes."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "alarm_active")

    @property
    def is_on(self) -> bool:
        planner = self._token("planner/state") or ""
        last_result = self._token("planner/last_result/state") or ""
        return (
            planner == "failsafe:alarm"
            or planner == "suspended:alarm"
            or last_result == "ignored:alarm"
        )

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "planner_state": self._token("planner/state"),
                "last_result": self._token("planner/last_result/state"),
                "bridge_alert": self._token("bridge/alert/state"),
                "stale_value_retained": bool(self.freshness.get("stale")),
            },
        )


class ScheduleValidBinarySensor(EdilkaminBinarySensor):
    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "schedule_valid")

    @property
    def is_on(self) -> Optional[bool]:
        value = self._json("schedule/state").get("valid")
        return value if isinstance(value, bool) else None

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        value = self._json("schedule/state")
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "reason": value.get("reason"),
                "hash": value.get("hash"),
                "accepted_at": value.get("accepted_at"),
            },
        )


class DraftDivergentBinarySensor(EdilkaminBinarySensor):
    """Divergence entre le brouillon local et le planning ESP (lecture seule)."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "draft_divergent")

    def _info(self) -> Any:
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
    def is_on(self) -> bool:
        return bool(self._info().get("diverges", False))

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        info = self._info()
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "draft_available": bool(info.get("draft_available", False)),
                "draft_hash": info.get("draft_hash"),
                "esp_hash": info.get("esp_hash"),
                "draft_updated_at": info.get("draft_updated_at"),
                "draft_applied": bool(info.get("draft_applied", False)),
                "reason": info.get("reason", "no_draft"),
            },
        )


class MaintenanceBinarySensor(EdilkaminBinarySensor):
    """Local admin maintenance mode, reflected only when gates/flags allow it."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "maintenance")

    def _allowed(self) -> bool:
        runtime = getattr(self._config_entry, "runtime_data", None)
        gates = getattr(runtime, "gates", None) if runtime is not None else None
        flags = getattr(runtime, "flags", None) if runtime is not None else None
        m3_ready = False
        if gates is not None:
            method = getattr(gates, "m3_actions_ready", None)
            if callable(method):
                try:
                    m3_ready = method() is True
                except Exception:  # pragma: no cover - defensive
                    m3_ready = False
        observe = bool(getattr(flags, "observe", True)) if flags is not None else True
        return bool(m3_ready and not observe)

    @property
    def is_on(self) -> bool:
        if not self._allowed():
            return False
        return bool(getattr(self.coordinator, "maintenance_mode", False) is True)

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        allowed = self._allowed()
        enabled = self.is_on
        reason = (
            "maintenance_enabled"
            if enabled
            else "maintenance_disabled"
            if allowed
            else "maintenance_locked"
        )
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "maintenance_mode_available": allowed,
                "local_only": True,
                "affects_stop": False,
                "reason": reason,
            },
        )


class SafeActiveBinarySensor(EdilkaminBinarySensor):
    _attr_device_class = BinarySensorDeviceClass.SAFETY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "safe_active")

    @property
    def is_on(self) -> bool:
        planner = self._token("planner/state") or ""
        override_mode = self._json("override/state").get("mode")
        return (
            override_mode == "safe"
            or planner == "manual_override:safe"
            or (
                planner.startswith("failsafe:")
                and planner not in ("failsafe:uncertain", "failsafe:alarm")
            )
        )

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "planner_state": self._token("planner/state"),
                "override_mode": self._json("override/state").get("mode"),
            },
        )


class PlannerSuspendedBinarySensor(EdilkaminBinarySensor):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "planner_suspended")

    @property
    def is_on(self) -> bool:
        planner = self._token("planner/state") or ""
        return planner.startswith("suspended:")

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        return _merge_attrs(
            super().extra_state_attributes,
            {"planner_state": self._token("planner/state")},
        )


class AlertActiveBinarySensor(EdilkaminBinarySensor):
    """PROBLEM when at least one alert is active (journal/notification only)."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "alert_active")

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.alert_engine.active_summary().get("any"))

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        summary = self.coordinator.alert_engine.active_summary()
        return _merge_attrs(
            super().extra_state_attributes,
            {
                "count": summary.get("total", 0),
                "p1": summary.get("p1", 0),
                "p2": summary.get("p2", 0),
                "keys": summary.get("keys", []),
            },
        )


class AlertP1ActiveBinarySensor(EdilkaminBinarySensor):
    """Safety binary sensor: at least one P1 alert is active."""

    _attr_device_class = BinarySensorDeviceClass.SAFETY

    def __init__(self, coordinator, config_entry):
        super().__init__(coordinator, config_entry, "alert_p1_active")

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.alert_engine.active_summary().get("p1_active"))

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        alerts = self.coordinator.alert_engine.active_alerts()
        p1_keys = [item["key"] for item in alerts if item.get("severity") == "p1"]
        return _merge_attrs(
            super().extra_state_attributes,
            {"keys": p1_keys, "count": len(p1_keys)},
        )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    runtime = entry.runtime_data
    coordinator: EdilkaminCoordinator = runtime.coordinator
    async_add_entities(
        [
            BridgeOnlineBinarySensor(coordinator, entry),
            StoveReachableBinarySensor(coordinator, entry),
            HeatingExpectedBinarySensor(coordinator, entry),
            UncertainBinarySensor(coordinator, entry),
            AlarmActiveBinarySensor(coordinator, entry),
            ScheduleValidBinarySensor(coordinator, entry),
            DraftDivergentBinarySensor(coordinator, entry),
            MaintenanceBinarySensor(coordinator, entry),
            SafeActiveBinarySensor(coordinator, entry),
            PlannerSuspendedBinarySensor(coordinator, entry),
            AlertActiveBinarySensor(coordinator, entry),
            AlertP1ActiveBinarySensor(coordinator, entry),
        ]
    )
