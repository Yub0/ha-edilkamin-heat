"""Forced read-only "Observation mode" switch (M0).

This is the ONLY switch in M0. It never publishes anything and cannot be
turned off: observation mode is forced True by construction.
"""
from __future__ import annotations

from typing import Any, Dict

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import LOGGER
from .coordinator import EdilkaminCoordinator
from .entity import EdilkaminEntity


class ObservationModeSwitch(EdilkaminEntity, SwitchEntity):
    """Always-on switch documenting that M0 is forced read-only."""

    _attr_icon = "mdi:eye-lock"

    def __init__(self, coordinator, config_entry):
        super().__init__(
            coordinator,
            config_entry,
            "observation_mode",
            entity_category=EntityCategory.CONFIG,
        )

    @property
    def is_on(self) -> bool:
        # Forced True in M0 regardless of stored options.
        return True

    @property
    def available(self) -> bool:
        return True

    async def async_turn_on(self, **kwargs: Any) -> None:
        """No-op: observation mode is already forced on."""
        return None

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Refuse to disable observation mode in M0; never publishes."""
        LOGGER.warning(
            "Observation mode is locked in M0 (read-only); refusing to disable it"
        )
        return None

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        language = "fr"
        try:
            language = str(getattr(getattr(self.hass, "config", None), "language", "fr") or "fr")
        except Exception:  # pragma: no cover - defensive
            language = "fr"
        locked_reason = (
            "read-only (M5 locked offline)"
            if language.lower().startswith("en")
            else "lecture seule (M5 hors ligne verrouillé)"
        )
        attrs = dict(super().extra_state_attributes)
        attrs.update(
            {
                "locked": True,
                "locked_reason": locked_reason,
                "read_only": True,
                "observe": True,
                "publish_enabled": False,
                "m3_m4_prepared": True,
                "m5_prepared": True,
            }
        )
        return attrs


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    runtime = entry.runtime_data
    coordinator: EdilkaminCoordinator = runtime.coordinator
    async_add_entities([ObservationModeSwitch(coordinator, entry)])
