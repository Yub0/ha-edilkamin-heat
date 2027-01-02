"""Pure parent UI strings for the Edilkamin Heat v5 parent panel.

No Home Assistant import; Python 3.9 compatible. ``PARENT_FR`` and
``PARENT_EN`` carry strict FR/EN key parity. The parent panel embeds an exact
JSON copy of both tables (``parent.*`` keys only).
"""
from __future__ import annotations

from typing import Dict

#: French parent-visible strings (v5).
PARENT_FR: Dict[str, str] = {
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
    "parent.boot.error_hint": (
        "Vérifiez que le pont est allumé, puis réessayez."
    ),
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
    "parent.boost.remaining": (
        "Fin dans {remaining} · au lieu de {temp}°"
    ),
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
    "parent.incident.incident_help": (
        "Rallumez-le avec la télécommande."
    ),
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
    "parent.action.temperature_invalid": (
        "Choisissez entre 17 et 23 °C."
    ),
    "parent.status.stop_requested": "Arrêt en cours…",
    "parent.status.stop_confirmed": "Chauffage arrêté.",
    "parent.status.stop_unconfirmed": "Arrêt non confirmé.",
    "parent.status.sending": "Envoi…",
    "parent.status.sent": "Demande envoyée.",
    "parent.status.not_confirmed": (
        "Non confirmé. Le chauffage garde son réglage."
    ),
    "parent.status.refused": (
        "Refusé. Le chauffage garde son réglage."
    ),
    "parent.status.timeout": (
        "Délai dépassé. Le chauffage garde son réglage."
    ),
    "parent.status.comfort_on": "Grand confort activé.",
    "parent.status.comfort_off": "Grand confort désactivé.",
    "parent.confirm.stop_title": "Arrêter le chauffage ?",
    "parent.confirm.stop_consequence": (
        "Le chauffage s'arrête et reste arrêté jusqu'à ce que vous le "
        "relanciez."
    ),
    "parent.confirm.boost_title": "Plus chaud pendant 2 h ?",
    "parent.confirm.boost_consequence": (
        "Le chauffage reste plus chaud pendant 2 h."
    ),
    "parent.confirm.resume_title": "Reprendre le programme ?",
    "parent.confirm.resume_consequence": (
        "Le chauffage suit à nouveau le programme."
    ),
    "parent.confirm.turn_on_title": "Allumer le chauffage ?",
    "parent.confirm.turn_on_consequence": (
        "Le chauffage suit le programme."
    ),
    "parent.confirm.manual_consequence": (
        "Le chauffage chauffe à {value} °C sans suivre le programme."
    ),
    "parent.confirm.return_program_title": (
        "Revenir au programme ?"
    ),
    "parent.confirm.return_program_consequence": (
        "Le chauffage suit à nouveau le programme."
    ),
    "parent.manual.title": "Chauffage en continu",
    "parent.manual.temperature": "Température",
    "parent.manual.help_dialog": (
        "Le chauffage chauffe sans suivre le programme."
    ),
    "parent.manual.action": "Chauffer à {value}°",
    "parent.manual.confirm_title": (
        "Chauffer à {value}° en continu ?"
    ),
    "parent.manual.confirm_body": (
        "Le chauffage chauffe à {value} °C sans suivre le programme."
    ),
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
    "parent.program.aria": (
        "Programme sur 24 heures : Jour {dayTemp} de {dayStart} à "
        "{dayEnd} ; Nuit {nightTemp} de {nightEnd} à {nightStart}."
    ),
    "parent.aria.mode": "Mode",
    "parent.aria.warmer": "Monter de 1 °C",
    "parent.aria.cooler": "Baisser de 1 °C",
    "parent.aria.stop": "Arrêter le chauffage",
    "parent.aria.temperature": "{value} degrés",
    "parent.aria.dial": (
        "Température voulue {value} degrés, entre 17 et 23"
    ),
    "parent.aria.dial_stopped": "Chauffage arrêté",
    "parent.hero.bound_max": "Limite atteinte : 23 degrés.",
    "parent.hero.bound_min": "Limite atteinte : 17 degrés.",
    "parent.language": "fr",
}

#: Natural English parent-visible strings (strict key parity with FR).
PARENT_EN: Dict[str, str] = {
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
    "parent.boot.error_text": (
        "Heating is taking too long to respond."
    ),
    "parent.boot.error_hint": (
        "Check that the bridge is on, then try again."
    ),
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
    "parent.boost.remaining": (
        "Ends in {remaining} · instead of {temp}°"
    ),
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
    "parent.incident.incident_help": (
        "Turn it back on with the remote control."
    ),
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
    "parent.action.temperature_invalid": (
        "Choose between 17 and 23 °C."
    ),
    "parent.status.stop_requested": "Stopping…",
    "parent.status.stop_confirmed": "Heating stopped.",
    "parent.status.stop_unconfirmed": "Stop not confirmed.",
    "parent.status.sending": "Sending…",
    "parent.status.sent": "Request sent.",
    "parent.status.not_confirmed": (
        "Not confirmed. Heating keeps its setting."
    ),
    "parent.status.refused": "Refused. Heating keeps its setting.",
    "parent.status.timeout": "Timed out. Heating keeps its setting.",
    "parent.status.comfort_on": "Large comfort on.",
    "parent.status.comfort_off": "Large comfort off.",
    "parent.confirm.stop_title": "Stop heating?",
    "parent.confirm.stop_consequence": (
        "Heating stops and stays off until you turn it back on."
    ),
    "parent.confirm.boost_title": "Warmer for 2 h?",
    "parent.confirm.boost_consequence": (
        "Heating stays warmer for 2 h."
    ),
    "parent.confirm.resume_title": "Resume the schedule?",
    "parent.confirm.resume_consequence": (
        "Heating follows the schedule again."
    ),
    "parent.confirm.turn_on_title": "Turn heating on?",
    "parent.confirm.turn_on_consequence": (
        "Heating follows the schedule."
    ),
    "parent.confirm.manual_consequence": (
        "Heating runs at {value} °C without following the schedule."
    ),
    "parent.confirm.return_program_title": (
        "Return to the schedule?"
    ),
    "parent.confirm.return_program_consequence": (
        "Heating follows the schedule again."
    ),
    "parent.manual.title": "Continuous heating",
    "parent.manual.temperature": "Temperature",
    "parent.manual.help_dialog": (
        "Heating runs without following the schedule."
    ),
    "parent.manual.action": "Heat to {value}°",
    "parent.manual.confirm_title": (
        "Heat to {value}° continuously?"
    ),
    "parent.manual.confirm_body": (
        "Heating runs at {value} °C without following the schedule."
    ),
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
    "parent.program.aria": (
        "Schedule over 24 hours: Day {dayTemp} from {dayStart} to "
        "{dayEnd}; Night {nightTemp} from {nightEnd} to {nightStart}."
    ),
    "parent.aria.mode": "Mode",
    "parent.aria.warmer": "Raise by 1 °C",
    "parent.aria.cooler": "Lower by 1 °C",
    "parent.aria.stop": "Stop heating",
    "parent.aria.temperature": "{value} degrees",
    "parent.aria.dial": (
        "Wanted temperature {value} degrees, between 17 and 23"
    ),
    "parent.aria.dial_stopped": "Heating stopped",
    "parent.hero.bound_max": "Limit reached: 23 degrees.",
    "parent.hero.bound_min": "Limit reached: 17 degrees.",
    "parent.language": "en",
}

__all__ = ["PARENT_FR", "PARENT_EN"]
