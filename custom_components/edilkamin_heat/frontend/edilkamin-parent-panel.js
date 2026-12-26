/*
 * Edilkamin Heat — parent panel (M3 actions gated by runtime config).
 * Built on Home Assistant UI kit elements (ha-card, ha-icon, ha-button,
 * ha-alert, ha-dialog, ha-selector) plus built-in Lovelace cards loaded via
 * window.loadCardHelpers(). No external plugin, CDN or network dependency.
 * Strings are an exact embedded copy of ui_strings.PANEL_STRINGS parent keys.
 * Read-only by default (parent_actions_enabled !== true); actions only call
 * the edilkamin_heat parent service allowlist.
 */
const EDILKAMIN_STRINGS = {
  "fr": {
    "parent.title": "Chauffage",
    "parent.subtitle": "Écran de consultation",
    "parent.remote_reminder": "En cas de doute ou si l'écran ne répond pas, utilisez la télécommande du poêle ou appelez votre fils.",
    "parent.contact_reminder": "En cas de doute, appelez {contact}. Sinon utilisez la télécommande du poêle.",
    "parent.actions.stop_only_banner": "Seul l'arrêt est disponible.",
    "parent.actions.degraded_banner": "Certaines commandes sont indisponibles — utilisez la télécommande.",
    "parent.actions.contract_locked": "Fonction non disponible — utilisez la télécommande",
    "parent.label.state": "État du chauffage",
    "parent.label.target": "Température voulue",
    "parent.label.room": "Température de la pièce",
    "parent.label.until": "Jusqu'à",
    "parent.label.messages": "À savoir",
    "parent.actions.title": "Commandes",
    "parent.actions.disabled_note": "Indisponible — utilisez la télécommande",
    "parent.actions.readonly_banner": "Écran de consultation : aucune commande n'est disponible ici.",
    "parent.action.stop": "Arrêter le chauffage",
    "parent.action.warmer": "Plus chaud",
    "parent.action.resume": "Reprendre",
    "parent.action.stop_help": "Le chauffage ne redémarrera pas tout seul.",
    "parent.action.warmer_help": "Le chauffage revient au programme ensuite.",
    "parent.action.resume_help": "Le chauffage suit à nouveau les horaires.",
    "parent.state.heating": "En chauffe jusqu'à {time}",
    "parent.state.heating_no_time": "En chauffe",
    "parent.state.boost": "Plus chaud jusqu'à {time}",
    "parent.state.boost_no_time": "Plus chaud",
    "parent.state.stopped": "Chauffage arrêté — il ne redémarrera pas tout seul",
    "parent.state.off": "Chauffage éteint (hors programme)",
    "parent.state.disabled": "Aucun programme actif — chauffage manuel",
    "parent.state.starting": "Démarrage en cours",
    "parent.state.safety": "Le chauffage s'est arrêté en sécurité. Il ne redémarrera pas tout seul.",
    "parent.state.safety_call": "Le chauffage s'est arrêté en sécurité. Il ne redémarrera pas tout seul. Utilisez la télécommande ou appelez …",
    "parent.state.unreachable": "Impossible de joindre le chauffage. Utilisez la télécommande.",
    "parent.state.stale": "Information pas à jour",
    "parent.state.unavailable": "Indisponible — utilisez la télécommande",
    "parent.state.unknown": "Information pas à jour",
    "parent.state.waiting": "Merci de patienter",
    "parent.state.manual": "Chauffage manuel",
    "parent.state.suspended": "Le chauffage est en pause",
    "parent.state.no_reading": "Information pas à jour",
    "parent.target.unit": "{value} °C",
    "parent.target.missing": "Indisponible — utilisez la télécommande",
    "parent.room.missing": "Température de la pièce non disponible",
    "parent.messages.none": "Aucune information particulière.",
    "parent.messages.stale": "Information pas à jour",
    "parent.messages.security": "Le chauffage s'est arrêté en sécurité. Il ne redémarrera pas tout seul. Utilisez la télécommande ou appelez …",
    "parent.messages.unreachable": "Impossible de joindre le chauffage. Utilisez la télécommande.",
    "parent.language": "fr",
    "parent.read_only": "Lecture seule",
    "parent.subtitle_commands": "Écran de commande",
    "parent.actions.enabled_banner": "Les commandes sont disponibles.",
    "parent.action.boost": "Plus chaud 2 h",
    "parent.action.boost_help": "Le chauffage reste plus chaud pendant 2 heures.",
    "parent.action.boost_cancel": "Annuler Plus chaud 2 h",
    "parent.action.boost_cancel_help": "Le chauffage revient au réglage prévu.",
    "parent.action.cooler": "Moins chaud",
    "parent.action.cooler_help": "La température voulue baisse de 1 °C.",
    "parent.action.warmer_up_help": "La température voulue monte de 1 °C.",
    "parent.action.turn_on": "Allumer",
    "parent.action.turn_on_help": "Le chauffage suit le programme.",
    "parent.action.manual": "Mode manuel",
    "parent.action.manual_help": "Chauffage continu à la température choisie, sans horaire.",
    "parent.action.manual_temperature": "Température voulue en mode manuel",
    "parent.action.manual_apply": "Régler la température",
    "parent.action.return_program": "Revenir au programme",
    "parent.action.return_program_help": "Le chauffage suit à nouveau les horaires.",
    "parent.action.enable_program": "Activer le programme",
    "parent.action.disable_program": "Désactiver le programme",
    "parent.action.program_help": "Le programme reprend ses horaires.",
    "parent.action.program_disable_help": "Le programme est mis en pause.",
    "parent.action.confort": "Confort",
    "parent.action.eco": "Éco",
    "parent.action.confirm": "Confirmer",
    "parent.action.cancel": "Annuler",
    "parent.action.confirm_question": "Confirmer « {action} » ?",
    "parent.action.confirm_help": "Appuyez sur Confirmer pour valider.",
    "parent.status.stop_requested": "Arrêt demandé…",
    "parent.status.stop_confirmed": "Chauffage arrêté — il ne redémarrera pas tout seul.",
    "parent.status.stop_unconfirmed": "Arrêt demandé, pas encore confirmé…",
    "parent.status.sending": "Demande envoyée…",
    "parent.status.sent": "Commande envoyée.",
    "parent.status.not_confirmed": "Commande non confirmée. Le chauffage garde son réglage actuel.",
    "parent.action.temperature_invalid": "Température entre 17 et 23 °C.",
    "parent.chart.title": "Température",
    "parent.chart.target_title": "Température voulue",
    "parent.chart.room_title": "Température de la pièce",
    "parent.chart.history_title": "Températures sur 24 heures",
    "parent.chart.sparkline_title": "Évolution récente",
    "parent.chart.unavailable": "Graphique indisponible pour le moment.",
    "parent.chart.no_data": "Aucune température disponible.",
    "parent.dialog.title": "Confirmation",
    "parent.dialog.consequence": "Ce qui va se passer",
    "parent.confirm.stop_consequence": "Le chauffage ne redémarrera pas tout seul.",
    "parent.confirm.boost_consequence": "Le chauffage restera plus chaud pendant 2 heures.",
    "parent.confirm.resume_consequence": "Le chauffage suit à nouveau les horaires.",
    "parent.confirm.turn_on_consequence": "Le chauffage suit le programme.",
    "parent.confirm.manual_consequence": "Le chauffage chauffe en continu à la température choisie, sans horaire.",
    "parent.confirm.return_program_consequence": "Le chauffage suit à nouveau les horaires.",
    "parent.confirm.enable_program_consequence": "Le programme reprend ses horaires.",
    "parent.confirm.disable_program_consequence": "Le programme est mis en pause."
  },
  "en": {
    "parent.title": "Heating",
    "parent.subtitle": "Information screen",
    "parent.remote_reminder": "If in doubt or if this screen does not respond, use the stove remote control or call your son.",
    "parent.contact_reminder": "If in doubt, call {contact}. Otherwise use the stove remote control.",
    "parent.actions.stop_only_banner": "Only stop is available.",
    "parent.actions.degraded_banner": "Some controls are unavailable — use the remote control.",
    "parent.actions.contract_locked": "Feature not available — use the remote control",
    "parent.label.state": "Heating status",
    "parent.label.target": "Wanted temperature",
    "parent.label.room": "Room temperature",
    "parent.label.until": "Until",
    "parent.label.messages": "Good to know",
    "parent.actions.title": "Controls",
    "parent.actions.disabled_note": "Unavailable — use the remote control",
    "parent.actions.readonly_banner": "Information screen: no control is available here.",
    "parent.action.stop": "Stop heating",
    "parent.action.warmer": "Warmer",
    "parent.action.resume": "Resume",
    "parent.action.stop_help": "Heating will not restart by itself.",
    "parent.action.warmer_help": "Heating returns to the schedule afterwards.",
    "parent.action.resume_help": "Heating follows the schedule again.",
    "parent.state.heating": "Heating until {time}",
    "parent.state.heating_no_time": "Heating",
    "parent.state.boost": "Warmer until {time}",
    "parent.state.boost_no_time": "Warmer",
    "parent.state.stopped": "Heating stopped — it will not restart by itself",
    "parent.state.off": "Heating off (outside schedule)",
    "parent.state.disabled": "No active schedule — manual heating",
    "parent.state.starting": "Starting",
    "parent.state.safety": "Heating stopped for safety. It will not restart by itself.",
    "parent.state.safety_call": "Heating stopped for safety. It will not restart by itself. Use the remote control or call …",
    "parent.state.unreachable": "Cannot reach heating. Use the remote control.",
    "parent.state.stale": "Information not up to date",
    "parent.state.unavailable": "Unavailable — use the remote control",
    "parent.state.unknown": "Information not up to date",
    "parent.state.waiting": "Please wait",
    "parent.state.manual": "Manual heating",
    "parent.state.suspended": "Heating is paused",
    "parent.state.no_reading": "Information not up to date",
    "parent.target.unit": "{value} °C",
    "parent.target.missing": "Unavailable — use the remote control",
    "parent.room.missing": "Room temperature not available",
    "parent.messages.none": "Nothing particular to report.",
    "parent.messages.stale": "Information not up to date",
    "parent.messages.security": "Heating stopped for safety. It will not restart by itself. Use the remote control or call …",
    "parent.messages.unreachable": "Cannot reach heating. Use the remote control.",
    "parent.language": "en",
    "parent.read_only": "Read only",
    "parent.subtitle_commands": "Control screen",
    "parent.actions.enabled_banner": "Controls are available.",
    "parent.action.boost": "Warmer 2 h",
    "parent.action.boost_help": "Heating stays warmer for 2 hours.",
    "parent.action.boost_cancel": "Cancel Warmer 2 h",
    "parent.action.boost_cancel_help": "Heating returns to the planned setting.",
    "parent.action.cooler": "Cooler",
    "parent.action.cooler_help": "The wanted temperature goes down by 1 °C.",
    "parent.action.warmer_up_help": "The wanted temperature goes up by 1 °C.",
    "parent.action.turn_on": "Turn on",
    "parent.action.turn_on_help": "Heating follows the schedule.",
    "parent.action.manual": "Manual mode",
    "parent.action.manual_help": "Continuous heating at the chosen temperature, without a schedule.",
    "parent.action.manual_temperature": "Wanted temperature in manual mode",
    "parent.action.manual_apply": "Set the temperature",
    "parent.action.return_program": "Return to schedule",
    "parent.action.return_program_help": "Heating follows the schedule again.",
    "parent.action.enable_program": "Enable schedule",
    "parent.action.disable_program": "Disable schedule",
    "parent.action.program_help": "The schedule resumes its times.",
    "parent.action.program_disable_help": "The schedule is paused.",
    "parent.action.confort": "Comfort",
    "parent.action.eco": "Eco",
    "parent.action.confirm": "Confirm",
    "parent.action.cancel": "Cancel",
    "parent.action.confirm_question": "Confirm \"{action}\"?",
    "parent.action.confirm_help": "Press Confirm to validate.",
    "parent.status.stop_requested": "Stop requested…",
    "parent.status.stop_confirmed": "Heating stopped — it will not restart by itself.",
    "parent.status.stop_unconfirmed": "Stop requested, not confirmed yet…",
    "parent.status.sending": "Request sent…",
    "parent.status.sent": "Command sent.",
    "parent.status.not_confirmed": "Command not confirmed. Heating keeps its current setting.",
    "parent.action.temperature_invalid": "Temperature between 17 and 23 °C.",
    "parent.chart.title": "Temperature",
    "parent.chart.target_title": "Wanted temperature",
    "parent.chart.room_title": "Room temperature",
    "parent.chart.history_title": "Temperatures over 24 hours",
    "parent.chart.sparkline_title": "Recent trend",
    "parent.chart.unavailable": "Chart unavailable for now.",
    "parent.chart.no_data": "No temperature available.",
    "parent.dialog.title": "Confirmation",
    "parent.dialog.consequence": "What will happen",
    "parent.confirm.stop_consequence": "Heating will not restart by itself.",
    "parent.confirm.boost_consequence": "Heating stays warmer for 2 hours.",
    "parent.confirm.resume_consequence": "Heating follows the schedule again.",
    "parent.confirm.turn_on_consequence": "Heating follows the schedule.",
    "parent.confirm.manual_consequence": "Continuous heating at the chosen temperature, without a schedule.",
    "parent.confirm.return_program_consequence": "Heating follows the schedule again.",
    "parent.confirm.enable_program_consequence": "The schedule resumes its times.",
    "parent.confirm.disable_program_consequence": "The schedule is paused."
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

const PARENT_ACTION_ICONS = {
  stop: "mdi:power",
  boost: "mdi:fire",
  cancel_boost: "mdi:fire-off",
  cooler: "mdi:thermometer-low",
  warmer: "mdi:thermometer-high",
  confort: "mdi:home-thermometer",
  eco: "mdi:leaf",
  resume: "mdi:play",
  turn_on: "mdi:power-on",
  manual: "mdi:thermometer",
  return_program: "mdi:calendar-clock",
  enable_program: "mdi:calendar-check",
  disable_program: "mdi:calendar-remove",
};

const PARENT_CONFIRM_CONSEQUENCES = {
  stop: "parent.confirm.stop_consequence",
  boost: "parent.confirm.boost_consequence",
  resume: "parent.confirm.resume_consequence",
  turn_on: "parent.confirm.turn_on_consequence",
  manual: "parent.confirm.manual_consequence",
  return_program: "parent.confirm.return_program_consequence",
  enable_program: "parent.confirm.enable_program_consequence",
  disable_program: "parent.confirm.disable_program_consequence",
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
    this._status = null;
    this._manualTemperature = null;
    this._cardHelpers = null;
    this._cardHelpersPromise = null;
    this._nativeCards = {};
  }

  set hass(value) {
    this._hass = value;
    this._updateNativeCardHass();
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

  _currentTargetTemperature() {
    const state = this._stateValue("target_temperature");
    if (!state) return 20;
    const parsed = clampTemperature(state.state);
    return parsed === null ? 20 : parsed;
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

    let stateText = t["parent.state.no_reading"];
    let degraded = null;
    let alertType = "info";
    if (degradedSafety) {
      stateText = t["parent.state.safety_call"];
      degraded = t["parent.messages.security"];
      alertType = "error";
    } else if (bridgeOffline) {
      stateText = t["parent.state.unreachable"];
      degraded = t["parent.messages.unreachable"];
      alertType = "warning";
    } else if (stale) {
      stateText = t["parent.state.stale"];
      degraded = t["parent.messages.stale"];
      alertType = "warning";
    } else if (heatingValue === "heating") {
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
    }

    let notes = [t["parent.messages.none"]];
    if (degraded) notes = [degraded];

    let targetText = t["parent.target.missing"];
    let roomText = t["parent.room.missing"];
    if (!valuesFresh) {
      targetText = t["parent.state.stale"];
      roomText = t["parent.state.stale"];
    } else {
      const targetState = this._stateValue("target_temperature");
      if (
        targetState &&
        targetState.state !== "unknown" &&
        targetState.state !== "unavailable" &&
        Number.isFinite(Number(targetState.state))
      ) {
        targetText = t["parent.target.unit"].replace(
          "{value}",
          String(targetState.state)
        );
      }
      const roomState = this._stateValue("room_temperature");
      if (this._isRoomFresh(roomState)) {
        roomText = t["parent.target.unit"].replace(
          "{value}",
          String(roomState.state)
        );
      } else {
        roomText = t["parent.state.stale"];
      }
    }

    const actionsEnabled = this._actionsEnabled();
    const stopEnabled = Boolean(actionsEnabled && bridgeOnline && !bridgeOffline);
    const otherActionsEnabled = Boolean(
      stopEnabled && valuesFresh && !degradedSafety
    );
    const showOnlyStop = degradedSafety;
    const reminderText = parentContact
      ? t["parent.contact_reminder"].replace("{contact}", parentContact)
      : t["parent.remote_reminder"];
    let bannerText = t["parent.actions.readonly_banner"];
    let bannerType = "info";
    if (actionsEnabled) {
      if (showOnlyStop) {
        bannerText = t["parent.actions.stop_only_banner"];
        bannerType = "warning";
      } else if (!valuesFresh || !otherActionsEnabled) {
        bannerText = t["parent.actions.degraded_banner"];
        bannerType = "warning";
      } else {
        bannerText = t["parent.actions.enabled_banner"];
        bannerType = "success";
      }
    }

    return {
      t,
      stateText,
      notes,
      alertType,
      targetText,
      roomText,
      stale,
      bridgeOffline,
      bridgeOnline,
      valuesFresh,
      lang,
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
      actionsEnabled,
      reminderText,
      bannerText,
      bannerType,
    };
  }

  _button(t, action, labelKey, helpKey, enabled, disabledAttr, ariaDisabled) {
    const disabledPart = enabled ? "" : `${disabledAttr} ${ariaDisabled}`;
    const extensionAction = PARENT_CONTRACT_EXTENSION_ACTIONS.includes(action);
    const reasonKey = extensionAction && !enabled
      ? "parent.actions.contract_locked"
      : "parent.actions.disabled_note";
    const unavailable = enabled
      ? ""
      : `<span class="unavailable">${escapeHtml(t[reasonKey])}</span>`;
    const help = helpKey
      ? `<span class="help">${escapeHtml(t[helpKey] || "")}</span>`
      : "";
    const icon = PARENT_ACTION_ICONS[action] || "mdi:fire";
    const variant = action === "stop" ? "danger" : (action === "cancel_boost" || action === "eco" ? "neutral" : "brand");
    const appearance = action === "stop" ? "filled" : (action === "cancel_boost" ? "outlined" : "accent");
    return `<ha-button type="button" variant="${escapeHtml(variant)}" appearance="${escapeHtml(appearance)}" size="xl" data-action="${escapeHtml(action)}" ${disabledPart}>
      <ha-icon icon="${escapeHtml(icon)}"></ha-icon>
      <span class="btn-label">${escapeHtml(t[labelKey])}</span>
      ${help}
      ${unavailable}
    </ha-button>`;
  }

  _renderActions(t, view, disabledAttr, ariaDisabled) {
    const stopEnabled = view.stopEnabled;
    const enabled = view.otherActionsEnabled;
    const current = clampTemperature(this._currentTargetTemperature());
    const currentText = current === null ? "20" : String(current);
    const manualValue =
      this._manualTemperature !== null && this._manualTemperature !== undefined
        ? this._manualTemperature
        : currentText;
    const parts = [];
    parts.push(this._button(t, "stop", "parent.action.stop", "parent.action.stop_help", stopEnabled, disabledAttr, ariaDisabled));
    // In uncertain/alarm/safe states only Stop is shown/actionable (INV-6).
    if (view.showOnlyStop) {
      return parts.join("");
    }
    parts.push(this._button(t, "boost", "parent.action.boost", "parent.action.boost_help", enabled, disabledAttr, ariaDisabled));
    parts.push(this._button(t, "cancel_boost", "parent.action.boost_cancel", "parent.action.boost_cancel_help", enabled, disabledAttr, ariaDisabled));
    parts.push(this._button(t, "cooler", "parent.action.cooler", "parent.action.cooler_help", enabled, disabledAttr, ariaDisabled));
    parts.push(this._button(t, "warmer", "parent.action.warmer", "parent.action.warmer_up_help", enabled, disabledAttr, ariaDisabled));
    parts.push(this._button(t, "confort", "parent.action.confort", "", enabled, disabledAttr, ariaDisabled));
    parts.push(this._button(t, "eco", "parent.action.eco", "", enabled, disabledAttr, ariaDisabled));
    parts.push(this._button(t, "resume", "parent.action.resume", "parent.action.resume_help", enabled, disabledAttr, ariaDisabled));
    parts.push(this._button(t, "turn_on", "parent.action.turn_on", "parent.action.turn_on_help", enabled, disabledAttr, ariaDisabled));
    const extensionsEnabled = Boolean(view.contractExtensionsEnabled === true);
    const inputEnabled = Boolean(enabled && extensionsEnabled);
    const inputDisabled = inputEnabled ? "" : `${disabledAttr} ${ariaDisabled}`;
    const inputUnavailable = inputEnabled
      ? ""
      : `<span class="unavailable">${escapeHtml(t["parent.actions.contract_locked"])}</span>`;
    parts.push(`<div class="manual-block">
      <div class="label">${escapeHtml(t["parent.action.manual_temperature"])}</div>
      <ha-selector id="manual-temp" data-manual-input value="${escapeHtml(String(manualValue))}" ${inputDisabled}></ha-selector>
      <span class="help">${escapeHtml(t["parent.action.manual_help"])}</span>
      <ha-button type="button" variant="brand" appearance="accent" size="xl" data-action="manual" ${inputDisabled}>
        <ha-icon icon="mdi:thermometer"></ha-icon>
        <span class="btn-label">${escapeHtml(t["parent.action.manual_apply"])}</span>
        ${inputUnavailable}
      </ha-button>
    </div>`);
    parts.push(this._button(t, "return_program", "parent.action.return_program", "parent.action.return_program_help", enabled, disabledAttr, ariaDisabled));
    parts.push(this._button(t, "enable_program", "parent.action.enable_program", "parent.action.program_help", Boolean(enabled && extensionsEnabled), disabledAttr, ariaDisabled));
    parts.push(this._button(t, "disable_program", "parent.action.disable_program", "parent.action.program_disable_help", Boolean(enabled && extensionsEnabled), disabledAttr, ariaDisabled));
    return parts.join("");
  }

  _renderConfirm(t) {
    if (!this._pending) return "";
    const label = t[this._pending.labelKey] || "";
    const question = t["parent.action.confirm_question"].replace("{action}", label);
    const consequenceKey =
      this._pending.consequenceKey ||
      PARENT_CONFIRM_CONSEQUENCES[this._pending.service] ||
      "parent.action.confirm_help";
    const consequence = t[consequenceKey] || t["parent.action.confirm_help"];
    const danger = this._pending.service === "stop";
    const confirmAttrs = danger
      ? 'variant="danger" appearance="filled"'
      : 'variant="brand" appearance="accent"';
    return `<ha-dialog open header-title="${escapeHtml(question)}">
      <div class="dialog-body">
        <div class="label">${escapeHtml(t["parent.dialog.consequence"])}</div>
        <ha-alert alert-type="warning">${escapeHtml(consequence)}</ha-alert>
        <p class="help">${escapeHtml(t["parent.action.confirm_help"])}</p>
      </div>
      <ha-button slot="secondaryAction" variant="neutral" appearance="plain" size="l" data-confirm="no">
        <ha-icon icon="mdi:close"></ha-icon>
        <span class="btn-label">${escapeHtml(t["parent.action.cancel"])}</span>
      </ha-button>
      <ha-button slot="primaryAction" ${confirmAttrs} size="l" data-confirm="yes">
        <ha-icon icon="mdi:check"></ha-icon>
        <span class="btn-label">${escapeHtml(t["parent.action.confirm"])}</span>
      </ha-button>
    </ha-dialog>`;
  }

  _renderStatus(t) {
    const text = this._statusText(t);
    if (!text) return "";
    const key = this._status ? this._status.key : "";
    let alertType = "info";
    if (key === "parent.status.stop_confirmed" || key === "parent.status.sent") {
      alertType = "success";
    } else if (key === "parent.status.not_confirmed" || key === "parent.status.stop_unconfirmed") {
      alertType = "warning";
    } else if (key === "parent.action.temperature_invalid") {
      alertType = "error";
    }
    return `<div role="status" aria-live="polite"><ha-alert alert-type="${escapeHtml(alertType)}">${escapeHtml(text)}</ha-alert></div>`;
  }

  _specFor(actionKey, view) {
    const t = view.t;
    if (actionKey === "stop") {
      return {
        service: "stop",
        params: {},
        labelKey: "parent.action.stop",
        consequenceKey: "parent.confirm.stop_consequence",
        needsConfirm: view.uncertain,
      };
    }
    if (actionKey === "boost") {
      const alreadyWarm = view.heatingValue === "heating" || view.heatingValue === "boost";
      return {
        service: "boost",
        params: {},
        labelKey: "parent.action.boost",
        consequenceKey: "parent.confirm.boost_consequence",
        needsConfirm: !alreadyWarm || view.overrideMode === "stop",
      };
    }
    if (actionKey === "cancel_boost") {
      return { service: "cancel_boost", params: {}, labelKey: "parent.action.boost_cancel", needsConfirm: false };
    }
    if (actionKey === "cooler" || actionKey === "warmer") {
      const base = this._currentTargetTemperature();
      const delta = actionKey === "cooler" ? -1 : 1;
      const value = clampTemperature(base + delta);
      if (value === null) return null;
      return {
        service: "adjust",
        params: { value: value },
        labelKey: actionKey === "cooler" ? "parent.action.cooler" : "parent.action.warmer",
        needsConfirm: false,
      };
    }
    if (actionKey === "resume") {
      return {
        service: "resume",
        params: {},
        labelKey: "parent.action.resume",
        consequenceKey: "parent.confirm.resume_consequence",
        needsConfirm: view.uncertain,
      };
    }
    if (actionKey === "turn_on") {
      return {
        service: "turn_on",
        params: {},
        labelKey: "parent.action.turn_on",
        consequenceKey: "parent.confirm.turn_on_consequence",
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
      return {
        service: "set_manual",
        params: { value: value },
        labelKey: "parent.action.manual",
        consequenceKey: "parent.confirm.manual_consequence",
        needsConfirm: true,
      };
    }
    if (actionKey === "return_program") {
      return {
        service: "return_to_program",
        params: {},
        labelKey: "parent.action.return_program",
        consequenceKey: "parent.confirm.return_program_consequence",
        needsConfirm: true,
      };
    }
    if (actionKey === "enable_program") {
      return {
        service: "enable_program",
        params: {},
        labelKey: "parent.action.enable_program",
        consequenceKey: "parent.confirm.enable_program_consequence",
        needsConfirm: true,
      };
    }
    if (actionKey === "disable_program") {
      return {
        service: "disable_program",
        params: {},
        labelKey: "parent.action.disable_program",
        consequenceKey: "parent.confirm.disable_program_consequence",
        needsConfirm: true,
      };
    }
    if (actionKey === "confort" || actionKey === "eco") {
      return {
        service: "set_profile",
        params: { profile: actionKey },
        labelKey: actionKey === "confort" ? "parent.action.confort" : "parent.action.eco",
        needsConfirm: false,
      };
    }
    return null;
  }

  _canExecuteAction(actionKey, view) {
    if (!view) return false;
    if (PARENT_CONTRACT_EXTENSION_ACTIONS.includes(actionKey)) return false;
    if (actionKey === "stop") return view.stopEnabled === true;
    return view.otherActionsEnabled === true;
  }

  async _onActionClick(actionKey) {
    if (!this._actionsEnabled()) return;
    const view = this._computeView();
    if (!this._canExecuteAction(actionKey, view)) {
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
      this._status = null;
      this.render();
      return;
    }
    await this._run(spec, false);
  }

  async _onConfirm(decision) {
    if (decision !== "yes") {
      this._pending = null;
      this.render();
      return;
    }
    const spec = this._pending;
    this._pending = null;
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
    if (!this._pending) return;
    this._pending = null;
    this.render();
  }

  async _run(spec, confirmed) {
    const lang = (this._hass && this._hass.language) || "fr";
    const t = parentStrings(lang);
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
      const message = String((err && (err.message || err.error || err)) || "").toLowerCase();
      if (spec.service === "stop" && (message.includes("uncertain") || message.includes("timeout"))) {
        this._status = { key: "parent.status.stop_unconfirmed" };
      } else if (spec.service === "stop") {
        this._status = { key: "parent.status.not_confirmed" };
      } else if (message.includes("uncertain") || message.includes("timeout")) {
        this._status = { key: "parent.status.not_confirmed" };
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
    const value =
      this._manualTemperature !== null && this._manualTemperature !== undefined
        ? this._manualTemperature
        : fallbackValue;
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
      this._manualTemperature = raw === undefined || raw === null ? null : raw;
    });
  }

  render() {
    if (!this.shadowRoot) return;
    const view = this._computeView();
    const t = view.t;
    const noteHtml = view.notes
      .map(
        (note) =>
          `<ha-alert alert-type="${escapeHtml(view.alertType)}">${escapeHtml(note)}</ha-alert>`
      )
      .join("");
    const disabled = "disabled";
    const ariaDisabled = 'aria-disabled="true"';
    const body = this._renderActions(t, view, disabled, ariaDisabled);
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
          font-family: inherit;
          font-size: var(--ha-font-size-2xl, 22px);
          line-height: var(--ha-line-height-relaxed, 1.45);
        }
        ha-card {
          --ha-card-border-radius: var(--ha-border-radius-l, 16px);
        }
        .wrap {
          max-width: 760px;
          margin: 0 auto;
          padding: var(--ha-space-4, 16px);
          display: flex;
          flex-direction: column;
          gap: var(--ha-space-4, 16px);
        }
        .card-content {
          display: flex;
          flex-direction: column;
          gap: var(--ha-space-3, 12px);
          padding: var(--ha-space-4, 16px);
        }
        .title-row { display: flex; align-items: center; gap: var(--ha-space-2, 8px); }
        h1 { margin: 0; font-size: var(--ha-font-size-3xl, 26px); font-weight: var(--ha-font-weight-bold, 700); line-height: var(--ha-line-height-tight, 1.2); }
        h2 { margin: 0; font-size: var(--ha-font-size-2xl, 22px); font-weight: var(--ha-font-weight-bold, 700); }
        .subtitle, .label, .help {
          font-size: var(--ha-font-size-xl, 20px);
          color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor));
        }
        .label { display: flex; align-items: center; gap: var(--ha-space-1, 4px); margin-bottom: var(--ha-space-1, 4px); }
        .value {
          font-size: var(--ha-font-size-3xl, 28px);
          font-weight: var(--ha-font-weight-bold, 700);
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
        }
        .state {
          font-size: var(--ha-font-size-4xl, 32px);
          font-weight: var(--ha-font-weight-bold, 700);
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
        }
        .layout, .actions, .manual-block {
          display: grid;
          grid-template-columns: 1fr;
          gap: var(--ha-space-3, 12px);
        }
        .manual-block { gap: var(--ha-space-2, 8px); }
        .native-card {
          display: block;
          width: 100%;
          border-radius: var(--ha-border-radius-m, 12px);
          overflow: hidden;
        }
        .reminder {
          display: flex;
          align-items: flex-start;
          gap: var(--ha-space-2, 8px);
          font-size: var(--ha-font-size-xl, 20px);
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
        }
        .dialog-body {
          display: flex;
          flex-direction: column;
          gap: var(--ha-space-3, 12px);
          padding: var(--ha-space-4, 16px);
        }
        ha-button {
          display: block;
          width: 100%;
          min-height: var(--ha-button-min-height, 56px);
          --ha-button-height: var(--ha-button-min-height, 56px);
          font-size: var(--ha-font-size-2xl, 22px);
          font-weight: var(--ha-font-weight-medium, 500);
        }
        ha-button .btn-label, ha-button .help, ha-button .unavailable {
          display: block;
          font-size: var(--ha-font-size-xl, 20px);
        }
        ha-button ha-icon { margin-right: var(--ha-space-2, 8px); }
        ha-selector {
          display: block;
          width: 100%;
          min-height: var(--ha-button-min-height, 56px);
          font-size: var(--ha-font-size-2xl, 22px);
        }
        ha-dialog ha-button { min-height: var(--ha-button-min-height, 56px); }
      </style>
      <div class="wrap" role="main" aria-label="${escapeHtml(t["parent.title"])}">
        <ha-card>
          <div class="card-content">
            <div class="title-row">
              <ha-icon icon="mdi:fire"></ha-icon>
              <h1>${escapeHtml(t["parent.title"])}</h1>
            </div>
            <div class="subtitle">${escapeHtml(view.actionsEnabled ? t["parent.subtitle_commands"] : t["parent.subtitle"] + " · " + t["parent.read_only"])}</div>
            <ha-alert alert-type="${escapeHtml(view.bannerType)}">${escapeHtml(view.bannerText)}</ha-alert>
          </div>
        </ha-card>
        <ha-card>
          <div class="card-content layout">
            <div>
              <div class="label"><ha-icon icon="mdi:alert"></ha-icon> ${escapeHtml(t["parent.label.state"])}</div>
              <div class="state" role="status" aria-live="polite">${escapeHtml(view.stateText)}</div>
            </div>
            <div>
              <div class="label"><ha-icon icon="mdi:thermometer"></ha-icon> ${escapeHtml(t["parent.label.target"])}</div>
              <div class="value">${escapeHtml(view.targetText)}</div>
            </div>
            <div>
              <div class="label"><ha-icon icon="mdi:home"></ha-icon> ${escapeHtml(t["parent.label.room"])}</div>
              <div class="value">${escapeHtml(view.roomText)}</div>
            </div>
          </div>
        </ha-card>
        <ha-card>
          <div class="card-content">
            <div class="native-card" data-native-card="parent-temperature"></div>
          </div>
        </ha-card>
        <ha-card header="${escapeHtml(t["parent.label.messages"])}">
          <div class="card-content">
            ${noteHtml}
          </div>
        </ha-card>
        <ha-card header="${escapeHtml(t["parent.actions.title"])}">
          <div class="card-content">
            <div class="actions">
              ${body}
            </div>
            ${this._renderStatus(t)}
          </div>
        </ha-card>
        <ha-card>
          <div class="card-content">
            <div class="reminder"><ha-icon icon="mdi:phone"></ha-icon> ${escapeHtml(view.reminderText)}</div>
          </div>
        </ha-card>
        ${this._renderConfirm(t)}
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
    this._configureSelector(t, view);
    this._mountNativeCards(t);
  }
}

if (!customElements.get("edilkamin-parent-panel")) {
  customElements.define("edilkamin-parent-panel", EdilkaminParentPanel);
}
