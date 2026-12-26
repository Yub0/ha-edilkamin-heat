/*
 * Edilkamin Heat — parent panel (UX v0.5.1, read-only by default).
 * Built on Home Assistant UI kit elements (ha-card, ha-icon, ha-button,
 * ha-alert, ha-dialog, ha-selector, ha-expansion-panel) plus built-in
 * Lovelace cards loaded via window.loadCardHelpers().
 * Strings are an exact embedded copy of ui_strings.PANEL_STRINGS parent keys.
 * Read-only by default (parent_actions_enabled !== true); actions only call
 * the edilkamin_heat parent service allowlist.
 */
const EDILKAMIN_STRINGS = {
  "fr": {
    "parent.title": "Chauffage",
    "parent.read_only": "Affichage seul",
    "parent.read_only_short": "Affichage seul",
    "parent.label.target": "Température voulue",
    "parent.label.room": "Pièce",
    "parent.target.unit": "{value}°",
    "parent.target.missing": "—",
    "parent.room.missing": "Pièce —",
    "parent.state.heating": "Chauffage en marche jusqu'à {time}",
    "parent.state.heating_no_time": "Chauffage en marche",
    "parent.state.boost": "Plus chaud jusqu'à {time}",
    "parent.state.boost_no_time": "Plus chaud",
    "parent.state.stopped": "Chauffage arrêté",
    "parent.state.off": "Chauffage éteint",
    "parent.state.disabled": "Programme en pause",
    "parent.state.starting": "Démarrage…",
    "parent.state.safety": "Le chauffage s'est arrêté.",
    "parent.state.unreachable": "Le chauffage ne répond pas.",
    "parent.state.stale": "Informations pas à jour",
    "parent.state.unknown": "Informations pas à jour",
    "parent.state.no_reading": "Informations pas à jour",
    "parent.state.waiting": "Un instant…",
    "parent.state.manual": "Chauffage manuel",
    "parent.state.suspended": "Chauffage en pause",
    "parent.incident.stale": "Les informations ne sont pas à jour.",
    "parent.incident.unreachable": "Le chauffage ne répond pas.",
    "parent.incident.help_remote": "Vous pouvez utiliser la télécommande.",
    "parent.incident.help_contact": "Ou appelez {contact}.",
    "parent.incident.safety": "Le chauffage s'est arrêté.",
    "parent.incident.safety_help": "Vous pouvez le rallumer avec la télécommande.",
    "parent.action.stop": "Arrêter",
    "parent.action.warmer": "Monter de 1 °C",
    "parent.action.cooler": "Baisser de 1 °C",
    "parent.action.boost": "Plus chaud 2 h",
    "parent.action.boost_cancel": "Annuler Plus chaud",
    "parent.action.resume": "Reprendre",
    "parent.action.turn_on": "Allumer",
    "parent.action.confort": "Confort",
    "parent.action.eco": "Éco",
    "parent.action.manual": "Mode manuel",
    "parent.action.manual_temperature": "Température",
    "parent.action.manual_apply": "Chauffer à {value}°",
    "parent.action.return_program": "Revenir au programme",
    "parent.action.cancel": "Annuler",
    "parent.action.confirm_question": "{action} ?",
    "parent.action.temperature_invalid": "Choisissez entre 17 et 23 °C.",
    "parent.status.stop_requested": "Arrêt en cours…",
    "parent.status.stop_confirmed": "Chauffage arrêté.",
    "parent.status.stop_unconfirmed": "Arrêt non confirmé.",
    "parent.status.sending": "Envoi…",
    "parent.status.sent": "Demande envoyée.",
    "parent.status.not_confirmed": "Non confirmé. Le chauffage garde son réglage.",
    "parent.confirm.stop_title": "Arrêter le chauffage ?",
    "parent.confirm.stop_consequence": "Le chauffage s'arrête et reste arrêté jusqu'à ce que vous le relanciez.",
    "parent.confirm.boost_title": "Plus chaud pendant 2 h ?",
    "parent.confirm.boost_consequence": "Le chauffage reste plus chaud pendant 2 h.",
    "parent.confirm.resume_title": "Reprendre le programme ?",
    "parent.confirm.resume_consequence": "Le chauffage suit à nouveau le programme.",
    "parent.confirm.turn_on_title": "Allumer le chauffage ?",
    "parent.confirm.turn_on_consequence": "Le chauffage suit le programme.",
    "parent.confirm.manual_consequence": "Le chauffage chauffe à {value} °C sans suivre le programme.",
    "parent.confirm.return_program_title": "Revenir au programme ?",
    "parent.confirm.return_program_consequence": "Le chauffage suit à nouveau le programme.",
    "parent.manual.title": "Chauffage en continu",
    "parent.manual.temperature": "Température",
    "parent.manual.help_dialog": "Le chauffage chauffe sans suivre le programme.",
    "parent.manual.action": "Chauffer à {value}°",
    "parent.manual.confirm_title": "Chauffer à {value}° en continu ?",
    "parent.manual.confirm_body": "Le chauffage chauffe à {value} °C sans suivre le programme.",
    "parent.manual.confirm_action": "Chauffer en continu",
    "parent.manual.edit": "Modifier la température",
    "parent.details.temperatures": "Températures",
    "parent.details.manual": "Mode manuel",
    "parent.chart.title": "Températures",
    "parent.chart.target_title": "Température voulue",
    "parent.chart.room_title": "Pièce",
    "parent.chart.history_title": "24 dernières heures",
    "parent.chart.sparkline_title": "Évolution récente",
    "parent.chart.unavailable": "Graphique indisponible.",
    "parent.chart.no_data": "Aucune température enregistrée.",
    "parent.aria.mode": "Mode",
    "parent.aria.warmer": "Monter de 1 °C",
    "parent.aria.cooler": "Baisser de 1 °C",
    "parent.aria.stop": "Arrêter le chauffage",
    "parent.aria.temperature": "{value} degrés",
    "parent.language": "fr"
  },
  "en": {
    "parent.title": "Heating",
    "parent.read_only": "Display only",
    "parent.read_only_short": "Display only",
    "parent.label.target": "Wanted temperature",
    "parent.label.room": "Room",
    "parent.target.unit": "{value}°",
    "parent.target.missing": "—",
    "parent.room.missing": "Room —",
    "parent.state.heating": "Heating on until {time}",
    "parent.state.heating_no_time": "Heating on",
    "parent.state.boost": "Warmer until {time}",
    "parent.state.boost_no_time": "Warmer",
    "parent.state.stopped": "Heating stopped",
    "parent.state.off": "Heating off",
    "parent.state.disabled": "Schedule paused",
    "parent.state.starting": "Starting…",
    "parent.state.safety": "Heating has stopped.",
    "parent.state.unreachable": "Heating is not responding.",
    "parent.state.stale": "Information not up to date",
    "parent.state.unknown": "Information not up to date",
    "parent.state.no_reading": "Information not up to date",
    "parent.state.waiting": "One moment…",
    "parent.state.manual": "Manual heating",
    "parent.state.suspended": "Heating paused",
    "parent.incident.stale": "Information is not up to date.",
    "parent.incident.unreachable": "Heating is not responding.",
    "parent.incident.help_remote": "You can use the remote control.",
    "parent.incident.help_contact": "Or call {contact}.",
    "parent.incident.safety": "Heating has stopped.",
    "parent.incident.safety_help": "You can turn it back on with the remote control.",
    "parent.action.stop": "Stop",
    "parent.action.warmer": "Raise by 1 °C",
    "parent.action.cooler": "Lower by 1 °C",
    "parent.action.boost": "Warmer 2 h",
    "parent.action.boost_cancel": "Cancel Warmer",
    "parent.action.resume": "Resume",
    "parent.action.turn_on": "Turn on",
    "parent.action.confort": "Comfort",
    "parent.action.eco": "Eco",
    "parent.action.manual": "Manual mode",
    "parent.action.manual_temperature": "Temperature",
    "parent.action.manual_apply": "Heat to {value}°",
    "parent.action.return_program": "Return to schedule",
    "parent.action.cancel": "Cancel",
    "parent.action.confirm_question": "{action}?",
    "parent.action.temperature_invalid": "Choose between 17 and 23 °C.",
    "parent.status.stop_requested": "Stopping…",
    "parent.status.stop_confirmed": "Heating stopped.",
    "parent.status.stop_unconfirmed": "Stop not confirmed.",
    "parent.status.sending": "Sending…",
    "parent.status.sent": "Request sent.",
    "parent.status.not_confirmed": "Not confirmed. Heating keeps its setting.",
    "parent.confirm.stop_title": "Stop heating?",
    "parent.confirm.stop_consequence": "Heating stops and stays off until you turn it back on.",
    "parent.confirm.boost_title": "Warmer for 2 h?",
    "parent.confirm.boost_consequence": "Heating stays warmer for 2 h.",
    "parent.confirm.resume_title": "Resume the schedule?",
    "parent.confirm.resume_consequence": "Heating follows the schedule again.",
    "parent.confirm.turn_on_title": "Turn heating on?",
    "parent.confirm.turn_on_consequence": "Heating follows the schedule.",
    "parent.confirm.manual_consequence": "Heating runs at {value} °C without following the schedule.",
    "parent.confirm.return_program_title": "Return to the schedule?",
    "parent.confirm.return_program_consequence": "Heating follows the schedule again.",
    "parent.manual.title": "Continuous heating",
    "parent.manual.temperature": "Temperature",
    "parent.manual.help_dialog": "Heating runs without following the schedule.",
    "parent.manual.action": "Heat to {value}°",
    "parent.manual.confirm_title": "Heat to {value}° continuously?",
    "parent.manual.confirm_body": "Heating runs at {value} °C without following the schedule.",
    "parent.manual.confirm_action": "Heat continuously",
    "parent.manual.edit": "Change temperature",
    "parent.details.temperatures": "Temperatures",
    "parent.details.manual": "Manual mode",
    "parent.chart.title": "Temperatures",
    "parent.chart.target_title": "Wanted temperature",
    "parent.chart.room_title": "Room",
    "parent.chart.history_title": "Last 24 hours",
    "parent.chart.sparkline_title": "Recent trend",
    "parent.chart.unavailable": "Chart unavailable.",
    "parent.chart.no_data": "No temperature recorded.",
    "parent.aria.mode": "Mode",
    "parent.aria.warmer": "Raise by 1 °C",
    "parent.aria.cooler": "Lower by 1 °C",
    "parent.aria.stop": "Stop heating",
    "parent.aria.temperature": "{value} degrees",
    "parent.language": "en"
  }
};

const PARENT_SERVICES = [
  "stop",
  "boost",
  "cancel_boost",
  "resume",
  "turn_on",
  "adjust",
  "set_profile",
  "set_manual",
  "return_to_program",
  "enable_program",
  "disable_program",
];

const PARENT_CONTRACT_EXTENSION_ACTIONS = [
  "manual",
  "enable_program",
  "disable_program",
];

const ROOM_SENSOR_MAX_AGE_MS = 30 * 60 * 1000;

const disabled = "disabled";
const ariaDisabled = 'aria-disabled="true"';

const PARENT_ACTION_ICONS = {
  stop: "mdi:power",
  boost: "mdi:fire",
  cancel_boost: "mdi:fire-off",
  cooler: "mdi:minus",
  warmer: "mdi:plus",
  confort: "mdi:home-thermometer",
  eco: "mdi:leaf",
  resume: "mdi:play",
  turn_on: "mdi:power-on",
  manual: "mdi:thermometer",
  return_program: "mdi:calendar-clock",
};

const PARENT_ACTION_ATTRS = {
  stop: 'data-action="stop"',
  boost: 'data-action="boost"',
  cancel_boost: 'data-action="cancel_boost"',
  cooler: 'data-action="cooler"',
  warmer: 'data-action="warmer"',
  confort: 'data-action="confort"',
  eco: 'data-action="eco"',
  resume: 'data-action="resume"',
  turn_on: 'data-action="turn_on"',
  return_program: 'data-action="return_program"',
  manual: 'data-action="manual"',
  manual_edit: 'data-action="manual_edit"',
  manual_open: 'data-action="manual_open"',
};

function parentStrings(lang) {
  const table = (lang || "fr").toLowerCase().startsWith("en")
    ? EDILKAMIN_STRINGS.en
    : EDILKAMIN_STRINGS.fr;
  const out = {};
  for (const key of Object.keys(table)) {
    if (key.startsWith("parent.")) {
      out[key] = table[key];
    }
  }
  return out;
}

function escapeHtml(value) {
  return String(value === null || value === undefined ? "" : value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function clampTemperature(value) {
  if (value === null || value === undefined || String(value).trim() === "") return null;
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return null;
  const clamped = Math.min(23, Math.max(17, numeric));
  const tenths = Math.round(clamped * 10);
  if (Math.abs(clamped * 10 - tenths) > 1e-6) return null;
  return tenths / 10;
}

class EdilkaminParentPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._panel = null;
    this._config = {};
    this._pending = null;
    this._manualOpen = false;
    this._pendingRender = false;
    this._status = null;
    this._manualTemperature = null;
    this._expanded = {};
    this._dialogReturnFocus = null;
    this._cardHelpers = null;
    this._cardHelpersPromise = null;
    this._nativeCards = {};
  }

  set hass(value) {
    this._hass = value;
    this._updateNativeCardHass();
    if (this._pending || this._manualOpen) {
      this._pendingRender = true;
      return;
    }
    this.render();
  }

  get hass() {
    return this._hass;
  }

  set panel(value) {
    this._panel = value;
    if (value && value.config) {
      this._config = value.config;
    } else if (value && value.config === undefined) {
      this._config = this._config || {};
    }
    if (this._pending || this._manualOpen) {
      this._pendingRender = true;
      return;
    }
    this.render();
  }

  get panel() {
    return this._panel;
  }

  connectedCallback() {
    this.render();
  }

  _actionsEnabled() {
    return Boolean(this._config && this._config.parent_actions_enabled === true);
  }

  _entryId() {
    return String((this._config && this._config.entry_id) || "");
  }

  _bridgeId() {
    const raw = this._config && this._config.bridge_id;
    return typeof raw === "string" ? raw : "";
  }

  _findState(key) {
    const states = (this._hass && this._hass.states) || {};
    const bridge = String((this._config && this._config.bridge_id) || "").toUpperCase();
    if (!bridge) return null;
    // Strict per-bridge match: never display another stove's state.
    for (const state of Object.values(states)) {
      const attrs = (state && state.attributes) || {};
      if (attrs.edilkamin_key !== key) continue;
      if (String(attrs.bridge_id || "").toUpperCase() === bridge) return state;
    }
    return null;
  }

  _findEntityId(key) {
    const states = (this._hass && this._hass.states) || {};
    const bridge = this._bridgeId();
    if (!bridge) return null;
    // Strict equality on bridge_id: never pick another bridge's entity.
    for (const [entityId, state] of Object.entries(states)) {
      const attrs = (state && state.attributes) || {};
      if (attrs.edilkamin_key !== key) continue;
      if (attrs.bridge_id !== bridge) continue;
      const raw = state.state;
      if (raw === "unknown" || raw === "unavailable" || raw === "") continue;
      if (!Number.isFinite(Number(raw))) continue;
      return entityId;
    }
    return null;
  }

  _stateValue(key) {
    const state = this._findState(key);
    if (!state) return null;
    if (state.state === "unknown" || state.state === "unavailable" || state.state === "") {
      return null;
    }
    return state;
  }

  _attrs(key) {
    const state = this._findState(key);
    return (state && state.attributes) || {};
  }

  _formatTime(raw) {
    if (!raw || raw === "unknown" || raw === "unavailable" || raw === "none") {
      return "";
    }
    const match = String(raw).match(/T(\d{2}):(\d{2})/);
    if (match) return `${match[1]} h ${match[2]}`;
    const simple = String(raw).match(/^(\d{2}):(\d{2})/);
    if (simple) return `${simple[1]} h ${simple[2]}`;
    return "";
  }

  _isStale(stateOverride) {
    const state = stateOverride || this._stateValue("heating_state");
    if (!state) return true;
    const raw = state.state;
    if (raw === "unknown" || raw === "unavailable" || raw === "" || raw === undefined) {
      return true;
    }
    const attrs = state.attributes || {};
    if (attrs.stale === true || attrs.fresh === false) return true;
    // Fail closed unless freshness is explicitly proven (stale === false or fresh === true).
    return !(attrs.stale === false || attrs.fresh === true);
  }

  _isRoomFresh(state) {
    if (!state) return false;
    const raw = state.state;
    if (
      raw === null ||
      raw === undefined ||
      raw === "unknown" ||
      raw === "unavailable" ||
      raw === "" ||
      !Number.isFinite(Number(raw))
    ) {
      return false;
    }
    const attrs = state.attributes || {};
    if (attrs.stale === true || attrs.fresh === false) return false;
    if (!(attrs.stale === false || attrs.fresh === true)) return false;
    const updated = state.last_reported || state.last_updated || state.last_changed;
    if (updated) {
      const ts = Date.parse(updated);
      if (!Number.isFinite(ts)) return false;
      if (Date.now() - ts > ROOM_SENSOR_MAX_AGE_MS) return false;
    }
    return true;
  }

  _alertKeys() {
    const state = this._findState("active_alerts");
    if (!state) return [];
    const alerts = (state.attributes && state.attributes.alerts) || [];
    if (Array.isArray(alerts)) return alerts.map((item) => item && item.key).filter(Boolean);
    return [];
  }

  _overrideMode() {
    const state = this._stateValue("override_mode");
    return state ? String(state.state).trim().toLowerCase() : "";
  }

  _profileValue() {
    const sources = [this._attrs("override_mode"), this._attrs("target_temperature")];
    for (const attrs of sources) {
      const raw = attrs && attrs.profile;
      if (typeof raw !== "string") continue;
      const value = raw.trim().toLowerCase();
      if (value === "confort" || value === "eco") return value;
    }
    return "";
  }

  _currentTargetTemperature() {
    const state = this._stateValue("target_temperature");
    if (!state) return 20;
    const parsed = clampTemperature(state.state);
    return parsed === null ? 20 : parsed;
  }

  _formatTempValue(numeric, lang) {
    const value = Number(numeric);
    if (!Number.isFinite(value)) return "";
    const raw = String(value);
    const english = String(lang || "fr").toLowerCase().startsWith("en");
    return english ? raw : raw.replace(".", ",");
  }

  _manualValue() {
    const current = clampTemperature(this._currentTargetTemperature());
    const fallback = current === null ? 20 : current;
    if (
      this._manualTemperature !== null &&
      this._manualTemperature !== undefined &&
      String(this._manualTemperature).trim() !== ""
    ) {
      const parsed = clampTemperature(this._manualTemperature);
      if (parsed !== null) return parsed;
    }
    return fallback;
  }

  _isUncertain(heatingValue, alertKeys) {
    return heatingValue === "uncertain" || alertKeys.includes("uncertain");
  }

  _statusText(t) {
    if (!this._status) return "";
    const key = this._status.key;
    const template = t[key];
    if (!template) return "";
    if (this._status.reason !== undefined) {
      return template.replace("{reason}", String(this._status.reason));
    }
    return template;
  }

  _statusAlertType(key) {
    let alertType = "info";
    if (key === "parent.status.stop_confirmed" || key === "parent.status.sent") {
      alertType = "success";
    } else if (
      key === "parent.status.stop_unconfirmed" ||
      key === "parent.status.not_confirmed"
    ) {
      alertType = "warning";
    } else if (key === "parent.action.temperature_invalid") {
      alertType = "error";
    }
    return alertType;
  }

  _computeView() {
    const lang = (this._hass && this._hass.language) || "fr";
    const t = parentStrings(lang);
    const alertKeys = this._alertKeys();
    const bridgeState = this._stateValue("bridge_online");
    const bridgeOnline = Boolean(bridgeState && bridgeState.state === "on");
    const bridgeOffline = alertKeys.includes("bridge_offline") || !bridgeOnline;
    const heating = this._stateValue("heating_state");
    const heatingValue = heating ? heating.state : null;
    const stale = this._isStale(heating);
    const valuesFresh = Boolean(!stale && bridgeOnline && !bridgeOffline && heating);
    const untilRaw = this._stateValue("override_until");
    const until = untilRaw ? this._formatTime(untilRaw.state) : "";
    const uncertain = this._isUncertain(heatingValue, alertKeys);
    const overrideMode = this._overrideMode();
    const alarmState = this._stateValue("alarm_active");
    const safeState = this._stateValue("safe_active");
    const alarm = Boolean(
      alertKeys.includes("alarm_active") ||
      (alarmState && alarmState.state === "on")
    );
    const safe = Boolean(
      heatingValue === "safe" ||
      overrideMode === "safe" ||
      (safeState && safeState.state === "on")
    );
    const degradedSafety = Boolean(uncertain || alarm || safe);
    const parentContact = String(
      (this._config && this._config.parent_contact) || ""
    ).trim();
    const profile = this._profileValue();

    let alertType = "info";
    let incidentTitle = "";
    let incidentHelp = "";
    if (degradedSafety) {
      incidentTitle = t["parent.incident.safety"];
      incidentHelp = t["parent.incident.safety_help"];
      alertType = "error";
    } else if (bridgeOffline) {
      incidentTitle = t["parent.incident.unreachable"];
      incidentHelp = t["parent.incident.help_remote"];
      alertType = "warning";
    } else if (stale) {
      incidentTitle = t["parent.incident.stale"];
      incidentHelp = t["parent.incident.help_remote"];
      alertType = "warning";
    }
    const incident = Boolean(incidentTitle);
    let incidentContact = "";
    if (incident && parentContact) {
      incidentContact = t["parent.incident.help_contact"].replace(
        "{contact}",
        parentContact
      );
    }

    let stateText = t["parent.state.no_reading"];
    if (heatingValue === "heating") {
      stateText = until
        ? t["parent.state.heating"].replace("{time}", until)
        : t["parent.state.heating_no_time"];
    } else if (heatingValue === "boost") {
      stateText = until
        ? t["parent.state.boost"].replace("{time}", until)
        : t["parent.state.boost_no_time"];
    } else if (heatingValue === "stopped") {
      stateText = t["parent.state.stopped"];
    } else if (heatingValue === "off") {
      stateText = t["parent.state.off"];
    } else if (heatingValue === "disabled") {
      stateText = t["parent.state.disabled"];
    } else if (heatingValue === "suspended") {
      stateText = t["parent.state.suspended"];
    } else if (heatingValue === "manual") {
      stateText = t["parent.state.manual"];
    } else if (heatingValue === "starting") {
      stateText = t["parent.state.starting"];
    }
    if (incident) stateText = "";

    const hideValues = Boolean(incident || !valuesFresh);
    let targetText = t["parent.target.missing"];
    let targetNumeric = null;
    let targetAria = "";
    let targetBase = 20;
    let roomText = t["parent.room.missing"];
    let roomMissing = true;
    if (!hideValues) {
      const targetState = this._stateValue("target_temperature");
      if (targetState && Number.isFinite(Number(targetState.state))) {
        const numeric = Number(targetState.state);
        const formatted = this._formatTempValue(numeric, lang);
        targetNumeric = numeric;
        targetText = t["parent.target.unit"].replace("{value}", formatted);
        targetAria = t["parent.aria.temperature"].replace("{value}", formatted);
        const clampedTarget = clampTemperature(numeric);
        targetBase = clampedTarget === null ? 20 : clampedTarget;
      }
      const roomState = this._stateValue("room_temperature");
      if (this._isRoomFresh(roomState)) {
        const roomNumeric = Number(roomState.state);
        const roomFormatted = this._formatTempValue(roomNumeric, lang);
        roomText = t["parent.target.unit"].replace("{value}", roomFormatted);
        roomMissing = false;
      } else {
        roomText = t["parent.room.missing"];
        roomMissing = true;
      }
    }

    const actionsEnabled = this._actionsEnabled();
    const stopEnabled = Boolean(actionsEnabled && bridgeOnline && !bridgeOffline);
    const otherActionsEnabled = Boolean(
      stopEnabled && valuesFresh && !degradedSafety
    );
    const showOnlyStop = degradedSafety;
    const boostActive = heatingValue === "boost" || overrideMode === "boost";
    const manualActive = heatingValue === "manual";

    return {
      t,
      lang,
      stateText,
      alertType,
      incident,
      incidentTitle,
      incidentHelp,
      incidentContact,
      parentContact,
      targetText,
      targetNumeric,
      targetBase,
      targetAria,
      roomText,
      roomMissing,
      stale,
      bridgeOffline,
      bridgeOnline,
      valuesFresh,
      heatingValue,
      uncertain,
      alarm,
      safe,
      degradedSafety,
      showOnlyStop,
      stopEnabled,
      otherActionsEnabled,
      contractExtensionsEnabled: false,
      overrideMode,
      profile,
      boostActive,
      manualActive,
      actionsEnabled,
    };
  }

  _actionButton(t, action, labelKey, variant, appearance) {
    const actionAttr = PARENT_ACTION_ATTRS[action] || 'data-action=""';
    const icon = PARENT_ACTION_ICONS[action] || "mdi:fire";
    const label = t[labelKey] || "";
    const aria = action === "stop" ? t["parent.aria.stop"] : label;
    return `<ha-button type="button" variant="${escapeHtml(variant)}" appearance="${escapeHtml(appearance)}" size="xl" ${actionAttr} data-focus-key="action-${escapeHtml(action)}" aria-label="${escapeHtml(aria)}">
      <ha-icon icon="${escapeHtml(icon)}"></ha-icon>
      <span class="btn-label">${escapeHtml(label)}</span>
    </ha-button>`;
  }

  _renderIncident(t, view) {
    if (!view.incident) return "";
    const icon = view.alertType === "error" ? "mdi:shield-alert" : "mdi:alert";
    const contactHtml = view.incidentContact
      ? `<p class="incident-contact"><ha-icon icon="mdi:phone"></ha-icon><span>${escapeHtml(view.incidentContact)}</span></p>`
      : "";
    return `<div class="incident" role="status" aria-live="polite">
      <ha-alert alert-type="${escapeHtml(view.alertType)}">
        <div class="incident-title"><ha-icon icon="${escapeHtml(icon)}"></ha-icon><span>${escapeHtml(view.incidentTitle)}</span></div>
        <p class="incident-help">${escapeHtml(view.incidentHelp)}</p>
        ${contactHtml}
      </ha-alert>
    </div>`;
  }

  _renderHero(t, view) {
    const targetAria = view.targetAria
      ? ` aria-label="${escapeHtml(view.targetAria)}"`
      : "";
    const showStepper = Boolean(
      view.actionsEnabled &&
      view.valuesFresh &&
      !view.incident &&
      view.heatingValue !== "manual"
    );
    const showManualEdit = Boolean(
      view.manualActive &&
      view.contractExtensionsEnabled === true &&
      view.otherActionsEnabled
    );
    let valueHtml = "";
    if (showManualEdit) {
      valueHtml = `<div class="hero-value"${targetAria}>${escapeHtml(view.targetText)}</div>
        <ha-button type="button" variant="neutral" appearance="outlined" size="l" data-action="manual_edit" data-focus-key="manual-edit" aria-label="${escapeHtml(t["parent.manual.edit"])}">
          <ha-icon icon="mdi:pencil"></ha-icon>
          <span class="btn-label">${escapeHtml(t["parent.manual.edit"])}</span>
        </ha-button>`;
    } else if (showStepper) {
      const coolerDisabled = view.targetBase <= 17;
      const warmerDisabled = view.targetBase >= 23;
      const disabledPart = coolerDisabled ? `${disabled} ${ariaDisabled}` : "";
      const warmerDisabledPart = warmerDisabled ? `${disabled} ${ariaDisabled}` : "";
      valueHtml = `<div class="stepper-row">
        <ha-button type="button" variant="neutral" appearance="filled" size="l" data-action="cooler" data-focus-key="cooler" aria-label="${escapeHtml(t["parent.aria.cooler"])}" ${disabledPart}>
          <span class="stepper-glyph" aria-hidden="true">−</span>
        </ha-button>
        <div class="hero-value"${targetAria}>${escapeHtml(view.targetText)}</div>
        <ha-button type="button" variant="neutral" appearance="filled" size="l" data-action="warmer" data-focus-key="warmer" aria-label="${escapeHtml(t["parent.aria.warmer"])}" ${warmerDisabledPart}>
          <span class="stepper-glyph" aria-hidden="true">+</span>
        </ha-button>
      </div>`;
    } else {
      valueHtml = `<div class="hero-value"${targetAria}>${escapeHtml(view.targetText)}</div>`;
    }
    const roomHtml = view.roomMissing
      ? `<div class="room-line">${escapeHtml(view.roomText)}</div>`
      : `<div class="room-line">${escapeHtml(t["parent.label.room"])} ${escapeHtml(view.roomText)}</div>`;
    const stateHtml =
      !view.incident && view.stateText
        ? `<div class="state" role="status" aria-live="polite">${escapeHtml(view.stateText)}</div>`
        : "";
    return `<div class="hero">
      <div class="label"><ha-icon icon="mdi:thermometer"></ha-icon><span>${escapeHtml(t["parent.label.target"])}</span></div>
      ${valueHtml}
      ${roomHtml}
      ${stateHtml}
    </div>`;
  }

  _renderMode(t, view) {
    if (!view.otherActionsEnabled) return "";
    const confortActive = view.profile === "confort";
    const ecoActive = view.profile === "eco";
    const confortVariant = confortActive ? "brand" : "neutral";
    const confortAppearance = confortActive ? "filled" : "outlined";
    const ecoVariant = ecoActive ? "brand" : "neutral";
    const ecoAppearance = ecoActive ? "filled" : "outlined";
    return `<div class="mode-group" role="group" aria-label="${escapeHtml(t["parent.aria.mode"])}">
      <ha-button type="button" variant="${escapeHtml(confortVariant)}" appearance="${escapeHtml(confortAppearance)}" size="l" data-action="confort" data-focus-key="mode-confort" aria-pressed="${confortActive ? "true" : "false"}" aria-label="${escapeHtml(t["parent.action.confort"])}">
        <ha-icon icon="mdi:home-thermometer"></ha-icon>
        <span class="btn-label">${escapeHtml(t["parent.action.confort"])}</span>
      </ha-button>
      <ha-button type="button" variant="${escapeHtml(ecoVariant)}" appearance="${escapeHtml(ecoAppearance)}" size="l" data-action="eco" data-focus-key="mode-eco" aria-pressed="${ecoActive ? "true" : "false"}" aria-label="${escapeHtml(t["parent.action.eco"])}">
        <ha-icon icon="mdi:leaf"></ha-icon>
        <span class="btn-label">${escapeHtml(t["parent.action.eco"])}</span>
      </ha-button>
    </div>`;
  }

  _renderActions(t, view) {
    const stopEnabled = view.stopEnabled;
    const otherActionsEnabled = view.otherActionsEnabled;
    const contractExtensionsEnabled = view.contractExtensionsEnabled;
    if (!view.actionsEnabled) return "";
    if (view.showOnlyStop) {
      if (!stopEnabled) return "";
      return `<div class="actions">${this._actionButton(t, "stop", "parent.action.stop", "danger", "outlined")}</div>`;
    }
    if (view.bridgeOffline || view.stale || !view.valuesFresh) {
      if (!stopEnabled) return "";
      return `<div class="actions">${this._actionButton(t, "stop", "parent.action.stop", "danger", "outlined")}</div>`;
    }
    if (!otherActionsEnabled) return "";
    const parts = [];
    if (view.heatingValue === "manual") {
      if (contractExtensionsEnabled === true) {
        parts.push(
          this._actionButton(t, "return_program", "parent.action.return_program", "brand", "accent")
        );
        parts.push(
          this._actionButton(t, "stop", "parent.action.stop", "danger", "outlined")
        );
      } else if (stopEnabled) {
        parts.push(
          this._actionButton(t, "stop", "parent.action.stop", "danger", "outlined")
        );
      }
      return `<div class="actions">${parts.join("")}</div>`;
    }
    if (
      view.heatingValue === "stopped" ||
      view.heatingValue === "off" ||
      view.heatingValue === "disabled" ||
      view.heatingValue === "suspended"
    ) {
      if (view.heatingValue === "stopped") {
        parts.push(
          this._actionButton(t, "resume", "parent.action.resume", "brand", "accent")
        );
      } else {
        parts.push(
          this._actionButton(t, "turn_on", "parent.action.turn_on", "brand", "accent")
        );
      }
      parts.push(
        this._actionButton(t, "boost", "parent.action.boost", "neutral", "outlined")
      );
      return `<div class="actions">${parts.join("")}</div>`;
    }
    if (view.boostActive) {
      parts.push(
        this._actionButton(t, "cancel_boost", "parent.action.boost_cancel", "neutral", "outlined")
      );
      if (stopEnabled) {
        parts.push(
          this._actionButton(t, "stop", "parent.action.stop", "danger", "outlined")
        );
      }
      return `<div class="actions">${parts.join("")}</div>`;
    }
    parts.push(
      this._actionButton(t, "boost", "parent.action.boost", "brand", "accent")
    );
    if (stopEnabled) {
      parts.push(
        this._actionButton(t, "stop", "parent.action.stop", "danger", "outlined")
      );
    }
    return `<div class="actions">${parts.join("")}</div>`;
  }

  _renderDetails(t, view) {
    if (view.incident) return "";
    const temperaturesExpanded = Boolean(this._expanded && this._expanded.temperatures);
    const temperaturesContent = temperaturesExpanded
      ? `<div class="native-card" data-native-card="parent-temperature"></div>`
      : "";
    let html = `<ha-expansion-panel data-panel-key="temperatures" header="${escapeHtml(t["parent.details.temperatures"])}" secondary="${escapeHtml(t["parent.chart.history_title"])}" outlined ${temperaturesExpanded ? "expanded" : ""}>
      ${temperaturesContent}
    </ha-expansion-panel>`;
    if (
      view.contractExtensionsEnabled === true &&
      !view.incident &&
      view.actionsEnabled
    ) {
      const manualExpanded = Boolean(this._expanded && this._expanded.manual);
      const manualContent = manualExpanded
        ? `<div class="manual-entry">
            <ha-button type="button" variant="neutral" appearance="outlined" size="l" data-action="manual_open" data-focus-key="manual-open" aria-label="${escapeHtml(t["parent.action.manual"])}">
              <ha-icon icon="mdi:thermometer"></ha-icon>
              <span class="btn-label">${escapeHtml(t["parent.action.manual"])}</span>
            </ha-button>
          </div>`
        : "";
      html += `<ha-expansion-panel data-panel-key="manual" header="${escapeHtml(t["parent.details.manual"])}" secondary="${escapeHtml(t["parent.manual.title"])}" outlined ${manualExpanded ? "expanded" : ""}>
        ${manualContent}
      </ha-expansion-panel>`;
    }
    return `<div class="details">${html}</div>`;
  }

  _renderConfirm(t) {
    if (!this._pending) return "";
    const spec = this._pending;
    const titleTemplate = t[spec.titleKey] || "";
    const question =
      spec.titleValue !== undefined
        ? titleTemplate.replace("{value}", String(spec.titleValue))
        : titleTemplate;
    const consequenceTemplate = t[spec.consequenceKey] || "";
    const consequence =
      spec.consequenceValue !== undefined
        ? consequenceTemplate.replace("{value}", String(spec.consequenceValue))
        : consequenceTemplate;
    const confirmLabel = t[spec.confirmLabelKey] || "";
    const danger = spec.service === "stop";
    const confirmAttrs = danger
      ? 'variant="danger" appearance="filled"'
      : 'variant="brand" appearance="accent"';
    return `<ha-dialog open header-title="${escapeHtml(question)}">
      <p class="consequence">${escapeHtml(consequence)}</p>
      <ha-button slot="secondaryAction" variant="neutral" appearance="plain" size="l" data-confirm="no" data-focus-key="confirm-no">
        <ha-icon icon="mdi:close"></ha-icon>
        <span class="btn-label">${escapeHtml(t["parent.action.cancel"])}</span>
      </ha-button>
      <ha-button slot="primaryAction" ${confirmAttrs} size="l" data-confirm="yes" data-focus-key="confirm-yes">
        <ha-icon icon="mdi:check"></ha-icon>
        <span class="btn-label">${escapeHtml(confirmLabel)}</span>
      </ha-button>
    </ha-dialog>`;
  }

  _renderManualDialog(t, view) {
    if (!this._manualOpen) return "";
    const manualValue = this._manualValue();
    const inputDisabled =
      view.actionsEnabled && view.contractExtensionsEnabled
        ? ""
        : `${disabled} ${ariaDisabled}`;
    const actionLabel = String(t["parent.manual.action"]).replace(
      "{value}",
      String(manualValue)
    );
    return `<ha-dialog open header-title="${escapeHtml(t["parent.manual.title"])}">
      <div class="dialog-body">
        <div class="label">${escapeHtml(t["parent.manual.temperature"])}</div>
        <ha-selector id="manual-temp" data-manual-input value="${escapeHtml(String(manualValue))}" ${inputDisabled}></ha-selector>
        <p class="help">${escapeHtml(t["parent.manual.help_dialog"])}</p>
      </div>
      <ha-button slot="secondaryAction" variant="neutral" appearance="plain" size="l" data-confirm="no" data-focus-key="confirm-no">
        <ha-icon icon="mdi:close"></ha-icon>
        <span class="btn-label">${escapeHtml(t["parent.action.cancel"])}</span>
      </ha-button>
      <ha-button slot="primaryAction" variant="brand" appearance="accent" size="l" data-action="manual" data-focus-key="manual-apply">
        <ha-icon icon="mdi:thermometer"></ha-icon>
        <span class="btn-label">${escapeHtml(actionLabel)}</span>
      </ha-button>
    </ha-dialog>`;
  }

  _renderDialog(t, view) {
    if (this._pending) return this._renderConfirm(t);
    if (this._manualOpen) return this._renderManualDialog(t, view);
    return "";
  }

  _renderStatus(t) {
    const text = this._statusText(t);
    if (!text) return "";
    const key = this._status ? this._status.key : "";
    const alertType = this._statusAlertType(key);
    return `<div role="status" aria-live="polite"><ha-alert alert-type="${escapeHtml(alertType)}">${escapeHtml(text)}</ha-alert></div>`;
  }

  _specFor(actionKey, view) {
    if (actionKey === "stop") {
      return {
        service: "stop",
        params: {},
        titleKey: "parent.confirm.stop_title",
        consequenceKey: "parent.confirm.stop_consequence",
        confirmLabelKey: "parent.action.stop",
        needsConfirm: view.uncertain,
      };
    }
    if (actionKey === "boost") {
      const alreadyWarm =
        view.heatingValue === "heating" || view.heatingValue === "boost";
      return {
        service: "boost",
        params: {},
        titleKey: "parent.confirm.boost_title",
        consequenceKey: "parent.confirm.boost_consequence",
        confirmLabelKey: "parent.action.boost",
        needsConfirm: !alreadyWarm || view.overrideMode === "stop",
      };
    }
    if (actionKey === "cancel_boost") {
      return { service: "cancel_boost", params: {}, needsConfirm: false };
    }
    if (actionKey === "cooler" || actionKey === "warmer") {
      const base = this._currentTargetTemperature();
      const delta = actionKey === "cooler" ? -1 : 1;
      const value = clampTemperature(base + delta);
      if (value === null) return null;
      return {
        service: "adjust",
        params: { value: value },
        needsConfirm: false,
      };
    }
    if (actionKey === "resume") {
      return {
        service: "resume",
        params: {},
        titleKey: "parent.confirm.resume_title",
        consequenceKey: "parent.confirm.resume_consequence",
        confirmLabelKey: "parent.action.resume",
        needsConfirm: view.uncertain,
      };
    }
    if (actionKey === "turn_on") {
      return {
        service: "turn_on",
        params: {},
        titleKey: "parent.confirm.turn_on_title",
        consequenceKey: "parent.confirm.turn_on_consequence",
        confirmLabelKey: "parent.action.turn_on",
        needsConfirm: true,
      };
    }
    if (actionKey === "manual") {
      const raw =
        this._manualTemperature !== null && this._manualTemperature !== undefined
          ? this._manualTemperature
          : this._currentTargetTemperature();
      const value = clampTemperature(raw);
      if (value === null) {
        this._status = { key: "parent.action.temperature_invalid" };
        return null;
      }
      const valueText = String(value);
      return {
        service: "set_manual",
        params: { value: value },
        titleKey: "parent.manual.confirm_title",
        titleValue: valueText,
        consequenceKey: "parent.manual.confirm_body",
        consequenceValue: valueText,
        confirmLabelKey: "parent.manual.confirm_action",
        needsConfirm: true,
      };
    }
    if (actionKey === "return_program") {
      return {
        service: "return_to_program",
        params: {},
        titleKey: "parent.confirm.return_program_title",
        consequenceKey: "parent.confirm.return_program_consequence",
        confirmLabelKey: "parent.action.return_program",
        needsConfirm: true,
      };
    }
    if (actionKey === "confort" || actionKey === "eco") {
      return {
        service: "set_profile",
        params: { profile: actionKey },
        needsConfirm: false,
      };
    }
    return null;
  }

  _canExecuteAction(actionKey, view) {
    if (!view) return false;
    if (PARENT_CONTRACT_EXTENSION_ACTIONS.includes(actionKey)) return false;
    if (
      actionKey === "manual_open" ||
      actionKey === "manual_edit" ||
      actionKey === "manual_confirm"
    ) {
      return Boolean(view.otherActionsEnabled && view.contractExtensionsEnabled);
    }
    if (actionKey === "stop") return view.stopEnabled === true;
    if (actionKey === "cooler") {
      return view.otherActionsEnabled === true && view.targetBase > 17;
    }
    if (actionKey === "warmer") {
      return view.otherActionsEnabled === true && view.targetBase < 23;
    }
    return view.otherActionsEnabled === true;
  }

  async _onActionClick(actionKey) {
    if (!this._actionsEnabled()) return;
    const view = this._computeView();
    if (actionKey === "manual") {
      if (!view.otherActionsEnabled || view.contractExtensionsEnabled !== true) {
        this.render();
        return;
      }
      const manualSpec = this._specFor("manual", view);
      if (!manualSpec) {
        this.render();
        return;
      }
      manualSpec.actionKey = "manual_confirm";
      this._pending = manualSpec;
      this._manualOpen = false;
      this._pendingRender = false;
      this._status = null;
      this.render();
      return;
    }
    if (!this._canExecuteAction(actionKey, view)) {
      this.render();
      return;
    }
    if (actionKey === "manual_open" || actionKey === "manual_edit") {
      this._manualOpen = true;
      this._pending = null;
      this._pendingRender = false;
      this._status = null;
      this.render();
      return;
    }
    const spec = this._specFor(actionKey, view);
    if (spec) spec.actionKey = actionKey;
    if (!spec) {
      if (!this._status) {
        this._status = { key: "parent.action.temperature_invalid" };
      }
      this.render();
      return;
    }
    if (spec.needsConfirm) {
      this._pending = spec;
      this._manualOpen = false;
      this._pendingRender = false;
      this._status = null;
      this.render();
      return;
    }
    await this._run(spec, false);
  }

  async _onConfirm(decision) {
    if (decision !== "yes") {
      this._pending = null;
      this._manualOpen = false;
      this._pendingRender = false;
      this.render();
      return;
    }
    const spec = this._pending;
    this._pending = null;
    this._manualOpen = false;
    this._pendingRender = false;
    if (!spec) {
      this.render();
      return;
    }
    const view = this._computeView();
    if (spec.actionKey && !this._canExecuteAction(spec.actionKey, view)) {
      this._status = { key: "parent.status.not_confirmed" };
      this.render();
      return;
    }
    await this._run(spec, true);
  }

  _onDialogClosed() {
    if (!this._pending && !this._manualOpen) {
      if (this._pendingRender) {
        this._pendingRender = false;
        this.render();
      }
      return;
    }
    this._pending = null;
    this._manualOpen = false;
    this._pendingRender = false;
    this.render();
  }

  async _run(spec, confirmed) {
    this._pendingRender = false;
    this._status = { key: "parent.status.sending" };
    this.render();
    const payload = { config_entry_id: this._entryId() };
    for (const key of Object.keys(spec.params || {})) {
      payload[key] = spec.params[key];
    }
    if (confirmed === true) {
      payload.confirmed = true;
    }
    try {
      await this._invokeService(spec.service, payload);
      if (spec.service === "stop") {
        this._status = { key: "parent.status.stop_confirmed" };
      } else {
        this._status = { key: "parent.status.sent" };
      }
    } catch (err) {
      const message = String(
        (err && (err.message || err.error || err)) || ""
      ).toLowerCase();
      if (
        spec.service === "stop" &&
        (message.includes("uncertain") || message.includes("timeout"))
      ) {
        this._status = { key: "parent.status.stop_unconfirmed" };
      } else {
        this._status = { key: "parent.status.not_confirmed" };
      }
    }
    this.render();
  }

  _invokeService(service, payload) {
    if (!PARENT_SERVICES.includes(service)) {
      return Promise.reject(new Error("service_not_allowed"));
    }
    if (service === "stop") {
      return this._hass.callService("edilkamin_heat", "stop", payload);
    }
    if (service === "boost") {
      return this._hass.callService("edilkamin_heat", "boost", payload);
    }
    if (service === "cancel_boost") {
      return this._hass.callService("edilkamin_heat", "cancel_boost", payload);
    }
    if (service === "resume") {
      return this._hass.callService("edilkamin_heat", "resume", payload);
    }
    if (service === "turn_on") {
      return this._hass.callService("edilkamin_heat", "turn_on", payload);
    }
    if (service === "adjust") {
      return this._hass.callService("edilkamin_heat", "adjust", payload);
    }
    if (service === "set_profile") {
      return this._hass.callService("edilkamin_heat", "set_profile", payload);
    }
    if (service === "set_manual") {
      return this._hass.callService("edilkamin_heat", "set_manual", payload);
    }
    if (service === "return_to_program") {
      return this._hass.callService("edilkamin_heat", "return_to_program", payload);
    }
    if (service === "enable_program") {
      return this._hass.callService("edilkamin_heat", "enable_program", payload);
    }
    if (service === "disable_program") {
      return this._hass.callService("edilkamin_heat", "disable_program", payload);
    }
    return Promise.reject(new Error("service_not_allowed"));
  }

  _loadCardHelpers() {
    if (this._cardHelpers) {
      return Promise.resolve(this._cardHelpers);
    }
    if (this._cardHelpersPromise) {
      return this._cardHelpersPromise;
    }
    if (typeof window === "undefined" || !window || typeof window.loadCardHelpers !== "function") {
      return Promise.resolve(null);
    }
    const loader = window.loadCardHelpers;
    try {
      this._cardHelpersPromise = Promise.resolve()
        .then(() => loader.call(window))
        .then((helpers) => {
          this._cardHelpers = helpers || null;
          return this._cardHelpers;
        })
        .catch(() => {
          this._cardHelpersPromise = null;
          return null;
        });
    } catch (err) {
      this._cardHelpersPromise = null;
      return Promise.resolve(null);
    }
    return this._cardHelpersPromise;
  }

  _updateNativeCardHass() {
    for (const entry of Object.values(this._nativeCards || {})) {
      if (entry && entry.card) {
        try {
          entry.card.hass = this._hass;
        } catch (err) {
          // Built-in card refused the hass update; keep current render alive.
        }
      }
    }
  }

  _nativeCardSpecs(t) {
    const roomId = this._findEntityId("room_temperature");
    const targetId = this._findEntityId("target_temperature");
    if (roomId) {
      return [
        {
          container: "parent-temperature",
          config: {
            type: "sensor",
            entity: roomId,
            graph: "line",
            hours_to_show: 24,
            name: t["parent.chart.room_title"],
          },
        },
      ];
    }
    if (targetId) {
      return [
        {
          container: "parent-temperature",
          config: {
            type: "gauge",
            entity: targetId,
            name: t["parent.chart.target_title"],
            min: 10,
            max: 30,
          },
        },
      ];
    }
    return [];
  }

  _showNativeAlert(container, text) {
    if (!container) return;
    const alert = document.createElement("ha-alert");
    alert.setAttribute("alert-type", "info");
    alert.textContent = text;
    while (container.firstChild) {
      container.removeChild(container.firstChild);
    }
    container.appendChild(alert);
  }

  _mountNativeCards(t) {
    if (!this.shadowRoot) return;
    if (!this._expanded || !this._expanded.temperatures) return;
    const specs = this._nativeCardSpecs(t);
    const container = this.shadowRoot.querySelector('[data-native-card="parent-temperature"]');
    if (!container) return;
    if (!specs.length) {
      this._showNativeAlert(container, t["parent.chart.no_data"]);
      return;
    }
    const spec = specs[0];
    this._loadCardHelpers()
      .then((helpers) => {
        if (!this.shadowRoot) return;
        const liveContainer = this.shadowRoot.querySelector(
          '[data-native-card="' + spec.container + '"]'
        );
        if (!liveContainer) return;
        if (!helpers || typeof helpers.createCardElement !== "function") {
          this._showNativeAlert(liveContainer, t["parent.chart.unavailable"]);
          return;
        }
        const signature = JSON.stringify(spec.config);
        const cached = this._nativeCards[spec.container];
        let card = cached && cached.signature === signature ? cached.card : null;
        try {
          if (!card) {
            card = helpers.createCardElement(spec.config);
            this._nativeCards[spec.container] = { signature, card };
          }
          card.hass = this._hass;
          while (liveContainer.firstChild) {
            liveContainer.removeChild(liveContainer.firstChild);
          }
          liveContainer.appendChild(card);
        } catch (err) {
          this._showNativeAlert(liveContainer, t["parent.chart.unavailable"]);
        }
      })
      .catch(() => {
        if (!this.shadowRoot) return;
        const liveContainer = this.shadowRoot.querySelector(
          '[data-native-card="' + spec.container + '"]'
        );
        this._showNativeAlert(liveContainer, t["parent.chart.unavailable"]);
      });
  }

  _configureSelector(t, view) {
    const selector = this.shadowRoot && this.shadowRoot.querySelector("#manual-temp");
    if (!selector) return;
    const current = clampTemperature(this._currentTargetTemperature());
    const fallbackValue = current === null ? 20 : current;
    let value = fallbackValue;
    if (this._manualTemperature !== null && this._manualTemperature !== undefined) {
      const parsed = clampTemperature(this._manualTemperature);
      if (parsed !== null) value = parsed;
    }
    selector.hass = this._hass;
    selector.selector = {
      number: {
        min: 17,
        max: 23,
        step: 1,
        unit_of_measurement: "°C",
      },
    };
    selector.value = value;
    selector.disabled = !view.actionsEnabled;
    if (!view.contractExtensionsEnabled) selector.disabled = true;
    if (view.actionsEnabled && view.contractExtensionsEnabled) {
      selector.removeAttribute("disabled");
    } else {
      selector.setAttribute("disabled", "");
    }
    selector.addEventListener("value-changed", (event) => {
      const raw = event && event.detail ? event.detail.value : undefined;
      if (raw === undefined || raw === null || String(raw).trim() === "") {
        this._manualTemperature = null;
      } else {
        const parsed = clampTemperature(raw);
        this._manualTemperature = parsed === null ? raw : parsed;
      }
      const label = this.shadowRoot
        ? this.shadowRoot.querySelector('[data-action="manual"] .btn-label')
        : null;
      if (label) {
        const display = this._manualValue();
        label.textContent = String(t["parent.manual.action"]).replace(
          "{value}",
          String(display)
        );
      }
    });
  }

  _captureFocus() {
    try {
      const active = this.shadowRoot && this.shadowRoot.activeElement;
      if (!active || typeof active.getAttribute !== "function") return null;
      return active.getAttribute("data-focus-key");
    } catch (err) {
      return null;
    }
  }

  _restoreFocus(focusKey) {
    try {
      if (!focusKey || !this.shadowRoot) return;
      const escaped = String(focusKey).replace(/["\\]/g, "\\$&");
      const target = this.shadowRoot.querySelector(
        '[data-focus-key="' + escaped + '"]'
      );
      if (target && typeof target.focus === "function") {
        target.focus();
      }
    } catch (err) {
      // Best-effort focus restoration only.
    }
  }

  render() {
    if (!this.shadowRoot) return;
    const focusKey = this._captureFocus();
    const view = this._computeView();
    const t = view.t;
    const readOnlyHtml = view.actionsEnabled
      ? ""
      : `<span class="readonly">${escapeHtml(t["parent.read_only_short"])}</span>`;
    const incidentHtml = this._renderIncident(t, view);
    const heroHtml = this._renderHero(t, view);
    const modeHtml = this._renderMode(t, view);
    const actionsHtml = this._renderActions(t, view);
    const detailsHtml = this._renderDetails(t, view);
    const dialogHtml = this._renderDialog(t, view);
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
          font-family: inherit;
          font-size: var(--ha-font-size-xl, 20px);
          line-height: var(--ha-line-height-relaxed, 1.45);
        }
        ha-card {
          --ha-card-border-radius: var(--ha-border-radius-l, 16px);
        }
        .wrap {
          width: 100%;
          max-width: 620px;
          margin: 0 auto;
          padding: var(--ha-space-4, 16px);
          display: grid;
          grid-template-columns: 1fr;
          gap: var(--ha-space-4, 16px);
          box-sizing: border-box;
        }
        .top {
          display: flex;
          align-items: baseline;
          justify-content: space-between;
          gap: var(--ha-space-3, 12px);
        }
        h1 {
          margin: 0;
          font-size: var(--ha-font-size-2xl, 24px);
          font-weight: var(--ha-font-weight-medium, 500);
          line-height: var(--ha-line-height-tight, 1.2);
        }
        .readonly {
          font-size: var(--ha-font-size-xl, 20px);
          color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor));
        }
        .card-content {
          display: grid;
          grid-template-columns: 1fr;
          gap: var(--ha-space-4, 16px);
          padding: var(--ha-space-4, 16px);
        }
        .hero, .dialog-body, .manual-entry, .details {
          display: grid;
          grid-template-columns: 1fr;
          gap: var(--ha-space-3, 12px);
        }
        .label, .room-line, .incident-title, .incident-contact {
          display: flex;
          align-items: center;
          gap: var(--ha-space-2, 8px);
          font-size: var(--ha-font-size-xl, 20px);
          color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor));
        }
        .hero-value {
          font-size: calc(var(--ha-font-size-5xl, 40px) * 1.5);
          line-height: 1;
          font-weight: var(--ha-font-weight-bold, 700);
          font-variant-numeric: tabular-nums;
          text-align: center;
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
        }
        .room-line {
          justify-content: center;
          color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor));
        }
        .state {
          font-size: var(--ha-font-size-2xl, 24px);
          font-weight: var(--ha-font-weight-medium, 500);
          line-height: var(--ha-line-height-tight, 1.25);
          text-align: center;
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
        }
        .stepper-row {
          display: grid;
          grid-template-columns: 1fr auto 1fr;
          align-items: center;
          gap: var(--ha-space-3, 12px);
        }
        .stepper-row ha-button {
          min-height: var(--ha-button-min-height, 64px);
          min-width: 64px;
        }
        .stepper-glyph {
          font-size: var(--ha-font-size-3xl, 28px);
          font-weight: var(--ha-font-weight-bold, 700);
        }
        .mode-group, .actions {
          display: grid;
          grid-template-columns: 1fr;
          gap: var(--ha-space-3, 12px);
        }
        ha-button {
          display: block;
          width: 100%;
          min-height: var(--ha-button-min-height, 56px);
          --ha-button-height: var(--ha-button-min-height, 56px);
          font-size: var(--ha-font-size-2xl, 24px);
          font-weight: var(--ha-font-weight-medium, 500);
        }
        ha-button ha-icon {
          margin-right: var(--ha-space-2, 8px);
        }
        ha-selector {
          display: block;
          width: 100%;
          min-height: var(--ha-button-min-height, 56px);
          font-size: var(--ha-font-size-2xl, 24px);
        }
        .incident-title {
          font-weight: var(--ha-font-weight-medium, 500);
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
        }
        .incident-help, .incident-contact, .help, .consequence {
          margin: 0;
          font-size: var(--ha-font-size-xl, 20px);
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
        }
        ha-expansion-panel {
          display: block;
          width: 100%;
        }
        .native-card {
          display: block;
          width: 100%;
          border-radius: var(--ha-border-radius-m, 12px);
          overflow: hidden;
        }
        ha-dialog .dialog-body {
          padding: var(--ha-space-4, 16px);
        }
        ha-dialog ha-button {
          min-height: var(--ha-button-min-height, 56px);
        }
      </style>
      <div class="wrap" role="main" aria-label="${escapeHtml(t["parent.title"])}">
        <header class="top">
          <h1>${escapeHtml(t["parent.title"])}</h1>
          ${readOnlyHtml}
        </header>
        ${incidentHtml}
        <ha-card>
          <div class="card-content">
            ${heroHtml}
            ${modeHtml}
            ${actionsHtml}
            <div class="status-slot">${this._renderStatus(t)}</div>
            ${detailsHtml}
          </div>
        </ha-card>
        ${dialogHtml}
      </div>
    `;
    this.shadowRoot.querySelectorAll("[data-action]").forEach((button) => {
      button.addEventListener("click", () => {
        this._onActionClick(button.getAttribute("data-action") || "");
      });
    });
    this.shadowRoot.querySelectorAll("[data-confirm]").forEach((button) => {
      button.addEventListener("click", () => {
        this._onConfirm(button.getAttribute("data-confirm") || "");
      });
    });
    const dialog = this.shadowRoot.querySelector("ha-dialog");
    if (dialog) {
      dialog.addEventListener("closed", () => {
        this._onDialogClosed();
      });
    }
    this.shadowRoot.querySelectorAll("ha-expansion-panel").forEach((panel) => {
      const panelKey = panel.getAttribute("data-panel-key") || "";
      panel.addEventListener("expanded-changed", (event) => {
        const target = event && event.currentTarget ? event.currentTarget : panel;
        let expanded = false;
        if (target && typeof target.expanded === "boolean") {
          expanded = target.expanded;
        } else if (event && event.detail && typeof event.detail.expanded === "boolean") {
          expanded = event.detail.expanded;
        } else if (target && typeof target.hasAttribute === "function") {
          expanded = target.hasAttribute("expanded");
        }
        if (!panelKey || this._expanded[panelKey] === expanded) return;
        this._expanded[panelKey] = expanded;
        if (this._pending || this._manualOpen) {
          this._pendingRender = true;
        } else {
          this.render();
        }
      });
    });
    this._configureSelector(t, view);
    if (this._expanded && this._expanded.temperatures && !view.incident) {
      this._mountNativeCards(t);
    }
    const dialogOpen = Boolean(this._pending || this._manualOpen);
    if (dialogOpen) {
      this._dialogReturnFocus = focusKey || this._dialogReturnFocus;
      this._restoreFocus("confirm-no");
    } else {
      const fallback = this._dialogReturnFocus || "";
      const key =
        focusKey &&
        focusKey !== "confirm-no" &&
        focusKey !== "confirm-yes" &&
        focusKey !== "manual-apply"
          ? focusKey
          : fallback;
      this._restoreFocus(key);
      this._dialogReturnFocus = null;
    }
  }
}

if (!customElements.get("edilkamin-parent-panel")) {
  customElements.define("edilkamin-parent-panel", EdilkaminParentPanel);
}
