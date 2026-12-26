"""Pure repair decisions + idempotent HA issue_registry glue (M1-M2).

Home Assistant is imported lazily only inside the async glue so the decision
functions can be unit-tested offline without Home Assistant (stdlib only).

Issues covered (5):
* ``firmware_below_min`` -- firmware older than ``MIN_FIRMWARE_VERSION``;
* ``contract_incompatible`` -- MQTT contract missing/incompatible;
* ``clock_invalid_persistent`` -- persistent invalid/stale stove clock;
* ``setup_error`` -- entry setup/runtime error;
* ``discovery_conflict`` -- legacy/discovery entities still coexisting (info);
* ``auto_ignite_u1_unresolved`` -- informative admin notice when an
  auto_ignite request was refused because U1 is unresolved (info).

Creation and deletion are idempotent and driven by the full decision set; no
repair flow is provided (simple non-fixable issues, HA 2026.12 compatible, no
deprecated ``issue_id``/``data`` flow arguments).
"""
from __future__ import annotations

import importlib
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional, Tuple

from .const import DOMAIN, MIN_FIRMWARE_VERSION

_LOGGER = logging.getLogger(__name__)

ISSUE_KEYS: Tuple[str, ...] = (
    "firmware_below_min",
    "contract_incompatible",
    "clock_invalid_persistent",
    "setup_error",
    "discovery_conflict",
    "auto_ignite_u1_unresolved",
)

#: Default persistent invalid-clock threshold (30 min, aligned with v2).
PERSISTENT_CLOCK_DELAY_S = 1800.0


@dataclass
class RepairIssue:
    """Pure description of one Home Assistant repair issue."""

    key: str
    issue_id: str
    translation_key: str
    severity: str = "warning"  # "info" | "warning" | "error"
    placeholders: Dict[str, Any] = field(default_factory=dict)
    data: Dict[str, Any] = field(default_factory=dict)
    is_fixable: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "issue_id": self.issue_id,
            "translation_key": self.translation_key,
            "severity": self.severity,
            "placeholders": dict(self.placeholders),
            "data": dict(self.data),
            "is_fixable": self.is_fixable,
        }


def issue_id_for(bridge_id: str, key: str) -> str:
    """Stable namespaced issue_id (one bridge = one namespace)."""
    return "{domain}_{bridge}_{key}".format(
        domain=DOMAIN, bridge=bridge_id, key=key
    )


def known_issue_ids(bridge_id: str) -> Tuple[str, ...]:
    return tuple(issue_id_for(bridge_id, key) for key in ISSUE_KEYS)


def _safe_error_text(value: Any) -> str:
    """Bound/sanitize a setup error string: never leak URLs or secrets."""
    if not isinstance(value, str) or not value.strip():
        return "runtime_error"
    text = value.strip()
    if len(text) > 120:
        text = text[:120] + "..."
    lowered = text.lower()
    if "://" in lowered or any(
        marker in lowered
        for marker in ("token", "password", "secret", "api_key", "apikey", "bearer")
    ):
        return "runtime_error"
    return text


def _parse_version_parts(value: str) -> Tuple[Tuple[int, ...], str]:
    text = value.strip()
    if text.lower().startswith("v"):
        text = text[1:]
    match = re.match(r"^(\d+(?:\.\d+)*)(.*)$", text)
    if not match:
        return (), text
    numbers = tuple(int(part) for part in match.group(1).split(".") if part.isdigit())
    suffix = match.group(2).lstrip("-_. ")
    return numbers, suffix


def is_firmware_below_min(
    firmware_version: Any,
    minimum: str = MIN_FIRMWARE_VERSION,
) -> bool:
    """Return True when a known firmware version is strictly below ``minimum``.

    Missing/empty/non-string input returns False (an unknown firmware is
    handled by the contract-incompatible issue or simply not flagged here).
    """
    if not isinstance(firmware_version, str) or not firmware_version.strip():
        return False
    candidate = firmware_version.strip()
    if candidate == minimum:
        return False
    cand_numbers, cand_suffix = _parse_version_parts(candidate)
    min_numbers, min_suffix = _parse_version_parts(minimum)
    if cand_numbers and min_numbers:
        if cand_numbers < min_numbers:
            return True
        if cand_numbers > min_numbers:
            return False
        # Same numeric version: compare suffix (e.g. schedRC1 < schedRC1f).
        return cand_suffix < min_suffix
    return candidate < minimum


def is_contract_incompatible(snapshot: Mapping[str, Any]) -> bool:
    """Return True when the snapshot reports an incompatible MQTT contract."""
    if not isinstance(snapshot, Mapping):
        return False
    if snapshot.get("contract_compatible") is False:
        return True
    if snapshot.get("compatible") is False:
        return True
    if snapshot.get("contract_incompatible") is True:
        return True
    return False


def is_clock_invalid_persistent(snapshot: Mapping[str, Any]) -> bool:
    """Return True when the stove clock has been persistently invalid/stale."""
    if not isinstance(snapshot, Mapping):
        return False
    if snapshot.get("clock_invalid_persistent") is True:
        return True
    if snapshot.get("time_invalid_persistent") is True:
        return True
    duration = snapshot.get("time_invalid_since_s")
    if isinstance(duration, (int, float)) and not isinstance(duration, bool):
        if duration >= PERSISTENT_CLOCK_DELAY_S:
            return True
    time_valid = snapshot.get("time_valid")
    invalid = time_valid is False or (
        isinstance(time_valid, str) and time_valid.strip().upper() == "OFF"
    )
    planner = snapshot.get("planner_state")
    stale_planner = isinstance(planner, str) and planner.strip() == "suspended:time_stale"
    # suspended:time_stale already means the clock is stale long enough for
    # the planner to suspend; it is a persistent clock issue by itself.
    if stale_planner:
        return True
    return bool(invalid) and bool(
        snapshot.get("time_invalid_persistent") is True
        or snapshot.get("clock_invalid_persistent") is True
        or snapshot.get("clock_stale") is True
    )


def has_setup_error(snapshot: Mapping[str, Any]) -> bool:
    if not isinstance(snapshot, Mapping):
        return False
    error = snapshot.get("setup_error")
    if isinstance(error, str):
        return bool(error.strip())
    if error is True:
        return True
    if snapshot.get("runtime_error") is True:
        return True
    return bool(snapshot.get("setup_failed") is True)


def has_discovery_conflict(snapshot: Mapping[str, Any]) -> bool:
    if not isinstance(snapshot, Mapping):
        return False
    if snapshot.get("discovery_conflict") is True:
        return True
    if snapshot.get("legacy_discovery_conflict") is True:
        return True
    count = snapshot.get("discovery_conflict_count")
    if isinstance(count, int) and not isinstance(count, bool) and count > 0:
        return True
    return False


def has_auto_ignite_u1_unresolved(snapshot: Mapping[str, Any]) -> bool:
    """Return True when an auto_ignite request was refused for unresolved U1."""
    if not isinstance(snapshot, Mapping):
        return False
    if snapshot.get("auto_ignite_u1_unresolved") is True:
        return True
    reason = snapshot.get("auto_ignite_last_refusal_reason")
    return isinstance(reason, str) and reason.strip() in (
        "u1_unresolved",
        "rejected:u1_unresolved",
    )


def compute_repair_decisions(
    bridge_id: str,
    snapshot: Mapping[str, Any],
    minimum_firmware: str = MIN_FIRMWARE_VERSION,
) -> List[RepairIssue]:
    """Pure decision function returning the exact set of desired issues."""
    snapshot = snapshot if isinstance(snapshot, Mapping) else {}
    issues: List[RepairIssue] = []
    firmware = snapshot.get("firmware_version")
    if firmware is None:
        firmware = snapshot.get("firmware")
    if is_firmware_below_min(firmware, minimum_firmware):
        issues.append(
            RepairIssue(
                key="firmware_below_min",
                issue_id=issue_id_for(bridge_id, "firmware_below_min"),
                translation_key="firmware_below_min",
                severity="warning",
                placeholders={
                    "firmware": str(firmware),
                    "minimum": str(minimum_firmware),
                },
                data={"firmware_version": str(firmware)},
            )
        )
    if is_contract_incompatible(snapshot):
        issues.append(
            RepairIssue(
                key="contract_incompatible",
                issue_id=issue_id_for(bridge_id, "contract_incompatible"),
                translation_key="contract_incompatible",
                severity="error",
                data={},
            )
        )
    if is_clock_invalid_persistent(snapshot):
        issues.append(
            RepairIssue(
                key="clock_invalid_persistent",
                issue_id=issue_id_for(bridge_id, "clock_invalid_persistent"),
                translation_key="clock_invalid_persistent",
                severity="warning",
                data={
                    "time_valid": snapshot.get("time_valid"),
                    "planner_state": snapshot.get("planner_state"),
                },
            )
        )
    if has_setup_error(snapshot):
        error = snapshot.get("setup_error")
        issues.append(
            RepairIssue(
                key="setup_error",
                issue_id=issue_id_for(bridge_id, "setup_error"),
                translation_key="setup_error",
                severity="error",
                placeholders={"error": _safe_error_text(error)},
                data={},
            )
        )
    if has_discovery_conflict(snapshot):
        issues.append(
            RepairIssue(
                key="discovery_conflict",
                issue_id=issue_id_for(bridge_id, "discovery_conflict"),
                translation_key="discovery_conflict",
                severity="info",
                data={},
            )
        )
    if has_auto_ignite_u1_unresolved(snapshot):
        issues.append(
            RepairIssue(
                key="auto_ignite_u1_unresolved",
                issue_id=issue_id_for(bridge_id, "auto_ignite_u1_unresolved"),
                translation_key="auto_ignite_u1_unresolved",
                severity="info",
                data={
                    "reason": str(
                        snapshot.get("auto_ignite_last_refusal_reason")
                        or "u1_unresolved"
                    )[:80]
                },
            )
        )
    return issues


#: Aliases for callers/tests.
evaluate_repairs = compute_repair_decisions
repair_decisions = compute_repair_decisions


async def async_sync_repairs(
    hass: Any,
    entry: Any,
    snapshot: Mapping[str, Any],
    bridge_id: Optional[str] = None,
) -> List[RepairIssue]:
    """Idempotently create/delete HA repairs matching the decision set.

    Never raises; silently no-ops when the issue registry API is unavailable.
    """
    runtime = getattr(entry, "runtime_data", None)
    if bridge_id is None:
        bridge_id = getattr(runtime, "bridge_id", None)
    if bridge_id is None:
        data = getattr(entry, "data", {}) or {}
        bridge_id = str(data.get("bridge_id") or "unknown")
    try:
        issues = compute_repair_decisions(bridge_id, snapshot)
    except Exception:
        _LOGGER.debug("Repair decision computation failed", exc_info=True)
        return []
    try:
        ir = importlib.import_module("homeassistant.helpers.issue_registry")
    except Exception:  # pragma: no cover - older HA / pure test context
        return issues
    if not hasattr(ir, "async_create_issue"):
        return issues
    desired = {issue.issue_id: issue for issue in issues}
    severities = getattr(ir, "IssueSeverity", None)
    for issue in issues:
        try:
            severity = None
            if severities is not None:
                severity = getattr(
                    severities,
                    issue.severity.upper(),
                    getattr(severities, "WARNING", None),
                )
            try:
                ir.async_create_issue(
                    hass,
                    DOMAIN,
                    issue.issue_id,
                    is_fixable=False,
                    is_persistent=False,
                    severity=severity,
                    translation_key=issue.translation_key,
                    translation_placeholders=dict(issue.placeholders),
                )
            except TypeError:
                ir.async_create_issue(
                    hass,
                    DOMAIN,
                    issue.issue_id,
                    is_fixable=False,
                    severity=severity,
                    translation_key=issue.translation_key,
                    translation_placeholders=dict(issue.placeholders),
                )
        except Exception:
            _LOGGER.debug("Create repair issue failed", exc_info=True)
    # Delete stale issues of our namespace that are no longer desired.
    for known_id in known_issue_ids(bridge_id):
        if known_id in desired:
            continue
        try:
            if hasattr(ir, "async_delete_issue"):
                ir.async_delete_issue(hass, DOMAIN, known_id)
        except Exception:
            _LOGGER.debug("Delete repair issue failed", exc_info=True)
    return issues


async def async_delete_bridge_issues(hass: Any, bridge_id: str) -> None:
    """Delete every repair issue of one bridge namespace (best effort, unload)."""
    try:
        ir = importlib.import_module("homeassistant.helpers.issue_registry")
    except Exception:
        return
    remover = getattr(ir, "async_delete_issue", None)
    if not callable(remover):
        return
    for issue_id in known_issue_ids(bridge_id):
        try:
            remover(hass, DOMAIN, issue_id)
        except Exception:
            _LOGGER.debug("Delete repair issue failed", exc_info=True)


__all__ = [
    "ISSUE_KEYS",
    "PERSISTENT_CLOCK_DELAY_S",
    "RepairIssue",
    "async_delete_bridge_issues",
    "async_sync_repairs",
    "has_auto_ignite_u1_unresolved",
    "compute_repair_decisions",
    "evaluate_repairs",
    "has_discovery_conflict",
    "has_setup_error",
    "is_clock_invalid_persistent",
    "is_contract_incompatible",
    "is_firmware_below_min",
    "issue_id_for",
    "known_issue_ids",
    "repair_decisions",
]
