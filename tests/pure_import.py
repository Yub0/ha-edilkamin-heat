"""Importe les modules purs de custom_components/edilkamin_heat sans exécuter __init__.py (HA)."""
from __future__ import annotations

import importlib
import sys
import types
from pathlib import Path

INTEGRATION_ROOT = Path(__file__).resolve().parents[1]
CUSTOM_COMPONENTS_DIR = INTEGRATION_ROOT / "custom_components"
PACKAGE_DIR = CUSTOM_COMPONENTS_DIR / "edilkamin_heat"
PACKAGE_NAME = "custom_components.edilkamin_heat"


def ensure_stub_package() -> None:
    """Installe un package factice pour éviter d'importer homeassistant via __init__.py."""
    if "custom_components" not in sys.modules:
        stub = types.ModuleType("custom_components")
        stub.__path__ = [str(CUSTOM_COMPONENTS_DIR)]  # type: ignore[attr-defined]
        sys.modules["custom_components"] = stub
    if PACKAGE_NAME not in sys.modules:
        pkg = types.ModuleType(PACKAGE_NAME)
        pkg.__path__ = [str(PACKAGE_DIR)]  # type: ignore[attr-defined]
        sys.modules[PACKAGE_NAME] = pkg


def load_pure(module_name: str):
    """Charge custom_components.edilkamin_heat.<module_name> en mode pur (sans HA)."""
    ensure_stub_package()
    return importlib.import_module(f"{PACKAGE_NAME}.{module_name}")
