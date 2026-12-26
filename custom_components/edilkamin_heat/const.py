"""Constants for the Edilkamin Heat integration (M5 locked offline phase).

This module has no Home Assistant imports so it can be inspected offline.
"""
from __future__ import annotations

import logging

LOGGER = logging.getLogger("custom_components.edilkamin_heat")

DOMAIN = "edilkamin_heat"
NAME = "Edilkamin Heat"
DISPLAY_NAME = "Edilkamin Chauffage"
MANUFACTURER = "Edilkamin"
INTEGRATION_VERSION = "0.5.1"
INTEGRATION_PHASE = "M5-locked-offline"
DEFAULT_BRIDGE_ID = "322707E4"
DEFAULT_ENTRY_NAME = "Edilkamin Chauffage"

DOCUMENTATION_URL = "https://github.com/Yub0/ha-edilkamin-heat"
ISSUE_TRACKER_URL = "https://github.com/Yub0/ha-edilkamin-heat/issues"
CODEOWNERS = ["@Yub0"]

# Minimum firmware contract marker (RC1f planner MQTT contract).
MIN_FIRMWARE_VERSION = "2026.12.26-schedRC1f"
SUPPORTED_FIRMWARE_MARKER = "schedRC"

# Config entry data and options keys.
CONF_BRIDGE_ID = "bridge_id"
CONF_NAME = "name"
CONF_ROOM = "room"
CONF_ROOM_TEMPERATURE_SENSOR = "room_temperature_sensor"
CONF_NOTIFY_SERVICE = "notify_service"
CONF_CONTACT_NAME = "contact_name"
CONF_CONTACT_PHONE = "contact_phone"
CONF_FRESHNESS_TIMEOUT = "freshness_timeout"
CONF_FLAGS = "capability_flags"
CONF_CONFIG_ENTRY_ID = "config_entry_id"

# M1-M2 alert options (dead-man is out of scope: no URL/interval option).
CONF_COLD_ROOM_THRESHOLD = "cold_room_threshold"
CONF_FIRMWARE_VERSION = "firmware_version"

DEFAULT_FRESHNESS_TIMEOUT = 90
MIN_FRESHNESS_TIMEOUT = 30
MAX_FRESHNESS_TIMEOUT = 600
PROBE_TIMEOUT_S = 10.0

DEFAULT_COLD_ROOM_THRESHOLD = 15.0
MIN_COLD_ROOM_THRESHOLD = 5.0
MAX_COLD_ROOM_THRESHOLD = 25.0

JOURNAL_MAX_EVENTS = 200
DIAGNOSTICS_JOURNAL_LIMIT = 50
DIAGNOSTICS_MAX_VALUE_CHARS = 512

# Services (admin, local only, 0 publish).
SERVICE_SET_CAPABILITY_FLAGS = "set_capability_flags"
SERVICE_ACKNOWLEDGE_ALERT = "acknowledge_alert"

# M3 parent services (registered behind gates/flags, offline by default).
SERVICE_STOP = "stop"
SERVICE_BOOST = "boost"
SERVICE_CANCEL_BOOST = "cancel_boost"
SERVICE_RESUME = "resume"
SERVICE_TURN_ON = "turn_on"
SERVICE_ADJUST = "adjust"
SERVICE_SET_PROFILE = "set_profile"
SERVICE_SET_MANUAL = "set_manual"
SERVICE_RETURN_TO_PROGRAM = "return_to_program"
SERVICE_ENABLE_PROGRAM = "enable_program"
SERVICE_DISABLE_PROGRAM = "disable_program"

# M3 admin services (strict server-side admin check).
SERVICE_SAFE = "safe"
SERVICE_RESET_ALARM = "reset_alarm"
SERVICE_SET_AUTHORITY = "set_authority"
SERVICE_SYNC_TIME = "sync_time"
SERVICE_SET_AUTO_IGNITE = "set_auto_ignite"
SERVICE_RELOAD_DIAGNOSTICS = "reload_diagnostics"
SERVICE_SET_MAINTENANCE = "set_maintenance"
SERVICE_PUBLISH_SCHEDULE = "publish_schedule"
# M4 schedule editor services (local draft/adopt 0 publish, publish via gateway).
SERVICE_SCHEDULE_SAVE_DRAFT = "schedule_save_draft"
SERVICE_ADOPT_SCHEDULE = "adopt_schedule"

PARENT_SERVICES = (
    SERVICE_STOP,
    SERVICE_BOOST,
    SERVICE_CANCEL_BOOST,
    SERVICE_RESUME,
    SERVICE_TURN_ON,
    SERVICE_ADJUST,
    SERVICE_SET_PROFILE,
    SERVICE_SET_MANUAL,
    SERVICE_RETURN_TO_PROGRAM,
    SERVICE_ENABLE_PROGRAM,
    SERVICE_DISABLE_PROGRAM,
)

ADMIN_SERVICES = (
    SERVICE_SAFE,
    SERVICE_RESET_ALARM,
    SERVICE_SET_AUTHORITY,
    SERVICE_SYNC_TIME,
    SERVICE_SET_AUTO_IGNITE,
    SERVICE_RELOAD_DIAGNOSTICS,
    SERVICE_SET_MAINTENANCE,
    SERVICE_PUBLISH_SCHEDULE,
)

M3_SERVICES = PARENT_SERVICES + ADMIN_SERVICES

M4_SERVICES = (
    SERVICE_PUBLISH_SCHEDULE,
    SERVICE_SCHEDULE_SAVE_DRAFT,
    SERVICE_ADOPT_SCHEDULE,
)

ALL_SERVICES = (
    (
        SERVICE_SET_CAPABILITY_FLAGS,
        SERVICE_ACKNOWLEDGE_ALERT,
    )
    + M3_SERVICES
    + (SERVICE_SCHEDULE_SAVE_DRAFT, SERVICE_ADOPT_SCHEDULE)
)

ADMIN_LOCAL_SERVICES = (
    SERVICE_RELOAD_DIAGNOSTICS,
    SERVICE_SET_MAINTENANCE,
    SERVICE_SCHEDULE_SAVE_DRAFT,
    SERVICE_ADOPT_SCHEDULE,
)

# Default bounded confirmation wait for the M3 command gateway.
COMMAND_CONFIRMATION_TIMEOUT_S = 30.0
COMMAND_POLL_INTERVAL_S = 0.25
# Default bounded confirmation wait for the single schedule/set publication.
SCHEDULE_CONFIRMATION_TIMEOUT_S = 45.0
SCHEDULE_DRAFT_STORE_VERSION = 1

# Fixed option keys never accepted from a user-provided flags mapping.
FLAG_KEYS = (
    "observe",
    "alerts",
    "parent_actions",
    "admin_planning",
    "deadman",
    "safe_reset_admin",
    "auto_ignite",
    "auto_ignite_kill_switch",
)

AUTHORITY_MODES = ("ha", "shadow", "esp")
PLANNER_TOKEN_PREFIXES = ("applying:", "suspended:", "failsafe:", "manual_override:")

# MQTT subscription QoS for retained state topics (read-only).
STATE_SUBSCRIBE_QOS = 1
MAX_DIAGNOSTICS_BYTES = 32768
