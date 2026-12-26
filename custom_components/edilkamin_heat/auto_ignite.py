"""Pure M5 ``auto_ignite`` helpers for Edilkamin Heat (no Home Assistant).

This module centralises the M5 gating helpers that are shared by the
coordinator, the gateway, the command services, diagnostics and the read-only
entities:

* tolerant extraction of optional firmware announcements from the retained
  ``planner/diag/state`` JSON payload (capability ``auto_ignite`` and U1
  resolution). Absent or non-boolean announcements are always false (fail
  closed); the frozen 18-topic MQTT contract is never changed;
* lock reason computation;
* FR/EN refusal messages, including the firmware token
  ``rejected:u1_unresolved`` which must never be mapped to a success;
* bounded read-only helpers for the daily ignition counter.

The module stays Python 3.9 compatible and has no side effects.
"""
from __future__ import annotations

import time
from typing import Any, Dict, Mapping, Optional

from .protocol import parse_iso_offset

#: Firmware planner budget: at most one automatic ignition per day.
MAX_IGNITIONS_PER_DAY = 1

#: Explicit refusal tokens (never success tokens).
AUTO_IGNITE_LOCKED = "auto_ignite_locked"
CAPABILITY_LOCKED_UNTIL_M5 = "capability_locked_until_m5"
FIRMWARE_CAPABILITY_MISSING = "firmware_capability_missing"
U1_UNRESOLVED = "u1_unresolved"
KILL_SWITCH_ACTIVE = "auto_ignite_kill_switch_active"
CAPABILITY_DISABLED = "capability_disabled:auto_ignite"
REJECTED_U1_UNRESOLVED = "rejected:u1_unresolved"
DIAG_PROVENANCE_UNVERIFIED = "firmware_diag_unverified"
NOOP_LOCAL_FIRMWARE_UNCHANGED = "noop_local_firmware_unchanged"

#: Maximum age of the retained firmware diagnostic announcement (seconds).
DIAG_MAX_AGE_S = 120.0
#: Supported firmware marker required for the diagnostic provenance.
SUPPORTED_FIRMWARE_MARKER = "schedRC"

_DIAG_TIME_KEYS = ("diag_at", "at", "updated_at", "timestamp")
_DIAG_FIRMWARE_KEYS = ("firmware_version", "fw_version", "firmware")

#: Capability flag name dedicated to the local emergency kill-switch.
KILL_SWITCH_FLAG = "auto_ignite_kill_switch"

#: Optional fields tolerated on ``planner/diag/state`` (frozen contract kept).
_CAPABILITY_KEYS = (
    "auto_ignite_capability",
    "auto_ignite_capable",
    "auto_ignite_supported",
)
_NESTED_CAPABILITY_KEYS = (
    "auto_ignite",
    "auto_ignite_allowed",
    "auto_ignite_capability",
)
_U1_KEYS = (
    "u1_resolved",
    "planner_u12_resolved",
    "u12_resolved",
    "u1_12_resolved",
)


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def extract_auto_ignite_firmware_state(diag: Any) -> Dict[str, bool]:
    """Extract optional firmware announcements from ``planner/diag/state``.

    Only strict booleans ``True`` count as an explicit announcement. Any
    absent, false, malformed or unknown field is treated as false (locked).
    Never raises.
    """
    payload = _mapping(diag)
    capability = False
    for key in _CAPABILITY_KEYS:
        if payload.get(key) is True:
            capability = True
            break
    capabilities = payload.get("capabilities")
    if isinstance(capabilities, Mapping):
        for key in _NESTED_CAPABILITY_KEYS:
            if capabilities.get(key) is True:
                capability = True
                break
    u1_resolved = False
    for key in _U1_KEYS:
        if payload.get(key) is True:
            u1_resolved = True
            break
    u1_obj = payload.get("u1")
    if isinstance(u1_obj, Mapping) and u1_obj.get("resolved") is True:
        u1_resolved = True
    return {
        "auto_ignite_capability": capability,
        "u1_resolved": u1_resolved,
    }


def _now_epoch(now: Any = None) -> float:
    if now is None:
        return time.time()
    if hasattr(now, "timestamp"):
        try:
            return float(now.timestamp())
        except Exception:
            return time.time()
    try:
        value = float(now)
    except (TypeError, ValueError, OverflowError):
        return time.time()
    return value


def _version_supported(value: Any) -> bool:
    return isinstance(value, str) and SUPPORTED_FIRMWARE_MARKER in value


def parse_auto_ignite_diag(
    diag: Any,
    *,
    now: Any = None,
    max_age_s: float = DIAG_MAX_AGE_S,
    firmware_version: Any = None,
) -> Dict[str, Any]:
    """Parse optional firmware announcements with provenance and freshness.

    Fail-closed: capability/U1 are only trusted when the diagnostic payload
    carries a valid offset-aware timestamp at most ``max_age_s`` old and a
    supported firmware marker (in the payload or via ``firmware_version``).
    Absent/malformed/stale/unsupported provenance yields ``diag_fresh=False``
    and reasons, never a silent acceptance. Never raises.
    """
    payload = _mapping(diag)
    raw = extract_auto_ignite_firmware_state(payload)
    result: Dict[str, Any] = {
        "auto_ignite_capability": False,
        "u1_resolved": False,
        "announced_auto_ignite_capability": bool(
            raw.get("auto_ignite_capability")
        ),
        "announced_u1_resolved": bool(raw.get("u1_resolved")),
        "diag_fresh": False,
        "diag_provenance": "invalid_diag",
        "diag_age_s": None,
        "diag_at": None,
        "firmware_supported": False,
        "firmware_version": None,
    }
    if not isinstance(diag, Mapping):
        return result
    # 1) Timestamp provenance (strict offset-aware ISO, fail-closed if absent).
    timestamp_value: Any = None
    for key in _DIAG_TIME_KEYS:
        if key in payload and payload.get(key) not in (None, ""):
            timestamp_value = payload.get(key)
            break
    if timestamp_value is None:
        result["diag_provenance"] = "missing_timestamp"
        return result
    parsed_at = parse_iso_offset(timestamp_value)
    if parsed_at is None:
        result["diag_provenance"] = "invalid_timestamp"
        return result
    try:
        at_epoch = parsed_at.timestamp()
        reference = _now_epoch(now)
        age = reference - at_epoch
        limit = float(max_age_s)
    except (TypeError, ValueError, OverflowError, OSError):
        result["diag_provenance"] = "invalid_timestamp"
        return result
    if age < 0:
        age = 0.0
    result["diag_at"] = str(timestamp_value)
    result["diag_age_s"] = round(age, 3)
    if limit <= 0 or age > limit:
        result["diag_provenance"] = "stale_diag"
        return result
    # 2) Firmware version/marker provenance.
    version_value: Any = None
    for key in _DIAG_FIRMWARE_KEYS:
        if key in payload and payload.get(key) not in (None, ""):
            version_value = payload.get(key)
            break
    if version_value is None:
        version_value = firmware_version
    if version_value is None or (isinstance(version_value, str) and not version_value.strip()):
        result["diag_provenance"] = "missing_firmware_version"
        return result
    if not _version_supported(version_value):
        result["diag_provenance"] = "unsupported_firmware"
        result["firmware_version"] = str(version_value)
        return result
    result["firmware_supported"] = True
    result["firmware_version"] = str(version_value)
    # Provenance verified: only now trust the announced capability/U1 fields.
    result["auto_ignite_capability"] = bool(raw.get("auto_ignite_capability"))
    result["u1_resolved"] = bool(raw.get("u1_resolved"))
    result["diag_fresh"] = True
    result["diag_provenance"] = "ok"
    return result


def extract_ignition_count_today(diag: Any) -> Optional[int]:
    """Return the firmware daily ignition counter (read-only) or ``None``."""
    payload = _mapping(diag)
    value = payload.get("ignition_count_today")
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 0:
        return None
    return value


def _strict_bool(value: Any) -> bool:
    return value is True


def _gates_m5_ready(gates: Any) -> bool:
    if gates is None:
        return False
    method = getattr(gates, "auto_ignite_gates_ready", None)
    if not callable(method):
        return False
    try:
        return method() is True
    except Exception:  # pragma: no cover - defensive against odd gate objects
        return False


def _m3_ready(gates: Any) -> bool:
    if gates is None:
        return False
    method = getattr(gates, "m3_actions_ready", None)
    if not callable(method):
        return False
    try:
        return method() is True
    except Exception:  # pragma: no cover
        return False


def auto_ignite_gate_lock_reason(gates: Any) -> Optional[str]:
    """Return the gate lock token for M5 or ``None`` when M5 gates are ready."""
    if _gates_m5_ready(gates):
        return None
    if not _m3_ready(gates):
        return AUTO_IGNITE_LOCKED
    g_s3a = getattr(gates, "g_s3a", False) is True
    g_s3 = getattr(gates, "g_s3", False) is True
    if g_s3a and g_s3:
        # Both G-S3a and G-S3 are open: only U1 still blocks.
        return U1_UNRESOLVED
    if g_s3a or g_s3:
        return CAPABILITY_LOCKED_UNTIL_M5
    # Default/live and M3/M4 gates only keep the historical lock token so the
    # M3/M4 negative tests remain unchanged (auto_ignite_locked).
    return AUTO_IGNITE_LOCKED


def auto_ignite_lock_reason(
    gates: Any = None,
    flags: Any = None,
    snapshot: Any = None,
) -> Optional[str]:
    """Return the first explicit reason why ``auto_ignite=true`` is locked.

    Fail closed: an absent or malformed object yields a lock token, never
    ``None``. In live runs (``locked_gates()``, ``observe=True``) the token is
    always ``auto_ignite_locked``.
    """
    gate_reason = auto_ignite_gate_lock_reason(gates)
    if gate_reason is not None:
        return gate_reason
    snap = _mapping(snapshot)
    if _strict_bool(getattr(flags, KILL_SWITCH_FLAG, False)) or _strict_bool(
        snap.get("auto_ignite_kill_switch")
    ):
        return KILL_SWITCH_ACTIVE
    if flags is not None and bool(getattr(flags, "observe", True)):
        return "observe_read_only"
    if flags is None or not _strict_bool(getattr(flags, "auto_ignite", False)):
        return CAPABILITY_DISABLED
    if snap.get("diag_fresh") is not True:
        return DIAG_PROVENANCE_UNVERIFIED
    if snap.get("diag_provenance") != "ok":
        return DIAG_PROVENANCE_UNVERIFIED
    if snap.get("u1_resolved") is not True:
        return U1_UNRESOLVED
    if snap.get("auto_ignite_capability") is not True:
        return FIRMWARE_CAPABILITY_MISSING
    mode = snap.get("authority_mode")
    if isinstance(mode, Mapping):
        mode = mode.get("mode")
    if isinstance(mode, str):
        mode = mode.strip().lower()
    if mode == "shadow":
        return "shadow_read_only"
    if mode == "ha":
        return "authority_ha"
    if mode != "esp":
        return "authority_not_esp"
    return None


#: Explicit refusal messages, FR and EN. Never contains a success message.
_REFUSAL_MESSAGES: Dict[str, Dict[str, str]] = {
    "fr": {
        "auto_ignite_locked": (
            "Allumage automatique verrouillé (gates M5 non levées) : aucune "
            "publication."
        ),
        "capability_locked_until_m5": (
            "Allumage automatique verrouillé jusqu'à la fin des gates M5 "
            "(G-S3a, G-S3, U1) : aucune publication."
        ),
        "firmware_capability_missing": (
            "Le firmware n'annonce pas explicitement la capacité auto_ignite : "
            "allumage automatique refusé."
        ),
        "u1_unresolved": (
            "U1 n'est pas résolu : allumage automatique refusé (politique "
            "conservatrice)."
        ),
        "rejected:u1_unresolved": (
            "Refusé par le poêle : U1 non résolu (rejected:u1_unresolved). "
            "Aucun nouvel essai."
        ),
        "auto_ignite_kill_switch_active": (
            "Coupure d'urgence auto_ignite active : demande d'allumage "
            "automatique bloquée."
        ),
        "firmware_diag_unverified": (
            "Diagnostic firmware absent, périmé ou provenance non vérifiée : "
            "capacité auto_ignite non retenue (aucune publication)."
        ),
        "noop_local_firmware_unchanged": (
            "Aucune extinction publiée : demande locale sans effet, firmware "
            "inchangé."
        ),
        "capability_disabled:auto_ignite": (
            "Capacité auto_ignite désactivée : aucune publication."
        ),
        "confirm_required": "Confirmation forte explicite requise (deux temps).",
        "role_forbidden": "Action réservée à un administrateur authentifié.",
        "observe_read_only": "Mode observation : aucune écriture.",
        "shadow_read_only": "Autorité shadow : aucune écriture.",
        "authority_ha": "Autorité HA refusée : autorité ESP requise.",
        "authority_not_esp": "Autorité ESP requise.",
        "command_in_flight": "Une commande est déjà en vol : réessayez plus tard.",
        "command_uncertain_locked": (
            "Commande précédente incertaine : verrouillé, aucun renvoi."
        ),
        "bridge_offline": "Pont hors ligne : aucune publication.",
        "stale_state": "État non frais : aucune publication.",
        "stove_unreachable": "Poêle injoignable : aucune publication.",
        "safe_active": "Mode safe actif : allumage automatique refusé.",
        "alarm_active": "Alarme active : allumage automatique refusé.",
        "uncertain": "État incertain : allumage automatique refusé.",
        "suspended": "Planner suspendu : allumage automatique refusé.",
        "maintenance_active": "Maintenance active : allumage automatique refusé.",
        "time_invalid": "Heure invalide : allumage automatique refusé.",
        "schedule_invalid": "Planning invalide : allumage automatique refusé.",
        "invalid_params": "Paramètres invalides.",
        "uncertain_timeout": (
            "Commande non confirmée (incertain verrouillé) : aucun nouvel essai."
        ),
        "publish_failed": "Publication impossible : aucun nouvel essai.",
    },
    "en": {
        "auto_ignite_locked": (
            "Automatic ignition locked (M5 gates not ready): nothing published."
        ),
        "capability_locked_until_m5": (
            "Automatic ignition locked until M5 gates complete (G-S3a, G-S3, "
            "U1): nothing published."
        ),
        "firmware_capability_missing": (
            "The firmware does not explicitly announce the auto_ignite "
            "capability: automatic ignition refused."
        ),
        "u1_unresolved": (
            "U1 is not resolved: automatic ignition refused (conservative policy)."
        ),
        "rejected:u1_unresolved": (
            "Rejected by the stove: U1 unresolved (rejected:u1_unresolved). "
            "No retry."
        ),
        "auto_ignite_kill_switch_active": (
            "auto_ignite emergency kill-switch active: automatic ignition "
            "request blocked."
        ),
        "firmware_diag_unverified": (
            "Firmware diagnostic missing, stale or unverified provenance: "
            "auto_ignite capability not trusted (nothing published)."
        ),
        "noop_local_firmware_unchanged": (
            "Nothing switched off: local request has no effect, firmware "
            "unchanged."
        ),
        "capability_disabled:auto_ignite": (
            "auto_ignite capability disabled: nothing published."
        ),
        "confirm_required": "Explicit strong confirmation required (two-step).",
        "role_forbidden": "Action reserved to an authenticated administrator.",
        "observe_read_only": "Observation mode: read-only.",
        "shadow_read_only": "Shadow authority: read-only.",
        "authority_ha": "HA authority refused: ESP authority required.",
        "authority_not_esp": "ESP authority required.",
        "command_in_flight": "A command is already in flight: try again later.",
        "command_uncertain_locked": (
            "Previous command uncertain: locked, no resend."
        ),
        "bridge_offline": "Bridge offline: nothing published.",
        "stale_state": "State not fresh: nothing published.",
        "stove_unreachable": "Stove unreachable: nothing published.",
        "safe_active": "Safe mode active: automatic ignition refused.",
        "alarm_active": "Alarm active: automatic ignition refused.",
        "uncertain": "Uncertain state: automatic ignition refused.",
        "suspended": "Planner suspended: automatic ignition refused.",
        "maintenance_active": "Maintenance active: automatic ignition refused.",
        "time_invalid": "Invalid clock: automatic ignition refused.",
        "schedule_invalid": "Invalid schedule: automatic ignition refused.",
        "invalid_params": "Invalid parameters.",
        "uncertain_timeout": (
            "Command not confirmed (uncertain lock): no retry."
        ),
        "publish_failed": "Publication failed: no retry.",
    },
}


def auto_ignite_refusal_message(token: Any, language: str = "fr") -> str:
    """Return a clear FR/EN refusal message for an auto_ignite token.

    ``rejected:*`` tokens (notably ``rejected:u1_unresolved``) are always
    mapped to an explicit refusal, never to a success. Unknown tokens fall
    back to a generic refusal that still includes the bounded token.
    """
    lang = "en" if isinstance(language, str) and language.lower().startswith("en") else "fr"
    table = _REFUSAL_MESSAGES[lang]
    raw = token if isinstance(token, str) else ""
    token_text = raw.strip()
    if not token_text:
        token_text = "refused"
    if token_text in table:
        return table[token_text]
    lower_token = token_text.lower()
    if lower_token == "rejected:u1_unresolved":
        return table["rejected:u1_unresolved"]
    if lower_token.startswith("rejected:"):
        if lang == "fr":
            return "Refusé par le poêle : {token}. Aucun nouvel essai.".format(
                token=token_text
            )
        return "Rejected by the stove: {token}. No retry.".format(token=token_text)
    if lang == "fr":
        return "Allumage automatique refusé : {token}.".format(token=token_text)
    return "Automatic ignition refused: {token}.".format(token=token_text)


def auto_ignite_diagnostic_view(
    gates: Any = None,
    flags: Any = None,
    snapshot: Any = None,
    diag_state: Any = None,
    *,
    now: Any = None,
    firmware_version: Any = None,
) -> Dict[str, Any]:
    """Build the bounded, secret-free M5 read-only view for diagnostics/UI.

    Distinguishes raw firmware state (with fresh/stale proof), effective
    integration authorisation (gates + flag + capability + U1 + diag freshness
    + kill-switch + observe) and local kill-switch state. Never claims the
    firmware is false without a fresh ``authority/state.auto_ignite is false``.
    """
    snapshot_map = _mapping(snapshot)
    if "diag_fresh" in snapshot_map:
        diag_fresh = snapshot_map.get("diag_fresh") is True
        diag_provenance = str(snapshot_map.get("diag_provenance") or "")
        diag_age_s = snapshot_map.get("diag_age_s")
        diag_version_ok = bool(
            snapshot_map.get("firmware_supported") is True
            or diag_fresh
        )
        announced_capability = bool(
            snapshot_map.get("auto_ignite_capability") is True
        )
        announced_u1 = bool(snapshot_map.get("u1_resolved") is True)
    else:
        parsed = parse_auto_ignite_diag(
            diag_state,
            now=now,
            firmware_version=firmware_version,
        )
        diag_fresh = bool(parsed.get("diag_fresh"))
        diag_provenance = str(parsed.get("diag_provenance") or "")
        diag_age_s = parsed.get("diag_age_s")
        diag_version_ok = bool(parsed.get("firmware_supported"))
        announced_capability = bool(
            parsed.get("announced_auto_ignite_capability")
        )
        announced_u1 = bool(parsed.get("announced_u1_resolved"))
        if snapshot_map.get("auto_ignite_capability") is True:
            announced_capability = True
        if snapshot_map.get("u1_resolved") is True:
            announced_u1 = True
    capability = bool(announced_capability and diag_fresh)
    u1_resolved = bool(announced_u1 and diag_fresh)
    kill_switch = bool(
        (flags is not None and _strict_bool(getattr(flags, KILL_SWITCH_FLAG, False)))
        or snapshot_map.get("auto_ignite_kill_switch") is True
    )
    gate_ready = _gates_m5_ready(gates)
    reason = auto_ignite_lock_reason(gates, flags, snapshot_map)
    authority_state = _mapping(snapshot_map.get("authority_state"))
    current = authority_state.get("auto_ignite")
    current_bool = current if isinstance(current, bool) else None
    snapshot_fresh = bool(
        snapshot_map.get("fresh") is True
        and snapshot_map.get("stale") is not True
        and snapshot_map.get("bridge_online") is True
    )
    current_firmware_fresh = bool(current_bool is not None and snapshot_fresh)
    firmware_confirmed_false = bool(
        current_firmware_fresh and current_bool is False
    )
    if not kill_switch:
        kill_state = "inactive"
    elif firmware_confirmed_false:
        kill_state = "active_firmware_confirmed_false"
    else:
        kill_state = "active_firmware_unconfirmed"
    flag_enabled = bool(
        flags is not None and _strict_bool(getattr(flags, "auto_ignite", False))
    )
    mode = snapshot_map.get("authority_mode")
    if isinstance(mode, Mapping):
        mode = mode.get("mode")
    if isinstance(mode, str):
        mode = mode.strip().lower()
    effective = bool(
        gate_ready
        and flag_enabled
        and not kill_switch
        and capability
        and u1_resolved
        and diag_fresh
        and snapshot_fresh
        and mode == "esp"
        and not (flags is not None and bool(getattr(flags, "observe", True)))
    )
    return {
        "locked": not gate_ready or reason is not None,
        "gates_ready": gate_ready,
        "reason": reason,
        "lock_reason": reason,
        "flag": flag_enabled,
        "kill_switch_active": kill_switch,
        "kill_switch_state": kill_state,
        "kill_switch_firmware_confirmed_false": firmware_confirmed_false,
        "observe": bool(getattr(flags, "observe", True)) if flags is not None else True,
        "diag_fresh": diag_fresh,
        "diag_provenance": diag_provenance,
        "diag_age_s": diag_age_s,
        "firmware_version_supported": diag_version_ok,
        "firmware_capability_announced": announced_capability,
        "firmware_capability": capability,
        "auto_ignite_capability": capability,
        "u1_resolved_announced": announced_u1,
        "u1_resolved": u1_resolved,
        "current_auto_ignite": current_bool,
        "current_firmware_auto_ignite": current_bool,
        "current_firmware_auto_ignite_fresh": current_firmware_fresh,
        "current_firmware_auto_ignite_stale": not current_firmware_fresh,
        "firmware_auto_ignite_confirmed_false": firmware_confirmed_false,
        "effective_auto_ignite": effective,
        "ignition_count_today": extract_ignition_count_today(diag_state),
        "max_ignitions_per_day": MAX_IGNITIONS_PER_DAY,
        "retroactive_ignition": False,
        "immediate_ignition_on_enable": False,
        "no_retry": True,
    }

__all__ = [
    "AUTO_IGNITE_LOCKED",
    "CAPABILITY_DISABLED",
    "CAPABILITY_LOCKED_UNTIL_M5",
    "DIAG_MAX_AGE_S",
    "DIAG_PROVENANCE_UNVERIFIED",
    "FIRMWARE_CAPABILITY_MISSING",
    "KILL_SWITCH_ACTIVE",
    "KILL_SWITCH_FLAG",
    "MAX_IGNITIONS_PER_DAY",
    "NOOP_LOCAL_FIRMWARE_UNCHANGED",
    "REJECTED_U1_UNRESOLVED",
    "SUPPORTED_FIRMWARE_MARKER",
    "U1_UNRESOLVED",
    "auto_ignite_diagnostic_view",
    "auto_ignite_gate_lock_reason",
    "auto_ignite_lock_reason",
    "auto_ignite_refusal_message",
    "extract_auto_ignite_firmware_state",
    "extract_ignition_count_today",
    "parse_auto_ignite_diag",
]
