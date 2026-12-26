"""Pure UI strings for the Edilkamin Heat parent and admin panels (M1-M2).

No Home Assistant import; Python 3.9 compatible. ``PANEL_STRINGS`` is the
source of truth for both languages with strict FR/EN key parity. The two
frontend web components embed a faithful copy of these parent/admin strings
(verified offline by ``tests/test_panels_static.py`` and ``panels.py``).

Parent strings are written as plain consequence language: technical jargon is
forbidden and checked by :func:`parent_text_violations` (must return ``[]``).
Admin strings may use technical vocabulary.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence

#: Canonical parent messages (M1-M2 contract, zero jargon).
PARENT_MESSAGE_UNREACHABLE = (
    "Impossible de joindre le chauffage. Utilisez la télécommande."
)
PARENT_MESSAGE_SECURITY = (
    "Le chauffage s'est arrêté en sécurité. Il ne redémarrera pas tout seul. "
    "Utilisez la télécommande ou appelez …"
)
PARENT_MESSAGE_STALE = "Information pas à jour"
PARENT_MESSAGE_UNAVAILABLE = "Indisponible — utilisez la télécommande"

#: Parent-visible jargon blacklist (checked case-insensitively as substrings).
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
)

FR: Dict[str, str] = {
    # ---------------------------------------------------------------- parent
    "parent.title": "Chauffage",
    "parent.subtitle": "Écran de consultation",
    "parent.remote_reminder": (
        "En cas de doute ou si l'écran ne répond pas, utilisez la télécommande "
        "du poêle ou appelez votre fils."
    ),
    "parent.contact_reminder": (
        "En cas de doute, appelez {contact}. Sinon utilisez la télécommande du "
        "poêle."
    ),
    "parent.actions.stop_only_banner": "Seul l'arrêt est disponible.",
    "parent.actions.degraded_banner": (
        "Certaines commandes sont indisponibles — utilisez la télécommande."
    ),
    "parent.actions.contract_locked": (
        "Fonction non disponible — utilisez la télécommande"
    ),
    "parent.label.state": "État du chauffage",
    "parent.label.target": "Température voulue",
    "parent.label.room": "Température de la pièce",
    "parent.label.until": "Jusqu'à",
    "parent.label.messages": "À savoir",
    "parent.actions.title": "Commandes",
    "parent.actions.disabled_note": "Indisponible — utilisez la télécommande",
    "parent.actions.readonly_banner": (
        "Écran de consultation : aucune commande n'est disponible ici."
    ),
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
    "parent.state.safety": (
        "Le chauffage s'est arrêté en sécurité. Il ne redémarrera pas tout seul."
    ),
    "parent.state.safety_call": (
        "Le chauffage s'est arrêté en sécurité. Il ne redémarrera pas tout seul. "
        "Utilisez la télécommande ou appelez …"
    ),
    "parent.state.unreachable": (
        "Impossible de joindre le chauffage. Utilisez la télécommande."
    ),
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
    "parent.messages.security": (
        "Le chauffage s'est arrêté en sécurité. Il ne redémarrera pas tout seul. "
        "Utilisez la télécommande ou appelez …"
    ),
    "parent.messages.unreachable": (
        "Impossible de joindre le chauffage. Utilisez la télécommande."
    ),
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
    "parent.action.manual_help": (
        "Chauffage continu à la température choisie, sans horaire."
    ),
    "parent.action.manual_temperature": "Température voulue en mode manuel",
    "parent.action.manual_apply": "Régler la température",
    "parent.action.return_program": "Revenir au programme",
    "parent.action.return_program_help": (
        "Le chauffage suit à nouveau les horaires."
    ),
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
    "parent.status.stop_confirmed": (
        "Chauffage arrêté — il ne redémarrera pas tout seul."
    ),
    "parent.status.stop_unconfirmed": "Arrêt demandé, pas encore confirmé…",
    "parent.status.sending": "Demande envoyée…",
    "parent.status.sent": "Commande envoyée.",
    "parent.status.not_confirmed": (
        "Commande non confirmée. Le chauffage garde son réglage actuel."
    ),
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
    "parent.confirm.stop_consequence": (
        "Le chauffage ne redémarrera pas tout seul."
    ),
    "parent.confirm.boost_consequence": (
        "Le chauffage restera plus chaud pendant 2 heures."
    ),
    "parent.confirm.resume_consequence": (
        "Le chauffage suit à nouveau les horaires."
    ),
    "parent.confirm.turn_on_consequence": "Le chauffage suit le programme.",
    "parent.confirm.manual_consequence": (
        "Le chauffage chauffe en continu à la température choisie, sans horaire."
    ),
    "parent.confirm.return_program_consequence": (
        "Le chauffage suit à nouveau les horaires."
    ),
    "parent.confirm.enable_program_consequence": (
        "Le programme reprend ses horaires."
    ),
    "parent.confirm.disable_program_consequence": (
        "Le programme est mis en pause."
    ),
    # ----------------------------------------------------------------- admin
    "admin.title": "Chauffage — Administration",
    "admin.readonly": "Lecture seule — aucune commande n'est envoyée.",
    "admin.tab.diagnostic": "Diagnostic",
    "admin.tab.planning": "Planning",
    "admin.tab.security": "Sécurité",
    "admin.diag.title": "Diagnostic",
    "admin.diag.bridge": "Pont",
    "admin.diag.bridge_online": "Pont en ligne",
    "admin.diag.stove_reachable": "Poêle joignable",
    "admin.diag.freshness": "Fraîcheur",
    "admin.diag.heartbeat_age_s": "Âge du heartbeat (s)",
    "admin.diag.authority": "Autorité",
    "admin.diag.time_valid": "Heure valide",
    "admin.diag.planner_state": "État planner",
    "admin.diag.last_result": "Dernier résultat",
    "admin.diag.active_alerts": "Alertes actives",
    "admin.diag.no_active_alerts": "Aucune alerte active.",
    "admin.diag.alert_ack": "acquittée",
    "admin.diag.alert_open": "ouverte",
    "admin.diag.raw_states": "États bruts retenus",
    "admin.diag.raw_states_note": (
        "Les états bruts retenus et le journal borné sont inclus dans le "
        "téléchargement des diagnostics (1 clic, secrets caviardés)."
    ),
    "admin.diag.journal": "Journal borné",
    "admin.diag.download": "Télécharger les diagnostics",
    "admin.diag.download_url": (
        "/api/diagnostics/config_entry/{entry_id}"
    ),
    "admin.diag.yes": "Oui",
    "admin.diag.no": "Non",
    "admin.diag.unknown": "Inconnu",
    "admin.diag.none": "Aucun",
    "admin.planning.title": "Planning",
    "admin.planning.status": "Statut du planning",
    "admin.planning.hash": "Hash du planning",
    "admin.planning.valid": "Planning valide",
    "admin.planning.accepted_at": "Accepté le",
    "admin.planning.next_action": "Prochaine action",
    "admin.planning.active_slot": "Créneau actif",
    "admin.planning.schedule_state": "État planning (schedule/state)",
    "admin.planning.readonly_note": (
        "Édition locale du brouillon et adoption possibles en observation/shadow ; "
        "aucune publication automatique."
    ),
    "admin.planning.no_edit": (
        "Publication du planning désactivée : flag admin_planning, gates M4 et "
        "mode hors observation requis."
    ),
    "admin.security.title": "Sécurité (lecture seule)",
    "admin.security.title_active": "Sécurité",
    "admin.security.active_note": (
        "Capacité active — 1 seule publication par action confirmée, aucun retry."
    ),
    "admin.security.active_capabilities": "Capacités actives",
    "admin.security.publication_active": (
        "1 seule publication par action confirmée, aucun retry"
    ),
    "admin.security.authority": "Autorité retenue",
    "admin.security.authority_shadow": "Observation (shadow) — aucune écriture",
    "admin.security.flags": "Capacités",
    "admin.security.observe": "Mode observation",
    "admin.security.observe_locked": "Verrouillé vrai",
    "admin.security.auto_ignite": "Allumage automatique (auto_ignite)",
    "admin.security.auto_ignite_locked": "Verrouillé faux",
    "admin.security.auto_ignite_reason": (
        "Verrouillé : auto_ignite=true est interdit avant les gates M5."
    ),
    "admin.security.auto_ignite_capability": (
        "Capacité annoncée par le firmware"
    ),
    "admin.security.auto_ignite_u1": "U1 résolu (firmware)",
    "admin.security.auto_ignite_kill_switch": (
        "Coupure d'urgence (kill-switch)"
    ),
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
        "Aucun allumage rétroactif ni immédiat à l'activation ; compteur "
        "firmware ≤ 1/jour (lecture seule)."
    ),
    "admin.security.auto_ignite_m5_note": (
        "Déverrouillage M5 réservé aux tests hors ligne : service admin + "
        "confirmation forte 2 temps ; jamais actif en live."
    ),
    "admin.security.lock_auto_ignite": (
        "Allumage automatique — verrouillé jusqu'à M5 (G-S3a, G-S3, U1, "
        "capacité firmware)"
    ),
    "admin.security.maintenance": "Maintenance",
    "admin.security.maintenance_note": (
        "Mode local admin — n'affecte jamais Arrêter."
    ),
    "admin.security.safe": "Mode safe",
    "admin.security.locked_capabilities": "Capacités verrouillées",
    "admin.security.lock_parent_actions": "Actions parent — verrouillé jusqu'à M3",
    "admin.security.lock_admin_planning": "Édition planning admin — verrouillée jusqu'à M4",
    "admin.security.lock_safe_reset_admin": "Safe / reset admin — verrouillé jusqu'à M3",
    "admin.security.parent_actions_active": "Actions parent — actives",
    "admin.security.admin_actions_active": "Safe / reset admin — actifs",
    "admin.security.admin_planning_active": "Édition planning admin — active",
    "admin.security.auto_ignite_active": "Allumage automatique — effectif",
    "admin.security.alert_section": "Alertes",
    "admin.security.no_secret": "Aucune URL ni secret affiché.",
    "admin.security.publication": "Publication MQTT",
    "admin.security.publication_none": "Aucune (0 publish garanti)",
    "admin.security.ack_note": "Acquittement admin via service local, 0 publish.",
    "admin.security.actions_title": "Actions admin",
    "admin.security.actions_locked": (
        "Actions verrouillées : gates M3 non levées ou mode observation actif."
    ),
    "admin.security.actions_enabled": (
        "Actions admin disponibles (gates M3 simulées)."
    ),
    "admin.security.gates_locked": (
        "Gates M3 verrouillées — aucune commande ne sera envoyée."
    ),
    "admin.security.gates_ready": "Gates M3 levées.",
    "admin.action.safe_on": "Activer safe",
    "admin.action.safe_off": "Désactiver safe",
    "admin.action.reset_alarm": "Réinitialiser l'alarme",
    "admin.action.reset_cause": "Cause de la réinitialisation",
    "admin.action.reset_cause_required": "Indiquez une cause non vide.",
    "admin.action.authority_mode": "Mode d'autorité",
    "admin.action.authority_shadow": "Observation (shadow)",
    "admin.action.authority_esp": "ESP",
    "admin.action.authority_apply": "Changer l'autorité",
    "admin.action.sync_time": "Synchroniser l'heure",
    "admin.action.maintenance_on": "Activer la maintenance",
    "admin.action.maintenance_off": "Désactiver la maintenance",
    "admin.action.reload_diagnostics": "Recharger les diagnostics",
    "admin.action.confirm": "Confirmer",
    "admin.action.cancel": "Annuler",
    "admin.action.confirm_question": "Confirmer « {action} » ?",
    "admin.action.confirm_help": "Appuyez sur Confirmer pour valider.",
    "admin.action.auto_ignite_locked": (
        "Allumage automatique verrouillé (jamais actif en live)."
    ),
    "admin.action.planning_locked": (
        "Publication du planning désactivée : flag admin_planning, gates M4 et "
        "mode hors observation requis."
    ),
    "admin.action.planning_publish": "Publier le planning",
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
    "admin.dialog.consequence": "Conséquence",
    "admin.action.reset_cause_help": (
        "Décrivez la raison de la réinitialisation."
    ),
    "admin.action.authority_help": (
        "Observation ne modifie rien ; ESP autorise les commandes si toutes "
        "les conditions sont réunies."
    ),
    "admin.action.sync_epoch": "Horodatage à synchroniser (epoch)",
    "admin.action.sync_epoch_help": (
        "Secondes depuis le 1er janvier 1970 (1600000000 à 4102444800)."
    ),
    "admin.action.sync_epoch_invalid": (
        "Horodatage invalide (1600000000 à 4102444800)."
    ),
    "admin.confirm.safe_on_consequence": (
        "Le mode safe sera activé : seuls Arrêter et safe restent possibles."
    ),
    "admin.confirm.safe_off_consequence": "Le mode safe sera désactivé.",
    "admin.confirm.reset_alarm_consequence": (
        "La cause sera journalisée et l'alarme sera réinitialisée."
    ),
    "admin.confirm.authority_consequence": (
        "L'autorité retenue sera modifiée pour ce pont (allumage automatique "
        "forcé faux)."
    ),
    "admin.confirm.sync_time_consequence": (
        "L'heure du pont sera synchronisée avec l'horodatage fourni."
    ),
    "admin.confirm.maintenance_on_consequence": (
        "La maintenance locale sera activée (Arrêter reste toujours possible)."
    ),
    "admin.confirm.maintenance_off_consequence": (
        "La maintenance locale sera désactivée."
    ),
    "admin.confirm.reload_diagnostics_consequence": (
        "Les diagnostics seront rechargés (local, aucune publication)."
    ),
    # ------------------------------------------------------- planning M4
    "admin.planning.editor_title": "Éditeur de planning (brouillon local)",
    "admin.planning.esp_title": "Planning du poêle (schedule/state)",
    "admin.planning.draft_title": "Brouillon local (non appliqué)",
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
    "admin.planning.fallback_temperature": "Température hors créneau (°C)",
    "admin.planning.outside": "Mode hors créneau",
    "admin.planning.temperature_help": "Entre 17 et 23 °C, par pas de 1 °C.",
    "admin.planning.outside_eco_note": "Hors créneau : eco uniquement.",
    "admin.planning.dst_note": (
        "Les bornes 02:00–02:59 sont refusées (changement d'heure / heure d'été)."
    ),
    "admin.planning.hole_note": (
        "Un trou entre les créneaux utilise la température hors créneau "
        "(fallback) ; le trou est autorisé."
    ),
    "admin.planning.preview_title": "Aperçu 24 h",
    "admin.planning.preview_note": "Aperçu des 24 heures du brouillon.",
    "admin.planning.preview_none": "Aucun aperçu disponible.",
    "admin.planning.diff_title": "Diff poêle → brouillon",
    "admin.planning.diff_none": "Aucune différence avec le poêle.",
    "admin.planning.diff_esp_missing": "Planning du poêle absent ou invalide.",
    "admin.planning.diff_line": "{slot} {field} : {before} → {after}",
    "admin.planning.divergence_banner": (
        "Modifications non appliquées — le brouillon diffère du poêle."
    ),
    "admin.planning.draft_hash": "Hash du brouillon",
    "admin.planning.draft_updated": "Brouillon mis à jour",
    "admin.planning.esp_hash": "Hash du poêle",
    "admin.planning.no_draft": "Aucun brouillon local.",
    "admin.planning.valid_status": "Brouillon valide",
    "admin.planning.invalid_status": "Brouillon invalide",
    "admin.planning.errors_title": "À corriger avant enregistrement/publication",
    "admin.planning.save_draft": "Enregistrer le brouillon",
    "admin.planning.save_draft_help": (
        "Enregistre le brouillon localement (aucune publication)."
    ),
    "admin.planning.adopt": "Adopter le poêle",
    "admin.planning.adopt_help": (
        "Recopie le planning du poêle dans le brouillon (aucune publication)."
    ),
    "admin.planning.adopt_consequence": (
        "Le brouillon sera remplacé par le programme actuellement accepté par "
        "le poêle. Aucune publication n'est envoyée."
    ),
    "admin.planning.publish": "Publier",
    "admin.planning.publish_help": (
        "Publier le brouillon vers le poêle (admin confirmé)."
    ),
    "admin.planning.publish_consequence": (
        "Une seule publication est envoyée au poêle. En cas de refus ou de "
        "timeout, le poêle garde l'ancien programme ; aucun renvoi automatique."
    ),
    "admin.planning.publish_disabled_note": (
        "Publication désactivée : le flag admin_planning, les gates M4 et le "
        "mode hors observation (autorité esp) sont requis."
    ),
    "admin.planning.draft_saved": "Brouillon enregistré (non appliqué).",
    "admin.planning.adopted": "Programme du poêle adopté dans le brouillon.",
    "admin.planning.published": "Programme accepté par le poêle.",
    "admin.planning.not_confirmed": (
        "Non confirmé — le poêle garde l'ancien programme. "
        "Aucun renvoi automatique."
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
        "Refusé : programme illisible — ancien programme conservé"
    ),
    "admin.planning.reject.duplicate_key": (
        "Refusé : clé JSON dupliquée — ancien programme conservé"
    ),
    "admin.planning.reject.unknown_field": (
        "Refusé : champ inconnu — ancien programme conservé"
    ),
    "admin.planning.reject.unsupported_version": (
        "Refusé : version de programme non supportée — ancien programme conservé"
    ),
    "admin.planning.reject.missing_field": (
        "Refusé : champ manquant — ancien programme conservé"
    ),
    "admin.planning.reject.invalid_type": (
        "Refusé : type de champ invalide — ancien programme conservé"
    ),
    "admin.planning.reject.slot_count": (
        "Refusé : 2 créneaux requis — ancien programme conservé"
    ),
    "admin.planning.reject.slot_id": (
        "Refusé : identifiants de créneaux invalides — ancien programme conservé"
    ),
    "admin.planning.reject.time_format": (
        "Refusé : format d'heure invalide — ancien programme conservé"
    ),
    "admin.planning.reject.zero_length": (
        "Refusé : créneau de durée nulle — ancien programme conservé"
    ),
    "admin.planning.reject.overlap": (
        "Refusé : chevauchement — ancien programme conservé"
    ),
    "admin.planning.reject.boundary_dst_gap": (
        "Refusé : borne 02:00–02:59 interdite — ancien programme conservé"
    ),
    "admin.planning.reject.unsafe_ignition_time": (
        "Refusé : début Jour hors 04:00–12:00 — ancien programme conservé"
    ),
    "admin.planning.reject.temperature_range": (
        "Refusé : température hors 17–23 °C — ancien programme conservé"
    ),
    "admin.planning.reject.temperature_step": (
        "Refusé : température hors pas de 1 °C — ancien programme conservé"
    ),
    "admin.planning.reject.outside_mode": (
        "Refusé : mode hors créneau invalide — ancien programme conservé"
    ),
    "admin.planning.reject.payload_too_large": "Refusé : programme trop grand",
    "admin.planning.reject.schedule_too_large": "Refusé : programme trop grand",
    "admin.planning.reject.write_in_flight": (
        "Refusé : écriture en cours — réessayez"
    ),
    "admin.planning.reject.busy": "Refusé : écriture en cours — réessayez",
    "admin.planning.reject.store_failed": (
        "Refusé : stockage poêle — ancien programme conservé"
    ),
    "admin.planning.reject.authority": (
        "Refusé : autorité — ancien programme conservé"
    ),
    "admin.planning.reject.safe": (
        "Refusé : mode safe — ancien programme conservé"
    ),
    "admin.planning.reject.rejected": (
        "Refusé : programme refusé — ancien programme conservé"
    ),
    "admin.planning.reject.schedule_state_invalid": (
        "Refusé : planning du poêle invalide ou absent."
    ),
    "admin.planning.reject.no_schedule_draft": (
        "Refusé : aucun brouillon de planning."
    ),
    "admin.planning.reject.observe_read_only": (
        "Refusé : mode observation (aucune écriture)."
    ),
    "admin.planning.reject.shadow_read_only": (
        "Refusé : autorité shadow (aucune écriture)."
    ),
    "admin.planning.reject.authority_not_esp": (
        "Refusé : autorité non ESP."
    ),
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
    "admin.planning.reject.maintenance_active": "Refusé : maintenance active.",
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
    "admin.planning.reject.publish_failed": "Refusé : publication impossible.",
    "admin.planning.reject.schedule_draft_save_failed": (
        "Refusé : enregistrement du brouillon impossible."
    ),
    "admin.planning.reject.command_uncertain_locked": (
        "Refusé : commande précédente non confirmée — aucune publication envoyée."
    ),
    "admin.planning.reject.role_forbidden": (
        "Refusé : action réservée à l'administrateur."
    ),
    "admin.planning.reject.authority_ha": "Refusé : autorité HA non supportée.",
    "admin.planning.reject.invalid_params": "Refusé : paramètres invalides.",
    "admin.planning.reject.unknown_action": "Refusé : action inconnue.",
    "admin.planning.reject.generic": (
        "Refusé : programme refusé — ancien programme conservé."
    ),
}

EN: Dict[str, str] = {
    # ---------------------------------------------------------------- parent
    "parent.title": "Heating",
    "parent.subtitle": "Information screen",
    "parent.remote_reminder": (
        "If in doubt or if this screen does not respond, use the stove remote "
        "control or call your son."
    ),
    "parent.contact_reminder": (
        "If in doubt, call {contact}. Otherwise use the stove remote control."
    ),
    "parent.actions.stop_only_banner": "Only stop is available.",
    "parent.actions.degraded_banner": (
        "Some controls are unavailable — use the remote control."
    ),
    "parent.actions.contract_locked": (
        "Feature not available — use the remote control"
    ),
    "parent.label.state": "Heating status",
    "parent.label.target": "Wanted temperature",
    "parent.label.room": "Room temperature",
    "parent.label.until": "Until",
    "parent.label.messages": "Good to know",
    "parent.actions.title": "Controls",
    "parent.actions.disabled_note": "Unavailable — use the remote control",
    "parent.actions.readonly_banner": (
        "Information screen: no control is available here."
    ),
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
    "parent.state.safety": (
        "Heating stopped for safety. It will not restart by itself."
    ),
    "parent.state.safety_call": (
        "Heating stopped for safety. It will not restart by itself. "
        "Use the remote control or call …"
    ),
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
    "parent.messages.security": (
        "Heating stopped for safety. It will not restart by itself. "
        "Use the remote control or call …"
    ),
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
    "parent.action.manual_help": (
        "Continuous heating at the chosen temperature, without a schedule."
    ),
    "parent.action.manual_temperature": "Wanted temperature in manual mode",
    "parent.action.manual_apply": "Set the temperature",
    "parent.action.return_program": "Return to schedule",
    "parent.action.return_program_help": (
        "Heating follows the schedule again."
    ),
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
    "parent.status.stop_confirmed": (
        "Heating stopped — it will not restart by itself."
    ),
    "parent.status.stop_unconfirmed": "Stop requested, not confirmed yet…",
    "parent.status.sending": "Request sent…",
    "parent.status.sent": "Command sent.",
    "parent.status.not_confirmed": (
        "Command not confirmed. Heating keeps its current setting."
    ),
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
    "parent.confirm.resume_consequence": (
        "Heating follows the schedule again."
    ),
    "parent.confirm.turn_on_consequence": "Heating follows the schedule.",
    "parent.confirm.manual_consequence": (
        "Continuous heating at the chosen temperature, without a schedule."
    ),
    "parent.confirm.return_program_consequence": (
        "Heating follows the schedule again."
    ),
    "parent.confirm.enable_program_consequence": (
        "The schedule resumes its times."
    ),
    "parent.confirm.disable_program_consequence": "The schedule is paused.",
    # ----------------------------------------------------------------- admin
    "admin.title": "Heating — Administration",
    "admin.readonly": "Read only — no command is sent.",
    "admin.tab.diagnostic": "Diagnostics",
    "admin.tab.planning": "Schedule",
    "admin.tab.security": "Security",
    "admin.diag.title": "Diagnostics",
    "admin.diag.bridge": "Bridge",
    "admin.diag.bridge_online": "Bridge online",
    "admin.diag.stove_reachable": "Stove reachable",
    "admin.diag.freshness": "Freshness",
    "admin.diag.heartbeat_age_s": "Heartbeat age (s)",
    "admin.diag.authority": "Authority",
    "admin.diag.time_valid": "Time valid",
    "admin.diag.planner_state": "Planner state",
    "admin.diag.last_result": "Last result",
    "admin.diag.active_alerts": "Active alerts",
    "admin.diag.no_active_alerts": "No active alert.",
    "admin.diag.alert_ack": "acknowledged",
    "admin.diag.alert_open": "open",
    "admin.diag.raw_states": "Retained raw states",
    "admin.diag.raw_states_note": (
        "Retained raw states and the bounded journal are included in the "
        "diagnostics download (one click, secrets redacted)."
    ),
    "admin.diag.journal": "Bounded journal",
    "admin.diag.download": "Download diagnostics",
    "admin.diag.download_url": "/api/diagnostics/config_entry/{entry_id}",
    "admin.diag.yes": "Yes",
    "admin.diag.no": "No",
    "admin.diag.unknown": "Unknown",
    "admin.diag.none": "None",
    "admin.planning.title": "Schedule",
    "admin.planning.status": "Schedule status",
    "admin.planning.hash": "Schedule hash",
    "admin.planning.valid": "Schedule valid",
    "admin.planning.accepted_at": "Accepted at",
    "admin.planning.next_action": "Next action",
    "admin.planning.active_slot": "Active slot",
    "admin.planning.schedule_state": "Schedule state (schedule/state)",
    "admin.planning.readonly_note": (
        "Local draft editing and adoption are available in observation/shadow; "
        "no automatic publication."
    ),
    "admin.planning.no_edit": (
        "Schedule publication disabled: admin_planning flag, M4 gates and "
        "non-observation mode are required."
    ),
    "admin.security.title": "Security (read only)",
    "admin.security.title_active": "Security",
    "admin.security.active_note": (
        "Active capability — 1 publication per confirmed action, no retry."
    ),
    "admin.security.active_capabilities": "Active capabilities",
    "admin.security.publication_active": (
        "1 publication per confirmed action, no retry"
    ),
    "admin.security.authority": "Retained authority",
    "admin.security.authority_shadow": "Observation (shadow) — no write",
    "admin.security.flags": "Capabilities",
    "admin.security.observe": "Observation mode",
    "admin.security.observe_locked": "Locked true",
    "admin.security.auto_ignite": "Automatic ignition (auto_ignite)",
    "admin.security.auto_ignite_locked": "Locked false",
    "admin.security.auto_ignite_reason": (
        "Locked: auto_ignite=true is forbidden before M5 gates."
    ),
    "admin.security.auto_ignite_capability": (
        "Firmware-announced capability"
    ),
    "admin.security.auto_ignite_u1": "U1 resolved (firmware)",
    "admin.security.auto_ignite_kill_switch": "Emergency kill-switch",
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
        "No retroactive or immediate ignition on enable; firmware counter "
        "≤ 1/day (read-only)."
    ),
    "admin.security.auto_ignite_m5_note": (
        "M5 unlock is test-only offline: admin service + strong two-step "
        "confirmation; never active live."
    ),
    "admin.security.lock_auto_ignite": (
        "Automatic ignition — locked until M5 (G-S3a, G-S3, U1, firmware "
        "capability)"
    ),
    "admin.security.maintenance": "Maintenance",
    "admin.security.maintenance_note": (
        "Local admin mode — never affects stop."
    ),
    "admin.security.safe": "Safe mode",
    "admin.security.locked_capabilities": "Locked capabilities",
    "admin.security.lock_parent_actions": "Parent actions — locked until M3",
    "admin.security.lock_admin_planning": "Admin schedule editing — locked until M4",
    "admin.security.lock_safe_reset_admin": "Admin safe / reset — locked until M3",
    "admin.security.parent_actions_active": "Parent actions — active",
    "admin.security.admin_actions_active": "Admin safe / reset — active",
    "admin.security.admin_planning_active": "Admin schedule editing — active",
    "admin.security.auto_ignite_active": "Automatic ignition — effective",
    "admin.security.alert_section": "Alerts",
    "admin.security.no_secret": "No URL or secret displayed.",
    "admin.security.publication": "MQTT publication",
    "admin.security.publication_none": "None (0 publish guaranteed)",
    "admin.security.ack_note": "Admin acknowledgement via local service, 0 publish.",
    "admin.security.actions_title": "Admin actions",
    "admin.security.actions_locked": (
        "Actions locked: M3 gates not ready or observation mode active."
    ),
    "admin.security.actions_enabled": (
        "Admin actions available (M3 gates simulated)."
    ),
    "admin.security.gates_locked": (
        "M3 gates locked — no command will be sent."
    ),
    "admin.security.gates_ready": "M3 gates ready.",
    "admin.action.safe_on": "Enable safe",
    "admin.action.safe_off": "Disable safe",
    "admin.action.reset_alarm": "Reset alarm",
    "admin.action.reset_cause": "Reset cause",
    "admin.action.reset_cause_required": "Provide a non-empty cause.",
    "admin.action.authority_mode": "Authority mode",
    "admin.action.authority_shadow": "Observation (shadow)",
    "admin.action.authority_esp": "ESP",
    "admin.action.authority_apply": "Change authority",
    "admin.action.sync_time": "Sync time",
    "admin.action.maintenance_on": "Enable maintenance",
    "admin.action.maintenance_off": "Disable maintenance",
    "admin.action.reload_diagnostics": "Reload diagnostics",
    "admin.action.confirm": "Confirm",
    "admin.action.cancel": "Cancel",
    "admin.action.confirm_question": "Confirm \"{action}\"?",
    "admin.action.confirm_help": "Press Confirm to validate.",
    "admin.action.auto_ignite_locked": (
        "Automatic ignition locked (never active live)."
    ),
    "admin.action.planning_locked": (
        "Schedule publication disabled: admin_planning flag, M4 gates and "
        "non-observation mode are required."
    ),
    "admin.action.planning_publish": "Publish schedule",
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
    "admin.dialog.consequence": "Consequence",
    "admin.action.reset_cause_help": "Describe why the alarm is being reset.",
    "admin.action.authority_help": (
        "Observation writes nothing; ESP allows commands when all conditions "
        "are met."
    ),
    "admin.action.sync_epoch": "Timestamp to sync (epoch)",
    "admin.action.sync_epoch_help": (
        "Seconds since 1970-01-01 (1600000000 to 4102444800)."
    ),
    "admin.action.sync_epoch_invalid": (
        "Invalid timestamp (1600000000 to 4102444800)."
    ),
    "admin.confirm.safe_on_consequence": (
        "Safe mode will be enabled: only Stop and safe remain possible."
    ),
    "admin.confirm.safe_off_consequence": "Safe mode will be disabled.",
    "admin.confirm.reset_alarm_consequence": (
        "The cause will be logged and the alarm will be reset."
    ),
    "admin.confirm.authority_consequence": (
        "The retained authority will change for this bridge (auto ignition "
        "forced off)."
    ),
    "admin.confirm.sync_time_consequence": (
        "The bridge time will be synced with the provided timestamp."
    ),
    "admin.confirm.maintenance_on_consequence": (
        "Local maintenance will be enabled (Stop always remains possible)."
    ),
    "admin.confirm.maintenance_off_consequence": (
        "Local maintenance will be disabled."
    ),
    "admin.confirm.reload_diagnostics_consequence": (
        "Diagnostics will be reloaded (local, no publication)."
    ),
    # ------------------------------------------------------- planning M4
    "admin.planning.editor_title": "Schedule editor (local draft)",
    "admin.planning.esp_title": "Stove schedule (schedule/state)",
    "admin.planning.draft_title": "Local draft (not applied)",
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
    "admin.planning.fallback_temperature": "Outside-slot temperature (°C)",
    "admin.planning.outside": "Outside mode",
    "admin.planning.temperature_help": "Between 17 and 23 °C, step 1 °C.",
    "admin.planning.outside_eco_note": "Outside slots: eco only.",
    "admin.planning.dst_note": (
        "02:00–02:59 boundaries are refused (DST / summer time transition)."
    ),
    "admin.planning.hole_note": (
        "A gap between slots uses the fallback temperature; a gap is allowed."
    ),
    "admin.planning.preview_title": "24 h preview",
    "admin.planning.preview_note": "Preview of the draft over 24 hours.",
    "admin.planning.preview_none": "No preview available.",
    "admin.planning.diff_title": "Stove → draft diff",
    "admin.planning.diff_none": "No difference with the stove.",
    "admin.planning.diff_esp_missing": "Stove schedule missing or invalid.",
    "admin.planning.diff_line": "{slot} {field}: {before} → {after}",
    "admin.planning.divergence_banner": (
        "Unapplied changes — the draft differs from the stove."
    ),
    "admin.planning.draft_hash": "Draft hash",
    "admin.planning.draft_updated": "Draft updated",
    "admin.planning.esp_hash": "Stove hash",
    "admin.planning.no_draft": "No local draft.",
    "admin.planning.valid_status": "Draft valid",
    "admin.planning.invalid_status": "Draft invalid",
    "admin.planning.errors_title": "Fix before saving/publishing",
    "admin.planning.save_draft": "Save draft",
    "admin.planning.save_draft_help": "Saves the draft locally (no publication).",
    "admin.planning.adopt": "Adopt stove",
    "admin.planning.adopt_help": (
        "Copies the stove schedule into the draft (no publication)."
    ),
    "admin.planning.adopt_consequence": (
        "The draft will be replaced by the schedule currently accepted by the "
        "stove. No publication is sent."
    ),
    "admin.planning.publish": "Publish",
    "admin.planning.publish_help": "Publish the draft to the stove (confirmed admin).",
    "admin.planning.publish_consequence": (
        "A single publication is sent to the stove. On rejection or timeout, "
        "the stove keeps the previous schedule; no automatic resend."
    ),
    "admin.planning.publish_disabled_note": (
        "Publication disabled: the admin_planning flag, M4 gates and "
        "non-observation mode (esp authority) are required."
    ),
    "admin.planning.draft_saved": "Draft saved (not applied).",
    "admin.planning.adopted": "Stove schedule adopted into the draft.",
    "admin.planning.published": "Schedule accepted by the stove.",
    "admin.planning.not_confirmed": (
        "Not confirmed — the stove keeps the previous schedule. "
        "No automatic resend."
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
        "Refused: unreadable schedule — previous schedule kept"
    ),
    "admin.planning.reject.duplicate_key": (
        "Refused: duplicate JSON key — previous schedule kept"
    ),
    "admin.planning.reject.unknown_field": (
        "Refused: unknown field — previous schedule kept"
    ),
    "admin.planning.reject.unsupported_version": (
        "Refused: unsupported schedule version — previous schedule kept"
    ),
    "admin.planning.reject.missing_field": (
        "Refused: missing field — previous schedule kept"
    ),
    "admin.planning.reject.invalid_type": (
        "Refused: invalid field type — previous schedule kept"
    ),
    "admin.planning.reject.slot_count": (
        "Refused: 2 slots required — previous schedule kept"
    ),
    "admin.planning.reject.slot_id": (
        "Refused: invalid slot ids — previous schedule kept"
    ),
    "admin.planning.reject.time_format": (
        "Refused: invalid time format — previous schedule kept"
    ),
    "admin.planning.reject.zero_length": (
        "Refused: zero-length slot — previous schedule kept"
    ),
    "admin.planning.reject.overlap": "Refused: overlap — previous schedule kept",
    "admin.planning.reject.boundary_dst_gap": (
        "Refused: 02:00–02:59 boundary forbidden — previous schedule kept"
    ),
    "admin.planning.reject.unsafe_ignition_time": (
        "Refused: Day start outside 04:00–12:00 — previous schedule kept"
    ),
    "admin.planning.reject.temperature_range": (
        "Refused: temperature outside 17–23 °C — previous schedule kept"
    ),
    "admin.planning.reject.temperature_step": (
        "Refused: temperature must be a 1 °C step — previous schedule kept"
    ),
    "admin.planning.reject.outside_mode": (
        "Refused: invalid outside mode — previous schedule kept"
    ),
    "admin.planning.reject.payload_too_large": "Refused: schedule too large",
    "admin.planning.reject.schedule_too_large": "Refused: schedule too large",
    "admin.planning.reject.write_in_flight": (
        "Refused: write in progress — try again"
    ),
    "admin.planning.reject.busy": "Refused: write in progress — try again",
    "admin.planning.reject.store_failed": (
        "Refused: stove storage — previous schedule kept"
    ),
    "admin.planning.reject.authority": (
        "Refused: authority — previous schedule kept"
    ),
    "admin.planning.reject.safe": "Refused: safe mode — previous schedule kept",
    "admin.planning.reject.rejected": (
        "Refused: schedule rejected — previous schedule kept"
    ),
    "admin.planning.reject.schedule_state_invalid": (
        "Refused: stove schedule invalid or missing."
    ),
    "admin.planning.reject.no_schedule_draft": (
        "Refused: no schedule draft."
    ),
    "admin.planning.reject.observe_read_only": (
        "Refused: observation mode (read-only)."
    ),
    "admin.planning.reject.shadow_read_only": (
        "Refused: shadow authority (read-only)."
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
    "admin.planning.reject.planner_busy": "Refused: planner busy.",
    "admin.planning.reject.maintenance_active": "Refused: maintenance active.",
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
        "Refused: previous command not confirmed — nothing sent."
    ),
    "admin.planning.reject.role_forbidden": (
        "Refused: administrator action required."
    ),
    "admin.planning.reject.authority_ha": "Refused: HA authority not supported.",
    "admin.planning.reject.invalid_params": "Refused: invalid parameters.",
    "admin.planning.reject.unknown_action": "Refused: unknown action.",
    "admin.planning.reject.generic": (
        "Refused: schedule rejected — previous schedule kept."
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
        "unavailable": PARENT_MESSAGE_UNAVAILABLE,
    },
    "en": {
        "unreachable": "Cannot reach heating. Use the remote control.",
        "security": (
            "Heating stopped for safety. It will not restart by itself. "
            "Use the remote control or call …"
        ),
        "stale": "Information not up to date",
        "unavailable": "Unavailable — use the remote control",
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
    "PANEL_STRINGS",
    "PARENT_MESSAGES",
    "PARENT_MESSAGE_SECURITY",
    "PARENT_MESSAGE_STALE",
    "PARENT_MESSAGE_UNAVAILABLE",
    "PARENT_MESSAGE_UNREACHABLE",
    "get_strings",
    "js_strings_object",
    "parity_violations",
    "parent_text_violations",
]
