"""Pure MQTT contract helpers for the Edilkamin Heat integration (M0).

This module is intentionally free of any Home Assistant or direct MQTT client
dependency and stays compatible with Python 3.9 so it can be unit-tested
offline with the standard library only.

Contract source of truth (read-only): ``src/PlannerMqtt.h``,
``src/ScheduleModel.h`` and ``tests/planner_mqtt_test.cpp``.

Topic classification (18 state topics):

* JSON object topics (8): ``schedule/state``, ``schedule/status``,
  ``authority/state``, ``override/state``, ``next_action/state``,
  ``planner/diag/state``, ``bridge/last_seen``, ``command_result/state``.
* Plain token topics (10): ``planner/state``, ``active_slot/state``,
  ``planner/last_result/state``, ``override/until/state``,
  ``time_valid/state``, ``time_source/state``, ``time/last_sync/state``,
  ``bridge/availability``, ``bridge/alert/state``, ``stove_reachable/state``.

A plain token payload that looks like a JSON object/array/string or a JSON
scalar (``true``, ``false``, ``null``, a number) is rejected as ``None`` so a
misleading payload can never be interpreted as a valid token.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, FrozenSet, Mapping, Optional

_LOGGER = logging.getLogger(__name__)

DEFAULT_BRIDGE_ID = "322707E4"
TOPIC_PREFIX_TEMPLATE = "edilkamin/{bridge_id}/{suffix}"

#: The 18 state/heartbeat/availability/command-result suffixes of the contract.
STATE_SUFFIXES: FrozenSet[str] = frozenset(
    {
        "schedule/state",
        "schedule/status",
        "authority/state",
        "override/state",
        "override/until/state",
        "planner/state",
        "active_slot/state",
        "next_action/state",
        "planner/last_result/state",
        "planner/diag/state",
        "time_valid/state",
        "time_source/state",
        "time/last_sync/state",
        "bridge/last_seen",
        "bridge/availability",
        "bridge/alert/state",
        "stove_reachable/state",
        "command_result/state",
    }
)

#: The 4 command suffixes. Declared for the contract, NEVER published in M0.
COMMAND_SUFFIXES: FrozenSet[str] = frozenset(
    {
        "schedule/set",
        "override/set",
        "authority/set",
        "time/set",
    }
)

#: Byte caps enforced by the firmware (see src/PlannerMqtt.h).
MAX_COMMAND_BYTES: Dict[str, int] = {
    "schedule/set": 1536,
    "override/set": 256,
    "authority/set": 96,
    "time/set": 64,
}

#: State suffixes whose payload is a JSON object.
JSON_STATE_SUFFIXES: FrozenSet[str] = frozenset(
    {
        "schedule/state",
        "schedule/status",
        "authority/state",
        "override/state",
        "next_action/state",
        "planner/diag/state",
        "bridge/last_seen",
        "command_result/state",
    }
)

#: State suffixes whose payload is a plain token (no JSON container).
TOKEN_STATE_SUFFIXES: FrozenSet[str] = frozenset(
    {
        "planner/state",
        "active_slot/state",
        "planner/last_result/state",
        "override/until/state",
        "time_valid/state",
        "time_source/state",
        "time/last_sync/state",
        "bridge/availability",
        "bridge/alert/state",
        "stove_reachable/state",
    }
)

ALL_SUFFIXES: FrozenSet[str] = STATE_SUFFIXES | COMMAND_SUFFIXES

DEFAULT_HEARTBEAT_TIMEOUT_S = 90
#: Plain decimal epoch form of ``time/set`` is capped separately from the
#: 64-byte admin JSON form (mirrors TimeSetMaxBytes/TimeSetAdminMaxBytes).
TIME_SET_PLAIN_EPOCH_BYTES = 16


def topic(bridge_id: str, suffix: str) -> str:
    """Return the full MQTT topic for ``bridge_id`` and ``suffix``.

    Pure string formatter; it does not validate that the suffix belongs to the
    contract (callers that need that check use :data:`STATE_SUFFIXES`,
    :data:`COMMAND_SUFFIXES` or :data:`ALL_SUFFIXES`).
    """
    if not isinstance(bridge_id, str) or not bridge_id.strip():
        raise ValueError("bridge_id must be a non-empty string")
    if any(char in bridge_id for char in ("/", "+", "#")) or bridge_id.strip() != bridge_id:
        raise ValueError("bridge_id contains forbidden MQTT wildcard/separator characters")
    if not isinstance(suffix, str) or not suffix.strip():
        raise ValueError("suffix must be a non-empty string")
    return TOPIC_PREFIX_TEMPLATE.format(bridge_id=bridge_id, suffix=suffix)


def suffix_from_topic(bridge_id: str, full_topic: str) -> Optional[str]:
    """Extract the contract suffix from a full topic, or ``None``."""
    if not isinstance(full_topic, str) or not isinstance(bridge_id, str):
        return None
    prefix = "edilkamin/{bridge_id}/".format(bridge_id=bridge_id)
    if not full_topic.startswith(prefix):
        return None
    suffix = full_topic[len(prefix) :]
    if suffix in STATE_SUFFIXES or suffix in COMMAND_SUFFIXES:
        return suffix
    return None


def _decode_payload(payload: Any) -> Optional[str]:
    if payload is None:
        return None
    if isinstance(payload, bytes):
        try:
            return payload.decode("utf-8")
        except (UnicodeDecodeError, ValueError):
            return None
    if isinstance(payload, str):
        return payload
    return None


def _looks_like_json(text: str) -> bool:
    """Return True when a token candidate is actually JSON text."""
    if text[0] in ('{', '[', '"'):
        return True
    if text in ("true", "false", "null", "NaN", "Infinity", "-Infinity"):
        return True
    try:
        json.loads(text)
    except (ValueError, TypeError, RecursionError):
        return False
    # json.loads succeeded on a token-looking string: only a JSON string would
    # reach here but quoted strings are already rejected above; reject anyway.
    return True


def parse_message(suffix: str, payload: Any) -> Optional[Dict[str, Any]]:
    """Parse a retained state payload into a tolerant structure.

    Returns ``None`` when:

    * ``suffix`` is not one of the 18 state suffixes,
    * ``payload`` is ``None``, empty or whitespace-only,
    * the topic is a JSON topic and the payload is not a JSON object,
    * the topic is a plain-token topic and the payload looks like JSON.

    Otherwise returns ``{"suffix": suffix, "kind": "json"|"token", "value": ...}``
    where ``value`` is a ``dict`` for JSON topics or a stripped ``str`` for
    token topics. Never raises.
    """
    if not isinstance(suffix, str) or suffix not in STATE_SUFFIXES:
        return None
    text = _decode_payload(payload)
    if text is None:
        return None
    stripped = text.strip()
    if not stripped:
        return None
    if suffix in JSON_STATE_SUFFIXES:
        try:
            value = json.loads(stripped)
        except (ValueError, TypeError, RecursionError) as err:
            _LOGGER.debug("Invalid JSON on %s: %s", suffix, err)
            return None
        if not isinstance(value, dict):
            return None
        return {"suffix": suffix, "kind": "json", "value": value}
    # Plain token topic.
    if _looks_like_json(stripped):
        _LOGGER.debug("Unexpected JSON payload on token topic %s", suffix)
        return None
    return {"suffix": suffix, "kind": "token", "value": stripped}


def is_payload_within_limit(suffix: str, payload: Any) -> bool:
    """Return True if ``payload`` fits the firmware byte cap for command ``suffix``.

    Unknown suffixes and non-string/bytes payloads return False. Length is
    measured in UTF-8 bytes. An empty string is within the cap (the gateway
    still refuses it with ``empty_payload``).
    """
    if not isinstance(suffix, str) or suffix not in MAX_COMMAND_BYTES:
        return False
    if payload is None:
        return False
    if isinstance(payload, bytes):
        raw = payload
        first_char = raw[:1]
    elif isinstance(payload, str):
        raw = payload.encode("utf-8")
        first_char = payload[:1].encode("utf-8")
    else:
        return False
    limit = MAX_COMMAND_BYTES[suffix]
    if suffix == "time/set" and first_char != b"{":
        # Plain decimal epoch form has its own 16-byte cap in the firmware.
        limit = TIME_SET_PLAIN_EPOCH_BYTES
    return len(raw) <= limit


def parse_iso_offset(value: Any) -> Optional[datetime]:
    """Parse an ISO-8601 timestamp, requiring an explicit UTC offset.

    Accepts ``Z``/``z`` as UTC and ``+HH:MM`` / ``-HH:MM`` offsets. Naive
    timestamps, date-only values, ``"none"``, non-strings and invalid dates
    return ``None``. Never raises.
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    if text.endswith("Z") or text.endswith("z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except (ValueError, TypeError):
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed


def _as_aware_datetime(value: Any) -> Optional[datetime]:
    if isinstance(value, datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            return None
        return value
    return parse_iso_offset(value)


def compute_freshness(
    heartbeat_at: Any,
    now: Any,
    timeout_s: float = DEFAULT_HEARTBEAT_TIMEOUT_S,
    online: Optional[bool] = None,
) -> Dict[str, Any]:
    """Compute heartbeat freshness and bridge online state with injected clock.

    ``heartbeat_at`` may be an offset-aware ``datetime`` or an ISO string with
    offset. ``now`` is the injected reference clock (offset-aware datetime).
    ``online`` is the optional MQTT availability/LWT flag (``True``/``False``).

    Rules:

    * Missing, naive, non-string or unparseable inputs => ``age_s=None``,
      ``fresh=False``, ``stale=True``, ``online=False``.
    * ``age_s`` is ``(now - heartbeat_at)`` in seconds (never negative: a
      future/clock-skewed heartbeat is clamped to ``0.0``).
    * ``fresh`` is ``age_s is not None and age_s <= timeout_s``.
    * ``stale`` is ``not fresh``.
    * ``online`` is ``fresh`` and availability is not explicitly ``False``.
    """
    result: Dict[str, Any] = {
        "age_s": None,
        "fresh": False,
        "stale": True,
        "online": False,
    }
    heartbeat = _as_aware_datetime(heartbeat_at)
    reference = _as_aware_datetime(now)
    if heartbeat is None or reference is None:
        return result
    try:
        delta = (reference - heartbeat).total_seconds()
    except (TypeError, ValueError, OverflowError):
        return result
    if delta < 0:
        # Future/clock-skewed heartbeat: clamp age to zero rather than negative.
        delta = 0.0
    try:
        limit = float(timeout_s)
    except (TypeError, ValueError):
        limit = float(DEFAULT_HEARTBEAT_TIMEOUT_S)
    fresh = delta <= limit
    availability_ok = True if online is None else bool(online)
    return {
        "age_s": delta,
        "fresh": fresh,
        "stale": not fresh,
        "online": bool(fresh and availability_ok),
    }


__all__ = [
    "ALL_SUFFIXES",
    "COMMAND_SUFFIXES",
    "DEFAULT_BRIDGE_ID",
    "DEFAULT_HEARTBEAT_TIMEOUT_S",
    "JSON_STATE_SUFFIXES",
    "MAX_COMMAND_BYTES",
    "STATE_SUFFIXES",
    "TIME_SET_PLAIN_EPOCH_BYTES",
    "TOKEN_STATE_SUFFIXES",
    "compute_freshness",
    "is_payload_within_limit",
    "parse_iso_offset",
    "parse_message",
    "suffix_from_topic",
    "topic",
]
