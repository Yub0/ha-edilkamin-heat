"""Integrated panels registration for Edilkamin Heat (M1-M4, HA UI kit v5).

Registers two ``panel_custom`` web components backed by static files served by
Home Assistant:

* parent panel (``require_admin=False``): one-column, zero-jargon, actions
  gated by runtime config;
* admin panel (``require_admin=True``): Diagnostic / Planning / Security tabs
  (v5 hierarchy), actions gated by runtime config, with a one-click
  diagnostics download link.

Both frontends are built on Home Assistant UI kit elements (``ha-card``,
``ha-icon``, ``ha-button``, ``ha-alert``, ``ha-dialog``, ``ha-form``,
``ha-selector``, design tokens ``--ha-*``) and built-in Lovelace cards loaded
via ``window.loadCardHelpers()`` (see ``docs/UI_KIT.md``). No external plugin
(Mushroom/card-mod/HACS dependency) or network resource is used. The frontend
JS files embed a faithful copy of ``ui_strings.PANEL_STRINGS`` (see comment at
the top of each JS file); QA can check parity offline.

Registration is defensive: if a Home Assistant API is missing or a path is
already registered, the integration still sets up and only logs at debug.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from .const import (
    CONF_CONTACT_NAME,
    CONF_CONTACT_PHONE,
    DOMAIN,
    LOGGER,
)

FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"
STATIC_URL_PATH = "/edilkamin_heat/frontend"
STATIC_DIR_NAME = "edilkamin_heat_frontend"
PARENT_ELEMENT = "edilkamin-parent-panel"
ADMIN_ELEMENT = "edilkamin-admin-panel"


def parent_panel_path(bridge_id: str) -> str:
    return "edilkamin-heat-parent-{bridge}".format(bridge=str(bridge_id).lower())


def admin_panel_path(bridge_id: str) -> str:
    return "edilkamin-heat-admin-{bridge}".format(bridge=str(bridge_id).lower())


def panel_specs(
    bridge_id: str,
    entry_id: str = "",
    parent_actions_enabled: bool = False,
    admin_actions_enabled: bool = False,
    admin_planning_enabled: bool = False,
    parent_contact: str = "",
    language: str = "fr",
) -> List[Dict[str, Any]]:
    """Return declarative panel registration specs for one bridge entry.

    Action/planning flags default to ``False`` (read-only panels); the runtime
    only sets them true when the matching capability is enabled, the required
    M3/M4/M5 gates are ready and observe is false (never in live runs). Only
    the strict boolean ``True`` enables a flag. ``parent_contact`` is optional
    display text for the parent reminder (name/phone configured by the admin).
    """
    bridge = str(bridge_id).lower()
    contact = parent_contact.strip()[:120] if isinstance(parent_contact, str) else ""
    english = isinstance(language, str) and language.lower().startswith("en")
    config = {
        "bridge_id": str(bridge_id),
        "entry_id": entry_id,
        "parent_actions_enabled": bool(parent_actions_enabled is True),
        "admin_actions_enabled": bool(admin_actions_enabled is True),
        "admin_planning_enabled": bool(admin_planning_enabled is True),
        "parent_contact": contact,
    }
    return [
        {
            "url_path": parent_panel_path(bridge),
            "webcomponent_name": PARENT_ELEMENT,
            "sidebar_title": "Heating" if english else "Chauffage",
            "sidebar_icon": "mdi:fire",
            "module_url": "{base}/edilkamin-parent-panel.js".format(
                base=STATIC_URL_PATH
            ),
            "require_admin": False,
            "embed_iframe": False,
            "config": dict(config),
        },
        {
            "url_path": admin_panel_path(bridge),
            "webcomponent_name": ADMIN_ELEMENT,
            "sidebar_title": (
                "Heating — Administration" if english else "Chauffage — Administration"
            ),
            "sidebar_icon": "mdi:shield-search",
            "module_url": "{base}/edilkamin-admin-panel.js".format(
                base=STATIC_URL_PATH
            ),
            "require_admin": True,
            "embed_iframe": False,
            "config": {
                key: value
                for key, value in config.items()
                if key != "parent_contact"
            },
        },
    ]


def _register_static_path(hass: Any) -> None:
    """Register the frontend static directory once per HA instance."""
    data = hass.data.setdefault(DOMAIN, {})
    if data.get("static_path_registered"):
        return
    if not FRONTEND_DIR.is_dir():
        LOGGER.debug("Frontend directory missing: %s", FRONTEND_DIR)
        return
    try:
        from homeassistant.components.http import StaticPathConfig  # type: ignore
    except Exception:
        StaticPathConfig = None  # type: ignore
    try:
        if StaticPathConfig is not None and hasattr(
            hass.http, "async_register_static_paths"
        ):
            config = StaticPathConfig(STATIC_URL_PATH, str(FRONTEND_DIR), False)
            result = hass.http.async_register_static_paths([config])
            if hasattr(result, "__await__"):
                # Caller handles async registration in async_setup_panels.
                data["_pending_static_result"] = result
        elif hasattr(hass.http, "async_register_static_path"):
            try:
                hass.http.async_register_static_path(
                    STATIC_URL_PATH, str(FRONTEND_DIR), False
                )
            except TypeError:
                hass.http.async_register_static_path(
                    STATIC_URL_PATH, str(FRONTEND_DIR)
                )
        else:
            LOGGER.debug("No static path API available on hass.http")
            return
        data["static_path_registered"] = True
    except Exception:
        LOGGER.debug("Static path registration skipped", exc_info=True)


async def async_register_panels(hass: Any, entry: Any) -> List[str]:
    """Register the parent and admin panels for one entry (idempotent)."""
    data = hass.data.setdefault(DOMAIN, {})
    registered: Dict[str, Any] = data.setdefault("panels", {})
    runtime = getattr(entry, "runtime_data", None)
    bridge_id = getattr(runtime, "bridge_id", None)
    if bridge_id is None:
        bridge_data = getattr(entry, "data", {}) or {}
        bridge_id = str(bridge_data.get("bridge_id") or "unknown")
    entry_id = str(getattr(entry, "entry_id", "") or "")
    flags = getattr(runtime, "flags", None) if runtime is not None else None
    gates = getattr(runtime, "gates", None) if runtime is not None else None
    gates_ready = False
    if gates is not None:
        method = getattr(gates, "m3_actions_ready", None)
        if callable(method):
            try:
                gates_ready = method() is True
            except Exception:  # pragma: no cover - defensive
                gates_ready = False
    observe = bool(getattr(flags, "observe", True)) if flags is not None else True
    parent_actions_enabled = bool(
        gates_ready
        and not observe
        and getattr(flags, "parent_actions", False) is True
    )
    admin_actions_enabled = bool(
        gates_ready
        and not observe
        and getattr(flags, "safe_reset_admin", False) is True
    )
    m4_ready = False
    if gates is not None:
        method = getattr(gates, "m4_planning_ready", None)
        if callable(method):
            try:
                m4_ready = method() is True
            except Exception:  # pragma: no cover - defensive
                m4_ready = False
    admin_planning_enabled = bool(
        m4_ready
        and not observe
        and getattr(flags, "admin_planning", False) is True
    )

    _register_static_path(hass)
    pending = data.pop("_pending_static_result", None)
    if pending is not None:
        try:
            await pending
            data["static_path_registered"] = True
        except Exception:
            LOGGER.debug("Static path async registration failed", exc_info=True)

    try:
        from homeassistant.components import panel_custom
    except Exception:  # pragma: no cover - HA always provides panel_custom
        LOGGER.debug("panel_custom unavailable; panels not registered")
        return []

    options = dict(getattr(entry, "options", {}) or {})
    contact_name = str(options.get(CONF_CONTACT_NAME) or "").strip()
    contact_phone = str(options.get(CONF_CONTACT_PHONE) or "").strip()
    if contact_name and contact_phone:
        parent_contact = "{name} — {phone}".format(
            name=contact_name, phone=contact_phone
        )
    else:
        parent_contact = contact_name or contact_phone
    try:
        language = str(hass.config.language or "fr")
    except Exception:  # pragma: no cover - defensive
        language = "fr"
    paths: List[str] = []
    for spec in panel_specs(
        str(bridge_id),
        entry_id,
        parent_actions_enabled=parent_actions_enabled,
        admin_actions_enabled=admin_actions_enabled,
        admin_planning_enabled=admin_planning_enabled,
        parent_contact=parent_contact,
        language=language,
    ):
        url_path = spec["url_path"]
        if url_path in registered:
            paths.append(url_path)
            continue
        try:
            register_kwargs = {
                "webcomponent_name": spec["webcomponent_name"],
                "frontend_url_path": url_path,
                "sidebar_title": spec["sidebar_title"],
                "sidebar_icon": spec["sidebar_icon"],
                "module_url": spec["module_url"],
                "config": spec["config"],
                "embed_iframe": spec["embed_iframe"],
            }
            if spec["require_admin"]:
                result = panel_custom.async_register_panel(
                    hass, require_admin=True, **register_kwargs
                )
            else:
                result = panel_custom.async_register_panel(
                    hass, require_admin=False, **register_kwargs
                )
            if hasattr(result, "__await__"):
                await result
            registered[url_path] = {
                "entry_id": entry_id,
                "bridge_id": str(bridge_id),
                "require_admin": spec["require_admin"],
            }
            paths.append(url_path)
        except Exception:
            LOGGER.debug("Panel registration failed for %s", url_path, exc_info=True)
    return paths


async def async_unregister_panels(hass: Any, entry: Any) -> None:
    """Remove panels registered for one entry (best effort, never raises)."""
    data = hass.data.get(DOMAIN, {})
    registered: Dict[str, Any] = data.get("panels", {}) if isinstance(data, dict) else {}
    entry_id = str(getattr(entry, "entry_id", "") or "")
    targets = [
        path
        for path, meta in list(registered.items())
        if isinstance(meta, dict) and meta.get("entry_id") == entry_id
    ]
    if not targets:
        return
    removed_paths: List[str] = []
    try:
        from homeassistant.components import frontend
    except Exception:  # pragma: no cover
        frontend = None  # type: ignore
    for path in targets:
        try:
            if frontend is not None and hasattr(frontend, "async_remove_panel"):
                frontend.async_remove_panel(hass, path)
            else:
                panel_custom = __import__(
                    "homeassistant.components.panel_custom", fromlist=["*"]
                )
                remover = getattr(panel_custom, "async_remove_panel", None)
                if callable(remover):
                    remover(hass, path)
            removed_paths.append(path)
        except Exception:
            LOGGER.debug("Panel unregister failed for %s", path, exc_info=True)
    for path in removed_paths:
        registered.pop(path, None)


# Aliases for callers/tests.
async_setup_panels = async_register_panels
async_teardown_panels = async_unregister_panels


__all__ = [
    "ADMIN_ELEMENT",
    "FRONTEND_DIR",
    "PARENT_ELEMENT",
    "STATIC_URL_PATH",
    "admin_panel_path",
    "async_register_panels",
    "async_setup_panels",
    "async_teardown_panels",
    "async_unregister_panels",
    "panel_specs",
    "parent_panel_path",
]
