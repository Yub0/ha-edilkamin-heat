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


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture(autouse=True)
def _clean_pure_stub_packages():
    """Remove pure_import stub packages so HA can load the real integration package."""
    for name in list(sys.modules):
        if name == "custom_components" or name.startswith("custom_components.edilkamin_heat"):
            mod = sys.modules[name]
            if getattr(mod, "__file__", None) is None:
                del sys.modules[name]
    yield
