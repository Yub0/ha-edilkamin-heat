"""Pure capability flags for the Edilkamin Heat integration (M1-M4).

Safe by construction: Home Assistant is never imported so this module can be
tested offline. ``auto_ignite=False`` is always forced; in live runs the M3
gates are locked, so ``observe=True`` and every active capability stays False.

M3 split (actions coded behind flags and gates, offline only):

* Observation capability (``OBSERVATION_CAPABILITIES``) — ``alerts`` only.
* Active capabilities (``ACTIVE_CAPABILITIES``) — ``parent_actions``,
  ``admin_planning``, ``safe_reset_admin`` — are refused with the explicit
  token ``capability_locked_until_m3:<key>`` when no unlocked gate object is
  supplied. ``admin_planning`` additionally stays refused with
  ``capability_locked_until_m4:admin_planning`` when the M3 gates are ready.
* With ready M3 gates, ``parent_actions=True``, ``safe_reset_admin=True`` and
  ``observe=False`` are accepted by :func:`validate_flags`; ``deadman=True``
  remains refused (``capability_deferred_deadman``) and ``auto_ignite=True``
  is always refused (``auto_ignite_locked``).
* :func:`from_options` with locked/no gates keeps the M1-M2 clamping behavior;
  with ready M3 gates it reflects strict booleans for ``observe``,
  ``parent_actions``, ``safe_reset_admin`` and ``alerts`` while keeping
  ``admin_planning``, ``deadman`` and ``auto_ignite`` at False.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Tuple

#: Ordered tuple of the seven capability flag names.
FLAG_NAMES = (
    "observe",
    "alerts",
    "parent_actions",
    "admin_planning",
    "deadman",
    "safe_reset_admin",
    "auto_ignite",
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

#: Backwards-compatible alias (M0 name): capabilities that are not available
#: in the current phase. Kept for callers/tests importing the old constant.
NON_M0_CAPABILITIES: Tuple[str, ...] = ACTIVE_CAPABILITIES + DEFERRED_CAPABILITIES

#: Capabilities allowed by ready M3 gates (admin_planning stays M4).
M3_ALLOWED_CAPABILITIES: Tuple[str, ...] = ("parent_actions", "safe_reset_admin")

#: Capabilities allowed only when M4 gates are ready (M3 + m4_planning_validated).
M4_ALLOWED_CAPABILITIES: Tuple[str, ...] = ("admin_planning",)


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

    def to_dict(self) -> Dict[str, bool]:
        """Return a plain dict copy of the flags (safe to mutate)."""
        return {name: bool(getattr(self, name)) for name in FLAG_NAMES}


def default_flags() -> CapabilityFlags:
    """Return a fresh ``CapabilityFlags`` with safe defaults.

    ``alerts`` defaults to False in the flags object (the entry enables it via
    options); ``deadman`` defaults to False and is deferred out of M1-M2;
    every active capability and ``auto_ignite`` default to False.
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


def from_options(
    mapping: Optional[Mapping[str, Any]],
    gates: Any = None,
) -> CapabilityFlags:
    """Build flags from raw options with safe invariants.

    Without ready M3 gates (live default / no ``gates`` argument):

    * Non-mapping input is tolerated as defaults.
    * ``observe`` is forced to ``True``.
    * Active capabilities and ``deadman`` are forced to ``False``.
    * ``alerts`` only accepts a strict boolean.

    With ready M3 gates:

    * ``observe``, ``parent_actions``, ``safe_reset_admin`` and ``alerts``
      reflect strict booleans from the mapping (``observe`` defaults True).
    * ``admin_planning`` (M4), ``deadman`` (deferred) and ``auto_ignite``
      remain forced to ``False``.
    """
    result = default_flags()
    ready = _m3_ready(gates)
    ready_m4 = _m4_ready(gates)
    if isinstance(mapping, Mapping):
        for name in OBSERVATION_CAPABILITIES:
            if name in mapping:
                setattr(result, name, _strict_bool(mapping[name]))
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
    if not ready:
        result.observe = True
        for name in ("parent_actions", "safe_reset_admin"):
            setattr(result, name, False)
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
    * ``"auto_ignite_locked"`` -- ``auto_ignite=True`` is always forbidden;
    * ``"observe_locked"`` -- ``observe=False`` forbidden without ready gates;
    * ``"capability_locked_until_m3:<key>"`` -- active capability enabled
      without ready M3 gates;
    * ``"capability_locked_until_m4:admin_planning"`` -- ``admin_planning``
      stays locked until M4 even with ready M3 gates;
    * ``"capability_deferred_deadman"`` -- ``deadman=True`` descoped.

    This helper never raises. Callers (options flow, admin service) treat a
    non-``None`` return value as a refusal.
    """
    if not isinstance(mapping, Mapping):
        return "invalid_mapping"
    ready = _m3_ready(gates)
    ready_m4 = _m4_ready(gates)
    # Check auto_ignite first so the dedicated lock token is always returned.
    if "auto_ignite" in mapping:
        value = mapping["auto_ignite"]
        if not isinstance(value, bool):
            return "invalid_type:auto_ignite"
        if value:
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
        if key in ("auto_ignite", "observe"):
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
    "NON_M0_CAPABILITIES",
    "OBSERVATION_CAPABILITIES",
    "M3_ALLOWED_CAPABILITIES",
    "M4_ALLOWED_CAPABILITIES",
    "CapabilityFlags",
    "default_flags",
    "from_options",
    "to_dict",
    "validate_flags",
]
