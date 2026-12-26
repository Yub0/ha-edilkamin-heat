"""Pure alert engine for Edilkamin Heat (M1-M2 observation, 0 publish).

No Home Assistant imports, Python 3.9 compatible, testable with ``unittest``.
The engine only produces :class:`AlertEvent` objects; the transport (journal,
persistent notification, and a push-notify path gated behind ``observe=False``)
lives in the coordinator. In ``observe`` mode only journal and persistent
notifications are emitted; the engine itself knows nothing about transports.

Rules (11, aligned with ``ha/v2/automations/chauffage_alerte_*``):

P1 (safety, never suppressed by maintenance):
  ``alarm_active``, ``bridge_offline``, ``uncertain``, ``heating_expected_off``,
  ``target_day_missed``, ``cold_room``, ``invalid_program``

P2 (non-safety, suppressed while maintenance is active):
  ``abnormal_reboot``, ``time_invalid``, ``planner_suspended``, ``plan_rejected``

Expected snapshot (tolerant: missing keys mean "unknown" and NEVER resolve an
active alert)::

    {
      "fresh": bool | None,            # heartbeat/data freshness
      "stale": bool | None,
      "bridge_online": bool | None,
      "availability": "ONLINE" | "OFFLINE" | None,
      "heartbeat_age_s": float | None, # proof-of-age used on restart
      "authority_mode": "ha" | "shadow" | "esp" | None,
      "planner_state": str | None,
      "last_result": str | None,
      "override": dict | None,         # override/state payload
      "heating_state": str | None,     # heating, boost, stopped, off, safe...
      "heating_expected": bool | None,
      "active_slot": str | None,
      "target_real": number | None,    # real stove target if known
      "target_desired": number | None, # desired target if known
      "room_temperature": number | None,
      "room_sensor_configured": bool,
      "cold_room_threshold": number,   # default 15 C
      "room_hard_threshold": number,   # default 10 C
      "schedule": dict | None,         # schedule/state payload
      "schedule_status": dict | None,  # schedule/status payload
      "time_valid": ("ON" | "OFF" | bool | None),
      "stove_reachable": bool | None,
      "boot": dict | None,             # bridge/last_seen (reset_reason, boot_count)
      "reset_reason": str | None,
      "boot_count": int | None,
      "maintenance": bool,
      "alarm_active": bool | None,
      "uncertain": bool | None,
      "command_status": str | None,
      "alarm_code": int | None,
      "condition_age_s": number | None, # optional proof-of-age for any rule
    }

Tri-state evaluation per rule: ``"active"`` triggers after its delay (or
immediately on restart when ``heartbeat_age_s``/``condition_age_s`` proves the
delay already elapsed), ``"healthy"`` resolves an active alert, and
``"unknown"`` (missing/unavailable/stale/invalid source) keeps the previous
state without ever resolving.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

_LOGGER = logging.getLogger(__name__)

SEVERITY_P1 = "p1"
SEVERITY_P2 = "p2"

#: The 11 alert keys of the M1-M2 contract.
ALERT_KEYS: Tuple[str, ...] = (
    "alarm_active",
    "bridge_offline",
    "uncertain",
    "heating_expected_off",
    "target_day_missed",
    "cold_room",
    "invalid_program",
    "abnormal_reboot",
    "time_invalid",
    "planner_suspended",
    "plan_rejected",
)

ALERT_SEVERITIES: Dict[str, str] = {
    "alarm_active": SEVERITY_P1,
    "bridge_offline": SEVERITY_P1,
    "uncertain": SEVERITY_P1,
    "heating_expected_off": SEVERITY_P1,
    "target_day_missed": SEVERITY_P1,
    "cold_room": SEVERITY_P1,
    "invalid_program": SEVERITY_P1,
    "abnormal_reboot": SEVERITY_P2,
    "time_invalid": SEVERITY_P2,
    "planner_suspended": SEVERITY_P2,
    "plan_rejected": SEVERITY_P2,
}

P1_KEYS: Tuple[str, ...] = tuple(
    key for key in ALERT_KEYS if ALERT_SEVERITIES[key] == SEVERITY_P1
)
P2_KEYS: Tuple[str, ...] = tuple(
    key for key in ALERT_KEYS if ALERT_SEVERITIES[key] == SEVERITY_P2
)

#: Default anti-bounce delays in seconds (aligned with v2 automations).
ALERT_DELAYS: Dict[str, float] = {
    "alarm_active": 60.0,
    "bridge_offline": 600.0,
    "uncertain": 5.0,
    "heating_expected_off": 1200.0,
    "target_day_missed": 900.0,
    "cold_room": 1800.0,
    "invalid_program": 300.0,
    "abnormal_reboot": 0.0,
    "time_invalid": 1800.0,
    "planner_suspended": 60.0,
    "plan_rejected": 10.0,
}

DEFAULT_COOLDOWN_S = 1800.0
DEFAULT_COLD_ROOM_THRESHOLD = 15.0
DEFAULT_ROOM_HARD_THRESHOLD = 10.0
TARGET_TOLERANCE_C = 0.4

#: Canonical parent messages (zero jargon, used for the two parent cases).
PARENT_MESSAGE_SECURITY = (
    "Le chauffage s'est arrêté en sécurité. Il ne redémarrera pas tout seul. "
    "Utilisez la télécommande ou appelez …"
)
PARENT_MESSAGE_UNREACHABLE = (
    "Impossible de joindre le chauffage. Utilisez la télécommande."
)

ABNORMAL_RESET_REASONS = ("PANIC", "INT_WDT", "TASK_WDT", "WDT", "BROWNOUT")

_ALARM_PLANNER = ("failsafe:alarm", "suspended:alarm")
_UNCERTAIN_PLANNER = (
    "failsafe:uncertain",
    "failsafe:alarm",
    "failsafe:state_corrupt",
    "failsafe:save_failed",
    "failsafe:action_failed",
)
_UNCERTAIN_RESULTS = (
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

ALERT_TITLES: Dict[str, str] = {
    "alarm_active": "Chauffage — Alarme poêle active",
    "bridge_offline": "Chauffage — Pont / ESP hors ligne",
    "uncertain": "Chauffage — État incertain ou allumage échoué",
    "heating_expected_off": "Chauffage — Chauffage attendu mais poêle éteint",
    "target_day_missed": "Chauffage — Cible non atteinte en journée",
    "cold_room": "Chauffage — Pièce froide",
    "invalid_program": "Chauffage — Programme absent ou corrompu",
    "abnormal_reboot": "Chauffage — Redémarrage anormal du pont ESP",
    "time_invalid": "Chauffage — Heure du poêle invalide ou périmée",
    "planner_suspended": "Chauffage — Programme suspendu ou commande refusée",
    "plan_rejected": "Chauffage — Planning refusé, non confirmé ou divergent",
}

ALERT_ADMIN_MESSAGES: Dict[str, str] = {
    "alarm_active": (
        "Alarme poêle active. Ne réinitialisez pas sans vérifier le poêle ; "
        "utilisez la télécommande si besoin. Aucun reset automatique."
    ),
    "bridge_offline": (
        "Pont ou ESP hors ligne ou heartbeat trop ancien. Le programme continue "
        "sur le poêle s'il est alimenté ; vérifiez le pont et le WiFi. "
        "Utilisez la télécommande si nécessaire."
    ),
    "uncertain": (
        "État incertain, arrêt non confirmé ou démarrage automatique échoué. "
        "Vérifiez le poêle et utilisez la télécommande si besoin. "
        "Aucun reset automatique."
    ),
    "heating_expected_off": (
        "Le chauffage est attendu mais le poêle est éteint. Vérifiez le poêle "
        "(granulés, alarme, nettoyage) ; utilisez la télécommande. "
        "Pas de rallumage automatique."
    ),
    "target_day_missed": (
        "La cible réelle du poêle diffère de la consigne voulue en créneau Jour. "
        "Vérifiez le poêle et le diagnostic ; pas de renvoi automatique."
    ),
    "cold_room": (
        "Température de la pièce trop basse (seuil chauffage attendu ou seuil "
        "absolu) alors que le chauffage devrait chauffer. Vérifiez le poêle et "
        "chauffez autrement si nécessaire."
    ),
    "invalid_program": (
        "Aucun programme valide sur le poêle (absent ou corrompu) : chauffage "
        "manuel uniquement, aucun allumage automatique. Vérifiez le poêle et le "
        "diagnostic ; la republication du planning n'est pas disponible en M1-M2."
    ),
    "abnormal_reboot": (
        "Le pont ESP a redémarré anormalement ({reason}). Vérifiez l'alimentation "
        "et l'historique ; le programme continue sur l'ESP si l'heure reste valide."
    ),
    "time_invalid": (
        "Heure du poêle invalide ou périmée (plus de 36 h sans synchronisation) : "
        "aucun allumage automatique. Vérifiez NTP LAN / le pont."
    ),
    "planner_suspended": (
        "Le programme est suspendu ou une commande a été refusée. Ouvrez le "
        "diagnostic d'administration ; utilisez la télécommande si le programme "
        "ne reprend pas."
    ),
    "plan_rejected": (
        "Le planning n'a pas été confirmé, a été refusé, ou diverge du programme "
        "du poêle. Ouvrez le panneau d'administration pour le diagnostic."
    ),
}

ALERT_TITLES_EN: Dict[str, str] = {
    "alarm_active": "Heating — Stove alarm active",
    "bridge_offline": "Heating — Bridge / ESP offline",
    "uncertain": "Heating — Uncertain state or failed ignition",
    "heating_expected_off": "Heating — Heating expected but stove is off",
    "target_day_missed": "Heating — Day target not reached",
    "cold_room": "Heating — Cold room",
    "invalid_program": "Heating — Missing or corrupted schedule",
    "abnormal_reboot": "Heating — Abnormal ESP bridge reboot",
    "time_invalid": "Heating — Stove clock invalid or stale",
    "planner_suspended": "Heating — Schedule suspended or command refused",
    "plan_rejected": "Heating — Schedule rejected, unconfirmed or divergent",
}

ALERT_ADMIN_MESSAGES_EN: Dict[str, str] = {
    "alarm_active": (
        "Stove alarm active. Do not reset without checking the stove; use the "
        "remote control if needed. No automatic reset."
    ),
    "bridge_offline": (
        "Bridge or ESP offline, or heartbeat too old. The schedule continues "
        "on the stove if powered; check the bridge and WiFi. Use the remote "
        "control if needed."
    ),
    "uncertain": (
        "Uncertain state, unconfirmed stop or failed automatic start. Check "
        "the stove and use the remote control if needed. No automatic reset."
    ),
    "heating_expected_off": (
        "Heating is expected but the stove is off. Check the stove (pellets, "
        "alarm, cleaning); use the remote control. No automatic restart."
    ),
    "target_day_missed": (
        "The real stove target differs from the wanted Day setpoint. Check the "
        "stove and diagnostics; no automatic resend."
    ),
    "cold_room": (
        "Room temperature too low (expected heating threshold or absolute "
        "threshold) while heating should be active. Check the stove and heat "
        "another way if needed."
    ),
    "invalid_program": (
        "No valid schedule on the stove (missing or corrupted): manual heating "
        "only, no automatic ignition. Check the stove and diagnostics; schedule "
        "republication is not available in M1-M2."
    ),
    "abnormal_reboot": (
        "The ESP bridge rebooted abnormally ({reason}). Check power and "
        "history; the schedule continues on the ESP if the clock is valid."
    ),
    "time_invalid": (
        "Stove clock invalid or stale (more than 36 h without sync): no "
        "automatic ignition. Check LAN NTP / bridge."
    ),
    "planner_suspended": (
        "The schedule is suspended or a command was refused. Open the admin "
        "diagnostics; use the remote control if the schedule does not resume."
    ),
    "plan_rejected": (
        "The schedule was not confirmed, was rejected, or diverges from the "
        "stove schedule. Open the admin panel for diagnostics."
    ),
}

#: Only the two parent cases get a parent message (security/uncertain and unreachable).
PARENT_MESSAGES: Dict[str, Optional[str]] = {
    "alarm_active": PARENT_MESSAGE_SECURITY,
    "uncertain": PARENT_MESSAGE_SECURITY,
    "bridge_offline": PARENT_MESSAGE_UNREACHABLE,
}


def _to_epoch(value: Any) -> float:
    """Convert a datetime/epoch/None value to epoch seconds."""
    if value is None:
        return time.time()
    if hasattr(value, "timestamp"):
        try:
            return float(value.timestamp())
        except Exception:
            return time.time()
    try:
        return float(value)
    except (TypeError, ValueError):
        return time.time()


def _num(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        try:
            return float(value)
        except (TypeError, ValueError):
            return None
    return None


def _text(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    if not stripped or stripped.lower() in ("none", "null", "unknown", "unavailable"):
        return None
    return stripped


def _bool_or_none(value: Any) -> Optional[bool]:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        token = value.strip().upper()
        if token in ("ON", "TRUE", "YES", "1"):
            return True
        if token in ("OFF", "FALSE", "NO", "0"):
            return False
    return None


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


@dataclass
class AlertEvent:
    """One alert transition produced by :class:`AlertEngine`."""

    key: str
    severity: str
    event_type: str  # "triggered" | "repeated" | "resolved"
    at: float
    title: str
    admin_message: str
    parent_message: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "severity": self.severity,
            "event_type": self.event_type,
            "at": self.at,
            "title": self.title,
            "admin_message": self.admin_message,
            "parent_message": self.parent_message,
            "data": dict(self.data),
        }


@dataclass
class _RuleState:
    key: str
    severity: str
    active: bool = False
    pending_since: Optional[float] = None
    triggered_at: Optional[float] = None
    last_emitted_at: Optional[float] = None
    acknowledged: bool = False
    count: int = 0
    data: Dict[str, Any] = field(default_factory=dict)
    last_event: Optional[str] = None
    resolved_at: Optional[float] = None
    first_seen: Optional[float] = None


class AlertEngine:
    """Tri-state, restart-safe alert engine (pure Python, no transport)."""

    def __init__(
        self,
        bridge_id: str = "322707E4",
        clock: Optional[Callable[[], Any]] = None,
        cooldown_s: float = DEFAULT_COOLDOWN_S,
        delays: Optional[Mapping[str, float]] = None,
        maintenance_suppresses_p2: bool = True,
        cold_room_threshold: float = DEFAULT_COLD_ROOM_THRESHOLD,
        language: str = "fr",
    ) -> None:
        self.bridge_id = bridge_id
        self.language = (
            "en" if isinstance(language, str) and language.lower().startswith("en") else "fr"
        )
        self._clock = clock or time.time
        try:
            self.cooldown_s = float(cooldown_s)
        except (TypeError, ValueError):
            self.cooldown_s = DEFAULT_COOLDOWN_S
        merged_delays: Dict[str, float] = dict(ALERT_DELAYS)
        if isinstance(delays, Mapping):
            for key, value in delays.items():
                if key in ALERT_DELAYS:
                    numeric = _num(value)
                    if numeric is not None and numeric >= 0:
                        merged_delays[key] = numeric
        self.delays = merged_delays
        self.maintenance_suppresses_p2 = bool(maintenance_suppresses_p2)
        threshold = _num(cold_room_threshold)
        self.cold_room_threshold = (
            threshold if threshold is not None else DEFAULT_COLD_ROOM_THRESHOLD
        )
        self.states: Dict[str, _RuleState] = {
            key: _RuleState(key=key, severity=ALERT_SEVERITIES[key])
            for key in ALERT_KEYS
        }
        self._last_boot_count: Optional[int] = None
        self._boot_emitted_sentinel: bool = False
        self._evaluations = 0
        self._restored_reemit: set = set()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def export_state(self) -> Dict[str, Any]:
        """Serialize restart-safe state (active keys + boot dedupe)."""
        active: Dict[str, Any] = {}
        for key in ALERT_KEYS:
            if key == "abnormal_reboot":
                # Event alert deduped by boot_count; do not persist as active.
                continue
            state = self.states[key]
            if state.active:
                active[key] = {
                    "first_seen": state.first_seen,
                    "triggered_at": state.triggered_at,
                    "count": state.count,
                    "acknowledged": bool(state.acknowledged),
                    "data": dict(state.data),
                }
        return {
            "version": 1,
            "active": active,
            "last_boot_count": self._last_boot_count,
            "boot_emitted_sentinel": self._boot_emitted_sentinel,
        }

    def restore_state(self, data: Any) -> bool:
        """Restore persisted active alerts; they are re-emitted on next eval."""
        if not isinstance(data, Mapping):
            return False
        if not isinstance(data.get("active"), Mapping):
            return False
        for key in ALERT_KEYS:
            state = self.states[key]
            if key == "abnormal_reboot":
                continue
            entry = data["active"].get(key)
            if not isinstance(entry, Mapping):
                continue
            state.active = True
            first_seen = _num(entry.get("first_seen"))
            triggered = _num(entry.get("triggered_at"))
            state.first_seen = first_seen
            state.triggered_at = triggered
            count = entry.get("count")
            state.count = int(count) if isinstance(count, int) and not isinstance(count, bool) else 1
            state.data = dict(entry.get("data")) if isinstance(entry.get("data"), Mapping) else {}
            state.acknowledged = entry.get("acknowledged") is True
            state.pending_since = None
            self._restored_reemit.add(key)
        last_boot = data.get("last_boot_count")
        if isinstance(last_boot, int) and not isinstance(last_boot, bool):
            self._last_boot_count = last_boot
        self._boot_emitted_sentinel = data.get("boot_emitted_sentinel") is True
        return True

    def evaluate(
        self,
        snapshot: Mapping[str, Any],
        now: Any = None,
    ) -> List[AlertEvent]:
        """Evaluate all 11 rules against ``snapshot`` and return events."""
        snapshot = snapshot if isinstance(snapshot, Mapping) else {}
        now_epoch = _to_epoch(now if now is not None else self._clock())
        self._evaluations += 1
        maintenance = snapshot.get("maintenance") is True
        authority = self._authority(snapshot)
        events: List[AlertEvent] = []

        for key in ALERT_KEYS:
            state = self.states[key]
            severity = state.severity
            proof_age = self._proof_age(snapshot, key)
            condition, data = self._evaluate_condition(key, snapshot, proof_age)
            condition = self._apply_context_matrix(
                key, condition, authority, maintenance
            )
            # Latch: when an active alert was based on a source that just
            # disappeared (None/unavailable), never resolve until it is known
            # again (P1-R1/R2/R3).
            if condition == "healthy" and state.active:
                if self._source_disappeared(key, state.data, data):
                    condition = "unknown"
            # Stale/unavailable data must NEVER resolve an active alert; only an
            # explicit healthy fresh state resolves (bridge_offline is exempt as
            # stale data itself proves the bridge is unreachable).
            if condition == "healthy" and key != "bridge_offline":
                if snapshot.get("stale") is True or snapshot.get("fresh") is False:
                    condition = "unknown"
            suppressed = (
                maintenance
                and severity == SEVERITY_P2
                and self.maintenance_suppresses_p2
            )
            delay = self.delays.get(key, 0.0)

            if condition == "active":
                if state.first_seen is None:
                    state.first_seen = now_epoch
                if key == "abnormal_reboot":
                    # Special case: dedupe by boot_count, never repeat the same boot.
                    boot_count = data.get("boot_count")
                    if isinstance(boot_count, int):
                        is_new_boot = (
                            self._last_boot_count is None
                            or boot_count > self._last_boot_count
                        )
                    else:
                        # No boot_count available: emit once via sentinel only.
                        is_new_boot = not self._boot_emitted_sentinel
                    if suppressed:
                        continue
                    if is_new_boot:
                        event = self._emit(
                            state, "triggered", now_epoch, data, with_parent=False
                        )
                        state.active = True
                        state.pending_since = None
                        state.triggered_at = state.triggered_at or now_epoch
                        state.acknowledged = False
                        state.count += 1
                        state.last_emitted_at = now_epoch
                        state.data = dict(data)
                        state.last_event = event.event_type
                        if isinstance(boot_count, int):
                            self._last_boot_count = boot_count
                        else:
                            self._boot_emitted_sentinel = True
                        events.append(event)
                    continue

                if state.active:
                    state.data = dict(data)
                    if suppressed:
                        continue
                    if key in self._restored_reemit:
                        # Restart-safe re-emission: within <= 2 min of setup,
                        # regardless of cooldown, while the cause is still active.
                        self._restored_reemit.discard(key)
                        event = self._emit(state, "triggered", now_epoch, data)
                        state.count = max(1, state.count)
                        state.last_emitted_at = now_epoch
                        state.last_event = event.event_type
                        events.append(event)
                        continue
                    if state.acknowledged:
                        continue
                    if (
                        state.last_emitted_at is None
                        or self.cooldown_s <= 0
                        or (now_epoch - state.last_emitted_at) >= self.cooldown_s
                    ):
                        event = self._emit(state, "repeated", now_epoch, data)
                        state.count += 1
                        state.last_emitted_at = now_epoch
                        state.last_event = event.event_type
                        events.append(event)
                else:
                    if state.pending_since is None:
                        # Restart proof-of-age: per-rule evidence proves the
                        # condition has already been active for that long.
                        state.pending_since = now_epoch - max(0.0, proof_age)
                    elapsed = now_epoch - state.pending_since
                    if elapsed >= delay:
                        if suppressed:
                            continue
                        state.active = True
                        state.pending_since = None
                        state.triggered_at = now_epoch
                        state.last_emitted_at = now_epoch
                        state.acknowledged = False
                        state.count = 1
                        state.data = dict(data)
                        event = self._emit(state, "triggered", now_epoch, data)
                        state.last_event = event.event_type
                        events.append(event)
            elif condition == "healthy":
                state.pending_since = None
                self._restored_reemit.discard(key)
                if state.active:
                    previous = dict(state.data)
                    state.active = False
                    state.acknowledged = False
                    state.triggered_at = None
                    state.last_emitted_at = None
                    state.count = 0
                    state.resolved_at = now_epoch
                    state.data = {}
                    state.last_event = "resolved"
                    events.append(
                        AlertEvent(
                            key=key,
                            severity=severity,
                            event_type="resolved",
                            at=now_epoch,
                            title=self._title(key),
                            admin_message=(
                                "Alert resolved: {key}".format(key=key)
                                if self.language == "en"
                                else "Alerte résolue : {key}".format(key=key)
                            ),
                            parent_message=None,
                            data={"previous": previous} if previous else {},
                        )
                    )
                if key == "abnormal_reboot":
                    # Explicit healthy state ignores prior boot dedupe.
                    self._boot_emitted_sentinel = False
            else:
                # Unknown / unavailable / stale: never resolve, keep state latched.
                continue

        return events

    def acknowledge(self, key: str) -> bool:
        """Acknowledge an active alert without clearing it (cuts repeats only)."""
        if not isinstance(key, str) or key not in ALERT_KEYS:
            return False
        state = self.states.get(key)
        if state is None or not state.active:
            return False
        state.acknowledged = True
        return True

    def is_acknowledged(self, key: str) -> bool:
        state = self.states.get(key)
        return bool(state is not None and state.active and state.acknowledged)

    def is_active(self, key: str) -> bool:
        state = self.states.get(key)
        return bool(state is not None and state.active)

    def active_keys(self) -> List[str]:
        return [key for key in ALERT_KEYS if self.states[key].active]

    def active_alerts(self) -> List[Dict[str, Any]]:
        """Serializable active alert list for entities/diagnostics (no secret)."""
        result: List[Dict[str, Any]] = []
        for key in ALERT_KEYS:
            state = self.states[key]
            if not state.active:
                continue
            admin_message = self._localized_admin_message(key, state.data)
            parent_message = PARENT_MESSAGES.get(key)
            result.append(
                {
                    "key": key,
                    "severity": state.severity,
                    "acknowledged": bool(state.acknowledged),
                    "title": self._title(key),
                    "admin_message": admin_message,
                    "parent_message": parent_message,
                    "messages": {
                        "admin": admin_message,
                        "parent": parent_message,
                    },
                    "triggered_at": state.triggered_at,
                    "last_emitted_at": state.last_emitted_at,
                    "count": state.count,
                    "data": dict(state.data),
                }
            )
        return result

    def active_summary(self) -> Dict[str, Any]:
        """Compact summary for entities/diagnostics."""
        alerts = self.active_alerts()
        p1 = [item for item in alerts if item["severity"] == SEVERITY_P1]
        p2 = [item for item in alerts if item["severity"] == SEVERITY_P2]
        return {
            "total": len(alerts),
            "count": len(alerts),
            "any": bool(alerts),
            "p1": len(p1),
            "p2": len(p2),
            "p1_active": bool(p1),
            "keys": [item["key"] for item in alerts],
            "alerts": alerts,
        }

    # Alias kept simple for callers/tests.
    def summary(self) -> Dict[str, Any]:
        return self.active_summary()

    def count_p1_active(self) -> int:
        return sum(
            1
            for key in P1_KEYS
            if self.states[key].active
        )

    def stats(self) -> Dict[str, Any]:
        return {
            "evaluations": self._evaluations,
            "active": len(self.active_keys()),
            "p1_active": self.count_p1_active(),
            "last_boot_count": self._last_boot_count,
            "cooldown_s": self.cooldown_s,
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _title(self, key: str) -> str:
        table = ALERT_TITLES_EN if self.language == "en" else ALERT_TITLES
        return table.get(key, key)

    def _admin_template(self, key: str) -> str:
        table = ALERT_ADMIN_MESSAGES_EN if self.language == "en" else ALERT_ADMIN_MESSAGES
        return table.get(key, key)

    def _localized_admin_message(self, key: str, data: Mapping[str, Any]) -> str:
        template = self._admin_template(key)
        if key == "abnormal_reboot":
            reason = data.get("reset_reason") or ("unknown" if self.language == "en" else "inconnu")
            try:
                return template.format(reason=reason)
            except Exception:
                return template
        return template

    def _emit(
        self,
        state: _RuleState,
        event_type: str,
        now_epoch: float,
        data: Mapping[str, Any],
        with_parent: bool = True,
    ) -> AlertEvent:
        key = state.key
        admin_message = self._localized_admin_message(key, data)
        parent_message = PARENT_MESSAGES.get(key) if with_parent else None
        return AlertEvent(
            key=key,
            severity=state.severity,
            event_type=event_type,
            at=now_epoch,
            title=self._title(key),
            admin_message=admin_message,
            parent_message=parent_message,
            data=dict(data),
        )

    @staticmethod
    def _admin_message(key: str, data: Mapping[str, Any]) -> str:
        template = ALERT_ADMIN_MESSAGES.get(key, key)
        if key == "abnormal_reboot":
            reason = data.get("reset_reason") or "inconnu"
            try:
                return template.format(reason=reason)
            except Exception:
                return template
        return template

    _LATCH_FIELDS: Dict[str, Tuple[str, ...]] = {
        "alarm_active": ("planner_state", "last_result", "bridge_alert", "alarm_code"),
        "uncertain": (
            "planner_state",
            "last_result",
            "command_status",
            "stove_reachable",
        ),
        "time_invalid": ("planner_state", "time_valid"),
        "invalid_program": ("planner_state", "last_result", "schedule_valid"),
        "planner_suspended": ("planner_state", "last_result"),
        "plan_rejected": ("status", "divergent"),
        "abnormal_reboot": ("reset_reason", "boot_count"),
    }

    @classmethod
    def _source_disappeared(
        cls,
        key: str,
        previous: Mapping[str, Any],
        current: Mapping[str, Any],
    ) -> bool:
        """Return True if a source known during the active alert is now unknown."""
        if not isinstance(previous, Mapping) or not isinstance(current, Mapping):
            return False
        for latch_field in cls._LATCH_FIELDS.get(key, ()):
            if previous.get(latch_field) is not None and current.get(latch_field) is None:
                return True
        return False

    @staticmethod
    def _authority(snapshot: Mapping[str, Any]) -> Optional[str]:
        value = snapshot.get("authority_mode")
        if not isinstance(value, str):
            return None
        text = value.strip().lower()
        if text in ("ha", "shadow", "esp"):
            return text
        return None

    @staticmethod
    def _apply_context_matrix(
        key: str,
        condition: str,
        authority: Optional[str],
        maintenance: bool,
    ) -> str:
        """Apply v2 authority/maintenance pauses per rule (tri-state safe).

        * P1 safety (alarm, bridge_offline, uncertain, cold_room) is never
          paused by shadow/maintenance.
        * heating_expected_off / target_day_missed require a known authority
          != shadow (shadow does not write the stove: expectation is expected).
        * invalid_program requires authority == esp (v2 condition).
        * P2 rules time_invalid / planner_suspended / plan_rejected are paused
          in shadow and maintenance (v2 parity); abnormal_reboot is paused by
          maintenance only (handled by P2 suppression) and stays active in
          shadow.
        * Unknown authority on authority-dependent rules => unknown (latch).
        """
        if key in (
            "heating_expected_off",
            "target_day_missed",
            "invalid_program",
            "time_invalid",
            "planner_suspended",
            "plan_rejected",
        ):
            if authority is None:
                return "unknown"
            if authority == "shadow":
                return "healthy"
            if key == "invalid_program" and authority != "esp":
                return "healthy"
        # Maintenance never suppresses an active P1 (only P2 rules are muted).
        return condition

    @staticmethod
    def _proof_age(snapshot: Mapping[str, Any], key: str = "") -> float:
        """Per-rule proof-of-age (never a global heartbeat age for other rules)."""
        best = 0.0
        raw = snapshot.get("condition_age_s")
        if isinstance(raw, Mapping):
            value = _num(raw.get(key))
            if value is not None and value > best:
                best = value
        else:
            value = _num(raw)
            if value is not None and value > best:
                best = value
        value = _num(snapshot.get("{key}_age_s".format(key=key)))
        if value is not None and value > best:
            best = value
        if key == "bridge_offline":
            heartbeat_age = _num(snapshot.get("heartbeat_age_s"))
            if heartbeat_age is not None and heartbeat_age > best:
                best = heartbeat_age
        return best

    def _evaluate_condition(
        self,
        key: str,
        snapshot: Mapping[str, Any],
        proof_age: float,
    ) -> Tuple[str, Dict[str, Any]]:
        if key == "alarm_active":
            return self._rule_alarm(snapshot)
        if key == "bridge_offline":
            return self._rule_bridge_offline(snapshot)
        if key == "uncertain":
            return self._rule_uncertain(snapshot)
        if key == "heating_expected_off":
            return self._rule_heating_expected_off(snapshot)
        if key == "target_day_missed":
            return self._rule_target_day(snapshot)
        if key == "cold_room":
            return self._rule_cold_room(snapshot)
        if key == "invalid_program":
            return self._rule_invalid_program(snapshot)
        if key == "abnormal_reboot":
            return self._rule_abnormal_reboot(snapshot)
        if key == "time_invalid":
            return self._rule_time_invalid(snapshot)
        if key == "planner_suspended":
            return self._rule_planner_suspended(snapshot)
        if key == "plan_rejected":
            return self._rule_plan_rejected(snapshot)
        return "unknown", {}

    @staticmethod
    def _rule_alarm(snapshot: Mapping[str, Any]) -> Tuple[str, Dict[str, Any]]:
        planner = _text(snapshot.get("planner_state"))
        last_result = _text(snapshot.get("last_result"))
        alarm_code = _num(snapshot.get("alarm_code"))
        explicit = _bool_or_none(snapshot.get("alarm_active"))
        bridge_alert = _text(snapshot.get("bridge_alert"))
        bridge_alert_alarm = bool(
            bridge_alert and "alarm" in bridge_alert.casefold()
        )
        data: Dict[str, Any] = {
            "planner_state": planner,
            "last_result": last_result,
            "alarm_code": int(alarm_code) if alarm_code is not None else None,
            "bridge_alert": bridge_alert,
        }
        if (
            explicit is True
            or planner in _ALARM_PLANNER
            or last_result == "ignored:alarm"
            or (alarm_code is not None and alarm_code != 0)
            or bridge_alert_alarm
        ):
            return "active", data
        # Resolution requires explicit/complete healthy evidence: a source that
        # becomes None/unavailable must NOT clear an active alarm (latch).
        if explicit is False:
            return "healthy", data
        if (
            explicit is None
            and planner is not None
            and last_result is not None
            and alarm_code is None
            and bridge_alert is None
        ):
            return "healthy", data
        if explicit is None and planner is not None and last_result is not None:
            # All contract alarm sources are known and non-alarming.
            if alarm_code in (None, 0.0) and not bridge_alert_alarm:
                return "healthy", data
        return "unknown", data

    @staticmethod
    def _rule_bridge_offline(
        snapshot: Mapping[str, Any],
    ) -> Tuple[str, Dict[str, Any]]:
        availability = _text(snapshot.get("availability"))
        if availability is not None:
            availability = availability.upper()
        online = _bool_or_none(snapshot.get("bridge_online"))
        age = _num(snapshot.get("heartbeat_age_s"))
        stale = _bool_or_none(snapshot.get("stale"))
        data: Dict[str, Any] = {
            "availability": availability,
            "heartbeat_age_s": age,
        }
        if (
            online is False
            or availability == "OFFLINE"
            or (age is not None and age > 600)
        ):
            return "active", data
        if online is True and (age is None or age <= 600):
            if availability == "OFFLINE":
                return "active", data
            if stale is True:
                # Inconsistent stale + online: never resolve on stale data.
                return "unknown", data
            return "healthy", data
        if stale is True and online is not True:
            return "active", data
        if online is True:
            return "healthy", data
        return "unknown", data

    @staticmethod
    def _rule_uncertain(snapshot: Mapping[str, Any]) -> Tuple[str, Dict[str, Any]]:
        planner = _text(snapshot.get("planner_state"))
        last_result = _text(snapshot.get("last_result"))
        command_status = _text(snapshot.get("command_status"))
        override = _mapping(snapshot.get("override"))
        mode = _text(override.get("mode")) or _text(snapshot.get("override_mode"))
        stove_reachable = _bool_or_none(snapshot.get("stove_reachable"))
        explicit = _bool_or_none(snapshot.get("uncertain"))
        data: Dict[str, Any] = {
            "planner_state": planner,
            "last_result": last_result,
            "command_status": command_status,
            "stove_reachable": stove_reachable,
        }
        if (
            explicit is True
            or planner in _UNCERTAIN_PLANNER
            or last_result in _UNCERTAIN_RESULTS
            or command_status == "uncertain"
            or (mode == "stop" and stove_reachable is False)
        ):
            return "active", data
        # Strict tri-state: never resolve an active alert because one source
        # disappeared (None/unavailable); require explicit healthy evidence.
        if explicit is False:
            return "healthy", data
        if (
            explicit is None
            and planner is not None
            and last_result is not None
            and command_status != "uncertain"
            and planner not in _UNCERTAIN_PLANNER
            and last_result not in _UNCERTAIN_RESULTS
        ):
            return "healthy", data
        return "unknown", data

    @staticmethod
    def _rule_heating_expected_off(
        snapshot: Mapping[str, Any],
    ) -> Tuple[str, Dict[str, Any]]:
        override = _mapping(snapshot.get("override"))
        expected = _bool_or_none(snapshot.get("heating_expected"))
        if expected is None:
            expected = _bool_or_none(override.get("chauffage_attendu"))
        mode = _text(override.get("mode")) or _text(snapshot.get("override_mode"))
        heating_state = _text(snapshot.get("heating_state"))
        data: Dict[str, Any] = {
            "heating_expected": expected,
            "heating_state": heating_state,
            "override_mode": mode,
        }
        if expected is False or mode == "stop":
            return "healthy", data
        if expected is True:
            if mode is None:
                # Cannot exclude mode == stop: stay unknown (latch).
                return "unknown", data
            off_states = ("off", "stopped", "disabled")
            if heating_state in off_states:
                return "active", data
            if heating_state in ("heating", "boost", "manual", "adjust"):
                return "healthy", data
            return "unknown", data
        # Expected unknown: only resolve if an explicit healthy signal exists.
        if mode == "stop":
            return "healthy", data
        if heating_state in ("heating", "boost", "manual"):
            return "healthy", data
        return "unknown", data

    @staticmethod
    def _rule_target_day(snapshot: Mapping[str, Any]) -> Tuple[str, Dict[str, Any]]:
        slot = _text(snapshot.get("active_slot"))
        override = _mapping(snapshot.get("override"))
        mode = _text(override.get("mode")) or _text(snapshot.get("override_mode"))
        desired = _num(snapshot.get("target_desired"))
        if desired is None:
            desired = _num(snapshot.get("consigne_active"))
        if desired is None:
            desired = _num(snapshot.get("desired_target"))
        if desired is None:
            desired = _num(snapshot.get("target_wanted"))
        if desired is None:
            desired = _num(override.get("target_temp"))
        real = _num(snapshot.get("target_real"))
        if real is None:
            real = _num(snapshot.get("target_actual"))
        if real is None:
            real = _num(snapshot.get("real_target"))
        if real is None:
            real = _num(snapshot.get("current_target"))
        data: Dict[str, Any] = {
            "active_slot": slot,
            "mode": mode,
            "target_real": real,
            "target_desired": desired,
        }
        if slot is None:
            return "unknown", data
        if slot != "jour":
            return "healthy", data
        if mode is None:
            return "unknown", data
        if mode in ("stop", "safe"):
            return "healthy", data
        if real is None or desired is None:
            return "unknown", data
        delta = abs(real - desired)
        data["delta"] = round(delta, 2)
        if delta > TARGET_TOLERANCE_C:
            return "active", data
        return "healthy", data

    def _rule_cold_room(
        self, snapshot: Mapping[str, Any]
    ) -> Tuple[str, Dict[str, Any]]:
        configured = snapshot.get("room_sensor_configured")
        if configured is False:
            return "healthy", {"room_sensor_configured": False}
        if configured is not True:
            # Configuration unknown must never clear an active alert.
            return "unknown", {"room_sensor_configured": None}
        temperature = _num(snapshot.get("room_temperature"))
        override = _mapping(snapshot.get("override"))
        expected = _bool_or_none(snapshot.get("heating_expected"))
        if expected is None:
            expected = _bool_or_none(override.get("chauffage_attendu"))
        cold_threshold = _num(snapshot.get("cold_room_threshold"))
        if cold_threshold is None:
            cold_threshold = self.cold_room_threshold
        hard_threshold = _num(snapshot.get("room_hard_threshold"))
        if hard_threshold is None:
            hard_threshold = DEFAULT_ROOM_HARD_THRESHOLD
        data: Dict[str, Any] = {
            "room_temperature": temperature,
            "heating_expected": expected,
            "cold_room_threshold": cold_threshold,
            "room_hard_threshold": hard_threshold,
        }
        if temperature is None:
            return "unknown", data
        if temperature < hard_threshold or (
            expected is True and temperature < cold_threshold
        ):
            return "active", data
        if expected is None:
            # Below tertiary threshold cannot be excluded yet; only resolve when
            # above the main threshold explicitly.
            if temperature >= cold_threshold:
                return "healthy", data
            return "unknown", data
        return "healthy", data

    @staticmethod
    def _rule_invalid_program(
        snapshot: Mapping[str, Any],
    ) -> Tuple[str, Dict[str, Any]]:
        planner = _text(snapshot.get("planner_state"))
        last_result = _text(snapshot.get("last_result"))
        schedule = _mapping(snapshot.get("schedule"))
        schedule_valid = schedule.get("valid")
        data: Dict[str, Any] = {
            "planner_state": planner,
            "schedule_valid": schedule_valid if isinstance(schedule_valid, bool) else None,
        }
        if (
            planner == "disabled"
            or schedule_valid is False
            or last_result == "state_corrupt"
        ):
            return "active", data
        if planner is None or last_result is None:
            return "unknown", data
        if schedule_valid is None and snapshot.get("schedule"):
            return "unknown", data
        return "healthy", data

    @staticmethod
    def _rule_abnormal_reboot(
        snapshot: Mapping[str, Any],
    ) -> Tuple[str, Dict[str, Any]]:
        boot = _mapping(snapshot.get("boot"))
        reset_reason = boot.get("reset_reason")
        if reset_reason is None:
            reset_reason = snapshot.get("reset_reason")
        boot_count_raw = boot.get("boot_count")
        if boot_count_raw is None:
            boot_count_raw = snapshot.get("boot_count")
        boot_count: Optional[int] = None
        if isinstance(boot_count_raw, int) and not isinstance(boot_count_raw, bool):
            boot_count = boot_count_raw
        reason_text = _text(reset_reason)
        data: Dict[str, Any] = {
            "reset_reason": reason_text,
            "boot_count": boot_count,
        }
        if reason_text is not None and reason_text.upper() in ABNORMAL_RESET_REASONS:
            return "active", data
        known = reason_text is not None or boot_count is not None
        if not known:
            return "unknown", data
        return "healthy", data

    @staticmethod
    def _rule_time_invalid(snapshot: Mapping[str, Any]) -> Tuple[str, Dict[str, Any]]:
        time_valid = _bool_or_none(snapshot.get("time_valid"))
        planner = _text(snapshot.get("planner_state"))
        data: Dict[str, Any] = {"time_valid": time_valid, "planner_state": planner}
        if time_valid is False or planner == "suspended:time_stale":
            return "active", data
        if time_valid is True and planner != "suspended:time_stale":
            return "healthy", data
        if time_valid is True:
            return "active", data
        return "unknown", data

    @staticmethod
    def _rule_planner_suspended(
        snapshot: Mapping[str, Any],
    ) -> Tuple[str, Dict[str, Any]]:
        planner = _text(snapshot.get("planner_state"))
        last_result = _text(snapshot.get("last_result"))
        data: Dict[str, Any] = {"planner_state": planner, "last_result": last_result}
        planner_trigger = bool(
            planner
            and planner.startswith("suspended:")
            and planner not in ("suspended:alarm", "suspended:time_stale")
        )
        result_trigger = bool(
            last_result
            and last_result.startswith("rejected:")
            and last_result != "rejected:planner_owner"
        )
        if planner_trigger or result_trigger:
            return "active", data
        # Both sources are required to conclude healthy: if one disappears
        # (None/unavailable) an active alert stays latched.
        if planner is None or last_result is None:
            return "unknown", data
        return "healthy", data

    @staticmethod
    def _rule_plan_rejected(snapshot: Mapping[str, Any]) -> Tuple[str, Dict[str, Any]]:
        status = _mapping(snapshot.get("schedule_status"))
        schedule = _mapping(snapshot.get("schedule"))
        token = _text(status.get("status"))
        reason = _text(status.get("reason"))
        divergent = _bool_or_none(status.get("divergent"))
        if divergent is None:
            divergent = _bool_or_none(snapshot.get("planning_divergent"))
        lower = (token or "").lower()
        data: Dict[str, Any] = {
            "status": token,
            "reason": reason,
            "divergent": divergent,
        }
        active = (
            divergent is True
            or "reject" in lower
            or "refus" in lower
            or "unconfirm" in lower
            or "non confirm" in lower
            or "diverg" in lower
            or status.get("valid") is False
            or status.get("confirmed") is False
            or status.get("accepted") is False
        )
        if active:
            return "active", data
        if not status and not schedule:
            return "unknown", data
        healthy_tokens = (
            "validated",
            "valid",
            "accepted",
            "confirmed",
            "restored",
            "ok",
            "synced",
            "idle",
        )
        if token is not None and any(t in lower for t in healthy_tokens):
            if schedule.get("valid") is not False and status.get("valid") is not False:
                return "healthy", data
        if (
            token is None
            and divergent is False
            and status.get("valid") is True
            and status.get("confirmed") is not False
        ):
            return "healthy", data
        return "unknown", data


__all__ = [
    "ABNORMAL_RESET_REASONS",
    "ALERT_ADMIN_MESSAGES",
    "ALERT_ADMIN_MESSAGES_EN",
    "ALERT_DELAYS",
    "ALERT_KEYS",
    "ALERT_SEVERITIES",
    "ALERT_TITLES",
    "ALERT_TITLES_EN",
    "AlertEngine",
    "AlertEvent",
    "DEFAULT_COLD_ROOM_THRESHOLD",
    "DEFAULT_COOLDOWN_S",
    "DEFAULT_ROOM_HARD_THRESHOLD",
    "PARENT_MESSAGES",
    "PARENT_MESSAGE_SECURITY",
    "PARENT_MESSAGE_UNREACHABLE",
    "P1_KEYS",
    "P2_KEYS",
    "SEVERITY_P1",
    "SEVERITY_P2",
]
