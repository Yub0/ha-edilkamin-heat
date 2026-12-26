"""Single command gateway for Edilkamin Heat (M0-M4, pure Python).

The gateway is the unique write path of the integration. It has no Home
Assistant import and stays Python 3.9 compatible. A publisher callable is
injected and is only ever called after every guard passes:

* ``async_send(suffix, payload)`` preserves the M0/M1-M2 low-level contract
  (raw suffix + payload, observe/shadow/authority/payload guards, no retry).
* ``async_execute(action, role=..., confirmed=..., params=..., snapshot=...)``
  implements the M3 state machine: server-side role checks, flags/gates,
  payload validation, extension contract locks, authority transition guard,
  concurrency guard, two-step confirmation, bridge/freshness/stove safety
  states and a bounded confirmation wait correlated by id/fresh ``at``.

A timeout locks the gateway in an uncertain state (``uncertain_locked=True``)
and never triggers a retry or a second call to the publisher. Journal entries
and recent command records are bounded and never contain raw payloads or
secrets.
"""
from __future__ import annotations

import asyncio
import inspect
import json
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Deque, Dict, Mapping, Optional

from .commands import (
    ADMIN_ACTIONS,
    ALL_ACTIONS,
    MAX_EPOCH,
    MIN_EPOCH,
    PARENT_ACTIONS,
    ROLE_ADMIN,
    ROLE_ANONYMOUS,
    ROLE_PARENT,
    ROLE_SYSTEM,
    ROLES,
    build_authority_payload,
    build_override_payload,
    build_time_payload,
    confirmation_outcome,
    make_command_id,
    requires_confirmation,
    snapshot_alarm,
    snapshot_uncertain,
    validate_setpoint_c,
)
from .flags import CapabilityFlags, default_flags, from_options
from .gates import GateStatus, locked_gates
from .protocol import COMMAND_SUFFIXES, DEFAULT_BRIDGE_ID, is_payload_within_limit, topic
from .schedule import (
    build_schedule_payload,
    from_mapping as schedule_from_mapping,
    parse_schedule,
    schedule_hash_hex,
    schedule_publish_outcome,
    validate_publication as validate_schedule_publication,
)

JOURNAL_MAX_EVENTS = 200
RECENT_COMMANDS_MAX = 50
MAX_CONFIRMATION_ITERATIONS = 10000

_OVERRIDE_NO_PARAM_ACTIONS = frozenset(
    {
        "stop",
        "boost",
        "cancel_boost",
        "resume",
        "turn_on",
        "return_to_program",
        "enable_program",
        "disable_program",
    }
)
_NO_PARAM_ACTIONS = _OVERRIDE_NO_PARAM_ACTIONS
_TIME_VALID_REQUIRED_ACTIONS = frozenset(
    {
        "boost",
        "turn_on",
        "resume",
        "adjust",
        "set_profile",
        "set_manual",
        "return_to_program",
        "enable_program",
        "disable_program",
        "set_auto_ignite",
    }
)
_SCHEDULE_VALID_REQUIRED_ACTIONS = frozenset(
    {"boost", "turn_on", "adjust", "set_profile", "set_manual", "set_auto_ignite"}
)


@dataclass
class GatewayResult:
    """Outcome of a gateway attempt (typed refusal or single publication)."""

    ok: bool
    reason: str
    topic: Optional[str] = None
    payload: Optional[str] = None
    published: bool = False
    id: Optional[str] = None
    action: Optional[str] = None
    status: Optional[str] = None
    confirmed: bool = False
    uncertain: bool = False
    firmware_status: Optional[str] = None
    role: Optional[str] = None
    schedule_hash: Optional[str] = None


def _to_epoch_seconds(value: Any) -> float:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.timestamp()
    return float(value)


class CommandGateway:
    """Unique publication path for the four command topics.

    ``publisher`` is injected and only ever invoked after ALL guards pass:
    known action/command suffix, roles/flags/gates, authority mode ``esp``
    (except the explicitly gated ``set_authority`` transition), payload does
    not request ``auto_ignite: true``, non-empty payload within byte cap.
    The call receives explicit ``qos=0, retain=False`` (non-retained command).
    No retry is performed on failure or uncertain timeout.
    """

    def __init__(
        self,
        flags: Any = None,
        authority_mode: Any = "shadow",
        publisher: Optional[Callable[..., Any]] = None,
        bridge_id: str = DEFAULT_BRIDGE_ID,
        journal: Optional[Any] = None,
        gates: Optional[GateStatus] = None,
        state_provider: Optional[Callable[[], Any]] = None,
        clock: Optional[Callable[[], Any]] = None,
        confirmation_timeout_s: float = 30.0,
        schedule_confirmation_timeout_s: float = 45.0,
        poll_interval_s: float = 0.25,
        sleep: Optional[Callable[[float], Any]] = None,
        state_listener: Optional[Callable[[Dict[str, Any]], Any]] = None,
    ) -> None:
        self._gates_explicit = gates is not None
        self.gates: GateStatus = gates if gates is not None else locked_gates()
        if flags is None:
            self.flags = default_flags()
        elif isinstance(flags, CapabilityFlags):
            self.flags = flags
        elif isinstance(flags, Mapping):
            self.flags = from_options(flags, gates=self.gates)
        else:
            self.flags = default_flags()
        self._authority_mode = authority_mode
        self.publisher = publisher
        self.bridge_id = bridge_id
        if journal is None:
            self.journal: Any = deque(maxlen=JOURNAL_MAX_EVENTS)
        else:
            self.journal = journal
        self.state_provider = state_provider
        self._clock = clock or time.time
        self._sleep = sleep or asyncio.sleep
        try:
            self.confirmation_timeout_s = max(0.0, float(confirmation_timeout_s))
        except (TypeError, ValueError):
            self.confirmation_timeout_s = 30.0
        try:
            self.schedule_confirmation_timeout_s = max(
                0.0, float(schedule_confirmation_timeout_s)
            )
        except (TypeError, ValueError):
            self.schedule_confirmation_timeout_s = 45.0
        try:
            self.poll_interval_s = max(0.0, float(poll_interval_s))
        except (TypeError, ValueError):
            self.poll_interval_s = 0.25
        self.publishes = 0
        self.refused = 0
        self.timeouts = 0
        self.uncertain_locked = False
        self.state_listener = state_listener if callable(state_listener) else None
        self._in_flight = False
        self._command_seq = 0
        self.recent_commands: Deque[Dict[str, Any]] = deque(
            maxlen=RECENT_COMMANDS_MAX
        )
        self.last_command: Optional[Dict[str, Any]] = None

    def _set_uncertain_locked(self, value: bool) -> None:
        """Update the uncertain lock and notify the optional listener on change."""
        new_value = value is True
        if new_value == self.uncertain_locked:
            return
        self.uncertain_locked = new_value
        listener = self.state_listener
        if callable(listener):
            try:
                listener(self.export_state())
            except Exception:  # pragma: no cover - defensive against listeners
                pass

    def export_state(self) -> Dict[str, Any]:
        """Export the minimal, secret-free persistence state (no payload)."""
        state: Dict[str, Any] = {"uncertain_locked": self.uncertain_locked is True}
        last = self.last_command
        if isinstance(last, Mapping):
            safe: Dict[str, Any] = {}
            for key in ("id", "action", "role", "status", "reason", "ts", "uncertain"):
                if key in last and last[key] is not None:
                    safe[key] = last[key]
            if safe:
                state["last_command"] = safe
        return state

    def restore_state(self, data: Any) -> bool:
        """Restore only the uncertain lock strictly (``is True``), never replay.

        Any other field is ignored: no pending command is restored or
        re-published, and the publisher is never called here.
        """
        locked = False
        if isinstance(data, Mapping):
            locked = data.get("uncertain_locked") is True
        self._set_uncertain_locked(locked)
        return bool(self.uncertain_locked)

    @property
    def authority_mode(self) -> str:
        """Normalized authority mode string (``ha``/``shadow``/``esp``/...)."""
        mode: Any = self._authority_mode
        if isinstance(mode, Mapping):
            mode = mode.get("mode")
        elif not isinstance(mode, str) and hasattr(mode, "mode"):
            mode = getattr(mode, "mode")
        if mode is None:
            return ""
        return str(mode).strip().lower()

    @property
    def in_flight(self) -> bool:
        """True while a command publication/confirmation is in progress."""
        return bool(self._in_flight)

    def _now_epoch(self) -> float:
        value = self._clock()
        try:
            return _to_epoch_seconds(value)
        except (TypeError, ValueError, OverflowError, OSError):
            return time.time()

    def _append_journal(self, entry: Dict[str, Any]) -> None:
        try:
            self.journal.append(entry)
        except Exception:  # pragma: no cover - defensive against weird journals
            pass

    def _record_refusal(self, suffix: Any, reason: str) -> None:
        self.refused += 1
        entry = {
            "ts": time.time(),
            "event": "gateway_refused",
            "suffix": suffix if isinstance(suffix, str) else None,
            "reason": reason,
        }
        self._append_journal(entry)

    def _refuse(self, suffix: Any, reason: str) -> GatewayResult:
        self._record_refusal(suffix, reason)
        return GatewayResult(ok=False, reason=reason, published=False)

    @staticmethod
    def _requests_auto_ignite(payload: str) -> bool:
        import json
        import re

        try:
            parsed = json.loads(payload)
        except (ValueError, TypeError, RecursionError):
            parsed = None
        if isinstance(parsed, dict) and parsed.get("auto_ignite") is True:
            return True
        # Tolerant belt-and-suspenders detection even for non-canonical JSON.
        return bool(re.search(r'"auto_ignite"\s*:\s*true\b', payload))

    async def async_send(self, suffix: Any, payload: Any) -> GatewayResult:
        """Attempt to publish a single command; never retries."""
        if not isinstance(suffix, str) or suffix not in COMMAND_SUFFIXES:
            return self._refuse(suffix, "unknown_command")

        if bool(getattr(self.flags, "observe", True)):
            return self._refuse(suffix, "observe_read_only")

        mode = self.authority_mode
        if mode == "shadow":
            return self._refuse(suffix, "shadow_read_only")
        if mode == "ha":
            return self._refuse(suffix, "authority_ha")
        if mode != "esp":
            return self._refuse(suffix, "authority_not_esp")

        # Forged/in-memory flags must never open auto_ignite (INV-3).
        if bool(getattr(self.flags, "auto_ignite", False)):
            return self._refuse(suffix, "auto_ignite_locked")

        # Defense in depth (F-13): when gates are explicitly wired (production
        # always passes locked_gates()), the legacy low-level helper must not
        # bypass locked/M3/M4 gates. M5 is never routed through async_send.
        if self._gates_explicit and not self._gates_m5_ready():
            return self._refuse(suffix, "capability_locked_until_gates")

        if payload is None:
            return self._refuse(suffix, "empty_payload")
        if isinstance(payload, bytes):
            try:
                text_payload = payload.decode("utf-8")
            except (UnicodeDecodeError, ValueError):
                return self._refuse(suffix, "invalid_payload")
        elif isinstance(payload, str):
            text_payload = payload
        else:
            return self._refuse(suffix, "invalid_payload")

        if self._requests_auto_ignite(text_payload):
            return self._refuse(suffix, "auto_ignite_locked")

        # M5 is never routed through this legacy low-level M0 helper: refuse any
        # non-strict-false auto_ignite field (including falsey non-booleans)
        # and any explicit set_auto_ignite action payload.
        try:
            parsed_auto = json.loads(text_payload)
        except (ValueError, TypeError, RecursionError):
            parsed_auto = None
        if isinstance(parsed_auto, dict):
            if parsed_auto.get("action") == "set_auto_ignite":
                return self._refuse(suffix, "auto_ignite_locked")
            if "auto_ignite" in parsed_auto and parsed_auto.get("auto_ignite") is not False:
                return self._refuse(suffix, "auto_ignite_locked")

        if not text_payload.strip():
            return self._refuse(suffix, "empty_payload")

        if not is_payload_within_limit(suffix, text_payload):
            return self._refuse(suffix, "payload_too_large")

        target = topic(self.bridge_id, suffix)
        if self.publisher is None:
            return self._refuse(suffix, "publisher_unavailable")

        try:
            result = self.publisher(target, text_payload, qos=0, retain=False)
            if inspect.isawaitable(result):
                await result
        except Exception:
            # No retry, ever. A failed call is a refusal, never a replay.
            return self._refuse(suffix, "publish_failed")

        self.publishes += 1
        return GatewayResult(
            ok=True,
            reason="published",
            topic=target,
            payload=text_payload,
            published=True,
        )

    # ------------------------------------------------------------------
    # M3 command state machine
    # ------------------------------------------------------------------
    def _sanitize_label(self, value: Any, max_len: int = 64) -> Optional[str]:
        if isinstance(value, str) and len(value) <= max_len:
            return value
        return None

    def _append_recent(self, record: Dict[str, Any]) -> None:
        self.recent_commands.append(record)
        self.last_command = record

    def _refuse_command(
        self,
        action: Any,
        role: Any,
        reason: str,
        command_id: str,
        record: Optional[Dict[str, Any]] = None,
    ) -> GatewayResult:
        self.refused += 1
        action_label = self._sanitize_label(action, 64)
        role_label = self._sanitize_label(role, 16)
        now = self._now_epoch()
        if record is not None:
            record["status"] = "refused"
            record["reason"] = reason
            record["confirmed"] = False
            record["uncertain"] = False
        self._append_journal(
            {
                "ts": now,
                "event": "command_refused",
                "id": command_id,
                "action": action_label,
                "role": role_label,
                "reason": reason,
            }
        )
        return GatewayResult(
            ok=False,
            reason=reason,
            published=False,
            id=command_id,
            action=action_label,
            status="refused",
            confirmed=False,
            uncertain=False,
            role=role_label,
        )

    def _gates_ready(self) -> bool:
        method = getattr(self.gates, "m3_actions_ready", None)
        if not callable(method):
            return False
        try:
            return method() is True
        except Exception:  # pragma: no cover - defensive
            return False

    def _gates_m4_ready(self) -> bool:
        method = getattr(self.gates, "m4_planning_ready", None)
        if not callable(method):
            return False
        try:
            return method() is True
        except Exception:  # pragma: no cover - defensive
            return False

    def _gates_m5_ready(self) -> bool:
        """True only with the test-only M5 gates (never in live runs)."""
        method = getattr(self.gates, "auto_ignite_gates_ready", None)
        if not callable(method):
            return False
        try:
            return method() is True
        except Exception:  # pragma: no cover - defensive
            return False

    def _m5_gate_lock_reason(self) -> str:
        if self._gates_m5_ready():
            return ""
        if (
            self._gates_ready()
            and self._gate_flag("g_s3a")
            and self._gate_flag("g_s3")
        ):
            return "u1_unresolved"
        if self._gates_ready() and (
            self._gate_flag("g_s3a") or self._gate_flag("g_s3")
        ):
            return "capability_locked_until_m5"
        # Default/live and M3/M4-only gates preserve the historical token.
        return "auto_ignite_locked"

    def _auto_ignite_kill_switch(self, snapshot: Any = None) -> bool:
        if getattr(self.flags, "auto_ignite_kill_switch", False) is True:
            return True
        if isinstance(snapshot, Mapping) and snapshot.get(
            "auto_ignite_kill_switch"
        ) is True:
            return True
        return False

    def _gate_flag(self, name: str) -> bool:
        return getattr(self.gates, name, False) is True

    async def _resolve_snapshot(
        self, snapshot: Any
    ) -> Mapping[str, Any]:
        if snapshot is not None:
            return snapshot if isinstance(snapshot, Mapping) else {}
        provider = self.state_provider
        if provider is None:
            return {}
        try:
            value = provider()
            if inspect.isawaitable(value):
                value = await value
        except Exception:
            return {}
        return value if isinstance(value, Mapping) else {}

    async def _read_state_snapshot(
        self, fallback: Mapping[str, Any]
    ) -> Mapping[str, Any]:
        provider = self.state_provider
        if provider is not None:
            try:
                value = provider()
                if inspect.isawaitable(value):
                    value = await value
            except Exception:
                return {}
            return value if isinstance(value, Mapping) else {}
        return fallback if isinstance(fallback, Mapping) else {}

    async def _pause(self) -> None:
        try:
            result = self._sleep(self.poll_interval_s)
            if inspect.isawaitable(result):
                await result
        except Exception:  # pragma: no cover - defensive against fake sleeps
            pass

    def _validate_params(
        self, action: str, params: Mapping[str, Any]
    ) -> tuple:
        """Return ``(error_token, normalized)`` for action parameters."""
        keys = set(params.keys())
        if action in _NO_PARAM_ACTIONS:
            if keys:
                return "invalid_params", None
            return None, {}
        if action == "set_auto_ignite":
            if keys - {"auto_ignite", "enabled", "value"}:
                return "invalid_params", None
            present = [
                params[key]
                for key in ("auto_ignite", "enabled", "value")
                if key in params
            ]
            if len(present) != 1 or not isinstance(present[0], bool):
                return "invalid_params", None
            return None, {"auto_ignite": present[0]}
        if action in ("adjust", "set_manual"):
            if keys - {"value", "temperature"}:
                return "invalid_params", None
            raw = params.get("value") if "value" in params else params.get("temperature")
            value_dc = validate_setpoint_c(raw)
            if value_dc is None:
                return "invalid_params", None
            return None, {"value_dc": value_dc}
        if action == "set_profile":
            if keys - {"profile"}:
                return "invalid_params", None
            profile = params.get("profile")
            if not isinstance(profile, str) or profile not in ("confort", "eco"):
                return "invalid_params", None
            return None, {"profile": profile}
        if action == "safe":
            if keys - {"enabled", "value"}:
                return "invalid_params", None
            raw = params.get("enabled") if "enabled" in params else params.get("value")
            if not isinstance(raw, bool):
                return "invalid_params", None
            return None, {"enabled": raw}
        if action == "reset_alarm":
            if keys - {"cause"}:
                return "invalid_params", None
            cause = params.get("cause")
            if not isinstance(cause, str) or not cause.strip():
                return "invalid_params", None
            return None, {"cause_present": True}
        if action == "sync_time":
            if keys - {"epoch"}:
                return "invalid_params", None
            epoch = params.get("epoch")
            if isinstance(epoch, bool) or not isinstance(epoch, int):
                return "invalid_params", None
            if epoch < MIN_EPOCH or epoch > MAX_EPOCH:
                return "invalid_params", None
            return None, {"epoch": epoch}
        if action == "set_authority":
            if keys - {"mode", "authority_mode", "auto_ignite"}:
                return "invalid_params", None
            if "auto_ignite" in params:
                auto_value = params.get("auto_ignite")
                if auto_value is False:
                    pass
                elif auto_value is True or bool(auto_value):
                    return "auto_ignite_locked", None
                else:
                    # Strict boolean required even for falsey non-booleans
                    # (0, "", None, [], ...): never silently coerced to false.
                    return "invalid_params", None
            mode = params.get("mode")
            if mode is None:
                mode = params.get("authority_mode")
            if not isinstance(mode, str):
                return "invalid_params", None
            if mode == "ha":
                return "authority_ha", None
            if mode not in ("esp", "shadow"):
                return "invalid_params", None
            return None, {"mode": mode}
        if action == "publish_schedule":
            if keys != {"schedule"}:
                return "invalid_params", None
            raw_schedule = params.get("schedule")
            if isinstance(raw_schedule, Mapping):
                schedule, token = schedule_from_mapping(raw_schedule)
            elif isinstance(raw_schedule, (str, bytes, bytearray)):
                schedule, token = parse_schedule(raw_schedule)
            else:
                return "invalid_schedule:invalid_type", None
            if schedule is None:
                return "invalid_schedule:{token}".format(
                    token=token or "invalid_type"
                ), None
            publish_error = validate_schedule_publication(schedule)
            if publish_error is not None:
                return "invalid_schedule:{token}".format(token=publish_error), None
            try:
                canonical = build_schedule_payload(schedule)
            except ValueError as err:
                token = str(err) or "invalid_type"
                return "invalid_schedule:{token}".format(token=token), None
            digest = schedule_hash_hex(schedule)
            if not digest:
                return "invalid_schedule:invalid_schedule", None
            return None, {
                "schedule": schedule,
                "canonical": canonical,
                "hash": digest,
            }
        return "invalid_params", None

    def _snapshot_authority_mode(self, snapshot: Mapping[str, Any]) -> str:
        mode = self.authority_mode
        if mode:
            return mode
        raw = snapshot.get("authority_mode")
        if isinstance(raw, str):
            return raw.strip().lower()
        if isinstance(raw, Mapping) and isinstance(raw.get("mode"), str):
            return raw["mode"].strip().lower()
        return ""

    @staticmethod
    def _planner_state(snapshot: Mapping[str, Any]) -> str:
        planner = snapshot.get("planner_state")
        if isinstance(planner, str):
            return planner.strip().lower()
        return ""

    def _refuse_auto_ignite_noop(
        self,
        command_id: str,
        action: str,
        role: str,
        record: Dict[str, Any],
    ) -> GatewayResult:
        """Explicit refusal for ``set_auto_ignite(false)`` without kill-switch.

        Never calls the publisher and never mutates firmware state; never
        reports an ambiguous success while the firmware may still be true.
        """
        return self._refuse_command(
            action,
            role,
            "noop_local_firmware_unchanged",
            command_id,
            record=record,
        )

    async def async_execute(
        self,
        action: Any,
        *,
        role: Any = ROLE_PARENT,
        confirmed: Any = False,
        params: Any = None,
        snapshot: Any = None,
    ) -> GatewayResult:
        """Execute one M3 command through the full guard chain (0 or 1 publish)."""
        now = self._now_epoch()
        self._command_seq = (self._command_seq % 999) + 1
        try:
            command_id = make_command_id(now, self._command_seq)
        except ValueError:  # pragma: no cover - defensive clock fallback
            now = time.time()
            command_id = make_command_id(now, self._command_seq)
        created_epoch = now

        action_label = self._sanitize_label(action, 64)
        role_label = self._sanitize_label(role, 16)
        record: Dict[str, Any] = {
            "id": command_id,
            "action": action_label,
            "role": role_label,
            "status": "pending",
            "reason": None,
            "created_epoch": created_epoch,
            "sent_epoch": None,
            "confirmed": False,
            "uncertain": False,
            "topic": None,
            "payload_bytes": None,
            "hash": None,
        }
        self._append_recent(record)

        def refuse(reason: str) -> GatewayResult:
            return self._refuse_command(
                action, role, reason, command_id, record=record
            )

        # -------- 1. basic validation and server-side role guard --------
        if not isinstance(action, str) or action not in ALL_ACTIONS:
            return refuse("unknown_action")
        if not isinstance(role, str) or role not in ROLES:
            return refuse("role_forbidden")
        if params is None:
            params = {}
        if not isinstance(params, Mapping):
            return refuse("invalid_params")

        if role == ROLE_ANONYMOUS:
            return refuse("role_forbidden")
        if role == ROLE_SYSTEM and action != "stop":
            return refuse("role_forbidden")
        if action in ADMIN_ACTIONS and role != ROLE_ADMIN:
            return refuse("role_forbidden")
        if action in PARENT_ACTIONS:
            if action == "stop":
                if role not in (ROLE_ADMIN, ROLE_PARENT, ROLE_SYSTEM):
                    return refuse("role_forbidden")
            elif role not in (ROLE_ADMIN, ROLE_PARENT):
                return refuse("role_forbidden")

        # -------- 2. always-locked actions and explicit confirmation --------
        if action == "set_auto_ignite":
            if getattr(self.flags, "auto_ignite_kill_switch", False) is True and isinstance(
                params, Mapping
            ) and any(
                params.get(key) is True
                for key in ("auto_ignite", "enabled", "value")
            ):
                return refuse("auto_ignite_kill_switch_active")
            if not self._gates_m5_ready():
                return refuse(self._m5_gate_lock_reason() or "auto_ignite_locked")
        if action == "publish_schedule" and confirmed is not True:
            return refuse("confirm_required")

        # -------- 3. flags and gates --------
        if bool(getattr(self.flags, "observe", True)):
            return refuse("observe_read_only")
        # Forged auto_ignite flags are refused unless the test-only M5 gates
        # are ready (live gates are always locked, so this is always refused).
        if bool(getattr(self.flags, "auto_ignite", False)) and not self._gates_m5_ready():
            return refuse("auto_ignite_locked")
        if not self._gates_ready():
            return refuse("capability_locked_until_gates")
        if action != "stop" and action in PARENT_ACTIONS:
            if not bool(getattr(self.flags, "parent_actions", False)):
                return refuse("capability_disabled:parent_actions")
        if action in ADMIN_ACTIONS:
            if action == "publish_schedule":
                if not self._gates_m4_ready():
                    return refuse("capability_locked_until_m4:admin_planning")
                if not bool(getattr(self.flags, "admin_planning", False)):
                    return refuse("capability_disabled:admin_planning")
            elif action == "set_auto_ignite":
                # Dedicated auto_ignite flag / kill-switch checked with snapshot.
                pass
            elif not bool(getattr(self.flags, "safe_reset_admin", False)):
                return refuse("capability_disabled:safe_reset_admin")

        # -------- 4. action parameters --------
        param_error, normalized = self._validate_params(action, params)
        if param_error is not None:
            return refuse(param_error)
        normalized = normalized or {}

        # -------- 5. resolve snapshot (extension gates checked later) --------
        snap = await self._resolve_snapshot(snapshot)

        # -------- 5b. M5 auto_ignite dedicated flag / kill-switch --------
        auto_ignite_requested: Optional[bool] = None
        if action == "set_auto_ignite":
            auto_ignite_requested = normalized.get("auto_ignite") is True
            kill_switch = self._auto_ignite_kill_switch(snap)
            if auto_ignite_requested is False and not kill_switch:
                return self._refuse_auto_ignite_noop(
                    command_id, action, role, record
                )
            if auto_ignite_requested is True:
                if kill_switch:
                    return refuse("auto_ignite_kill_switch_active")
                if not bool(getattr(self.flags, "auto_ignite", False)):
                    return refuse("capability_disabled:auto_ignite")
                if (
                    snap.get("diag_fresh") is not True
                    or snap.get("diag_provenance") != "ok"
                ):
                    return refuse("firmware_diag_unverified")
                if snap.get("u1_resolved") is not True:
                    return refuse("u1_unresolved")
                if snap.get("auto_ignite_capability") is not True:
                    return refuse("firmware_capability_missing")

        # -------- 6. authority guards --------
        if action != "set_authority":
            mode = self._snapshot_authority_mode(snap)
            if mode == "shadow":
                return refuse("shadow_read_only")
            if mode == "ha":
                return refuse("authority_ha")
            if mode != "esp":
                return refuse("authority_not_esp")

        # -------- 7. auto_ignite is forced false by builders --------
        # Builders never accept auto_ignite=true; the payload is never forged.

        # -------- 8. concurrency / in-flight guards --------
        if self._in_flight or snap.get("command_in_flight") is True:
            return refuse("command_in_flight")
        if action in ("publish_schedule", "set_auto_ignite") and snap.get(
            "command_in_flight"
        ) is not False:
            # Fail-closed for M4/M5: an absent in-flight flag is not a green light.
            return refuse("command_in_flight")
        planner = self._planner_state(snap)
        if planner.startswith("applying:") and action != "stop":
            return refuse("planner_busy")

        # -------- 9. two-step confirmation and uncertain lock --------
        effective_snap: Dict[str, Any] = dict(snap)
        if self.uncertain_locked:
            effective_snap["uncertain"] = True
        needed_confirmation = requires_confirmation(action, effective_snap)
        # INV-6 stop barrier: a system/automation stop is always the safe
        # direction. The firmware confirm token only exists for admin/parent;
        # ROLE_SYSTEM + stop in uncertain is therefore allowed without token.
        if (
            action == "stop"
            and role == ROLE_SYSTEM
            and snapshot_uncertain(effective_snap)
        ):
            needed_confirmation = False
        explicit_confirmation = confirmed is True
        if needed_confirmation and not explicit_confirmation:
            return refuse("confirm_required")
        confirm_token: Optional[str] = None
        if needed_confirmation and explicit_confirmation:
            if role == ROLE_ADMIN:
                confirm_token = ROLE_ADMIN
            elif role == ROLE_PARENT:
                confirm_token = ROLE_PARENT
            else:
                # Only admin/parent tokens exist in the firmware contract.
                return refuse("role_forbidden")

        if self.uncertain_locked and action != "stop":
            admin_resume = (
                role == ROLE_ADMIN
                and action == "resume"
                and explicit_confirmation
            )
            if not admin_resume:
                return refuse("command_uncertain_locked")

        # -------- 10. bridge / freshness / stove / safety states --------
        if snap.get("bridge_online") is not True:
            return refuse("bridge_offline")

        if action != "stop":
            if action in ("publish_schedule", "set_auto_ignite"):
                # Fail-closed for M4/M5: freshness must be proven true.
                if snap.get("fresh") is not True:
                    return refuse("stale_state")
            elif snap.get("fresh") is False:
                return refuse("stale_state")
            if snap.get("stove_reachable") is not True:
                return refuse("stove_unreachable")

            override_state = snap.get("override_state")
            if not isinstance(override_state, Mapping):
                override_state = snap.get("override")
            override_map = override_state if isinstance(override_state, Mapping) else {}
            override_mode = snap.get("override_mode")
            if not isinstance(override_mode, str):
                override_mode = override_map.get("mode")
            if isinstance(override_mode, str):
                override_mode = override_mode.strip().lower()
            else:
                override_mode = ""

            uncertain_state = snapshot_uncertain(snap)
            alarm_state = snapshot_alarm(snap)
            safe_state = (
                snap.get("safe_active") is True
                or override_mode == "safe"
                or planner == "manual_override:safe"
                or (
                    planner.startswith("failsafe:")
                    and planner not in ("failsafe:uncertain", "failsafe:alarm")
                )
            )

            if action == "publish_schedule":
                if snap.get("maintenance") is True or snap.get("maintenance_active") is True:
                    return refuse("maintenance_active")
                if "maintenance" not in snap and "maintenance_active" not in snap:
                    # Fail-closed for M4: maintenance must be explicitly false.
                    return refuse("maintenance_active")
            if action == "set_auto_ignite":
                if snap.get("maintenance") is True or snap.get("maintenance_active") is True:
                    return refuse("maintenance_active")

            if safe_state and action != "safe":
                return refuse("safe_active")

            if alarm_state and action not in ("safe", "reset_alarm"):
                return refuse("alarm_active")

            if uncertain_state:
                if role == ROLE_ADMIN:
                    if action not in ("resume", "safe", "reset_alarm"):
                        return refuse("uncertain")
                else:
                    # Parent/system/anonymous: only stop is allowed in uncertain
                    # and stop was handled above without state guards.
                    return refuse("uncertain")

            if planner.startswith("suspended:"):
                if action not in ("safe", "reset_alarm"):
                    return refuse("suspended")

            if planner.startswith("failsafe:"):
                if action != "safe":
                    return refuse("safe_active")

            if action in _TIME_VALID_REQUIRED_ACTIONS:
                if snap.get("time_valid") != "ON":
                    return refuse("time_invalid")
            if action in _SCHEDULE_VALID_REQUIRED_ACTIONS:
                if snap.get("schedule_valid") is not True:
                    return refuse("schedule_invalid")

        # -------- Extension firmware contract locks (never live) --------
        if action == "set_manual" and not self._gate_flag("manual_contract_validated"):
            return refuse("manual_contract_unavailable")
        if action in ("enable_program", "disable_program") and not self._gate_flag(
            "program_toggle_contract_validated"
        ):
            return refuse("program_toggle_contract_unavailable")
        if action == "reset_alarm" and not self._gate_flag(
            "reset_alarm_contract_validated"
        ):
            return refuse("reset_alarm_contract_unavailable")

        # -------- Build canonical payload --------
        suffix = "override/set"
        target_mode: Optional[str] = None
        schedule_hash: Optional[str] = None
        auto_ignite_value: Optional[bool] = None
        try:
            if action == "publish_schedule":
                payload = normalized["canonical"]
                schedule_hash = normalized["hash"]
                suffix = "schedule/set"
            elif action == "set_auto_ignite":
                auto_ignite_value = normalized.get("auto_ignite") is True
                target_mode = "esp"
                payload = build_authority_payload(
                    "esp",
                    command_id,
                    auto_ignite=auto_ignite_value,
                    allow_auto_ignite=bool(
                        auto_ignite_value is True and self._gates_m5_ready()
                    ),
                )
                suffix = "authority/set"
            elif action == "set_authority":
                target_mode = normalized["mode"]
                payload = build_authority_payload(
                    target_mode, command_id, auto_ignite=False
                )
                suffix = "authority/set"
            elif action == "sync_time":
                payload = build_time_payload(normalized["epoch"], admin=True)
                suffix = "time/set"
            else:
                override_action = action
                override_value_dc: Optional[int] = None
                override_value_bool: Optional[bool] = None
                if action == "stop":
                    override_action = "stop"
                elif action == "boost":
                    override_action = (
                        "boost_confirm" if needed_confirmation else "boost"
                    )
                elif action == "cancel_boost":
                    override_action = "cancel_boost"
                elif action in ("resume", "return_to_program"):
                    override_action = "auto"
                elif action == "turn_on":
                    override_action = "on"
                elif action == "adjust":
                    override_action = "adjust_set"
                    override_value_dc = normalized["value_dc"]
                elif action == "set_profile":
                    override_action = "profile_{profile}".format(
                        profile=normalized["profile"]
                    )
                elif action == "set_manual":
                    override_action = "manual"
                    override_value_dc = normalized["value_dc"]
                elif action == "enable_program":
                    override_action = "program_on"
                elif action == "disable_program":
                    override_action = "program_off"
                elif action == "safe":
                    override_action = "safe"
                    override_value_bool = normalized["enabled"]
                elif action == "reset_alarm":
                    override_action = "reset_alarm"
                else:  # pragma: no cover - guarded by ALL_ACTIONS
                    return refuse("unknown_action")
                payload = build_override_payload(
                    override_action,
                    command_id,
                    confirm=confirm_token,
                    value_dc=override_value_dc,
                    value_bool=override_value_bool,
                )
                suffix = "override/set"
        except ValueError as err:
            message = str(err)
            if "auto_ignite" in message:
                return refuse("auto_ignite_locked")
            if "payload_too_large" in message:
                return refuse("payload_too_large")
            if "invalid_confirm" in message:
                return refuse("role_forbidden")
            return refuse("invalid_params")

        if suffix not in COMMAND_SUFFIXES or not is_payload_within_limit(suffix, payload):
            return refuse("payload_too_large")
        allow_m5_auto_payload = bool(
            action == "set_auto_ignite"
            and auto_ignite_value is True
            and self._gates_m5_ready()
        )
        if not allow_m5_auto_payload and self._requests_auto_ignite(payload):
            return refuse("auto_ignite_locked")

        target_topic = topic(self.bridge_id, suffix)
        if self.publisher is None:
            return refuse("publisher_unavailable")

        payload_bytes = len(payload.encode("utf-8"))
        record["topic"] = target_topic
        record["payload_bytes"] = payload_bytes
        if schedule_hash is not None:
            record["hash"] = schedule_hash
        record["sent_epoch"] = created_epoch
        record["status"] = "published"

        # -------- Single publication (qos=0, retain=False, no retry) --------
        self._in_flight = True
        published_payload = payload
        try:
            publish_journal = {
                "ts": created_epoch,
                "event": "command_publish",
                "id": command_id,
                "action": action,
                "role": role,
                "topic": target_topic,
                "payload_bytes": payload_bytes,
            }
            if schedule_hash is not None:
                publish_journal["hash"] = schedule_hash
            if auto_ignite_value is not None:
                publish_journal["auto_ignite"] = auto_ignite_value
            self._append_journal(publish_journal)
            try:
                publish_result = self.publisher(
                    target_topic, payload, qos=0, retain=False
                )
                if inspect.isawaitable(publish_result):
                    await publish_result
            except Exception:
                # No retry, ever. Clear in-flight in finally below.
                record["status"] = "refused"
                record["reason"] = "publish_failed"
                self.refused += 1
                self._append_journal(
                    {
                        "ts": self._now_epoch(),
                        "event": "command_refused",
                        "id": command_id,
                        "action": action,
                        "role": role,
                        "reason": "publish_failed",
                    }
                )
                return GatewayResult(
                    ok=False,
                    reason="publish_failed",
                    topic=target_topic,
                    payload=None,
                    published=False,
                    id=command_id,
                    action=action,
                    status="refused",
                    confirmed=False,
                    uncertain=False,
                    role=role,
                    schedule_hash=schedule_hash,
                )

            self.publishes += 1

            eval_command = {
                "id": command_id,
                "action": action,
                "suffix": suffix,
            }
            if target_mode is not None:
                eval_command["mode"] = target_mode
            elif action == "set_authority":  # pragma: no cover - defensive
                eval_command["mode"] = normalized.get("mode")
            if auto_ignite_value is not None:
                eval_command["auto_ignite"] = auto_ignite_value
            if action == "publish_schedule":
                eval_command["hash"] = schedule_hash
                eval_command["canonical"] = published_payload

            timeout_s = (
                self.schedule_confirmation_timeout_s
                if action == "publish_schedule"
                else self.confirmation_timeout_s
            )
            deadline = created_epoch + timeout_s
            for _ in range(MAX_CONFIRMATION_ITERATIONS):
                current_snap = await self._read_state_snapshot(snap)
                if action == "publish_schedule":
                    state, outcome_reason = schedule_publish_outcome(
                        eval_command, current_snap, created_epoch
                    )
                else:
                    state, outcome_reason = confirmation_outcome(
                        eval_command, current_snap, created_epoch
                    )
                if state == "confirmed":
                    record["status"] = "confirmed"
                    record["reason"] = "confirmed"
                    record["confirmed"] = True
                    record["uncertain"] = False
                    if action in ("stop", "resume") and self.uncertain_locked:
                        self._set_uncertain_locked(False)
                    if action == "set_authority" and target_mode is not None:
                        self._authority_mode = target_mode
                    confirmed_journal = {
                        "ts": self._now_epoch(),
                        "event": "command_confirmed",
                        "id": command_id,
                        "action": action,
                        "role": role,
                        "status": "confirmed",
                        "reason": "confirmed",
                        "confirmed": True,
                        "uncertain": False,
                    }
                    if schedule_hash is not None:
                        confirmed_journal["hash"] = schedule_hash
                    if auto_ignite_value is not None:
                        confirmed_journal["auto_ignite"] = auto_ignite_value
                    self._append_journal(confirmed_journal)
                    return GatewayResult(
                        ok=True,
                        reason="confirmed",
                        topic=target_topic,
                        payload=published_payload,
                        published=True,
                        id=command_id,
                        action=action,
                        status="confirmed",
                        confirmed=True,
                        uncertain=False,
                        firmware_status=(
                            outcome_reason
                            if action == "publish_schedule"
                            else None
                        ),
                        role=role,
                        schedule_hash=schedule_hash,
                    )
                if state == "rejected":
                    record["status"] = "rejected"
                    record["reason"] = outcome_reason or "rejected"
                    record["confirmed"] = False
                    record["uncertain"] = False
                    rejected_journal = {
                        "ts": self._now_epoch(),
                        "event": "command_rejected",
                        "id": command_id,
                        "action": action,
                        "role": role,
                        "status": "rejected",
                        "reason": outcome_reason or "rejected",
                        "confirmed": False,
                        "uncertain": False,
                    }
                    if schedule_hash is not None:
                        rejected_journal["hash"] = schedule_hash
                    if auto_ignite_value is not None:
                        rejected_journal["auto_ignite"] = auto_ignite_value
                    self._append_journal(rejected_journal)
                    return GatewayResult(
                        ok=False,
                        reason=outcome_reason or "rejected",
                        topic=target_topic,
                        payload=published_payload,
                        published=True,
                        id=command_id,
                        action=action,
                        status="rejected",
                        confirmed=False,
                        uncertain=False,
                        firmware_status=outcome_reason or "rejected",
                        role=role,
                        schedule_hash=schedule_hash,
                    )
                if state == "uncertain":
                    record["status"] = "uncertain"
                    record["reason"] = outcome_reason or "uncertain"
                    record["confirmed"] = False
                    record["uncertain"] = True
                    self._set_uncertain_locked(True)
                    uncertain_journal = {
                        "ts": self._now_epoch(),
                        "event": "command_uncertain",
                        "id": command_id,
                        "action": action,
                        "role": role,
                        "status": "uncertain",
                        "reason": outcome_reason or "uncertain",
                        "confirmed": False,
                        "uncertain": True,
                    }
                    if schedule_hash is not None:
                        uncertain_journal["hash"] = schedule_hash
                    if auto_ignite_value is not None:
                        uncertain_journal["auto_ignite"] = auto_ignite_value
                    self._append_journal(uncertain_journal)
                    return GatewayResult(
                        ok=False,
                        reason=outcome_reason or "uncertain",
                        topic=target_topic,
                        payload=published_payload,
                        published=True,
                        id=command_id,
                        action=action,
                        status="uncertain",
                        confirmed=False,
                        uncertain=True,
                        firmware_status=outcome_reason or "uncertain",
                        role=role,
                        schedule_hash=schedule_hash,
                    )
                # Pending: check bounded deadline using injected clock.
                if self._now_epoch() >= deadline:
                    break
                await self._pause()

            # Timeout => uncertain locked, never retry.
            self.timeouts += 1
            self._set_uncertain_locked(True)
            record["status"] = "uncertain"
            record["reason"] = "uncertain_timeout"
            record["confirmed"] = False
            record["uncertain"] = True
            timeout_journal = {
                "ts": self._now_epoch(),
                "event": "command_timeout_uncertain",
                "id": command_id,
                "action": action,
                "role": role,
                "status": "uncertain",
                "reason": "uncertain_timeout",
                "confirmed": False,
                "uncertain": True,
            }
            if schedule_hash is not None:
                timeout_journal["hash"] = schedule_hash
            if auto_ignite_value is not None:
                timeout_journal["auto_ignite"] = auto_ignite_value
            self._append_journal(timeout_journal)
            return GatewayResult(
                ok=False,
                reason="uncertain_timeout",
                topic=target_topic,
                payload=published_payload,
                published=True,
                id=command_id,
                action=action,
                status="uncertain",
                confirmed=False,
                uncertain=True,
                firmware_status="uncertain_timeout",
                role=role,
                schedule_hash=schedule_hash,
            )
        finally:
            self._in_flight = False

    def stats(self) -> Dict[str, Any]:
        """Return counters and guards state for diagnostics."""
        return {
            "publishes": self.publishes,
            "refused": self.refused,
            "timeouts": self.timeouts,
            "uncertain_locked": bool(self.uncertain_locked),
            "in_flight": bool(self._in_flight),
        }


__all__ = ["CommandGateway", "GatewayResult", "JOURNAL_MAX_EVENTS", "RECENT_COMMANDS_MAX"]
