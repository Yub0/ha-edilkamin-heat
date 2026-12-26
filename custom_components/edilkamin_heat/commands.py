"""Pure M3 command helpers for Edilkamin Heat (no Home Assistant import).

This module centralises:

* roles and the action catalogue (parent, admin, contract and extension
  actions);
* unique command identifiers ``ord-YYYYMMDDTHHMMSS-NNN``;
* setpoint validation (17-23 degC expressed in tenths: 170-230);
* canonical compact JSON payload builders for ``override/set``,
  ``authority/set`` and ``time/set`` with firmware byte caps;
* two-step confirmation rules and state correlation;
* the pure manual-mode model.

The module is Python 3.9 compatible and never performs I/O.
"""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone
from typing import Any, Dict, Mapping, Optional, Tuple

from .protocol import parse_iso_offset

# ---------------------------------------------------------------------------
# Roles
# ---------------------------------------------------------------------------
ROLE_ADMIN = "admin"
ROLE_PARENT = "parent"
ROLE_SYSTEM = "system"
ROLE_ANONYMOUS = "anonymous"

ROLES: Tuple[str, ...] = (
    ROLE_ADMIN,
    ROLE_PARENT,
    ROLE_SYSTEM,
    ROLE_ANONYMOUS,
)

# ---------------------------------------------------------------------------
# Action catalogue (service-level action names)
# ---------------------------------------------------------------------------
PARENT_ACTIONS: Tuple[str, ...] = (
    "stop",
    "boost",
    "cancel_boost",
    "resume",
    "turn_on",
    "adjust",
    "set_profile",
    "set_manual",
    "return_to_program",
    "enable_program",
    "disable_program",
)

ADMIN_ACTIONS: Tuple[str, ...] = (
    "safe",
    "reset_alarm",
    "set_authority",
    "sync_time",
    "set_auto_ignite",
    "publish_schedule",
)

ALL_ACTIONS: Tuple[str, ...] = PARENT_ACTIONS + ADMIN_ACTIONS

# ---------------------------------------------------------------------------
# Override payload actions (firmware contract and proposed extensions)
# ---------------------------------------------------------------------------
CONTRACT_ACTIONS: Tuple[str, ...] = (
    "stop",
    "boost",
    "boost_confirm",
    "cancel_boost",
    "auto",
    "on",
    "adjust_up",
    "adjust_down",
    "adjust_set",
    "adjust_clear",
    "profile_confort",
    "profile_eco",
    "safe",
)

EXTENSION_ACTIONS: Tuple[str, ...] = (
    "manual",
    "program_on",
    "program_off",
    "reset_alarm",
)

OVERRIDE_ACTIONS: Tuple[str, ...] = CONTRACT_ACTIONS + EXTENSION_ACTIONS

# ---------------------------------------------------------------------------
# Bounds and constants
# ---------------------------------------------------------------------------
MIN_EPOCH = 1600000000
MAX_EPOCH = 4102444800
MANUAL_MIN_DC = 170
MANUAL_MAX_DC = 230
MANUAL_MIN_C = 17.0
MANUAL_MAX_C = 23.0
SKEW_S = 5.0
CONFIRMATION_SKEW_S = SKEW_S

MAX_OVERRIDE_BYTES = 256
MAX_AUTHORITY_BYTES = 96
MAX_TIME_BYTES = 64

CONFIRM_ROLES: Tuple[str, ...] = (ROLE_ADMIN, ROLE_PARENT)

SUCCESS_STATUSES = frozenset(
    {"confirmed", "accepted", "already_in_state", "applied", "ok"}
)
REJECT_STATUS_PREFIXES = ("rejected:", "ignored:", "failed:")
REJECT_STATUS_EXACT = frozenset({"rejected", "ignored", "failed"})

_COMMAND_ID_RE = re.compile(r"^ord-\d{8}T\d{6}-\d{3}$")

#: Service actions that use the ``override/set`` suffix.
OVERRIDE_SERVICE_ACTIONS = frozenset(
    {
        "stop",
        "boost",
        "cancel_boost",
        "resume",
        "turn_on",
        "adjust",
        "set_profile",
        "set_manual",
        "return_to_program",
        "enable_program",
        "disable_program",
        "safe",
        "reset_alarm",
    }
)


# ---------------------------------------------------------------------------
# Command ids
# ---------------------------------------------------------------------------
def _now_datetime_utc(now: Any) -> datetime:
    if isinstance(now, datetime):
        if now.tzinfo is None:
            return now.replace(tzinfo=timezone.utc)
        return now.astimezone(timezone.utc)
    if isinstance(now, bool):
        raise ValueError("invalid_now")
    try:
        return datetime.fromtimestamp(float(now), tz=timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError) as err:
        raise ValueError("invalid_now") from err


def make_command_id(now: Any, seq: int) -> str:
    """Return a unique compact command id ``ord-YYYYMMDDTHHMMSS-NNN`` (UTC).

    ``now`` may be an offset-aware or naive datetime (naive treated as UTC) or
    an epoch number. ``seq`` is an integer in 1..999 rendered on three digits.
    """
    if isinstance(seq, bool) or not isinstance(seq, int) or seq < 1 or seq > 999:
        raise ValueError("invalid_seq")
    moment = _now_datetime_utc(now)
    command_id = "ord-{stamp}-{seq:03d}".format(
        stamp=moment.strftime("%Y%m%dT%H%M%S"), seq=seq
    )
    if len(command_id.encode("utf-8")) > 32:
        raise ValueError("command_id_too_long")
    return command_id


def is_valid_command_id(value: Any) -> bool:
    """Return True when ``value`` is a valid compact command id.

    Accepted form is strictly ``ord-YYYYMMDDTHHMMSS-NNN`` (UTC calendar date
    and time valid, sequence 001..999, at most 32 UTF-8 bytes, charset
    ``[A-Za-z0-9._:-]``).
    """
    if not isinstance(value, str):
        return False
    if len(value.encode("utf-8")) > 32:
        return False
    if not _COMMAND_ID_RE.fullmatch(value):
        return False
    try:
        datetime.strptime(value[4:19], "%Y%m%dT%H%M%S")
    except (ValueError, TypeError):
        return False
    try:
        seq = int(value[20:23])
    except (ValueError, TypeError):
        return False
    return 1 <= seq <= 999


# ---------------------------------------------------------------------------
# Setpoint validation
# ---------------------------------------------------------------------------
def validate_setpoint_c(value: Any) -> Optional[int]:
    """Validate a target temperature in degC and return tenths (170..230).

    Accepts ``int`` values 17..23 and finite ``float`` values with at most
    0.1 degC precision (e.g. 20.5 -> 205, 20 -> 200). Booleans, strings, NaN,
    infinities, out-of-range or finer-precision values return ``None``.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(numeric):
        return None
    if numeric < MANUAL_MIN_C or numeric > MANUAL_MAX_C:
        return None
    tenths_float = numeric * 10.0
    tenths = int(round(tenths_float))
    if abs(tenths_float - tenths) > 1e-6:
        return None
    if tenths < MANUAL_MIN_DC or tenths > MANUAL_MAX_DC:
        return None
    return tenths


# ---------------------------------------------------------------------------
# Canonical payload builders
# ---------------------------------------------------------------------------
def _canonical(payload: Mapping[str, Any]) -> str:
    return json.dumps(
        dict(payload),
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def _utf8_len(text: str) -> int:
    return len(text.encode("utf-8"))


def _validate_command_id(command_id: Any) -> str:
    if not is_valid_command_id(command_id):
        raise ValueError("invalid_command_id")
    return command_id


def _validate_confirm(confirm: Any) -> Optional[str]:
    if confirm is None:
        return None
    if not isinstance(confirm, str) or confirm not in CONFIRM_ROLES:
        raise ValueError("invalid_confirm")
    return confirm


def build_override_payload(
    action: Any,
    command_id: Any,
    *,
    confirm: Optional[str] = None,
    value_dc: Optional[int] = None,
    value_bool: Optional[bool] = None,
) -> str:
    """Build a canonical compact JSON payload for ``override/set``.

    Raises ``ValueError`` for unknown action, invalid id/confirm, unexpected
    fields, out-of-range setpoints or a payload above 256 UTF-8 bytes.
    """
    if not isinstance(action, str) or action not in OVERRIDE_ACTIONS:
        raise ValueError("unknown_override_action")
    command_id = _validate_command_id(command_id)
    confirm_token = _validate_confirm(confirm)

    if action == "safe":
        if not isinstance(value_bool, bool):
            raise ValueError("invalid_value_bool")
        if value_dc is not None:
            raise ValueError("unexpected_value_dc")
    else:
        if value_bool is not None:
            raise ValueError("unexpected_value_bool")
        if action in ("adjust_set", "manual"):
            if (
                isinstance(value_dc, bool)
                or not isinstance(value_dc, int)
                or value_dc < MANUAL_MIN_DC
                or value_dc > MANUAL_MAX_DC
            ):
                raise ValueError("invalid_value_dc")
        elif value_dc is not None:
            raise ValueError("unexpected_value_dc")

    payload: Dict[str, Any] = {"v": 1, "id": command_id, "action": action}
    if confirm_token is not None:
        payload["confirm"] = confirm_token
    if action == "safe":
        payload["value"] = bool(value_bool)
    if action in ("adjust_set", "manual"):
        payload["value_dc"] = int(value_dc)  # type: ignore[arg-type]

    text = _canonical(payload)
    if _utf8_len(text) > MAX_OVERRIDE_BYTES:
        raise ValueError("payload_too_large")
    return text


def build_authority_payload(
    mode: Any,
    command_id: Any,
    auto_ignite: bool = False,
    *,
    allow_auto_ignite: bool = False,
) -> str:
    """Build a canonical compact JSON payload for ``authority/set``.

    Only ``shadow`` and ``esp`` are accepted (``ha`` and anything else raise
    ``ValueError``). By default ``auto_ignite=True`` is always refused with
    ``auto_ignite_locked``; it is accepted only when the caller explicitly
    passes the test-only gate ``allow_auto_ignite=True`` (strict ``True``) and
    the target mode is ``esp``. Live code never passes that gate: the gateway
    only allows it behind the full M5 gates and firmware announcement checks.
    The emitted payload is capped at 96 bytes.
    """
    if not isinstance(mode, str) or mode not in ("shadow", "esp"):
        if mode == "ha":
            raise ValueError("authority_ha")
        raise ValueError("invalid_authority_mode")
    if not isinstance(auto_ignite, bool):
        # Any non-boolean value (1, "false", ...) is refused.
        raise ValueError("auto_ignite_locked")
    if auto_ignite is True:
        if allow_auto_ignite is not True:
            raise ValueError("auto_ignite_locked")
        if mode != "esp":
            raise ValueError("authority_not_esp")
    command_id = _validate_command_id(command_id)
    payload = {
        "v": 1,
        "id": command_id,
        "mode": mode,
        "auto_ignite": bool(auto_ignite),
    }
    text = _canonical(payload)
    if _utf8_len(text) > MAX_AUTHORITY_BYTES:
        raise ValueError("payload_too_large")
    return text


def build_time_payload(epoch: Any, admin: bool = True) -> str:
    """Build a canonical compact admin JSON payload for ``time/set``.

    ``epoch`` must be a strict integer within 1600000000..4102444800 and
    ``admin`` must be exactly ``True``. Payload is capped at 64 bytes.
    """
    if admin is not True:
        raise ValueError("admin_required")
    if isinstance(epoch, bool) or not isinstance(epoch, int):
        raise ValueError("invalid_epoch")
    if epoch < MIN_EPOCH or epoch > MAX_EPOCH:
        raise ValueError("epoch_out_of_range")
    payload = {"epoch": epoch, "admin": True}
    text = _canonical(payload)
    if _utf8_len(text) > MAX_TIME_BYTES:
        raise ValueError("payload_too_large")
    return text


# ---------------------------------------------------------------------------
# Snapshot helpers
# ---------------------------------------------------------------------------
def snapshot_value(snapshot: Any, key: str, default: Any = None) -> Any:
    """Read ``key`` from a snapshot mapping, returning ``default`` if absent."""
    if not isinstance(snapshot, Mapping):
        return default
    value = snapshot.get(key, default)
    return value


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def snapshot_uncertain(snapshot: Any) -> bool:
    """Return True when the snapshot reports an uncertain state."""
    snap = _mapping(snapshot)
    if snap.get("uncertain") is True:
        return True
    planner = snap.get("planner_state")
    if isinstance(planner, str) and planner.strip() == "failsafe:uncertain":
        return True
    last_result = snap.get("last_result")
    if isinstance(last_result, str) and last_result.strip() == "uncertain":
        return True
    command_result = _mapping(snap.get("command_result"))
    status = command_result.get("status")
    if isinstance(status, str) and status.strip().lower() == "uncertain":
        return True
    return False


def snapshot_alarm(snapshot: Any) -> bool:
    """Return True when the snapshot reports an active alarm."""
    snap = _mapping(snapshot)
    if snap.get("alarm_active") is True:
        return True
    planner = snap.get("planner_state")
    if isinstance(planner, str) and planner.strip() in (
        "failsafe:alarm",
        "suspended:alarm",
    ):
        return True
    last_result = snap.get("last_result")
    if isinstance(last_result, str) and last_result.strip() == "ignored:alarm":
        return True
    bridge_alert = snap.get("bridge_alert")
    if isinstance(bridge_alert, str) and "alarm" in bridge_alert.casefold():
        return True
    return False


# ---------------------------------------------------------------------------
# Confirmation rules and manual model
# ---------------------------------------------------------------------------
def requires_confirmation(action: Any, snapshot: Any) -> bool:
    """Return True when ``action`` requires an explicit confirmation flag.

    Unknown actions fail closed (``True``).
    """
    snap = _mapping(snapshot)
    if action == "stop":
        return snapshot_uncertain(snap)
    if action == "boost":
        heating_state = snap.get("heating_state")
        override_mode = snap.get("override_mode")
        if override_mode == "stop":
            return True
        return heating_state not in ("heating", "boost")
    if action == "cancel_boost":
        return False
    if action == "resume":
        return snapshot_uncertain(snap)
    if action in (
        "turn_on",
        "set_manual",
        "return_to_program",
        "enable_program",
        "disable_program",
        "safe",
        "reset_alarm",
        "set_authority",
        "sync_time",
        "set_auto_ignite",
        "publish_schedule",
    ):
        return True
    if action in ("adjust", "set_profile"):
        return False
    return True


def manual_state(snapshot: Any) -> Dict[str, Any]:
    """Return the pure manual-mode view: ``active``, ``setpoint_c``, ``mode``.

    Manual mode is active when ``override_mode`` or ``override.mode`` is
    ``manual`` or ``manual_on``. The setpoint is read from override state
    (``target_temp`` in degC, or a ``*_dc`` / ``value_dc`` field converted to
    degC).
    """
    snap = _mapping(snapshot)
    override = _mapping(snap.get("override_state"))
    if not override:
        override = _mapping(snap.get("override"))
    mode_value = snap.get("override_mode")
    if not isinstance(mode_value, str) or not mode_value.strip():
        mode_value = override.get("mode")
    mode = mode_value.strip().lower() if isinstance(mode_value, str) and mode_value.strip() else None
    active = mode in ("manual", "manual_on")

    setpoint_c: Optional[float] = None
    for key in ("target_temp", "target_temp_c", "setpoint_c", "temperature_c"):
        value = override.get(key)
        if (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(float(value))
        ):
            setpoint_c = round(float(value), 1)
            break
    if setpoint_c is None:
        for key in ("temperature_dc", "target_temp_dc", "value_dc"):
            value = override.get(key)
            if (
                isinstance(value, int)
                and not isinstance(value, bool)
                and MANUAL_MIN_DC <= value <= MANUAL_MAX_DC
            ):
                setpoint_c = round(value / 10.0, 1)
                break
    return {"active": active, "setpoint_c": setpoint_c, "mode": mode}


# ---------------------------------------------------------------------------
# Confirmation outcome evaluation
# ---------------------------------------------------------------------------
def _fresh(snapshot: Mapping[str, Any]) -> bool:
    if "fresh" in snapshot:
        return snapshot.get("fresh") is True
    return snapshot.get("bridge_online") is True


def _at_correlated(value: Any, sent_epoch: Any, skew_s: float) -> bool:
    parsed = parse_iso_offset(value)
    if parsed is None:
        return False
    try:
        reference = float(sent_epoch)
        skew = float(skew_s)
    except (TypeError, ValueError, OverflowError):
        return False
    if not math.isfinite(reference) or not math.isfinite(skew):
        return False
    try:
        at_epoch = parsed.timestamp()
    except (OverflowError, OSError, ValueError):
        return False
    return at_epoch >= reference - skew


def _correlated_id(value: Any, command_id: str) -> bool:
    return isinstance(value, str) and value == command_id


def _status_text(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()
    return ""


def confirmation_outcome(
    command: Any,
    snapshot: Any,
    sent_epoch: Any,
    skew_s: float = CONFIRMATION_SKEW_S,
) -> Tuple[str, str]:
    """Evaluate a command confirmation from a fresh, correlated snapshot.

    Returns ``(state, reason)`` with ``state`` in
    ``{"pending", "confirmed", "rejected", "uncertain"}``.

    Correlation rules:

    * ``command_result`` is only considered when its ``id`` matches the
      command id (unknown ids are ignored).
    * ``rejected:*`` / ``ignored:*`` / ``failed:*`` => ``rejected`` (reason is
      the firmware status); ``uncertain`` => ``uncertain``.
    * A success status only confirms when the snapshot is fresh and ``at`` is
      a valid offset-aware ISO timestamp at or after ``sent_epoch - skew_s``;
      a missing or stale timestamp stays ``pending``.
    * Without a matching ``command_result``, ``override/state.last_id`` with a
      success status + fresh + correlated ``at`` can confirm override actions,
      and ``authority/state.mode == target`` + fresh + correlated ``at`` can
      confirm ``set_authority``.
    * A rejection is never transformed into a success.
    """
    command_map = _mapping(command)
    snap = _mapping(snapshot)
    command_id = command_map.get("id") or command_map.get("command_id")
    if not isinstance(command_id, str) or not command_id:
        return "pending", "invalid_command_record"
    action = command_map.get("action")
    suffix = command_map.get("suffix")

    command_result = _mapping(snap.get("command_result"))
    result_id = command_result.get("id")
    if result_id is None:
        result_id = command_result.get("command_id")

    if _correlated_id(result_id, command_id):
        raw_status = _status_text(command_result.get("status"))
        status = raw_status.lower()
        if status in ("uncertain",):
            return "uncertain", raw_status or "uncertain"
        if status in REJECT_STATUS_EXACT or status.startswith(REJECT_STATUS_PREFIXES):
            return "rejected", raw_status
        if status in SUCCESS_STATUSES:
            if not _fresh(snap):
                return "pending", "awaiting_fresh_state"
            if not _at_correlated(command_result.get("at"), sent_epoch, skew_s):
                return "pending", "awaiting_fresh_timestamp"
            return "confirmed", raw_status
        return "pending", raw_status or "pending"

    # No matching command_result: correlate with retained override/authority.
    is_override = (
        action in OVERRIDE_SERVICE_ACTIONS
        or action in OVERRIDE_ACTIONS
        or suffix == "override/set"
    )
    if is_override:
        override_state = _mapping(snap.get("override_state"))
        if not override_state:
            override_state = _mapping(snap.get("override"))
        last_id = override_state.get("last_id")
        if last_id is None:
            last_id = override_state.get("id")
        if last_id is None:
            last_id = override_state.get("command_id")
        if _correlated_id(last_id, command_id):
            raw_status = _status_text(override_state.get("status"))
            status = raw_status.lower()
            if status in ("uncertain",):
                return "uncertain", raw_status or "uncertain"
            if status in REJECT_STATUS_EXACT or status.startswith(REJECT_STATUS_PREFIXES):
                return "rejected", raw_status
            if status in SUCCESS_STATUSES:
                if not _fresh(snap):
                    return "pending", "awaiting_fresh_state"
                if not _at_correlated(override_state.get("at"), sent_epoch, skew_s):
                    return "pending", "awaiting_fresh_timestamp"
                return "confirmed", raw_status

    is_authority = (
        action in ("set_authority", "set_auto_ignite")
        or suffix == "authority/set"
    )
    if is_authority:
        authority_state = _mapping(snap.get("authority_state"))
        target_mode = (
            command_map.get("mode")
            or command_map.get("authority_mode")
            or command_map.get("target_mode")
            or command_map.get("target")
        )
        if isinstance(target_mode, str):
            target_mode = target_mode.strip().lower()
        state_mode = authority_state.get("mode")
        if isinstance(state_mode, str):
            state_mode = state_mode.strip().lower()
        auto_ignite_matches = True
        if "auto_ignite" in command_map:
            expected_auto = command_map.get("auto_ignite")
            if not isinstance(expected_auto, bool):
                auto_ignite_matches = False
            else:
                auto_ignite_matches = (
                    authority_state.get("auto_ignite") is expected_auto
                )
        if (
            isinstance(target_mode, str)
            and target_mode
            and state_mode == target_mode
            and auto_ignite_matches
            and _fresh(snap)
            and _at_correlated(authority_state.get("at"), sent_epoch, skew_s)
        ):
            return "confirmed", "authority_state"

    return "pending", "pending"


__all__ = [
    "ADMIN_ACTIONS",
    "ALL_ACTIONS",
    "CONFIRMATION_SKEW_S",
    "CONFIRM_ROLES",
    "CONTRACT_ACTIONS",
    "EXTENSION_ACTIONS",
    "MANUAL_MAX_C",
    "MANUAL_MAX_DC",
    "MANUAL_MIN_C",
    "MANUAL_MIN_DC",
    "MAX_AUTHORITY_BYTES",
    "MAX_EPOCH",
    "MAX_OVERRIDE_BYTES",
    "MAX_TIME_BYTES",
    "MIN_EPOCH",
    "OVERRIDE_ACTIONS",
    "OVERRIDE_SERVICE_ACTIONS",
    "PARENT_ACTIONS",
    "REJECT_STATUS_EXACT",
    "REJECT_STATUS_PREFIXES",
    "ROLE_ADMIN",
    "ROLE_ANONYMOUS",
    "ROLE_PARENT",
    "ROLE_SYSTEM",
    "ROLES",
    "SKEW_S",
    "SUCCESS_STATUSES",
    "build_authority_payload",
    "build_override_payload",
    "build_time_payload",
    "confirmation_outcome",
    "is_valid_command_id",
    "make_command_id",
    "manual_state",
    "requires_confirmation",
    "snapshot_alarm",
    "snapshot_uncertain",
    "snapshot_value",
    "validate_setpoint_c",
]
