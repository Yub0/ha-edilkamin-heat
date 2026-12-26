"""Config, options and reconfigure flows for Edilkamin Heat (M1-M2 observation).

Read-only by construction: the flow only subscribes temporarily to retained
state topics to probe the bridge. It never publishes anything and opens no
network connection outside the HA MQTT subscription helper. Options allow the
observation capability ``alerts``; active capabilities and the descoped
``deadman`` flag are refused by ``validate_flags``.
"""
from __future__ import annotations

import asyncio
import re
from typing import Any, Dict, List, Optional

import voluptuous as vol
from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigFlow, OptionsFlowWithReload
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv

from .const import (
    AUTHORITY_MODES,
    CONF_BRIDGE_ID,
    CONF_COLD_ROOM_THRESHOLD,
    CONF_CONTACT_NAME,
    CONF_CONTACT_PHONE,
    CONF_FLAGS,
    CONF_FIRMWARE_VERSION,
    CONF_FRESHNESS_TIMEOUT,
    CONF_NAME,
    CONF_NOTIFY_SERVICE,
    CONF_ROOM,
    CONF_ROOM_TEMPERATURE_SENSOR,
    DEFAULT_BRIDGE_ID,
    DEFAULT_COLD_ROOM_THRESHOLD,
    DEFAULT_ENTRY_NAME,
    DEFAULT_FRESHNESS_TIMEOUT,
    DOMAIN,
    FLAG_KEYS,
    LOGGER,
    MAX_COLD_ROOM_THRESHOLD,
    MAX_FRESHNESS_TIMEOUT,
    MIN_COLD_ROOM_THRESHOLD,
    MIN_FRESHNESS_TIMEOUT,
    PROBE_TIMEOUT_S,
    SUPPORTED_FIRMWARE_MARKER,
)
from .flags import from_options, validate_flags
from .gates import locked_gates
from .protocol import parse_message, topic

BRIDGE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
PROBE_SUFFIXES = (
    "authority/state",
    "schedule/state",
    "bridge/last_seen",
    "bridge/availability",
    "planner/state",
    "schedule/status",
)
FIRMWARE_VERSION_SUFFIX = "firmware_version/state"


def _schema(vol_schema: vol.Schema) -> Any:
    """Use Probatio when exposed by the running HA, else voluptuous schema.

    Probatio (Core >= 2026.9) is experimental across minor releases; the
    voluptuous schema fallback is the compatible representation.
    """
    try:
        from homeassistant.helpers import probatio  # type: ignore
    except Exception:
        return vol_schema
    builder = getattr(probatio, "schema", None)
    if callable(builder):
        try:
            return builder(vol_schema)
        except Exception:
            return vol_schema
    return vol_schema


def _mqtt_available(hass: HomeAssistant) -> bool:
    components = getattr(hass.config, "components", ())
    if "mqtt" in components:
        return True
    try:
        return bool(hass.config_entries.async_entries("mqtt"))
    except Exception:
        return False


async def _async_mqtt_ready(hass: HomeAssistant) -> bool:
    """Wait briefly for HA MQTT client, then fall back to presence check.

    Presence of the MQTT integration is sufficient to continue (pending entry
    allowed when the bridge is offline). The bounded wait avoids blocking the
    config flow if the broker is temporarily unreachable.
    """
    if not _mqtt_available(hass):
        return False
    waiter = getattr(mqtt, "async_wait_for_mqtt_client", None)
    if callable(waiter):
        try:
            await asyncio.wait_for(waiter(hass), timeout=5.0)
        except Exception:
            LOGGER.debug("MQTT client wait timed out; continuing in pending mode")
    return True


def _normalize_bridge_id(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip().upper()


def _decode(value: Any) -> Optional[str]:
    if isinstance(value, bytes):
        try:
            return value.decode("utf-8")
        except (UnicodeDecodeError, ValueError):
            return None
    if isinstance(value, str):
        return value
    if value is None:
        return None
    return str(value)


async def async_probe_bridge(
    hass: HomeAssistant,
    bridge_id: str,
    timeout: float = PROBE_TIMEOUT_S,
) -> Dict[str, Any]:
    """Read-only MQTT probe: temporary subscription, 10 s timeout, 0 publish."""
    seen: Dict[str, str] = {}
    event = asyncio.Event()
    unsubscribers: List[Any] = []

    def _make_callback(suffix: str):
        @callback
        def _callback(msg: Any) -> None:
            raw = getattr(msg, "payload", msg)
            text = _decode(raw)
            if text is not None:
                seen[suffix] = text
            event.set()

        return _callback

    topics = [topic(bridge_id, suffix) for suffix in PROBE_SUFFIXES]
    topics.append("edilkamin/{bridge}/firmware_version/state".format(bridge=bridge_id))
    suffix_by_topic = {
        topic(bridge_id, suffix): suffix for suffix in PROBE_SUFFIXES
    }
    suffix_by_topic[
        "edilkamin/{bridge}/firmware_version/state".format(bridge=bridge_id)
    ] = FIRMWARE_VERSION_SUFFIX

    for full_topic in topics:
        suffix = suffix_by_topic[full_topic]
        try:
            unsub = await mqtt.async_subscribe(
                hass,
                full_topic,
                _make_callback(suffix),
                qos=1,
                encoding="utf-8",
            )
            unsubscribers.append(unsub)
        except Exception as err:  # pragma: no cover - MQTT not ready in test
            LOGGER.debug("Temporary probe subscribe failed for %s: %s", full_topic, err)

    required = ("authority/state", "schedule/state", "bridge/last_seen")
    loop = asyncio.get_running_loop()
    deadline = loop.time() + max(0.0, float(timeout))
    try:
        while True:
            if all(seen.get(key, "").strip() for key in required):
                break
            remaining = deadline - loop.time()
            if remaining <= 0:
                break
            try:
                await asyncio.wait_for(event.wait(), timeout=min(remaining, 1.0))
            except asyncio.TimeoutError:
                pass
            event.clear()
    finally:
        for unsub in unsubscribers:
            try:
                unsub()
            except Exception:
                LOGGER.debug("Temporary probe unsubscribe failed", exc_info=True)

    firmware_raw = _decode(seen.get(FIRMWARE_VERSION_SUFFIX))
    firmware_version = firmware_raw.strip() if firmware_raw and firmware_raw.strip() else None
    availability = (seen.get("bridge/availability") or "").strip() or None

    incompatible = False
    authority_mode: Optional[str] = None
    if "authority/state" in seen:
        parsed_authority = parse_message("authority/state", seen["authority/state"])
        if parsed_authority is None:
            incompatible = True
        else:
            mode = parsed_authority["value"].get("mode")
            if isinstance(mode, str) and mode in AUTHORITY_MODES:
                authority_mode = mode
            else:
                incompatible = True
    if "schedule/state" in seen:
        parsed_schedule = parse_message("schedule/state", seen["schedule/state"])
        if parsed_schedule is None:
            incompatible = True
    if "bridge/last_seen" in seen:
        parsed_heartbeat = parse_message("bridge/last_seen", seen["bridge/last_seen"])
        if parsed_heartbeat is None:
            incompatible = True
    if firmware_version is not None and SUPPORTED_FIRMWARE_MARKER not in firmware_version:
        incompatible = True

    has_contract_state = any(
        key in seen for key in ("authority/state", "schedule/state", "bridge/last_seen")
    )
    online = availability == "ONLINE" and has_contract_state
    if not has_contract_state and availability == "ONLINE":
        # Availability alone without contract state is not enough to claim online.
        online = False
    pending = not online

    return {
        "bridge_id": bridge_id,
        "compatible": not incompatible,
        "online": online,
        "pending": pending,
        "availability": availability,
        "authority_mode": authority_mode,
        "firmware_version": firmware_version,
        "received": sorted(seen.keys()),
        "timeout_s": timeout,
    }


def _probe_placeholders(probe: Dict[str, Any]) -> Dict[str, str]:
    return {
        "bridge_id": str(probe.get("bridge_id", "")),
        "status": "online" if probe.get("online") else "pending_offline",
        "authority": str(probe.get("authority_mode") or "unknown"),
        "firmware": str(probe.get("firmware_version") or "unknown"),
        "contract": "compatible" if probe.get("compatible", True) else "unsupported",
    }


def _options_schema(defaults: Optional[Dict[str, Any]] = None) -> vol.Schema:
    defaults = defaults or {}
    flags_source = defaults.get(CONF_FLAGS)
    if not isinstance(flags_source, dict):
        flags_source = {}
    fields: Dict[Any, Any] = {
        vol.Optional(
            CONF_ROOM_TEMPERATURE_SENSOR,
            default=str(defaults.get(CONF_ROOM_TEMPERATURE_SENSOR, "") or ""),
        ): cv.string,
        vol.Optional(
            CONF_NOTIFY_SERVICE,
            default=str(defaults.get(CONF_NOTIFY_SERVICE, "") or ""),
        ): cv.string,
        vol.Optional(
            CONF_CONTACT_NAME,
            default=str(defaults.get(CONF_CONTACT_NAME, "") or ""),
        ): cv.string,
        vol.Optional(
            CONF_CONTACT_PHONE,
            default=str(defaults.get(CONF_CONTACT_PHONE, "") or ""),
        ): cv.string,
        vol.Optional(
            CONF_FRESHNESS_TIMEOUT,
            default=_clamp_timeout(defaults.get(CONF_FRESHNESS_TIMEOUT)),
        ): vol.All(vol.Coerce(int), vol.Range(min=MIN_FRESHNESS_TIMEOUT, max=MAX_FRESHNESS_TIMEOUT)),
        vol.Optional(
            CONF_COLD_ROOM_THRESHOLD,
            default=_clamp_cold_threshold(defaults.get(CONF_COLD_ROOM_THRESHOLD)),
        ): vol.All(
            vol.Coerce(float),
            vol.Range(min=MIN_COLD_ROOM_THRESHOLD, max=MAX_COLD_ROOM_THRESHOLD),
        ),
    }
    for key in FLAG_KEYS:
        if key in ("observe", "auto_ignite"):
            continue
        fields[vol.Optional(key, default=bool(flags_source.get(key, False)))] = cv.boolean
    return vol.Schema(fields)


def _clamp_timeout(value: Any) -> int:
    try:
        timeout = int(value)
    except (TypeError, ValueError):
        return DEFAULT_FRESHNESS_TIMEOUT
    return max(MIN_FRESHNESS_TIMEOUT, min(MAX_FRESHNESS_TIMEOUT, timeout))


def _clamp_cold_threshold(value: Any) -> float:
    try:
        threshold = float(value)
    except (TypeError, ValueError):
        return DEFAULT_COLD_ROOM_THRESHOLD
    return max(
        MIN_COLD_ROOM_THRESHOLD, min(MAX_COLD_ROOM_THRESHOLD, threshold)
    )


def _build_options(user_input: Dict[str, Any], proposed_flags: Dict[str, Any]) -> Dict[str, Any]:
    return {
        CONF_ROOM_TEMPERATURE_SENSOR: str(
            user_input.get(CONF_ROOM_TEMPERATURE_SENSOR, "") or ""
        ).strip(),
        CONF_NOTIFY_SERVICE: str(user_input.get(CONF_NOTIFY_SERVICE, "") or "").strip(),
        CONF_CONTACT_NAME: str(user_input.get(CONF_CONTACT_NAME, "") or "").strip(),
        CONF_CONTACT_PHONE: str(user_input.get(CONF_CONTACT_PHONE, "") or "").strip(),
        CONF_FRESHNESS_TIMEOUT: _clamp_timeout(user_input.get(CONF_FRESHNESS_TIMEOUT)),
        CONF_COLD_ROOM_THRESHOLD: _clamp_cold_threshold(
            user_input.get(CONF_COLD_ROOM_THRESHOLD)
        ),
        CONF_FLAGS: from_options(proposed_flags, gates=locked_gates()).to_dict(),
    }


def _proposed_flags(user_input: Dict[str, Any]) -> Dict[str, Any]:
    proposed: Dict[str, Any] = {"observe": True, "auto_ignite": False}
    for key in FLAG_KEYS:
        if key in ("observe", "auto_ignite"):
            continue
        proposed[key] = user_input.get(key, False)
    return proposed


class EdilkaminHeatConfigFlow(ConfigFlow, domain=DOMAIN):
    """Config flow: user -> read-only test (10 s, 0 publish) -> options."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: Dict[str, Any] = {}
        self._probe: Optional[Dict[str, Any]] = None

    async def async_step_user(self, user_input: Optional[Dict[str, Any]] = None) -> Any:
        if not await _async_mqtt_ready(self.hass):
            return self.async_abort(reason="mqtt_required")
        if user_input is not None:
            bridge_id = _normalize_bridge_id(user_input.get(CONF_BRIDGE_ID, DEFAULT_BRIDGE_ID))
            if not BRIDGE_ID_RE.match(bridge_id):
                return self.async_show_form(
                    step_id="user",
                    data_schema=self._user_schema(user_input),
                    errors={CONF_BRIDGE_ID: "invalid_bridge_id"},
                )
            await self.async_set_unique_id(bridge_id)
            self._abort_if_unique_id_configured()
            self._data = {
                CONF_BRIDGE_ID: bridge_id,
                CONF_NAME: str(user_input.get(CONF_NAME, DEFAULT_ENTRY_NAME) or DEFAULT_ENTRY_NAME).strip()
                or DEFAULT_ENTRY_NAME,
                CONF_ROOM: str(user_input.get(CONF_ROOM, "") or "").strip(),
            }
            self._probe = None
            return await self.async_step_test()
        return self.async_show_form(
            step_id="user", data_schema=self._user_schema()
        )

    def _user_schema(self, defaults: Optional[Dict[str, Any]] = None) -> Any:
        defaults = defaults or {}
        return _schema(
            vol.Schema(
                {
                    vol.Required(
                        CONF_BRIDGE_ID,
                        default=defaults.get(CONF_BRIDGE_ID, DEFAULT_BRIDGE_ID),
                    ): cv.string,
                    vol.Required(
                        CONF_NAME,
                        default=defaults.get(CONF_NAME, DEFAULT_ENTRY_NAME),
                    ): cv.string,
                    vol.Optional(CONF_ROOM, default=defaults.get(CONF_ROOM, "")): cv.string,
                }
            )
        )

    async def async_step_test(self, user_input: Optional[Dict[str, Any]] = None) -> Any:
        if self._probe is None:
            self._probe = await async_probe_bridge(
                self.hass,
                self._data.get(CONF_BRIDGE_ID, DEFAULT_BRIDGE_ID),
                PROBE_TIMEOUT_S,
            )
        if not self._probe.get("compatible", True):
            return self.async_abort(reason="unsupported_firmware")
        if user_input is not None:
            if self._probe.get("pending") and not user_input.get("create_pending", True):
                return self.async_abort(reason="cannot_connect")
            return await self.async_step_options()
        schema = _schema(
            vol.Schema(
                {
                    vol.Optional(
                        "create_pending",
                        default=bool(self._probe.get("pending", True)),
                    ): cv.boolean
                }
            )
        )
        return self.async_show_form(
            step_id="test",
            data_schema=schema,
            description_placeholders=_probe_placeholders(self._probe),
        )

    async def async_step_options(self, user_input: Optional[Dict[str, Any]] = None) -> Any:
        if user_input is not None:
            proposed = _proposed_flags(user_input)
            error = validate_flags(proposed, gates=locked_gates())
            if error is not None:
                return self.async_show_form(
                    step_id="options",
                    data_schema=_options_schema(user_input),
                    errors={"base": "invalid_flags"},
                    description_placeholders={"error": error},
                )
            options = _build_options(user_input, proposed)
            firmware = (self._probe or {}).get("firmware_version")
            if isinstance(firmware, str) and firmware.strip():
                self._data[CONF_FIRMWARE_VERSION] = firmware.strip()
            return self.async_create_entry(
                title=self._data.get(CONF_NAME, DEFAULT_ENTRY_NAME),
                data=self._data,
                options=options,
            )
        return self.async_show_form(
            step_id="options", data_schema=_options_schema()
        )

    async def async_step_reconfigure(
        self, user_input: Optional[Dict[str, Any]] = None
    ) -> Any:
        if not await _async_mqtt_ready(self.hass):
            return self.async_abort(reason="mqtt_required")
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            bridge_id = _normalize_bridge_id(user_input.get(CONF_BRIDGE_ID, DEFAULT_BRIDGE_ID))
            if not BRIDGE_ID_RE.match(bridge_id):
                return self.async_show_form(
                    step_id="reconfigure",
                    data_schema=self._reconfigure_schema(entry, user_input),
                    errors={CONF_BRIDGE_ID: "invalid_bridge_id"},
                )
            for other in self.hass.config_entries.async_entries(DOMAIN):
                if other.entry_id != entry.entry_id and other.unique_id == bridge_id:
                    return self.async_abort(reason="already_configured")
            probe = await async_probe_bridge(self.hass, bridge_id, PROBE_TIMEOUT_S)
            if not probe.get("compatible", True):
                return self.async_abort(reason="unsupported_firmware")
            data_updates = {
                CONF_BRIDGE_ID: bridge_id,
                CONF_NAME: str(
                    user_input.get(CONF_NAME, entry.title or DEFAULT_ENTRY_NAME)
                    or DEFAULT_ENTRY_NAME
                ).strip()
                or DEFAULT_ENTRY_NAME,
                CONF_ROOM: str(user_input.get(CONF_ROOM, "") or "").strip(),
            }
            firmware = probe.get("firmware_version")
            if isinstance(firmware, str) and firmware.strip():
                data_updates[CONF_FIRMWARE_VERSION] = firmware.strip()
            new_title = data_updates[CONF_NAME]
            if entry.unique_id != bridge_id:
                self.hass.config_entries.async_update_entry(entry, unique_id=bridge_id)
            if getattr(entry, "title", None) != new_title:
                # Keep the entry title aligned with the configured display name.
                self.hass.config_entries.async_update_entry(entry, title=new_title)
            return self.async_update_reload_and_abort(entry, data_updates=data_updates)
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self._reconfigure_schema(entry),
        )

    def _reconfigure_schema(
        self, entry: Any, defaults: Optional[Dict[str, Any]] = None
    ) -> Any:
        defaults = defaults or {}
        data = getattr(entry, "data", {}) or {}
        return _schema(
            vol.Schema(
                {
                    vol.Required(
                        CONF_BRIDGE_ID,
                        default=defaults.get(
                            CONF_BRIDGE_ID,
                            data.get(CONF_BRIDGE_ID, DEFAULT_BRIDGE_ID),
                        ),
                    ): cv.string,
                    vol.Required(
                        CONF_NAME,
                        default=defaults.get(
                            CONF_NAME,
                            data.get(CONF_NAME, getattr(entry, "title", DEFAULT_ENTRY_NAME)),
                        ),
                    ): cv.string,
                    vol.Optional(
                        CONF_ROOM,
                        default=defaults.get(CONF_ROOM, data.get(CONF_ROOM, "")),
                    ): cv.string,
                }
            )
        )

    @staticmethod
    def async_get_options_flow(config_entry: Any) -> "EdilkaminHeatOptionsFlow":
        return EdilkaminHeatOptionsFlow()


class EdilkaminHeatOptionsFlow(OptionsFlowWithReload):
    """Options flow with automatic reload (NO update listener registered)."""

    async def async_step_init(self, user_input: Optional[Dict[str, Any]] = None) -> Any:
        entry = self.config_entry
        current = dict(getattr(entry, "options", {}) or {})
        if user_input is not None:
            proposed = _proposed_flags(user_input)
            error = validate_flags(proposed, gates=locked_gates())
            if error is not None:
                return self.async_show_form(
                    step_id="init",
                    data_schema=_options_schema(user_input),
                    errors={"base": "invalid_flags"},
                    description_placeholders={"error": error},
                )
            return self.async_create_entry(data=_build_options(user_input, proposed))
        return self.async_show_form(
            step_id="init", data_schema=_options_schema(current)
        )
