"""Modèle de planning pur pour Edilkamin Heat (M4, hors ligne).

Ce module est un miroir strict du contrat firmware de lecture seule
``src/ScheduleModel.h`` (parse + validate + canonicalize + CRC32) complété par
les règles produit de publication (17–23 °C par pas de 1 °C, ``outside: eco``).
Il n'importe jamais Home Assistant ni aucun module réseau, reste compatible
Python >= 3.9 et ne lève jamais d'exception sur les entrées invalides des
fonctions de parsing/restauration.

Aucune fonction de ce module ne publie quoi que ce soit.
"""
from __future__ import annotations

import json
import math
import zlib
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from .protocol import parse_iso_offset

SCHEMA_VERSION = 1
MAX_INPUT_BYTES = 1536
MAX_CANONICAL_BYTES = 512
MINUTE_COUNT = 1440
FIRMWARE_TEMP_MIN_DC = 50
FIRMWARE_TEMP_MAX_DC = 350
DRAFT_TEMP_MIN_DC = 170
DRAFT_TEMP_MAX_DC = 230
DST_GAP_START_MINUTE = 120
DST_GAP_END_MINUTE = 179
IGNITION_START_MIN_MINUTE = 240
IGNITION_START_MAX_MINUTE = 720
SLOT_JOUR = "jour"
SLOT_NUIT = "nuit"
SLOT_NONE = "none"
DEFAULT_HASH = "c32cac64"

_JSON_WS = (0x20, 0x09, 0x0A, 0x0D)


class _ScheduleError(Exception):
    """Erreur interne portant un token firmware exact."""

    def __init__(self, token: str) -> None:
        super().__init__(token)
        self.token = token


# ---------------------------------------------------------------------------
# Heure et bornes
# ---------------------------------------------------------------------------
def parse_time(text: Any) -> Optional[int]:
    """Parse strict ``HH:MM`` (00:00..23:59, 24:00 refusé)."""
    if not isinstance(text, str) or len(text) != 5 or text[2] != ":":
        return None
    digits = text[0:2] + text[3:5]
    if not digits.isdigit() or not digits.isascii():
        return None
    hours = int(text[0:2])
    minutes = int(text[3:5])
    if hours > 23 or minutes > 59:
        return None
    return hours * 60 + minutes


def format_time(minute: Any) -> str:
    """Formate une minute locale en ``HH:MM`` (bornage firmware à 00:00)."""
    if isinstance(minute, bool) or not isinstance(minute, int):
        return "00:00"
    if minute < 0 or minute >= MINUTE_COUNT:
        minute = 0
    return "{hours:02d}:{minutes:02d}".format(
        hours=minute // 60, minutes=minute % 60
    )


def is_dst_gap_minute(minute: Any) -> bool:
    """Vrai pour les bornes 02:00–02:59 (trou DST local refusé)."""
    if isinstance(minute, bool) or not isinstance(minute, int):
        return False
    return DST_GAP_START_MINUTE <= minute <= DST_GAP_END_MINUTE


def is_valid_ignition_start(minute: Any) -> bool:
    """Vrai si le début ``jour`` est dans 04:00–12:00 inclus."""
    if isinstance(minute, bool) or not isinstance(minute, int):
        return False
    return IGNITION_START_MIN_MINUTE <= minute <= IGNITION_START_MAX_MINUTE


# ---------------------------------------------------------------------------
# Modèle gelé
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ScheduleSlot:
    """Créneau quotidien gelé (identifiant jour/nuit, bornes, température)."""

    id: str
    start_minute: int
    end_minute: int
    temperature_dc: int

    def active_at(self, minute: Any) -> bool:
        """Vrai si le créneau couvre ``minute`` (bascule minuit si start > end)."""
        if isinstance(minute, bool) or not isinstance(minute, int):
            return False
        if minute < 0 or minute >= MINUTE_COUNT:
            return False
        if self.start_minute == self.end_minute:
            return False
        if self.start_minute < self.end_minute:
            return self.start_minute <= minute < self.end_minute
        return minute >= self.start_minute or minute < self.end_minute


@dataclass(frozen=True)
class Schedule:
    """Planning quotidien gelé : 2 créneaux (jour puis nuit), fallback, outside."""

    slots: Tuple[ScheduleSlot, ScheduleSlot]
    fallback_dc: int
    outside: str = "eco"

    @classmethod
    def default(cls) -> "Schedule":
        """Planning par défaut (07:00–21:00 20,0 °C ; 21:00–07:00 17,0 °C)."""
        jour = ScheduleSlot(SLOT_JOUR, 7 * 60, 21 * 60, 200)
        nuit = ScheduleSlot(SLOT_NUIT, 21 * 60, 7 * 60, 170)
        return cls(slots=(jour, nuit), fallback_dc=170, outside="eco")

    @property
    def jour(self) -> ScheduleSlot:
        return self.slots[0]

    @property
    def nuit(self) -> ScheduleSlot:
        return self.slots[1]

    def to_mapping(self) -> Dict[str, Any]:
        """Représentation JSON canonique (ordre fixe jour puis nuit)."""
        return {
            "version": SCHEMA_VERSION,
            "slots": [
                {
                    "id": self.slots[0].id,
                    "start": format_time(self.slots[0].start_minute),
                    "end": format_time(self.slots[0].end_minute),
                    "temperature_dc": int(self.slots[0].temperature_dc),
                },
                {
                    "id": self.slots[1].id,
                    "start": format_time(self.slots[1].start_minute),
                    "end": format_time(self.slots[1].end_minute),
                    "temperature_dc": int(self.slots[1].temperature_dc),
                },
            ],
            "fallback": {"temperature_dc": int(self.fallback_dc)},
            "outside": self.outside,
        }

    def active_slot(self, minute: Any) -> Optional[str]:
        """Token du créneau actif (``jour``/``nuit``) ou ``None`` (trou)."""
        if isinstance(minute, bool) or not isinstance(minute, int):
            return None
        if minute < 0 or minute >= MINUTE_COUNT:
            return None
        for slot in self.slots:
            if slot.active_at(minute):
                return slot.id if slot.id in (SLOT_JOUR, SLOT_NUIT) else None
        return None

    def active_temperature_dc(self, minute: Any) -> int:
        """Température active en dixièmes (fallback hors créneau)."""
        token = self.active_slot(minute)
        if token == SLOT_JOUR:
            return int(self.slots[0].temperature_dc)
        if token == SLOT_NUIT:
            return int(self.slots[1].temperature_dc)
        return int(self.fallback_dc)


# ---------------------------------------------------------------------------
# Validation sémantique (miroir ScheduleModel::Schedule::validate)
# ---------------------------------------------------------------------------
def _validate_schedule(schedule: Any) -> Optional[str]:
    if not isinstance(schedule, Schedule):
        return "invalid_type"
    try:
        slots = schedule.slots
        if not isinstance(slots, (tuple, list)) or len(slots) != 2:
            return "slot_count"
        if not all(isinstance(slot, ScheduleSlot) for slot in slots):
            return "invalid_type"
        if slots[0].id != SLOT_JOUR or slots[1].id != SLOT_NUIT:
            return "slot_id"
        for slot in slots:
            if (
                isinstance(slot.start_minute, bool)
                or isinstance(slot.end_minute, bool)
                or not isinstance(slot.start_minute, int)
                or not isinstance(slot.end_minute, int)
                or not isinstance(slot.temperature_dc, int)
                or isinstance(slot.temperature_dc, bool)
            ):
                return "invalid_type"
            if (
                slot.start_minute < 0
                or slot.start_minute >= MINUTE_COUNT
                or slot.end_minute < 0
                or slot.end_minute >= MINUTE_COUNT
            ):
                return "time_format"
            if slot.start_minute == slot.end_minute:
                return "zero_length"
            if (
                slot.temperature_dc < FIRMWARE_TEMP_MIN_DC
                or slot.temperature_dc > FIRMWARE_TEMP_MAX_DC
            ):
                return "temperature_range"
            if is_dst_gap_minute(slot.start_minute) or is_dst_gap_minute(
                slot.end_minute
            ):
                return "boundary_dst_gap"
        if (
            isinstance(schedule.fallback_dc, bool)
            or not isinstance(schedule.fallback_dc, int)
        ):
            return "invalid_type"
        if (
            schedule.fallback_dc < FIRMWARE_TEMP_MIN_DC
            or schedule.fallback_dc > FIRMWARE_TEMP_MAX_DC
        ):
            return "temperature_range"
        if not is_valid_ignition_start(slots[0].start_minute):
            return "unsafe_ignition_time"
        if schedule.outside not in ("eco", "off"):
            return "outside_mode"
        for minute in range(MINUTE_COUNT):
            if slots[0].active_at(minute) and slots[1].active_at(minute):
                return "overlap"
    except Exception:
        return "invalid_type"
    return None


def validate_publication(schedule: Any) -> Optional[str]:
    """Valide un planning pour publication (firmware + règles produit).

    Retourne ``None`` si publiable, sinon le token exact (``temperature_range``,
    ``temperature_step``, ``outside_mode`` ou un token firmware). Ne lève
    jamais.
    """
    firmware_error = _validate_schedule(schedule)
    if firmware_error is not None:
        return firmware_error
    try:
        temps = (
            int(schedule.slots[0].temperature_dc),
            int(schedule.slots[1].temperature_dc),
            int(schedule.fallback_dc),
        )
        for value in temps:
            if value < DRAFT_TEMP_MIN_DC or value > DRAFT_TEMP_MAX_DC:
                return "temperature_range"
            if value % 10 != 0:
                return "temperature_step"
        if schedule.outside != "eco":
            return "outside_mode"
    except Exception:
        return "invalid_type"
    return None


# ---------------------------------------------------------------------------
# Parseur JSON strict (miroir octet par octet de ScheduleModel::parse)
# ---------------------------------------------------------------------------
class _Parser:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.pos = 0
        self.end = len(data)

    def _peek(self) -> Optional[int]:
        if self.pos >= self.end:
            return None
        return self.data[self.pos]

    def _consume(self, byte: int) -> bool:
        if self.pos < self.end and self.data[self.pos] == byte:
            self.pos += 1
            return True
        return False

    def skip_ws(self) -> None:
        while self.pos < self.end and self.data[self.pos] in _JSON_WS:
            self.pos += 1

    def _at_literal(self) -> bool:
        remaining = self.data[self.pos : self.end]
        return (
            remaining.startswith(b"true")
            or remaining.startswith(b"false")
            or remaining.startswith(b"null")
        )

    def _fail(self, token: str) -> None:
        raise _ScheduleError(token)

    def _begin_object(self) -> None:
        if self.pos >= self.end:
            self._fail("invalid_json")
        byte = self.data[self.pos]
        if byte == 0x7B:  # {
            self.pos += 1
            return
        if (
            byte in (0x5B, 0x22, 0x2D)  # [ " -
            or 0x30 <= byte <= 0x39
            or self._at_literal()
        ):
            self._fail("invalid_type")
        self._fail("invalid_json")

    def _expect_colon(self) -> None:
        self.skip_ws()
        if not self._consume(0x3A):
            self._fail("invalid_json")

    def _parse_string(self, out_size: int) -> bytes:
        self.skip_ws()
        if self.pos >= self.end:
            self._fail("invalid_json")
        if self.data[self.pos] != 0x22:
            byte = self.data[self.pos]
            if (
                byte in (0x7B, 0x5B, 0x2D)
                or 0x30 <= byte <= 0x39
                or self._at_literal()
            ):
                self._fail("invalid_type")
            self._fail("invalid_json")
        self.pos += 1
        out = bytearray()
        while self.pos < self.end:
            char = self.data[self.pos]
            self.pos += 1
            if char == 0x22:
                return bytes(out)
            if char < 0x20:
                self._fail("invalid_json")
            if char == 0x5C:
                if self.pos >= self.end:
                    self._fail("invalid_json")
                esc = self.data[self.pos]
                self.pos += 1
                if esc == 0x22:
                    char = 0x22
                elif esc == 0x5C:
                    char = 0x5C
                elif esc == 0x2F:
                    char = 0x2F
                elif esc == 0x62:
                    char = 0x08
                elif esc == 0x66:
                    char = 0x0C
                elif esc == 0x6E:
                    char = 0x0A
                elif esc == 0x72:
                    char = 0x0D
                elif esc == 0x74:
                    char = 0x09
                elif esc == 0x75:
                    if self.end - self.pos < 4:
                        self._fail("invalid_json")
                    code = 0
                    for _ in range(4):
                        h = self.data[self.pos]
                        self.pos += 1
                        if 0x30 <= h <= 0x39:
                            value = h - 0x30
                        elif 0x61 <= h <= 0x66:
                            value = h - 0x61 + 10
                        elif 0x41 <= h <= 0x46:
                            value = h - 0x41 + 10
                        else:
                            self._fail("invalid_json")
                        code = (code << 4) | value
                    if code > 0x7F:
                        self._fail("invalid_json")
                    char = code
                else:
                    self._fail("invalid_json")
            if len(out) + 1 >= out_size:
                self._fail("invalid_json")
            out.append(char)
        self._fail("invalid_json")

    def _parse_key(self) -> bytes:
        self.skip_ws()
        if self.pos >= self.end or self.data[self.pos] != 0x22:
            self._fail("invalid_json")
        return self._parse_string(24)

    def _parse_integer(self) -> int:
        self.skip_ws()
        if self.pos >= self.end:
            self._fail("invalid_json")
        byte = self.data[self.pos]
        if (
            byte in (0x22, 0x7B, 0x5B)
            or self._at_literal()
        ):
            self._fail("invalid_type")
        negative = False
        if byte == 0x2D:
            negative = True
            self.pos += 1
            if self.pos >= self.end or not (0x30 <= self.data[self.pos] <= 0x39):
                self._fail("invalid_json")
        if self.pos >= self.end or not (0x30 <= self.data[self.pos] <= 0x39):
            self._fail("invalid_json")
        if (
            self.data[self.pos] == 0x30
            and self.pos + 1 < self.end
            and 0x30 <= self.data[self.pos + 1] <= 0x39
        ):
            self._fail("invalid_json")
        value = 0
        overflow = False
        while self.pos < self.end and 0x30 <= self.data[self.pos] <= 0x39:
            if value > 100000000000:
                overflow = True
            else:
                value = value * 10 + (self.data[self.pos] - 0x30)
            self.pos += 1
        if self.pos < self.end and self.data[self.pos] in (0x2E, 0x65, 0x45):
            self._fail("invalid_type")
        if self.pos < self.end and self.data[self.pos] not in (
            0x20,
            0x09,
            0x0A,
            0x0D,
            0x2C,
            0x7D,
            0x5D,
        ):
            self._fail("invalid_json")
        if overflow:
            value = 1000000000000
        return -value if negative else value

    def _parse_time_value(self) -> int:
        raw = self._parse_string(8)
        minute = _parse_time_bytes(raw)
        if minute is None:
            self._fail("time_format")
        return minute

    def _parse_temperature(self) -> int:
        value = self._parse_integer()
        if value < FIRMWARE_TEMP_MIN_DC or value > FIRMWARE_TEMP_MAX_DC:
            self._fail("temperature_range")
        return value

    def _parse_slot_object(
        self, result: Dict[str, Any], assigned: List[bool]
    ) -> None:
        self.skip_ws()
        self._begin_object()
        seen_id = seen_start = seen_end = seen_temp = False
        id_text: Optional[bytes] = None
        start_minute = end_minute = temperature_dc = 0
        index: Optional[int] = None
        self.skip_ws()
        if self._consume(0x7D):
            self._fail("missing_field")
        while True:
            key = self._parse_key()
            self._expect_colon()
            if key == b"id":
                if seen_id:
                    self._fail("duplicate_key")
                seen_id = True
                id_text = self._parse_string(8)
                if id_text == b"jour":
                    index = 0
                elif id_text == b"nuit":
                    index = 1
                else:
                    self._fail("slot_id")
            elif key == b"start":
                if seen_start:
                    self._fail("duplicate_key")
                seen_start = True
                start_minute = self._parse_time_value()
            elif key == b"end":
                if seen_end:
                    self._fail("duplicate_key")
                seen_end = True
                end_minute = self._parse_time_value()
            elif key == b"temperature_dc":
                if seen_temp:
                    self._fail("duplicate_key")
                seen_temp = True
                temperature_dc = self._parse_temperature()
            else:
                self._fail("unknown_field")
            self.skip_ws()
            if self._consume(0x2C):
                continue
            if self._consume(0x7D):
                break
            self._fail("invalid_json")
        if not (seen_id and seen_start and seen_end and seen_temp):
            self._fail("missing_field")
        if index is None:
            self._fail("slot_id")
        if assigned[index]:
            self._fail("slot_id")
        assigned[index] = True
        result["slots"][index] = ScheduleSlot(
            id=SLOT_JOUR if index == 0 else SLOT_NUIT,
            start_minute=start_minute,
            end_minute=end_minute,
            temperature_dc=temperature_dc,
        )

    def _parse_slots(self, result: Dict[str, Any], assigned: List[bool]) -> None:
        self.skip_ws()
        if self.pos >= self.end:
            self._fail("invalid_json")
        if self.data[self.pos] != 0x5B:
            byte = self.data[self.pos]
            if (
                byte in (0x7B, 0x22, 0x2D)
                or 0x30 <= byte <= 0x39
                or self._at_literal()
            ):
                self._fail("invalid_type")
            self._fail("invalid_json")
        self.pos += 1
        count = 0
        self.skip_ws()
        if self._consume(0x5D):
            self._fail("slot_count")
        while True:
            if count >= 2:
                self._fail("slot_count")
            self._parse_slot_object(result, assigned)
            count += 1
            self.skip_ws()
            if self._consume(0x2C):
                continue
            if self._consume(0x5D):
                break
            self._fail("invalid_json")
        if count != 2:
            self._fail("slot_count")

    def _parse_fallback(self, result: Dict[str, Any]) -> None:
        self.skip_ws()
        self._begin_object()
        seen_temp = False
        temperature_dc = 0
        self.skip_ws()
        if self._consume(0x7D):
            self._fail("missing_field")
        while True:
            key = self._parse_key()
            self._expect_colon()
            if key == b"temperature_dc":
                if seen_temp:
                    self._fail("duplicate_key")
                seen_temp = True
                temperature_dc = self._parse_temperature()
            else:
                self._fail("unknown_field")
            self.skip_ws()
            if self._consume(0x2C):
                continue
            if self._consume(0x7D):
                break
            self._fail("invalid_json")
        if not seen_temp:
            self._fail("missing_field")
        result["fallback_dc"] = temperature_dc

    def _parse_outside(self, result: Dict[str, Any]) -> None:
        text = self._parse_string(8)
        if text == b"eco":
            result["outside"] = "eco"
        elif text == b"off":
            result["outside"] = "off"
        else:
            self._fail("outside_mode")

    def parse_root(self) -> Schedule:
        default = Schedule.default()
        result: Dict[str, Any] = {
            "slots": [default.slots[0], default.slots[1]],
            "fallback_dc": default.fallback_dc,
            "outside": "eco",
        }
        self.skip_ws()
        self._begin_object()
        seen_version = seen_slots = seen_fallback = seen_outside = False
        got_version = got_slots = got_fallback = False
        assigned = [False, False]
        version = 0
        self.skip_ws()
        if self._consume(0x7D):
            self._fail("missing_field")
        while True:
            key = self._parse_key()
            self._expect_colon()
            if key == b"version":
                if seen_version:
                    self._fail("duplicate_key")
                seen_version = True
                value = self._parse_integer()
                if value != SCHEMA_VERSION:
                    self._fail("unsupported_version")
                version = value
                got_version = True
            elif key == b"slots":
                if seen_slots:
                    self._fail("duplicate_key")
                seen_slots = True
                self._parse_slots(result, assigned)
                got_slots = True
            elif key == b"fallback":
                if seen_fallback:
                    self._fail("duplicate_key")
                seen_fallback = True
                self._parse_fallback(result)
                got_fallback = True
            elif key == b"outside":
                if seen_outside:
                    self._fail("duplicate_key")
                seen_outside = True
                self._parse_outside(result)
            else:
                self._fail("unknown_field")
            self.skip_ws()
            if self._consume(0x2C):
                continue
            if self._consume(0x7D):
                break
            self._fail("invalid_json")
        if not (got_version and got_slots and got_fallback):
            self._fail("missing_field")
        if version != SCHEMA_VERSION:
            self._fail("unsupported_version")
        self.skip_ws()
        if self.pos != self.end:
            self._fail("invalid_json")
        return Schedule(
            slots=(result["slots"][0], result["slots"][1]),
            fallback_dc=result["fallback_dc"],
            outside=result["outside"],
        )


def _parse_time_bytes(raw: bytes) -> Optional[int]:
    if len(raw) != 5 or raw[2] != 0x3A:
        return None
    for index in (0, 1, 3, 4):
        if not (0x30 <= raw[index] <= 0x39):
            return None
    hours = (raw[0] - 0x30) * 10 + (raw[1] - 0x30)
    minutes = (raw[3] - 0x30) * 10 + (raw[4] - 0x30)
    if hours > 23 or minutes > 59:
        return None
    return hours * 60 + minutes


def parse_schedule(
    payload: Any, *, max_input_bytes: int = MAX_INPUT_BYTES
) -> Tuple[Optional[Schedule], Optional[str]]:
    """Parse strict d'un planning JSON (miroir ScheduleModel::parse).

    Retourne ``(schedule, None)`` ou ``(None, token)``. Ne lève jamais.
    """
    try:
        if isinstance(payload, bytes):
            data = payload
        elif isinstance(payload, bytearray):
            data = bytes(payload)
        elif isinstance(payload, str):
            data = payload.encode("utf-8")
        else:
            return None, "invalid_json"
        if not data:
            return None, "invalid_json"
        try:
            limit = int(max_input_bytes)
        except (TypeError, ValueError):
            limit = MAX_INPUT_BYTES
        if limit < 0:
            limit = MAX_INPUT_BYTES
        if len(data) > limit:
            return None, "payload_too_large"
        parser = _Parser(data)
        schedule = parser.parse_root()
        error = _validate_schedule(schedule)
        if error is not None:
            return None, error
        return schedule, None
    except _ScheduleError as err:
        return None, err.token
    except Exception:
        return None, "invalid_json"


# ---------------------------------------------------------------------------
# Mapping Python strict (brouillon / service / panneau)
# ---------------------------------------------------------------------------
def _strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def from_mapping(mapping: Any) -> Tuple[Optional[Schedule], Optional[str]]:
    """Valide un mapping Python strict et retourne ``(Schedule, None)`` ou ``(None, token)``."""
    try:
        if not isinstance(mapping, Mapping):
            return None, "invalid_type"
        keys = set(mapping.keys())
        if keys - {"version", "slots", "fallback", "outside"}:
            return None, "unknown_field"
        if not {"version", "slots", "fallback"}.issubset(keys):
            return None, "missing_field"
        version = mapping.get("version")
        if not _strict_int(version):
            return None, "invalid_type"
        if version != SCHEMA_VERSION:
            return None, "unsupported_version"
        raw_slots = mapping.get("slots")
        if not isinstance(raw_slots, (list, tuple)):
            return None, "invalid_type"
        if len(raw_slots) != 2:
            return None, "slot_count"
        parsed_slots: List[Optional[ScheduleSlot]] = [None, None]
        for raw_slot in raw_slots:
            if not isinstance(raw_slot, Mapping):
                return None, "invalid_type"
            slot_keys = set(raw_slot.keys())
            if slot_keys - {"id", "start", "end", "temperature_dc"}:
                return None, "unknown_field"
            if not {"id", "start", "end", "temperature_dc"}.issubset(slot_keys):
                return None, "missing_field"
            slot_id = raw_slot.get("id")
            if not isinstance(slot_id, str):
                return None, "invalid_type"
            if slot_id not in (SLOT_JOUR, SLOT_NUIT):
                return None, "slot_id"
            start = raw_slot.get("start")
            end = raw_slot.get("end")
            if not isinstance(start, str) or not isinstance(end, str):
                return None, "invalid_type"
            start_minute = parse_time(start)
            if start_minute is None:
                return None, "time_format"
            end_minute = parse_time(end)
            if end_minute is None:
                return None, "time_format"
            temperature = raw_slot.get("temperature_dc")
            if not _strict_int(temperature):
                return None, "invalid_type"
            if (
                temperature < FIRMWARE_TEMP_MIN_DC
                or temperature > FIRMWARE_TEMP_MAX_DC
            ):
                return None, "temperature_range"
            index = 0 if slot_id == SLOT_JOUR else 1
            if parsed_slots[index] is not None:
                return None, "slot_id"
            parsed_slots[index] = ScheduleSlot(
                id=slot_id,
                start_minute=start_minute,
                end_minute=end_minute,
                temperature_dc=temperature,
            )
        raw_fallback = mapping.get("fallback")
        if not isinstance(raw_fallback, Mapping):
            return None, "invalid_type"
        fallback_keys = set(raw_fallback.keys())
        if fallback_keys - {"temperature_dc"}:
            return None, "unknown_field"
        if "temperature_dc" not in fallback_keys:
            return None, "missing_field"
        fallback_temp = raw_fallback.get("temperature_dc")
        if not _strict_int(fallback_temp):
            return None, "invalid_type"
        if (
            fallback_temp < FIRMWARE_TEMP_MIN_DC
            or fallback_temp > FIRMWARE_TEMP_MAX_DC
        ):
            return None, "temperature_range"
        outside = mapping.get("outside", "eco")
        if not isinstance(outside, str):
            return None, "invalid_type"
        if outside not in ("eco", "off"):
            return None, "outside_mode"
        if parsed_slots[0] is None or parsed_slots[1] is None:
            return None, "slot_count"
        schedule = Schedule(
            slots=(parsed_slots[0], parsed_slots[1]),
            fallback_dc=fallback_temp,
            outside=outside,
        )
        error = _validate_schedule(schedule)
        if error is not None:
            return None, error
        return schedule, None
    except Exception:
        return None, "invalid_type"


# ---------------------------------------------------------------------------
# Canonicalisation, payload, hash CRC32
# ---------------------------------------------------------------------------
def canonicalize(schedule: Any) -> str:
    """Sérialise en JSON compact à ordre fixe (miroir canonicalize firmware).

    Lève ``ValueError(token)`` si le planning est invalide ou dépasse 512 octets.
    """
    error = _validate_schedule(schedule)
    if error is not None:
        raise ValueError(error)
    jour, nuit = schedule.slots[0], schedule.slots[1]
    text = (
        '{{"version":{version},"slots":['
        '{{"id":"jour","start":"{js}","end":"{je}","temperature_dc":{jt}}},'
        '{{"id":"nuit","start":"{ns}","end":"{ne}","temperature_dc":{nt}}}'
        '],"fallback":{{"temperature_dc":{fb}}},"outside":"{outside}"}}'
    ).format(
        version=SCHEMA_VERSION,
        js=format_time(jour.start_minute),
        je=format_time(jour.end_minute),
        jt=int(jour.temperature_dc),
        ns=format_time(nuit.start_minute),
        ne=format_time(nuit.end_minute),
        nt=int(nuit.temperature_dc),
        fb=int(schedule.fallback_dc),
        outside=schedule.outside,
    )
    if len(text.encode("utf-8")) > MAX_CANONICAL_BYTES:
        raise ValueError("schedule_too_large")
    return text


def build_schedule_payload(schedule_or_mapping: Any) -> str:
    """Construit le payload canonique publiable (règles firmware + produit)."""
    if isinstance(schedule_or_mapping, Schedule):
        schedule = schedule_or_mapping
    else:
        schedule, token = from_mapping(schedule_or_mapping)
        if schedule is None:
            raise ValueError(token or "invalid_type")
    error = validate_publication(schedule)
    if error is not None:
        raise ValueError(error)
    text = canonicalize(schedule)
    if len(text.encode("utf-8")) > MAX_CANONICAL_BYTES:
        raise ValueError("schedule_too_large")
    if len(text.encode("utf-8")) > MAX_INPUT_BYTES:
        raise ValueError("payload_too_large")
    return text


def canonical_hash_hex(canonical_text: Any) -> str:
    """CRC32 réfléchi (identique firmware / zlib.crc32), 8 hex minuscules."""
    try:
        if isinstance(canonical_text, str):
            data = canonical_text.encode("utf-8")
        elif isinstance(canonical_text, (bytes, bytearray)):
            data = bytes(canonical_text)
        else:
            return ""
        return "{value:08x}".format(value=zlib.crc32(data) & 0xFFFFFFFF)
    except Exception:
        return ""


def schedule_hash_hex(schedule: Any) -> str:
    """Hash CRC32 du planning canonique (``""`` si planning invalide)."""
    try:
        return canonical_hash_hex(canonicalize(schedule))
    except Exception:
        return ""


# ---------------------------------------------------------------------------
# État schedule/state ESP
# ---------------------------------------------------------------------------
def _empty_state(error: Optional[str], hash_value: Any = None, accepted_at: Any = None) -> Dict[str, Any]:
    return {
        "valid": False,
        "hash": hash_value if isinstance(hash_value, str) and hash_value else None,
        "accepted_at": accepted_at if isinstance(accepted_at, str) and accepted_at else None,
        "schedule": None,
        "schedule_mapping": None,
        "error": error,
    }


def extract_schedule_state(value: Any) -> Dict[str, Any]:
    """Extrait le planning de l'enveloppe ESP ``schedule/state`` (dict ou JSON str).

    Vérifie que le hash recalculé correspond au hash de l'enveloppe
    (``hash_mismatch`` sinon). Ne lève jamais.
    """
    try:
        raw = value
        if isinstance(raw, (str, bytes, bytearray)):
            if isinstance(raw, (bytes, bytearray)):
                try:
                    raw = bytes(raw).decode("utf-8")
                except Exception:
                    return _empty_state("invalid_json")
            try:
                raw = json.loads(raw)
            except (ValueError, TypeError, RecursionError):
                return _empty_state("invalid_json")
        if not isinstance(raw, Mapping):
            return _empty_state("invalid_type")
        hash_value = raw.get("hash")
        accepted_at = raw.get("accepted_at")
        valid_flag = raw.get("valid")
        if valid_flag is False:
            reason = raw.get("reason")
            error = (
                reason.strip()
                if isinstance(reason, str) and reason.strip()
                else "invalid"
            )
            return _empty_state(error, hash_value, accepted_at)
        if valid_flag is not True:
            return _empty_state("invalid", hash_value, accepted_at)
        if "version" in raw:
            version = raw.get("version")
            if not _strict_int(version):
                return _empty_state("invalid_type", hash_value, accepted_at)
            if version != SCHEMA_VERSION:
                return _empty_state("unsupported_version", hash_value, accepted_at)
        if "schedule" not in raw:
            return _empty_state("missing_field", hash_value, accepted_at)
        schedule_raw = raw.get("schedule")
        if isinstance(schedule_raw, Schedule):
            schedule = schedule_raw
            token = None
        elif isinstance(schedule_raw, Mapping):
            schedule, token = from_mapping(schedule_raw)
        elif isinstance(schedule_raw, (str, bytes, bytearray)):
            schedule, token = parse_schedule(schedule_raw)
        else:
            return _empty_state("invalid_type", hash_value, accepted_at)
        if schedule is None:
            return _empty_state(token or "invalid_type", hash_value, accepted_at)
        computed = schedule_hash_hex(schedule)
        if not isinstance(hash_value, str) or not hash_value or computed != hash_value:
            return _empty_state("hash_mismatch", hash_value, accepted_at)
        return {
            "valid": True,
            "hash": hash_value,
            "accepted_at": accepted_at if isinstance(accepted_at, str) else None,
            "schedule": schedule,
            "schedule_mapping": schedule.to_mapping(),
            "error": None,
        }
    except Exception:
        return _empty_state("invalid_type")


# ---------------------------------------------------------------------------
# Diff, aperçu 24 h, résumé
# ---------------------------------------------------------------------------
def _coerce_schedule(value: Any) -> Optional[Schedule]:
    if isinstance(value, Schedule):
        return value
    if isinstance(value, Mapping):
        schedule, token = from_mapping(value)
        return schedule if token is None else None
    if isinstance(value, (str, bytes, bytearray)):
        schedule, token = parse_schedule(value)
        return schedule if token is None else None
    return None


def diff_schedules(esp: Any, draft: Any) -> List[Dict[str, Any]]:
    """Changements structurés ESP -> brouillon (liste vide si identiques/invalides)."""
    try:
        left = _coerce_schedule(esp)
        right = _coerce_schedule(draft)
        if left is None or right is None:
            return []
        changes: List[Dict[str, Any]] = []
        left_by_id = {slot.id: slot for slot in left.slots}
        right_by_id = {slot.id: slot for slot in right.slots}
        for slot_id in (SLOT_JOUR, SLOT_NUIT):
            before_slot = left_by_id.get(slot_id)
            after_slot = right_by_id.get(slot_id)
            if before_slot is None or after_slot is None:
                continue
            if before_slot.start_minute != after_slot.start_minute:
                changes.append(
                    {
                        "slot": slot_id,
                        "field": "start",
                        "before": format_time(before_slot.start_minute),
                        "after": format_time(after_slot.start_minute),
                    }
                )
            if before_slot.end_minute != after_slot.end_minute:
                changes.append(
                    {
                        "slot": slot_id,
                        "field": "end",
                        "before": format_time(before_slot.end_minute),
                        "after": format_time(after_slot.end_minute),
                    }
                )
            if before_slot.temperature_dc != after_slot.temperature_dc:
                changes.append(
                    {
                        "slot": slot_id,
                        "field": "temperature_dc",
                        "before": int(before_slot.temperature_dc),
                        "after": int(after_slot.temperature_dc),
                    }
                )
        if left.fallback_dc != right.fallback_dc:
            changes.append(
                {
                    "slot": "fallback",
                    "field": "temperature_dc",
                    "before": int(left.fallback_dc),
                    "after": int(right.fallback_dc),
                }
            )
        if left.outside != right.outside:
            changes.append(
                {
                    "slot": "outside",
                    "field": "outside",
                    "before": left.outside,
                    "after": right.outside,
                }
            )
        return changes
    except Exception:
        return []


def preview_24h(schedule: Any) -> List[Dict[str, Any]]:
    """Segments contigus couvrant exactement 24 h (0..1440)."""
    try:
        if not isinstance(schedule, Schedule):
            return []
        if _validate_schedule(schedule) is not None:
            return []
        segments: List[Dict[str, Any]] = []
        for minute in range(MINUTE_COUNT):
            slot_token = schedule.active_slot(minute) or "fallback"
            temperature_dc = schedule.active_temperature_dc(minute)
            if (
                segments
                and segments[-1]["slot"] == slot_token
                and segments[-1]["temperature_dc"] == int(temperature_dc)
                and segments[-1]["end_minute"] == minute
            ):
                segments[-1]["end_minute"] = minute + 1
            else:
                segments.append(
                    {
                        "start_minute": minute,
                        "end_minute": minute + 1,
                        "slot": slot_token,
                        "temperature_dc": int(temperature_dc),
                    }
                )
        return segments
    except Exception:
        return []


def summarize(schedule: Any) -> Dict[str, Any]:
    """Résumé borné d'un planning (2 créneaux, fallback, outside, taille, hash)."""
    try:
        if not isinstance(schedule, Schedule):
            return {}
        canonical = canonicalize(schedule)
        return {
            "version": SCHEMA_VERSION,
            "slot_count": len(schedule.slots),
            "slots": [
                {
                    "id": slot.id,
                    "start": format_time(slot.start_minute),
                    "end": format_time(slot.end_minute),
                    "temperature_dc": int(slot.temperature_dc),
                }
                for slot in schedule.slots
            ],
            "fallback": {"temperature_dc": int(schedule.fallback_dc)},
            "fallback_dc": int(schedule.fallback_dc),
            "outside": schedule.outside,
            "canonical_bytes": len(canonical.encode("utf-8")),
            "hash": canonical_hash_hex(canonical),
        }
    except Exception:
        return {}


# ---------------------------------------------------------------------------
# Brouillon persistant
# ---------------------------------------------------------------------------
def _clean_optional(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            return None
        return value
    return None


def export_draft_state(
    schedule: Any,
    *,
    source_hash: Optional[str] = None,
    updated_at: Any = None,
) -> Dict[str, Any]:
    """Exporte l'état de brouillon v1 (jamais appliqué, jamais publié)."""
    if isinstance(schedule, Schedule):
        target = schedule
    else:
        target, token = from_mapping(schedule)
        if target is None:
            raise ValueError(token or "invalid_type")
    error = validate_publication(target)
    if error is not None:
        raise ValueError(error)
    digest = schedule_hash_hex(target)
    if not digest:
        raise ValueError("invalid_schedule")
    return {
        "v": 1,
        "draft": target.to_mapping(),
        "hash": digest,
        "source_hash": source_hash if isinstance(source_hash, str) and source_hash else None,
        "updated_at": _clean_optional(updated_at),
        "applied": False,
    }


def restore_draft_state(data: Any) -> Optional[Dict[str, Any]]:
    """Restaure strictement un brouillon v1 publiable et cohérent, sinon ``None``.

    Ne lève jamais, ne publie jamais, n'applique jamais.
    """
    try:
        if not isinstance(data, Mapping):
            return None
        version = data.get("v")
        if not _strict_int(version) or version != 1:
            return None
        if data.get("applied") is not False:
            return None
        stored_hash = data.get("hash")
        if not isinstance(stored_hash, str) or not stored_hash:
            return None
        raw_draft = data.get("draft")
        if not isinstance(raw_draft, Mapping):
            return None
        schedule, token = from_mapping(raw_draft)
        if schedule is None:
            return None
        if validate_publication(schedule) is not None:
            return None
        computed = schedule_hash_hex(schedule)
        if not computed or computed != stored_hash:
            return None
        return {
            "v": 1,
            "draft": schedule.to_mapping(),
            "hash": computed,
            "source_hash": data.get("source_hash")
            if isinstance(data.get("source_hash"), str)
            and data.get("source_hash")
            else None,
            "updated_at": _clean_optional(data.get("updated_at")),
            "applied": False,
        }
    except Exception:
        return None


def draft_diverges(draft: Any, esp_state: Any) -> bool:
    """Vrai si un brouillon existe et diffère (ou si l'ESP est absent/invalide)."""
    try:
        if draft is None:
            return False
        draft_schedule: Optional[Schedule] = None
        if isinstance(draft, Schedule):
            draft_schedule = draft
        elif isinstance(draft, Mapping):
            if "draft" in draft and "hash" in draft and "v" in draft:
                restored = restore_draft_state(draft)
                if restored is not None:
                    draft_schedule = _coerce_schedule(restored.get("draft"))
            else:
                draft_schedule = _coerce_schedule(draft)
        elif isinstance(draft, (str, bytes, bytearray)):
            draft_schedule = _coerce_schedule(draft)
        if draft_schedule is None:
            return True
        if esp_state is None:
            return True
        esp_schedule: Optional[Schedule] = None
        if isinstance(esp_state, Schedule):
            esp_schedule = esp_state
        elif isinstance(esp_state, Mapping):
            if "valid" in esp_state and (
                "schedule" in esp_state
                or "schedule_mapping" in esp_state
                or "error" in esp_state
            ):
                if esp_state.get("valid") is not True:
                    return True
                extracted = extract_schedule_state(
                    {
                        "valid": True,
                        "hash": esp_state.get("hash"),
                        "schedule": esp_state.get("schedule")
                        if esp_state.get("schedule") is not None
                        else esp_state.get("schedule_mapping"),
                    }
                )
                if not extracted["valid"]:
                    return True
                esp_schedule = extracted["schedule"]
            elif "schedule" in esp_state or "valid" in esp_state:
                extracted = extract_schedule_state(esp_state)
                if not extracted["valid"]:
                    return True
                esp_schedule = extracted["schedule"]
            else:
                esp_schedule = _coerce_schedule(esp_state)
        elif isinstance(esp_state, (str, bytes, bytearray)):
            extracted = extract_schedule_state(esp_state)
            if not extracted["valid"]:
                return True
            esp_schedule = extracted["schedule"]
        if esp_schedule is None:
            return True
        try:
            draft_canonical = canonicalize(draft_schedule)
            esp_canonical = canonicalize(esp_schedule)
        except ValueError:
            return True
        return (
            draft_canonical != esp_canonical
            or schedule_hash_hex(draft_schedule) != schedule_hash_hex(esp_schedule)
        )
    except Exception:
        return True


# ---------------------------------------------------------------------------
# Confirmation de publication
# ---------------------------------------------------------------------------
def _snapshot_fresh(snapshot: Mapping[str, Any]) -> bool:
    if "fresh" in snapshot:
        return snapshot.get("fresh") is True
    return snapshot.get("bridge_online") is True


def _fresh_at(value: Any, sent_epoch: Any, skew_s: Any) -> bool:
    parsed = parse_iso_offset(value)
    if parsed is None:
        return False
    try:
        reference = float(sent_epoch)
        skew = float(skew_s)
    except (TypeError, ValueError, OverflowError):
        return False
    if not math.isfinite(reference) or not math.isfinite(skew) or skew < 0:
        return False
    try:
        at_epoch = parsed.timestamp()
    except (OverflowError, OSError, ValueError):
        return False
    return at_epoch >= reference - skew


def schedule_publish_outcome(
    command: Any,
    snapshot: Any,
    sent_epoch: Any,
    skew_s: float = 5.0,
) -> Tuple[str, str]:
    """Évalue la preuve fraîche de confirmation d'un ``schedule/set``.

    Retourne ``(état, détail)`` avec ``état`` dans
    ``{"pending", "confirmed", "rejected"}``. Seule une preuve fraîche
    complète confirme ; un rejet n'est jamais transformé en succès.
    """
    try:
        command_map = command if isinstance(command, Mapping) else {}
        snap = snapshot if isinstance(snapshot, Mapping) else {}
        if command_map.get("action") not in (None, "publish_schedule"):
            return "pending", "invalid_command_record"
        suffix = command_map.get("suffix")
        if suffix not in (None, "schedule/set"):
            return "pending", "invalid_command_record"
        expected_hash = command_map.get("hash")
        expected_canonical = command_map.get("canonical")
        if not isinstance(expected_hash, str) or not expected_hash:
            return "pending", "invalid_command_record"
        if not isinstance(expected_canonical, str) or not expected_canonical:
            return "pending", "invalid_command_record"
        if not _snapshot_fresh(snap):
            return "pending", "awaiting_fresh_state"
        status_raw = snap.get("schedule_status")
        status_map = status_raw if isinstance(status_raw, Mapping) else {}
        if not status_map:
            return "pending", "pending"
        if not _fresh_at(status_map.get("at"), sent_epoch, skew_s):
            return "pending", "awaiting_fresh_timestamp"
        status_text = (
            status_map.get("status").strip()
            if isinstance(status_map.get("status"), str)
            else ""
        )
        reason_text = (
            status_map.get("reason").strip()
            if isinstance(status_map.get("reason"), str)
            else ""
        )
        status_lower = status_text.lower()
        reason_lower = reason_text.lower()
        if status_lower.startswith("rejected:") or status_lower == "rejected":
            return "rejected", status_text
        if reason_lower.startswith("rejected:") or (
            reason_lower == "rejected" and not status_lower.startswith("validated")
        ):
            return "rejected", reason_text
        if status_text not in ("validated", "validated:unchanged"):
            return "pending", status_text or "pending"
        if status_map.get("hash") != expected_hash:
            return "pending", "hash_mismatch"
        extracted = extract_schedule_state(snap.get("schedule_state"))
        if not extracted.get("valid"):
            return "pending", extracted.get("error") or "awaiting_schedule_state"
        if extracted.get("hash") != expected_hash:
            return "pending", "state_hash_mismatch"
        state_schedule = extracted.get("schedule")
        if not isinstance(state_schedule, Schedule):
            return "pending", "awaiting_schedule_state"
        try:
            state_canonical = canonicalize(state_schedule)
        except ValueError:
            return "pending", "state_schedule_invalid"
        if state_canonical != expected_canonical:
            return "pending", "state_schedule_mismatch"
        return "confirmed", status_text
    except Exception:
        return "pending", "pending"


# ---------------------------------------------------------------------------
# Messages de refus (fidèles v2 planning_publier.json + équivalent EN)
# ---------------------------------------------------------------------------
_FR_REJECTION_MESSAGES: Dict[str, str] = {
    "invalid_json": "Refusé : programme illisible — ancien programme conservé",
    "duplicate_key": "Refusé : clé JSON dupliquée — ancien programme conservé",
    "unknown_field": "Refusé : champ inconnu — ancien programme conservé",
    "unsupported_version": "Refusé : version de programme non supportée — ancien programme conservé",
    "missing_field": "Refusé : champ manquant — ancien programme conservé",
    "invalid_type": "Refusé : type de champ invalide — ancien programme conservé",
    "slot_count": "Refusé : 2 créneaux requis — ancien programme conservé",
    "slot_id": "Refusé : identifiants de créneaux invalides — ancien programme conservé",
    "time_format": "Refusé : format d'heure invalide — ancien programme conservé",
    "zero_length": "Refusé : créneau de durée nulle — ancien programme conservé",
    "overlap": "Refusé : chevauchement — ancien programme conservé",
    "boundary_dst_gap": "Refusé : borne 02:00–02:59 interdite — ancien programme conservé",
    "unsafe_ignition_time": "Refusé : début Jour hors 04:00–12:00 — ancien programme conservé",
    "temperature_range": "Refusé : température hors 17–23 °C — ancien programme conservé",
    "temperature_step": "Refusé : température hors pas de 1 °C — ancien programme conservé",
    "outside_mode": "Refusé : mode hors créneau invalide — ancien programme conservé",
    "payload_too_large": "Refusé : programme trop grand",
    "schedule_too_large": "Refusé : programme trop grand",
    "write_in_flight": "Refusé : écriture en cours — réessayez",
    "busy": "Refusé : écriture en cours — réessayez",
    "store_failed": "Refusé : stockage poêle — ancien programme conservé",
    "authority": "Refusé : autorité — ancien programme conservé",
    "safe": "Refusé : mode safe — ancien programme conservé",
    "rejected": "Refusé : programme refusé — ancien programme conservé",
}

_EN_REJECTION_MESSAGES: Dict[str, str] = {
    "invalid_json": "Refused: unreadable schedule — previous schedule kept",
    "duplicate_key": "Refused: duplicate JSON key — previous schedule kept",
    "unknown_field": "Refused: unknown field — previous schedule kept",
    "unsupported_version": "Refused: unsupported schedule version — previous schedule kept",
    "missing_field": "Refused: missing field — previous schedule kept",
    "invalid_type": "Refused: invalid field type — previous schedule kept",
    "slot_count": "Refused: 2 slots required — previous schedule kept",
    "slot_id": "Refused: invalid slot ids — previous schedule kept",
    "time_format": "Refused: invalid time format — previous schedule kept",
    "zero_length": "Refused: zero-length slot — previous schedule kept",
    "overlap": "Refused: overlap — previous schedule kept",
    "boundary_dst_gap": "Refused: 02:00–02:59 boundary forbidden — previous schedule kept",
    "unsafe_ignition_time": "Refused: Day start outside 04:00–12:00 — previous schedule kept",
    "temperature_range": "Refused: temperature outside 17–23 °C — previous schedule kept",
    "temperature_step": "Refused: temperature must be a 1 °C step — previous schedule kept",
    "outside_mode": "Refused: invalid outside mode — previous schedule kept",
    "payload_too_large": "Refused: schedule too large",
    "schedule_too_large": "Refused: schedule too large",
    "write_in_flight": "Refused: write in progress — try again",
    "busy": "Refused: write in progress — try again",
    "store_failed": "Refused: stove storage — previous schedule kept",
    "authority": "Refused: authority — previous schedule kept",
    "safe": "Refused: safe mode — previous schedule kept",
    "rejected": "Refused: schedule rejected — previous schedule kept",
}

_REJECTION_ORDER: Sequence[str] = (
    "invalid_json",
    "duplicate_key",
    "unknown_field",
    "unsupported_version",
    "missing_field",
    "invalid_type",
    "slot_count",
    "slot_id",
    "time_format",
    "zero_length",
    "overlap",
    "boundary_dst_gap",
    "unsafe_ignition_time",
    "temperature_range",
    "temperature_step",
    "outside_mode",
    "payload_too_large",
    "schedule_too_large",
    "write_in_flight",
    "busy",
    "store_failed",
    "authority",
    "safe",
    "rejected",
)


def schedule_rejection_message(token: Any, language: str = "fr") -> str:
    """Message de refus lisible FR/EN fidèle au script v2 (jamais « C'est noté »)."""
    messages = (
        _EN_REJECTION_MESSAGES
        if isinstance(language, str) and language.lower().startswith("en")
        else _FR_REJECTION_MESSAGES
    )
    raw = token.strip().lower() if isinstance(token, str) else ""
    for key in _REJECTION_ORDER:
        if key in raw:
            return messages[key]
    if raw in ("payload_too_large", "schedule_too_large"):
        return messages["payload_too_large"]
    return (
        "Not confirmed — Try again"
        if messages is _EN_REJECTION_MESSAGES
        else "Non confirmé — Réessayer"
    )


__all__ = [
    "DEFAULT_HASH",
    "DRAFT_TEMP_MAX_DC",
    "DRAFT_TEMP_MIN_DC",
    "DST_GAP_END_MINUTE",
    "DST_GAP_START_MINUTE",
    "FIRMWARE_TEMP_MAX_DC",
    "FIRMWARE_TEMP_MIN_DC",
    "IGNITION_START_MAX_MINUTE",
    "IGNITION_START_MIN_MINUTE",
    "MAX_CANONICAL_BYTES",
    "MAX_INPUT_BYTES",
    "MINUTE_COUNT",
    "SCHEMA_VERSION",
    "SLOT_JOUR",
    "SLOT_NONE",
    "SLOT_NUIT",
    "Schedule",
    "ScheduleSlot",
    "build_schedule_payload",
    "canonical_hash_hex",
    "canonicalize",
    "diff_schedules",
    "draft_diverges",
    "export_draft_state",
    "extract_schedule_state",
    "format_time",
    "from_mapping",
    "is_dst_gap_minute",
    "is_valid_ignition_start",
    "parse_schedule",
    "parse_time",
    "preview_24h",
    "restore_draft_state",
    "schedule_hash_hex",
    "schedule_publish_outcome",
    "schedule_rejection_message",
    "summarize",
    "validate_publication",
]
