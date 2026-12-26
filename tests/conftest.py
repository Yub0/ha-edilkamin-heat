"""Configuration pytest (hors ligne). Aucun import Home Assistant ici."""
from __future__ import annotations

import sys
import pytest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TESTS_DIR.parent
for path in (str(ROOT_DIR), str(TESTS_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)


@pytest.fixture(scope="session", autouse=True)
def mock_bluetooth_adapters():
    """Override pytest-homeassistant fixture incompatible with installed habluetooth."""
    yield
