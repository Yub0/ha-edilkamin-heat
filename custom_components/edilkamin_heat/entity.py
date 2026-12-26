"""Base entity and DeviceInfo helpers for Edilkamin Heat (read-only M0)."""
from __future__ import annotations

from typing import Any, Dict, Optional

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CONF_NAME,
    DISPLAY_NAME,
    DOCUMENTATION_URL,
    DOMAIN,
    INTEGRATION_VERSION,
    MANUFACTURER,
)
from .coordinator import EdilkaminCoordinator


def entity_unique_id(bridge_id: str, key: str) -> str:
    """Stable namespaced unique_id (never collides with firmware discovery)."""
    return "edilkamin_heat_{bridge}_{key}".format(bridge=bridge_id, key=key)


def build_device_info(
    bridge_id: str,
    entry_title: Optional[str] = None,
    display_name: Optional[str] = None,
) -> DeviceInfo:
    """Build the HA DeviceInfo dataclass for one bridge (one entry = one bridge)."""
    return DeviceInfo(
        identifiers={(DOMAIN, bridge_id)},
        name=display_name or entry_title or DISPLAY_NAME,
        manufacturer=MANUFACTURER,
        model="ESP32 MQTT Bridge",
        sw_version=INTEGRATION_VERSION,
        configuration_url=DOCUMENTATION_URL,
    )


class EdilkaminEntity(CoordinatorEntity[EdilkaminCoordinator]):
    """Base read-only entity bound to one bridge coordinator."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self,
        coordinator: EdilkaminCoordinator,
        config_entry: ConfigEntry,
        key: str,
        *,
        translation_key: Optional[str] = None,
        entity_category: Optional[EntityCategory] = None,
        icon: Optional[str] = None,
    ) -> None:
        super().__init__(coordinator)
        self._config_entry = config_entry
        self._key = key
        self._attr_translation_key = translation_key or key
        self._attr_unique_id = entity_unique_id(coordinator.bridge_id, key)
        if entity_category is not None:
            self._attr_entity_category = entity_category
        if icon is not None:
            self._attr_icon = icon
        entry_data = getattr(config_entry, "data", {}) or {}
        configured_name = entry_data.get(CONF_NAME) or getattr(config_entry, "title", None)
        self._attr_device_info = build_device_info(
            coordinator.bridge_id,
            entry_title=getattr(config_entry, "title", None),
            display_name=configured_name,
        )

    @property
    def available(self) -> bool:
        """Keep last known snapshot visible; stale/offline is shown honestly."""
        return self.coordinator.data is not None

    # ------------------------------------------------------------------
    # Data access helpers (read-only)
    # ------------------------------------------------------------------
    @property
    def bridge_id(self) -> str:
        return self.coordinator.bridge_id

    @property
    def freshness(self) -> Dict[str, Any]:
        return self.coordinator.freshness()

    @property
    def is_fresh(self) -> bool:
        return bool(self.freshness.get("fresh"))

    def _json(self, suffix: str) -> Dict[str, Any]:
        value = self.coordinator.store.json_value(suffix)
        return value if isinstance(value, dict) else {}

    def _token(self, suffix: str) -> Optional[str]:
        return self.coordinator.store.token_value(suffix)

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        fresh = self.freshness
        return {
            "bridge_id": self.coordinator.bridge_id,
            "edilkamin_key": self._key,
            "stale": fresh.get("stale"),
            "age_s": fresh.get("age_s"),
        }
