"""Pure M3-M5 gate model for Edilkamin Heat (no Home Assistant import).

Gates are the explicit safety prerequisites that must be closed before any M3
write capability can be enabled. In live runs the integration always uses
:func:`locked_gates` (no user option can unlock a gate). Only offline unit tests
may build an unlocked gate set with :func:`m3_unlocked_gates`,
:func:`m4_unlocked_gates` or the M5 test-only :func:`m5_unlocked_gates`.

M5 (``auto_ignite``) requires the M3 gates plus G-S3a, G-S3 and U1 resolved.
The firmware capability announcement is additionally checked at runtime from an
optional retained state field (absent announcement means locked). The module
stays Python 3.9 compatible and has no side effects.
"""
from __future__ import annotations

from dataclasses import dataclass, fields, replace
from typing import Any, Dict, List, Mapping

#: Ordered tuple of every gate field (frozen contract).
GATE_FIELDS = (
    "l0_go",
    "p0_firmware_closed",
    "g_s1",
    "g_s2",
    "g_s3a",
    "g_s3",
    "u1_resolved",
    "manual_contract_validated",
    "program_toggle_contract_validated",
    "reset_alarm_contract_validated",
    "m4_planning_validated",
)

#: Gates required before any M3 action may be attempted.
M3_REQUIRED_GATES = ("l0_go", "p0_firmware_closed", "g_s1", "g_s2")

#: Additional gates required before M5 ``auto_ignite`` can ever be attempted.
M5_REQUIRED_GATES = ("g_s3a", "g_s3", "u1_resolved")


@dataclass(frozen=True)
class GateStatus:
    """Immutable gate status; every gate defaults to closed (``False``)."""

    l0_go: bool = False
    p0_firmware_closed: bool = False
    g_s1: bool = False
    g_s2: bool = False
    g_s3a: bool = False
    g_s3: bool = False
    u1_resolved: bool = False
    manual_contract_validated: bool = False
    program_toggle_contract_validated: bool = False
    reset_alarm_contract_validated: bool = False
    m4_planning_validated: bool = False

    def m3_actions_ready(self) -> bool:
        """Return True only when all four M3 gates are closed."""
        return bool(
            self.l0_go
            and self.p0_firmware_closed
            and self.g_s1
            and self.g_s2
        )

    def m4_planning_ready(self) -> bool:
        """Return True only when M3 gates and M4 planning validation are ready."""
        return bool(self.m3_actions_ready() and self.m4_planning_validated is True)

    def auto_ignite_gates_ready(self) -> bool:
        """Return True only with M3 gates + G-S3a + G-S3 + U1 resolved.

        Default/live :func:`locked_gates` always returns ``False``; the M5
        helper :func:`m5_unlocked_gates` is test-only. The firmware capability
        announcement is checked separately from optional retained state.
        """
        return bool(
            self.m3_actions_ready()
            and self.g_s3a is True
            and self.g_s3 is True
            and self.u1_resolved is True
        )

    def to_dict(self) -> Dict[str, bool]:
        """Return a plain dict copy of all gate values."""
        return {name: bool(getattr(self, name)) for name in GATE_FIELDS}

    def lock_reasons(self) -> List[str]:
        """Return clear tokens for every closed gate (empty when all open)."""
        reasons: List[str] = []
        for name in GATE_FIELDS:
            if not bool(getattr(self, name)):
                reasons.append("gate_locked:{name}".format(name=name))
        return reasons


def locked_gates() -> GateStatus:
    """Return the live gate status: every gate closed."""
    return GateStatus()


def auto_ignite_gates_ready() -> bool:
    """Auto-ignition is never ready by default/live (module-level helper)."""
    return False


def m3_unlocked_gates(**overrides: Any) -> GateStatus:
    """Return test-only gates with the four M3 gates closed.

    Extension contract gates (manual/program/reset alarm), G-S3a/G-S3/U1 and
    the M4 planning gate stay closed unless explicitly overridden by a test.
    Overrides must use known gate names and strict booleans.
    """
    base: Dict[str, bool] = {name: False for name in GATE_FIELDS}
    for name in M3_REQUIRED_GATES:
        base[name] = True
    for name, value in overrides.items():
        if name not in GATE_FIELDS:
            raise ValueError("unknown_gate:{name}".format(name=name))
        if not isinstance(value, bool):
            raise ValueError("invalid_gate_type:{name}".format(name=name))
        base[name] = value
    return GateStatus(**base)


def m4_unlocked_gates(**overrides: Any) -> GateStatus:
    """Return test-only M4 gates (M3 gates + ``m4_planning_validated``).

    Never used in live runs: live setup always calls :func:`locked_gates`.
    Overrides must use known gate names and strict booleans.
    """
    combined: Dict[str, Any] = {"m4_planning_validated": True}
    combined.update(overrides)
    return m3_unlocked_gates(**combined)


def m5_unlocked_gates(**overrides: Any) -> GateStatus:
    """Return test-only M5 gates (M3 gates + G-S3a + G-S3 + U1 resolved).

    Never used in live runs: live setup always calls :func:`locked_gates`.
    The firmware capability announcement and the dedicated flag/confirmation
    are still required by the gateway, so these gates never unlock anything in
    production. Overrides must use known gate names and strict booleans.
    """
    combined: Dict[str, Any] = {
        "g_s3a": True,
        "g_s3": True,
        "u1_resolved": True,
    }
    combined.update(overrides)
    return m3_unlocked_gates(**combined)


def gate_status_from_mapping(mapping: Any) -> GateStatus:
    """Build a :class:`GateStatus` from a mapping using strict booleans.

    Only real ``True`` values open a gate; non-booleans (strings, integers,
    truthy objects) are treated as closed. Unknown keys are ignored. A
    non-mapping input yields the fully locked status. Never raises.
    """
    if not isinstance(mapping, Mapping):
        return locked_gates()
    values: Dict[str, bool] = {}
    for field_info in fields(GateStatus):
        name = field_info.name
        values[name] = mapping.get(name) is True
    return GateStatus(**values)


def replace_gates(gates: GateStatus, **overrides: bool) -> GateStatus:
    """Return a copy of ``gates`` with strict-boolean overrides applied."""
    for name, value in overrides.items():
        if name not in GATE_FIELDS:
            raise ValueError("unknown_gate:{name}".format(name=name))
        if not isinstance(value, bool):
            raise ValueError("invalid_gate_type:{name}".format(name=name))
    return replace(gates, **overrides)


__all__ = [
    "GATE_FIELDS",
    "M3_REQUIRED_GATES",
    "M5_REQUIRED_GATES",
    "GateStatus",
    "auto_ignite_gates_ready",
    "gate_status_from_mapping",
    "locked_gates",
    "m3_unlocked_gates",
    "m4_unlocked_gates",
    "m5_unlocked_gates",
    "replace_gates",
]
