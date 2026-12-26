"""Pure offline helpers for the M6 decommissioning audit and dry-run.

Python >= 3.9 standard library only. No Home Assistant import, no network,
no socket/urllib/http/mqtt/paho, no subprocess and no write except the
explicitly requested report file. Every function is deterministic.
"""
from __future__ import annotations

import json
import re
import shlex
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

TOOL_VERSION = "1.0.0"
DEFAULT_BRIDGE_ID = "322707E4"
MIN_STABILITY_DAYS = 7
RECOMMENDED_STABILITY_DAYS = 14

EXIT_OK = 0
EXIT_VIOLATIONS = 2
EXIT_PREREQ = 3
EXIT_INPUT = 4

DEFAULT_ALLOWLIST_PATH = Path(__file__).resolve().with_name("m6_legacy_allowlist.json")

# ---------------------------------------------------------------------------
# Referentials (derived read-only from ha/v2/ and firmware discovery sources)
# ---------------------------------------------------------------------------

V2_HELPER_ENTITIES: Tuple[str, ...] = (
    "input_datetime.tranche_1_debut",
    "input_datetime.tranche_1_fin",
    "input_datetime.tranche_2_debut",
    "input_datetime.tranche_2_fin",
    "input_number.tranche_1_temperature",
    "input_number.tranche_2_temperature",
    "input_number.temperature_eco",
    "input_select.profil_chauffage",
    "input_boolean.planning_esp_actif",
    "input_boolean.planning_ha_autorise",
    "input_boolean.planning_diverge",
    "input_boolean.chauffage_maintenance",
    "input_text.planning_statut",
    "input_text.planning_hash_ha",
    "input_text.dernier_plan_ha",
    "input_text.retour_immediat",
    "input_text.dernier_boot_count",
    "timer.retour_immediat",
)

V2_HELPER_IDS: Tuple[str, ...] = (
    "tranche_1_debut",
    "tranche_1_fin",
    "tranche_2_debut",
    "tranche_2_fin",
    "tranche_1_temperature",
    "tranche_2_temperature",
    "temperature_eco",
    "profil_chauffage",
    "planning_esp_actif",
    "planning_ha_autorise",
    "planning_diverge",
    "chauffage_maintenance",
    "planning_statut",
    "planning_hash_ha",
    "dernier_plan_ha",
    "retour_immediat",
    "dernier_boot_count",
)

V2_SCRIPTS: Tuple[str, ...] = (
    "chauffage_admin_autorite",
    "chauffage_admin_recharger_diagnostics",
    "chauffage_admin_reset_alarme",
    "chauffage_admin_safe",
    "chauffage_ajuster",
    "chauffage_allumer",
    "chauffage_annuler_plus_chaud",
    "chauffage_arreter",
    "chauffage_noter_retour",
    "chauffage_plus_chaud",
    "chauffage_profil_confort",
    "chauffage_profil_eco",
    "chauffage_reprendre",
    "planning_adopter",
    "planning_publier",
)

V2_AUTOMATIONS: Tuple[str, ...] = (
    "chauffage_alerte_alarme",
    "chauffage_alerte_chauffage_eteint",
    "chauffage_alerte_cible_jour",
    "chauffage_alerte_heure_invalide",
    "chauffage_alerte_incertain",
    "chauffage_alerte_piece_froide",
    "chauffage_alerte_planning",
    "chauffage_alerte_pont_offline",
    "chauffage_alerte_programme_invalide",
    "chauffage_alerte_redemarrage",
    "chauffage_alerte_suspension",
    "chauffage_planning_comparer",
    "chauffage_planning_publication",
    "chauffage_profil_miroir",
    "chauffage_retour_immediat_fin",
    "chauffage_sync_autorite",
    "chauffage_time_sync",
)

V2_DASHBOARDS: Tuple[Tuple[str, str], ...] = (
    ("chauffage_parents", "chauffage-parents"),
    ("chauffage_admin", "chauffage-admin"),
)

# v2/legacy entity_id -> integration entities written as "<domain>:<key>".
PLANNER_ENTITY_MAP: Dict[str, Tuple[str, ...]] = {
    "sensor.edilkamin_autorite": ("sensor:authority_mode",),
    "sensor.edilkamin_consigne_active": ("sensor:target_temperature",),
    "sensor.edilkamin_chauffage_mode": ("sensor:override_mode",),
    "sensor.edilkamin_chauffage_jusqua": ("sensor:override_until",),
    "sensor.edilkamin_creneau_actif": ("sensor:active_slot",),
    "sensor.edilkamin_planning_prochain": ("sensor:next_action",),
    "sensor.edilkamin_planning_statut": ("sensor:schedule_status",),
    "sensor.edilkamin_planning_version": (
        "sensor:schedule_hash",
        "sensor:schedule_accepted_at",
    ),
    "sensor.edilkamin_programme_etat": ("sensor:planner_state",),
    "sensor.edilkamin_dernier_resultat": ("sensor:last_result",),
    "sensor.edilkamin_derniere_commande": ("sensor:last_command",),
    "sensor.edilkamin_programme_diag": (
        "sensor:planner_ignition_count_today",
        "sensor:planner_double_writer_count",
        "sensor:planner_boot",
    ),
    "binary_sensor.edilkamin_heure_valide": ("sensor:time_valid",),
    "sensor.edilkamin_source_heure": ("sensor:time_source",),
    "sensor.edilkamin_heure_derniere_sync": ("sensor:time_last_sync",),
    "sensor.edilkamin_pont_vu": ("sensor:bridge_last_seen",),
    "binary_sensor.edilkamin_pont_en_ligne": ("binary_sensor:bridge_online",),
    "binary_sensor.edilkamin_poele_joignable": ("binary_sensor:stove_reachable",),
    "binary_sensor.edilkamin_chauffage_attendu": ("binary_sensor:heating_expected",),
    "sensor.edilkamin_version_firmware": ("sensor:firmware_version",),
}

# Integration-owned entity keys (M0-M4/M5 current entity platforms).
INTEGRATION_DOMAIN_BY_KEY: Dict[str, str] = {
    "heating_state": "sensor",
    "target_temperature": "sensor",
    "room_temperature": "sensor",
    "override_mode": "sensor",
    "active_slot": "sensor",
    "next_action": "sensor",
    "schedule_status": "sensor",
    "schedule_hash": "sensor",
    "schedule_accepted_at": "sensor",
    "override_until": "sensor",
    "authority_mode": "sensor",
    "auto_ignite": "sensor",
    "time_valid": "sensor",
    "time_source": "sensor",
    "time_last_sync": "sensor",
    "last_result": "sensor",
    "planner_state": "sensor",
    "last_command": "sensor",
    "planner_ignition_count_today": "sensor",
    "planner_double_writer_count": "sensor",
    "planner_boot": "sensor",
    "bridge_last_seen": "sensor",
    "firmware_version": "sensor",
    "bridge_alert": "sensor",
    "active_alerts": "sensor",
    "bridge_online": "binary_sensor",
    "stove_reachable": "binary_sensor",
    "heating_expected": "binary_sensor",
    "uncertain": "binary_sensor",
    "alarm_active": "binary_sensor",
    "schedule_valid": "binary_sensor",
    "draft_divergent": "binary_sensor",
    "maintenance": "binary_sensor",
    "safe_active": "binary_sensor",
    "planner_suspended": "binary_sensor",
    "alert_active": "binary_sensor",
    "alert_p1_active": "binary_sensor",
    "observation_mode": "switch",
}

V2_HELPER_MAPPING: Dict[str, str] = {
    "input_datetime.tranche_1_debut": "Panneau admin Planning (brouillon) + publish_schedule",
    "input_datetime.tranche_1_fin": "Panneau admin Planning (brouillon) + publish_schedule",
    "input_datetime.tranche_2_debut": "Panneau admin Planning (brouillon) + publish_schedule",
    "input_datetime.tranche_2_fin": "Panneau admin Planning (brouillon) + publish_schedule",
    "input_number.tranche_1_temperature": "Panneau admin Planning (brouillon) + publish_schedule",
    "input_number.tranche_2_temperature": "Panneau admin Planning (brouillon) + publish_schedule",
    "input_number.temperature_eco": "Panneau admin Planning (brouillon) + publish_schedule",
    "input_select.profil_chauffage": "sensor override_mode + service set_profile",
    "input_boolean.planning_esp_actif": "Gardes CommandGateway (authority_mode/bridge_online/planner_state)",
    "input_boolean.planning_ha_autorise": "Sans équivalent (autorité ha non exposée; ESP seul écrivain)",
    "input_boolean.planning_diverge": "binary_sensor draft_divergent",
    "input_boolean.chauffage_maintenance": "binary_sensor maintenance + service set_maintenance",
    "input_text.planning_statut": "sensor schedule_status + retour UI panneaux",
    "input_text.planning_hash_ha": "sensor schedule_hash",
    "input_text.dernier_plan_ha": "sensor schedule_hash/schedule_accepted_at + schedule/state",
    "input_text.retour_immediat": "Retour UI interne des panneaux (sans helper)",
    "timer.retour_immediat": "Retour UI interne des panneaux (sans helper)",
    "input_text.dernier_boot_count": "sensor planner_boot / attribut boot_count de bridge_last_seen",
}

V2_SCRIPT_MAPPING: Dict[str, str] = {
    "chauffage_admin_autorite": "service edilkamin_heat.set_authority (admin)",
    "chauffage_admin_recharger_diagnostics": "service edilkamin_heat.reload_diagnostics (admin local)",
    "chauffage_admin_reset_alarme": "service edilkamin_heat.reset_alarm (admin gaté)",
    "chauffage_admin_safe": "service edilkamin_heat.safe (admin)",
    "chauffage_ajuster": "service edilkamin_heat.adjust",
    "chauffage_allumer": "service edilkamin_heat.turn_on",
    "chauffage_annuler_plus_chaud": "service edilkamin_heat.cancel_boost",
    "chauffage_arreter": "service edilkamin_heat.stop",
    "chauffage_noter_retour": "retour UI interne des panneaux",
    "chauffage_plus_chaud": "service edilkamin_heat.boost",
    "chauffage_profil_confort": "service edilkamin_heat.set_profile (confort)",
    "chauffage_profil_eco": "service edilkamin_heat.set_profile (eco)",
    "chauffage_reprendre": "service edilkamin_heat.resume",
    "planning_adopter": "service edilkamin_heat.adopt_schedule (admin local, 0 publish)",
    "planning_publier": "service edilkamin_heat.publish_schedule (admin confirmé, 1 publish)",
}

V2_AUTOMATION_MAPPING: Dict[str, str] = {
    "chauffage_alerte_alarme": "alert engine key alarm_active (P1)",
    "chauffage_alerte_chauffage_eteint": "alert engine key heating_expected_off (P1)",
    "chauffage_alerte_cible_jour": "alert engine key target_day_missed (P1)",
    "chauffage_alerte_heure_invalide": "alert engine key time_invalid (P2)",
    "chauffage_alerte_incertain": "alert engine key uncertain (P1)",
    "chauffage_alerte_piece_froide": "alert engine key cold_room (P1, si sonde configurée)",
    "chauffage_alerte_planning": "alert engine key plan_rejected (P2) + binary_sensor draft_divergent",
    "chauffage_alerte_pont_offline": "alert engine key bridge_offline (P1) + binary_sensor bridge_online",
    "chauffage_alerte_programme_invalide": "alert engine key invalid_program (P1)",
    "chauffage_alerte_redemarrage": "alert engine key abnormal_reboot (P2)",
    "chauffage_alerte_suspension": "alert engine keys planner_suspended (P2) + uncertain (P1)",
    "chauffage_planning_comparer": "binary_sensor draft_divergent / éditeur admin (aucun publish)",
    "chauffage_planning_publication": "service publish_schedule uniquement sur action admin confirmée",
    "chauffage_profil_miroir": "sensor override_mode + service set_profile (lecture ESP)",
    "chauffage_retour_immediat_fin": "retour UI interne des panneaux (sans automatisation)",
    "chauffage_sync_autorite": "sensor authority_mode + gardes CommandGateway (aucun helper)",
    "chauffage_time_sync": "service sync_time admin gaté (pas de sync auto en observe/shadow)",
}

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

# Retained contract state topics that are legitimate and must never be cleared.
CONTRACT_STATE_SUFFIXES: Tuple[str, ...] = (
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
)

ALLOWLIST_TOPIC_RE = re.compile(
    r"^homeassistant/[a-z_]+/edilkamin_[A-Za-z0-9]+_[a-z0-9_]+/config$"
)


class InputError(ValueError):
    """Raised for invalid or unsupported local input files."""


# ---------------------------------------------------------------------------
# Minimal JSON/YAML loading (stdlib only, read-only)
# ---------------------------------------------------------------------------


def read_text(path: Path) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError("cannot read {path}: {err}".format(path=path, err=exc)) from exc


def load_json_or_yaml(path: Path) -> Any:
    """Load a JSON file, or a small safe YAML subset if the suffix is .yaml/.yml."""
    text = read_text(path)
    stripped = text.lstrip()
    if stripped.startswith(("{", "[")) or Path(path).suffix.lower() == ".json":
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise InputError("invalid JSON in {path}: {err}".format(path=path, err=exc)) from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return parse_simple_yaml(text, str(path))


def _yaml_strip_comment(line: str) -> str:
    quote = None
    escaped = False
    out: List[str] = []
    for char in line:
        if escaped:
            out.append(char)
            escaped = False
            continue
        if char == "\\" and quote == '"':
            out.append(char)
            escaped = True
            continue
        if quote:
            out.append(char)
            if char == quote:
                quote = None
            continue
        if char in ("'", '"'):
            quote = char
            out.append(char)
            continue
        if char == "#":
            break
        out.append(char)
    return "".join(out).rstrip()


def _yaml_split_key(content: str, where: str) -> Tuple[str, str]:
    quote = None
    for idx, char in enumerate(content):
        if quote:
            if char == quote:
                quote = None
            continue
        if char in ("'", '"'):
            quote = char
            continue
        if char == ":" and (idx + 1 == len(content) or content[idx + 1] in (" ", "\t")):
            key = content[:idx].strip()
            value = content[idx + 1 :].strip()
            if not key:
                raise InputError("YAML empty key in {where}".format(where=where))
            return key, value
    raise InputError("YAML expected 'key: value' in {where}: {line}".format(where=where, line=content))


def _yaml_scalar(value: str) -> Any:
    value = value.strip()
    if value == "":
        return None
    if value.startswith(("{", "[")):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            if value.startswith("[") and value.endswith("]"):
                inner = value[1:-1].strip()
                if not inner:
                    return []
                return [_yaml_scalar(part) for part in inner.split(",")]
            if value.startswith("{") and value.endswith("}"):
                result: Dict[str, Any] = {}
                inner = value[1:-1].strip()
                if not inner:
                    return result
                for part in inner.split(","):
                    key, _, item = part.partition(":")
                    result[key.strip().strip("'\"")] = _yaml_scalar(item)
                return result
            raise InputError("unsupported YAML inline collection: {value}".format(value=value))
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        inner = value[1:-1]
        if value[0] == '"':
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return inner
        return inner.replace("''", "'")
    low = value.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    if low in ("null", "none", "~"):
        return None
    try:
        if re.match(r"^-?[0-9]+$", value):
            return int(value)
        if re.match(r"^-?[0-9]+\.[0-9]+$", value):
            return float(value)
    except ValueError:
        pass
    return value


def parse_simple_yaml(text: str, where: str = "<yaml>") -> Any:
    """Parse a small YAML subset: nested mappings, lists, scalars, inline JSON."""
    lines: List[Tuple[int, str, int]] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        if "\t" in raw[: len(raw) - len(raw.lstrip())]:
            raise InputError("YAML tabs are not supported in {where}:{n}".format(where=where, n=lineno))
        cleaned = _yaml_strip_comment(raw)
        if not cleaned.strip() or cleaned.strip() in ("---", "..."):
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        lines.append((indent, cleaned.strip(), lineno))
    if not lines:
        return {}

    def parse_block(index: int, indent: int) -> Tuple[Any, int]:
        if index >= len(lines):
            return {}, index
        if lines[index][0] < indent:
            return {}, index
        if lines[index][1].startswith("-"):
            items: List[Any] = []
            while index < len(lines):
                cur_indent, content, lineno = lines[index]
                if cur_indent < indent:
                    break
                if cur_indent > indent:
                    raise InputError(
                        "YAML indentation error in {where}:{n}".format(where=where, n=lineno)
                    )
                if not content.startswith("-"):
                    break
                rest = content[1:].strip()
                if rest == "":
                    index += 1
                    if index < len(lines) and lines[index][0] > indent:
                        child, index = parse_block(index, lines[index][0])
                    else:
                        child = None
                    items.append(child)
                    continue
                if rest.startswith(("{", "[")):
                    items.append(_yaml_scalar(rest))
                    index += 1
                    continue
                try:
                    key, val = _yaml_split_key(rest, "{where}:{n}".format(where=where, n=lineno))
                except InputError:
                    items.append(_yaml_scalar(rest))
                    index += 1
                    continue
                item: Dict[str, Any] = {}
                if val == "":
                    index += 1
                    if index < len(lines) and lines[index][0] > indent:
                        item[key], index = parse_block(index, lines[index][0])
                    else:
                        item[key] = None
                else:
                    item[key] = _yaml_scalar(val)
                    index += 1
                # Additional keys of this list-item mapping at deeper indent.
                if index < len(lines) and lines[index][0] > indent:
                    extra_indent = lines[index][0]
                    if lines[index][1].startswith("-"):
                        raise InputError(
                            "YAML mixed list/mapping in {where}:{n}".format(
                                where=where, n=lines[index][2]
                            )
                        )
                    extra, index = parse_block(index, extra_indent)
                    if isinstance(extra, dict):
                        item.update(extra)
                    else:
                        raise InputError(
                            "YAML list item mapping expected in {where}:{n}".format(
                                where=where, n=lineno
                            )
                        )
                items.append(item)
            return items, index
        mapping: Dict[str, Any] = {}
        while index < len(lines):
            cur_indent, content, lineno = lines[index]
            if cur_indent < indent:
                break
            if cur_indent > indent:
                raise InputError(
                    "YAML indentation error in {where}:{n}".format(where=where, n=lineno)
                )
            if content.startswith("-"):
                break
            key, val = _yaml_split_key(content, "{where}:{n}".format(where=where, n=lineno))
            if val == "":
                index += 1
                if index < len(lines) and lines[index][0] > indent:
                    mapping[key], index = parse_block(index, lines[index][0])
                else:
                    mapping[key] = None
            else:
                mapping[key] = _yaml_scalar(val)
                index += 1
        return mapping, index

    result, end = parse_block(0, lines[0][0])
    if end != len(lines):
        raise InputError("YAML trailing content in {where}".format(where=where))
    return result


# ---------------------------------------------------------------------------
# Allowlist & protected-topic guardrails
# ---------------------------------------------------------------------------


def is_forbidden_topic(topic: Any) -> bool:
    """Return True when a topic must never be targeted by M6 cleanup.

    Covers every ``*/state`` topic, planner/status/next_action, LWT/availability,
    ``homeassistant/status``, ``*/set``, heartbeat, wildcards, and any topic
    that is not a discovery config topic.
    """
    if not isinstance(topic, str):
        return True
    if not topic or topic != topic.strip():
        return True
    if any(char in topic for char in ("+", "#", " ", "\t", "\n", "\r")):
        return True
    low = topic.lower()
    if low == "homeassistant/status" or low.startswith("homeassistant/status/"):
        return True
    if "/state" in low:
        return True
    if "bridge/availability" in low or low.endswith("/availability") or "/availability/" in low:
        return True
    if "bridge/last_seen" in low:
        return True
    if "/schedule/status" in low or low.endswith("schedule/status"):
        return True
    if "/next_action" in low:
        return True
    if "/planner/status" in low:
        return True
    if low.endswith("/set") or "/set/" in low:
        return True
    if low.startswith("edilkamin/"):
        return True
    if low.startswith("homeassistant/"):
        return not low.endswith("/config")
    return True


def validate_allowlist_entry(entry: Mapping[str, Any], bridge_id: str) -> List[str]:
    errors: List[str] = []
    topic = entry.get("topic")
    if not isinstance(topic, str) or not topic:
        errors.append("allowlist_entry_missing_topic")
        return errors
    if is_forbidden_topic(topic):
        errors.append("forbidden_topic_in_allowlist:{topic}".format(topic=topic))
        return errors
    if not ALLOWLIST_TOPIC_RE.match(topic):
        errors.append("allowlist_topic_not_discovery_config:{topic}".format(topic=topic))
    expected_prefix = "edilkamin_{bridge}_".format(bridge=bridge_id)
    if expected_prefix not in topic:
        errors.append("allowlist_topic_wrong_bridge:{topic}".format(topic=topic))
    for field in ("component", "legacy_key", "entity_id", "unique_id"):
        value = entry.get(field)
        if not isinstance(value, str) or not value:
            errors.append("allowlist_entry_missing_{field}:{topic}".format(field=field, topic=topic))
    component = entry.get("component")
    if isinstance(component, str) and isinstance(topic, str):
        expected = "homeassistant/{component}/".format(component=component)
        if not topic.startswith(expected):
            errors.append("allowlist_component_mismatch:{topic}".format(topic=topic))
    return errors


def load_allowlist(path: Optional[Path] = None) -> Dict[str, Any]:
    path = Path(path) if path is not None else DEFAULT_ALLOWLIST_PATH
    data = load_json_or_yaml(path)
    if not isinstance(data, dict) or not isinstance(data.get("topics"), list):
        raise InputError("allowlist must be an object with a topics list: {path}".format(path=path))
    bridge_id = data.get("bridge_id") or DEFAULT_BRIDGE_ID
    if not isinstance(bridge_id, str):
        raise InputError("allowlist bridge_id must be a string")
    entries: List[Dict[str, Any]] = []
    seen_topics = set()
    seen_unique = set()
    errors: List[str] = []
    for raw in data["topics"]:
        if not isinstance(raw, dict):
            errors.append("allowlist_entry_not_object")
            continue
        entry = dict(raw)
        errors.extend(validate_allowlist_entry(entry, bridge_id))
        topic = entry.get("topic")
        unique_id = entry.get("unique_id")
        if isinstance(topic, str):
            if topic in seen_topics:
                errors.append("duplicate_allowlist_topic:{topic}".format(topic=topic))
            seen_topics.add(topic)
        if isinstance(unique_id, str):
            if unique_id in seen_unique:
                errors.append("duplicate_allowlist_unique_id:{unique_id}".format(unique_id=unique_id))
            seen_unique.add(unique_id)
        entries.append(entry)
    declared = data.get("count")
    if declared is not None and declared != len(entries):
        errors.append("allowlist_count_mismatch:declared={declared}:actual={actual}".format(
            declared=declared, actual=len(entries)
        ))
    entries_sorted = sorted(entries, key=lambda item: str(item.get("topic", "")))
    return {
        "path": str(path),
        "bridge_id": bridge_id,
        "declared_count": declared,
        "count": len(entries_sorted),
        "entries": entries_sorted,
        "by_topic": {entry["topic"]: entry for entry in entries_sorted if isinstance(entry.get("topic"), str)},
        "by_unique_id": {
            entry["unique_id"]: entry
            for entry in entries_sorted
            if isinstance(entry.get("unique_id"), str)
        },
        "by_entity_id": {
            entry["entity_id"]: entry
            for entry in entries_sorted
            if isinstance(entry.get("entity_id"), str)
        },
        "errors": sorted(set(errors)),
        "valid": not errors,
    }


# ---------------------------------------------------------------------------
# Input normalization (entities, states, topics, inventory, dashboards)
# ---------------------------------------------------------------------------


def load_entities(path: Optional[Path]) -> List[Dict[str, Any]]:
    if path is None:
        return []
    data = load_json_or_yaml(path)
    if isinstance(data, dict):
        for key in ("entities", "entity_registry", "data", "registry"):
            if key in data and isinstance(data[key], (list, dict)):
                data = data[key]
                break
    items: List[Any]
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        items = []
        for entity_id, value in data.items():
            if isinstance(value, dict):
                item = dict(value)
                item.setdefault("entity_id", entity_id)
                items.append(item)
    else:
        raise InputError("entities file must contain a list or mapping")
    result: List[Dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        entity_id = item.get("entity_id") or item.get("id")
        if not isinstance(entity_id, str) or not entity_id:
            continue
        unique_id = item.get("unique_id")
        platform = item.get("platform")
        domain = entity_id.split(".", 1)[0] if "." in entity_id else ""
        result.append(
            {
                "entity_id": entity_id,
                "unique_id": unique_id if isinstance(unique_id, str) else None,
                "platform": platform if isinstance(platform, str) else None,
                "domain": domain,
                "disabled_by": item.get("disabled_by"),
                "device_id": item.get("device_id"),
                "entity_category": item.get("entity_category"),
            }
        )
    return sorted(result, key=lambda item: (item["entity_id"], item["unique_id"] or ""))


def load_states(path: Optional[Path]) -> Dict[str, Dict[str, Any]]:
    if path is None:
        return {}
    data = load_json_or_yaml(path)
    if isinstance(data, dict):
        for key in ("states", "data"):
            if key in data and isinstance(data[key], (list, dict)):
                data = data[key]
                break
    result: Dict[str, Dict[str, Any]] = {}
    if isinstance(data, list):
        for item in data:
            if not isinstance(item, dict):
                continue
            entity_id = item.get("entity_id")
            if isinstance(entity_id, str) and entity_id:
                result[entity_id] = {
                    "state": item.get("state"),
                    "attributes": item.get("attributes") if isinstance(item.get("attributes"), dict) else {},
                }
    elif isinstance(data, dict):
        for entity_id, value in data.items():
            if not isinstance(entity_id, str):
                continue
            if isinstance(value, dict):
                result[entity_id] = {
                    "state": value.get("state"),
                    "attributes": value.get("attributes") if isinstance(value.get("attributes"), dict) else {},
                }
            elif isinstance(value, str):
                result[entity_id] = {"state": value, "attributes": {}}
    else:
        raise InputError("states file must contain a list or mapping")
    return result


def _normalize_topic_entry(raw: Any, default_topic: Optional[str] = None) -> Optional[Dict[str, Any]]:
    if isinstance(raw, str):
        if raw.strip():
            return {"topic": raw, "payload": None, "retain": None, "qos": None, "action": None, "legacy": None}
        return None
    if not isinstance(raw, dict):
        return None
    topic = raw.get("topic") or default_topic
    if not isinstance(topic, str) or not topic:
        return None
    payload = raw.get("payload")
    if isinstance(payload, (dict, list)):
        payload = json.dumps(payload, sort_keys=True)
    action = raw.get("action") or raw.get("intent")
    legacy = raw.get("legacy") if isinstance(raw.get("legacy"), bool) else None
    return {
        "topic": topic,
        "payload": payload if isinstance(payload, str) or payload is None else str(payload),
        "retain": raw.get("retain") if isinstance(raw.get("retain"), bool) else None,
        "qos": raw.get("qos"),
        "action": action if isinstance(action, str) else None,
        "legacy": legacy,
        "source": raw.get("source"),
    }


def load_topics(path: Optional[Path]) -> Dict[str, List[Dict[str, Any]]]:
    if path is None:
        return {"snapshot": [], "candidates": []}
    data = load_json_or_yaml(path)
    snapshot: List[Dict[str, Any]] = []
    candidates: List[str] = []

    def add_snapshot(raw: Any, default_topic: Optional[str] = None) -> None:
        entry = _normalize_topic_entry(raw, default_topic)
        if entry is not None:
            snapshot.append(entry)

    def add_candidate(raw: Any) -> None:
        if isinstance(raw, str):
            if raw.strip():
                candidates.append(raw)
        elif isinstance(raw, dict):
            topic = raw.get("topic")
            if isinstance(topic, str) and topic.strip():
                candidates.append(topic)

    if isinstance(data, dict) and any(
        key in data
        for key in ("topics", "retained_topics", "snapshot", "clear_candidates", "legacy_topics")
    ):
        for key in ("topics", "retained_topics", "snapshot"):
            block = data.get(key)
            if isinstance(block, list):
                for raw in block:
                    add_snapshot(raw)
            elif isinstance(block, dict):
                for topic, value in block.items():
                    if isinstance(value, dict):
                        add_snapshot(value, topic)
                    else:
                        add_snapshot({"topic": topic, "payload": value})
        for key in ("clear_candidates", "legacy_topics", "candidates"):
            block = data.get(key)
            if isinstance(block, list):
                for raw in block:
                    add_candidate(raw)
            elif isinstance(block, dict):
                for topic in block:
                    add_candidate(topic)
    elif isinstance(data, list):
        if any(isinstance(item, str) for item in data):
            for raw in data:
                if isinstance(raw, str):
                    add_candidate(raw)
                else:
                    add_snapshot(raw)
        else:
            for raw in data:
                add_snapshot(raw)
    elif isinstance(data, dict):
        for topic, value in data.items():
            if isinstance(value, dict):
                add_snapshot(value, topic)
            else:
                add_snapshot({"topic": topic, "payload": value})
    else:
        raise InputError("topics file must be a list or mapping")

    for entry in snapshot:
        if entry.get("action") in ("clear", "delete", "remove") or entry.get("legacy") is True:
            candidates.append(entry["topic"])
    candidates_sorted = sorted(set(candidates))
    snapshot_sorted = sorted(snapshot, key=lambda item: (item["topic"], str(item.get("payload"))))
    return {"snapshot": snapshot_sorted, "candidates": candidates_sorted}


def default_inventory() -> Dict[str, Any]:
    helpers = []
    for entity_id in V2_HELPER_ENTITIES:
        domain, helper_id = entity_id.split(".", 1)
        helpers.append({"entity_id": entity_id, "domain": domain, "id": helper_id})
    scripts = [{"id": item, "entity_id": "script.{item}".format(item=item)} for item in V2_SCRIPTS]
    automations = [
        {"id": item, "entity_id": "automation.{item}".format(item=item)} for item in V2_AUTOMATIONS
    ]
    dashboards = [
        {"id": item_id, "url_path": url_path} for item_id, url_path in V2_DASHBOARDS
    ]
    return normalize_inventory(
        {
            "helpers": helpers,
            "scripts": scripts,
            "automations": automations,
            "dashboards": dashboards,
        }
    )


def _normalize_helper(raw: Any) -> Optional[Dict[str, Any]]:
    if isinstance(raw, str):
        value = raw.strip()
        if not value:
            return None
        if "." in value:
            domain, helper_id = value.split(".", 1)
            return {"entity_id": value, "domain": domain, "id": helper_id}
        return {"entity_id": value, "domain": None, "id": value}
    if isinstance(raw, dict):
        entity_id = raw.get("entity_id")
        domain = raw.get("domain")
        helper_id = raw.get("id") or raw.get("helper_id")
        if isinstance(entity_id, str) and "." in entity_id:
            dom, hid = entity_id.split(".", 1)
            return {
                "entity_id": entity_id,
                "domain": domain if isinstance(domain, str) else dom,
                "id": helper_id if isinstance(helper_id, str) else hid,
            }
        if isinstance(domain, str) and isinstance(helper_id, str):
            return {"entity_id": "{domain}.{id}".format(domain=domain, id=helper_id), "domain": domain, "id": helper_id}
        if isinstance(helper_id, str) and helper_id:
            return {"entity_id": helper_id, "domain": domain if isinstance(domain, str) else None, "id": helper_id}
    return None


def _normalize_named(raw: Any, default_entity_prefix: str) -> Optional[Dict[str, Any]]:
    if isinstance(raw, str):
        value = raw.strip()
        if not value:
            return None
        return {"id": value, "entity_id": "{prefix}.{id}".format(prefix=default_entity_prefix, id=value)}
    if isinstance(raw, dict):
        item_id = raw.get("id") or raw.get("config_id")
        entity_id = raw.get("entity_id")
        if not isinstance(item_id, str) and isinstance(entity_id, str) and "." in entity_id:
            item_id = entity_id.split(".", 1)[1]
        if isinstance(item_id, str) and item_id:
            return {
                "id": item_id,
                "entity_id": entity_id if isinstance(entity_id, str) else "{prefix}.{id}".format(prefix=default_entity_prefix, id=item_id),
                "alias": raw.get("alias") if isinstance(raw.get("alias"), str) else None,
            }
    return None


def _normalize_dashboard(raw: Any, default_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    if isinstance(raw, str):
        value = raw.strip()
        if not value:
            return None
        url_path = value.replace("_", "-")
        return {"id": value, "url_path": url_path}
    if isinstance(raw, dict):
        item_id = raw.get("id") or raw.get("dashboard_id") or default_id
        url_path = raw.get("url_path")
        if not isinstance(item_id, str) and isinstance(url_path, str):
            item_id = url_path.replace("-", "_")
        if isinstance(item_id, str) and item_id:
            return {
                "id": item_id,
                "url_path": url_path if isinstance(url_path, str) else item_id.replace("_", "-"),
            }
    return None


def normalize_inventory(data: Any) -> Dict[str, Any]:
    if data is None:
        data = {
            "helpers": list(V2_HELPER_ENTITIES),
            "scripts": list(V2_SCRIPTS),
            "automations": list(V2_AUTOMATIONS),
            "dashboards": [{"id": i, "url_path": u} for i, u in V2_DASHBOARDS],
        }
    if not isinstance(data, dict):
        raise InputError("inventory must be an object with helpers/scripts/automations/dashboards")
    if "v2" in data and isinstance(data["v2"], dict) and not any(
        key in data for key in ("helpers", "scripts", "automations", "dashboards")
    ):
        data = data["v2"]

    def collect(block: Any, normalizer, *args: Any) -> List[Dict[str, Any]]:
        items: List[Any] = []
        if isinstance(block, list):
            items = block
        elif isinstance(block, dict):
            for key, value in block.items():
                if isinstance(value, dict):
                    merged = dict(value)
                    if normalizer is _normalize_helper:
                        merged.setdefault("entity_id", key)
                    else:
                        merged.setdefault("id", key)
                    items.append(merged)
                else:
                    items.append(key)
        elif block is None:
            items = []
        else:
            raise InputError("inventory section must be a list or mapping")
        result = []
        for raw in items:
            normalized = normalizer(raw, *args)
            if normalized is not None:
                result.append(normalized)
        return sorted(result, key=lambda item: (str(item.get("entity_id") or item.get("id")), str(item.get("id"))))

    helpers = collect(data.get("helpers"), _normalize_helper)
    scripts = collect(data.get("scripts"), _normalize_named, "script")
    automations = collect(data.get("automations"), _normalize_named, "automation")
    dashboards = collect(data.get("dashboards"), _normalize_dashboard)
    helper_ids = sorted(
        {
            str(item.get("id"))
            for item in helpers
            if isinstance(item.get("id"), str) and item.get("id")
        }
    )
    return {
        "helpers": helpers,
        "helper_ids": helper_ids,
        "scripts": scripts,
        "automations": automations,
        "dashboards": dashboards,
        "counts": {
            "helper_entities": len(helpers),
            "helper_ids": len(helper_ids),
            "scripts": len(scripts),
            "automations": len(automations),
            "dashboards": len(dashboards),
            "total_items": len(helpers) + len(scripts) + len(automations) + len(dashboards),
        },
    }


def load_inventory(path: Optional[Path]) -> Dict[str, Any]:
    if path is None:
        return default_inventory()
    return normalize_inventory(load_json_or_yaml(path))


def load_dashboards(path: Optional[Path]) -> List[Dict[str, Any]]:
    if path is None:
        return []
    data = load_json_or_yaml(path)
    if isinstance(data, dict):
        for key in ("dashboards", "data", "items"):
            if key in data and isinstance(data[key], (list, dict)):
                data = data[key]
                break
    items: List[Any]
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        items = []
        for key, value in data.items():
            if isinstance(value, dict):
                merged = dict(value)
                merged.setdefault("id", key)
                items.append(merged)
            else:
                items.append(key)
    else:
        raise InputError("dashboards file must contain a list or mapping")
    result = []
    for raw in items:
        normalized = _normalize_dashboard(raw)
        if normalized is not None:
            result.append(normalized)
    return sorted(result, key=lambda item: (item["id"], item["url_path"]))


# ---------------------------------------------------------------------------
# Prerequisite attestation (M6 gates)
# ---------------------------------------------------------------------------


def _attestation_date_days(stability: Mapping[str, Any], root: Mapping[str, Any]) -> Optional[float]:
    since = stability.get("stable_since") or root.get("stable_since")
    as_of = stability.get("as_of") or root.get("as_of") or root.get("now")
    if not isinstance(since, str) or not isinstance(as_of, str):
        return None

    def parse_day(value: str) -> Optional[date]:
        text = value.strip()
        if not text:
            return None
        try:
            return date.fromisoformat(text[:10])
        except ValueError:
            try:
                return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
            except ValueError:
                return None

    start = parse_day(since)
    end = parse_day(as_of)
    if start is None or end is None:
        return None
    return float((end - start).days)


def check_prerequisites(config: Any, min_days: float = MIN_STABILITY_DAYS) -> Dict[str, Any]:
    """Validate strict M6 prerequisites from a local attestation mapping."""
    checks: List[Dict[str, Any]] = []
    blockers: List[str] = []
    warnings: List[str] = []
    if not isinstance(config, dict):
        raise InputError("backup config must be a JSON/YAML object")

    backup = config.get("backup") if isinstance(config.get("backup"), dict) else {}
    verified = backup.get("verified") if "verified" in backup else config.get("backup_verified")
    restore_tested = (
        backup.get("restore_tested")
        if "restore_tested" in backup
        else config.get("restore_tested")
    )
    backup_ok = verified is True and restore_tested is True
    if verified is not True:
        blockers.append("backup_not_verified")
    if restore_tested is not True:
        blockers.append("backup_restore_not_tested")
    checks.append(
        {
            "name": "backup_verified_and_restore_tested",
            "ok": backup_ok,
            "detail": "verified={verified}, restore_tested={restore}".format(
                verified=verified, restore=restore_tested
            ),
        }
    )
    if not backup.get("path") and not backup.get("manifest") and not backup.get("sha256_manifest"):
        warnings.append("backup_manifest_path_not_declared")

    stability = config.get("stability") if isinstance(config.get("stability"), dict) else {}
    stable_days = stability.get(
        "stable_days",
        config.get(
            "stable_days",
            config.get("stability_days", config.get("days_without_defect")),
        ),
    )
    if stable_days is None:
        stable_days = _attestation_date_days(stability, config)
    incidents = stability.get(
        "incidents",
        stability.get("defects", config.get("incidents", config.get("defects"))),
    )
    stable_ok = False
    if isinstance(stable_days, bool) or not isinstance(stable_days, (int, float)):
        blockers.append("stability_window_missing_or_invalid")
        stable_detail = "stable_days missing/invalid"
    elif float(stable_days) < float(min_days):
        blockers.append("stability_window_insufficient")
        stable_detail = "stable_days={days} < required={min_days}".format(
            days=stable_days, min_days=min_days
        )
    else:
        stable_ok = True
        stable_detail = "stable_days={days} (min {min_days}, recommandé {rec})".format(
            days=stable_days, min_days=min_days, rec=RECOMMENDED_STABILITY_DAYS
        )
    if incidents is not None:
        if isinstance(incidents, bool) or not isinstance(incidents, (int, float)):
            stable_ok = False
            blockers.append("incidents_field_invalid")
            stable_detail += "; incidents invalid"
        elif float(incidents) > 0:
            stable_ok = False
            blockers.append("defects_reported")
            stable_detail += "; incidents={incidents}".format(incidents=incidents)
    checks.append({"name": "stability_7_to_14_days_no_defect", "ok": stable_ok, "detail": stable_detail})

    confirmation = config.get("confirmation")
    if isinstance(confirmation, dict):
        explicit = confirmation.get("explicit") if "explicit" in confirmation else confirmation.get("confirmed")
        confirmed_by = confirmation.get("user") or confirmation.get("confirmed_by")
        confirmed_at = confirmation.get("confirmed_at") or confirmation.get("at")
    else:
        explicit = (
            confirmation
            if isinstance(confirmation, bool)
            else config.get(
                "user_confirmed",
                config.get("explicit_confirmation", config.get("user_confirmation")),
            )
        )
        confirmed_by = None
        confirmed_at = None
    confirmation_ok = explicit is True
    if not confirmation_ok:
        blockers.append("explicit_user_confirmation_missing")
    if confirmation_ok and (not confirmed_by or not confirmed_at):
        warnings.append("confirmation_metadata_incomplete")
    checks.append(
        {
            "name": "explicit_user_confirmation",
            "ok": confirmation_ok,
            "detail": "explicit={explicit}, confirmed_by={by}, confirmed_at={at}".format(
                explicit=explicit, by=confirmed_by, at=confirmed_at
            ),
        }
    )

    gates = config.get("gates") if isinstance(config.get("gates"), dict) else {}
    gates_ok = (
        any(
            gates.get(key) is True
            for key in (
                "m3_m4_stable",
                "m3_m4_ready",
                "m3_m4_gates_ready",
                "gates_ready",
                "m3_stable",
                "m4_stable",
            )
        )
        or config.get("gates_ready") is True
        or config.get("m3_m4_stable") is True
    )
    rollback_ok = (
        any(
            gates.get(key) is True
            for key in ("rollback_ready", "rollback_tested", "rollback_tested_at_least_once")
        )
        or config.get("rollback_ready") is True
        or config.get("rollback_tested") is True
    )
    if not gates_ok:
        blockers.append("gates_m3_m4_not_ready")
    if not rollback_ok:
        blockers.append("rollback_not_ready")
    checks.append(
        {
            "name": "gates_and_rollback_ready",
            "ok": gates_ok and rollback_ok,
            "detail": "m3_m4_stable={gates}, rollback_ready={rollback}".format(
                gates=gates_ok, rollback=rollback_ok
            ),
        }
    )

    integration = config.get("integration") if isinstance(config.get("integration"), dict) else {}
    authority = config.get(
        "authority_mode",
        config.get(
            "authority",
            integration.get("authority_mode", integration.get("authority")),
        ),
    )
    esp_autonomous = (
        config.get("esp_autonomous")
        if "esp_autonomous" in config
        else integration.get("esp_autonomous")
    )
    # Strict attestation: authority must be exactly "esp" and esp_autonomous
    # must be strict boolean True (no missing/truthy string/int acceptance).
    esp_ok = authority == "esp" and esp_autonomous is True
    if not esp_ok:
        blockers.append("esp_not_autonomous")
    checks.append(
        {
            "name": "integration_stop_equals_esp_autonomous",
            "ok": esp_ok,
            "detail": "authority_mode={authority}, esp_autonomous={esp}".format(
                authority=authority, esp=esp_autonomous
            ),
        }
    )

    return {
        "checks": checks,
        "blockers": sorted(set(blockers)),
        "warnings": sorted(set(warnings)),
        "ok": not blockers,
        "min_days": min_days,
        "recommended_days": RECOMMENDED_STABILITY_DAYS,
    }


# ---------------------------------------------------------------------------
# Audit
# ---------------------------------------------------------------------------


def _integration_unique_ids(bridge_id: str) -> Dict[str, str]:
    return {
        key: "edilkamin_heat_{bridge}_{key}".format(bridge=bridge_id, key=key)
        for key in INTEGRATION_DOMAIN_BY_KEY
    }


def _make_finding(
    code: str,
    severity: str,
    category: str,
    message: str,
    **details: Any,
) -> Dict[str, Any]:
    finding: Dict[str, Any] = {
        "code": code,
        "severity": severity,
        "category": category,
        "message": message,
    }
    for key, value in details.items():
        if value is not None:
            finding[key] = value
    return finding


def audit_data(
    entities: Sequence[Mapping[str, Any]],
    states: Mapping[str, Mapping[str, Any]],
    topics: Mapping[str, Sequence[Any]],
    inventory: Mapping[str, Any],
    allowlist: Mapping[str, Any],
    dashboards: Optional[Sequence[Mapping[str, Any]]] = None,
    bridge_id: Optional[str] = None,
) -> Dict[str, Any]:
    bridge_id = bridge_id or str(allowlist.get("bridge_id") or DEFAULT_BRIDGE_ID)
    findings: List[Dict[str, Any]] = []
    for error in allowlist.get("errors", []):
        findings.append(
            _make_finding(
                "allowlist_invalid",
                "violation",
                "allowlist",
                "Allowlist entry violates M6 guardrails: {error}".format(error=error),
                detail=error,
            )
        )

    entities_list = list(entities)
    registry_by_id: Dict[str, List[Dict[str, Any]]] = {}
    unique_id_counts: Dict[str, int] = {}
    for entity in entities_list:
        entity_id = entity.get("entity_id")
        if isinstance(entity_id, str):
            registry_by_id.setdefault(entity_id, []).append(dict(entity))
        unique_id = entity.get("unique_id")
        if isinstance(unique_id, str) and unique_id:
            unique_id_counts[unique_id] = unique_id_counts.get(unique_id, 0) + 1
    unique_ids_present = set(unique_id_counts)
    state_ids = set(states)

    def states_for(entity_id: str) -> Optional[Mapping[str, Any]]:
        return states.get(entity_id)

    # --- legacy v2 package items -----------------------------------------
    v2_present: Dict[str, List[str]] = {
        "helpers": [],
        "scripts": [],
        "automations": [],
        "dashboards": [],
    }
    for helper in inventory.get("helpers", []):
        entity_id = helper.get("entity_id")
        if isinstance(entity_id, str) and (entity_id in registry_by_id or entity_id in state_ids):
            v2_present["helpers"].append(entity_id)
            findings.append(
                _make_finding(
                    "legacy_v2_helper_present",
                    "violation",
                    "legacy_v2",
                    "v2 helper still present: {entity_id}".format(entity_id=entity_id),
                    entity_id=entity_id,
                    integration_target=V2_HELPER_MAPPING.get(entity_id),
                )
            )
    for script in inventory.get("scripts", []):
        script_id = script.get("id")
        entity_id = script.get("entity_id") or (
            "script.{id}".format(id=script_id) if isinstance(script_id, str) else None
        )
        matched = False
        if isinstance(entity_id, str) and (entity_id in registry_by_id or entity_id in state_ids):
            matched = True
        if not matched and isinstance(script_id, str):
            for candidate_id in sorted(registry_by_id):
                entry = registry_by_id[candidate_id][0]
                if entry.get("domain") == "script" and (
                    candidate_id.endswith("." + script_id)
                    or (isinstance(entry.get("unique_id"), str) and script_id in entry["unique_id"])
                ):
                    entity_id = candidate_id
                    matched = True
                    break
            if not matched:
                for candidate_id, state in states.items():
                    if candidate_id.startswith("script.") and script_id in candidate_id:
                        entity_id = candidate_id
                        matched = True
                        break
        if matched:
            v2_present["scripts"].append(str(entity_id))
            findings.append(
                _make_finding(
                    "legacy_v2_script_present",
                    "violation",
                    "legacy_v2",
                    "v2 script still present: {target}".format(target=entity_id),
                    entity_id=entity_id,
                    script_id=script_id,
                    integration_target=V2_SCRIPT_MAPPING.get(str(script_id)),
                )
            )
    for automation in inventory.get("automations", []):
        automation_id = automation.get("id")
        entity_id = automation.get("entity_id") or (
            "automation.{id}".format(id=automation_id) if isinstance(automation_id, str) else None
        )
        matched = False
        if isinstance(entity_id, str) and (entity_id in registry_by_id or entity_id in state_ids):
            matched = True
        if not matched and isinstance(automation_id, str):
            for candidate_id in sorted(registry_by_id):
                entry = registry_by_id[candidate_id][0]
                if entry.get("domain") == "automation" and (
                    candidate_id.endswith("." + automation_id)
                    or (
                        isinstance(entry.get("unique_id"), str)
                        and automation_id in entry["unique_id"]
                    )
                ):
                    entity_id = candidate_id
                    matched = True
                    break
            if not matched:
                for candidate_id, state in states.items():
                    attrs = state.get("attributes") if isinstance(state, Mapping) else {}
                    attrs = attrs if isinstance(attrs, Mapping) else {}
                    if candidate_id.startswith("automation.") and (
                        automation_id in candidate_id
                        or attrs.get("id") == automation_id
                        or automation_id in str(attrs.get("friendly_name", ""))
                    ):
                        entity_id = candidate_id
                        matched = True
                        break
        if matched:
            v2_present["automations"].append(str(entity_id))
            findings.append(
                _make_finding(
                    "legacy_v2_automation_present",
                    "violation",
                    "legacy_v2",
                    "v2 automation still present: {target}".format(target=entity_id),
                    entity_id=entity_id,
                    automation_id=automation_id,
                    integration_target=V2_AUTOMATION_MAPPING.get(str(automation_id)),
                )
            )
    dashboards_checked = dashboards is not None
    if dashboards:
        present_ids = set()
        for dashboard in dashboards:
            if isinstance(dashboard, Mapping):
                if isinstance(dashboard.get("id"), str):
                    present_ids.add(dashboard["id"])
                if isinstance(dashboard.get("url_path"), str):
                    present_ids.add(dashboard["url_path"])
            elif isinstance(dashboard, str):
                present_ids.add(dashboard)
        for expected in inventory.get("dashboards", []):
            item_id = expected.get("id")
            url_path = expected.get("url_path")
            if (isinstance(item_id, str) and item_id in present_ids) or (
                isinstance(url_path, str) and url_path in present_ids
            ):
                v2_present["dashboards"].append(str(item_id))
                findings.append(
                    _make_finding(
                        "legacy_v2_dashboard_present",
                        "violation",
                        "legacy_v2",
                        "v2 dashboard still present: {dashboard}".format(dashboard=item_id),
                        dashboard_id=item_id,
                        url_path=url_path,
                    )
                )

    # --- legacy discovery / firmware entities -----------------------------
    legacy_by_entity = allowlist.get("by_entity_id", {})
    legacy_by_unique = allowlist.get("by_unique_id", {})
    legacy_entity_present: List[Dict[str, Any]] = []
    planner_present: List[Dict[str, Any]] = []
    firmware_other_present: List[Dict[str, Any]] = []
    # The exact firmware planner unique_ids are bridge-prefixed entity suffixes.
    planner_unique_to_v2: Dict[str, str] = {}
    for v2_entity_id in PLANNER_ENTITY_MAP:
        domain, object_id = v2_entity_id.split(".", 1)
        suffix = object_id.replace("edilkamin_", "", 1)
        planner_unique_to_v2["{bridge}_edilkamin_{suffix}".format(bridge=bridge_id, suffix=suffix)] = v2_entity_id
    integration_unique = _integration_unique_ids(bridge_id)
    mapping_diff: List[Dict[str, Any]] = []
    seen_legacy_entities = set()
    for entity in entities_list:
        entity_id = entity.get("entity_id")
        unique_id = entity.get("unique_id")
        if isinstance(entity_id, str) and entity_id in legacy_by_entity:
            if entity_id not in seen_legacy_entities:
                seen_legacy_entities.add(entity_id)
                entry = legacy_by_entity[entity_id]
                legacy_entity_present.append(
                    {
                        "entity_id": entity_id,
                        "unique_id": entry.get("unique_id"),
                        "topic": entry.get("topic"),
                    }
                )
                findings.append(
                    _make_finding(
                        "legacy_26_entity_present",
                        "violation",
                        "legacy_discovery",
                        "Obsolete legacy discovery entity still present: {entity_id}".format(
                            entity_id=entity_id
                        ),
                        entity_id=entity_id,
                        unique_id=entry.get("unique_id"),
                        topic=entry.get("topic"),
                        disposition="clear discovery config topic after backup (M6 manual)",
                    )
                )
        elif isinstance(unique_id, str) and unique_id in legacy_by_unique:
            entry = legacy_by_unique[unique_id]
            key = str(entry.get("entity_id") or unique_id)
            if key not in seen_legacy_entities:
                seen_legacy_entities.add(key)
                legacy_entity_present.append(
                    {
                        "entity_id": entry.get("entity_id"),
                        "unique_id": unique_id,
                        "topic": entry.get("topic"),
                    }
                )
                findings.append(
                    _make_finding(
                        "legacy_26_entity_present",
                        "violation",
                        "legacy_discovery",
                        "Obsolete legacy discovery entity still present: {entity_id}".format(
                            entity_id=entry.get("entity_id")
                        ),
                        entity_id=entry.get("entity_id"),
                        unique_id=unique_id,
                        topic=entry.get("topic"),
                        disposition="clear discovery config topic after backup (M6 manual)",
                    )
                )
        elif isinstance(unique_id, str) and unique_id in planner_unique_to_v2:
            v2_entity_id = planner_unique_to_v2[unique_id]
            targets = PLANNER_ENTITY_MAP[v2_entity_id]
            missing = []
            for target in targets:
                domain, key = target.split(":", 1)
                target_uid = integration_unique.get(key)
                if target_uid not in unique_ids_present:
                    missing.append(target)
            planner_present.append(
                {
                    "entity_id": entity_id,
                    "unique_id": unique_id,
                    "v2_entity_id": v2_entity_id,
                    "integration_targets": list(targets),
                    "missing_integration_targets": missing,
                    "firmware_owned": True,
                }
            )
            mapping_diff.append(
                {
                    "v2_entity_id": v2_entity_id,
                    "v2_unique_id": unique_id,
                    "integration_targets": [
                        {
                            "domain": target.split(":", 1)[0],
                            "key": target.split(":", 1)[1],
                            "unique_id": integration_unique.get(target.split(":", 1)[1]),
                            "present": integration_unique.get(target.split(":", 1)[1])
                            in unique_ids_present,
                        }
                        for target in targets
                    ],
                    "status": "coexistence_firmware_discovery" if not missing else "target_missing",
                }
            )
            if missing:
                findings.append(
                    _make_finding(
                        "mapping_target_missing",
                        "violation",
                        "mapping",
                        "Integration target missing for v2 entity {v2_entity_id}: {missing}".format(
                            v2_entity_id=v2_entity_id, missing=", ".join(missing)
                        ),
                        entity_id=entity_id,
                        v2_entity_id=v2_entity_id,
                        missing_targets=missing,
                    )
                )
        elif isinstance(unique_id, str) and unique_id.startswith(
            "{bridge}_edilkamin_".format(bridge=bridge_id)
        ):
            firmware_other_present.append(
                {
                    "entity_id": entity_id,
                    "unique_id": unique_id,
                    "firmware_owned": True,
                }
            )

    # Legacy 26 entities can also be present only in a states snapshot.
    for entity_id in sorted(state_ids):
        if entity_id in legacy_by_entity and entity_id not in seen_legacy_entities:
            seen_legacy_entities.add(entity_id)
            entry = legacy_by_entity[entity_id]
            legacy_entity_present.append(
                {
                    "entity_id": entity_id,
                    "unique_id": entry.get("unique_id"),
                    "topic": entry.get("topic"),
                    "source": "states",
                }
            )
            findings.append(
                _make_finding(
                    "legacy_26_entity_present",
                    "violation",
                    "legacy_discovery",
                    "Obsolete legacy discovery entity still present in states: {entity_id}".format(
                        entity_id=entity_id
                    ),
                    entity_id=entity_id,
                    unique_id=entry.get("unique_id"),
                    topic=entry.get("topic"),
                    disposition="clear discovery config topic after backup (M6 manual)",
                )
            )
    # Planner entities present only in states snapshot.
    planner_entity_ids = set(PLANNER_ENTITY_MAP)
    for entity_id in sorted(state_ids):
        if entity_id in planner_entity_ids and not any(
            item.get("entity_id") == entity_id for item in planner_present
        ):
            v2_entity_id = entity_id
            targets = PLANNER_ENTITY_MAP[v2_entity_id]
            missing = []
            for target in targets:
                key = target.split(":", 1)[1]
                if integration_unique.get(key) not in unique_ids_present:
                    missing.append(target)
            planner_present.append(
                {
                    "entity_id": entity_id,
                    "unique_id": None,
                    "v2_entity_id": v2_entity_id,
                    "integration_targets": list(targets),
                    "missing_integration_targets": missing,
                    "firmware_owned": True,
                    "source": "states",
                }
            )
            mapping_diff.append(
                {
                    "v2_entity_id": v2_entity_id,
                    "v2_unique_id": None,
                    "integration_targets": [
                        {
                            "domain": target.split(":", 1)[0],
                            "key": target.split(":", 1)[1],
                            "unique_id": integration_unique.get(target.split(":", 1)[1]),
                            "present": integration_unique.get(target.split(":", 1)[1])
                            in unique_ids_present,
                        }
                        for target in targets
                    ],
                    "status": "coexistence_firmware_discovery" if not missing else "target_missing",
                }
            )
            if missing:
                findings.append(
                    _make_finding(
                        "mapping_target_missing",
                        "violation",
                        "mapping",
                        "Integration target missing for v2 entity {v2_entity_id}: {missing}".format(
                            v2_entity_id=v2_entity_id, missing=", ".join(missing)
                        ),
                        entity_id=entity_id,
                        v2_entity_id=v2_entity_id,
                        missing_targets=missing,
                    )
                )

    # --- collisions entity_id / unique_id ---------------------------------
    collisions: List[Dict[str, Any]] = []
    for entity_id, rows in sorted(registry_by_id.items()):
        if len(rows) > 1:
            collisions.append(
                {
                    "type": "duplicate_entity_id",
                    "entity_id": entity_id,
                    "count": len(rows),
                    "unique_ids": sorted({str(row.get("unique_id")) for row in rows}),
                }
            )
            findings.append(
                _make_finding(
                    "entity_id_collision",
                    "violation",
                    "collision",
                    "Duplicate entity_id in registry: {entity_id} ({count} entries)".format(
                        entity_id=entity_id, count=len(rows)
                    ),
                    entity_id=entity_id,
                    count=len(rows),
                )
            )
    for unique_id, count in sorted(unique_id_counts.items()):
        if count > 1:
            entity_ids = sorted(
                str(entity.get("entity_id"))
                for entity in entities_list
                if entity.get("unique_id") == unique_id
            )
            collisions.append(
                {
                    "type": "duplicate_unique_id",
                    "unique_id": unique_id,
                    "count": count,
                    "entity_ids": entity_ids,
                }
            )
            findings.append(
                _make_finding(
                    "unique_id_collision",
                    "violation",
                    "collision",
                    "Duplicate unique_id in registry: {unique_id} ({count} entries)".format(
                        unique_id=unique_id, count=count
                    ),
                    unique_id=unique_id,
                    count=count,
                    entity_ids=entity_ids,
                )
            )
    integration_uid_re = re.compile(r"^edilkamin_heat_[A-Za-z0-9_-]+_[a-z0-9_]+$")
    for entity in entities_list:
        unique_id = entity.get("unique_id")
        platform = entity.get("platform")
        entity_id = entity.get("entity_id")
        if isinstance(unique_id, str) and unique_id.startswith("edilkamin_heat_"):
            if platform != "edilkamin_heat":
                collisions.append(
                    {
                        "type": "integration_unique_id_platform_mismatch",
                        "entity_id": entity_id,
                        "unique_id": unique_id,
                        "platform": platform,
                    }
                )
                findings.append(
                    _make_finding(
                        "integration_unique_id_collision",
                        "violation",
                        "collision",
                        "unique_id namespaced edilkamin_heat_ used by another platform: {unique_id} ({platform})".format(
                            unique_id=unique_id, platform=platform
                        ),
                        entity_id=entity_id,
                        unique_id=unique_id,
                        platform=platform,
                    )
                )
            elif not integration_uid_re.match(unique_id):
                findings.append(
                    _make_finding(
                        "malformed_integration_unique_id",
                        "warning",
                        "collision",
                        "Integration unique_id has unexpected format: {unique_id}".format(
                            unique_id=unique_id
                        ),
                        entity_id=entity_id,
                        unique_id=unique_id,
                    )
                )
        if platform == "edilkamin_heat" and isinstance(unique_id, str):
            if not unique_id.startswith("edilkamin_heat_{bridge}_".format(bridge=bridge_id)):
                findings.append(
                    _make_finding(
                        "malformed_integration_unique_id",
                        "warning",
                        "collision",
                        "Integration unique_id does not use bridge namespace: {unique_id}".format(
                            unique_id=unique_id
                        ),
                        entity_id=entity_id,
                        unique_id=unique_id,
                    )
                )
            else:
                key = unique_id[len("edilkamin_heat_{bridge}_".format(bridge=bridge_id)) :]
                if key not in INTEGRATION_DOMAIN_BY_KEY:
                    findings.append(
                        _make_finding(
                            "unknown_integration_entity_key",
                            "warning",
                            "collision",
                            "Integration entity key not in M6 mapping reference: {key}".format(
                                key=key
                            ),
                            entity_id=entity_id,
                            unique_id=unique_id,
                            key=key,
                        )
                    )

    # --- topics -----------------------------------------------------------
    allowlist_topics = set(allowlist.get("by_topic", {}))
    snapshot = list(topics.get("snapshot", []))
    candidates = list(topics.get("candidates", []))
    forbidden_candidates: List[Dict[str, Any]] = []
    outside_allowlist_candidates: List[Dict[str, Any]] = []
    allowed_candidates: List[str] = []
    for topic in candidates:
        if is_forbidden_topic(topic):
            forbidden_candidates.append({"topic": topic})
            findings.append(
                _make_finding(
                    "forbidden_clear_topic",
                    "violation",
                    "topics",
                    "Forbidden topic targeted for clear: {topic}".format(topic=topic),
                    topic=topic,
                )
            )
        elif topic not in allowlist_topics:
            outside_allowlist_candidates.append({"topic": topic})
            findings.append(
                _make_finding(
                    "clear_topic_outside_allowlist",
                    "violation",
                    "topics",
                    "Topic targeted for clear is outside the M6 26-topic allowlist: {topic}".format(
                        topic=topic
                    ),
                    topic=topic,
                )
            )
        else:
            allowed_candidates.append(topic)
    legacy_topics_present: List[Dict[str, Any]] = []
    protected_snapshot: List[str] = []
    discovery_not_allowlisted: List[str] = []
    for entry in snapshot:
        topic = entry.get("topic")
        payload = entry.get("payload")
        if not isinstance(topic, str):
            continue
        is_explicit_target = entry.get("action") in ("clear", "delete", "remove") or entry.get("legacy") is True
        if is_forbidden_topic(topic):
            protected_snapshot.append(topic)
            if is_explicit_target:
                findings.append(
                    _make_finding(
                        "forbidden_snapshot_clear_target",
                        "violation",
                        "topics",
                        "Snapshot marks a forbidden topic for clear: {topic}".format(topic=topic),
                        topic=topic,
                    )
                )
            else:
                findings.append(
                    _make_finding(
                        "protected_topic_in_snapshot",
                        "info",
                        "topics",
                        "Protected topic present in retained snapshot (never clearable): {topic}".format(
                            topic=topic
                        ),
                        topic=topic,
                    )
                )
            continue
        if topic in allowlist_topics:
            # Presence itself is legacy (payload None/absent metadata means present);
            # only an explicit empty payload marks the retained topic as cleared.
            if payload != "":
                legacy_topics_present.append({"topic": topic, "payload_present": True})
                findings.append(
                    _make_finding(
                        "legacy_26_topic_present",
                        "violation",
                        "legacy_discovery",
                        "Allowlisted legacy discovery config topic still retained: {topic}".format(
                            topic=topic
                        ),
                        topic=topic,
                        entity_id=allowlist["by_topic"][topic].get("entity_id"),
                    )
                )
            else:
                legacy_topics_present.append({"topic": topic, "payload_present": False, "cleared": True})
        elif topic.startswith("homeassistant/") and topic.endswith("/config"):
            discovery_not_allowlisted.append(topic)
            findings.append(
                _make_finding(
                    "discovery_topic_outside_allowlist",
                    "info",
                    "topics",
                    "Discovery config topic outside the 26-topic clear allowlist (firmware-owned, not clearable): {topic}".format(
                        topic=topic
                    ),
                    topic=topic,
                )
            )
        else:
            # Protected active state / contract topic (expected to remain).
            if topic not in protected_snapshot:
                protected_snapshot.append(topic)
    # Any candidate not in snapshot is still reported in allowed/per violation list.

    # Unmapped v2 helpers/scripts/automations inventory check.
    for helper in inventory.get("helpers", []):
        entity_id = helper.get("entity_id")
        if isinstance(entity_id, str) and entity_id not in V2_HELPER_MAPPING:
            findings.append(
                _make_finding(
                    "unmapped_v2_helper",
                    "violation",
                    "mapping",
                    "v2 helper has no documented M6 mapping: {entity_id}".format(
                        entity_id=entity_id
                    ),
                    entity_id=entity_id,
                )
            )
    for script in inventory.get("scripts", []):
        script_id = script.get("id")
        if isinstance(script_id, str) and script_id not in V2_SCRIPT_MAPPING:
            findings.append(
                _make_finding(
                    "unmapped_v2_script",
                    "violation",
                    "mapping",
                    "v2 script has no documented M6 mapping: {id}".format(id=script_id),
                    script_id=script_id,
                )
            )
    for automation in inventory.get("automations", []):
        automation_id = automation.get("id")
        if isinstance(automation_id, str) and automation_id not in V2_AUTOMATION_MAPPING:
            findings.append(
                _make_finding(
                    "unmapped_v2_automation",
                    "violation",
                    "mapping",
                    "v2 automation has no documented M6 mapping: {id}".format(
                        id=automation_id
                    ),
                    automation_id=automation_id,
                )
            )

    # Deduplicate findings and sort deterministically.
    severity_order = {"violation": 0, "warning": 1, "info": 2}
    deduped: List[Dict[str, Any]] = []
    seen_findings = set()
    for finding in findings:
        signature = json.dumps(finding, sort_keys=True, ensure_ascii=False)
        if signature in seen_findings:
            continue
        seen_findings.add(signature)
        deduped.append(finding)
    deduped.sort(
        key=lambda item: (
            severity_order.get(item.get("severity"), 9),
            item.get("code", ""),
            str(item.get("entity_id", "")),
            str(item.get("topic", "")),
            str(item.get("detail", "")),
        )
    )
    violations = [f for f in deduped if f.get("severity") == "violation"]
    warnings = [f for f in deduped if f.get("severity") == "warning"]
    infos = [f for f in deduped if f.get("severity") == "info"]
    ok = not violations

    inventory_counts = dict(inventory.get("counts", {}))
    summary = {
        "ok": ok,
        "violations": len(violations),
        "warnings": len(warnings),
        "infos": len(infos),
        "legacy_v2_helpers_present": len(v2_present["helpers"]),
        "legacy_v2_scripts_present": len(v2_present["scripts"]),
        "legacy_v2_automations_present": len(v2_present["automations"]),
        "legacy_v2_dashboards_present": len(v2_present["dashboards"]),
        "legacy_26_entities_present": len(legacy_entity_present),
        "legacy_26_topics_present": len(
            [item for item in legacy_topics_present if item.get("payload_present")]
        ),
        "firmware_planner_entities_present": len(planner_present),
        "firmware_other_entities_present": len(firmware_other_present),
        "collisions": len(collisions),
        "forbidden_candidates": len(forbidden_candidates),
        "outside_allowlist_candidates": len(outside_allowlist_candidates),
        "allowed_candidates": len(allowed_candidates),
        "discovery_topics_not_in_allowlist": len(discovery_not_allowlisted),
        "allowlist_count": allowlist.get("count", 0),
        "allowlist_valid": bool(allowlist.get("valid")),
    }
    return {
        "tool": "m6_audit",
        "version": TOOL_VERSION,
        "offline": True,
        "executed_actions": [],
        "ok": ok,
        "exit_code": EXIT_OK if ok else EXIT_VIOLATIONS,
        "bridge_id": bridge_id,
        "summary": summary,
        "findings": deduped,
        "violations": violations,
        "warnings": warnings,
        "infos": infos,
        "legacy_v2_present": v2_present,
        "legacy_discovery_present": {
            "allowlist_26": sorted(legacy_entity_present, key=lambda item: str(item.get("entity_id"))),
            "firmware_planner": sorted(planner_present, key=lambda item: str(item.get("entity_id"))),
            "firmware_other": sorted(
                firmware_other_present, key=lambda item: str(item.get("entity_id"))
            ),
            "topics_allowlist_26": sorted(
                legacy_topics_present, key=lambda item: str(item.get("topic"))
            ),
        },
        "collisions": sorted(collisions, key=lambda item: json.dumps(item, sort_keys=True)),
        "topics": {
            "allowlist_count": allowlist.get("count", 0),
            "snapshot_count": len(snapshot),
            "candidates_count": len(candidates),
            "allowed_candidates": sorted(allowed_candidates),
            "forbidden_candidates": sorted(forbidden_candidates, key=lambda item: item["topic"]),
            "outside_allowlist_candidates": sorted(
                outside_allowlist_candidates, key=lambda item: item["topic"]
            ),
            "forbidden_in_allowlist": allowlist.get("errors", []),
            "protected_snapshot_topics": sorted(set(protected_snapshot)),
            "discovery_topics_not_in_allowlist": sorted(set(discovery_not_allowlisted)),
        },
        "mapping_diff": sorted(
            mapping_diff,
            key=lambda item: (str(item.get("v2_entity_id")), str(item.get("v2_unique_id"))),
        ),
        "inventory": {
            "counts": inventory_counts,
            "helper_ids": list(inventory.get("helper_ids", [])),
            "helpers": [item.get("entity_id") for item in inventory.get("helpers", [])],
            "scripts": [item.get("id") for item in inventory.get("scripts", [])],
            "automations": [item.get("id") for item in inventory.get("automations", [])],
            "dashboards": [item.get("id") for item in inventory.get("dashboards", [])],
        },
        "dashboards_checked": dashboards_checked,
        "allowlist": {
            "path": allowlist.get("path"),
            "count": allowlist.get("count", 0),
            "declared_count": allowlist.get("declared_count"),
            "valid": bool(allowlist.get("valid")),
            "errors": list(allowlist.get("errors", [])),
        },
        "protected_guardrails": {
            "never_target": [
                "*/state",
                "edilkamin/<bridge>/schedule/status",
                "edilkamin/<bridge>/next_action/*",
                "edilkamin/<bridge>/planner/state",
                "edilkamin/<bridge>/bridge/availability (LWT)",
                "edilkamin/<bridge>/bridge/last_seen",
                "homeassistant/status",
                "*/set",
                "wildcards + et #",
            ],
            "clearable_allowlist_only": sorted(allowlist_topics),
        },
    }


# ---------------------------------------------------------------------------
# Dry-run plan (never executes anything)
# ---------------------------------------------------------------------------


def _safe_command(topic: str) -> str:
    return "mosquitto_pub -h <broker> -p <port> -u <user> -P <password> -q 1 -r -n -t {topic}".format(
        topic=shlex.quote(topic)
    )


def build_dry_run(
    config: Any,
    inventory: Mapping[str, Any],
    allowlist: Mapping[str, Any],
    topics: Mapping[str, Sequence[Any]],
    min_days: float = MIN_STABILITY_DAYS,
) -> Dict[str, Any]:
    allowlist_errors = list(allowlist.get("errors", []))
    prereq = check_prerequisites(config, min_days=min_days)
    violations: List[Dict[str, Any]] = []

    for error in allowlist_errors:
        violations.append(
            _make_finding(
                "forbidden_or_invalid_allowlist_entry",
                "violation",
                "allowlist",
                "Allowlist entry rejected by absolute guardrail: {error}".format(error=error),
                detail=error,
            )
        )
    allowlist_topics = set(allowlist.get("by_topic", {}))
    for topic in sorted(allowlist_topics):
        if is_forbidden_topic(topic):
            violations.append(
                _make_finding(
                    "forbidden_topic_in_allowlist",
                    "violation",
                    "topics",
                    "Forbidden topic in allowlist: {topic}".format(topic=topic),
                    topic=topic,
                )
            )

    snapshot = list(topics.get("snapshot", []))
    protected_snapshot = sorted(
        {
            entry["topic"]
            for entry in snapshot
            if isinstance(entry.get("topic"), str) and is_forbidden_topic(entry["topic"])
        }
    )
    # Snapshot topics in the allowlist that are still retained are expected to be
    # cleared by the plan; they are not a blocker for the dry-run itself.
    actions: List[Dict[str, Any]] = []
    blockers = list(prereq.get("blockers", []))
    ok = not violations and not blockers
    exit_code = EXIT_OK
    if violations:
        exit_code = EXIT_VIOLATIONS
    elif blockers:
        exit_code = EXIT_PREREQ

    if ok:
        order = 1

        def add_action(**kwargs: Any) -> None:
            nonlocal order
            action = {
                "order": order,
                "phase": "M6-manual-only",
                "manual_required": True,
                "executes_now": False,
            }
            action.update(kwargs)
            actions.append(action)
            order += 1

        add_action(
            category="archive",
            action="archive_v2_package_before_any_change",
            target="ha/v2 + export config HA ciblé/.storage + topics retenus + build-info",
            manual_instruction="Créer/verifier l'archive hors ligne et son manifeste SHA-256 (voir docs/M6_DECOMMISSION.md §5).",
            evidence="archive lisible, SHA-256 vérifié, restauration testée attestée dans backup-config",
            rollback="Conserver l'archive jusqu'à la fin de la fenêtre de rollback (7 jours supplémentaires minimum).",
        )
        for helper in inventory.get("helpers", []):
            entity_id = helper.get("entity_id")
            if not isinstance(entity_id, str):
                continue
            add_action(
                category="helper",
                action="disable_then_remove_helper",
                target=entity_id,
                helper_id=helper.get("id"),
                domain=helper.get("domain"),
                manual_instruction="Après archive: désactiver/retirer le helper via l'UI HA (Paramètres > Appareils et services > Entités/Helpers) ou l'API admin; une seule entrée à la fois.",
                integration_equivalent=V2_HELPER_MAPPING.get(entity_id),
                evidence="helper absent du registre/config, audit m6_audit.py exit 0, aucune automatisation v2 restante",
            )
        for script in inventory.get("scripts", []):
            script_id = script.get("id")
            if not isinstance(script_id, str):
                continue
            add_action(
                category="script",
                action="disable_then_remove_script_config",
                target="script.{id}".format(id=script_id),
                script_id=script_id,
                manual_instruction="Après archivage: retirer la config script v2 via l'UI HA ou /api/config/script/config/<id> (admin, manuel).",
                integration_equivalent=V2_SCRIPT_MAPPING.get(script_id),
                evidence="script absent de /api/config, aucune référence dans les dashboards/automatisations, audit exit 0",
            )
        for automation in inventory.get("automations", []):
            automation_id = automation.get("id")
            if not isinstance(automation_id, str):
                continue
            add_action(
                category="automation",
                action="disable_then_remove_automation_config",
                target=automation.get("entity_id") or "automation.{id}".format(id=automation_id),
                automation_id=automation_id,
                manual_instruction="En premier: désactiver l'automatisation v2 (UI HA), vérifier 0 publish, puis retirer sa config via /api/config/automation/config/<id> (admin, manuel).",
                integration_equivalent=V2_AUTOMATION_MAPPING.get(automation_id),
                evidence="automatisation absente de /api/config, broker 0 publish v2, audit exit 0",
            )
        for dashboard in inventory.get("dashboards", []):
            dashboard_id = dashboard.get("id")
            if not isinstance(dashboard_id, str):
                continue
            add_action(
                category="dashboard",
                action="archive_then_remove_dashboard",
                target=dashboard_id,
                url_path=dashboard.get("url_path"),
                manual_instruction="Archiver le JSON du dashboard puis le retirer de la sidebar/stockage HA (UI admin, manuel); ne pas toucher au dashboard démo hors périmètre.",
                integration_equivalent="panneaux intégrés edilkamin-parent-panel / edilkamin-admin-panel",
                evidence="dashboard absent de lovelace/dashboards/list, capture d'écran panneaux intégrés validée, rollback documenté",
            )
        for topic in sorted(allowlist.get("by_topic", {})):
            if is_forbidden_topic(topic):
                # Guardrail absolu: ne jamais émettre d'action sur un topic interdit.
                continue
            entry = allowlist["by_topic"][topic]
            add_action(
                category="legacy_topic_clear",
                action="mqtt_clear_retained_discovery_config_one_by_one",
                topic=topic,
                entity_id=entry.get("entity_id"),
                unique_id=entry.get("unique_id"),
                payload="",
                qos=1,
                retain=True,
                manual_instruction="Après backup: clear MQTT retenu (payload vide QoS1) d'un seul topic de l'allowlist, puis vérifier sa disparition avant le suivant. Jamais de wildcard, jamais un topic */state/LWT/homeassistant/status.",
                command=_safe_command(topic),
                verification="mosquitto_sub -h <broker> -p <port> -u <user> -P <password> -v -t 'homeassistant/#' | verifier absence du topic; recharger MQTT/HA puis auditer le registre",
                evidence="topic absent du snapshot retenu, entité retirée du registre après reload, état planning/états actifs inchangés",
            )
        add_action(
            category="verification",
            action="run_m6_audit_until_zero_violation",
            target="tools/m6_audit.py",
            manual_instruction="Exporter registre + états + topics retenus puis lancer m6_audit.py hors ligne; verifier 0 violation et 0 entité legacy 26.",
            command="python3 tools/m6_audit.py --entities <export_registre.json> --states <export_etats.json> --topics <snapshot_topics.json> --inventory <inventaire_v2.json> --report <rapport_audit.json>",
            evidence="rapport d'audit ok=true exit 0, topics protégés intacts, 0 collision",
        )
        add_action(
            category="verification",
            action="observe_7_extra_days_after_m6",
            target="production",
            manual_instruction="Surveiller 7 jours supplémentaires sans incident (planning ESP, alertes, commandes, 0 double écrivain).",
            evidence="journal 7 jours, 0 incident P1 lié à la migration, planning ESP inchangé, rollback toujours disponible",
        )

    # Absolute check: no action may target a forbidden topic.
    action_topics = [str(item.get("topic")) for item in actions if item.get("topic")]
    forbidden_action_topics = sorted([topic for topic in action_topics if is_forbidden_topic(topic)])
    if forbidden_action_topics:
        ok = False
        exit_code = EXIT_VIOLATIONS
        for topic in forbidden_action_topics:
            violations.append(
                _make_finding(
                    "forbidden_topic_in_plan",
                    "violation",
                    "topics",
                    "Absolute guardrail refused forbidden topic in generated plan: {topic}".format(
                        topic=topic
                    ),
                    topic=topic,
                )
            )
        actions = []

    summary = {
        "ok": ok,
        "exit_code": exit_code,
        "manual_actions": len(actions),
        "archive_actions": len([a for a in actions if a["category"] == "archive"]),
        "helper_actions": len([a for a in actions if a["category"] == "helper"]),
        "script_actions": len([a for a in actions if a["category"] == "script"]),
        "automation_actions": len([a for a in actions if a["category"] == "automation"]),
        "dashboard_actions": len([a for a in actions if a["category"] == "dashboard"]),
        "legacy_topic_clear_actions": len(
            [a for a in actions if a["category"] == "legacy_topic_clear"]
        ),
        "verification_actions": len([a for a in actions if a["category"] == "verification"]),
        "allowlist_count": allowlist.get("count", 0),
        "inventory_counts": dict(inventory.get("counts", {})),
        "blockers": len(blockers),
        "violations": len(violations),
    }
    return {
        "tool": "m6_dry_run",
        "version": TOOL_VERSION,
        "offline": True,
        "dry_run": True,
        "executed": False,
        "executes_now": False,
        "manual_phase": "M6-manual-only",
        "ok": ok,
        "exit_code": exit_code,
        "bridge_id": allowlist.get("bridge_id") or DEFAULT_BRIDGE_ID,
        "prerequisites": prereq,
        "blockers": sorted(set(blockers)),
        "violations": violations,
        "summary": summary,
        "inventory": {
            "counts": dict(inventory.get("counts", {})),
            "helper_ids": list(inventory.get("helper_ids", [])),
            "helpers": [item.get("entity_id") for item in inventory.get("helpers", [])],
            "scripts": [item.get("id") for item in inventory.get("scripts", [])],
            "automations": [item.get("id") for item in inventory.get("automations", [])],
            "dashboards": [item.get("id") for item in inventory.get("dashboards", [])],
        },
        "allowlist": {
            "path": allowlist.get("path"),
            "count": allowlist.get("count", 0),
            "declared_count": allowlist.get("declared_count"),
            "valid": bool(allowlist.get("valid")),
            "errors": list(allowlist.get("errors", [])),
        },
        "actions": actions,
        "protected_guardrails": {
            "never_target": [
                "*/state",
                "edilkamin/<bridge>/schedule/status",
                "edilkamin/<bridge>/next_action/*",
                "edilkamin/<bridge>/planner/state",
                "edilkamin/<bridge>/bridge/availability (LWT)",
                "edilkamin/<bridge>/bridge/last_seen",
                "homeassistant/status",
                "*/set",
                "wildcards + et #",
            ],
            "snapshot_protected_topics_untouched": protected_snapshot,
            "forbidden_action_topics": forbidden_action_topics,
            "clearable_allowlist_only": sorted(allowlist_topics),
        },
        "rollback": {
            "manual_required": True,
            "executes_now": False,
            "reference": "docs/M6_DECOMMISSION.md#rollback",
            "summary": "Desactiver l'entree integration / flags off; ESP reste autonome; restaurer v2 depuis l'archive; ne jamais flasher ni reset NVS.",
        },
    }


# ---------------------------------------------------------------------------
# Report writing & human summaries
# ---------------------------------------------------------------------------


def dumps_report(payload: Mapping[str, Any]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


_PROTECTED_REPORT_DIRS = ("tools", "custom_components", ".git")


def ensure_report_not_input(
    report: Optional[Path],
    inputs: Sequence[Any],
) -> None:
    """Refuse a --report path that resolves to any provided input file.

    Compared on resolved paths (relative/absolute/symlink aliases included)
    before any read or write. Raises ``InputError("report_path_input_collision")``.
    """
    if report is None:
        return
    try:
        report_path = Path(report).resolve()
    except (OSError, RuntimeError) as err:
        raise InputError("report_path_invalid") from err
    for item in inputs or ():
        if item is None:
            continue
        try:
            input_path = Path(item).resolve()
        except (OSError, RuntimeError):
            continue
        if report_path == input_path:
            raise InputError("report_path_input_collision")


def write_report(
    path: Path,
    payload: Mapping[str, Any],
    *,
    force: bool = False,
) -> Path:
    """Write a JSON report to an explicit, controlled path only.

    Guards: non-empty path without traversal, ``.json`` extension, parent
    directory must already exist (never creates directories), symlinks,
    directories and protected code/tool directories are refused, and an
    existing report is only overwritten when ``force is True`` (CLI
    ``--force``). This is the sole filesystem write of the M6 tooling.
    """
    if not isinstance(path, (str, Path)):
        raise InputError("report_path_invalid")
    raw = str(path)
    if not raw.strip() or raw.strip() != raw:
        raise InputError("report_path_invalid")
    candidate = Path(path)
    if ".." in candidate.parts:
        raise InputError("report_path_traversal")
    if candidate.suffix.lower() != ".json":
        raise InputError("report_extension_required")
    if candidate.name in ("", ".", ".."):
        raise InputError("report_path_invalid")
    parent = candidate.parent
    try:
        if not parent.exists() or not parent.is_dir():
            raise InputError("report_parent_missing")
    except OSError as err:
        raise InputError("report_parent_missing") from err
    if candidate.is_symlink():
        raise InputError("report_symlink_refused")
    if candidate.exists():
        if not candidate.is_file():
            raise InputError("report_path_not_file")
        if force is not True:
            raise InputError("report_exists_use_force")
    try:
        resolved_parent_parts = set(candidate.resolve().parent.parts)
    except OSError:
        resolved_parent_parts = set()
    if resolved_parent_parts & set(_PROTECTED_REPORT_DIRS):
        # Only allow protected dirs if the path is clearly an explicit report
        # under an exports/ subdir (never tool code or package sources).
        if "exports" not in candidate.parts:
            raise InputError("report_path_protected")
    with candidate.open("w", encoding="utf-8") as handle:
        handle.write(dumps_report(payload))
    return candidate


def format_audit_summary(report: Mapping[str, Any]) -> str:
    summary = report.get("summary", {})
    lines = [
        "M6 AUDIT offline — {status}".format(status="OK" if report.get("ok") else "VIOLATIONS"),
        "  exit_code={code} violations={v} warnings={w} infos={i}".format(
            code=report.get("exit_code"),
            v=summary.get("violations", 0),
            w=summary.get("warnings", 0),
            i=summary.get("infos", 0),
        ),
        "  legacy v2: helpers={h} scripts={s} automations={a} dashboards={d}".format(
            h=summary.get("legacy_v2_helpers_present", 0),
            s=summary.get("legacy_v2_scripts_present", 0),
            a=summary.get("legacy_v2_automations_present", 0),
            d=summary.get("legacy_v2_dashboards_present", 0),
        ),
        "  legacy 26: entities={e} topics={t} | firmware planner={p} other={o}".format(
            e=summary.get("legacy_26_entities_present", 0),
            t=summary.get("legacy_26_topics_present", 0),
            p=summary.get("firmware_planner_entities_present", 0),
            o=summary.get("firmware_other_entities_present", 0),
        ),
        "  collisions={c} forbidden_candidates={f} outside_allowlist_candidates={x} allowlist={n}".format(
            c=summary.get("collisions", 0),
            f=summary.get("forbidden_candidates", 0),
            x=summary.get("outside_allowlist_candidates", 0),
            n=summary.get("allowlist_count", 0),
        ),
    ]
    for finding in list(report.get("violations", []))[:20]:
        lines.append("  [VIOLATION] {code}: {message}".format(**finding))
    if len(report.get("violations", [])) > 20:
        lines.append("  ... {n} violations supplémentaires".format(n=len(report["violations"]) - 20))
    return "\n".join(lines)


def format_dry_run_summary(report: Mapping[str, Any]) -> str:
    summary = report.get("summary", {})
    state = "PLAN PRÊT (manuel uniquement)" if report.get("ok") else "REFUSÉ"
    lines = [
        "M6 DRY-RUN offline — {state} — aucune action exécutée".format(state=state),
        "  exit_code={code} dry_run={dry} executed={ex} manual_phase={phase}".format(
            code=report.get("exit_code"),
            dry=report.get("dry_run"),
            ex=report.get("executed"),
            phase=report.get("manual_phase"),
        ),
        "  inventory: helpers={h} (ids={hid}) scripts={s} automations={a} dashboards={d}".format(
            h=summary.get("inventory_counts", {}).get("helper_entities", 0),
            hid=summary.get("inventory_counts", {}).get("helper_ids", 0),
            s=summary.get("inventory_counts", {}).get("scripts", 0),
            a=summary.get("inventory_counts", {}).get("automations", 0),
            d=summary.get("inventory_counts", {}).get("dashboards", 0),
        ),
        "  actions manuelles={m} (helpers={h}, scripts={s}, automations={a}, dashboards={d}, clear_topics={t}, vérifs={v})".format(
            m=summary.get("manual_actions", 0),
            h=summary.get("helper_actions", 0),
            s=summary.get("script_actions", 0),
            a=summary.get("automation_actions", 0),
            d=summary.get("dashboard_actions", 0),
            t=summary.get("legacy_topic_clear_actions", 0),
            v=summary.get("verification_actions", 0),
        ),
        "  allowlist={n} | toutes les actions ont manual_required=true, executes_now=false".format(
            n=summary.get("allowlist_count", 0)
        ),
    ]
    if report.get("blockers"):
        lines.append("  prérequis bloquants: {items}".format(items=", ".join(report["blockers"])))
    for check in report.get("prerequisites", {}).get("checks", []):
        status = "OK" if check.get("ok") else "KO"
        lines.append(
            "  [{status}] {name}: {detail}".format(
                status=status,
                name=check.get("name"),
                detail=check.get("detail"),
            )
        )
    for violation in report.get("violations", []):
        lines.append("  [VIOLATION] {code}: {message}".format(**violation))
    lines.append("  RAPPEL: plan purement documentaire; aucune suppression, aucun publish/clear MQTT, aucun flash.")
    return "\n".join(lines)
