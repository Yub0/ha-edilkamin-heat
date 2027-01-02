/*
 * Edilkamin Heat — parent panel (UX v5, read-only by default).
 * Built on Home Assistant UI kit elements (ha-card, ha-icon, ha-button,
 * ha-alert, ha-dialog, ha-selector, ha-expansion-panel) plus built-in
 * Lovelace cards loaded via window.loadCardHelpers().
 * Strings are an exact embedded copy of ui_strings_parent PARENT_FR/EN.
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
    "parent.unit.celsius": "{value} °C",
    "parent.tab.mix": "Mix",
    "parent.tab.thermostat": "Thermostat",
    "parent.aria.views": "Vues",
    "parent.boot.connecting": "Connexion au chauffage…",
    "parent.boot.reading": "Lecture du programme du poêle…",
    "parent.boot.syncing": "Synchronisation de l'état…",
    "parent.boot.error_title": "Impossible de charger l'état du chauffage.",
    "parent.boot.error_text": "Le chauffage met trop de temps à répondre.",
    "parent.boot.error_hint": "Vérifiez que le pont est allumé, puis réessayez.",
    "parent.action.retry": "Réessayer",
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
    "parent.boost.remaining": "Fin dans {remaining} · au lieu de {temp}°",
    "parent.boost.remaining_only": "Fin dans {remaining}",
    "parent.boost.less_than_minute": "moins d'une minute",
    "parent.incident.stale": "Les informations ne sont pas à jour.",
    "parent.incident.unreachable": "Le chauffage ne répond pas.",
    "parent.incident.stove_unreachable": "Le chauffage ne répond pas.",
    "parent.incident.help_remote": "Utilisez la télécommande.",
    "parent.incident.help_contact": "Ou appelez {contact}.",
    "parent.incident.safety": "Le chauffage s'est arrêté.",
    "parent.incident.safety_help": "Utilisez la télécommande.",
    "parent.incident.uncertain": "L'état du chauffage est incertain.",
    "parent.incident.uncertain_help": "Vous pouvez encore l'arrêter.",
    "parent.incident.incident": "Chauffage arrêté.",
    "parent.incident.incident_help": "Rallumez-le avec la télécommande.",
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
    "parent.status.refused": "Refusé. Le chauffage garde son réglage.",
    "parent.status.timeout": "Délai dépassé. Le chauffage garde son réglage.",
    "parent.status.comfort_on": "Grand confort activé.",
    "parent.status.comfort_off": "Grand confort désactivé.",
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
    "parent.options.title": "Options",
    "parent.comfort.title": "Grand confort",
    "parent.comfort.help": "Texte plus grand, contraste renforcé",
    "parent.comfort.on": "Activé",
    "parent.comfort.off": "Désactivé",
    "parent.program.title": "Programme",
    "parent.program.day": "Jour",
    "parent.program.night": "Nuit",
    "parent.program.outside": "Hors créneau",
    "parent.program.outside_eco": "Éco",
    "parent.program.unavailable": "Programme indisponible.",
    "parent.program.legend_day": "Jour {temp} · {range}",
    "parent.program.legend_night": "Nuit {temp} · {range}",
    "parent.program.legend_fallback": "Hors créneau {temp}",
    "parent.program.aria": "Programme sur 24 heures : Jour {dayTemp} de {dayStart} à {dayEnd} ; Nuit {nightTemp} de {nightEnd} à {nightStart}.",
    "parent.aria.mode": "Mode",
    "parent.aria.warmer": "Monter de 1 °C",
    "parent.aria.cooler": "Baisser de 1 °C",
    "parent.aria.stop": "Arrêter le chauffage",
    "parent.aria.temperature": "{value} degrés",
    "parent.aria.dial": "Température voulue {value} degrés, entre 17 et 23",
    "parent.aria.dial_stopped": "Chauffage arrêté",
    "parent.hero.bound_max": "Limite atteinte : 23 degrés.",
    "parent.hero.bound_min": "Limite atteinte : 17 degrés.",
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
    "parent.unit.celsius": "{value} °C",
    "parent.tab.mix": "Mix",
    "parent.tab.thermostat": "Thermostat",
    "parent.aria.views": "Views",
    "parent.boot.connecting": "Connecting to heating…",
    "parent.boot.reading": "Reading the stove schedule…",
    "parent.boot.syncing": "Syncing status…",
    "parent.boot.error_title": "Unable to load heating status.",
    "parent.boot.error_text": "Heating is taking too long to respond.",
    "parent.boot.error_hint": "Check that the bridge is on, then try again.",
    "parent.action.retry": "Try again",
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
    "parent.boost.remaining": "Ends in {remaining} · instead of {temp}°",
    "parent.boost.remaining_only": "Ends in {remaining}",
    "parent.boost.less_than_minute": "less than a minute",
    "parent.incident.stale": "Information is not up to date.",
    "parent.incident.unreachable": "Heating is not responding.",
    "parent.incident.stove_unreachable": "Heating is not responding.",
    "parent.incident.help_remote": "Use the remote control.",
    "parent.incident.help_contact": "Or call {contact}.",
    "parent.incident.safety": "Heating has stopped.",
    "parent.incident.safety_help": "Use the remote control.",
    "parent.incident.uncertain": "The heating state is uncertain.",
    "parent.incident.uncertain_help": "You can still stop it.",
    "parent.incident.incident": "Heating stopped.",
    "parent.incident.incident_help": "Turn it back on with the remote control.",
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
    "parent.status.refused": "Refused. Heating keeps its setting.",
    "parent.status.timeout": "Timed out. Heating keeps its setting.",
    "parent.status.comfort_on": "Large comfort on.",
    "parent.status.comfort_off": "Large comfort off.",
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
    "parent.options.title": "Options",
    "parent.comfort.title": "Large comfort",
    "parent.comfort.help": "Larger text, stronger contrast",
    "parent.comfort.on": "On",
    "parent.comfort.off": "Off",
    "parent.program.title": "Schedule",
    "parent.program.day": "Day",
    "parent.program.night": "Night",
    "parent.program.outside": "Outside slots",
    "parent.program.outside_eco": "Eco",
    "parent.program.unavailable": "Schedule unavailable.",
    "parent.program.legend_day": "Day {temp} · {range}",
    "parent.program.legend_night": "Night {temp} · {range}",
    "parent.program.legend_fallback": "Outside slots {temp}",
    "parent.program.aria": "Schedule over 24 hours: Day {dayTemp} from {dayStart} to {dayEnd}; Night {nightTemp} from {nightEnd} to {nightStart}.",
    "parent.aria.mode": "Mode",
    "parent.aria.warmer": "Raise by 1 °C",
    "parent.aria.cooler": "Lower by 1 °C",
    "parent.aria.stop": "Stop heating",
    "parent.aria.temperature": "{value} degrees",
    "parent.aria.dial": "Wanted temperature {value} degrees, between 17 and 23",
    "parent.aria.dial_stopped": "Heating stopped",
    "parent.hero.bound_max": "Limit reached: 23 degrees.",
    "parent.hero.bound_min": "Limit reached: 17 degrees.",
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
  retry: "mdi:refresh",
  comfort: "mdi:format-size",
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
    this._statusTimer = null;
    this._manualTemperature = null;
    this._expanded = {};
    this._dialogReturnFocus = null;
    this._cardHelpers = null;
    this._cardHelpersPromise = null;
    this._nativeCards = {};
    this._tab = "mix";
    this._comfort = false;
    this._bootFailed = false;
    this._loadingSince = Date.now();
    this._bootTimer = null;
    this._disconnected = false;
  }

  set hass(value) {
    this._hass = value;
    this._updateNativeCardHass();
    if (
      this._bootFailed &&
      this._hasBridgeEntities() &&
      this._findState("heating_state")
    ) {
      this._bootFailed = false;
      this._loadingSince = Date.now();
    }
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
    this._disconnected = false;
    this.render();
    this._scheduleBootCheck();
  }

  disconnectedCallback() {
    this._disconnected = true;
    if (this._bootTimer) {
      try {
        clearTimeout(this._bootTimer);
      } catch (err) {
        // Best-effort timer cleanup.
      }
      this._bootTimer = null;
    }
  }

  _scheduleBootCheck() {
    if (this._bootTimer) {
      try {
        clearTimeout(this._bootTimer);
      } catch (err) {
        this._bootTimer = null;
      }
      this._bootTimer = null;
    }
    if (
      typeof window === "undefined" ||
      !window ||
      typeof window.setTimeout !== "function"
    ) {
      return;
    }
    this._bootTimer = window.setTimeout(() => {
      this._bootTimer = null;
      if (this._disconnected) return;
      if (!this._hasBridgeEntities() || !this._findState("heating_state")) {
        this._bootFailed = true;
        if (this._pending || this._manualOpen) {
          this._pendingRender = true;
          return;
        }
        this.render();
      }
    }, 8000);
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

  _hasBridgeEntities() {
    const states = (this._hass && this._hass.states) || {};
    const bridge = this._bridgeId().toUpperCase();
    if (!bridge) return false;
    for (const state of Object.values(states)) {
      const attrs = (state && state.attributes) || {};
      if (!attrs.edilkamin_key) continue;
      if (String(attrs.bridge_id || "").toUpperCase() === bridge) return true;
    }
    return false;
  }

  _findState(key) {
    const states = (this._hass && this._hass.states) || {};
    const bridge = this._bridgeId().toUpperCase();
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

  _isStateFresh(state) {
    if (!state) return false;
    const raw = state.state;
    if (
      raw === null ||
      raw === undefined ||
      raw === "unknown" ||
      raw === "unavailable" ||
      raw === ""
    ) {
      return false;
    }
    const attrs = state.attributes || {};
    if (attrs.stale === true || attrs.fresh === false) return false;
    // Fail closed unless freshness is explicitly proven.
    return attrs.stale === false || attrs.fresh === true;
  }

  _freshAttrs(key) {
    const state = this._stateValue(key);
    if (!this._isStateFresh(state)) return {};
    return state.attributes || {};
  }

  _parseWhen(raw) {
    if (raw === null || raw === undefined) return null;
    if (typeof raw === "number") {
      if (!Number.isFinite(raw)) return null;
      return raw > 1e12 ? raw : raw * 1000;
    }
    const text = String(raw).trim();
    if (!text || text === "unknown" || text === "unavailable" || text === "none") {
      return null;
    }
    if (/^\d+(\.\d+)?$/.test(text)) {
      const numeric = Number(text);
      if (!Number.isFinite(numeric)) return null;
      return numeric > 1e12 ? numeric : numeric * 1000;
    }
    const parsed = Date.parse(text);
    return Number.isFinite(parsed) ? parsed : null;
  }

  _formatTime(raw) {
    const ms = this._parseWhen(raw);
    if (ms !== null) {
      const date = new Date(ms);
      if (!Number.isNaN(date.getTime())) {
        const hours = String(date.getHours()).padStart(2, "0");
        const minutes = String(date.getMinutes()).padStart(2, "0");
        return `${hours} h ${minutes}`;
      }
    }
    if (!raw || raw === "unknown" || raw === "unavailable" || raw === "none") {
      return "";
    }
    const match = String(raw).match(/T(\d{2}):(\d{2})/);
    if (match) return `${match[1]} h ${match[2]}`;
    const simple = String(raw).match(/^(\d{2}):(\d{2})/);
    if (simple) return `${simple[1]} h ${simple[2]}`;
    return "";
  }

  _parseClockString(raw) {
    const match = /^(\d{1,2}):(\d{2})$/.exec(String(raw === null || raw === undefined ? "" : raw).trim());
    if (!match) return null;
    const hours = Number(match[1]);
    const minutes = Number(match[2]);
    if (hours > 23 || minutes > 59) return null;
    return hours * 60 + minutes;
  }

  _formatClockMinutes(totalMinutes) {
    const hours = String(Math.floor(totalMinutes / 60)).padStart(2, "0");
    const minutes = String(totalMinutes % 60).padStart(2, "0");
    return `${hours}:${minutes}`;
  }

  _parseScheduleSlot(slot) {
    if (!slot || typeof slot !== "object") return null;
    const start = this._parseClockString(slot.start);
    const end = this._parseClockString(slot.end);
    const tempDc = Number(slot.temperature_dc);
    if (start === null || end === null || start === end) return null;
    if (!Number.isFinite(tempDc)) return null;
    const temp = tempDc / 10;
    if (!(temp >= 17 && temp <= 23)) return null;
    return {
      startMin: start,
      endMin: end,
      start: this._formatClockMinutes(start),
      end: this._formatClockMinutes(end),
      temp,
    };
  }

  _programmeData() {
    const state = this._stateValue("schedule_hash");
    if (!this._isStateFresh(state)) return null;
    const attrs = state.attributes || {};
    if (attrs.valid === false) return null;
    const raw = attrs.schedule;
    if (!raw || typeof raw !== "object") return null;
    const slots = Array.isArray(raw.slots) ? raw.slots : [];
    let daySlot = null;
    let nightSlot = null;
    for (const slot of slots) {
      if (!slot || typeof slot !== "object") continue;
      const id = String(slot.id || "").toLowerCase();
      if (id === "jour") daySlot = slot;
      if (id === "nuit") nightSlot = slot;
    }
    const day = this._parseScheduleSlot(daySlot);
    const night = this._parseScheduleSlot(nightSlot);
    if (!day || !night) return null;
    let fallbackTemp = null;
    if (raw.fallback && typeof raw.fallback === "object") {
      const fallbackDc = Number(raw.fallback.temperature_dc);
      if (Number.isFinite(fallbackDc) && fallbackDc >= 170 && fallbackDc <= 230) {
        fallbackTemp = fallbackDc / 10;
      }
    }
    const outside = typeof raw.outside === "string" ? raw.outside : "";
    return { day, night, fallbackTemp, outside };
  }

  _scheduleSegments(schedule) {
    if (!schedule) return [];
    const start = schedule.day.startMin;
    const end = schedule.day.endMin;
    const day = start < end
      ? [[start, end]]
      : [[start, 1440], [0, end]];
    const night = start < end
      ? [[0, start], [end, 1440]]
      : [[end, start]];
    const filterPositive = (list) => list.filter((range) => range[1] > range[0]);
    const pickLongest = (list) =>
      list.reduce((best, cur) =>
        cur[1] - cur[0] > best[1] - best[0] ? cur : best, list[0]);
    const dayRanges = filterPositive(day);
    const nightRanges = filterPositive(night);
    if (!dayRanges.length || !nightRanges.length) return [];
    const dayLabelRange = pickLongest(dayRanges);
    const nightLabelRange = pickLongest(nightRanges);
    const segments = [];
    for (const range of dayRanges) {
      segments.push({
        type: "day",
        from: range[0],
        to: range[1],
        minutes: range[1] - range[0],
        label: range === dayLabelRange,
      });
    }
    for (const range of nightRanges) {
      segments.push({
        type: "night",
        from: range[0],
        to: range[1],
        minutes: range[1] - range[0],
        label: range === nightLabelRange,
      });
    }
    segments.sort((a, b) => a.from - b.from);
    return segments;
  }

  _isStale(stateOverride) {
    const state = stateOverride || this._stateValue("heating_state");
    return !this._isStateFresh(state);
  }

  _isRoomFresh(state) {
    if (!this._isStateFresh(state)) return false;
    const raw = state.state;
    if (!Number.isFinite(Number(raw))) return false;
    const updated = state.last_reported || state.last_updated || state.last_changed;
    if (!updated) return false;
    const ts = Date.parse(updated);
    if (!Number.isFinite(ts)) return false;
    if (Date.now() - ts > ROOM_SENSOR_MAX_AGE_MS) return false;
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
    if (this._isStateFresh(state)) {
      return String(state.state).trim().toLowerCase();
    }
    const heatingAttrs = this._freshAttrs("heating_state");
    if (typeof heatingAttrs.override_mode === "string") {
      return heatingAttrs.override_mode.trim().toLowerCase();
    }
    return "";
  }

  _profileValue() {
    const sources = [
      this._freshAttrs("override_mode"),
      this._freshAttrs("target_temperature"),
    ];
    for (const attrs of sources) {
      const raw = attrs && attrs.profile;
      if (typeof raw !== "string") continue;
      const value = raw.trim().toLowerCase();
      if (value === "confort" || value === "eco") return value;
    }
    const slotState = this._stateValue("active_slot");
    const slotAttrs = this._freshAttrs("heating_state");
    const slotRaw = this._isStateFresh(slotState)
      ? slotState.state
      : (slotAttrs.active_slot || "");
    const slot = String(slotRaw || "").trim().toLowerCase();
    if (slot === "jour") return "confort";
    if (slot === "nuit") return "eco";
    return "";
  }

  _activeSlot() {
    const slotState = this._stateValue("active_slot");
    if (this._isStateFresh(slotState)) {
      return String(slotState.state).trim().toLowerCase();
    }
    const attrs = this._freshAttrs("heating_state");
    if (typeof attrs.active_slot === "string") {
      return attrs.active_slot.trim().toLowerCase();
    }
    const targetAttrs = this._freshAttrs("target_temperature");
    if (typeof targetAttrs.active_slot === "string") {
      return targetAttrs.active_slot.trim().toLowerCase();
    }
    return "";
  }

  _currentTargetTemperature() {
    const state = this._stateValue("target_temperature");
    if (!this._isStateFresh(state)) return 20;
    const parsed = clampTemperature(state.state);
    return parsed === null ? 20 : parsed;
  }

  _rawTargetTemperature() {
    const state = this._stateValue("target_temperature");
    if (!this._isStateFresh(state)) return null;
    return clampTemperature(state.state);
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
      key === "parent.status.not_confirmed" ||
      key === "parent.status.refused" ||
      key === "parent.status.timeout"
    ) {
      alertType = "warning";
    } else if (key === "parent.action.temperature_invalid") {
      alertType = "error";
    }
    return alertType;
  }

  _clearStatusTimer() {
    if (!this._statusTimer) return;
    try {
      clearTimeout(this._statusTimer);
    } catch (err) {
      // Best-effort timer cleanup.
    }
    this._statusTimer = null;
  }

  _setStatus(key) {
    this._clearStatusTimer();
    this._status = key ? { key } : null;
    if (!key) return;
    if (
      typeof window === "undefined" ||
      !window ||
      typeof window.setTimeout !== "function"
    ) {
      return;
    }
    const currentKey = key;
    this._statusTimer = window.setTimeout(() => {
      this._statusTimer = null;
      if (!this._status || this._status.key !== currentKey) return;
      this._status = null;
      if (this._pending || this._manualOpen) {
        this._pendingRender = true;
        return;
      }
      this.render();
    }, 6000);
  }

  _computeView() {
    const lang = (this._hass && this._hass.language) || "fr";
    const t = parentStrings(lang);
    const actionsEnabled = this._actionsEnabled();
    const hasHass = Boolean(this._hass);
    const hasBridgeConfig = Boolean(this._bridgeId());
    const hasBridgeEntities = this._hasBridgeEntities();
    const hasHeatingState = Boolean(this._findState("heating_state"));
    const bootFailed = Boolean(this._bootFailed) || (hasHass && hasBridgeEntities && !hasHeatingState);
    const loading = !bootFailed && (!hasHass || !hasBridgeConfig || !hasBridgeEntities);
    const elapsed = Date.now() - (this._loadingSince || Date.now());
    let bootStepKey = "parent.boot.connecting";
    if (elapsed > 1200) bootStepKey = "parent.boot.reading";
    if (elapsed > 2800) bootStepKey = "parent.boot.syncing";

    if (loading || bootFailed) {
      return {
        t,
        lang,
        actionsEnabled,
        loading,
        bootFailed,
        bootStepKey,
        stateText: "",
        alertType: "info",
        incident: false,
        incidentKind: "",
        incidentTitle: "",
        incidentHelp: "",
        incidentContact: "",
        parentContact: "",
        targetText: t["parent.target.missing"],
        targetNumeric: null,
        targetBase: 20,
        targetAria: "",
        dialAria: t["parent.aria.dial_stopped"],
        roomText: t["parent.room.missing"],
        roomMissing: true,
        roomNumeric: null,
        roomFresh: false,
        stale: false,
        bridgeOffline: false,
        bridgeOnline: false,
        valuesFresh: false,
        heatingValue: null,
        uncertain: false,
        alarm: false,
        safe: false,
        degradedSafety: false,
        showOnlyStop: false,
        stopEnabled: false,
        otherActionsEnabled: false,
        contractExtensionsEnabled: false,
        overrideMode: "",
        profile: "",
        boostActive: false,
        boostSub: "",
        manualActive: false,
        stopped: false,
        schedule: null,
        untilTime: "",
      };
    }

    const alertKeys = this._alertKeys();
    const bridgeState = this._stateValue("bridge_online");
    const bridgeOnline = Boolean(
      this._isStateFresh(bridgeState) && bridgeState.state === "on"
    );
    const bridgeOffline = alertKeys.includes("bridge_offline") || !bridgeOnline;
    const heating = this._stateValue("heating_state");
    const heatingValue = heating ? heating.state : null;
    const targetState = this._stateValue("target_temperature");
    const targetFresh = Boolean(
      this._isStateFresh(targetState) && Number.isFinite(Number(targetState.state))
    );
    const stale = Boolean(this._isStale(heating) || !targetFresh);
    const stoveState = this._stateValue("stove_reachable");
    let stoveUnreachable = false;
    if (!bridgeOffline) {
      if (this._isStateFresh(stoveState) && stoveState.state === "off") {
        stoveUnreachable = true;
      }
      if (this._freshAttrs("heating_state").stove_reachable === false) {
        stoveUnreachable = true;
      }
      if (this._freshAttrs("bridge_online").stove_reachable === false) {
        stoveUnreachable = true;
      }
      if (
        alertKeys.includes("stove_unreachable") ||
        alertKeys.includes("stove_offline")
      ) {
        stoveUnreachable = true;
      }
    }
    const valuesFresh = Boolean(
      !stale && bridgeOnline && !bridgeOffline && !stoveUnreachable && heating
    );
    const untilRaw = this._stateValue("override_until");
    const untilSource = this._isStateFresh(untilRaw)
      ? untilRaw.state
      : (this._freshAttrs("override_mode").until ||
          this._freshAttrs("target_temperature").until);
    const untilTime = this._formatTime(untilSource);
    const untilMs = this._parseWhen(untilSource);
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
    const incidentUnexpected = Boolean(
      !degradedSafety &&
      !bridgeOffline &&
      !stoveUnreachable &&
      !stale &&
      (alertKeys.includes("heating_expected_off") ||
        alertKeys.includes("abnormal_reboot"))
    );
    const parentContact = String(
      (this._config && this._config.parent_contact) || ""
    ).trim();
    const profile = this._profileValue();
    const schedule = this._programmeData();

    let alertType = "info";
    let incidentTitle = "";
    let incidentHelp = "";
    let incidentKind = "";
    if (safe || alarm) {
      incidentTitle = t["parent.incident.safety"];
      incidentHelp = t["parent.incident.safety_help"];
      alertType = "error";
      incidentKind = "safety";
    } else if (bridgeOffline) {
      incidentTitle = t["parent.incident.unreachable"];
      incidentHelp = t["parent.incident.help_remote"];
      alertType = "error";
      incidentKind = "offline";
    } else if (stoveUnreachable) {
      incidentTitle = t["parent.incident.stove_unreachable"];
      incidentHelp = t["parent.incident.help_remote"];
      alertType = "error";
      incidentKind = "stove";
    } else if (uncertain) {
      incidentTitle = t["parent.incident.uncertain"];
      incidentHelp = t["parent.incident.uncertain_help"];
      alertType = "warning";
      incidentKind = "uncertain";
    } else if (stale) {
      incidentTitle = t["parent.incident.stale"];
      incidentHelp = t["parent.incident.help_remote"];
      alertType = "warning";
      incidentKind = "stale";
    } else if (incidentUnexpected) {
      incidentTitle = t["parent.incident.incident"];
      incidentHelp = t["parent.incident.incident_help"];
      alertType = "error";
      incidentKind = "incident";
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
    if (valuesFresh && heatingValue === "heating") {
      stateText = untilTime
        ? t["parent.state.heating"].replace("{time}", untilTime)
        : t["parent.state.heating_no_time"];
    } else if (
      valuesFresh &&
      (heatingValue === "boost" || overrideMode === "boost")
    ) {
      stateText = untilTime
        ? t["parent.state.boost"].replace("{time}", untilTime)
        : t["parent.state.boost_no_time"];
    } else if (valuesFresh && heatingValue === "stopped") {
      stateText = t["parent.state.stopped"];
    } else if (valuesFresh && heatingValue === "off") {
      stateText = t["parent.state.off"];
    } else if (valuesFresh && heatingValue === "disabled") {
      stateText = t["parent.state.disabled"];
    } else if (valuesFresh && heatingValue === "suspended") {
      stateText = t["parent.state.suspended"];
    } else if (valuesFresh && heatingValue === "manual") {
      stateText = t["parent.state.manual"];
    } else if (valuesFresh && heatingValue === "starting") {
      stateText = t["parent.state.starting"];
    } else if (!valuesFresh) {
      stateText = t["parent.state.no_reading"];
    }
    if (incident) stateText = "";

    const hideValues = Boolean(incident || !valuesFresh);
    let targetText = t["parent.target.missing"];
    let targetNumeric = null;
    let targetAria = "";
    let targetBase = 20;
    let dialAria = t["parent.aria.dial_stopped"];
    let roomText = t["parent.room.missing"];
    let roomMissing = true;
    let roomNumeric = null;
    let roomFresh = false;
    if (!hideValues) {
      if (!incident) {
        dialAria = `${t["parent.label.target"]} ${t["parent.target.missing"]}`;
      }
      if (targetFresh && Number.isFinite(Number(targetState.state))) {
        const numeric = Number(targetState.state);
        const formatted = this._formatTempValue(numeric, lang);
        targetNumeric = numeric;
        targetText = t["parent.target.unit"].replace("{value}", formatted);
        targetAria = t["parent.aria.temperature"].replace("{value}", formatted);
        dialAria = t["parent.aria.dial"].replace("{value}", formatted);
        const clampedTarget = clampTemperature(numeric);
        targetBase = clampedTarget === null ? 20 : clampedTarget;
      }
      const roomState = this._stateValue("room_temperature");
      if (this._isRoomFresh(roomState)) {
        const numericRoom = Number(roomState.state);
        if (Number.isFinite(numericRoom)) {
          roomNumeric = numericRoom;
          roomFresh = true;
          roomText = t["parent.target.unit"].replace(
            "{value}",
            this._formatTempValue(numericRoom, lang)
          );
          roomMissing = false;
        }
      }
      if (roomMissing) {
        roomText = t["parent.room.missing"];
      }
    }

    const stopped = Boolean(!incident && heatingValue === "stopped");
    if (stopped) {
      dialAria = t["parent.aria.dial_stopped"];
    }
    const boostActive = Boolean(
      !incident && valuesFresh && (heatingValue === "boost" || overrideMode === "boost")
    );
    let boostSub = "";
    if (boostActive && untilMs !== null) {
      const remainingMs = untilMs - Date.now();
      if (remainingMs > 0) {
        const remaining = this._formatRemaining(remainingMs, t);
        let baseTemp = null;
        if (schedule) {
          const slot = this._activeSlot();
          if (slot === "jour") baseTemp = schedule.day.temp;
          else if (slot === "nuit") baseTemp = schedule.night.temp;
          else if (slot === "fallback") baseTemp = schedule.fallbackTemp;
        }
        if (baseTemp !== null && baseTemp !== undefined) {
          boostSub = t["parent.boost.remaining"]
            .replace("{remaining}", remaining)
            .replace("{temp}", this._formatTempValue(baseTemp, lang));
        } else {
          boostSub = t["parent.boost.remaining_only"].replace(
            "{remaining}",
            remaining
          );
        }
      }
    }
    const manualActive = Boolean(
      heatingValue === "manual" || overrideMode === "manual_on"
    );
    const stopEnabled = Boolean(actionsEnabled && bridgeOnline && !bridgeOffline);
    const otherActionsEnabled = Boolean(
      stopEnabled && valuesFresh && !degradedSafety && !incident
    );

    return {
      t,
      lang,
      actionsEnabled,
      loading: false,
      bootFailed: false,
      bootStepKey,
      stateText,
      alertType,
      incident,
      incidentKind,
      incidentTitle,
      incidentHelp,
      incidentContact,
      parentContact,
      targetText,
      targetNumeric,
      targetBase,
      targetAria,
      dialAria,
      roomText,
      roomMissing,
      roomNumeric,
      roomFresh,
      stale,
      bridgeOffline,
      bridgeOnline,
      valuesFresh,
      heatingValue,
      uncertain,
      alarm,
      safe,
      degradedSafety,
      showOnlyStop: degradedSafety,
      stopEnabled,
      otherActionsEnabled,
      contractExtensionsEnabled: false,
      overrideMode,
      profile,
      boostActive,
      boostSub,
      manualActive,
      stopped,
      schedule,
      untilTime,
    };
  }

  _formatRemaining(ms, t) {
    const minutes = Math.max(1, Math.ceil(ms / 60000));
    if (minutes <= 1) return t["parent.boost.less_than_minute"];
    if (minutes < 60) return `${minutes} min`;
    const hours = Math.floor(minutes / 60);
    const rest = minutes % 60;
    return rest ? `${hours} h ${String(rest).padStart(2, "0")}` : `${hours} h`;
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

  _renderTabs(t) {
    const isMix = this._tab !== "thermostat";
    const tabButton = (key, labelKey, selected) => {
      const focusKey = `tab-${key}`;
      const variant = selected ? "brand" : "neutral";
      const appearance = selected ? "filled" : "outlined";
      const icon = selected ? "mdi:check" : "mdi:thermometer";
      return `<ha-button type="button" role="tab" id="tab-${escapeHtml(key)}" data-action="view-${escapeHtml(key)}" data-focus-key="${escapeHtml(focusKey)}" aria-selected="${selected ? "true" : "false"}" aria-controls="view-panel" tabindex="${selected ? "0" : "-1"}" variant="${escapeHtml(variant)}" appearance="${escapeHtml(appearance)}" size="l">
        <ha-icon icon="${escapeHtml(icon)}"></ha-icon>
        <span class="btn-label">${escapeHtml(t[labelKey])}</span>
      </ha-button>`;
    };
    return `<div class="tabs" role="tablist" aria-label="${escapeHtml(t["parent.aria.views"])}">
      ${tabButton("mix", "parent.tab.mix", isMix)}
      ${tabButton("thermostat", "parent.tab.thermostat", !isMix)}
    </div>`;
  }

  _renderBootState(t, view) {
    if (view.loading) {
      return `<div class="boot" aria-busy="true">
        <div class="skeleton skeleton-hero" aria-hidden="true"></div>
        <div class="skeleton skeleton-line" aria-hidden="true"></div>
        <div class="skeleton skeleton-line" aria-hidden="true"></div>
        <p class="boot-step" role="status" aria-live="polite">${escapeHtml(t[view.bootStepKey])}</p>
      </div>`;
    }
    if (view.bootFailed) {
      return `<div class="boot boot-error" role="alert">
        <ha-alert alert-type="error">
          <div class="incident-title"><ha-icon icon="mdi:alert"></ha-icon><span>${escapeHtml(t["parent.boot.error_title"])}</span></div>
          <p class="incident-help">${escapeHtml(t["parent.boot.error_text"])}</p>
          <p class="incident-help">${escapeHtml(t["parent.boot.error_hint"])}</p>
        </ha-alert>
        <ha-button type="button" variant="brand" appearance="accent" size="l" data-action="retry" data-focus-key="boot-retry" aria-label="${escapeHtml(t["parent.action.retry"])}">
          <ha-icon icon="${escapeHtml(PARENT_ACTION_ICONS.retry)}"></ha-icon>
          <span class="btn-label">${escapeHtml(t["parent.action.retry"])}</span>
        </ha-button>
      </div>`;
    }
    return "";
  }

  _renderIncident(t, view) {
    if (!view.incident) return "";
    const icon = view.alertType === "error" ? "mdi:shield-alert" : "mdi:alert";
    const helpHtml = view.incidentHelp
      ? `<p class="incident-help">${escapeHtml(view.incidentHelp)}</p>`
      : "";
    const contactHtml = view.incidentContact
      ? `<p class="incident-contact"><ha-icon icon="mdi:phone"></ha-icon><span>${escapeHtml(view.incidentContact)}</span></p>`
      : "";
    return `<div class="incident" role="status" aria-live="polite">
      <ha-alert alert-type="${escapeHtml(view.alertType)}">
        <div class="incident-title"><ha-icon icon="${escapeHtml(icon)}"></ha-icon><span>${escapeHtml(view.incidentTitle)}</span></div>
        ${helpHtml}
        ${contactHtml}
      </ha-alert>
    </div>`;
  }

  _renderHero(t, view) {
    if (view.incident) {
      return `<div class="hero hero-incident">
        <div class="label"><ha-icon icon="mdi:thermometer"></ha-icon><span>${escapeHtml(t["parent.label.target"])}</span></div>
        <div class="hero-value">${escapeHtml(view.targetText)}</div>
        <div class="room-line">${escapeHtml(view.roomText)}</div>
      </div>`;
    }
    const stopped = view.stopped === true;
    const showStepper = Boolean(
      view.actionsEnabled &&
      view.valuesFresh &&
      !view.incident &&
      !stopped &&
      view.targetNumeric !== null &&
      view.heatingValue !== "manual"
    );
    let stepperLeft = "";
    let stepperRight = "";
    if (showStepper) {
      const coolerDisabled = view.targetBase <= 17;
      const warmerDisabled = view.targetBase >= 23;
      const disabledPart = coolerDisabled ? `${disabled} ${ariaDisabled}` : "";
      const warmerDisabledPart = warmerDisabled ? `${disabled} ${ariaDisabled}` : "";
      stepperLeft = `<ha-button type="button" variant="neutral" appearance="filled" size="l" data-action="cooler" data-focus-key="cooler" aria-label="${escapeHtml(t["parent.aria.cooler"])}" ${disabledPart}>
        <span class="stepper-glyph" aria-hidden="true">−</span>
      </ha-button>`;
      stepperRight = `<ha-button type="button" variant="neutral" appearance="filled" size="l" data-action="warmer" data-focus-key="warmer" aria-label="${escapeHtml(t["parent.aria.warmer"])}" ${warmerDisabledPart}>
        <span class="stepper-glyph" aria-hidden="true">+</span>
      </ha-button>`;
    }
    const targetText = escapeHtml(view.targetText);
    let dialAria = view.dialAria || t["parent.aria.dial_stopped"];
    if (!stopped && view.targetNumeric !== null) {
      dialAria = t["parent.aria.dial"].replace(
        "{value}",
        this._formatTempValue(view.targetNumeric, view.lang)
      );
    } else if (!stopped && view.targetAria) {
      dialAria = view.targetAria;
    }
    const tickAngles = [225, 270, 315, 360, 405, 450, 495];
    const ticksHtml = tickAngles
      .map(
        (angle) =>
          `<span class="dial-tick" aria-hidden="true" style="--tick-angle:${escapeHtml(String(angle))}deg"></span>`
      )
      .join("");
    let fillAngle = 0;
    if (!stopped && view.targetNumeric !== null) {
      const clamped = clampTemperature(view.targetNumeric);
      const numeric = clamped === null ? 17 : clamped;
      fillAngle = ((numeric - 17) / 6) * 270;
    }
    let roomMark = "";
    if (
      !stopped &&
      view.roomFresh &&
      view.roomNumeric !== null &&
      view.roomNumeric >= 17 &&
      view.roomNumeric <= 23
    ) {
      const angle = 225 + ((view.roomNumeric - 17) / 6) * 270;
      roomMark = `<span class="dial-room" aria-hidden="true" style="--tick-angle:${escapeHtml(angle.toFixed(1))}deg"></span>`;
    }
    const centerHtml = stopped
      ? `<ha-icon class="dial-power" icon="mdi:power" aria-hidden="true"></ha-icon>`
      : `<span class="hero-value" aria-hidden="true">${targetText}</span>`;
    const dialClass =
      "dial" +
      (view.boostActive ? " is-boost" : "") +
      (stopped ? " is-stopped" : "");
    let boundText = "";
    if (!stopped && view.targetNumeric !== null) {
      if (view.targetBase >= 23) boundText = t["parent.hero.bound_max"];
      else if (view.targetBase <= 17) boundText = t["parent.hero.bound_min"];
    }
    const boundHtml = boundText
      ? `<p class="hero-bound">${escapeHtml(boundText)}</p>`
      : "";
    const roomHtml = view.roomMissing
      ? `<div class="room-line">${escapeHtml(view.roomText)}</div>`
      : `<div class="room-line"><ha-icon icon="mdi:home"></ha-icon><span>${escapeHtml(t["parent.label.room"])} ${escapeHtml(view.roomText)}</span></div>`;
    const stateHtml =
      !view.incident && view.stateText
        ? `<div class="state" role="status" aria-live="polite">${escapeHtml(view.stateText)}</div>`
        : "";
    const boostSubHtml = view.boostSub
      ? `<div class="hero-sub">${escapeHtml(view.boostSub)}</div>`
      : "";
    return `<div class="hero${view.boostActive ? " is-boost" : ""}${stopped ? " is-stopped" : ""}">
      <div class="label"><ha-icon icon="mdi:thermometer"></ha-icon><span>${escapeHtml(t["parent.label.target"])}</span></div>
      <div class="stepper-row${showStepper ? " has-stepper" : ""}">
        ${stepperLeft}
        <div class="${dialClass}" style="--dial-angle:${escapeHtml(fillAngle.toFixed(1))}deg" role="img" aria-label="${escapeHtml(dialAria)}">
          ${ticksHtml}
          ${roomMark}
          <span class="dial-bound dial-bound-min" aria-hidden="true">17°</span>
          <span class="dial-bound dial-bound-max" aria-hidden="true">23°</span>
          <span class="dial-center">${centerHtml}</span>
        </div>
        ${stepperRight}
      </div>
      ${boundHtml}
      ${roomHtml}
      ${stateHtml}
      ${boostSubHtml}
    </div>`;
  }

  _renderMode(t, view) {
    if (!view.actionsEnabled) return "";
    if (!view.otherActionsEnabled) return "";
    const confortActive = view.profile === "confort";
    const ecoActive = view.profile === "eco";
    const confortVariant = confortActive ? "brand" : "neutral";
    const confortAppearance = confortActive ? "filled" : "outlined";
    const ecoVariant = ecoActive ? "brand" : "neutral";
    const ecoAppearance = ecoActive ? "filled" : "outlined";
    const confortIcon = confortActive ? "mdi:check" : PARENT_ACTION_ICONS.confort;
    const ecoIcon = ecoActive ? "mdi:check" : PARENT_ACTION_ICONS.eco;
    return `<div class="mode-group" role="group" aria-label="${escapeHtml(t["parent.aria.mode"])}">
      <ha-button type="button" variant="${escapeHtml(confortVariant)}" appearance="${escapeHtml(confortAppearance)}" size="l" data-action="confort" data-focus-key="mode-confort" aria-pressed="${confortActive ? "true" : "false"}" aria-label="${escapeHtml(t["parent.action.confort"])}">
        <ha-icon icon="${escapeHtml(confortIcon)}"></ha-icon>
        <span class="btn-label">${escapeHtml(t["parent.action.confort"])}</span>
      </ha-button>
      <ha-button type="button" variant="${escapeHtml(ecoVariant)}" appearance="${escapeHtml(ecoAppearance)}" size="l" data-action="eco" data-focus-key="mode-eco" aria-pressed="${ecoActive ? "true" : "false"}" aria-label="${escapeHtml(t["parent.action.eco"])}">
        <ha-icon icon="${escapeHtml(ecoIcon)}"></ha-icon>
        <span class="btn-label">${escapeHtml(t["parent.action.eco"])}</span>
      </ha-button>
    </div>`;
  }

  _renderActions(t, view) {
    if (!view.actionsEnabled) return "";
    if (view.incident) {
      if (!view.stopEnabled) return "";
      return `<div class="actions">${this._actionButton(t, "stop", "parent.action.stop", "danger", "outlined")}</div>`;
    }
    const otherActionsEnabled = view.otherActionsEnabled;
    const contractExtensionsEnabled = view.contractExtensionsEnabled;
    if (!otherActionsEnabled) {
      if (view.stopEnabled && !view.valuesFresh) {
        return `<div class="actions">${this._actionButton(t, "stop", "parent.action.stop", "danger", "outlined")}</div>`;
      }
      return "";
    }
    const stopEnabled = view.stopEnabled;
    const parts = [];
    if (view.heatingValue === "stopped") {
      parts.push(
        this._actionButton(t, "resume", "parent.action.resume", "brand", "accent")
      );
      parts.push(
        this._actionButton(t, "boost", "parent.action.boost", "neutral", "outlined")
      );
      return `<div class="actions">${parts.join("")}</div>`;
    }
    if (
      view.heatingValue === "off" ||
      view.heatingValue === "disabled" ||
      view.heatingValue === "suspended"
    ) {
      parts.push(
        this._actionButton(t, "turn_on", "parent.action.turn_on", "brand", "accent")
      );
      parts.push(
        this._actionButton(t, "boost", "parent.action.boost", "neutral", "outlined")
      );
      return `<div class="actions">${parts.join("")}</div>`;
    }
    if (view.heatingValue === "manual") {
      if (contractExtensionsEnabled === true) {
        parts.push(
          this._actionButton(t, "return_program", "parent.action.return_program", "brand", "accent")
        );
        if (stopEnabled) {
          parts.push(
            this._actionButton(t, "stop", "parent.action.stop", "danger", "outlined")
          );
        }
      } else if (stopEnabled) {
        parts.push(
          this._actionButton(t, "stop", "parent.action.stop", "danger", "outlined")
        );
      }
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

  _renderProgramme(t, view, compact) {
    if (!view.schedule) {
      return `<ha-card class="program-card">
        <div class="card-content">
          <h2 class="section-title">${escapeHtml(t["parent.program.title"])}</h2>
          <p class="program-empty">${escapeHtml(t["parent.program.unavailable"])}</p>
        </div>
      </ha-card>`;
    }
    const schedule = view.schedule;
    const unit = t["parent.unit.celsius"];
    const dayTemp = escapeHtml(
      unit.replace("{value}", this._formatTempValue(schedule.day.temp, view.lang))
    );
    const nightTemp = escapeHtml(
      unit.replace("{value}", this._formatTempValue(schedule.night.temp, view.lang))
    );
    const dayRange = `${schedule.day.start}–${schedule.day.end}`;
    const nightRange = `${schedule.night.start}–${schedule.night.end}`;
    const dayLegend = escapeHtml(
      t["parent.program.legend_day"]
        .replace("{temp}", dayTemp)
        .replace("{range}", dayRange)
    );
    const nightLegend = escapeHtml(
      t["parent.program.legend_night"]
        .replace("{temp}", nightTemp)
        .replace("{range}", nightRange)
    );
    let fallbackHtml = "";
    if (schedule.fallbackTemp !== null) {
      const fallbackTemp = escapeHtml(
        unit.replace(
          "{value}",
          this._formatTempValue(schedule.fallbackTemp, view.lang)
        )
      );
      let fallbackLine = t["parent.program.legend_fallback"].replace(
        "{temp}",
        fallbackTemp
      );
      if (schedule.outside === "eco") {
        fallbackLine += ` · ${t["parent.program.outside_eco"]}`;
      }
      fallbackHtml = `<li class="legend-item"><span class="legend-swatch legend-swatch-fallback" aria-hidden="true"></span>${escapeHtml(fallbackLine)}</li>`;
    }
    let bodyHtml = "";
    if (compact) {
      bodyHtml = `<div class="program-summary">
        <p class="program-line">${dayLegend}</p>
        <p class="program-line">${nightLegend}</p>
        ${fallbackHtml ? `<ul class="legend">${fallbackHtml}</ul>` : ""}
      </div>`;
    } else {
      const segments = this._scheduleSegments(schedule);
      const barHtml = segments
        .map((segment) => {
          const label = segment.label
            ? `<span class="bar-label">${escapeHtml(
                segment.type === "day"
                  ? t["parent.program.day"]
                  : t["parent.program.night"]
              )}</span>`
            : "";
          return `<span class="bar-seg bar-seg-${escapeHtml(segment.type)}" style="flex:${escapeHtml(String(segment.minutes))} 1 0">${label}</span>`;
        })
        .join("");
      const aria = t["parent.program.aria"]
        .replace("{dayTemp}", dayTemp)
        .replace("{dayStart}", schedule.day.start)
        .replace("{dayEnd}", schedule.day.end)
        .replace("{nightTemp}", nightTemp)
        .replace("{nightEnd}", schedule.night.end)
        .replace("{nightStart}", schedule.night.start);
      bodyHtml = `<div class="program-bar" role="img" aria-label="${escapeHtml(aria)}">${barHtml}</div>
        <ul class="legend">
          <li class="legend-item"><span class="legend-swatch legend-swatch-day" aria-hidden="true"></span>${dayLegend}</li>
          <li class="legend-item"><span class="legend-swatch legend-swatch-night" aria-hidden="true"></span>${nightLegend}</li>
          ${fallbackHtml}
        </ul>`;
    }
    return `<ha-card class="program-card">
      <div class="card-content">
        <h2 class="section-title">${escapeHtml(t["parent.program.title"])}</h2>
        ${bodyHtml}
      </div>
    </ha-card>`;
  }

  _renderOptions(t, view) {
    const expanded = Boolean(this._expanded && this._expanded.options);
    let manualHtml = "";
    if (
      view.contractExtensionsEnabled === true &&
      view.actionsEnabled &&
      !view.incident
    ) {
      manualHtml = `<ha-button type="button" variant="neutral" appearance="outlined" size="l" data-action="manual_open" data-focus-key="manual-open" aria-label="${escapeHtml(t["parent.action.manual"])}">
        <ha-icon icon="${escapeHtml(PARENT_ACTION_ICONS.manual)}"></ha-icon>
        <span class="btn-label">${escapeHtml(t["parent.details.manual"])}</span>
      </ha-button>`;
    }
    const comfort = Boolean(this._comfort);
    const comfortVariant = comfort ? "brand" : "neutral";
    const comfortAppearance = comfort ? "filled" : "outlined";
    const comfortIcon = comfort ? "mdi:check" : PARENT_ACTION_ICONS.comfort;
    const comfortHtml = `<ha-button type="button" variant="${escapeHtml(comfortVariant)}" appearance="${escapeHtml(comfortAppearance)}" size="l" data-action="comfort" data-focus-key="comfort" aria-pressed="${comfort ? "true" : "false"}" aria-label="${escapeHtml(t["parent.comfort.title"])}">
      <ha-icon icon="${escapeHtml(comfortIcon)}"></ha-icon>
      <span class="btn-label">${escapeHtml(t["parent.comfort.title"])}</span>
      <span class="btn-state">${escapeHtml(comfort ? t["parent.comfort.on"] : t["parent.comfort.off"])}</span>
    </ha-button>
    <p class="option-help">${escapeHtml(t["parent.comfort.help"])}</p>`;
    const content = expanded
      ? `<div class="options-content">
          <p class="section-label">${escapeHtml(t["parent.details.temperatures"])}</p>
          <div class="native-card" data-native-card="parent-temperature"></div>
          ${manualHtml}
          ${comfortHtml}
        </div>`
      : "";
    return `<div class="details">
      <ha-expansion-panel data-panel-key="options" data-focus-key="panel-options" header="${escapeHtml(t["parent.options.title"])}" outlined${expanded ? " expanded" : ""}>
        ${content}
      </ha-expansion-panel>
    </div>`;
  }

  _renderDetails(t, view) {
    if (view.loading || view.bootFailed) return "";
    if (view.incident) return "";
    if (this._tab === "thermostat") {
      return this._renderProgramme(t, view, true) + this._renderOptions(t, view);
    }
    return this._renderProgramme(t, view, false);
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
        needsConfirm: Boolean(view.uncertain || view.stale),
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
      const base = view.targetNumeric !== null ? Number(view.targetNumeric) : null;
      if (base === null) return null;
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
        this._setStatus("parent.action.temperature_invalid");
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
    if (view.loading || view.bootFailed) return false;
    if (PARENT_CONTRACT_EXTENSION_ACTIONS.includes(actionKey)) return false;
    if (
      actionKey === "manual_open" ||
      actionKey === "manual_edit" ||
      actionKey === "manual_confirm"
    ) {
      return Boolean(
        view.otherActionsEnabled &&
        view.contractExtensionsEnabled === true &&
        !view.degradedSafety &&
        !view.incident
      );
    }
    if (actionKey === "stop") return view.stopEnabled === true;
    if (actionKey === "cooler") {
      return view.otherActionsEnabled === true && view.targetBase > 17;
    }
    if (actionKey === "warmer") {
      return view.otherActionsEnabled === true && view.targetBase < 23;
    }
    if (view.incident || view.degradedSafety) return false;
    return view.otherActionsEnabled === true;
  }

  async _onActionClick(actionKey) {
    if (actionKey === "view-mix" || actionKey === "view-thermostat") {
      const nextTab = actionKey === "view-thermostat" ? "thermostat" : "mix";
      if (this._tab === nextTab) return;
      this._tab = nextTab;
      this._setStatus(null);
      this.render();
      return;
    }
    if (actionKey === "retry") {
      this._bootFailed = false;
      this._loadingSince = Date.now();
      this._scheduleBootCheck();
      this.render();
      return;
    }
    if (actionKey === "comfort") {
      this._comfort = !this._comfort;
      this._setStatus(
        this._comfort ? "parent.status.comfort_on" : "parent.status.comfort_off"
      );
      this.render();
      return;
    }
    if (!this._actionsEnabled()) return;
    const view = this._computeView();
    if (view.loading || view.bootFailed) return;
    if (actionKey === "manual") {
      if (
        !view.otherActionsEnabled ||
        view.contractExtensionsEnabled !== true ||
        !view.actionsEnabled
      ) {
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
      this._setStatus(null);
      this.render();
      return;
    }
    if (actionKey === "manual_open" || actionKey === "manual_edit") {
      if (!this._canExecuteAction(actionKey, view)) {
        this.render();
        return;
      }
      this._manualOpen = true;
      this._pending = null;
      this._pendingRender = false;
      this._setStatus(null);
      this.render();
      return;
    }
    if (!this._canExecuteAction(actionKey, view)) {
      this.render();
      return;
    }
    const spec = this._specFor(actionKey, view);
    if (spec) spec.actionKey = actionKey;
    if (!spec) {
      if (!this._status) {
        this._setStatus("parent.action.temperature_invalid");
      }
      this.render();
      return;
    }
    if (spec.needsConfirm) {
      this._pending = spec;
      this._manualOpen = false;
      this._pendingRender = false;
      this._setStatus(null);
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
      this._setStatus("parent.status.not_confirmed");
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
    this._setStatus("parent.status.sending");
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
        this._setStatus("parent.status.stop_confirmed");
      } else {
        this._setStatus("parent.status.sent");
      }
    } catch (err) {
      const message = String(
        (err && (err.message || err.error || err)) || ""
      ).toLowerCase();
      const isTimeout = message.includes("timeout") || message.includes("timed out");
      const isRefused =
        message.includes("refused") ||
        message.includes("rejected") ||
        message.includes("confirm_required") ||
        message.includes("observe") ||
        message.includes("locked");
      if (
        spec.service === "stop" &&
        (message.includes("uncertain") || isTimeout)
      ) {
        this._setStatus("parent.status.stop_unconfirmed");
      } else if (isTimeout) {
        this._setStatus("parent.status.timeout");
      } else if (isRefused) {
        this._setStatus("parent.status.refused");
      } else {
        this._setStatus("parent.status.not_confirmed");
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
    if (!this._expanded || !this._expanded.options) return;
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

  _onTabKeydown(event) {
    if (!event || !event.key) return;
    const keys = ["ArrowRight", "ArrowLeft", "Home", "End"];
    if (!keys.includes(event.key)) return;
    let next = this._tab === "thermostat" ? "thermostat" : "mix";
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      next = next === "mix" ? "thermostat" : "mix";
    } else if (event.key === "Home") {
      next = "mix";
    } else if (event.key === "End") {
      next = "thermostat";
    }
    if (typeof event.preventDefault === "function") event.preventDefault();
    if (next !== this._tab) {
      this._tab = next;
      this._setStatus(null);
      this.render();
    }
    const focusTarget =
      this.shadowRoot &&
      this.shadowRoot.querySelector('[data-action="view-' + next + '"]');
    if (focusTarget && typeof focusTarget.focus === "function") {
      focusTarget.focus();
    }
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
    this.classList.toggle("comfort", Boolean(this._comfort));
    const focusKey = this._captureFocus();
    const view = this._computeView();
    const t = view.t;
    const bootMode = Boolean(view.loading || view.bootFailed);
    const activeTab = this._tab === "thermostat" ? "thermostat" : "mix";
    const readOnlyHtml = view.actionsEnabled
      ? ""
      : `<span class="readonly"><ha-icon icon="mdi:eye-off-outline"></ha-icon><span>${escapeHtml(t["parent.read_only_short"])}</span></span>`;
    const noteHtml = bootMode ? "" : this._renderTabs(t);
    const alertsHtml = bootMode ? this._renderBootState(t, view) : "";
    const incidentHtml = bootMode ? "" : this._renderIncident(t, view);
    const heroHtml = bootMode ? "" : this._renderHero(t, view);
    const modeHtml = bootMode ? "" : this._renderMode(t, view);
    const actionsHtml = bootMode ? "" : this._renderActions(t, view);
    const detailsHtml = bootMode ? "" : this._renderDetails(t, view);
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
        * {
          box-sizing: border-box;
        }
        :focus-visible {
          outline: 3px solid var(--ha-color-primary, var(--primary-color, currentColor));
          outline-offset: 2px;
        }
        ha-card {
          --ha-card-border-radius: var(--ha-border-radius-l, 20px);
          border-radius: var(--ha-card-border-radius, var(--ha-border-radius-l, 20px));
        }
        .wrap {
          width: 100%;
          max-width: 680px;
          margin: 0 auto;
          padding: var(--ha-space-4, 16px);
          display: grid;
          grid-template-columns: 1fr;
          gap: var(--ha-space-4, 16px);
          box-sizing: border-box;
        }
        .top {
          display: grid;
          grid-template-columns: 1fr;
          gap: var(--ha-space-3, 12px);
        }
        .top-row {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: var(--ha-space-3, 12px);
          min-width: 0;
        }
        h1 {
          margin: 0;
          font-size: var(--ha-font-size-2xl, 24px);
          font-weight: var(--ha-font-weight-medium, 500);
          line-height: var(--ha-line-height-tight, 1.2);
        }
        .readonly {
          display: inline-flex;
          align-items: center;
          gap: var(--ha-space-1, 4px);
          font-size: var(--ha-font-size-xl, 20px);
          color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor));
        }
        .tabs {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: var(--ha-space-2, 8px);
        }
        .view-panel {
          display: grid;
          grid-template-columns: 1fr;
          gap: var(--ha-space-4, 16px);
          min-width: 0;
        }
        .card-content {
          display: grid;
          grid-template-columns: 1fr;
          gap: var(--ha-space-4, 16px);
          padding: var(--ha-space-4, 16px);
          min-width: 0;
        }
        .hero, .dialog-body, .details, .options-content, .boot, .program-card, .legend, .program-summary {
          display: grid;
          grid-template-columns: 1fr;
          gap: var(--ha-space-3, 12px);
          min-width: 0;
        }
        .hero {
          padding: var(--ha-space-4, 16px);
          border: 1px solid var(--ha-color-border-secondary, var(--divider-color, currentColor));
          border-radius: var(--ha-border-radius-l, 20px);
        }
        .label, .room-line, .incident-title, .incident-contact {
          display: flex;
          align-items: center;
          gap: var(--ha-space-2, 8px);
          font-size: var(--ha-font-size-xl, 20px);
          color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor));
          min-width: 0;
        }
        .hero-value {
          font-size: calc(var(--ha-font-size-5xl, 40px) * 1.5);
          line-height: 1;
          font-weight: var(--ha-font-weight-bold, 700);
          font-variant-numeric: tabular-nums;
          text-align: center;
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
        }
        .stepper-row {
          display: grid;
          grid-template-columns: 1fr;
          justify-items: center;
          align-items: center;
          gap: var(--ha-space-3, 12px);
          min-width: 0;
        }
        .stepper-row.has-stepper {
          grid-template-columns: 1fr auto 1fr;
        }
        .stepper-row ha-button {
          min-height: var(--ha-button-min-height, 64px);
          min-width: 64px;
        }
        .stepper-glyph {
          font-size: var(--ha-font-size-3xl, 28px);
          font-weight: var(--ha-font-weight-bold, 700);
        }
        .dial {
          --dial-size: 200px;
          --dial-ring: 12px;
          position: relative;
          width: var(--dial-size);
          height: var(--dial-size);
          max-width: 100%;
          border-radius: 50%;
          display: grid;
          place-items: center;
          background: conic-gradient(
            from 225deg,
            var(--ha-color-primary, var(--primary-color, currentColor)) 0deg var(--dial-angle, 0deg),
            var(--ha-color-border-secondary, var(--divider-color, currentColor)) var(--dial-angle, 0deg) 270deg,
            transparent 270deg 360deg
          );
        }
        .dial::before {
          content: "";
          position: absolute;
          inset: var(--dial-ring);
          border-radius: 50%;
          background: var(--ha-card-background, var(--card-background-color, transparent));
        }
        .dial.is-stopped {
          background: conic-gradient(
            from 225deg,
            var(--ha-color-border-secondary, var(--divider-color, currentColor)) 0deg 270deg,
            transparent 270deg 360deg
          );
        }
        .hero.is-boost .dial {
          --dial-ring: 7px;
        }
        .dial-tick, .dial-room {
          position: absolute;
          left: 50%;
          top: 50%;
          transform-origin: center;
          pointer-events: none;
        }
        .dial-tick {
          width: 2px;
          height: 8px;
          margin-left: -1px;
          margin-top: -4px;
          background: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor));
          transform: rotate(var(--tick-angle, 0deg)) translateY(calc(var(--dial-size) * -0.5 + 8px));
        }
        .dial-room {
          width: 10px;
          height: 10px;
          margin-left: -5px;
          margin-top: -5px;
          border-radius: 50%;
          background: var(--ha-color-info, var(--accent-color, currentColor));
          transform: rotate(var(--tick-angle, 0deg)) translateY(calc(var(--dial-size) * -0.5 + 6px));
        }
        .dial-bound {
          position: absolute;
          bottom: 4%;
          font-size: var(--ha-font-size-xl, 20px);
          font-weight: var(--ha-font-weight-medium, 500);
          color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor));
          font-variant-numeric: tabular-nums;
        }
        .dial-bound-min {
          left: 8%;
        }
        .dial-bound-max {
          right: 8%;
        }
        .dial-center {
          position: relative;
          z-index: 1;
          display: grid;
          place-items: center;
        }
        .dial-power {
          width: 48px;
          height: 48px;
          color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor));
        }
        .hero-bound, .hero-sub, .program-line, .program-empty, .option-help, .section-label, .section-title, .boot-step {
          margin: 0;
          font-size: var(--ha-font-size-xl, 20px);
          color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor));
          font-variant-numeric: tabular-nums;
        }
        .section-title {
          font-size: var(--ha-font-size-2xl, 24px);
          font-weight: var(--ha-font-weight-medium, 500);
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
        }
        .hero-bound {
          text-align: center;
          color: var(--ha-color-warning, var(--warning-color, currentColor));
        }
        .room-line {
          justify-content: center;
        }
        .state {
          font-size: var(--ha-font-size-2xl, 24px);
          font-weight: var(--ha-font-weight-medium, 500);
          line-height: var(--ha-line-height-tight, 1.25);
          text-align: center;
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
        }
        .hero-sub {
          text-align: center;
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
        .btn-state {
          margin-left: var(--ha-space-2, 8px);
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
        .boot {
          padding: var(--ha-space-4, 16px);
        }
        .skeleton {
          width: 100%;
          border-radius: var(--ha-border-radius-m, 12px);
          background: var(--ha-color-surface-container, var(--ha-card-background, var(--card-background-color, transparent)));
        }
        .skeleton-hero {
          height: 200px;
        }
        .skeleton-line {
          height: 56px;
        }
        .program-bar {
          display: flex;
          width: 100%;
          height: 40px;
          border-radius: var(--ha-border-radius-full, 999px);
          overflow: hidden;
          border: 1px solid var(--ha-color-border-secondary, var(--divider-color, currentColor));
        }
        .bar-seg {
          min-width: 0;
          display: flex;
          align-items: center;
          justify-content: center;
          overflow: hidden;
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
        }
        .bar-seg-day {
          background: var(--ha-color-primary-container, var(--ha-color-surface-container, transparent));
        }
        .bar-seg-night {
          background: var(--ha-color-secondary-container, var(--ha-color-surface-container-high, transparent));
        }
        .bar-label {
          font-size: var(--ha-font-size-xl, 20px);
          font-weight: var(--ha-font-weight-medium, 500);
          white-space: nowrap;
        }
        .legend {
          margin: 0;
          padding: 0;
          list-style: none;
        }
        .legend-item {
          display: flex;
          align-items: center;
          gap: var(--ha-space-2, 8px);
          font-size: var(--ha-font-size-xl, 20px);
          font-variant-numeric: tabular-nums;
        }
        .legend-swatch {
          width: 24px;
          height: 16px;
          flex-shrink: 0;
          border-radius: var(--ha-border-radius-xs, 8px);
        }
        .legend-swatch-day {
          background: var(--ha-color-primary, var(--primary-color, currentColor));
        }
        .legend-swatch-night {
          background: var(--ha-color-info, var(--accent-color, currentColor));
        }
        .legend-swatch-fallback {
          background: var(--ha-color-surface-container-high, transparent);
          border: 1px solid var(--ha-color-border-secondary, var(--divider-color, currentColor));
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
        :host(.comfort) .hero-value {
          font-size: calc(var(--ha-font-size-5xl, 40px) * 1.8);
        }
        :host(.comfort) .dial {
          --dial-size: 232px;
        }
        :host(.comfort) .state {
          font-size: var(--ha-font-size-3xl, 28px);
        }
        :host(.comfort) .label,
        :host(.comfort) .room-line,
        :host(.comfort) .hero-sub,
        :host(.comfort) .legend-item,
        :host(.comfort) .program-line {
          font-size: var(--ha-font-size-2xl, 24px);
        }
        :host(.comfort) ha-button {
          min-height: var(--ha-button-min-height, 72px);
          --ha-button-height: var(--ha-button-min-height, 72px);
          font-size: var(--ha-font-size-3xl, 28px);
        }
        :host(.comfort) .hero {
          border: 2px solid var(--ha-color-text-primary, var(--primary-text-color, currentColor));
        }
        @media (max-width: 420px) {
          .dial {
            --dial-size: 168px;
          }
          .stepper-row.has-stepper {
            grid-template-columns: auto 1fr auto;
          }
        }
        @media (max-width: 360px) {
          .wrap {
            padding: var(--ha-space-3, 12px);
          }
          .dial {
            --dial-size: 140px;
          }
          .stepper-row ha-button {
            min-width: 56px;
          }
        }
        @media (prefers-reduced-motion: reduce) {
          *, *::before, *::after {
            transition: none !important;
            animation: none !important;
            scroll-behavior: auto !important;
          }
        }
      </style>
      <div class="wrap" role="main" aria-label="${escapeHtml(t["parent.title"])}">
        <header class="top">
          <div class="top-row">
            <h1>${escapeHtml(t["parent.title"])}</h1>
            ${readOnlyHtml}
          </div>
          ${noteHtml}
        </header>
        ${alertsHtml}
        ${incidentHtml}
        <div class="view-panel" role="tabpanel" id="view-panel" aria-labelledby="tab-${escapeHtml(activeTab)}">
          ${heroHtml}
          ${modeHtml}
          ${actionsHtml}
          <div class="status-slot">${this._renderStatus(t)}</div>
          ${detailsHtml}
        </div>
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
    const tablist = this.shadowRoot.querySelector('[role="tablist"]');
    if (tablist) {
      tablist.onkeydown = (event) => this._onTabKeydown(event);
    }
    this._configureSelector(t, view);
    if (
      !bootMode &&
      !view.incident &&
      this._tab === "thermostat" &&
      this._expanded &&
      this._expanded.options
    ) {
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
