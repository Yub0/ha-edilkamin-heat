"""Chargeur de fixtures relatif à tests/fixtures (stdlib uniquement, hors ligne)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def load_fixture(name: str) -> Any:
    """Charge un fichier JSON de tests/fixtures par son nom (ex. 'golden_states')."""
    filename = name if name.endswith(".json") else f"{name}.json"
    path = FIXTURES_DIR / filename
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def golden_states() -> Any:
    return load_fixture("golden_states")


def invalid_payloads() -> Any:
    return load_fixture("invalid_payloads")


def boundaries() -> Any:
    return load_fixture("boundaries")
