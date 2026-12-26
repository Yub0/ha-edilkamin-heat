"""Pure UI strings for the Edilkamin Heat parent and admin panels (v0.5.1).

No Home Assistant import; Python 3.9 compatible. ``PANEL_STRINGS`` is the
source of truth for both languages with strict FR/EN key parity. The two
frontend web components embed a faithful copy of these parent/admin strings
(verified offline by ``tests/test_panels_static.py`` and ``panels.py``).

Parent strings are written as plain consequence language: technical jargon is
forbidden and checked by :func:`parent_text_violations` (must return ``[]``).
Incident-only words (remote control, contact, call) are allowed only under
``parent.incident.*``. Admin strings may use technical vocabulary in technical
details and error messages.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence

#: Canonical parent messages (v0.5.1 contract, zero jargon).
PARENT_MESSAGE_UNREACHABLE = (
    "Le chauffage ne répond pas. Vous pouvez utiliser la télécommande."
)
PARENT_MESSAGE_SECURITY = (
    "Le chauffage s'est arrêté. "
    "Vous pouvez le rallumer avec la télécommande."
)
PARENT_MESSAGE_STALE = "Les informations ne sont pas à jour."

#: Parent-visible jargon and forbidden phrases (checked case-insensitively).
FORBIDDEN_PARENT_WORDS: Sequence[str] = (
    "auto",
    "boost",
    "override",
    "latch",
    "failsafe",
    "mqtt",
    "hash",
    "incertain",
    "shadow",
    "firmware",
    "broker",
    "payload",
    "qos",
    "en cas de doute",
    "votre fils",
    "appelez le fils",
    "appelez votre fils",
    "le fils",
    "écran ne répond pas",
    "même demain matin",
    "ne redémarrera pas tout seul",
    "chrono",
    "planner",
    "gates",
    "retry",
    "publish",
    "auto_ignite",
    "u1",
    "schedule/state",
    "override/set",
    "lecture seule",
    "commandes disponibles",
    "aucune information particulière",
    "merci de patienter",
    "if in doubt",
    "call your son",
    "call the son",
    "your son",
    "screen does not respond",
    "same tomorrow morning",
    "read only",
    "controls available",
    "nothing particular",
    "please wait",
    "uncertain",
)

#: Parent-visible words allowed only inside ``parent.incident.*``.
INCIDENT_ONLY_PARENT_WORDS: Sequence[str] = (
    "télécommande",
    "appelez",
    "contact",
    "remote control",
    "call",
)

FR: Dict[str, str] = {
    # ---------------------------------------------------------------- parent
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
    "parent.incident.safety_help": (
        "Vous pouvez le rallumer avec la télécommande."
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
    "parent.action.temperature_invalid": "Choisissez entre 17 et 23 °C.",
    "parent.status.stop_requested": "Arrêt en cours…",
    "parent.status.stop_confirmed": "Chauffage arrêté.",
    "parent.status.stop_unconfirmed": "Arrêt non confirmé.",
    "parent.status.sending": "Envoi…",
    "parent.status.sent": "Demande envoyée.",
    "parent.status.not_confirmed": (
        "Non confirmé. Le chauffage garde son réglage."
    ),
    "parent.confirm.stop_title": "Arrêter le chauffage ?",
    "parent.confirm.stop_consequence": (
        "Le chauffage s'arrête et reste arrêté jusqu'à ce que vous le relanciez."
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
    "parent.confirm.turn_on_consequence": "Le chauffage suit le programme.",
    "parent.confirm.manual_consequence": (
        "Le chauffage chauffe à {value} °C sans suivre le programme."
    ),
    "parent.confirm.return_program_title": "Revenir au programme ?",
    "parent.confirm.return_program_consequence": (
        "Le chauffage suit à nouveau le programme."
    ),
    "parent.manual.title": "Chauffage en continu",
    "parent.manual.temperature": "Température",
    "parent.manual.help_dialog": (
        "Le chauffage chauffe sans suivre le programme."
    ),
    "parent.manual.action": "Chauffer à {value}°",
    "parent.manual.confirm_title": "Chauffer à {value}° en continu ?",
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
    "parent.aria.mode": "Mode",
    "parent.aria.warmer": "Monter de 1 °C",
    "parent.aria.cooler": "Baisser de 1 °C",
    "parent.aria.stop": "Arrêter le chauffage",
    "parent.aria.temperature": "{value} degrés",
    "parent.language": "fr",
    # ----------------------------------------------------------------- admin
    "admin.title": "Chauffage — Administration",
    "admin.readonly": "Lecture seule",
    "admin.tab.diagnostic": "Diagnostic",
    "admin.tab.planning": "Planning",
    "admin.tab.security": "Sécurité",
    "admin.diag.title": "Diagnostic",
    "admin.diag.bridge": "Pont",
    "admin.diag.bridge_online": "Pont en ligne",
    "admin.diag.stove_reachable": "Poêle joignable",
    "admin.diag.freshness": "Fraîcheur",
    "admin.diag.heartbeat_age_s": "Âge du signal (s)",
    "admin.diag.authority": "Autorité",
    "admin.diag.time_valid": "Heure valide",
    "admin.diag.planner_state": "État du programme",
    "admin.diag.last_result": "Dernier résultat",
    "admin.diag.active_alerts": "Alertes actives",
    "admin.diag.no_active_alerts": "Aucune alerte",
    "admin.diag.alerts_count": "Alertes : {count}",
    "admin.diag.alert_ack": "acquittée",
    "admin.diag.alert_open": "ouverte",
    "admin.diag.raw_states": "États bruts retenus",
    "admin.diag.raw_states_note": "Secrets masqués dans le fichier.",
    "admin.diag.journal": "Journal",
    "admin.diag.journal_secondary": "200 entrées max",
    "admin.diag.download": "Télécharger les diagnostics",
    "admin.diag.download_url": "/api/diagnostics/config_entry/{entry_id}",
    "admin.diag.yes": "Oui",
    "admin.diag.no": "Non",
    "admin.diag.unknown": "Inconnu",
    "admin.diag.none": "Aucun",
    "admin.diag.section_health": "Santé du système",
    "admin.diag.section_charts": "Graphiques",
    "admin.diag.section_charts_secondary": "24 h",
    "admin.diag.section_raw": "États bruts et journal",
    "admin.diag.section_raw_secondary": "200 entrées max",
    "admin.diag.section_technical": "Détails techniques",
    "admin.planning.title": "Planning",
    "admin.planning.status": "Statut du planning",
    "admin.planning.hash": "Hash du planning",
    "admin.planning.valid": "Planning valide",
    "admin.planning.accepted_at": "Accepté le",
    "admin.planning.next_action": "Prochaine action",
    "admin.planning.active_slot": "Créneau actif",
    "admin.planning.schedule_state": "État planning (schedule/state)",
    "admin.planning.readonly_note": (
        "Brouillon local modifiable. Aucune publication automatique."
    ),
    "admin.planning.no_edit": (
        "Publication désactivée — conditions d'écriture non réunies."
    ),
    "admin.planning.publish_disabled_note": (
        "Publication désactivée — conditions d'écriture non réunies."
    ),
    "admin.planning.publish_disabled_detail": (
        "Publication du planning désactivée : flag admin_planning, gates M4 "
        "et mode hors observation (autorité esp) requis."
    ),
    "admin.planning.rules_title": "Règles du planning",
    "admin.planning.section_technical": "Détails techniques",
    "admin.security.title": "Sécurité",
    "admin.security.title_active": "Sécurité",
    "admin.security.active_note": "Actif · 1 envoi par action confirmée",
    "admin.security.active_capabilities": "Capacités actives",
    "admin.security.publication_active": "1 envoi par action confirmée",
    "admin.security.authority": "Autorité retenue",
    "admin.security.authority_shadow": "Observation — aucune écriture",
    "admin.security.flags": "Capacités",
    "admin.security.observe": "Mode observation",
    "admin.security.auto_ignite": "Allumage automatique",
    "admin.security.auto_ignite_locked": "Verrouillé",
    "admin.security.auto_ignite_reason": "Indisponible en production",
    "admin.security.auto_ignite_reason_detail": (
        "Verrouillé : auto_ignite=true est interdit avant les gates M5."
    ),
    "admin.security.capabilities_summary": (
        "{active} active · {locked} verrouillées"
    ),
    "admin.security.auto_ignite_capability": (
        "Capacité annoncée par le firmware"
    ),
    "admin.security.auto_ignite_u1": "U1 résolu (firmware)",
    "admin.security.auto_ignite_kill_switch": "Coupure d'urgence",
    "admin.security.auto_ignite_kill_switch_active": (
        "Active — demandes futures bloquées ; firmware encore à confirmer"
    ),
    "admin.security.auto_ignite_kill_switch_confirmed_false": (
        "Active — demandes futures bloquées ; firmware confirmé faux"
    ),
    "admin.security.auto_ignite_current": "Firmware actuel (autorité)",
    "admin.security.auto_ignite_effective": (
        "Effectif / autorisé par l'intégration"
    ),
    "admin.security.auto_ignite_fresh": "Preuve fraîche",
    "admin.security.auto_ignite_diag": (
        "Diagnostic firmware (capacité/U1) frais"
    ),
    "admin.security.auto_ignite_state_on": "activé",
    "admin.security.auto_ignite_state_off": "désactivé",
    "admin.security.auto_ignite_state_stale": "non confirmé / périmé",
    "admin.security.auto_ignite_kill_switch_inactive": "Inactive",
    "admin.security.auto_ignite_no_retroactive": (
        "Aucun allumage immédiat ou rétroactif ; plafond 1/jour."
    ),
    "admin.security.auto_ignite_m5_note": (
        "Réservé aux tests hors ligne ; jamais actif en production."
    ),
    "admin.security.lock_auto_ignite": "Allumage automatique — verrouillé",
    "admin.security.maintenance": "Maintenance",
    "admin.security.maintenance_note": (
        "Mode local admin — n'affecte jamais Arrêter."
    ),
    "admin.security.safe": "Mode safe",
    "admin.security.locked_capabilities": "Capacités verrouillées",
    "admin.security.lock_parent_actions": (
        "Actions parent — verrouillé jusqu'à M3"
    ),
    "admin.security.lock_admin_planning": (
        "Édition planning admin — verrouillée jusqu'à M4"
    ),
    "admin.security.lock_safe_reset_admin": (
        "Safe / reset admin — verrouillé jusqu'à M3"
    ),
    "admin.security.parent_actions_active": "Actions parent — actives",
    "admin.security.admin_actions_active": "Safe / reset admin — actifs",
    "admin.security.admin_planning_active": (
        "Édition planning admin — active"
    ),
    "admin.security.auto_ignite_active": "Allumage automatique — effectif",
    "admin.security.alert_section": "Alertes",
    "admin.security.no_secret": "Secrets masqués dans le fichier.",
    "admin.security.publication": "Publication et journal",
    "admin.security.publication_none": "Aucune écriture",
    "admin.security.ack_note": "Acquittement local, sans envoi.",
    "admin.security.actions_title": "Actions admin",
    "admin.security.actions_locked": (
        "Actions indisponibles en lecture seule"
    ),
    "admin.security.actions_enabled": "Actions disponibles",
    "admin.security.gates_locked": "Actions admin verrouillées",
    "admin.security.gates_ready": "Actions admin disponibles",
    "admin.security.group_emergency": "Urgence",
    "admin.security.group_clock": "Horloge et maintenance",
    "admin.security.reason_conditions": "Conditions non réunies",
    "admin.action.safe_on": "Activer safe",
    "admin.action.safe_off": "Désactiver safe",
    "admin.action.reset_alarm": "Réinitialiser l'alarme",
    "admin.action.reset_cause": "Cause de la réinitialisation",
    "admin.action.reset_cause_required": "Indiquez une cause non vide.",
    "admin.action.authority_mode": "Mode d'autorité",
    "admin.action.authority_shadow": "Observation",
    "admin.action.authority_esp": "ESP",
    "admin.action.authority_apply": "Changer l'autorité",
    "admin.action.sync_time": "Synchroniser l'heure",
    "admin.action.maintenance_on": "Activer la maintenance",
    "admin.action.maintenance_off": "Désactiver la maintenance",
    "admin.action.reload_diagnostics": "Recharger les diagnostics",
    "admin.action.cancel": "Annuler",
    "admin.action.confirm_question": "{action} ?",
    "admin.action.auto_ignite_locked": (
        "Allumage automatique verrouillé"
    ),
    "admin.action.planning_locked": "Conditions non réunies",
    "admin.action.planning_publish": "Publier le planning",
    "admin.status.observation": "Observation",
    "admin.status.sending": "Demande envoyée…",
    "admin.status.confirmed": "Commande confirmée.",
    "admin.status.refused": "Commande refusée : {reason}",
    "admin.status.uncertain": "Commande non confirmée (état incertain).",
    "admin.status.stopped": "Chauffage arrêté.",
    "admin.chart.title": "Températures",
    "admin.chart.gauge_title": "Températures (jauges)",
    "admin.chart.target_title": "Température voulue",
    "admin.chart.room_title": "Température de la pièce",
    "admin.chart.history_title": "Températures sur 24 heures",
    "admin.chart.sparkline_title": "Évolution récente",
    "admin.chart.unavailable": (
        "Graphiques indisponibles : cartes ou entités Home Assistant non "
        "disponibles."
    ),
    "admin.chart.no_data": "Aucune température disponible pour ce pont.",
    "admin.dialog.title": "Confirmation",
    "admin.action.reset_cause_help": "Raison de la réinitialisation",
    "admin.action.authority_help": (
        "Observation : aucune écriture. ESP : commandes autorisées selon "
        "les conditions."
    ),
    "admin.action.sync_epoch": "Horodatage à synchroniser (epoch)",
    "admin.action.sync_epoch_help": "Horodatage Unix (secondes)",
    "admin.action.sync_epoch_invalid": (
        "Horodatage invalide (1600000000 à 4102444800)."
    ),
    "admin.confirm.safe_on_consequence": (
        "Le mode safe sera activé : seuls Arrêter et safe restent possibles."
    ),
    "admin.confirm.safe_off_consequence": "Le mode safe sera désactivé.",
    "admin.confirm.reset_alarm_consequence": (
        "La cause sera journalisée et l'alarme réinitialisée."
    ),
    "admin.confirm.authority_consequence": (
        "L'autorité change pour ce pont. L'allumage automatique reste "
        "désactivé."
    ),
    "admin.confirm.sync_time_consequence": (
        "L'heure du pont sera synchronisée sur l'horodatage fourni."
    ),
    "admin.confirm.maintenance_on_consequence": (
        "Maintenance activée. Arrêter reste toujours possible."
    ),
    "admin.confirm.maintenance_off_consequence": "Maintenance désactivée.",
    "admin.confirm.reload_diagnostics_consequence": (
        "Les diagnostics seront rechargés localement. Aucun envoi."
    ),
    # ------------------------------------------------------- planning M4
    "admin.planning.editor_title": "Éditeur de planning (brouillon local)",
    "admin.planning.esp_title": "Programme du poêle",
    "admin.planning.draft_title": "Brouillon local",
    "admin.planning.form_title": "Modifier le brouillon",
    "admin.planning.slot.jour": "Jour",
    "admin.planning.slot.nuit": "Nuit",
    "admin.planning.slot.fallback": "Hors créneau",
    "admin.planning.slot.outside": "Hors créneau",
    "admin.planning.field.start": "début",
    "admin.planning.field.end": "fin",
    "admin.planning.field.temperature_dc": "température",
    "admin.planning.field.outside": "hors créneau",
    "admin.planning.jour_start": "Début Jour (04:00–12:00)",
    "admin.planning.jour_end": "Fin Jour",
    "admin.planning.nuit_start": "Début Nuit",
    "admin.planning.nuit_end": "Fin Nuit",
    "admin.planning.jour_temperature": "Température Jour (°C)",
    "admin.planning.nuit_temperature": "Température Nuit (°C)",
    "admin.planning.fallback_temperature": (
        "Température hors créneau (°C)"
    ),
    "admin.planning.outside": "Mode hors créneau",
    "admin.planning.temperature_help": "17–23 °C, pas de 1 °C",
    "admin.planning.outside_eco_note": "Hors créneau : eco uniquement.",
    "admin.planning.dst_note": (
        "Les bornes 02:00–02:59 sont refusées (changement d'heure / heure "
        "d'été)."
    ),
    "admin.planning.hole_note": (
        "Un trou entre les créneaux utilise la température hors créneau "
        "(fallback) ; le trou est autorisé."
    ),
    "admin.planning.preview_title": "Aperçu 24 h",
    "admin.planning.preview_none": "Aucun aperçu disponible.",
    "admin.planning.diff_title": "Différences avec le poêle",
    "admin.planning.diff_none": "Aucune différence",
    "admin.planning.diff_count": "{count} différences",
    "admin.planning.draft_in_sync": "À jour avec le poêle",
    "admin.planning.diff_esp_missing": "Planning du poêle absent ou invalide.",
    "admin.planning.diff_line": "{slot} {field} : {before} → {after}",
    "admin.planning.divergence_banner": "Modifications non appliquées",
    "admin.planning.divergence_detail": "Le brouillon diffère du poêle",
    "admin.planning.draft_hash": "Hash du brouillon",
    "admin.planning.draft_updated": "Mis à jour le",
    "admin.planning.esp_hash": "Hash du poêle",
    "admin.planning.no_draft": "Aucun brouillon local.",
    "admin.planning.valid_status": "Valide",
    "admin.planning.invalid_status": "Brouillon invalide",
    "admin.planning.errors_title": "À corriger",
    "admin.planning.save_draft": "Enregistrer le brouillon",
    "admin.planning.save_consequence": (
        "Le brouillon est enregistré localement. Aucun envoi."
    ),
    "admin.planning.adopt": "Adopter le poêle",
    "admin.planning.adopt_consequence": (
        "Le brouillon reprend le programme du poêle. Aucun envoi."
    ),
    "admin.planning.publish": "Publier",
    "admin.planning.publish_consequence": (
        "Un seul envoi vers le poêle. En cas de refus ou de délai dépassé, "
        "l'ancien programme reste actif."
    ),
    "admin.planning.draft_saved": "Brouillon enregistré (non appliqué).",
    "admin.planning.adopted": "Programme du poêle adopté dans le brouillon.",
    "admin.planning.published": "Programme accepté par le poêle.",
    "admin.planning.not_confirmed": (
        "Non confirmé. Le poêle garde l'ancien programme."
    ),
    "admin.planning.draft_save_failed": "Enregistrement du brouillon impossible.",
    "admin.planning.esp_invalid": "Planning du poêle invalide.",
    "admin.planning.err.time_format": "Format d'heure invalide (HH:MM).",
    "admin.planning.err.dst_gap": (
        "Borne 02:00–02:59 refusée (changement d'heure)."
    ),
    "admin.planning.err.zero_length": "Créneau de durée nulle.",
    "admin.planning.err.unsafe_ignition_time": (
        "Début Jour hors 04:00–12:00."
    ),
    "admin.planning.err.overlap": "Chevauchement des créneaux.",
    "admin.planning.err.temperature_range": "Température hors 17–23 °C.",
    "admin.planning.err.temperature_step": (
        "Température hors pas de 1 °C."
    ),
    "admin.planning.err.outside_mode": (
        "Mode hors créneau invalide (eco uniquement)."
    ),
    "admin.planning.err.invalid_schedule": "Planning invalide.",
    "admin.planning.reject.invalid_json": (
        "Refusé : programme illisible. Ancien programme conservé."
    ),
    "admin.planning.reject.duplicate_key": (
        "Refusé : clé JSON dupliquée. Ancien programme conservé."
    ),
    "admin.planning.reject.unknown_field": (
        "Refusé : champ inconnu. Ancien programme conservé."
    ),
    "admin.planning.reject.unsupported_version": (
        "Refusé : version non supportée. Ancien programme conservé."
    ),
    "admin.planning.reject.missing_field": (
        "Refusé : champ manquant. Ancien programme conservé."
    ),
    "admin.planning.reject.invalid_type": (
        "Refusé : type de champ invalide. Ancien programme conservé."
    ),
    "admin.planning.reject.slot_count": (
        "Refusé : 2 créneaux requis. Ancien programme conservé."
    ),
    "admin.planning.reject.slot_id": (
        "Refusé : identifiants de créneaux invalides. Ancien programme "
        "conservé."
    ),
    "admin.planning.reject.time_format": (
        "Refusé : format d'heure invalide. Ancien programme conservé."
    ),
    "admin.planning.reject.zero_length": (
        "Refusé : créneau de durée nulle. Ancien programme conservé."
    ),
    "admin.planning.reject.overlap": (
        "Refusé : chevauchement. Ancien programme conservé."
    ),
    "admin.planning.reject.boundary_dst_gap": (
        "Refusé : borne 02:00–02:59 interdite. Ancien programme conservé."
    ),
    "admin.planning.reject.unsafe_ignition_time": (
        "Refusé : début Jour hors 04:00–12:00. Ancien programme conservé."
    ),
    "admin.planning.reject.temperature_range": (
        "Refusé : température hors 17–23 °C. Ancien programme conservé."
    ),
    "admin.planning.reject.temperature_step": (
        "Refusé : température hors pas de 1 °C. Ancien programme conservé."
    ),
    "admin.planning.reject.outside_mode": (
        "Refusé : mode hors créneau invalide. Ancien programme conservé."
    ),
    "admin.planning.reject.payload_too_large": "Refusé : programme trop grand.",
    "admin.planning.reject.schedule_too_large": (
        "Refusé : programme trop grand."
    ),
    "admin.planning.reject.write_in_flight": (
        "Refusé : écriture en cours. Réessayez."
    ),
    "admin.planning.reject.busy": "Refusé : écriture en cours. Réessayez.",
    "admin.planning.reject.store_failed": (
        "Refusé : stockage poêle. Ancien programme conservé."
    ),
    "admin.planning.reject.authority": (
        "Refusé : autorité. Ancien programme conservé."
    ),
    "admin.planning.reject.safe": (
        "Refusé : mode safe. Ancien programme conservé."
    ),
    "admin.planning.reject.rejected": (
        "Refusé : programme refusé. Ancien programme conservé."
    ),
    "admin.planning.reject.schedule_state_invalid": (
        "Refusé : planning du poêle invalide ou absent."
    ),
    "admin.planning.reject.no_schedule_draft": (
        "Refusé : aucun brouillon de planning."
    ),
    "admin.planning.reject.observe_read_only": (
        "Refusé : mode observation, aucune écriture."
    ),
    "admin.planning.reject.shadow_read_only": (
        "Refusé : autorité shadow, aucune écriture."
    ),
    "admin.planning.reject.authority_not_esp": "Refusé : autorité non ESP.",
    "admin.planning.reject.capability_locked_until_gates": (
        "Refusé : gates M3 non levées."
    ),
    "admin.planning.reject.capability_locked_until_m4": (
        "Refusé : gates M4 non levées."
    ),
    "admin.planning.reject.capability_locked_until_m3": (
        "Refusé : gates M3 non levées."
    ),
    "admin.planning.reject.capability_disabled": (
        "Refusé : capacité admin_planning désactivée."
    ),
    "admin.planning.reject.confirm_required": (
        "Refusé : confirmation explicite requise."
    ),
    "admin.planning.reject.command_in_flight": (
        "Refusé : commande en cours."
    ),
    "admin.planning.reject.planner_busy": "Refusé : écriture en cours.",
    "admin.planning.reject.maintenance_active": (
        "Refusé : maintenance active."
    ),
    "admin.planning.reject.safe_active": "Refusé : mode safe actif.",
    "admin.planning.reject.alarm_active": "Refusé : alarme active.",
    "admin.planning.reject.uncertain": "Refusé : état incertain.",
    "admin.planning.reject.suspended": "Refusé : planner suspendu.",
    "admin.planning.reject.bridge_offline": "Refusé : pont hors ligne.",
    "admin.planning.reject.stale_state": "Refusé : état périmé.",
    "admin.planning.reject.stove_unreachable": "Refusé : poêle injoignable.",
    "admin.planning.reject.publisher_unavailable": (
        "Refusé : publication impossible."
    ),
    "admin.planning.reject.publish_failed": (
        "Refusé : publication impossible."
    ),
    "admin.planning.reject.schedule_draft_save_failed": (
        "Refusé : enregistrement du brouillon impossible."
    ),
    "admin.planning.reject.command_uncertain_locked": (
        "Refusé : commande précédente non confirmée."
    ),
    "admin.planning.reject.role_forbidden": (
        "Refusé : action réservée à l'administrateur."
    ),
    "admin.planning.reject.authority_ha": (
        "Refusé : autorité HA non supportée."
    ),
    "admin.planning.reject.invalid_params": "Refusé : paramètres invalides.",
    "admin.planning.reject.unknown_action": "Refusé : action inconnue.",
    "admin.planning.reject.generic": (
        "Refusé : programme refusé. Ancien programme conservé."
    ),
}

EN: Dict[str, str] = {
    # ---------------------------------------------------------------- parent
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
    "parent.incident.safety_help": (
        "You can turn it back on with the remote control."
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
    "parent.action.temperature_invalid": "Choose between 17 and 23 °C.",
    "parent.status.stop_requested": "Stopping…",
    "parent.status.stop_confirmed": "Heating stopped.",
    "parent.status.stop_unconfirmed": "Stop not confirmed.",
    "parent.status.sending": "Sending…",
    "parent.status.sent": "Request sent.",
    "parent.status.not_confirmed": (
        "Not confirmed. Heating keeps its setting."
    ),
    "parent.confirm.stop_title": "Stop heating?",
    "parent.confirm.stop_consequence": (
        "Heating stops and stays off until you turn it back on."
    ),
    "parent.confirm.boost_title": "Warmer for 2 h?",
    "parent.confirm.boost_consequence": "Heating stays warmer for 2 h.",
    "parent.confirm.resume_title": "Resume the schedule?",
    "parent.confirm.resume_consequence": (
        "Heating follows the schedule again."
    ),
    "parent.confirm.turn_on_title": "Turn heating on?",
    "parent.confirm.turn_on_consequence": "Heating follows the schedule.",
    "parent.confirm.manual_consequence": (
        "Heating runs at {value} °C without following the schedule."
    ),
    "parent.confirm.return_program_title": "Return to the schedule?",
    "parent.confirm.return_program_consequence": (
        "Heating follows the schedule again."
    ),
    "parent.manual.title": "Continuous heating",
    "parent.manual.temperature": "Temperature",
    "parent.manual.help_dialog": (
        "Heating runs without following the schedule."
    ),
    "parent.manual.action": "Heat to {value}°",
    "parent.manual.confirm_title": "Heat to {value}° continuously?",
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
    "parent.aria.mode": "Mode",
    "parent.aria.warmer": "Raise by 1 °C",
    "parent.aria.cooler": "Lower by 1 °C",
    "parent.aria.stop": "Stop heating",
    "parent.aria.temperature": "{value} degrees",
    "parent.language": "en",
    # ----------------------------------------------------------------- admin
    "admin.title": "Heating — Administration",
    "admin.readonly": "Read only",
    "admin.tab.diagnostic": "Diagnostics",
    "admin.tab.planning": "Schedule",
    "admin.tab.security": "Security",
    "admin.diag.title": "Diagnostics",
    "admin.diag.bridge": "Bridge",
    "admin.diag.bridge_online": "Bridge online",
    "admin.diag.stove_reachable": "Stove reachable",
    "admin.diag.freshness": "Freshness",
    "admin.diag.heartbeat_age_s": "Signal age (s)",
    "admin.diag.authority": "Authority",
    "admin.diag.time_valid": "Time valid",
    "admin.diag.planner_state": "Schedule state",
    "admin.diag.last_result": "Last result",
    "admin.diag.active_alerts": "Active alerts",
    "admin.diag.no_active_alerts": "No alert",
    "admin.diag.alerts_count": "Alerts: {count}",
    "admin.diag.alert_ack": "acknowledged",
    "admin.diag.alert_open": "open",
    "admin.diag.raw_states": "Retained raw states",
    "admin.diag.raw_states_note": "Secrets masked in the file.",
    "admin.diag.journal": "Journal",
    "admin.diag.journal_secondary": "200 entries max",
    "admin.diag.download": "Download diagnostics",
    "admin.diag.download_url": "/api/diagnostics/config_entry/{entry_id}",
    "admin.diag.yes": "Yes",
    "admin.diag.no": "No",
    "admin.diag.unknown": "Unknown",
    "admin.diag.none": "None",
    "admin.diag.section_health": "System health",
    "admin.diag.section_charts": "Charts",
    "admin.diag.section_charts_secondary": "24 h",
    "admin.diag.section_raw": "Raw states and journal",
    "admin.diag.section_raw_secondary": "200 entries max",
    "admin.diag.section_technical": "Technical details",
    "admin.planning.title": "Schedule",
    "admin.planning.status": "Schedule status",
    "admin.planning.hash": "Schedule hash",
    "admin.planning.valid": "Schedule valid",
    "admin.planning.accepted_at": "Accepted at",
    "admin.planning.next_action": "Next action",
    "admin.planning.active_slot": "Active slot",
    "admin.planning.schedule_state": "Schedule state (schedule/state)",
    "admin.planning.readonly_note": (
        "Local draft editable. No automatic publication."
    ),
    "admin.planning.no_edit": (
        "Publication disabled — write conditions not met."
    ),
    "admin.planning.publish_disabled_note": (
        "Publication disabled — write conditions not met."
    ),
    "admin.planning.publish_disabled_detail": (
        "Schedule publication disabled: admin_planning flag, M4 gates and "
        "non-observation mode (esp authority) required."
    ),
    "admin.planning.rules_title": "Schedule rules",
    "admin.planning.section_technical": "Technical details",
    "admin.security.title": "Security",
    "admin.security.title_active": "Security",
    "admin.security.active_note": "Active · 1 send per confirmed action",
    "admin.security.active_capabilities": "Active capabilities",
    "admin.security.publication_active": "1 send per confirmed action",
    "admin.security.authority": "Retained authority",
    "admin.security.authority_shadow": "Observation — no write",
    "admin.security.flags": "Capabilities",
    "admin.security.observe": "Observation mode",
    "admin.security.auto_ignite": "Automatic ignition",
    "admin.security.auto_ignite_locked": "Locked",
    "admin.security.auto_ignite_reason": "Unavailable in production",
    "admin.security.auto_ignite_reason_detail": (
        "Locked: auto_ignite=true is forbidden before M5 gates."
    ),
    "admin.security.capabilities_summary": (
        "{active} active · {locked} locked"
    ),
    "admin.security.auto_ignite_capability": (
        "Firmware-announced capability"
    ),
    "admin.security.auto_ignite_u1": "U1 resolved (firmware)",
    "admin.security.auto_ignite_kill_switch": "Emergency cut-off",
    "admin.security.auto_ignite_kill_switch_active": (
        "Active — future commands blocked; firmware still to confirm"
    ),
    "admin.security.auto_ignite_kill_switch_confirmed_false": (
        "Active — future commands blocked; firmware confirmed false"
    ),
    "admin.security.auto_ignite_current": "Current firmware (authority)",
    "admin.security.auto_ignite_effective": (
        "Effective / integration-authorised"
    ),
    "admin.security.auto_ignite_fresh": "Fresh proof",
    "admin.security.auto_ignite_diag": (
        "Firmware diagnostic (capability/U1) fresh"
    ),
    "admin.security.auto_ignite_state_on": "enabled",
    "admin.security.auto_ignite_state_off": "disabled",
    "admin.security.auto_ignite_state_stale": "unconfirmed / stale",
    "admin.security.auto_ignite_kill_switch_inactive": "Inactive",
    "admin.security.auto_ignite_no_retroactive": (
        "No immediate or retroactive ignition; limit 1/day."
    ),
    "admin.security.auto_ignite_m5_note": (
        "Offline tests only; never active in production."
    ),
    "admin.security.lock_auto_ignite": "Automatic ignition — locked",
    "admin.security.maintenance": "Maintenance",
    "admin.security.maintenance_note": (
        "Local admin mode — never affects stop."
    ),
    "admin.security.safe": "Safe mode",
    "admin.security.locked_capabilities": "Locked capabilities",
    "admin.security.lock_parent_actions": (
        "Parent actions — locked until M3"
    ),
    "admin.security.lock_admin_planning": (
        "Admin schedule editing — locked until M4"
    ),
    "admin.security.lock_safe_reset_admin": (
        "Admin safe / reset — locked until M3"
    ),
    "admin.security.parent_actions_active": "Parent actions — active",
    "admin.security.admin_actions_active": "Admin safe / reset — active",
    "admin.security.admin_planning_active": (
        "Admin schedule editing — active"
    ),
    "admin.security.auto_ignite_active": "Automatic ignition — effective",
    "admin.security.alert_section": "Alerts",
    "admin.security.no_secret": "Secrets masked in the file.",
    "admin.security.publication": "Publication and journal",
    "admin.security.publication_none": "No write",
    "admin.security.ack_note": "Local acknowledgement, no send.",
    "admin.security.actions_title": "Admin actions",
    "admin.security.actions_locked": "Actions unavailable in read-only",
    "admin.security.actions_enabled": "Actions available",
    "admin.security.gates_locked": "Admin actions locked",
    "admin.security.gates_ready": "Admin actions available",
    "admin.security.group_emergency": "Emergency",
    "admin.security.group_clock": "Clock and maintenance",
    "admin.security.reason_conditions": "Conditions not met",
    "admin.action.safe_on": "Enable safe",
    "admin.action.safe_off": "Disable safe",
    "admin.action.reset_alarm": "Reset alarm",
    "admin.action.reset_cause": "Reset cause",
    "admin.action.reset_cause_required": "Provide a non-empty cause.",
    "admin.action.authority_mode": "Authority mode",
    "admin.action.authority_shadow": "Observation",
    "admin.action.authority_esp": "ESP",
    "admin.action.authority_apply": "Change authority",
    "admin.action.sync_time": "Sync time",
    "admin.action.maintenance_on": "Enable maintenance",
    "admin.action.maintenance_off": "Disable maintenance",
    "admin.action.reload_diagnostics": "Reload diagnostics",
    "admin.action.cancel": "Cancel",
    "admin.action.confirm_question": "{action}?",
    "admin.action.auto_ignite_locked": "Automatic ignition locked",
    "admin.action.planning_locked": "Conditions not met",
    "admin.action.planning_publish": "Publish schedule",
    "admin.status.observation": "Observation",
    "admin.status.sending": "Request sent…",
    "admin.status.confirmed": "Command confirmed.",
    "admin.status.refused": "Command refused: {reason}",
    "admin.status.uncertain": "Command not confirmed (uncertain state).",
    "admin.status.stopped": "Heating stopped.",
    "admin.chart.title": "Temperatures",
    "admin.chart.gauge_title": "Temperatures (gauges)",
    "admin.chart.target_title": "Wanted temperature",
    "admin.chart.room_title": "Room temperature",
    "admin.chart.history_title": "Temperatures over 24 hours",
    "admin.chart.sparkline_title": "Recent trend",
    "admin.chart.unavailable": (
        "Charts unavailable: Home Assistant cards or entities not available."
    ),
    "admin.chart.no_data": "No temperature available for this bridge.",
    "admin.dialog.title": "Confirmation",
    "admin.action.reset_cause_help": "Reset reason",
    "admin.action.authority_help": (
        "Observation: no write. ESP: commands allowed when conditions are met."
    ),
    "admin.action.sync_epoch": "Timestamp to sync (epoch)",
    "admin.action.sync_epoch_help": "Unix timestamp (seconds)",
    "admin.action.sync_epoch_invalid": (
        "Invalid timestamp (1600000000 to 4102444800)."
    ),
    "admin.confirm.safe_on_consequence": (
        "Safe mode will be enabled: only Stop and safe remain possible."
    ),
    "admin.confirm.safe_off_consequence": "Safe mode will be disabled.",
    "admin.confirm.reset_alarm_consequence": (
        "The cause will be logged and the alarm reset."
    ),
    "admin.confirm.authority_consequence": (
        "Authority changes for this bridge. Automatic ignition stays "
        "disabled."
    ),
    "admin.confirm.sync_time_consequence": (
        "The bridge clock will be synced to the provided timestamp."
    ),
    "admin.confirm.maintenance_on_consequence": (
        "Maintenance enabled. Stop is always possible."
    ),
    "admin.confirm.maintenance_off_consequence": "Maintenance disabled.",
    "admin.confirm.reload_diagnostics_consequence": (
        "Diagnostics will be reloaded locally. No send."
    ),
    # ------------------------------------------------------- planning M4
    "admin.planning.editor_title": "Schedule editor (local draft)",
    "admin.planning.esp_title": "Stove schedule",
    "admin.planning.draft_title": "Local draft",
    "admin.planning.form_title": "Edit draft",
    "admin.planning.slot.jour": "Day",
    "admin.planning.slot.nuit": "Night",
    "admin.planning.slot.fallback": "Fallback",
    "admin.planning.slot.outside": "Outside",
    "admin.planning.field.start": "start",
    "admin.planning.field.end": "end",
    "admin.planning.field.temperature_dc": "temperature",
    "admin.planning.field.outside": "outside",
    "admin.planning.jour_start": "Day start (04:00–12:00)",
    "admin.planning.jour_end": "Day end",
    "admin.planning.nuit_start": "Night start",
    "admin.planning.nuit_end": "Night end",
    "admin.planning.jour_temperature": "Day temperature (°C)",
    "admin.planning.nuit_temperature": "Night temperature (°C)",
    "admin.planning.fallback_temperature": (
        "Outside-slot temperature (°C)"
    ),
    "admin.planning.outside": "Outside mode",
    "admin.planning.temperature_help": "17–23 °C, step 1 °C",
    "admin.planning.outside_eco_note": "Outside slots: eco only.",
    "admin.planning.dst_note": (
        "02:00–02:59 boundaries are refused (DST / summer time transition)."
    ),
    "admin.planning.hole_note": (
        "A gap between slots uses the fallback temperature; a gap is allowed."
    ),
    "admin.planning.preview_title": "24 h preview",
    "admin.planning.preview_none": "No preview available.",
    "admin.planning.diff_title": "Differences with the stove",
    "admin.planning.diff_none": "No difference",
    "admin.planning.diff_count": "{count} differences",
    "admin.planning.draft_in_sync": "Up to date with the stove",
    "admin.planning.diff_esp_missing": "Stove schedule missing or invalid.",
    "admin.planning.diff_line": "{slot} {field}: {before} → {after}",
    "admin.planning.divergence_banner": "Unapplied changes",
    "admin.planning.divergence_detail": "The draft differs from the stove",
    "admin.planning.draft_hash": "Draft hash",
    "admin.planning.draft_updated": "Updated at",
    "admin.planning.esp_hash": "Stove hash",
    "admin.planning.no_draft": "No local draft.",
    "admin.planning.valid_status": "Valid",
    "admin.planning.invalid_status": "Draft invalid",
    "admin.planning.errors_title": "To fix",
    "admin.planning.save_draft": "Save draft",
    "admin.planning.save_consequence": (
        "The draft is saved locally. Nothing is sent."
    ),
    "admin.planning.adopt": "Adopt stove",
    "admin.planning.adopt_consequence": (
        "The draft takes the stove schedule. No send."
    ),
    "admin.planning.publish": "Publish",
    "admin.planning.publish_consequence": (
        "One send to the stove. On refusal or timeout, the previous schedule "
        "stays active."
    ),
    "admin.planning.draft_saved": "Draft saved (not applied).",
    "admin.planning.adopted": "Stove schedule adopted into the draft.",
    "admin.planning.published": "Schedule accepted by the stove.",
    "admin.planning.not_confirmed": (
        "Not confirmed. The stove keeps the previous schedule."
    ),
    "admin.planning.draft_save_failed": "Draft save failed.",
    "admin.planning.esp_invalid": "Stove schedule invalid.",
    "admin.planning.err.time_format": "Invalid time format (HH:MM).",
    "admin.planning.err.dst_gap": (
        "02:00–02:59 boundary refused (DST)."
    ),
    "admin.planning.err.zero_length": "Zero-length slot.",
    "admin.planning.err.unsafe_ignition_time": "Day start outside 04:00–12:00.",
    "admin.planning.err.overlap": "Slot overlap.",
    "admin.planning.err.temperature_range": "Temperature outside 17–23 °C.",
    "admin.planning.err.temperature_step": "Temperature must be a 1 °C step.",
    "admin.planning.err.outside_mode": "Invalid outside mode (eco only).",
    "admin.planning.err.invalid_schedule": "Invalid schedule.",
    "admin.planning.reject.invalid_json": (
        "Refused: unreadable schedule. Previous schedule kept."
    ),
    "admin.planning.reject.duplicate_key": (
        "Refused: duplicate JSON key. Previous schedule kept."
    ),
    "admin.planning.reject.unknown_field": (
        "Refused: unknown field. Previous schedule kept."
    ),
    "admin.planning.reject.unsupported_version": (
        "Refused: unsupported version. Previous schedule kept."
    ),
    "admin.planning.reject.missing_field": (
        "Refused: missing field. Previous schedule kept."
    ),
    "admin.planning.reject.invalid_type": (
        "Refused: invalid field type. Previous schedule kept."
    ),
    "admin.planning.reject.slot_count": (
        "Refused: 2 slots required. Previous schedule kept."
    ),
    "admin.planning.reject.slot_id": (
        "Refused: invalid slot ids. Previous schedule kept."
    ),
    "admin.planning.reject.time_format": (
        "Refused: invalid time format. Previous schedule kept."
    ),
    "admin.planning.reject.zero_length": (
        "Refused: zero-length slot. Previous schedule kept."
    ),
    "admin.planning.reject.overlap": (
        "Refused: overlap. Previous schedule kept."
    ),
    "admin.planning.reject.boundary_dst_gap": (
        "Refused: 02:00–02:59 boundary forbidden. Previous schedule kept."
    ),
    "admin.planning.reject.unsafe_ignition_time": (
        "Refused: Day start outside 04:00–12:00. Previous schedule kept."
    ),
    "admin.planning.reject.temperature_range": (
        "Refused: temperature outside 17–23 °C. Previous schedule kept."
    ),
    "admin.planning.reject.temperature_step": (
        "Refused: temperature not on 1 °C step. Previous schedule kept."
    ),
    "admin.planning.reject.outside_mode": (
        "Refused: invalid outside mode. Previous schedule kept."
    ),
    "admin.planning.reject.payload_too_large": (
        "Refused: schedule too large."
    ),
    "admin.planning.reject.schedule_too_large": (
        "Refused: schedule too large."
    ),
    "admin.planning.reject.write_in_flight": (
        "Refused: write in progress. Try again."
    ),
    "admin.planning.reject.busy": "Refused: write in progress. Try again.",
    "admin.planning.reject.store_failed": (
        "Refused: stove storage. Previous schedule kept."
    ),
    "admin.planning.reject.authority": (
        "Refused: authority. Previous schedule kept."
    ),
    "admin.planning.reject.safe": (
        "Refused: safe mode. Previous schedule kept."
    ),
    "admin.planning.reject.rejected": (
        "Refused: schedule rejected. Previous schedule kept."
    ),
    "admin.planning.reject.schedule_state_invalid": (
        "Refused: stove schedule invalid or missing."
    ),
    "admin.planning.reject.no_schedule_draft": (
        "Refused: no schedule draft."
    ),
    "admin.planning.reject.observe_read_only": (
        "Refused: observation mode, no write."
    ),
    "admin.planning.reject.shadow_read_only": (
        "Refused: shadow authority, no write."
    ),
    "admin.planning.reject.authority_not_esp": (
        "Refused: authority is not ESP."
    ),
    "admin.planning.reject.capability_locked_until_gates": (
        "Refused: M3 gates not ready."
    ),
    "admin.planning.reject.capability_locked_until_m4": (
        "Refused: M4 gates not ready."
    ),
    "admin.planning.reject.capability_locked_until_m3": (
        "Refused: M3 gates not ready."
    ),
    "admin.planning.reject.capability_disabled": (
        "Refused: admin_planning capability disabled."
    ),
    "admin.planning.reject.confirm_required": (
        "Refused: explicit confirmation required."
    ),
    "admin.planning.reject.command_in_flight": (
        "Refused: command already in flight."
    ),
    "admin.planning.reject.planner_busy": "Refused: write in progress.",
    "admin.planning.reject.maintenance_active": (
        "Refused: maintenance active."
    ),
    "admin.planning.reject.safe_active": "Refused: safe mode active.",
    "admin.planning.reject.alarm_active": "Refused: alarm active.",
    "admin.planning.reject.uncertain": "Refused: uncertain state.",
    "admin.planning.reject.suspended": "Refused: planner suspended.",
    "admin.planning.reject.bridge_offline": "Refused: bridge offline.",
    "admin.planning.reject.stale_state": "Refused: stale state.",
    "admin.planning.reject.stove_unreachable": "Refused: stove unreachable.",
    "admin.planning.reject.publisher_unavailable": (
        "Refused: publication failed."
    ),
    "admin.planning.reject.publish_failed": "Refused: publication failed.",
    "admin.planning.reject.schedule_draft_save_failed": (
        "Refused: draft save failed."
    ),
    "admin.planning.reject.command_uncertain_locked": (
        "Refused: previous command not confirmed."
    ),
    "admin.planning.reject.role_forbidden": (
        "Refused: administrator action required."
    ),
    "admin.planning.reject.authority_ha": (
        "Refused: HA authority not supported."
    ),
    "admin.planning.reject.invalid_params": "Refused: invalid parameters.",
    "admin.planning.reject.unknown_action": "Refused: unknown action.",
    "admin.planning.reject.generic": (
        "Refused: schedule rejected. Previous schedule kept."
    ),
}

#: Source of truth for panels, FR/EN strict parity.
PANEL_STRINGS: Dict[str, Dict[str, str]] = {"fr": FR, "en": EN}

#: Canonical parent messages by language.
PARENT_MESSAGES: Dict[str, Dict[str, str]] = {
    "fr": {
        "unreachable": PARENT_MESSAGE_UNREACHABLE,
        "security": PARENT_MESSAGE_SECURITY,
        "stale": PARENT_MESSAGE_STALE,
    },
    "en": {
        "unreachable": "Heating is not responding. You can use the remote control.",
        "security": (
            "Heating has stopped. It will not restart by itself. "
            "You can use the remote control."
        ),
        "stale": "Information is not up to date.",
    },
}


def get_strings(language: str = "fr") -> Dict[str, str]:
    """Return the string dictionary for ``language`` (fallback: fr)."""
    if isinstance(language, str) and language.lower().startswith("en"):
        return dict(EN)
    return dict(FR)


def _iter_language_maps(
    strings: Optional[Mapping[str, Any]], language: Optional[str]
) -> List[tuple]:
    """Normalize inputs into (lang, key, text) tuples for parent strings."""
    result: List[tuple] = []
    if strings is None:
        maps = PANEL_STRINGS
        languages = [language] if language else ["fr", "en"]
        for lang in languages:
            for key, text in maps.get(lang, {}).items():
                if key.startswith("parent."):
                    result.append((lang, key, text))
        return result
    if not isinstance(strings, Mapping):
        return result
    # Detect nested PANEL_STRINGS-like mapping.
    nested = False
    for value in strings.values():
        if isinstance(value, Mapping):
            nested = True
            break
    if nested:
        languages = list(strings.keys()) if language is None else [language]
        for lang in languages:
            mapping = strings.get(lang)
            if not isinstance(mapping, Mapping):
                continue
            for key, text in mapping.items():
                if key.startswith("parent."):
                    result.append((lang, key, text))
        return result
    lang = language or "fr"
    for key, text in strings.items():
        if isinstance(key, str) and key.startswith("parent."):
            result.append((lang, key, text))
    return result


def parent_text_violations(
    strings: Optional[Mapping[str, Any]] = None,
    language: Optional[str] = None,
) -> List[str]:
    """Return a list of parent-visible jargon violations (empty == compliant).

    Defaults to checking every ``parent.*`` string of ``PANEL_STRINGS`` in both
    languages. ``parent_text_violations("fr")`` checks only one language.
    Each violation is formatted ``"<lang>:<key>:<word>"``.

    Incident-only words (remote control, contact, call) are allowed only in
    ``parent.incident.*`` keys.
    """
    if isinstance(strings, str) and language is None:
        language = strings
        strings = None
    violations: List[str] = []
    for lang, key, text in _iter_language_maps(strings, language):
        if not isinstance(text, str):
            continue
        lower = text.casefold()
        for word in FORBIDDEN_PARENT_WORDS:
            if word.casefold() in lower:
                violations.append(
                    "{lang}:{key}:{word}".format(lang=lang, key=key, word=word)
                )
        if key.startswith("parent.incident."):
            continue
        for word in INCIDENT_ONLY_PARENT_WORDS:
            if word.casefold() in lower:
                violations.append(
                    "{lang}:{key}:{word}".format(lang=lang, key=key, word=word)
                )
    return violations


def parity_violations() -> List[str]:
    """Return missing/extra keys between FR and EN (empty == strict parity)."""
    fr_keys = set(FR.keys())
    en_keys = set(EN.keys())
    issues: List[str] = []
    for key in sorted(fr_keys - en_keys):
        issues.append("missing_en:{key}".format(key=key))
    for key in sorted(en_keys - fr_keys):
        issues.append("missing_fr:{key}".format(key=key))
    return issues


def js_strings_object(language: Optional[str] = None) -> Dict[str, Dict[str, str]]:
    """Return a JSON-serializable copy of PANEL_STRINGS (for panel parity)."""
    if language:
        return {language: get_strings(language)}
    return {lang: dict(values) for lang, values in PANEL_STRINGS.items()}


__all__ = [
    "FORBIDDEN_PARENT_WORDS",
    "INCIDENT_ONLY_PARENT_WORDS",
    "PANEL_STRINGS",
    "PARENT_MESSAGES",
    "PARENT_MESSAGE_SECURITY",
    "PARENT_MESSAGE_STALE",
    "PARENT_MESSAGE_UNREACHABLE",
    "get_strings",
    "js_strings_object",
    "parity_violations",
    "parent_text_violations",
]
