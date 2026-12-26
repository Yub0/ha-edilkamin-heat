"""Pure capability flags for the Edilkamin Heat integration (M1-M5).

Safe by construction: Home Assistant is never imported so this module can be
tested offline. ``auto_ignite=False`` is always forced by default/live; in
live runs the gates are locked, so ``observe=True`` and every active
capability stays False.

M3/M4 split (actions coded behind flags and gates, offline only):

* Observation capability (``OBSERVATION_CAPABILITIES``) — ``alerts`` only.
* Active capabilities (``ACTIVE_CAPABILITIES``) — ``parent_actions``,
  ``admin_planning``, ``safe_reset_admin`` — are refused with the explicit
  token ``capability_locked_until_m3:<key>`` when no unlocked gate object is
  supplied. ``admin_planning`` additionally stays refused with
  ``capability_locked_until_m4:admin_planning`` when the M3 gates are ready.
* With ready M3 gates, ``parent_actions=True``, ``safe_reset_admin=True`` and
  ``observe=False`` are accepted by :func:`validate_flags`; ``deadman=True``
  remains refused (``capability_deferred_deadman``) and ``auto_ignite=True``
  is refused ``auto_ignite_locked`` unless the test-only M5 gates are ready.

M5 (``auto_ignite`` behind strong gates, offline only):

* ``auto_ignite=True`` is accepted only when the injected gate object reports
  ``auto_ignite_gates_ready() is True`` (M3 + G-S3a + G-S3 + U1 resolved, via
  a test-only gate helper); default/live/M4 gates keep
  ``auto_ignite_locked``.
* ``auto_ignite_kill_switch`` is an always-available local admin safety flag:
  it is reflected strictly from options (even with locked gates), forces
  ``auto_ignite`` to ``False`` and blocks any ``auto_ignite=True`` request
  with ``auto_ignite_kill_switch_active``.
* :func:`from_options` with locked/no gates keeps the M1-M2 clamping behavior;
  with ready gates it reflects strict booleans for the authorised capabilities
  and keeps ``auto_ignite`` at False unless M5 gates are ready and the
  kill-switch is inactive.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Tuple

#: Ordered tuple of the eight capability flag names.
FLAG_NAMES = (
    "observe",
    "alerts",
    "parent_actions",
    "admin_planning",
    "deadman",
    "safe_reset_admin",
    "auto_ignite",
    "auto_ignite_kill_switch",
)

#: Observation capability allowed in read-only M1-M2 (dead-man descoped).
OBSERVATION_CAPABILITIES: Tuple[str, ...] = ("alerts",)

#: Active capabilities locked until M3/M4 (never accepted without ready gates).
ACTIVE_CAPABILITIES: Tuple[str, ...] = (
    "parent_actions",
    "admin_planning",
    "safe_reset_admin",
)

#: Capability explicitly deferred out of M1-M2 (user decision: later review).
DEFERRED_CAPABILITIES: Tuple[str, ...] = ("deadman",)

#: Local emergency safety flag (forces auto_ignite false and blocks any request).
KILL_SWITCH_FLAG = "auto_ignite_kill_switch"

#: Backwards-compatible alias (M0 name): capabilities that are not available
#: in the current phase. Kept for callers/tests importing the old constant.
NON_M0_CAPABILITIES: Tuple[str, ...] = ACTIVE_CAPABILITIES + DEFERRED_CAPABILITIES

#: Capabilities allowed by ready M3 gates (admin_planning stays M4).
M3_ALLOWED_CAPABILITIES: Tuple[str, ...] = ("parent_actions", "safe_reset_admin")

#: Capabilities allowed only when M4 gates are ready (M3 + m4_planning_validated).
M4_ALLOWED_CAPABILITIES: Tuple[str, ...] = ("admin_planning",)

#: Capability allowed only when M5 gates are ready (test-only, never live).
M5_ALLOWED_CAPABILITIES: Tuple[str, ...] = ("auto_ignite",)


@dataclass
class CapabilityFlags:
    """Capability flags for one bridge config entry (one entry = one bridge)."""

    observe: bool = True
    alerts: bool = False
    parent_actions: bool = False
    admin_planning: bool = False
    deadman: bool = False
    safe_reset_admin: bool = False
    auto_ignite: bool = False
    auto_ignite_kill_switch: bool = False

    def to_dict(self) -> Dict[str, bool]:
        """Return a plain dict copy of the flags (safe to mutate)."""
        return {name: bool(getattr(self, name)) for name in FLAG_NAMES}


def default_flags() -> CapabilityFlags:
    """Return a fresh ``CapabilityFlags`` with safe defaults.

    ``alerts`` defaults to False in the flags object (the entry enables it via
    options); ``deadman`` defaults to False and is deferred out of M1-M2;
    every active capability, ``auto_ignite`` and its kill-switch default to
    False (the kill-switch is only ever engaged explicitly by an admin).
    """
    return CapabilityFlags()


def _strict_bool(value: Any) -> bool:
    """Accept only real booleans (reject truthy strings/ints)."""
    return value is True


def _m3_ready(gates: Any) -> bool:
    """Return True only when an injected gate object reports ready M3 gates."""
    if gates is None:
        return False
    method = getattr(gates, "m3_actions_ready", None)
    if not callable(method):
        return False
    try:
        return method() is True
    except Exception:  # pragma: no cover - defensive against odd gate objects
        return False


def _m4_ready(gates: Any) -> bool:
    """Return True only when an injected gate object reports ready M4 gates."""
    if gates is None:
        return False
    method = getattr(gates, "m4_planning_ready", None)
    if not callable(method):
        return False
    try:
        return method() is True
    except Exception:  # pragma: no cover - defensive against odd gate objects
        return False


def _m5_ready(gates: Any) -> bool:
    """Return True only when an injected gate object reports ready M5 gates."""
    if gates is None:
        return False
    method = getattr(gates, "auto_ignite_gates_ready", None)
    if not callable(method):
        return False
    try:
        return method() is True
    except Exception:  # pragma: no cover - defensive against odd gate objects
        return False


def from_options(
    mapping: Optional[Mapping[str, Any]],
    gates: Any = None,
) -> CapabilityFlags:
    """Build flags from raw options with safe invariants.

    Without ready M3 gates (live default / no ``gates`` argument):

    * Non-mapping input is tolerated as defaults.
    * ``observe`` is forced to ``True``.
    * Active capabilities and ``deadman`` are forced to ``False``.
    * ``auto_ignite`` is forced to ``False``.
    * ``auto_ignite_kill_switch`` is reflected strictly (safety tightening).
    * ``alerts`` only accepts a strict boolean.

    With ready M3 gates:

    * ``observe``, ``parent_actions``, ``safe_reset_admin`` and ``alerts``
      reflect strict booleans from the mapping (``observe`` defaults True).
    * ``admin_planning`` (M4), ``deadman`` (deferred) remain forced to
      ``False`` unless their gates are ready.
    * ``auto_ignite`` is reflected only with ready M5 gates (test-only) and an
      inactive kill-switch; otherwise forced to ``False``.
    """
    result = default_flags()
    ready = _m3_ready(gates)
    ready_m4 = _m4_ready(gates)
    ready_m5 = _m5_ready(gates)
    kill_switch = False
    if isinstance(mapping, Mapping):
        for name in OBSERVATION_CAPABILITIES:
            if name in mapping:
                setattr(result, name, _strict_bool(mapping[name]))
        if KILL_SWITCH_FLAG in mapping:
            kill_switch = _strict_bool(mapping[KILL_SWITCH_FLAG])
        if ready:
            if "observe" in mapping and isinstance(mapping["observe"], bool):
                result.observe = mapping["observe"]
            for name in M3_ALLOWED_CAPABILITIES:
                if name in mapping:
                    setattr(result, name, _strict_bool(mapping[name]))
        if ready_m4:
            for name in M4_ALLOWED_CAPABILITIES:
                if name in mapping:
                    setattr(result, name, _strict_bool(mapping[name]))
        if ready_m5 and not kill_switch:
            for name in M5_ALLOWED_CAPABILITIES:
                if name in mapping:
                    setattr(result, name, _strict_bool(mapping[name]))
    if not ready:
        result.observe = True
        for name in ("parent_actions", "safe_reset_admin"):
            setattr(result, name, False)
    result.auto_ignite_kill_switch = kill_switch
    if not ready_m5 or kill_switch:
        result.auto_ignite = False
    if not ready_m4:
        result.admin_planning = False
    for name in DEFERRED_CAPABILITIES:
        setattr(result, name, False)
    return result


def to_dict(flags: Any) -> Dict[str, bool]:
    """Serialize flags (``CapabilityFlags`` or mapping) to a plain dict copy."""
    if isinstance(flags, CapabilityFlags):
        return flags.to_dict()
    if isinstance(flags, Mapping):
        normalized = from_options(flags)
        return normalized.to_dict()
    return default_flags().to_dict()


def validate_flags(mapping: Any, gates: Any = None) -> Optional[str]:
    """Validate a proposed flag mapping for the current phase and gates.

    Returns ``None`` when the mapping is acceptable, or an error token string
    describing the first refusal:

    * ``"invalid_mapping"`` -- not a mapping;
    * ``"unknown_flag:<key>"`` -- unknown capability key;
    * ``"invalid_type:<key>"`` -- non-boolean value;
    * ``"auto_ignite_locked"`` -- ``auto_ignite=True`` forbidden unless the
      test-only M5 gates are ready (default/live/M3/M4 always locked);
    * ``"auto_ignite_kill_switch_active"`` -- ``auto_ignite=True`` refused
      while the local emergency kill-switch is engaged;
    * ``"observe_locked"`` -- ``observe=False`` forbidden without ready gates;
    * ``"capability_locked_until_m3:<key>"`` -- active capability enabled
      without ready M3 gates;
    * ``"capability_locked_until_m4:admin_planning"`` -- ``admin_planning``
      stays locked until M4 even with ready M3 gates;
    * ``"capability_deferred_deadman"`` -- ``deadman=True`` descoped.

    ``auto_ignite_kill_switch`` is a local safety flag accepted (strict bool)
    even with locked gates; it never enables anything.
    This helper never raises. Callers (options flow, admin service) treat a
    non-``None`` return value as a refusal.
    """
    if not isinstance(mapping, Mapping):
        return "invalid_mapping"
    ready = _m3_ready(gates)
    ready_m4 = _m4_ready(gates)
    ready_m5 = _m5_ready(gates)
    kill_switch_requested = False
    if KILL_SWITCH_FLAG in mapping:
        value = mapping[KILL_SWITCH_FLAG]
        if not isinstance(value, bool):
            return "invalid_type:{key}".format(key=KILL_SWITCH_FLAG)
        kill_switch_requested = value is True
    # Check auto_ignite first so the dedicated lock token is always returned.
    if "auto_ignite" in mapping:
        value = mapping["auto_ignite"]
        if not isinstance(value, bool):
            return "invalid_type:auto_ignite"
        if value:
            if kill_switch_requested:
                return "auto_ignite_kill_switch_active"
            if not ready_m5:
                return "auto_ignite_locked"
    if "observe" in mapping:
        value = mapping["observe"]
        if not isinstance(value, bool):
            return "invalid_type:observe"
        if not value and not ready:
            return "observe_locked"
    for key, value in mapping.items():
        if key not in FLAG_NAMES:
            return "unknown_flag:{key}".format(key=key)
        if key in ("auto_ignite", "observe", KILL_SWITCH_FLAG):
            continue
        if not isinstance(value, bool):
            return "invalid_type:{key}".format(key=key)
        if key in ACTIVE_CAPABILITIES:
            if not value:
                continue
            if key == "admin_planning":
                if ready_m4:
                    continue
                if ready:
                    return "capability_locked_until_m4:admin_planning"
                return "capability_locked_until_m3:admin_planning"
            if not ready:
                return "capability_locked_until_m3:{key}".format(key=key)
            continue
        if key in DEFERRED_CAPABILITIES:
            if value:
                return "capability_deferred_deadman"
            continue
        # Observation capability (alerts): true and false accepted.
    return None


__all__ = [
    "ACTIVE_CAPABILITIES",
    "DEFERRED_CAPABILITIES",
    "FLAG_NAMES",
    "KILL_SWITCH_FLAG",
    "NON_M0_CAPABILITIES",
    "OBSERVATION_CAPABILITIES",
    "M3_ALLOWED_CAPABILITIES",
    "M4_ALLOWED_CAPABILITIES",
    "M5_ALLOWED_CAPABILITIES",
    "CapabilityFlags",
    "default_flags",
    "from_options",
    "to_dict",
    "validate_flags",
]
