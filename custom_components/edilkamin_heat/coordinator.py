"""Raw MQTT state store and push coordinator for Edilkamin Heat (M0).

Strictly read-only: this module subscribes with the Home Assistant MQTT
integration subscription helper only. It never imports a direct MQTT client
library and never calls any publish function.
"""
from __future__ import annotations

import time
from collections import deque
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Deque, Dict, List, Mapping, Optional

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

try:  # HA >= 2026.12
    from homeassistant.helpers.update_coordinator import (
        UpdateFailed,
        UpdateFailedUnreachable,
    )
except ImportError:  # pragma: no cover - compatibility with older HA test envs
    from homeassistant.helpers.update_coordinator import UpdateFailed  # type: ignore

    UpdateFailedUnreachable = UpdateFailed  # type: ignore

from .alerts import AlertEngine, AlertEvent
from .auto_ignite import (
    extract_ignition_count_today,
    parse_auto_ignite_diag,
)
from .const import (
    CONF_COLD_ROOM_THRESHOLD,
    CONF_FRESHNESS_TIMEOUT,
    CONF_ROOM_TEMPERATURE_SENSOR,
    DEFAULT_COLD_ROOM_THRESHOLD,
    DEFAULT_FRESHNESS_TIMEOUT,
    DOMAIN,
    JOURNAL_MAX_EVENTS,
    LOGGER,
    SCHEDULE_DRAFT_STORE_VERSION,
    STATE_SUBSCRIBE_QOS,
)
from .flags import CapabilityFlags, default_flags
from .protocol import (
    DEFAULT_BRIDGE_ID,
    DEFAULT_HEARTBEAT_TIMEOUT_S,
    JSON_STATE_SUFFIXES,
    STATE_SUFFIXES,
    compute_freshness,
    parse_message,
    topic,
)
from .schedule import (
    Schedule,
    draft_diverges,
    export_draft_state,
    extract_schedule_state,
    from_mapping as schedule_from_mapping,
    restore_draft_state,
    schedule_hash_hex,
    validate_publication as validate_schedule_publication,
)


_UNCERTAIN_PLANNER_STATES = (
    "failsafe:uncertain",
    "failsafe:alarm",
    "failsafe:state_corrupt",
    "failsafe:save_failed",
    "failsafe:action_failed",
)
_UNCERTAIN_LAST_RESULTS = (
    "uncertain",
    "ignored:alarm",
    "ignored:chrono_on",
    "ignored:chrono_unknown",
    "ignored:late",
    "ignored:not_ready",
    "ignored:ignition_budget",
    "ignored:time_invalid",
    "ignored:stop_latch",
    "ignored:unreachable",
    "ignored:bluetooth_off",
    "ignored:stale",
    "failed:queue_full",
    "failed:expired",
    "state_corrupt",
    "rejected:planner_owner",
)


def _to_epoch_seconds(clock_value: Any) -> float:
    if isinstance(clock_value, datetime):
        if clock_value.tzinfo is None:
            clock_value = clock_value.replace(tzinfo=timezone.utc)
        return clock_value.timestamp()
    return float(clock_value)


def _iso_utc(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat().replace("+00:00", "Z")


class RawStateStore:
    """Per-entry raw retained state store (keyed by ``bridge_id``).

    One instance exists per config entry so multiple bridges never share
    state. Documented rules:

    * Empty / whitespace-only payloads are ignored and DO NOT overwrite a
      previously valid state.
    * Invalid JSON (or a JSON-looking payload on a plain token topic) for a
      known state suffix is recorded as an unknown/invalid entry
      (``value: None, valid: False``) with a debug log; it never raises.
    * Unknown suffixes are ignored.
    * Each accepted record carries the reception wall-clock timestamp (from the
      injectable clock) and a monotonic timestamp.
    """

    def __init__(
        self,
        bridge_id: str = DEFAULT_BRIDGE_ID,
        clock: Optional[Callable[[], Any]] = None,
    ) -> None:
        self.bridge_id = bridge_id
        self._clock = clock or time.time
        self.states: Dict[str, Dict[str, Any]] = {}

    def _now(self) -> float:
        return _to_epoch_seconds(self._clock())

    def apply(self, suffix: str, payload: Any) -> Optional[Dict[str, Any]]:
        """Apply a raw message; returns the stored record or ``None`` if ignored."""
        if not isinstance(suffix, str) or suffix not in STATE_SUFFIXES:
            return None
        # Empty/whitespace payloads are ignored without overwriting valid state.
        if payload is None:
            return None
        if isinstance(payload, bytes):
            try:
                text = payload.decode("utf-8")
            except (UnicodeDecodeError, ValueError):
                text = None
        elif isinstance(payload, str):
            text = payload
        else:
            text = None
        if text is None or not text.strip():
            return None

        parsed = parse_message(suffix, payload)
        epoch = self._now()
        monotonic = time.monotonic()
        if parsed is None:
            record: Dict[str, Any] = {
                "suffix": suffix,
                "kind": "json" if suffix in JSON_STATE_SUFFIXES else "token",
                "value": None,
                "valid": False,
                "received_at": _iso_utc(epoch),
                "received_at_epoch": epoch,
                "received_monotonic": monotonic,
            }
            self.states[suffix] = record
            LOGGER.debug("Invalid payload on %s/%s marked unknown", self.bridge_id, suffix)
            return record

        record = {
            "suffix": suffix,
            "kind": parsed["kind"],
            "value": parsed["value"],
            "valid": True,
            "received_at": _iso_utc(epoch),
            "received_at_epoch": epoch,
            "received_monotonic": monotonic,
        }
        self.states[suffix] = record
        return record

    # Tolerant aliases for callers/tests.
    def update(self, suffix: str, payload: Any) -> Optional[Dict[str, Any]]:
        return self.apply(suffix, payload)

    def apply_message(self, suffix: str, payload: Any) -> Optional[Dict[str, Any]]:
        return self.apply(suffix, payload)

    def get(self, suffix: str) -> Optional[Dict[str, Any]]:
        record = self.states.get(suffix)
        return dict(record) if record is not None else None

    def value(self, suffix: str) -> Any:
        record = self.states.get(suffix)
        if not record or not record.get("valid"):
            return None
        return record.get("value")

    def json_value(self, suffix: str) -> Optional[Dict[str, Any]]:
        value = self.value(suffix)
        return value if isinstance(value, dict) else None

    def token_value(self, suffix: str) -> Optional[str]:
        value = self.value(suffix)
        return value if isinstance(value, str) else None

    def snapshot(self) -> Dict[str, Dict[str, Any]]:
        """Return a serializable copy of all stored records."""
        result: Dict[str, Dict[str, Any]] = {}
        for suffix, record in self.states.items():
            copied = dict(record)
            value = copied.get("value")
            if isinstance(value, dict):
                copied["value"] = dict(value)
            result[suffix] = copied
        return result

    def clear(self) -> None:
        self.states.clear()

    def __contains__(self, suffix: object) -> bool:
        return suffix in self.states

    def __len__(self) -> int:
        return len(self.states)


class EdilkaminCoordinator(DataUpdateCoordinator[Dict[str, Any]]):
    """Push coordinator fed by HA MQTT subscriptions (never publishes)."""

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        bridge_id: str = DEFAULT_BRIDGE_ID,
        flags: Optional[CapabilityFlags] = None,
        *,
        clock: Optional[Callable[[], Any]] = None,
        heartbeat_timeout_s: Optional[float] = None,
        update_interval_s: float = 30.0,
        journal: Optional[Deque[Dict[str, Any]]] = None,
        alert_engine: Optional[AlertEngine] = None,
        cold_room_threshold: Optional[float] = None,
    ) -> None:
        self.bridge_id = bridge_id
        self.flags = flags or default_flags()
        self.firmware_version: Optional[str] = None
        self.contract_compatible: Optional[bool] = None
        self.discovery_conflict: Optional[bool] = None
        self.setup_error: Optional[str] = None
        self.store = RawStateStore(bridge_id, clock=clock)
        self._clock = clock or time.time
        data = dict(getattr(config_entry, "data", {}) or {})
        options = dict(getattr(config_entry, "options", {}) or {})
        firmware = data.get("firmware_version") or options.get("firmware_version")
        if isinstance(firmware, str) and firmware.strip():
            self.firmware_version = firmware.strip()
        self._alert_store: Any = None
        self._alert_state_loaded = False
        self._command_store: Any = None
        self._command_state_loaded = False
        self._restoring_command_state = False
        self._pending_command_state_tasks: set = set()
        self._schedule_draft_store: Any = None
        self._schedule_draft_loaded = False
        self._schedule_draft: Optional[Schedule] = None
        self._schedule_draft_source_hash: Optional[str] = None
        self._schedule_draft_updated_at: Any = None
        self._schedule_draft_applied = False
        self._schedule_draft_persisted = False
        self._pending_schedule_draft_tasks: set = set()
        self._last_repair_sync_ts: Optional[float] = None
        self._pending_repair_tasks: set = set()
        self._time_invalid_since: Optional[float] = None
        self.auto_ignite_last_refusal_reason: Optional[str] = None
        if heartbeat_timeout_s is None:
            raw_timeout = options.get(
                CONF_FRESHNESS_TIMEOUT, DEFAULT_FRESHNESS_TIMEOUT
            )
            try:
                heartbeat_timeout_s = float(raw_timeout)
            except (TypeError, ValueError):
                heartbeat_timeout_s = float(DEFAULT_HEARTBEAT_TIMEOUT_S)
        self.heartbeat_timeout_s = float(heartbeat_timeout_s)
        self._options = options
        self.maintenance_mode = False
        self.last_alert_events: List[AlertEvent] = []
        self._start_unsub: Optional[Callable[[], None]] = None
        self._alert_notifications_created: set = set()
        self._pending_notification_tasks: set = set()

        threshold = cold_room_threshold
        if threshold is None:
            raw_threshold = options.get(
                CONF_COLD_ROOM_THRESHOLD, DEFAULT_COLD_ROOM_THRESHOLD
            )
            try:
                threshold = float(raw_threshold)
            except (TypeError, ValueError):
                threshold = DEFAULT_COLD_ROOM_THRESHOLD
        language = "fr"
        try:
            hass_config = getattr(hass, "config", None)
            if hass_config is not None:
                language = str(getattr(hass_config, "language", "fr") or "fr")
        except Exception:  # pragma: no cover - defensive
            language = "fr"
        self.alert_engine: AlertEngine = alert_engine or AlertEngine(
            bridge_id=bridge_id,
            clock=self._clock,
            cold_room_threshold=float(threshold),
            language=language,
        )
        self.journal: Deque[Dict[str, Any]] = (
            journal if journal is not None else deque(maxlen=JOURNAL_MAX_EVENTS)
        )
        self._unsubscribers: List[Callable[[], None]] = []
        self._topic_suffixes: Dict[str, str] = {
            topic(bridge_id, suffix): suffix for suffix in STATE_SUFFIXES
        }
        self._started = False
        self._stopped = False
        self._last_logged_online: Optional[bool] = None
        self._gateway: Any = None
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name="{domain} {bridge}".format(domain=DOMAIN, bridge=bridge_id),
            update_interval=timedelta(seconds=update_interval_s),
        )

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    async def async_start(self) -> None:
        """Subscribe to all 18 retained/state topics via HA MQTT integration."""
        if self._started or self._stopped:
            return
        for full_topic in sorted(self._topic_suffixes):
            suffix = self._topic_suffixes[full_topic]
            unsubscribe = await mqtt.async_subscribe(
                self.hass,
                full_topic,
                self._make_callback(suffix),
                qos=STATE_SUBSCRIBE_QOS,
                encoding="utf-8",
            )
            self._unsubscribers.append(unsubscribe)
        self._started = True

    def async_stop(self) -> None:
        """Unsubscribe all MQTT subscriptions and stop processing (idempotent)."""
        self._stopped = True
        self._started = False
        for unsubscribe in self._unsubscribers:
            try:
                unsubscribe()
            except Exception:  # pragma: no cover - defensive cleanup
                LOGGER.debug("MQTT unsubscribe failed", exc_info=True)
        self._unsubscribers.clear()
        if self._start_unsub is not None:
            try:
                self._start_unsub()
            except Exception:  # pragma: no cover - defensive cleanup
                LOGGER.debug("Start listener removal failed", exc_info=True)
            self._start_unsub = None
        for task in list(self._pending_notification_tasks):
            try:
                task.cancel()
            except Exception:  # pragma: no cover
                pass
        self._pending_notification_tasks.clear()
        for task in list(self._pending_repair_tasks):
            try:
                task.cancel()
            except Exception:  # pragma: no cover
                pass
        self._pending_repair_tasks.clear()
        self._gateway = None

    async def async_shutdown(self) -> None:
        """Unsubscribe MQTT, flush stores and cancel refresh timer."""
        gateway = self._gateway
        self.async_stop()
        await self.async_flush_command_state(gateway)
        await self.async_flush_schedule_draft()
        parent_shutdown = getattr(super(), "async_shutdown", None)
        if callable(parent_shutdown):
            await parent_shutdown()

    async def async_load_alert_state(self) -> None:
        """Load persisted alert state (restart-safe re-emission and boot dedupe)."""
        if self._alert_state_loaded:
            return
        self._alert_state_loaded = True
        if not self.alerts_enabled:
            # Never expose restored alerts while the observation capability is off.
            return
        try:
            from homeassistant.helpers.storage import Store

            store = Store(
                self.hass,
                1,
                "{domain}.{bridge}.alerts".format(
                    domain=DOMAIN, bridge=self.bridge_id
                ),
            )
            data = await store.async_load()
            self._alert_store = store
            if data:
                self.alert_engine.restore_state(data)
                self.record_event("alert_state_restored")
        except Exception:
            LOGGER.debug("Alert state load skipped", exc_info=True)

    def _schedule_alert_state_save(self) -> None:
        store = self._alert_store
        if store is None or self.hass is None:
            return
        state = self.alert_engine.export_state()
        try:
            task = self.hass.async_create_task(store.async_save(state))
            if task is not None:
                self._pending_notification_tasks.add(task)
                task.add_done_callback(
                    lambda t: self._pending_notification_tasks.discard(t)
                )
        except Exception:
            LOGGER.debug("Alert state save skipped", exc_info=True)

    async def async_load_command_state(self) -> None:
        """Load persisted gateway uncertain lock (best effort, no replay).

        Persisted per bridge with ``homeassistant.helpers.storage.Store``.
        Never blocks setup, never depends on the ``alerts`` flag, and never
        restores or republishes a pending command: only the uncertain lock
        boolean is restored via ``gateway.restore_state``.
        """
        if self._command_state_loaded:
            return
        gateway = self._gateway
        if gateway is None or not hasattr(gateway, "restore_state"):
            return
        self._command_state_loaded = True
        try:
            from homeassistant.helpers.storage import Store

            store = Store(
                self.hass,
                1,
                "{domain}.{bridge}.command".format(
                    domain=DOMAIN, bridge=self.bridge_id
                ),
            )
            self._command_store = store
            data = await store.async_load()
            if data:
                self._restoring_command_state = True
                try:
                    restored = bool(gateway.restore_state(data))
                finally:
                    self._restoring_command_state = False
                if restored:
                    self.record_event("command_uncertain_restored")
        except Exception:
            LOGGER.debug("Command state load skipped", exc_info=True)
            # Fail closed: if the persisted uncertain lock cannot be read,
            # keep non-stop commands locked until an explicit stop/resume.
            try:
                self._restoring_command_state = True
                try:
                    gateway.restore_state({"uncertain_locked": True})
                finally:
                    self._restoring_command_state = False
                self.record_event("command_state_load_failed_locked")
            except Exception:  # pragma: no cover - defensive
                LOGGER.debug("Command state fail-closed restore failed", exc_info=True)

    @property
    def command_state_persisted(self) -> bool:
        """True when the per-bridge command state store is active."""
        return self._command_store is not None

    def on_command_state_change(self, state: Any = None) -> None:
        """Gateway listener: persist on uncertain lock change (best effort)."""
        if self._restoring_command_state:
            return
        self._schedule_command_state_save(state)

    def _schedule_command_state_save(self, state: Any = None) -> None:
        store = self._command_store
        if store is None or self.hass is None:
            return
        if state is None:
            gateway = self._gateway
            if gateway is None or not hasattr(gateway, "export_state"):
                return
            state = gateway.export_state()
        try:
            task = self.hass.async_create_task(store.async_save(state))
            if task is not None:
                self._pending_command_state_tasks.add(task)
                task.add_done_callback(
                    lambda t: self._pending_command_state_tasks.discard(t)
                )
        except Exception:
            LOGGER.debug("Command state save skipped", exc_info=True)

    async def async_flush_command_state(self, gateway: Any = None) -> None:
        """Cancel pending saves and flush the final uncertain lock on unload."""
        store = self._command_store
        self._command_store = None
        for task in list(self._pending_command_state_tasks):
            try:
                task.cancel()
            except Exception:  # pragma: no cover - defensive cleanup
                pass
        self._pending_command_state_tasks.clear()
        if store is None or self.hass is None:
            return
        target = gateway if gateway is not None else self._gateway
        if target is None or not hasattr(target, "export_state"):
            return
        try:
            await store.async_save(target.export_state())
        except Exception:
            LOGGER.debug("Command state flush skipped", exc_info=True)

    # ------------------------------------------------------------------
    # M4 brouillon de planning par pont (Store local, 0 publish, 0 rejeu)
    # ------------------------------------------------------------------
    def _ensure_schedule_draft_store(self) -> Any:
        if self._schedule_draft_store is not None:
            return self._schedule_draft_store
        if self.hass is None:
            return None
        try:
            from homeassistant.helpers.storage import Store

            self._schedule_draft_store = Store(
                self.hass,
                SCHEDULE_DRAFT_STORE_VERSION,
                "{domain}.{bridge}.schedule_draft".format(
                    domain=DOMAIN, bridge=self.bridge_id
                ),
            )
        except Exception:
            LOGGER.debug("Schedule draft store unavailable", exc_info=True)
            return None
        return self._schedule_draft_store

    async def async_load_schedule_draft(self) -> None:
        """Charge le brouillon persistant par pont (best effort, jamais publié)."""
        if self._schedule_draft_loaded:
            return
        self._schedule_draft_loaded = True
        self._schedule_draft_persisted = False
        store = self._ensure_schedule_draft_store()
        if store is None:
            return
        try:
            data = await store.async_load()
        except Exception:
            LOGGER.debug("Schedule draft load skipped", exc_info=True)
            self.record_event("schedule_draft_load_failed")
            return
        if not data:
            return
        restored = restore_draft_state(data)
        if restored is None:
            self._schedule_draft = None
            self._schedule_draft_source_hash = None
            self._schedule_draft_updated_at = None
            self._schedule_draft_applied = False
            self.record_event("schedule_draft_invalid_ignored")
            remover = getattr(store, "async_remove", None)
            if callable(remover):
                try:
                    result = remover()
                    if hasattr(result, "__await__"):
                        await result
                except Exception:
                    LOGGER.debug("Schedule draft removal skipped", exc_info=True)
            return
        schedule, _token = schedule_from_mapping(restored.get("draft"))
        if schedule is None:
            self._schedule_draft = None
            self._schedule_draft_source_hash = None
            self._schedule_draft_updated_at = None
            self._schedule_draft_applied = False
            self.record_event("schedule_draft_invalid_ignored")
            return
        self._schedule_draft = schedule
        self._schedule_draft_source_hash = restored.get("source_hash")
        self._schedule_draft_updated_at = restored.get("updated_at")
        self._schedule_draft_applied = False
        self._schedule_draft_persisted = True
        self.record_event(
            "schedule_draft_restored",
            hash=restored.get("hash"),
            source_hash=restored.get("source_hash"),
        )

    @property
    def schedule_draft(self) -> Optional[Dict[str, Any]]:
        """Mapping canonique du brouillon courant (ou ``None``)."""
        if self._schedule_draft is None:
            return None
        try:
            return self._schedule_draft.to_mapping()
        except Exception:
            return None

    @property
    def schedule_draft_hash(self) -> Optional[str]:
        if self._schedule_draft is None:
            return None
        try:
            digest = schedule_hash_hex(self._schedule_draft)
            return digest or None
        except Exception:
            return None

    @property
    def schedule_draft_source_hash(self) -> Optional[str]:
        return self._schedule_draft_source_hash

    @property
    def schedule_draft_updated_at(self) -> Any:
        return self._schedule_draft_updated_at

    @property
    def schedule_draft_persisted(self) -> bool:
        return bool(self._schedule_draft_persisted)

    @property
    def schedule_draft_applied(self) -> bool:
        return bool(self._schedule_draft_applied)

    def schedule_esp_state(self) -> Dict[str, Any]:
        """État ESP ``schedule/state`` extrait/vérifié (jamais d'exception)."""
        try:
            raw = self.store.json_value("schedule/state")
        except Exception:
            raw = None
        return extract_schedule_state(raw)

    @property
    def schedule_esp_hash(self) -> Optional[str]:
        info = self.schedule_esp_state()
        return info.get("hash") if info.get("valid") is True else None

    @property
    def schedule_esp_mapping(self) -> Optional[Dict[str, Any]]:
        info = self.schedule_esp_state()
        if info.get("valid") is not True:
            return None
        mapping = info.get("schedule_mapping")
        return mapping if isinstance(mapping, dict) else None

    @property
    def schedule_draft_diverges(self) -> bool:
        """Vrai si un brouillon existe et diffère de l'ESP (ou ESP invalide)."""
        if self._schedule_draft is None:
            return False
        try:
            return bool(draft_diverges(self._schedule_draft, self.schedule_esp_state()))
        except Exception:
            return True

    def schedule_divergence_info(self) -> Dict[str, Any]:
        """Vue cohérente brouillon/ESP pour entités, panneau et diagnostics."""
        esp_info = self.schedule_esp_state()
        esp_valid = esp_info.get("valid") is True
        esp_hash = esp_info.get("hash") if esp_valid else None
        draft_mapping = self.schedule_draft
        draft_hash = self.schedule_draft_hash
        available = draft_mapping is not None
        if not available:
            diverges = False
            reason = "no_draft"
        elif not esp_valid:
            diverges = True
            reason = "esp_invalid"
        else:
            try:
                diverges = bool(draft_diverges(self._schedule_draft, esp_info))
            except Exception:
                diverges = True
            reason = "divergent" if diverges else "aligned"
        esp_mapping = (
            esp_info.get("schedule_mapping") if esp_valid else None
        )
        return {
            "draft_available": available,
            "draft_hash": draft_hash,
            "esp_hash": esp_hash,
            "draft_updated_at": self._schedule_draft_updated_at,
            "draft_applied": bool(available and not diverges),
            "diverges": diverges,
            "reason": reason,
            "draft": draft_mapping,
            "schedule": esp_mapping if isinstance(esp_mapping, dict) else None,
        }

    def _schedule_draft_export(self) -> Optional[Dict[str, Any]]:
        if self._schedule_draft is None:
            return None
        try:
            return export_draft_state(
                self._schedule_draft,
                source_hash=self._schedule_draft_source_hash,
                updated_at=self._schedule_draft_updated_at,
            )
        except Exception:
            return None

    async def async_save_schedule_draft(self, schedule: Any) -> bool:
        """Valide et persiste un brouillon local (jamais appliqué/publié)."""
        if isinstance(schedule, Schedule):
            schedule_obj: Optional[Schedule] = schedule
            token: Optional[str] = None
        else:
            schedule_obj, token = schedule_from_mapping(schedule)
        if schedule_obj is None:
            self.record_event(
                "schedule_draft_invalid", reason=token or "invalid_type"
            )
            return False
        publish_error = validate_schedule_publication(schedule_obj)
        if publish_error is not None:
            self.record_event("schedule_draft_invalid", reason=publish_error)
            return False
        store = self._ensure_schedule_draft_store()
        esp_info = self.schedule_esp_state()
        esp_hash = esp_info.get("hash") if esp_info.get("valid") is True else None
        updated_at = _iso_utc(_to_epoch_seconds(self._clock()))
        self._schedule_draft = schedule_obj
        self._schedule_draft_source_hash = esp_hash
        self._schedule_draft_updated_at = updated_at
        self._schedule_draft_applied = False
        export = self._schedule_draft_export()
        if store is None or export is None:
            self._schedule_draft_persisted = False
            self.record_event("schedule_draft_save_failed")
            return False
        try:
            await store.async_save(export)
        except Exception:
            LOGGER.debug("Schedule draft save failed", exc_info=True)
            self._schedule_draft_persisted = False
            self.record_event("schedule_draft_save_failed")
            return False
        self._schedule_draft_persisted = True
        return True

    def on_schedule_published(self, schedule: Any) -> bool:
        """Aligne le brouillon sur un planning confirmé par le poêle (0 publish)."""
        if isinstance(schedule, Schedule):
            schedule_obj: Optional[Schedule] = schedule
        else:
            schedule_obj = None
            if isinstance(schedule, Mapping):
                schedule_obj, _token = schedule_from_mapping(schedule)
            elif isinstance(schedule, str):
                from .schedule import parse_schedule as _parse_schedule

                schedule_obj, _token = _parse_schedule(schedule)
        if schedule_obj is None:
            self.record_event("schedule_published_draft_invalid")
            return False
        publish_error = validate_schedule_publication(schedule_obj)
        if publish_error is not None:
            self.record_event(
                "schedule_published_draft_invalid", reason=publish_error
            )
            return False
        digest = schedule_hash_hex(schedule_obj)
        updated_at = _iso_utc(_to_epoch_seconds(self._clock()))
        self._schedule_draft = schedule_obj
        self._schedule_draft_source_hash = digest
        self._schedule_draft_updated_at = updated_at
        self._schedule_draft_applied = True
        self._schedule_schedule_draft_persist()
        return True

    def _schedule_schedule_draft_persist(self) -> None:
        store = self._ensure_schedule_draft_store()
        export = self._schedule_draft_export()
        if store is None or export is None or self.hass is None:
            self._schedule_draft_persisted = False
            return
        try:
            task = self.hass.async_create_task(store.async_save(export))
            self._schedule_draft_persisted = True
            if task is not None:
                self._pending_schedule_draft_tasks.add(task)

                def _done(t: Any) -> None:
                    self._pending_schedule_draft_tasks.discard(t)
                    try:
                        exc = t.exception()
                    except Exception:
                        exc = None
                    if exc is not None:
                        self._schedule_draft_persisted = False
                        self.record_event("schedule_draft_save_failed")

                task.add_done_callback(_done)
        except Exception:
            self._schedule_draft_persisted = False
            LOGGER.debug("Schedule draft save skipped", exc_info=True)

    async def async_adopt_schedule(
        self, schedule: Any = None, *, source_hash: Optional[str] = None
    ) -> bool:
        """Copie le planning ESP (ou fourni) dans le brouillon local (0 publish)."""
        if schedule is None:
            esp_info = self.schedule_esp_state()
            if esp_info.get("valid") is not True:
                self.record_event(
                    "schedule_adopt_refused", reason="schedule_state_invalid"
                )
                return False
            schedule_obj = esp_info.get("schedule")
            source = esp_info.get("hash")
        else:
            if isinstance(schedule, Schedule):
                schedule_obj = schedule
            else:
                schedule_obj, _token = schedule_from_mapping(schedule)
            source = (
                source_hash
                if isinstance(source_hash, str) and source_hash
                else None
            )
            if source is None:
                esp_info = self.schedule_esp_state()
                if esp_info.get("valid") is True:
                    source = esp_info.get("hash")
        if schedule_obj is None or validate_schedule_publication(schedule_obj) is not None:
            self.record_event(
                "schedule_adopt_refused", reason="schedule_state_invalid"
            )
            return False
        store = self._ensure_schedule_draft_store()
        updated_at = _iso_utc(_to_epoch_seconds(self._clock()))
        self._schedule_draft = schedule_obj
        self._schedule_draft_source_hash = source if isinstance(source, str) else None
        self._schedule_draft_updated_at = updated_at
        self._schedule_draft_applied = True
        export = self._schedule_draft_export()
        if store is None or export is None:
            self._schedule_draft_persisted = False
            self.record_event("schedule_draft_save_failed")
            return False
        try:
            await store.async_save(export)
        except Exception:
            LOGGER.debug("Schedule draft adopt save failed", exc_info=True)
            self._schedule_draft_persisted = False
            self.record_event("schedule_draft_save_failed")
            return False
        self._schedule_draft_persisted = True
        return True

    async def async_flush_schedule_draft(self) -> None:
        """Annule les sauvegardes en attente et flushe le brouillon à l'unload."""
        store = self._schedule_draft_store
        self._schedule_draft_store = None
        for task in list(self._pending_schedule_draft_tasks):
            try:
                task.cancel()
            except Exception:  # pragma: no cover - defensive cleanup
                pass
        self._pending_schedule_draft_tasks.clear()
        if store is None or self.hass is None:
            return
        export = self._schedule_draft_export()
        if export is None:
            return
        try:
            await store.async_save(export)
        except Exception:
            LOGGER.debug("Schedule draft flush skipped", exc_info=True)

    async def async_detect_discovery_conflict(self) -> Optional[bool]:
        """Best-effort read-only check for coexisting firmware/legacy discovery."""
        try:
            from homeassistant.helpers import entity_registry as er

            registry = er.async_get(self.hass)
            prefix = "{bridge}_edilkamin_".format(bridge=self.bridge_id)
            found = any(
                isinstance(getattr(entity, "unique_id", None), str)
                and entity.unique_id.startswith(prefix)
                for entity in registry.entities.values()
            )
            self.discovery_conflict = bool(found)
        except Exception:
            LOGGER.debug("Discovery conflict detection skipped", exc_info=True)
        return self.discovery_conflict

    @property
    def contract_state_compatible(self) -> Optional[bool]:
        """None until contract states are received; False if a record is invalid."""
        watched = ("authority/state", "schedule/state", "bridge/last_seen")
        present = [suffix for suffix in watched if suffix in self.store]
        if not present:
            return None
        for suffix in present:
            record = self.store.get(suffix)
            if record is not None and record.get("valid") is False:
                return False
        return True

    def _time_invalid_duration_s(self, now: Any = None) -> Optional[float]:
        token = self.store.token_value("time_valid/state")
        current = _to_epoch_seconds(now if now is not None else self._clock())
        if token == "OFF":
            if self._time_invalid_since is None:
                self._time_invalid_since = current
            return max(0.0, current - self._time_invalid_since)
        if token == "ON":
            self._time_invalid_since = None
        return None

    def _repair_snapshot(self) -> Dict[str, Any]:
        snapshot = self.alert_snapshot()
        snapshot["time_invalid_since_s"] = self._time_invalid_duration_s()
        snapshot["firmware_version"] = self.firmware_version
        snapshot["contract_compatible"] = (
            self.contract_compatible
            if self.contract_compatible is not None
            else self.contract_state_compatible
        )
        snapshot["discovery_conflict"] = self.discovery_conflict
        snapshot["setup_error"] = self.setup_error
        reason = self.auto_ignite_last_refusal_reason
        snapshot["auto_ignite_last_refusal_reason"] = reason
        snapshot["auto_ignite_refused"] = bool(reason)
        snapshot["auto_ignite_u1_unresolved"] = reason in (
            "u1_unresolved",
            "rejected:u1_unresolved",
        )
        return snapshot

    def note_auto_ignite_refusal(self, reason: Optional[str]) -> None:
        """Record the last auto_ignite refusal for the informative admin repair."""
        if reason is None:
            self.auto_ignite_last_refusal_reason = None
        elif isinstance(reason, str) and reason.strip():
            self.auto_ignite_last_refusal_reason = reason.strip()[:80]
        self._schedule_repair_sync(force=True)

    async def async_sync_repairs_now(self) -> None:
        entry = getattr(self, "config_entry", None)
        if entry is None:
            return
        try:
            from .repairs import async_sync_repairs

            await async_sync_repairs(self.hass, entry, self._repair_snapshot(), self.bridge_id)
            self._last_repair_sync_ts = _to_epoch_seconds(self._clock())
        except Exception:
            LOGGER.debug("Repair sync skipped", exc_info=True)

    def _schedule_repair_sync(self, force: bool = False) -> None:
        if self.hass is None:
            return
        now = _to_epoch_seconds(self._clock())
        if (
            not force
            and self._last_repair_sync_ts is not None
            and (now - self._last_repair_sync_ts) < 5.0
        ):
            return
        try:
            task = self.hass.async_create_task(self.async_sync_repairs_now())
            if task is not None:
                self._pending_repair_tasks.add(task)
                task.add_done_callback(
                    lambda t: self._pending_repair_tasks.discard(t)
                )
        except Exception:
            LOGGER.debug("Repair sync scheduling skipped", exc_info=True)

    def attach_gateway(self, gateway: Any) -> None:
        """Attach the entry gateway so authority/state updates its guard mode."""
        self._gateway = gateway
        gateway._authority_mode = self.authority_mode or "shadow"

    @property
    def auto_ignite_diag_state(self) -> Dict[str, Any]:
        """Freshness/provenance-aware firmware announcements view."""
        diag = self.store.json_value("planner/diag/state") or {}
        return parse_auto_ignite_diag(
            diag,
            now=self._clock(),
            firmware_version=self.firmware_version,
        )

    @property
    def auto_ignite_firmware_state(self) -> Dict[str, bool]:
        """Optional firmware announcements parsed from ``planner/diag/state``.

        Missing/unverified/stale provenance is always False (fail closed).
        No new MQTT topic is subscribed: the frozen 18-topic contract is
        preserved.
        """
        parsed = self.auto_ignite_diag_state
        if parsed.get("diag_fresh") is not True:
            return {"auto_ignite_capability": False, "u1_resolved": False}
        return {
            "auto_ignite_capability": bool(
                parsed.get("auto_ignite_capability")
            ),
            "u1_resolved": bool(parsed.get("u1_resolved")),
        }

    @property
    def auto_ignite_capability(self) -> bool:
        return bool(self.auto_ignite_firmware_state.get("auto_ignite_capability"))

    @property
    def u1_resolved(self) -> bool:
        return bool(self.auto_ignite_firmware_state.get("u1_resolved"))

    @property
    def auto_ignite_kill_switch(self) -> bool:
        return getattr(self.flags, "auto_ignite_kill_switch", False) is True

    @property
    def ignition_count_today(self) -> Optional[int]:
        diag = self.store.json_value("planner/diag/state")
        return extract_ignition_count_today(diag or {})

    def command_snapshot(self) -> Dict[str, Any]:
        """Return a pure, secret-free snapshot for command guards/confirmation.

        Combines retained contract states (authority/override/command result/
        planner), derived ``safe_active``/``uncertain``/``alarm_active`` flags
        and the gateway in-flight state. Never includes secrets or payloads.
        """
        try:
            alert = self.alert_snapshot()
        except Exception:
            LOGGER.debug("Command snapshot alert fallback failed", exc_info=True)
            alert = {}
        override_raw = self.store.json_value("override/state")
        override = override_raw if isinstance(override_raw, dict) else {}
        authority_state = self.store.json_value("authority/state")
        command_result = self.store.json_value("command_result/state")
        planner = self.store.token_value("planner/state")
        planner_text = planner.strip().lower() if isinstance(planner, str) else ""
        last_result = self.store.token_value("planner/last_result/state")
        last_result_text = last_result.strip().lower() if isinstance(last_result, str) else ""
        bridge_alert = self.store.token_value("bridge/alert/state")
        override_mode = override.get("mode") if isinstance(override.get("mode"), str) else None
        if isinstance(override_mode, str):
            override_mode = override_mode.strip().lower() or None
        command = command_result if isinstance(command_result, dict) else {}
        command_status = command.get("status") if isinstance(command.get("status"), str) else None
        stove_reachable = self.stove_reachable

        alarm_evidence = bool(
            alert.get("alarm_active") is True
            or planner_text in ("failsafe:alarm", "suspended:alarm")
            or last_result_text == "ignored:alarm"
            or (isinstance(bridge_alert, str) and "alarm" in bridge_alert.casefold())
        )
        uncertain_evidence = bool(
            alert.get("uncertain") is True
            or planner_text in _UNCERTAIN_PLANNER_STATES
            or last_result_text in _UNCERTAIN_LAST_RESULTS
            or (isinstance(command_status, str) and command_status.strip().lower() == "uncertain")
            or (override_mode == "stop" and stove_reachable is False)
        )
        safe_active = bool(
            override_mode == "safe"
            or planner_text == "manual_override:safe"
            or (
                planner_text.startswith("failsafe:")
                and planner_text not in ("failsafe:uncertain", "failsafe:alarm")
            )
        )
        time_valid = self.store.token_value("time_valid/state")
        if time_valid not in ("ON", "OFF"):
            time_valid = None
        schedule_state_raw = self.store.json_value("schedule/state")
        schedule_raw = schedule_state_raw or {}
        schedule_valid = (
            schedule_raw.get("valid")
            if isinstance(schedule_raw.get("valid"), bool)
            else None
        )
        gateway = self._gateway
        command_in_flight = bool(getattr(gateway, "in_flight", False))
        fresh = bool(alert.get("fresh"))
        stale = bool(alert.get("stale"))
        schedule_status_raw = self.store.json_value("schedule/status")
        schedule_esp_info = self.schedule_esp_state()
        schedule_hash = (
            schedule_esp_info.get("hash")
            if schedule_esp_info.get("valid") is True
            else None
        )
        diag_state = self.store.json_value("planner/diag/state") or {}
        firmware_auto = parse_auto_ignite_diag(
            diag_state,
            now=self._clock(),
            firmware_version=self.firmware_version,
        )
        ignition_count_today = extract_ignition_count_today(diag_state)
        authority_auto = (
            authority_state.get("auto_ignite")
            if isinstance(authority_state, dict)
            else None
        )
        authority_auto = authority_auto if isinstance(authority_auto, bool) else None
        return {
            "authority_mode": self.authority_mode,
            "authority_state": dict(authority_state) if isinstance(authority_state, dict) else None,
            "bridge_online": bool(alert.get("bridge_online")),
            "fresh": fresh,
            "stale": stale,
            "stove_reachable": stove_reachable,
            "planner_state": planner,
            "last_result": last_result,
            "override": dict(override_raw) if isinstance(override_raw, dict) else None,
            "override_state": dict(override_raw) if isinstance(override_raw, dict) else None,
            "override_mode": override_mode,
            "heating_state": alert.get("heating_state"),
            "uncertain": uncertain_evidence,
            "alarm_active": alarm_evidence,
            "safe_active": safe_active,
            "maintenance": bool(self.maintenance_mode),
            "time_valid": time_valid,
            "schedule_valid": schedule_valid,
            "schedule_status": (
                dict(schedule_status_raw)
                if isinstance(schedule_status_raw, dict)
                else None
            ),
            "schedule_state": (
                dict(schedule_state_raw)
                if isinstance(schedule_state_raw, dict)
                else None
            ),
            "schedule_hash": schedule_hash,
            "command_result": (
                dict(command_result) if isinstance(command_result, dict) else None
            ),
            "command_in_flight": command_in_flight,
            "bridge_alert": bridge_alert,
            "diag_fresh": bool(firmware_auto.get("diag_fresh")),
            "diag_provenance": firmware_auto.get("diag_provenance"),
            "diag_age_s": firmware_auto.get("diag_age_s"),
            "firmware_supported": bool(firmware_auto.get("firmware_supported")),
            "auto_ignite_capability": bool(
                firmware_auto.get("auto_ignite_capability")
            )
            if firmware_auto.get("diag_fresh") is True
            else False,
            "u1_resolved": bool(firmware_auto.get("u1_resolved"))
            if firmware_auto.get("diag_fresh") is True
            else False,
            "auto_ignite_capability_announced": bool(
                firmware_auto.get("announced_auto_ignite_capability")
            ),
            "u1_resolved_announced": bool(
                firmware_auto.get("announced_u1_resolved")
            ),
            "auto_ignite_kill_switch": bool(self.auto_ignite_kill_switch),
            "auto_ignite_current": authority_auto,
            "ignition_count_today": ignition_count_today,
        }

    # ------------------------------------------------------------------
    # MQTT callbacks
    # ------------------------------------------------------------------
    def _make_callback(self, suffix: str) -> Callable[[Any], None]:
        # Must be marked @callback so HA MQTT runs it on the event loop, not
        # in a SyncWorker executor thread (HA 2026.12 thread-safety contract).
        @callback
        def _handle(msg: Any) -> None:
            self._handle_message(suffix, msg)

        return _handle

    @callback
    def _handle_message(self, suffix: str, msg: Any) -> None:
        if self._stopped:
            return
        payload = getattr(msg, "payload", msg)
        record = self.store.apply(suffix, payload)
        if record is None:
            return
        if suffix == "authority/state":
            value = record.get("value")
            if isinstance(value, dict) and isinstance(value.get("mode"), str):
                if self._gateway is not None:
                    self._gateway._authority_mode = value["mode"].strip().lower()
        self._note_bridge_transition()
        # Alert reevaluation on every accepted MQTT message (engine is cheap).
        self._evaluate_alerts_sync(reason="mqtt")
        self._schedule_repair_sync()
        self.async_set_updated_data(self._build_snapshot())

    # ------------------------------------------------------------------
    # M1-M2 supervision: alerts only (0 publish, 0 push in observe)
    # ------------------------------------------------------------------
    @property
    def alerts_enabled(self) -> bool:
        """Observation capability flag: alerts are opt-in (safe defaults)."""
        return bool(getattr(self.flags, "alerts", False))

    def alert_snapshot(self, now: Any = None) -> Dict[str, Any]:
        """Build the pure alert snapshot from retained contract states."""
        try:
            freshness = self.freshness(now)
        except Exception:
            freshness = {"age_s": None, "fresh": False, "stale": True, "online": False}
        availability = self.availability
        if availability == "OFFLINE":
            bridge_online = False
        elif availability == "ONLINE" and self.heartbeat_at is None:
            bridge_online = True
        else:
            bridge_online = bool(freshness.get("fresh"))
        override_raw = self.store.json_value("override/state")
        schedule_raw = self.store.json_value("schedule/state")
        status_raw = self.store.json_value("schedule/status")
        override = override_raw or {}
        schedule = schedule_raw or {}
        command = self.store.json_value("command_result/state") or {}
        last_seen_raw = self.store.json_value("bridge/last_seen")
        last_seen = last_seen_raw or {}
        planner = self.store.token_value("planner/state")
        last_result = self.store.token_value("planner/last_result/state")
        bridge_alert = self.store.token_value("bridge/alert/state")
        override_mode = override.get("mode") if isinstance(override.get("mode"), str) else None
        command_status = (
            command.get("status") if isinstance(command.get("status"), str) else None
        )
        heating_state = self._derived_heating_state(planner, last_result, command, override)
        heating_expected = (
            override.get("chauffage_attendu")
            if isinstance(override.get("chauffage_attendu"), bool)
            else None
        )
        time_valid = self.store.token_value("time_valid/state")
        if time_valid not in ("ON", "OFF"):
            time_valid = None
        room_entity = self._options.get(CONF_ROOM_TEMPERATURE_SENSOR)
        room_configured = isinstance(room_entity, str) and bool(room_entity.strip())
        room_temperature: Optional[float] = None
        if room_configured:
            state = self.hass.states.get(room_entity.strip())
            if state is not None and state.state not in ("unknown", "unavailable", ""):
                try:
                    room_temperature = float(state.state)
                except (TypeError, ValueError):
                    room_temperature = None
        try:
            threshold = float(
                self._options.get(CONF_COLD_ROOM_THRESHOLD, DEFAULT_COLD_ROOM_THRESHOLD)
            )
        except (TypeError, ValueError):
            threshold = float(DEFAULT_COLD_ROOM_THRESHOLD)
        # Derived explicit contract flags (unknown => None, never silently False).
        alarm_evidence = bool(
            planner in ("failsafe:alarm", "suspended:alarm")
            or last_result == "ignored:alarm"
            or (bridge_alert and "alarm" in bridge_alert.casefold())
        )
        alarm_known = bool(
            planner is not None or last_result is not None or bridge_alert is not None
        )
        alarm_active: Optional[bool] = True if alarm_evidence else (False if alarm_known else None)
        uncertain_evidence = bool(
            planner in _UNCERTAIN_PLANNER_STATES
            or last_result in _UNCERTAIN_LAST_RESULTS
            or command_status == "uncertain"
            or (override_mode == "stop" and self.stove_reachable is False)
        )
        uncertain_known = bool(
            planner is not None or last_result is not None or command_status is not None
        )
        uncertain: Optional[bool] = (
            True if uncertain_evidence else (False if uncertain_known else None)
        )
        # Desired target from contract (override target_temp or active schedule slot).
        target_desired = self._desired_target(override, schedule, self.store.token_value("active_slot/state"))
        return {
            "fresh": bool(freshness.get("fresh")),
            "stale": bool(freshness.get("stale")),
            "bridge_online": bridge_online,
            "availability": availability,
            "heartbeat_age_s": freshness.get("age_s"),
            "authority_mode": self.authority_mode,
            "planner_state": planner,
            "last_result": last_result,
            "override": override_raw,
            "override_mode": override_mode,
            "heating_state": heating_state,
            "heating_expected": heating_expected,
            "active_slot": self.store.token_value("active_slot/state"),
            # real stove target is not part of the 18-topic contract (documented limit).
            "target_real": None,
            "target_desired": target_desired,
            "room_temperature": room_temperature,
            "room_sensor_configured": bool(room_configured),
            "cold_room_threshold": threshold,
            "schedule": schedule_raw,
            "schedule_status": status_raw,
            "schedule_valid": schedule.get("valid") if isinstance(schedule.get("valid"), bool) else None,
            "time_valid": time_valid,
            "stove_reachable": self.stove_reachable,
            "boot": dict(last_seen) if last_seen_raw is not None else None,
            "reset_reason": last_seen.get("reset_reason"),
            "boot_count": last_seen.get("boot_count"),
            "maintenance": bool(self.maintenance_mode),
            "alarm_active": alarm_active,
            "uncertain": uncertain,
            "command_status": command_status,
            "bridge_alert": bridge_alert,
            "alarm_code": None,
        }

    @staticmethod
    def _desired_target(
        override: Mapping[str, Any], schedule: Mapping[str, Any], slot: Optional[str]
    ) -> Optional[float]:
        value = override.get("target_temp")
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return float(value)
        slots = schedule.get("slots")
        if isinstance(slots, list):
            for item in slots:
                if isinstance(item, Mapping) and item.get("id") == slot:
                    temp_dc = item.get("temperature_dc")
                    if isinstance(temp_dc, (int, float)) and not isinstance(temp_dc, bool):
                        return round(float(temp_dc) / 10.0, 1)
        if slot == "fallback":
            fallback = schedule.get("fallback")
            if isinstance(fallback, Mapping):
                temp_dc = fallback.get("temperature_dc")
                if isinstance(temp_dc, (int, float)) and not isinstance(temp_dc, bool):
                    return round(float(temp_dc) / 10.0, 1)
        return None

    # Alias for tests/callers.
    def build_alert_snapshot(self, now: Any = None) -> Dict[str, Any]:
        return self.alert_snapshot(now)

    @staticmethod
    def _derived_heating_state(
        planner: Any,
        last_result: Any,
        command: Dict[str, Any],
        override: Dict[str, Any],
    ) -> Optional[str]:
        """Derive state without treating chauffage_attendu as actual heating.

        The actual stove operating state is not part of the 18-topic contract;
        an expectation alone must never be reported as real heating (otherwise
        heating_expected_off would be masked). Missing actual state => None.
        """
        planner_text = planner if isinstance(planner, str) else ""
        last_result_text = last_result if isinstance(last_result, str) else ""
        mode = override.get("mode") if isinstance(override.get("mode"), str) else None
        if planner_text == "failsafe:uncertain" or last_result_text == "uncertain":
            return "uncertain"
        if planner_text.startswith("failsafe:"):
            return "safe"
        if planner_text.startswith("suspended:"):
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
        if planner_text == "disabled":
            return "disabled"
        return None

    @property
    def active_alerts_summary(self) -> Dict[str, Any]:
        return self.alert_engine.active_summary()

    def _evaluate_alerts_sync(self, now: Any = None, reason: str = "sync") -> List[AlertEvent]:
        if not self.alerts_enabled:
            self.last_alert_events = []
            return []
        try:
            snapshot = self.alert_snapshot(now)
            events = self.alert_engine.evaluate(snapshot, now=now)
        except Exception:
            LOGGER.debug("Alert evaluation failed", exc_info=True)
            return []
        self.last_alert_events = list(events)
        for event in events:
            self.record_event(
                "alert_{event_type}".format(event_type=event.event_type),
                key=event.key,
                severity=event.severity,
                reason=reason,
            )
            LOGGER.info(
                "Alert %s %s (%s) [%s]",
                event.event_type,
                event.key,
                event.severity,
                reason,
            )
        if events:
            self._schedule_alert_state_save()
            self._schedule_repair_sync(force=True)
        if events and self.hass is not None:
            coro = self._async_process_alert_events(events)
            try:
                task = self.hass.async_create_task(coro)
                if task is not None:
                    self._pending_notification_tasks.add(task)
                    task.add_done_callback(
                        lambda t: self._pending_notification_tasks.discard(t)
                    )
            except Exception:
                LOGGER.debug("Could not schedule alert processing", exc_info=True)
        return events

    async def async_evaluate_alerts(
        self, now: Any = None, reason: str = "tick"
    ) -> List[AlertEvent]:
        if not self.alerts_enabled:
            self.last_alert_events = []
            await self.async_sync_repairs_now()
            return []
        try:
            snapshot = self.alert_snapshot(now)
            events = self.alert_engine.evaluate(snapshot, now=now)
        except Exception:
            LOGGER.debug("Alert evaluation failed", exc_info=True)
            return []
        self.last_alert_events = list(events)
        for event in events:
            self.record_event(
                "alert_{event_type}".format(event_type=event.event_type),
                key=event.key,
                severity=event.severity,
                reason=reason,
            )
            LOGGER.info(
                "Alert %s %s (%s) [%s]",
                event.event_type,
                event.key,
                event.severity,
                reason,
            )
        if events:
            self._schedule_alert_state_save()
        if events:
            await self._async_process_alert_events(events)
        await self.async_sync_repairs_now()
        return events

    @staticmethod
    def alert_notification_id(bridge_id: str, key: str) -> str:
        return "edilkamin_heat_{bridge}_{key}".format(bridge=bridge_id, key=key)

    @staticmethod
    def admin_panel_path(bridge_id: str) -> str:
        return "edilkamin-heat-admin-{bridge}".format(bridge=bridge_id.lower())

    async def _async_process_alert_events(self, events: List[AlertEvent]) -> None:
        """Journal + persistent_notification only in observe; 0 push."""
        try:
            from homeassistant.components import persistent_notification
        except Exception:  # pragma: no cover - HA always provides it
            persistent_notification = None
        for event in events:
            notification_id = self.alert_notification_id(self.bridge_id, event.key)
            if event.event_type in ("triggered", "repeated"):
                # Admin persistent notification only; parent message stays in
                # the parent panel/attributes (never mixed with technical text).
                message = event.admin_message
                link = "/{path}".format(path=self.admin_panel_path(self.bridge_id))
                message = "{message}\n\nDiagnostic : {link}".format(
                    message=message, link=link
                )
                if persistent_notification is not None:
                    try:
                        await persistent_notification.async_create(
                            self.hass,
                            message,
                            title=event.title,
                            notification_id=notification_id,
                        )
                        self._alert_notifications_created.add(notification_id)
                    except Exception:
                        LOGGER.debug(
                            "Persistent notification create failed", exc_info=True
                        )
                # Prepared push path: unreachable while observe=True (forced).
                if not bool(getattr(self.flags, "observe", True)):
                    await self._async_push_notify_prepared(event)
            elif event.event_type == "resolved":
                if persistent_notification is not None:
                    try:
                        await persistent_notification.async_dismiss(
                            self.hass, notification_id=notification_id
                        )
                    except Exception:
                        LOGGER.debug(
                            "Persistent notification dismiss failed", exc_info=True
                        )
                self._alert_notifications_created.discard(notification_id)

    async def _async_push_notify_prepared(self, event: AlertEvent) -> None:
        """Prepared push path, unreachable in observe mode (0 notify calls)."""
        if bool(getattr(self.flags, "observe", True)):
            return
        service = self._options.get("notify_service")
        if not isinstance(service, str) or not service.strip():
            return
        domain_service = service.strip()
        try:
            if "." in domain_service:
                domain, name = domain_service.split(".", 1)
            else:
                domain, name = "notify", domain_service
            services = self.hass.services
            await services.async_call(
                domain,
                name,
                {
                    "title": event.title,
                    "message": event.parent_message or event.admin_message,
                    "data": {"tag": self.alert_notification_id(self.bridge_id, event.key)},
                },
                blocking=False,
            )
        except Exception:  # pragma: no cover - prepared path only
            LOGGER.debug("Prepared notify call failed", exc_info=True)

    def acknowledge_alert(self, key: str, user_id: Optional[str] = None) -> bool:
        """Acknowledge an active alert locally (no reset, no publish)."""
        acknowledged = self.alert_engine.acknowledge(key)
        self.record_event(
            "alert_acknowledged" if acknowledged else "alert_ack_noop",
            key=key,
            user_id=user_id,
        )
        return acknowledged

    def async_register_start_listener(self) -> None:
        """Reevaluate alerts/dead-man when HA reports fully started."""
        if self._start_unsub is not None:
            return
        try:
            from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
        except Exception:  # pragma: no cover
            return

        async def _on_started(_event: Any) -> None:
            await self.async_evaluate_alerts(reason="homeassistant_started")

        @callback
        def _callback(_event: Any) -> None:
            self._start_unsub = None
            if self.hass is None:
                return
            try:
                self.hass.async_create_task(_on_started(_event))
            except Exception:
                LOGGER.debug("Could not schedule started reevaluation", exc_info=True)

        try:
            self._start_unsub = self.hass.bus.async_listen_once(
                EVENT_HOMEASSISTANT_STARTED, _callback
            )
        except Exception:  # pragma: no cover
            LOGGER.debug("Could not register HA started listener", exc_info=True)

    @callback
    def _note_bridge_transition(self) -> None:
        """Log one line on bridge loss/return; silence (debug only) in shadow."""
        online = self.bridge_online
        previous = self._last_logged_online
        if previous is None:
            self._last_logged_online = online
            return
        if previous == online:
            return
        self._last_logged_online = online
        shadow = self.authority_mode == "shadow"
        if shadow:
            LOGGER.debug(
                "Bridge %s %s (authority shadow, info log silenced)",
                self.bridge_id,
                "online" if online else "offline",
            )
        elif online:
            LOGGER.info("Bridge %s back online", self.bridge_id)
        else:
            LOGGER.warning("Bridge %s lost (offline or stale heartbeat)", self.bridge_id)
        self.record_event("bridge_back" if online else "bridge_lost", online=online)

    def record_event(self, event: str, **details: Any) -> None:
        """Append a bounded journal event (no payloads, no secrets)."""
        entry: Dict[str, Any] = {
            "ts": _to_epoch_seconds(self._clock()),
            "event": event,
        }
        entry.update(details)
        try:
            self.journal.append(entry)
        except Exception:  # pragma: no cover
            LOGGER.debug("Journal append failed", exc_info=True)

    # ------------------------------------------------------------------
    # Derived state
    # ------------------------------------------------------------------
    def _now_datetime(self, now: Any = None) -> Optional[datetime]:
        value = now if now is not None else self._clock()
        if isinstance(value, datetime):
            if value.tzinfo is None:
                return None
            return value
        try:
            return datetime.fromtimestamp(float(value), tz=timezone.utc)
        except (TypeError, ValueError, OverflowError, OSError):
            return None

    @property
    def authority_mode(self) -> Optional[str]:
        value = self.store.json_value("authority/state")
        if value and isinstance(value.get("mode"), str):
            return value["mode"].strip().lower() or None
        return None

    @property
    def availability(self) -> Optional[str]:
        token = self.store.token_value("bridge/availability")
        if token in ("ONLINE", "OFFLINE"):
            return token
        return None

    @property
    def heartbeat_at(self) -> Optional[str]:
        value = self.store.json_value("bridge/last_seen")
        if value and isinstance(value.get("at"), str) and value["at"].strip():
            return value["at"].strip()
        return None

    def freshness(self, now: Any = None) -> Dict[str, Any]:
        """Fraîcheur via protocol.compute_freshness with injected clock."""
        availability = self.availability
        online_flag = None if availability is None else availability == "ONLINE"
        return compute_freshness(
            self.heartbeat_at,
            self._now_datetime(now),
            timeout_s=self.heartbeat_timeout_s,
            online=online_flag,
        )

    @property
    def bridge_online(self) -> bool:
        fresh = self.freshness()
        availability = self.availability
        if availability == "OFFLINE":
            return False
        if availability == "ONLINE":
            # Heartbeat may lack a timestamp when the bridge time is invalid;
            # rely on LWT availability in that case.
            if self.heartbeat_at is None:
                return True
            return bool(fresh["fresh"])
        return bool(fresh["fresh"])

    @property
    def stove_reachable(self) -> Optional[bool]:
        token = self.store.token_value("stove_reachable/state")
        if token == "ON":
            return True
        if token == "OFF":
            return False
        return None

    @property
    def is_shadow(self) -> bool:
        return self.authority_mode == "shadow"

    def _build_snapshot(self) -> Dict[str, Any]:
        freshness = self.freshness()
        divergence = self.schedule_divergence_info()
        return {
            "bridge_id": self.bridge_id,
            "flags": self.flags.to_dict(),
            "states": self.store.snapshot(),
            "freshness": freshness,
            "authority_mode": self.authority_mode,
            "availability": self.availability,
            "bridge_online": self.bridge_online,
            "stove_reachable": self.stove_reachable,
            "pending": len(self.store) == 0,
            "alerts": self.alert_engine.active_summary(),
            "schedule_draft": divergence.get("draft"),
            "schedule_draft_hash": divergence.get("draft_hash"),
            "schedule_draft_source_hash": self._schedule_draft_source_hash,
            "schedule_draft_updated_at": self._schedule_draft_updated_at,
            "schedule_draft_diverges": bool(divergence.get("diverges")),
            "schedule_draft_persisted": self.schedule_draft_persisted,
            "schedule_esp_hash": divergence.get("esp_hash"),
            "auto_ignite_firmware_state": self.auto_ignite_firmware_state,
            "auto_ignite_kill_switch": self.auto_ignite_kill_switch,
            "ignition_count_today": self.ignition_count_today,
        }

    async def _async_update_data(self) -> Dict[str, Any]:
        """Periodic refresh of freshness; push updates come from MQTT messages."""
        try:
            snapshot = self._build_snapshot()
        except Exception as err:
            raise UpdateFailed("Unable to build snapshot: {err}".format(err=err)) from err
        if self._stopped:
            return snapshot
        # Periodic supervision tick: alerts only (no network request).
        await self.async_evaluate_alerts(reason="tick")
        snapshot = self._build_snapshot()
        if not self.store.states:
            # Bridge offline/never seen: keep entry usable in pending mode.
            return snapshot
        self._note_bridge_transition()
        freshness = snapshot["freshness"]
        if not freshness["fresh"] and not snapshot["bridge_online"]:
            raise UpdateFailedUnreachable(
                "Bridge {bridge} unreachable (stale heartbeat)".format(
                    bridge=self.bridge_id
                )
            )
        return snapshot


__all__ = ["EdilkaminCoordinator", "RawStateStore"]
