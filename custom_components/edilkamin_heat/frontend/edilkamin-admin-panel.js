/*
 * Edilkamin Heat — admin panel (v0.6.0 v5 port, M3 actions + M4 schedule editor gated).
 * require_admin=True. Tabs: Diagnostic / Planning / Security.
 * Built on Home Assistant UI kit elements (ha-card, ha-icon, ha-button,
 * ha-alert, ha-dialog, ha-form, ha-selector, ha-expansion-panel) plus built-in
 * Lovelace cards loaded via window.loadCardHelpers(). No external plugin, CDN
 * or network dependency.
 * Strings are an exact embedded copy of ui_strings.PANEL_STRINGS admin keys.
 * Draft save / adopt / publish require a two-step dialog confirmation where
 * required; publish is disabled unless admin_planning_enabled === true plus
 * fresh valid data. Actions only call the edilkamin_heat admin service
 * allowlist inside the single service dispatcher.
 */
const EDILKAMIN_STRINGS = {
  "fr": {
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
    "admin.diag.section_raw": "Journal et diagnostics",
    "admin.diag.section_raw_secondary": "200 entrées maximum",
    "admin.diag.section_technical": "Détails techniques",
    "admin.planning.title": "Planning",
    "admin.planning.status": "Statut du planning",
    "admin.planning.hash": "Hash du planning",
    "admin.planning.valid": "Planning valide",
    "admin.planning.accepted_at": "Accepté le",
    "admin.planning.next_action": "Prochaine action",
    "admin.planning.active_slot": "Créneau actif",
    "admin.planning.schedule_state": "État planning (schedule/state)",
    "admin.planning.readonly_note": "Brouillon local modifiable. Aucune publication automatique.",
    "admin.planning.no_edit": "Publication désactivée — conditions d'écriture non réunies.",
    "admin.planning.publish_disabled_note": "Publication désactivée — conditions d'écriture non réunies.",
    "admin.planning.publish_disabled_detail": "Publication du planning désactivée : flag admin_planning, gates M4 et mode hors observation (autorité esp) requis.",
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
    "admin.security.auto_ignite_reason_detail": "Verrouillé : l'allumage automatique n'est jamais actif en production.",
    "admin.security.capabilities_summary": "{active} actives · {locked} verrouillées",
    "admin.security.auto_ignite_capability": "Capacité annoncée par le firmware",
    "admin.security.auto_ignite_u1": "U1 résolu (firmware)",
    "admin.security.auto_ignite_kill_switch": "Coupure d'urgence",
    "admin.security.auto_ignite_kill_switch_active": "Active — demandes futures bloquées ; firmware encore à confirmer",
    "admin.security.auto_ignite_kill_switch_confirmed_false": "Active — demandes futures bloquées ; firmware confirmé faux",
    "admin.security.auto_ignite_current": "Firmware actuel (autorité)",
    "admin.security.auto_ignite_effective": "Effectif / autorisé par l'intégration",
    "admin.security.auto_ignite_fresh": "Preuve fraîche",
    "admin.security.auto_ignite_diag": "Diagnostic firmware (capacité/U1) frais",
    "admin.security.auto_ignite_state_on": "activé",
    "admin.security.auto_ignite_state_off": "désactivé",
    "admin.security.auto_ignite_state_stale": "non confirmé / périmé",
    "admin.security.auto_ignite_kill_switch_inactive": "Inactive",
    "admin.security.auto_ignite_no_retroactive": "Aucun allumage immédiat ou rétroactif ; plafond 1/jour.",
    "admin.security.auto_ignite_m5_note": "Réservé aux tests hors ligne ; jamais actif en production.",
    "admin.security.lock_auto_ignite": "Allumage automatique — verrouillé",
    "admin.security.maintenance": "Maintenance",
    "admin.security.maintenance_note": "Mode local admin — n'affecte jamais Arrêter.",
    "admin.security.safe": "Mode sécurité",
    "admin.security.locked_capabilities": "Capacités verrouillées",
    "admin.security.lock_parent_actions": "Actions parent — verrouillé jusqu'à M3",
    "admin.security.lock_admin_planning": "Édition planning admin — verrouillée jusqu'à M4",
    "admin.security.lock_safe_reset_admin": "Safe / reset admin — verrouillé jusqu'à M3",
    "admin.security.parent_actions_active": "Actions parent — actives",
    "admin.security.admin_actions_active": "Safe / reset admin — actifs",
    "admin.security.admin_planning_active": "Édition planning admin — active",
    "admin.security.auto_ignite_active": "Allumage automatique — effectif",
    "admin.security.alert_section": "Alertes",
    "admin.security.no_secret": "Secrets masqués dans le fichier.",
    "admin.security.publication": "Publication et journal",
    "admin.security.publication_none": "Aucune écriture",
    "admin.security.ack_note": "Acquittement local, sans envoi.",
    "admin.security.actions_title": "Actions",
    "admin.security.actions_locked": "Commandes désactivées en lecture seule",
    "admin.security.actions_enabled": "Actions disponibles",
    "admin.security.gates_locked": "Actions admin verrouillées",
    "admin.security.gates_ready": "Actions admin disponibles",
    "admin.security.group_emergency": "Urgence",
    "admin.security.group_clock": "Horloge et maintenance",
    "admin.security.reason_conditions": "Conditions non réunies",
    "admin.action.safe_on": "Activer le mode sécurité",
    "admin.action.safe_off": "Désactiver le mode sécurité",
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
    "admin.action.auto_ignite_locked": "Allumage automatique verrouillé",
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
    "admin.chart.unavailable": "Graphiques indisponibles : cartes ou entités Home Assistant non disponibles.",
    "admin.chart.no_data": "Aucune température disponible pour ce pont.",
    "admin.dialog.title": "Confirmation",
    "admin.action.reset_cause_help": "Raison de la réinitialisation",
    "admin.action.authority_help": "Observation : aucune écriture. ESP : commandes autorisées selon les conditions.",
    "admin.action.sync_epoch": "Horodatage à synchroniser (epoch)",
    "admin.action.sync_epoch_help": "Horodatage Unix (secondes)",
    "admin.action.sync_epoch_invalid": "Horodatage invalide (1600000000 à 4102444800).",
    "admin.confirm.safe_on_consequence": "Le mode sécurité sera activé. Arrêter le chauffage et quitter ce mode restent possibles.",
    "admin.confirm.safe_off_consequence": "Le mode sécurité sera désactivé.",
    "admin.confirm.reset_alarm_consequence": "La cause sera journalisée et l'alarme réinitialisée.",
    "admin.confirm.authority_consequence": "L'autorité change pour ce pont. L'allumage automatique reste désactivé.",
    "admin.confirm.sync_time_consequence": "L'heure du pont sera synchronisée sur l'horodatage fourni.",
    "admin.confirm.maintenance_on_consequence": "Maintenance activée. Arrêter reste toujours possible.",
    "admin.confirm.maintenance_off_consequence": "Maintenance désactivée.",
    "admin.confirm.reload_diagnostics_consequence": "Les diagnostics seront rechargés localement. Aucun envoi.",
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
    "admin.planning.fallback_temperature": "Température hors créneau (°C)",
    "admin.planning.outside": "Mode hors créneau",
    "admin.planning.temperature_help": "17–23 °C, pas de 1 °C",
    "admin.planning.outside_eco_note": "Hors créneau : eco uniquement.",
    "admin.planning.dst_note": "Les bornes 02:00–02:59 sont refusées (changement d'heure / heure d'été).",
    "admin.planning.hole_note": "Un trou entre les créneaux utilise la température hors créneau (fallback) ; le trou est autorisé.",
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
    "admin.planning.save_consequence": "Le brouillon est enregistré localement. Aucun envoi.",
    "admin.planning.save_title": "Enregistrer le brouillon ?",
    "admin.planning.adopt": "Adopter le poêle",
    "admin.planning.adopt_consequence": "Le brouillon reprend le programme du poêle. Aucun envoi.",
    "admin.planning.publish": "Publier",
    "admin.planning.publish_consequence": "Un seul envoi vers le poêle. En cas de refus ou de délai dépassé, l'ancien programme reste actif.",
    "admin.planning.draft_saved": "Brouillon enregistré (non appliqué).",
    "admin.planning.adopted": "Programme du poêle adopté dans le brouillon.",
    "admin.planning.published": "Programme accepté par le poêle.",
    "admin.planning.not_confirmed": "Non confirmé. Le poêle garde l'ancien programme.",
    "admin.planning.draft_save_failed": "Enregistrement du brouillon impossible.",
    "admin.planning.esp_invalid": "Planning du poêle invalide.",
    "admin.planning.err.time_format": "Format attendu : 07:00.",
    "admin.planning.err.dst_gap": "Les horaires de 02:00 à 02:59 sont indisponibles (changement d'heure).",
    "admin.planning.err.zero_length": "Le début et la fin du Jour ne peuvent pas être identiques.",
    "admin.planning.err.unsafe_ignition_time": "Le Jour doit commencer entre 4 h et 12 h.",
    "admin.planning.err.overlap": "Chevauchement des créneaux.",
    "admin.planning.err.temperature_range": "Température hors 17–23 °C.",
    "admin.planning.err.temperature_step": "Température hors pas de 1 °C.",
    "admin.planning.err.outside_mode": "Mode hors créneau invalide (eco uniquement).",
    "admin.planning.err.invalid_schedule": "Planning invalide.",
    "admin.planning.reject.invalid_json": "Refusé : programme illisible. Ancien programme conservé.",
    "admin.planning.reject.duplicate_key": "Refusé : clé JSON dupliquée. Ancien programme conservé.",
    "admin.planning.reject.unknown_field": "Refusé : champ inconnu. Ancien programme conservé.",
    "admin.planning.reject.unsupported_version": "Refusé : version non supportée. Ancien programme conservé.",
    "admin.planning.reject.missing_field": "Refusé : champ manquant. Ancien programme conservé.",
    "admin.planning.reject.invalid_type": "Refusé : type de champ invalide. Ancien programme conservé.",
    "admin.planning.reject.slot_count": "Refusé : 2 créneaux requis. Ancien programme conservé.",
    "admin.planning.reject.slot_id": "Refusé : identifiants de créneaux invalides. Ancien programme conservé.",
    "admin.planning.reject.time_format": "Refusé : format d'heure invalide. Ancien programme conservé.",
    "admin.planning.reject.zero_length": "Refusé : créneau de durée nulle. Ancien programme conservé.",
    "admin.planning.reject.overlap": "Refusé : chevauchement. Ancien programme conservé.",
    "admin.planning.reject.boundary_dst_gap": "Refusé : borne 02:00–02:59 interdite. Ancien programme conservé.",
    "admin.planning.reject.unsafe_ignition_time": "Refusé : début Jour hors 04:00–12:00. Ancien programme conservé.",
    "admin.planning.reject.temperature_range": "Refusé : température hors 17–23 °C. Ancien programme conservé.",
    "admin.planning.reject.temperature_step": "Refusé : température hors pas de 1 °C. Ancien programme conservé.",
    "admin.planning.reject.outside_mode": "Refusé : mode hors créneau invalide. Ancien programme conservé.",
    "admin.planning.reject.payload_too_large": "Refusé : programme trop grand.",
    "admin.planning.reject.schedule_too_large": "Refusé : programme trop grand.",
    "admin.planning.reject.write_in_flight": "Refusé : écriture en cours. Réessayez.",
    "admin.planning.reject.busy": "Refusé : écriture en cours. Réessayez.",
    "admin.planning.reject.store_failed": "Refusé : stockage poêle. Ancien programme conservé.",
    "admin.planning.reject.authority": "Refusé : autorité. Ancien programme conservé.",
    "admin.planning.reject.safe": "Refusé : mode safe. Ancien programme conservé.",
    "admin.planning.reject.rejected": "Refusé : programme refusé. Ancien programme conservé.",
    "admin.planning.reject.schedule_state_invalid": "Refusé : planning du poêle invalide ou absent.",
    "admin.planning.reject.no_schedule_draft": "Refusé : aucun brouillon de planning.",
    "admin.planning.reject.observe_read_only": "Refusé : mode observation, aucune écriture.",
    "admin.planning.reject.shadow_read_only": "Refusé : autorité shadow, aucune écriture.",
    "admin.planning.reject.authority_not_esp": "Refusé : autorité non ESP.",
    "admin.planning.reject.capability_locked_until_gates": "Refusé : gates M3 non levées.",
    "admin.planning.reject.capability_locked_until_m4": "Refusé : gates M4 non levées.",
    "admin.planning.reject.capability_locked_until_m3": "Refusé : gates M3 non levées.",
    "admin.planning.reject.capability_disabled": "Refusé : capacité admin_planning désactivée.",
    "admin.planning.reject.confirm_required": "Refusé : confirmation explicite requise.",
    "admin.planning.reject.command_in_flight": "Refusé : commande en cours.",
    "admin.planning.reject.planner_busy": "Refusé : écriture en cours.",
    "admin.planning.reject.maintenance_active": "Refusé : maintenance active.",
    "admin.planning.reject.safe_active": "Refusé : mode safe actif.",
    "admin.planning.reject.alarm_active": "Refusé : alarme active.",
    "admin.planning.reject.uncertain": "Refusé : état incertain.",
    "admin.planning.reject.suspended": "Refusé : planner suspendu.",
    "admin.planning.reject.bridge_offline": "Refusé : pont hors ligne.",
    "admin.planning.reject.stale_state": "Refusé : état périmé.",
    "admin.planning.reject.stove_unreachable": "Refusé : poêle injoignable.",
    "admin.planning.reject.publisher_unavailable": "Refusé : publication impossible.",
    "admin.planning.reject.publish_failed": "Refusé : publication impossible.",
    "admin.planning.reject.schedule_draft_save_failed": "Refusé : enregistrement du brouillon impossible.",
    "admin.planning.reject.command_uncertain_locked": "Refusé : commande précédente non confirmée.",
    "admin.planning.reject.role_forbidden": "Refusé : action réservée à l'administrateur.",
    "admin.planning.reject.authority_ha": "Refusé : autorité HA non supportée.",
    "admin.planning.reject.invalid_params": "Refusé : paramètres invalides.",
    "admin.planning.reject.unknown_action": "Refusé : action inconnue.",
    "admin.planning.reject.generic": "Refusé : programme refusé. Ancien programme conservé.",
    "admin.status.observation_none": "Observation · aucune commande",
    "admin.status.refusal_generic": "Commande refusée.",
    "admin.connectivity.offline": "Hors-ligne",
    "admin.connectivity.offline_detail": "Le pont ne répond pas. Le chauffage garde son dernier réglage.",
    "admin.connectivity.degraded": "Poêle injoignable",
    "admin.connectivity.degraded_detail": "Le pont fonctionne, mais le poêle ne répond pas.",
    "admin.connectivity.stale": "Périmé",
    "admin.connectivity.stale_detail": "Les informations ne sont pas à jour.",
    "admin.diag.stove": "Poêle",
    "admin.diag.information": "Informations",
    "admin.diag.clock": "Horloge",
    "admin.diag.bridge_online_value": "En ligne",
    "admin.diag.bridge_offline_value": "Hors ligne",
    "admin.diag.stove_reachable_value": "Joignable",
    "admin.diag.stove_unreachable_value": "Injoignable",
    "admin.diag.fresh_value": "À jour",
    "admin.diag.stale_value": "Pas à jour",
    "admin.diag.clock_ok": "Synchronisée",
    "admin.diag.clock_invalid": "Invalide",
    "admin.diag.authority_shadow_value": "Observation",
    "admin.diag.authority_esp_value": "ESP",
    "admin.diag.integration_version": "Version de l'intégration",
    "admin.diag.bridge_id": "Identifiant du pont",
    "admin.diag.entry_id": "Identifiant de l'entrée",
    "admin.diag.topics": "Topics",
    "admin.diag.gates": "Gates",
    "admin.diag.firmware": "Firmware",
    "admin.planning.save_short": "Enregistrer",
    "admin.planning.adopt_stove": "Reprendre le programme du poêle",
    "admin.planning.observe_pill": "Affichage seul · Observation",
    "admin.planning.observe_note": "Vous pouvez préparer un brouillon local. La publication est désactivée en observation.",
    "admin.planning.world_now": "Chauffe maintenant",
    "admin.planning.world_now_sub": "Programme publié, en lecture.",
    "admin.planning.world_program": "Programme",
    "admin.planning.day_start_handle": "Début du Jour",
    "admin.planning.day_end_handle": "Fin du Jour",
    "admin.planning.night_linked": "Heures liées au Jour : {range}",
    "admin.planning.adjust_note": "Nuit ajustée à {range}",
    "admin.planning.restore": "Rétablir",
    "admin.planning.aria.day_dec": "Baisser la température du Jour de 1 °C",
    "admin.planning.aria.day_inc": "Monter la température du Jour de 1 °C",
    "admin.planning.aria.night_dec": "Baisser la température de la Nuit de 1 °C",
    "admin.planning.aria.night_inc": "Monter la température de la Nuit de 1 °C",
    "admin.planning.aria.day_temp": "Température du Jour : {temp} degrés",
    "admin.planning.aria.night_temp": "Température de la Nuit : {temp} degrés",
    "admin.planning.aria.day_start": "Début du Jour, format 24 heures, exemple 07:00",
    "admin.planning.aria.day_end": "Fin du Jour, format 24 heures, exemple 21:00",
    "admin.planning.limit_reached": "Limite atteinte : {temp} °C.",
    "admin.planning.pill.up_to_date": "À jour",
    "admin.planning.pill.modified": "Modifié",
    "admin.planning.pill.draft": "Brouillon",
    "admin.planning.pill.published": "Publié",
    "admin.planning.pill.sending": "Envoi…",
    "admin.planning.pill.awaiting": "Attente…",
    "admin.planning.pill.refused": "Refusé",
    "admin.planning.pill.timeout": "Délai dépassé",
    "admin.planning.state.up_to_date": "À jour avec le poêle.",
    "admin.planning.state.modified": "Modifications non enregistrées.",
    "admin.planning.state.draft": "Brouillon enregistré · à publier.",
    "admin.planning.state.published": "Publication confirmée par le poêle.",
    "admin.planning.state.sending": "Envoi au poêle…",
    "admin.planning.state.awaiting": "En attente de confirmation du poêle…",
    "admin.planning.state.refused": "Le poêle a refusé le programme. L'ancien programme reste actif.",
    "admin.planning.state.timeout": "Le poêle n'a pas confirmé à temps. L'ancien programme reste actif.",
    "admin.planning.draft_saved_at": "Brouillon enregistré à {time} · sur cet appareil, pas encore sur le poêle.",
    "admin.planning.draft_saved_observe": "Brouillon local enregistré.",
    "admin.planning.adopted_stove": "Programme du poêle repris dans le brouillon.",
    "admin.planning.publish_title": "Publier le programme ?",
    "admin.planning.adopt_title": "Reprendre le programme du poêle ?",
    "admin.planning.publish_disabled_observe": "Publication désactivée en observation. Votre brouillon est conservé.",
    "admin.planning.publish_disabled_offline": "Publication impossible hors-ligne. Votre brouillon est conservé.",
    "admin.planning.publish_disabled_stale": "Publication impossible : les informations ne sont pas à jour.",
    "admin.planning.publish_disabled_stove": "Publication impossible : le poêle ne répond pas. Votre brouillon est conservé.",
    "admin.planning.publish_disabled_invalid": "Corrigez les erreurs avant de publier.",
    "admin.planning.retry": "Réessayer",
    "admin.planning.check_stove": "Vérifier l'état du poêle",
    "admin.planning.error_summary_one": "1 horaire à corriger avant d'enregistrer.",
    "admin.planning.error_summary_many": "{count} horaires à corriger avant d'enregistrer.",
    "admin.planning.goto_field": "Aller au champ",
    "admin.planning.shortcut_0159": "Choisir 01:59",
    "admin.planning.shortcut_0300": "Choisir 03:00",
    "admin.planning.err.time_required": "Aucune heure saisie.",
    "admin.planning.rule_two_periods": "Deux périodes seulement : Jour et Nuit.",
    "admin.planning.rule_full_day": "Jour et Nuit couvrent 24 h sans interruption. Modifier une période ajuste l'autre.",
    "admin.planning.rule_bounds": "Le Jour commence entre 4 h et 12 h. Températures : 17 à 23 °C, par pas de 1 °C.",
    "admin.planning.rule_outside": "Hors programme : Éco, 17 °C.",
    "admin.planning.rule_dst": "Entre 2 h et 3 h, l'horaire est indisponible (changement d'heure).",
    "admin.planning.rule_not_empty": "Une période ne peut pas être vide.",
    "admin.planning.rule_save": "Enregistrer garde un brouillon local. Publier envoie le programme au poêle, qui confirme.",
    "admin.planning.legend_day": "Jour",
    "admin.planning.legend_night": "Nuit",
    "admin.planning.legend_ghost": "Programme du poêle",
    "admin.planning.legend_now": "Maintenant",
    "admin.planning.preview_incomplete": "Complétez les horaires pour afficher l'aperçu.",
    "admin.planning.preview_aria": "Planning sur 24 heures. Jour {dayTemp} degrés de {dayStart} à {dayEnd} ; Nuit {nightTemp} degrés de {dayEnd} à {dayStart}.",
    "admin.planning.diff_none_body": "Le brouillon correspond au programme du poêle.",
    "admin.planning.tech_accepted_unix": "Accepté le (Unix secondes)",
    "admin.planning.tech_publication": "Publication",
    "admin.planning.tech_reason": "Raison",
    "admin.planning.unavailable_none": "Programme indisponible.",
    "admin.planning.unavailable_stale": "Informations pas à jour : programme indisponible.",
    "admin.planning.unavailable_offline": "Hors-ligne : programme indisponible.",
    "admin.planning.unavailable_invalid": "Programme du poêle invalide ou absent.",
    "admin.planning.draft_local_only": "Brouillon local (le programme du poêle n'est pas affiché).",
    "admin.planning.stale_note": "Les informations ne sont pas à jour. Le programme du poêle n'est pas affiché.",
    "admin.security.capabilities_title": "Capacités",
    "admin.security.cap_parent": "Actions parent",
    "admin.security.cap_publication": "Publication du planning",
    "admin.security.cap_emergency": "Actions d'urgence",
    "admin.security.cap_auto": "Allumage automatique",
    "admin.security.state_allowed": "Autorisées",
    "admin.security.state_locked": "Verrouillées",
    "admin.security.state_publication_allowed": "Autorisée",
    "admin.security.state_publication_locked": "Verrouillée",
    "admin.security.auto_ignite_unavailable": "Indisponible",
    "admin.security.auto_ignite_count": "Compteur du jour",
    "admin.security.auto_ignite_count_value": "{count} / {max}",
    "admin.security.auto_ignite_max": "Plafond",
    "admin.security.auto_ignite_max_value": "1 par jour",
    "admin.security.commands_disabled": "Commandes désactivées",
    "admin.security.obs_note": "Commandes désactivées en observation (lecture seule). Toutes les actions restent verrouillées.",
    "admin.security.unlock_note": "Pour déverrouiller : passez l'autorité sur ESP ci-dessous, ou demandez à l'administrateur du pont.",
    "admin.security.actions_enabled_note": "1 envoi par action confirmée.",
    "admin.security.reason_observation": "Indisponible en observation",
    "admin.security.publication_status_idle": "Aucune commande envoyée",
    "admin.security.publication_status_confirmed": "Confirmée par le poêle",
    "admin.security.publication_status_refused": "Refusée par le poêle",
    "admin.security.publication_status_timeout": "Délai dépassé",
    "admin.security.publication_status_sending": "Envoi au poêle…",
    "admin.security.publication_status_awaiting": "En attente de confirmation",
    "admin.action.sync_epoch_preview": "Date correspondante : {date}",
    "admin.action.sync_epoch_preview_none": "Date non calculable."
  },
  "en": {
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
    "admin.diag.section_raw": "Journal and diagnostics",
    "admin.diag.section_raw_secondary": "200 entries maximum",
    "admin.diag.section_technical": "Technical details",
    "admin.planning.title": "Schedule",
    "admin.planning.status": "Schedule status",
    "admin.planning.hash": "Schedule hash",
    "admin.planning.valid": "Schedule valid",
    "admin.planning.accepted_at": "Accepted at",
    "admin.planning.next_action": "Next action",
    "admin.planning.active_slot": "Active slot",
    "admin.planning.schedule_state": "Schedule state (schedule/state)",
    "admin.planning.readonly_note": "Local draft editable. No automatic publication.",
    "admin.planning.no_edit": "Publication disabled — write conditions not met.",
    "admin.planning.publish_disabled_note": "Publication disabled — write conditions not met.",
    "admin.planning.publish_disabled_detail": "Schedule publication disabled: admin_planning flag, M4 gates and non-observation mode (esp authority) required.",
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
    "admin.security.auto_ignite_reason_detail": "Locked: automatic ignition is never active in production.",
    "admin.security.capabilities_summary": "{active} active · {locked} locked",
    "admin.security.auto_ignite_capability": "Firmware-announced capability",
    "admin.security.auto_ignite_u1": "U1 resolved (firmware)",
    "admin.security.auto_ignite_kill_switch": "Emergency cut-off",
    "admin.security.auto_ignite_kill_switch_active": "Active — future commands blocked; firmware still to confirm",
    "admin.security.auto_ignite_kill_switch_confirmed_false": "Active — future commands blocked; firmware confirmed false",
    "admin.security.auto_ignite_current": "Current firmware (authority)",
    "admin.security.auto_ignite_effective": "Effective / integration-authorised",
    "admin.security.auto_ignite_fresh": "Fresh proof",
    "admin.security.auto_ignite_diag": "Firmware diagnostic (capability/U1) fresh",
    "admin.security.auto_ignite_state_on": "enabled",
    "admin.security.auto_ignite_state_off": "disabled",
    "admin.security.auto_ignite_state_stale": "unconfirmed / stale",
    "admin.security.auto_ignite_kill_switch_inactive": "Inactive",
    "admin.security.auto_ignite_no_retroactive": "No immediate or retroactive ignition; limit 1/day.",
    "admin.security.auto_ignite_m5_note": "Offline tests only; never active in production.",
    "admin.security.lock_auto_ignite": "Automatic ignition — locked",
    "admin.security.maintenance": "Maintenance",
    "admin.security.maintenance_note": "Local admin mode — never affects stop.",
    "admin.security.safe": "Safety mode",
    "admin.security.locked_capabilities": "Locked capabilities",
    "admin.security.lock_parent_actions": "Parent actions — locked until M3",
    "admin.security.lock_admin_planning": "Admin schedule editing — locked until M4",
    "admin.security.lock_safe_reset_admin": "Admin safe / reset — locked until M3",
    "admin.security.parent_actions_active": "Parent actions — active",
    "admin.security.admin_actions_active": "Admin safe / reset — active",
    "admin.security.admin_planning_active": "Admin schedule editing — active",
    "admin.security.auto_ignite_active": "Automatic ignition — effective",
    "admin.security.alert_section": "Alerts",
    "admin.security.no_secret": "Secrets masked in the file.",
    "admin.security.publication": "Publication and journal",
    "admin.security.publication_none": "No write",
    "admin.security.ack_note": "Local acknowledgement, no send.",
    "admin.security.actions_title": "Actions",
    "admin.security.actions_locked": "Commands disabled in read only",
    "admin.security.actions_enabled": "Actions available",
    "admin.security.gates_locked": "Admin actions locked",
    "admin.security.gates_ready": "Admin actions available",
    "admin.security.group_emergency": "Emergency",
    "admin.security.group_clock": "Clock and maintenance",
    "admin.security.reason_conditions": "Conditions not met",
    "admin.action.safe_on": "Enable safety mode",
    "admin.action.safe_off": "Disable safety mode",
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
    "admin.chart.unavailable": "Charts unavailable: Home Assistant cards or entities not available.",
    "admin.chart.no_data": "No temperature available for this bridge.",
    "admin.dialog.title": "Confirmation",
    "admin.action.reset_cause_help": "Reset reason",
    "admin.action.authority_help": "Observation: no write. ESP: commands allowed when conditions are met.",
    "admin.action.sync_epoch": "Timestamp to sync (epoch)",
    "admin.action.sync_epoch_help": "Unix timestamp (seconds)",
    "admin.action.sync_epoch_invalid": "Invalid timestamp (1600000000 to 4102444800).",
    "admin.confirm.safe_on_consequence": "Safety mode will be enabled. Stopping heating and leaving this mode remain possible.",
    "admin.confirm.safe_off_consequence": "Safety mode will be disabled.",
    "admin.confirm.reset_alarm_consequence": "The cause will be logged and the alarm reset.",
    "admin.confirm.authority_consequence": "Authority changes for this bridge. Automatic ignition stays disabled.",
    "admin.confirm.sync_time_consequence": "The bridge clock will be synced to the provided timestamp.",
    "admin.confirm.maintenance_on_consequence": "Maintenance enabled. Stop is always possible.",
    "admin.confirm.maintenance_off_consequence": "Maintenance disabled.",
    "admin.confirm.reload_diagnostics_consequence": "Diagnostics will be reloaded locally. No send.",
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
    "admin.planning.fallback_temperature": "Outside-slot temperature (°C)",
    "admin.planning.outside": "Outside mode",
    "admin.planning.temperature_help": "17–23 °C, step 1 °C",
    "admin.planning.outside_eco_note": "Outside slots: eco only.",
    "admin.planning.dst_note": "02:00–02:59 boundaries are refused (DST / summer time transition).",
    "admin.planning.hole_note": "A gap between slots uses the fallback temperature; a gap is allowed.",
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
    "admin.planning.save_consequence": "The draft is saved locally. Nothing is sent.",
    "admin.planning.save_title": "Save the draft?",
    "admin.planning.adopt": "Adopt stove",
    "admin.planning.adopt_consequence": "The draft takes the stove schedule. No send.",
    "admin.planning.publish": "Publish",
    "admin.planning.publish_consequence": "One send to the stove. On refusal or timeout, the previous schedule stays active.",
    "admin.planning.draft_saved": "Draft saved (not applied).",
    "admin.planning.adopted": "Stove schedule adopted into the draft.",
    "admin.planning.published": "Schedule accepted by the stove.",
    "admin.planning.not_confirmed": "Not confirmed. The stove keeps the previous schedule.",
    "admin.planning.draft_save_failed": "Draft save failed.",
    "admin.planning.esp_invalid": "Stove schedule invalid.",
    "admin.planning.err.time_format": "Expected format: 07:00.",
    "admin.planning.err.dst_gap": "Times from 02:00 to 02:59 are unavailable (daylight saving change).",
    "admin.planning.err.zero_length": "Day start and end cannot be the same.",
    "admin.planning.err.unsafe_ignition_time": "Day must start between 4 h and 12 h.",
    "admin.planning.err.overlap": "Slot overlap.",
    "admin.planning.err.temperature_range": "Temperature outside 17–23 °C.",
    "admin.planning.err.temperature_step": "Temperature must be a 1 °C step.",
    "admin.planning.err.outside_mode": "Invalid outside mode (eco only).",
    "admin.planning.err.invalid_schedule": "Invalid schedule.",
    "admin.planning.reject.invalid_json": "Refused: unreadable schedule. Previous schedule kept.",
    "admin.planning.reject.duplicate_key": "Refused: duplicate JSON key. Previous schedule kept.",
    "admin.planning.reject.unknown_field": "Refused: unknown field. Previous schedule kept.",
    "admin.planning.reject.unsupported_version": "Refused: unsupported version. Previous schedule kept.",
    "admin.planning.reject.missing_field": "Refused: missing field. Previous schedule kept.",
    "admin.planning.reject.invalid_type": "Refused: invalid field type. Previous schedule kept.",
    "admin.planning.reject.slot_count": "Refused: 2 slots required. Previous schedule kept.",
    "admin.planning.reject.slot_id": "Refused: invalid slot ids. Previous schedule kept.",
    "admin.planning.reject.time_format": "Refused: invalid time format. Previous schedule kept.",
    "admin.planning.reject.zero_length": "Refused: zero-length slot. Previous schedule kept.",
    "admin.planning.reject.overlap": "Refused: overlap. Previous schedule kept.",
    "admin.planning.reject.boundary_dst_gap": "Refused: 02:00–02:59 boundary forbidden. Previous schedule kept.",
    "admin.planning.reject.unsafe_ignition_time": "Refused: Day start outside 04:00–12:00. Previous schedule kept.",
    "admin.planning.reject.temperature_range": "Refused: temperature outside 17–23 °C. Previous schedule kept.",
    "admin.planning.reject.temperature_step": "Refused: temperature not on 1 °C step. Previous schedule kept.",
    "admin.planning.reject.outside_mode": "Refused: invalid outside mode. Previous schedule kept.",
    "admin.planning.reject.payload_too_large": "Refused: schedule too large.",
    "admin.planning.reject.schedule_too_large": "Refused: schedule too large.",
    "admin.planning.reject.write_in_flight": "Refused: write in progress. Try again.",
    "admin.planning.reject.busy": "Refused: write in progress. Try again.",
    "admin.planning.reject.store_failed": "Refused: stove storage. Previous schedule kept.",
    "admin.planning.reject.authority": "Refused: authority. Previous schedule kept.",
    "admin.planning.reject.safe": "Refused: safe mode. Previous schedule kept.",
    "admin.planning.reject.rejected": "Refused: schedule rejected. Previous schedule kept.",
    "admin.planning.reject.schedule_state_invalid": "Refused: stove schedule invalid or missing.",
    "admin.planning.reject.no_schedule_draft": "Refused: no schedule draft.",
    "admin.planning.reject.observe_read_only": "Refused: observation mode, no write.",
    "admin.planning.reject.shadow_read_only": "Refused: shadow authority, no write.",
    "admin.planning.reject.authority_not_esp": "Refused: authority is not ESP.",
    "admin.planning.reject.capability_locked_until_gates": "Refused: M3 gates not ready.",
    "admin.planning.reject.capability_locked_until_m4": "Refused: M4 gates not ready.",
    "admin.planning.reject.capability_locked_until_m3": "Refused: M3 gates not ready.",
    "admin.planning.reject.capability_disabled": "Refused: admin_planning capability disabled.",
    "admin.planning.reject.confirm_required": "Refused: explicit confirmation required.",
    "admin.planning.reject.command_in_flight": "Refused: command already in flight.",
    "admin.planning.reject.planner_busy": "Refused: write in progress.",
    "admin.planning.reject.maintenance_active": "Refused: maintenance active.",
    "admin.planning.reject.safe_active": "Refused: safe mode active.",
    "admin.planning.reject.alarm_active": "Refused: alarm active.",
    "admin.planning.reject.uncertain": "Refused: uncertain state.",
    "admin.planning.reject.suspended": "Refused: planner suspended.",
    "admin.planning.reject.bridge_offline": "Refused: bridge offline.",
    "admin.planning.reject.stale_state": "Refused: stale state.",
    "admin.planning.reject.stove_unreachable": "Refused: stove unreachable.",
    "admin.planning.reject.publisher_unavailable": "Refused: publication failed.",
    "admin.planning.reject.publish_failed": "Refused: publication failed.",
    "admin.planning.reject.schedule_draft_save_failed": "Refused: draft save failed.",
    "admin.planning.reject.command_uncertain_locked": "Refused: previous command not confirmed.",
    "admin.planning.reject.role_forbidden": "Refused: administrator action required.",
    "admin.planning.reject.authority_ha": "Refused: HA authority not supported.",
    "admin.planning.reject.invalid_params": "Refused: invalid parameters.",
    "admin.planning.reject.unknown_action": "Refused: unknown action.",
    "admin.planning.reject.generic": "Refused: schedule rejected. Previous schedule kept.",
    "admin.status.observation_none": "Observation · no command",
    "admin.status.refusal_generic": "Command refused.",
    "admin.connectivity.offline": "Offline",
    "admin.connectivity.offline_detail": "The bridge is not responding. Heating keeps its last setting.",
    "admin.connectivity.degraded": "Stove unreachable",
    "admin.connectivity.degraded_detail": "The bridge works, but the stove is not responding.",
    "admin.connectivity.stale": "Stale",
    "admin.connectivity.stale_detail": "Information is not up to date.",
    "admin.diag.stove": "Stove",
    "admin.diag.information": "Information",
    "admin.diag.clock": "Clock",
    "admin.diag.bridge_online_value": "Online",
    "admin.diag.bridge_offline_value": "Offline",
    "admin.diag.stove_reachable_value": "Reachable",
    "admin.diag.stove_unreachable_value": "Unreachable",
    "admin.diag.fresh_value": "Up to date",
    "admin.diag.stale_value": "Not up to date",
    "admin.diag.clock_ok": "Synchronised",
    "admin.diag.clock_invalid": "Invalid",
    "admin.diag.authority_shadow_value": "Observation",
    "admin.diag.authority_esp_value": "ESP",
    "admin.diag.integration_version": "Integration version",
    "admin.diag.bridge_id": "Bridge identifier",
    "admin.diag.entry_id": "Entry identifier",
    "admin.diag.topics": "Topics",
    "admin.diag.gates": "Gates",
    "admin.diag.firmware": "Firmware",
    "admin.planning.save_short": "Save",
    "admin.planning.adopt_stove": "Take the stove schedule",
    "admin.planning.observe_pill": "Display only · Observation",
    "admin.planning.observe_note": "You can prepare a local draft. Publication is disabled in observation.",
    "admin.planning.world_now": "Heating now",
    "admin.planning.world_now_sub": "Published schedule, read only.",
    "admin.planning.world_program": "Schedule",
    "admin.planning.day_start_handle": "Day start",
    "admin.planning.day_end_handle": "Day end",
    "admin.planning.night_linked": "Times linked to Day: {range}",
    "admin.planning.adjust_note": "Night adjusted to {range}",
    "admin.planning.restore": "Restore",
    "admin.planning.aria.day_dec": "Lower Day temperature by 1 °C",
    "admin.planning.aria.day_inc": "Raise Day temperature by 1 °C",
    "admin.planning.aria.night_dec": "Lower Night temperature by 1 °C",
    "admin.planning.aria.night_inc": "Raise Night temperature by 1 °C",
    "admin.planning.aria.day_temp": "Day temperature: {temp} degrees",
    "admin.planning.aria.night_temp": "Night temperature: {temp} degrees",
    "admin.planning.aria.day_start": "Day start, 24-hour format, example 07:00",
    "admin.planning.aria.day_end": "Day end, 24-hour format, example 21:00",
    "admin.planning.limit_reached": "Limit reached: {temp} °C.",
    "admin.planning.pill.up_to_date": "Up to date",
    "admin.planning.pill.modified": "Modified",
    "admin.planning.pill.draft": "Draft",
    "admin.planning.pill.published": "Published",
    "admin.planning.pill.sending": "Sending…",
    "admin.planning.pill.awaiting": "Waiting…",
    "admin.planning.pill.refused": "Refused",
    "admin.planning.pill.timeout": "Timed out",
    "admin.planning.state.up_to_date": "Up to date with the stove.",
    "admin.planning.state.modified": "Unsaved changes.",
    "admin.planning.state.draft": "Draft saved · to publish.",
    "admin.planning.state.published": "Publication confirmed by the stove.",
    "admin.planning.state.sending": "Sending to the stove…",
    "admin.planning.state.awaiting": "Waiting for confirmation from the stove…",
    "admin.planning.state.refused": "The stove refused the schedule. The previous schedule stays active.",
    "admin.planning.state.timeout": "The stove did not confirm in time. The previous schedule stays active.",
    "admin.planning.draft_saved_at": "Draft saved at {time} · on this device, not yet on the stove.",
    "admin.planning.draft_saved_observe": "Local draft saved.",
    "admin.planning.adopted_stove": "Stove schedule taken into the draft.",
    "admin.planning.publish_title": "Publish the schedule?",
    "admin.planning.adopt_title": "Take the stove schedule?",
    "admin.planning.publish_disabled_observe": "Publication disabled in observation. Your draft is kept.",
    "admin.planning.publish_disabled_offline": "Publication impossible offline. Your draft is kept.",
    "admin.planning.publish_disabled_stale": "Publication impossible: information is not up to date.",
    "admin.planning.publish_disabled_stove": "Publication impossible: the stove is not responding. Your draft is kept.",
    "admin.planning.publish_disabled_invalid": "Fix the errors before publishing.",
    "admin.planning.retry": "Try again",
    "admin.planning.check_stove": "Check stove state",
    "admin.planning.error_summary_one": "1 time to fix before saving.",
    "admin.planning.error_summary_many": "{count} times to fix before saving.",
    "admin.planning.goto_field": "Go to field",
    "admin.planning.shortcut_0159": "Choose 01:59",
    "admin.planning.shortcut_0300": "Choose 03:00",
    "admin.planning.err.time_required": "No time entered.",
    "admin.planning.rule_two_periods": "Two periods only: Day and Night.",
    "admin.planning.rule_full_day": "Day and Night cover 24 h without interruption. Changing one period adjusts the other.",
    "admin.planning.rule_bounds": "Day starts between 4 h and 12 h. Temperatures: 17 to 23 °C, in 1 °C steps.",
    "admin.planning.rule_outside": "Outside the schedule: Eco, 17 °C.",
    "admin.planning.rule_dst": "Between 2 h and 3 h, the time is unavailable (daylight saving change).",
    "admin.planning.rule_not_empty": "A period cannot be empty.",
    "admin.planning.rule_save": "Save keeps a local draft. Publish sends the schedule to the stove, which confirms.",
    "admin.planning.legend_day": "Day",
    "admin.planning.legend_night": "Night",
    "admin.planning.legend_ghost": "Stove schedule",
    "admin.planning.legend_now": "Now",
    "admin.planning.preview_incomplete": "Complete the times to show the preview.",
    "admin.planning.preview_aria": "24-hour schedule. Day {dayTemp} degrees from {dayStart} to {dayEnd}; Night {nightTemp} degrees from {dayEnd} to {dayStart}.",
    "admin.planning.diff_none_body": "The draft matches the stove schedule.",
    "admin.planning.tech_accepted_unix": "Accepted at (Unix seconds)",
    "admin.planning.tech_publication": "Publication",
    "admin.planning.tech_reason": "Reason",
    "admin.planning.unavailable_none": "Schedule unavailable.",
    "admin.planning.unavailable_stale": "Information not up to date: schedule unavailable.",
    "admin.planning.unavailable_offline": "Offline: schedule unavailable.",
    "admin.planning.unavailable_invalid": "Stove schedule invalid or missing.",
    "admin.planning.draft_local_only": "Local draft (stove schedule not shown).",
    "admin.planning.stale_note": "Information is not up to date. The stove schedule is not shown.",
    "admin.security.capabilities_title": "Capabilities",
    "admin.security.cap_parent": "Parent actions",
    "admin.security.cap_publication": "Schedule publication",
    "admin.security.cap_emergency": "Emergency actions",
    "admin.security.cap_auto": "Automatic ignition",
    "admin.security.state_allowed": "Allowed",
    "admin.security.state_locked": "Locked",
    "admin.security.state_publication_allowed": "Allowed",
    "admin.security.state_publication_locked": "Locked",
    "admin.security.auto_ignite_unavailable": "Unavailable",
    "admin.security.auto_ignite_count": "Today's count",
    "admin.security.auto_ignite_count_value": "{count} / {max}",
    "admin.security.auto_ignite_max": "Limit",
    "admin.security.auto_ignite_max_value": "1 per day",
    "admin.security.commands_disabled": "Commands disabled",
    "admin.security.obs_note": "Commands disabled in observation (display only). All actions stay locked.",
    "admin.security.unlock_note": "To unlock: switch authority to ESP below, or ask the bridge administrator.",
    "admin.security.actions_enabled_note": "1 send per confirmed action.",
    "admin.security.reason_observation": "Unavailable in observation",
    "admin.security.publication_status_idle": "No command sent",
    "admin.security.publication_status_confirmed": "Confirmed by the stove",
    "admin.security.publication_status_refused": "Refused by the stove",
    "admin.security.publication_status_timeout": "Timed out",
    "admin.security.publication_status_sending": "Sending to the stove…",
    "admin.security.publication_status_awaiting": "Waiting for confirmation",
    "admin.action.sync_epoch_preview": "Corresponding date: {date}",
    "admin.action.sync_epoch_preview_none": "Date cannot be calculated."
  }
};

const ADMIN_PANEL_SERVICES = [
  "safe",
  "reset_alarm",
  "set_authority",
  "sync_time",
  "set_maintenance",
  "reload_diagnostics",
  "publish_schedule",
  "schedule_save_draft",
  "adopt_schedule",
];

const PLANNING_REJECT_TOKENS = [
  "schedule_state_invalid",
  "command_uncertain_locked",
  "authority_ha",
  "role_forbidden",
  "invalid_params",
  "unknown_action",
  "capability_locked_until_gates",
  "capability_locked_until_m4",
  "capability_locked_until_m3",
  "capability_disabled",
  "unsafe_ignition_time",
  "duplicate_key",
  "unsupported_version",
  "boundary_dst_gap",
  "temperature_range",
  "temperature_step",
  "payload_too_large",
  "schedule_too_large",
  "schedule_draft_save_failed",
  "no_schedule_draft",
  "observe_read_only",
  "shadow_read_only",
  "authority_not_esp",
  "publisher_unavailable",
  "invalid_json",
  "unknown_field",
  "missing_field",
  "invalid_type",
  "confirm_required",
  "command_in_flight",
  "maintenance_active",
  "planner_busy",
  "write_in_flight",
  "stove_unreachable",
  "bridge_offline",
  "store_failed",
  "stale_state",
  "publish_failed",
  "safe_active",
  "alarm_active",
  "authority",
  "slot_count",
  "zero_length",
  "time_format",
  "suspended",
  "uncertain",
  "overlap",
  "outside_mode",
  "rejected",
  "busy",
  "safe",
];

const TEMP_RANGE = { min: 17, max: 23, step: 1 };
const PLANNING_TIME_SELECTOR = { time: {} };

const ADMIN_ACTION_ICONS = {
  safe_on: "mdi:shield-check",
  safe_off: "mdi:shield-off",
  reset_alarm: "mdi:alert",
  authority: "mdi:swap-horizontal",
  sync_time: "mdi:clock-check",
  maintenance_on: "mdi:wrench",
  maintenance_off: "mdi:wrench-off",
  reload_diagnostics: "mdi:refresh",
};

const ADMIN_CONFIRM_CONSEQUENCES = {
  safe: { on: "admin.confirm.safe_on_consequence", off: "admin.confirm.safe_off_consequence" },
  reset_alarm: "admin.confirm.reset_alarm_consequence",
  set_authority: "admin.confirm.authority_consequence",
  sync_time: "admin.confirm.sync_time_consequence",
  set_maintenance: { on: "admin.confirm.maintenance_on_consequence", off: "admin.confirm.maintenance_off_consequence" },
  reload_diagnostics: "admin.confirm.reload_diagnostics_consequence",
};

function adminStrings(lang) {
  const table = (lang || "fr").toLowerCase().startsWith("en")
    ? EDILKAMIN_STRINGS.en
    : EDILKAMIN_STRINGS.fr;
  return table || EDILKAMIN_STRINGS.fr;
}

function escapeHtml(value) {
  return String(value === null || value === undefined ? "" : value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

class EdilkaminAdminPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._panel = null;
    this._config = {};
    this._tab = "diagnostic";
    this._pending = null;
    this._pendingRender = false;
    this._expanded = {};
    this._status = null;
    this._busy = false;
    this._publishPhase = "idle";
    this._planningOutcomeDetail = "";
    this._planningEdit = null;
    this._planningDirty = false;
    this._planningSourceSig = "";
    this._planningEsp = null;
    this._planningAdjust = null;
    this._planningSkipField = null;
    this._planningRefreshTimer = null;
    this._planningSavedAt = null;
    this._formState = { cause: "", authority: "shadow", epoch: null };
    this._cardHelpers = null;
    this._cardHelpersPromise = null;
    this._nativeCards = {};
  }

  set hass(value) {
    this._hass = value;
    this._updateNativeCardHass();
    if (this._pending || this._isUserEditing()) {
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
    if (value && value.config) this._config = value.config;
    if (this._pending || this._isUserEditing()) {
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

  _adminActionsEnabled() {
    return Boolean(this._config && this._config.admin_actions_enabled === true);
  }

  _adminPlanningEnabled() {
    return Boolean(this._config && this._config.admin_planning_enabled === true);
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

  _isObserve() {
    // Fail closed: only a fresh explicit ESP authority proves non-observation.
    const authState = this._findState("authority_mode");
    if (this._isStateFresh(authState)) {
      const auth = String(authState.state).trim().toLowerCase();
      if (auth === "esp") return false;
      if (auth === "shadow" || auth === "ha") return true;
    }
    const obsState = this._findState("observation_mode");
    if (
      this._isStateFresh(obsState) &&
      String(obsState.state).trim().toLowerCase() === "off"
    ) {
      return false;
    }
    return true;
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

  _value(key, fallback) {
    const state = this._findState(key);
    if (!state) return fallback === undefined ? "—" : fallback;
    if (state.state === "unknown" || state.state === "unavailable" || state.state === "") {
      return fallback === undefined ? "—" : fallback;
    }
    return state.state;
  }

  _attrs(key) {
    const state = this._findState(key);
    return (state && state.attributes) || {};
  }

  _row(label, value) {
    return `<tr><th scope="row">${escapeHtml(label)}</th><td>${escapeHtml(value)}</td></tr>`;
  }

  _freshnessInfo() {
    let sawAttr = false;
    let stale = false;
    let fresh = false;
    for (const key of ["schedule_hash", "heating_state", "schedule_status"]) {
      const attrs = this._attrs(key);
      if (typeof attrs.stale === "boolean") {
        sawAttr = true;
        if (attrs.stale === true) stale = true;
        else fresh = true;
      }
      if (typeof attrs.fresh === "boolean") {
        sawAttr = true;
        if (attrs.fresh === false) stale = true;
        else fresh = true;
      }
    }
    return { known: sawAttr, stale: stale, fresh: fresh && !stale };
  }

  _connectivity() {
    const bridgeState = this._findState("bridge_online");
    const bridgeRaw = bridgeState ? String(bridgeState.state).toLowerCase() : "";
    const bridgeKnown = Boolean(
      bridgeState && bridgeRaw !== "" && bridgeRaw !== "unknown" && bridgeRaw !== "unavailable"
    );
    const bridgeOffline = bridgeKnown && (bridgeRaw === "off" || bridgeRaw === "false");
    const stoveState = this._findState("stove_reachable");
    const stoveRaw = stoveState ? String(stoveState.state).toLowerCase() : "";
    const stoveKnown = Boolean(
      stoveState && stoveRaw !== "" && stoveRaw !== "unknown" && stoveRaw !== "unavailable"
    );
    const stoveUnreachable = stoveKnown && (stoveRaw === "off" || stoveRaw === "false");
    const freshInfo = this._freshnessInfo();
    if (bridgeOffline) {
      return {
        id: "offline",
        online: false,
        labelKey: "admin.connectivity.offline",
        detailKey: "admin.connectivity.offline_detail",
      };
    }
    if (stoveUnreachable) {
      return {
        id: "degraded",
        online: false,
        labelKey: "admin.connectivity.degraded",
        detailKey: "admin.connectivity.degraded_detail",
      };
    }
    if (
      !bridgeKnown ||
      bridgeRaw !== "on" && bridgeRaw !== "true" ||
      freshInfo.stale ||
      !freshInfo.known ||
      !freshInfo.fresh
    ) {
      return {
        id: "stale",
        online: false,
        labelKey: "admin.connectivity.stale",
        detailKey: "admin.connectivity.stale_detail",
      };
    }
    return { id: "online", online: true, labelKey: "", detailKey: "" };
  }

  _planningFresh() {
    const conn = this._connectivity();
    if (conn.id !== "online" || conn.online !== true) return false;
    const info = this._freshnessInfo();
    if (!info.known || !info.fresh || info.stale) return false;
    const bridgeState = this._findState("bridge_online");
    if (
      !this._isStateFresh(bridgeState) ||
      String(bridgeState.state).toLowerCase() !== "on"
    ) {
      return false;
    }
    const scheduleState = this._findState("schedule_hash");
    return this._isStateFresh(scheduleState);
  }

  _autoIgniteView() {
    const state = this._findState("auto_ignite");
    const attrs = (state && state.attributes) || {};
    const stateFresh = this._isStateFresh(state);
    const provenance = attrs.diag_provenance;
    const provenanceOk =
      provenance !== null &&
      provenance !== undefined &&
      provenance !== "" &&
      provenance !== false &&
      String(provenance).toLowerCase() !== "none";
    const diagFresh =
      stateFresh && attrs.diag_fresh === true && provenanceOk;
    const rawCurrent =
      attrs.current_firmware_auto_ignite !== undefined
        ? attrs.current_firmware_auto_ignite
        : attrs.auto_ignite_current_firmware;
    const rawCount = Number(attrs.ignition_count_today);
    const rawMax = Number(attrs.max_ignitions_per_day);
    return {
      value: this._value("auto_ignite", "off"),
      locked: true,
      capability:
        diagFresh &&
        attrs.firmware_capability === true &&
        attrs.firmware_capability_announced === true,
      capabilityAnnounced: diagFresh && attrs.firmware_capability_announced === true,
      u1:
        diagFresh &&
        attrs.u1_resolved === true &&
        attrs.u1_resolved_announced === true,
      u1Announced: diagFresh && attrs.u1_resolved_announced === true,
      diagFresh: diagFresh,
      diagProvenance: attrs.diag_provenance ? String(attrs.diag_provenance) : "",
      killSwitch: attrs.kill_switch_active === true,
      killState: attrs.kill_switch_state ? String(attrs.kill_switch_state) : "inactive",
      killConfirmed: attrs.kill_switch_active === true && attrs.kill_switch_firmware_confirmed_false === true,
      current: rawCurrent === true ? true : rawCurrent === false ? false : null,
      currentFresh: diagFresh && attrs.current_firmware_auto_ignite_fresh === true,
      effective: false,
      count: Number.isFinite(rawCount) && rawCount >= 0 ? Math.floor(rawCount) : 0,
      max: Number.isFinite(rawMax) && rawMax >= 1 ? Math.floor(rawMax) : 1,
      lockReason: attrs.lock_reason ? String(attrs.lock_reason) : "",
    };
  }

  _runtimeView() {
    const adminActions = this._adminActionsEnabled();
    const adminPlanning = this._adminPlanningEnabled();
    const parentActions = Boolean(this._config && this._config.parent_actions_enabled === true);
    const autoView = this._autoIgniteView();
    const autoActive = false;
    const anyActive = Boolean(parentActions || adminActions || adminPlanning);
    return {
      adminActions: adminActions,
      adminPlanning: adminPlanning,
      parentActions: parentActions,
      autoView: autoView,
      autoActive: autoActive,
      anyActive: anyActive,
    };
  }

  _statusText(t) {
    if (!this._status) return "";
    const template = t[this._status.key];
    if (!template) return "";
    let text = template;
    if (this._status.reason !== undefined) {
      text = text.replace("{reason}", String(this._status.reason));
    }
    if (this._status.temp !== undefined) {
      text = text.replace("{temp}", String(this._status.temp));
    }
    if (this._status.count !== undefined) {
      text = text.replace("{count}", String(this._status.count));
    }
    if (this._status.time !== undefined) {
      text = text.replace("{time}", String(this._status.time));
    }
    return text;
  }

  _isExpanded(key, defaultOpen) {
    if (this._expanded[key] === undefined) return Boolean(defaultOpen);
    return Boolean(this._expanded[key]);
  }

  _isUserEditing() {
    try {
      const root = this.shadowRoot;
      if (!root) return false;
      const active = root.activeElement;
      if (!active) return false;
      const tag = String(active.tagName || "").toLowerCase();
      if (tag === "input" || tag === "textarea" || tag === "select") return true;
      if (typeof active.closest === "function" && active.closest("ha-form, ha-selector")) {
        return true;
      }
      return active.getAttribute("data-editor") === "planning";
    } catch (err) {
      return false;
    }
  }

  _captureFocus() {
    try {
      const root = this.shadowRoot;
      const active =
        (root && root.activeElement) ||
        (typeof document !== "undefined" && document.activeElement
          ? document.activeElement
          : null);
      if (!active || typeof active.getAttribute !== "function") return null;
      const key = active.getAttribute("data-focus-key");
      if (!key) return null;
      let start = null;
      let end = null;
      try {
        if (typeof active.selectionStart === "number") {
          start = active.selectionStart;
          end = active.selectionEnd;
        }
      } catch (err) {
        start = null;
        end = null;
      }
      return { key: String(key), start: start, end: end };
    } catch (err) {
      return null;
    }
  }

  _restoreFocus(focus) {
    if (!focus || !focus.key || !this.shadowRoot) return;
    try {
      const selector = '[data-focus-key="' + String(focus.key).replace(/"/g, "") + '"]';
      const target = this.shadowRoot.querySelector(selector);
      if (target && typeof target.focus === "function") {
        target.focus();
        if (
          typeof focus.start === "number" &&
          typeof target.setSelectionRange === "function"
        ) {
          try {
            target.setSelectionRange(focus.start, focus.end === null ? focus.start : focus.end);
          } catch (err) {
            // Selection restore is best-effort.
          }
        }
      }
    } catch (err) {
      // Focus restore is best-effort and never breaks state updates.
    }
  }

  _locale() {
    const lang = (this._hass && this._hass.language) || "fr";
    return String(lang).toLowerCase().startsWith("en") ? "en-GB" : "fr-FR";
  }

  _formatDate(value) {
    if (value === null || value === undefined || value === "") return "—";
    let date = null;
    if (typeof value === "number" && Number.isFinite(value)) {
      date = new Date(value > 1e12 ? value : value * 1000);
    } else if (typeof value === "string") {
      const trimmed = value.trim();
      if (!trimmed) return "—";
      if (/^[0-9]+$/.test(trimmed)) {
        const number = Number(trimmed);
        date = new Date(number > 1e12 ? number : number * 1000);
      } else {
        const parsed = Date.parse(trimmed);
        if (Number.isFinite(parsed)) date = new Date(parsed);
      }
    }
    if (!date || !Number.isFinite(date.getTime())) return "—";
    try {
      return new Intl.DateTimeFormat(this._locale(), {
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
        hour12: false,
      }).format(date);
    } catch (err) {
      return "—";
    }
  }

  _toUnixSeconds(value) {
    if (value === null || value === undefined || value === "") return "—";
    let ms = null;
    if (typeof value === "number" && Number.isFinite(value)) {
      ms = value > 1e12 ? value : value * 1000;
    } else if (typeof value === "string") {
      const trimmed = value.trim();
      if (!trimmed) return "—";
      if (/^[0-9]+$/.test(trimmed)) {
        const number = Number(trimmed);
        return String(number > 1e12 ? Math.floor(number / 1000) : Math.floor(number));
      }
      const parsed = Date.parse(trimmed);
      if (Number.isFinite(parsed)) ms = parsed;
    }
    if (ms === null || !Number.isFinite(ms)) return "—";
    return String(Math.floor(ms / 1000));
  }

  _formatClockShort(minute) {
    const safe = Math.max(0, Math.min(1439, Number(minute) || 0));
    return (
      String(Math.floor(safe / 60)).padStart(2, "0") +
      ":" +
      String(safe % 60).padStart(2, "0")
    );
  }

  _formatTempDeg(valueC) {
    const number = Number(valueC);
    if (!Number.isFinite(number)) return "—";
    return (Number.isInteger(number) ? String(number) : number.toFixed(1)) + "°";
  }

  _formatTempC(valueC) {
    const number = Number(valueC);
    if (!Number.isFinite(number)) return "—";
    return (Number.isInteger(number) ? String(number) : number.toFixed(1)) + " °C";
  }

  _normalizeScheduleMapping(value) {
    if (!value || typeof value !== "object" || !Array.isArray(value.slots)) return null;
    if (value.slots.length !== 2) return null;
    const ids = value.slots
      .filter((slot) => slot && typeof slot === "object")
      .map((slot) => String(slot.id || ""));
    if (ids.length !== 2 || !ids.includes("jour") || !ids.includes("nuit")) return null;
    return value;
  }

  _editFromMapping(mapping) {
    const source = this._normalizeScheduleMapping(mapping);
    if (!source) return null;
    const findSlot = (slotId) =>
      source.slots.find((slot) => slot && slot.id === slotId) || null;
    const jour = findSlot("jour");
    const nuit = findSlot("nuit");
    if (!jour || !nuit) return null;
    const fallbackRaw = source.fallback && source.fallback.temperature_dc;
    const fallback = Number(fallbackRaw);
    const jourTempDc = Number(jour.temperature_dc);
    const nuitTempDc = Number(nuit.temperature_dc);
    if (
      !Number.isFinite(fallback) ||
      !Number.isFinite(jourTempDc) ||
      !Number.isFinite(nuitTempDc)
    ) {
      return null;
    }
    const timeText = (value, fallbackText) =>
      typeof value === "string" && value.trim() ? value.trim().slice(0, 5) : fallbackText;
    return {
      jourStart: timeText(jour.start, ""),
      jourEnd: timeText(jour.end, ""),
      jourTemp: jourTempDc / 10,
      nuitTemp: nuitTempDc / 10,
      fallbackTemp: fallback / 10,
    };
  }

  _mappingFromEdit(edit) {
    if (!edit) return null;
    const normalizeTime = (value) => {
      if (typeof value !== "string") return "";
      const trimmed = value.trim();
      const match = trimmed.match(/^([0-9]{1,2}):([0-9]{2})$/);
      if (!match) return trimmed.slice(0, 5);
      const hours = Number(match[1]);
      const minutes = Number(match[2]);
      if (!Number.isFinite(hours) || !Number.isFinite(minutes)) return "";
      if (hours > 23 || minutes > 59) return trimmed.slice(0, 5);
      return String(hours).padStart(2, "0") + ":" + String(minutes).padStart(2, "0");
    };
    const toDc = (value) => {
      const number = Number(value);
      return Number.isFinite(number) ? Math.round(number * 10) : 0;
    };
    const jourStart = normalizeTime(edit.jourStart);
    const jourEnd = normalizeTime(edit.jourEnd);
    if (!jourStart || !jourEnd) return null;
    return {
      version: 1,
      slots: [
        {
          id: "jour",
          start: jourStart,
          end: jourEnd,
          temperature_dc: toDc(edit.jourTemp),
        },
        {
          id: "nuit",
          start: jourEnd,
          end: jourStart,
          temperature_dc: toDc(edit.nuitTemp),
        },
      ],
      fallback: { temperature_dc: toDc(edit.fallbackTemp) },
      outside: "eco",
    };
  }

  _planningSignature(scheduleAttrs, draftMapping, espMapping, fresh) {
    const hashState = this._value("schedule_hash", "");
    return [
      String(scheduleAttrs.draft_hash || ""),
      String(scheduleAttrs.accepted_at || ""),
      String(hashState || ""),
      scheduleAttrs.draft_divergent === true ? "1" : "0",
      scheduleAttrs.valid === true ? "v1" : "v0",
      draftMapping ? "draft" : "no-draft",
      espMapping && fresh ? "esp-fresh" : "esp-stale",
    ].join("|");
  }

  _ensurePlanningState() {
    const scheduleAttrs = this._attrs("schedule_hash");
    const espMapping = this._normalizeScheduleMapping(scheduleAttrs.schedule);
    const draftMapping = this._normalizeScheduleMapping(scheduleAttrs.draft);
    const fresh = this._planningFresh();
    const publishedReady = fresh && scheduleAttrs.valid === true && Boolean(espMapping);
    this._planningEsp = espMapping;
    const signature = this._planningSignature(scheduleAttrs, draftMapping, espMapping, fresh);
    if (!this._planningEdit) {
      if (draftMapping) {
        this._planningEdit = this._editFromMapping(draftMapping);
        this._planningSourceSig = signature;
        this._planningDirty = false;
      } else if (publishedReady && espMapping) {
        this._planningEdit = this._editFromMapping(espMapping);
        this._planningSourceSig = signature;
        this._planningDirty = false;
      }
    } else if (!this._planningDirty && signature !== this._planningSourceSig) {
      if (draftMapping) {
        this._planningEdit = this._editFromMapping(draftMapping);
        this._planningSourceSig = signature;
        this._planningAdjust = null;
      } else if (publishedReady && espMapping) {
        this._planningEdit = this._editFromMapping(espMapping);
        this._planningSourceSig = signature;
        this._planningAdjust = null;
      } else if (!fresh || !espMapping) {
        this._planningEdit = null;
        this._planningSourceSig = signature;
        this._planningAdjust = null;
      } else {
        this._planningSourceSig = signature;
      }
    }
    return this._planningEdit;
  }

  _parsePlanningTime(text) {
    if (typeof text !== "string") return null;
    const match = text.trim().match(/^([0-9]{1,2}):([0-9]{2})$/);
    if (!match) return null;
    const hours = Number(match[1]);
    const minutes = Number(match[2]);
    if (!Number.isFinite(hours) || !Number.isFinite(minutes)) return null;
    if (hours > 23 || minutes > 59) return null;
    return hours * 60 + minutes;
  }

  _planningErrors() {
    const edit = this._planningEdit;
    const fields = {};
    const keys = [];
    if (!edit) return { fields: fields, keys: keys };
    const add = (field, key) => {
      if (!fields[field]) fields[field] = key;
      if (!keys.includes(key)) keys.push(key);
    };
    const skip = this._planningSkipField;
    const timeFields = ["jourStart", "jourEnd"];
    for (const field of timeFields) {
      const raw = String(edit[field] === undefined || edit[field] === null ? "" : edit[field]);
      if (!raw.trim()) {
        if (skip !== field) add(field, "admin.planning.err.time_required");
        continue;
      }
      const complete = /^[0-9]{1,2}:[0-9]{2}$/.test(raw.trim());
      const minute = this._parsePlanningTime(raw);
      if (minute === null) {
        if (skip !== field || complete) add(field, "admin.planning.err.time_format");
        continue;
      }
      if (minute >= 120 && minute <= 179) {
        add(field, "admin.planning.err.dst_gap");
      }
    }
    const startMinute = this._parsePlanningTime(String(edit.jourStart || ""));
    const endMinute = this._parsePlanningTime(String(edit.jourEnd || ""));
    if (startMinute !== null && (startMinute < 240 || startMinute > 720)) {
      add("jourStart", "admin.planning.err.unsafe_ignition_time");
    }
    if (startMinute !== null && endMinute !== null && startMinute === endMinute) {
      add("jourEnd", "admin.planning.err.zero_length");
    }
    for (const pair of [
      ["jourTemp", "dayTemp"],
      ["nuitTemp", "nightTemp"],
      ["fallbackTemp", "fallbackTemp"],
    ]) {
      const temp = Number(edit[pair[0]]);
      if (!Number.isFinite(temp) || temp < TEMP_RANGE.min || temp > TEMP_RANGE.max) {
        add(pair[1], "admin.planning.err.temperature_range");
      } else if (!Number.isInteger(temp)) {
        add(pair[1], "admin.planning.err.temperature_step");
      }
    }
    return { fields: fields, keys: keys };
  }

  _diffSchedules(esp, draft) {
    const left = this._normalizeScheduleMapping(esp);
    const right = this._normalizeScheduleMapping(draft);
    if (!left || !right) return [];
    const changes = [];
    const byId = (mapping, slotId) =>
      mapping.slots.find((slot) => slot && slot.id === slotId) || null;
    const formatTemp = (value) => {
      const number = Number(value);
      return Number.isFinite(number)
        ? (number / 10).toFixed(1) + " °C"
        : String(value);
    };
    for (const slotId of ["jour", "nuit"]) {
      const before = byId(left, slotId);
      const after = byId(right, slotId);
      if (!before || !after) continue;
      for (const field of ["start", "end"]) {
        if (String(before[field]) !== String(after[field])) {
          changes.push({
            slot: slotId,
            field: field,
            before: String(before[field]),
            after: String(after[field]),
          });
        }
      }
      if (before.temperature_dc !== after.temperature_dc) {
        changes.push({
          slot: slotId,
          field: "temperature_dc",
          before: formatTemp(before.temperature_dc),
          after: formatTemp(after.temperature_dc),
        });
      }
    }
    const beforeFallback = left.fallback && left.fallback.temperature_dc;
    const afterFallback = right.fallback && right.fallback.temperature_dc;
    if (beforeFallback !== afterFallback) {
      changes.push({
        slot: "fallback",
        field: "temperature_dc",
        before: formatTemp(beforeFallback),
        after: formatTemp(afterFallback),
      });
    }
    if (String(left.outside) !== String(right.outside)) {
      changes.push({
        slot: "outside",
        field: "outside",
        before: String(left.outside),
        after: String(right.outside),
      });
    }
    return changes;
  }

  _isPlanningDivergent(scheduleAttrs, espMapping, draftMapping) {
    if (scheduleAttrs.draft_divergent === true) return true;
    if (!draftMapping) return false;
    if (!espMapping) return true;
    return this._diffSchedules(espMapping, draftMapping).length > 0;
  }

  _slotLabel(t, slot) {
    const key = "admin.planning.slot." + String(slot || "");
    return t[key] || String(slot || "");
  }

  _fieldLabel(t, field) {
    const key = "admin.planning.field." + String(field || "");
    return t[key] || String(field || "");
  }

  _scheduleSummary(t, mapping) {
    const source = this._normalizeScheduleMapping(mapping);
    if (!source) return "—";
    const parts = [];
    for (const slotId of ["jour", "nuit"]) {
      const slot = source.slots.find((item) => item && item.id === slotId);
      if (!slot) continue;
      parts.push(
        this._slotLabel(t, slotId) +
          " " +
          String(slot.start || "—") +
          "–" +
          String(slot.end || "—") +
          " · " +
          this._formatTempDeg(Number(slot.temperature_dc) / 10)
      );
    }
    return parts.length ? parts.join(" · ") : "—";
  }

  _rejectionText(t, message) {
    const raw = String(message || "").toLowerCase();
    for (const token of PLANNING_REJECT_TOKENS) {
      if (raw.includes(token)) {
        const key = "admin.planning.reject." + token;
        if (t[key]) return t[key];
      }
    }
    if (raw.includes("invalid_schedule")) {
      return t["admin.planning.err.invalid_schedule"];
    }
    if (raw.includes("uncertain") || raw.includes("timeout")) {
      return t["admin.planning.not_confirmed"];
    }
    return t["admin.planning.reject.generic"];
  }

  _planningBusy() {
    return this._publishPhase === "sending" || this._publishPhase === "awaiting";
  }

  _planningStatus(t, info) {
    const phase = this._publishPhase;
    if (phase === "sending") {
      return {
        pill: t["admin.planning.pill.sending"],
        tone: "busy",
        text: t["admin.planning.state.sending"],
      };
    }
    if (phase === "awaiting") {
      return {
        pill: t["admin.planning.pill.awaiting"],
        tone: "busy",
        text: t["admin.planning.state.awaiting"],
      };
    }
    if (phase === "refused") {
      return {
        pill: t["admin.planning.pill.refused"],
        tone: "danger",
        text: t["admin.planning.state.refused"],
      };
    }
    if (phase === "timeout") {
      return {
        pill: t["admin.planning.pill.timeout"],
        tone: "danger",
        text: t["admin.planning.state.timeout"],
      };
    }
    if (!info.edit) {
      let unavailableKey = "admin.planning.unavailable_none";
      if (info.conn.id === "offline") unavailableKey = "admin.planning.unavailable_offline";
      else if (info.conn.id === "stale" || !info.fresh) unavailableKey = "admin.planning.unavailable_stale";
      else if (info.scheduleAttrs.valid === false) unavailableKey = "admin.planning.unavailable_invalid";
      return { pill: "—", tone: "muted", text: t[unavailableKey] };
    }
    if (this._planningDirty) {
      return {
        pill: t["admin.planning.pill.modified"],
        tone: "warn",
        text: t["admin.planning.state.modified"],
      };
    }
    const draftMapping = this._mappingFromEdit(info.edit);
    const differsPublished =
      info.publishedReady &&
      info.espMapping &&
      draftMapping &&
      this._diffSchedules(info.espMapping, draftMapping).length > 0;
    const hasSavedDraft =
      Boolean(this._normalizeScheduleMapping(info.scheduleAttrs.draft)) && differsPublished;
    if (hasSavedDraft || (!info.publishedReady && Boolean(this._normalizeScheduleMapping(info.scheduleAttrs.draft)))) {
      if (this._planningSavedAt) {
        const time = this._formatClockShort(
          new Date(this._planningSavedAt).getHours() * 60 +
            new Date(this._planningSavedAt).getMinutes()
        );
        return {
          pill: t["admin.planning.pill.draft"],
          tone: "warn",
          text: t["admin.planning.draft_saved_at"].replace("{time}", time),
        };
      }
      return {
        pill: t["admin.planning.pill.draft"],
        tone: "warn",
        text: t["admin.planning.state.draft"],
      };
    }
    if (phase === "confirmed") {
      return {
        pill: t["admin.planning.pill.published"],
        tone: "ok",
        text: t["admin.planning.state.published"],
      };
    }
    if (!info.publishedReady) {
      return {
        pill: t["admin.planning.pill.draft"],
        tone: "warn",
        text: t["admin.planning.draft_local_only"],
      };
    }
    return {
      pill: t["admin.planning.pill.up_to_date"],
      tone: "ok",
      text: t["admin.planning.state.up_to_date"],
    };
  }

  _publishReason(t, info) {
    if (info.busy) return "";
    if (info.observe) return t["admin.planning.publish_disabled_observe"];
    if (info.conn.id === "offline") return t["admin.planning.publish_disabled_offline"];
    if (info.conn.id === "stale" || !info.fresh) return t["admin.planning.publish_disabled_stale"];
    if (info.conn.id === "degraded") return t["admin.planning.publish_disabled_stove"];
    if (!info.adminPlanning) {
      return (
        t["admin.planning.publish_disabled_note"] ||
        t["admin.planning.no_edit"] ||
        t["admin.action.planning_locked"]
      );
    }
    if (!info.edit) return t["admin.planning.unavailable_none"];
    if (!info.valid) return t["admin.planning.publish_disabled_invalid"];
    return "";
  }

  _barRanges(startMinute, endMinute) {
    if (startMinute === endMinute) return { day: [[0, 1440]], night: [] };
    const day =
      startMinute < endMinute
        ? [[startMinute, endMinute]]
        : [[startMinute, 1440], [0, endMinute]];
    const night =
      endMinute < startMinute
        ? [[endMinute, startMinute]]
        : [[endMinute, 1440], [0, startMinute]];
    const clean = (ranges) => ranges.filter((range) => range[1] > range[0]);
    return { day: clean(day), night: clean(night) };
  }

  _barSegmentsHtml(ranges, className) {
    return ranges
      .map((range) => {
        const left = (range[0] / 1440) * 100;
        const width = ((range[1] - range[0]) / 1440) * 100;
        return `<span class="${className}" style="left:${left.toFixed(3)}%;width:${width.toFixed(3)}%"></span>`;
      })
      .join("");
  }

  _renderDaybar(t, edit, ghostMapping) {
    const startMinute = this._parsePlanningTime(String(edit.jourStart || ""));
    const endMinute = this._parsePlanningTime(String(edit.jourEnd || ""));
    if (startMinute === null || endMinute === null) {
      return `<p class="help">${escapeHtml(t["admin.planning.preview_incomplete"])}</p>`;
    }
    const ranges = this._barRanges(startMinute, endMinute);
    const ghostRanges = ghostMapping
      ? (() => {
          const jour = ghostMapping.slots.find((slot) => slot && slot.id === "jour");
          if (!jour) return null;
          const gs = this._parsePlanningTime(String(jour.start || ""));
          const ge = this._parsePlanningTime(String(jour.end || ""));
          if (gs === null || ge === null) return null;
          return this._barRanges(gs, ge);
        })()
      : null;
    const now = new Date();
    const nowMinutes = now.getHours() * 60 + now.getMinutes();
    const nowPct = ((nowMinutes / 1440) * 100).toFixed(3);
    const aria = t["admin.planning.preview_aria"]
      .replace("{dayTemp}", String(edit.jourTemp))
      .replace("{dayStart}", this._formatClockShort(startMinute))
      .replace("{dayEnd}", this._formatClockShort(endMinute))
      .replace("{nightTemp}", String(edit.nuitTemp));
    const dayRangesHtml = this._barSegmentsHtml(ranges.day, "daybar-seg daybar-seg--day");
    const nightRangesHtml = this._barSegmentsHtml(ranges.night, "daybar-seg daybar-seg--night");
    const ghostHtml = ghostRanges
      ? this._barSegmentsHtml(ghostRanges.day, "daybar-ghost daybar-ghost--day") +
        this._barSegmentsHtml(ghostRanges.night, "daybar-ghost daybar-ghost--night")
      : "";
    return `<div class="daybar" role="img" aria-label="${escapeHtml(aria)}">
      <div class="daybar-track">
        ${dayRangesHtml}
        ${nightRangesHtml}
        ${ghostHtml}
        <span class="daybar-now" style="left:${nowPct}%"></span>
      </div>
      <div class="daybar-ticks" aria-hidden="true"><span>00:00</span><span>06:00</span><span>12:00</span><span>18:00</span><span>24:00</span></div>
      <ul class="daybar-legend">
        <li><span class="legend-swatch legend-swatch--day"></span>${escapeHtml(t["admin.planning.legend_day"])} ${escapeHtml(this._formatClockShort(startMinute))}–${escapeHtml(this._formatClockShort(endMinute))} · ${escapeHtml(this._formatTempC(edit.jourTemp))}</li>
        <li><span class="legend-swatch legend-swatch--night"></span>${escapeHtml(t["admin.planning.legend_night"])} ${escapeHtml(this._formatClockShort(endMinute))}–${escapeHtml(this._formatClockShort(startMinute))} · ${escapeHtml(this._formatTempC(edit.nuitTemp))}</li>
        ${ghostMapping ? `<li><span class="legend-swatch legend-swatch--ghost"></span>${escapeHtml(t["admin.planning.legend_ghost"])}</li>` : ""}
        <li><span class="legend-swatch legend-swatch--now"></span>${escapeHtml(t["admin.planning.legend_now"])}</li>
      </ul>
    </div>`;
  }

  _renderPlanningDiff(t, espMapping, draftMapping) {
    if (!espMapping) {
      return `<p class="help">${escapeHtml(t["admin.planning.diff_esp_missing"])}</p>`;
    }
    if (!draftMapping) {
      return `<p class="help">${escapeHtml(t["admin.planning.diff_none_body"])}</p>`;
    }
    const changes = this._diffSchedules(espMapping, draftMapping);
    if (!changes.length) {
      return `<p class="help">${escapeHtml(t["admin.planning.diff_none_body"])}</p>`;
    }
    const rows = changes
      .map((change) => {
        const text = t["admin.planning.diff_line"]
          .replace("{slot}", this._slotLabel(t, change.slot))
          .replace("{field}", this._fieldLabel(t, change.field))
          .replace("{before}", String(change.before))
          .replace("{after}", String(change.after));
        return `<li><ha-icon icon="mdi:arrow-right"></ha-icon><span>${escapeHtml(text)}</span></li>`;
      })
      .join("");
    return `<ul class="diff-list">${rows}</ul>`;
  }

  _renderPlanningWarnings(t, errors) {
    if (!errors.keys.length) return "";
    const items = errors.keys
      .map((key) => `<li>${escapeHtml(t[key] || t["admin.planning.err.invalid_schedule"])}</li>`)
      .join("");
    return `<div class="error-summary" role="alert"><ha-icon icon="mdi:alert"></ha-icon><ul>${items}</ul></div>`;
  }

  _renderPlanning(t) {
    const scheduleAttrs = this._attrs("schedule_hash");
    const statusAttrs = this._attrs("schedule_status");
    const draftSensorAttrs = this._attrs("draft_divergent");
    this._ensurePlanningState();
    const edit = this._planningEdit;
    const draftMapping = this._mappingFromEdit(edit);
    const espMapping = this._normalizeScheduleMapping(scheduleAttrs.schedule);
    const storedDraft = this._normalizeScheduleMapping(scheduleAttrs.draft);
    const fresh = this._planningFresh();
    const publishedReady = fresh && scheduleAttrs.valid === true && Boolean(espMapping);
    const conn = this._connectivity();
    const adminPlanning = this._adminPlanningEnabled();
    const observe = this._isObserve();
    const busy = this._planningBusy() || this._busy;
    const errors = this._planningErrors();
    const valid = Boolean(edit) && errors.keys.length === 0;
    const phase = this._publishPhase;
    const status = this._planningStatus(t, {
      edit: edit,
      conn: conn,
      fresh: fresh,
      scheduleAttrs: scheduleAttrs,
      espMapping: espMapping,
      publishedReady: publishedReady,
    });
    const pillClass =
      status.tone === "danger"
        ? "pill pill--danger"
        : status.tone === "warn"
          ? "pill pill--warn"
          : status.tone === "ok"
            ? "pill pill--ok"
            : status.tone === "busy"
              ? "pill pill--busy"
              : "pill pill--muted";
    const observePill = observe
      ? `<span class="pill pill--muted"><ha-icon icon="mdi:eye-outline"></ha-icon><span>${escapeHtml(t["admin.planning.observe_pill"])}</span></span>`
      : "";
    let publishedLines = `<p class="world-line">—</p>`;
    if (publishedReady && espMapping) {
      publishedLines = `<p class="world-line">${escapeHtml(this._scheduleSummary(t, espMapping))}</p>`;
    } else {
      let reasonKey = "admin.planning.unavailable_none";
      if (conn.id === "offline") reasonKey = "admin.planning.unavailable_offline";
      else if (conn.id === "stale" || !fresh) reasonKey = "admin.planning.unavailable_stale";
      else if (scheduleAttrs.valid === false || !espMapping) reasonKey = "admin.planning.unavailable_invalid";
      publishedLines = `<p class="world-line">—</p><p class="help">${escapeHtml(t[reasonKey])}</p>`;
    }
    let programSummary = "—";
    if (edit) {
      programSummary =
        this._slotLabel(t, "jour") +
        " " +
        this._formatTempC(edit.jourTemp) +
        " · " +
        this._slotLabel(t, "nuit") +
        " " +
        this._formatTempC(edit.nuitTemp);
    }
    const staleNote =
      edit && !publishedReady
        ? `<p class="note">${escapeHtml(t["admin.planning.stale_note"])}</p>`
        : "";
    const observeNote = observe
      ? `<p class="note observe-note"><ha-icon icon="mdi:eye-outline"></ha-icon><span>${escapeHtml(t["admin.planning.observe_note"])}</span></p>`
      : "";
    const adjustHtml = this._planningAdjust
      ? `<p class="adjust-note"><ha-icon icon="mdi:information-outline"></ha-icon><span>${escapeHtml(t["admin.planning.adjust_note"].replace("{range}", this._planningAdjust.range))}</span><ha-button type="button" variant="neutral" appearance="plain" size="l" data-planning-action="restore" data-focus-key="planning-restore"><span class="btn-label">${escapeHtml(t["admin.planning.restore"])}</span></ha-button></p>`
      : "";
    const editorHtml = edit
      ? this._renderPlanningEditor(t, edit, errors, busy)
      : `<div class="plan-unavailable"><ha-icon icon="mdi:calendar-remove"></ha-icon><p>${escapeHtml(t["admin.planning.unavailable_none"])}</p></div>`;
    const errorCount = Object.keys(errors.fields).length;
    const summaryText = edit
      ? errorCount === 1
        ? t["admin.planning.error_summary_one"]
        : t["admin.planning.error_summary_many"].replace("{count}", String(errorCount))
      : "";
    const errorSummaryHtml = errorCount
      ? `<div class="plan-error-summary" role="alert"><ha-icon icon="mdi:alert"></ha-icon><span>${escapeHtml(summaryText)}</span><ha-button type="button" variant="neutral" appearance="outlined" size="l" data-planning-action="focus-invalid" data-focus-key="planning-goto-invalid"><span class="btn-label">${escapeHtml(t["admin.planning.goto_field"])}</span></ha-button></div>`
      : "";
    const publishReason = this._publishReason(t, {
      busy: busy,
      observe: observe,
      conn: conn,
      fresh: fresh,
      adminPlanning: adminPlanning,
      edit: edit,
      valid: valid,
    });
    const publishDisabledPart =
      adminPlanning && !publishReason && !busy
        ? ""
        : 'disabled aria-disabled="true" aria-describedby="planning-publish-note"';
    const saveDisabledPart = !edit || busy ? 'disabled aria-disabled="true"' : "";
    const adoptDisabledPart = !publishedReady || !espMapping || busy ? 'disabled aria-disabled="true"' : "";
    const publishNoteHtml = publishReason
      ? `<p class="reason" id="planning-publish-note">${escapeHtml(publishReason)}</p>`
      : `<p class="reason" id="planning-publish-note" hidden></p>`;
    const outcomeHtml =
      phase === "refused" || phase === "timeout"
        ? `<div class="plan-outcome" role="group">${this._planningOutcomeDetail ? `<p class="help">${escapeHtml(this._planningOutcomeDetail)}</p>` : ""}<div class="control-row"><ha-button type="button" variant="neutral" appearance="outlined" size="l" data-planning-action="retry-publish" data-focus-key="planning-retry"><span class="btn-label">${escapeHtml(t["admin.planning.retry"])}</span></ha-button><ha-button type="button" variant="neutral" appearance="plain" size="l" data-planning-action="check-stove" data-focus-key="planning-check-stove"><span class="btn-label">${escapeHtml(t["admin.planning.check_stove"])}</span></ha-button></div></div>`
        : "";
    const rulesBody = `<ul class="rules-list">
      <li>${escapeHtml(t["admin.planning.rule_two_periods"])}</li>
      <li>${escapeHtml(t["admin.planning.rule_full_day"])}</li>
      <li>${escapeHtml(t["admin.planning.rule_bounds"])}</li>
      <li>${escapeHtml(t["admin.planning.rule_outside"])}</li>
      <li>${escapeHtml(t["admin.planning.rule_dst"])}</li>
      <li>${escapeHtml(t["admin.planning.rule_not_empty"])}</li>
      <li>${escapeHtml(t["admin.planning.rule_save"])}</li>
    </ul>
    <ha-selector id="planning-outside" data-planning-selector="outside" data-focus-key="planning-outside" label="${escapeHtml(t["admin.planning.outside"])}"></ha-selector>
    <div class="help">${escapeHtml(t["admin.planning.outside_eco_note"])}</div>`;
    const previewHtml = edit
      ? this._renderDaybar(
          t,
          edit,
          publishedReady && espMapping && draftMapping && this._diffSchedules(espMapping, draftMapping).length > 0
            ? espMapping
            : null
        )
      : `<p class="help">${escapeHtml(t["admin.planning.preview_none"])}</p>`;
    const diffHtml = this._renderPlanningDiff(t, publishedReady ? espMapping : null, draftMapping);
    const diffChanges = publishedReady && espMapping && draftMapping ? this._diffSchedules(espMapping, draftMapping) : [];
    const diffSecondary = publishedReady && espMapping
      ? diffChanges.length
        ? t["admin.planning.diff_count"].replace("{count}", String(diffChanges.length))
        : t["admin.planning.diff_none"]
      : t["admin.planning.diff_esp_missing"];
    const hashEsp = this._value("schedule_hash", "—");
    const acceptedRaw = scheduleAttrs.accepted_at;
    const draftUpdatedRaw =
      draftSensorAttrs.draft_updated_at ||
      scheduleAttrs.draft_updated_at ||
      "";
    const statusValue = statusAttrs.status || this._value("schedule_status", "—");
    const techRows = [
      [t["admin.planning.editor_title"], edit ? t["admin.planning.draft_title"] : "—"],
      [t["admin.planning.status"], statusValue],
      [t["admin.planning.tech_reason"], statusAttrs.reason || scheduleAttrs.reason || "—"],
      [t["admin.planning.hash"], hashEsp],
      [t["admin.planning.draft_hash"], scheduleAttrs.draft_hash || "—"],
      [t["admin.planning.esp_hash"], hashEsp],
      [t["admin.planning.schedule_state"], this._value("schedule_status", "—")],
      [t["admin.planning.valid"], scheduleAttrs.valid === undefined ? "—" : String(scheduleAttrs.valid)],
      [t["admin.planning.accepted_at"], this._formatDate(acceptedRaw)],
      [t["admin.planning.tech_accepted_unix"], this._toUnixSeconds(acceptedRaw)],
      [t["admin.planning.draft_updated"], this._formatDate(draftUpdatedRaw)],
      [t["admin.planning.status"], statusValue],
      [t["admin.planning.next_action"], this._value("next_action", "—")],
      [t["admin.planning.active_slot"], this._value("active_slot", "—")],
      [t["admin.planning.section_technical"], adminPlanning ? t["admin.security.actions_enabled"] : t["admin.planning.publish_disabled_detail"]],
      [t["admin.planning.tech_publication"], phase === "idle" ? t["admin.security.publication_status_idle"] : phase === "confirmed" ? t["admin.security.publication_status_confirmed"] : phase === "refused" ? t["admin.security.publication_status_refused"] : phase === "timeout" ? t["admin.security.publication_status_timeout"] : phase === "sending" ? t["admin.security.publication_status_sending"] : t["admin.security.publication_status_awaiting"]],
    ];
    const techBody = `<table>${techRows.map((row) => this._row(row[0], row[1])).join("")}</table>`;
    const rulesExpanded = this._isExpanded("planning-rules", false);
    const previewExpanded = this._isExpanded("planning-preview", false);
    const diffExpanded = this._isExpanded("planning-diff", false);
    const techExpanded = this._isExpanded("planning-tech", false);
    return `
      <section class="plan-root" data-plan-root data-plan-mode="admin" aria-busy="${busy ? "true" : "false"}">
        <div class="section-head">
          <h3><ha-icon icon="mdi:calendar-clock"></ha-icon> ${escapeHtml(t["admin.planning.title"])}</h3>
          <div class="head-pills">${observePill}<span class="${pillClass}">${escapeHtml(status.pill)}</span></div>
        </div>
        ${staleNote}
        ${observeNote}
        <section class="plan-summary">
          <div class="world">
            <p class="world-label">${escapeHtml(t["admin.planning.world_now"])}</p>
            ${publishedLines}
            <p class="world-sub">${escapeHtml(t["admin.planning.world_now_sub"])}</p>
          </div>
          <div class="world">
            <p class="world-label">${escapeHtml(t["admin.planning.world_program"])}</p>
            <p class="world-line">${escapeHtml(programSummary)}</p>
            <p class="plan-status-text">${escapeHtml(status.text)}</p>
          </div>
        </section>
        ${adjustHtml}
        ${editorHtml}
        ${errorSummaryHtml}
        ${outcomeHtml}
        <div class="plan-actions">
          <ha-button type="button" variant="brand" appearance="accent" size="l" data-prepare="schedule_save" data-focus-key="prepare-schedule_save" ${saveDisabledPart}>
            <ha-icon icon="mdi:content-save"></ha-icon>
            <span class="btn-label">${escapeHtml(t["admin.planning.save_short"] || t["admin.planning.save_draft"])}</span>
          </ha-button>
          <ha-button type="button" variant="warning" appearance="outlined" size="l" data-prepare="schedule_adopt" data-focus-key="prepare-schedule_adopt" ${adoptDisabledPart}>
            <ha-icon icon="mdi:download"></ha-icon>
            <span class="btn-label">${escapeHtml(t["admin.planning.adopt_stove"] || t["admin.planning.adopt"])}</span>
          </ha-button>
          <ha-button type="button" variant="neutral" appearance="filled" size="l" data-prepare="schedule_publish" data-focus-key="prepare-schedule_publish" ${publishDisabledPart}>
            <ha-icon icon="mdi:cloud-upload"></ha-icon>
            <span class="btn-label">${escapeHtml(t["admin.planning.publish"])}</span>
          </ha-button>
        </div>
        ${publishNoteHtml}
        <ha-expansion-panel data-panel-key="planning-rules" data-focus-key="panel-planning-rules" header="${escapeHtml(t["admin.planning.rules_title"])}" outlined${rulesExpanded ? " expanded" : ""}>
          ${rulesExpanded ? rulesBody : ""}
        </ha-expansion-panel>
        <ha-expansion-panel data-panel-key="planning-preview" data-focus-key="panel-planning-preview" header="${escapeHtml(t["admin.planning.preview_title"])}" outlined${previewExpanded ? " expanded" : ""}>
          ${previewExpanded ? previewHtml : ""}
        </ha-expansion-panel>
        <ha-expansion-panel data-panel-key="planning-diff" data-focus-key="panel-planning-diff" header="${escapeHtml(t["admin.planning.diff_title"])}" secondary="${escapeHtml(diffSecondary)}" outlined${diffExpanded ? " expanded" : ""}>
          ${diffExpanded ? diffHtml : ""}
        </ha-expansion-panel>
        <ha-expansion-panel data-panel-key="planning-tech" data-focus-key="panel-planning-tech" header="${escapeHtml(t["admin.planning.section_technical"])}" outlined${techExpanded ? " expanded" : ""}>
          ${techExpanded ? techBody : ""}
        </ha-expansion-panel>
      </section>
    `;
  }

  _renderPlanningEditor(t, edit, errors, busy) {
    const startMinute = this._parsePlanningTime(String(edit.jourStart || ""));
    const endMinute = this._parsePlanningTime(String(edit.jourEnd || ""));
    const nightStartText = endMinute === null ? "—" : this._formatClockShort(endMinute);
    const nightEndText = startMinute === null ? "—" : this._formatClockShort(startMinute);
    const nightRange = nightStartText + "–" + nightEndText;
    const busyAttr = busy ? "disabled" : "";
    const timeField = (field, labelKey, ariaKey, value, placeholder) => {
      const errorKey = errors.fields[field];
      const errId = "planning-err-" + field;
      const invalid = errorKey ? "true" : "false";
      const errorText = errorKey
        ? escapeHtml(t[errorKey] || t["admin.planning.err.invalid_schedule"])
        : "";
      const dstShortcuts =
        errorKey === "admin.planning.err.dst_gap"
          ? `<div class="control-row"><ha-button type="button" variant="neutral" appearance="outlined" size="l" data-planning-shortcut="01:59" data-planning-shortcut-field="${escapeHtml(field)}"><span class="btn-label">${escapeHtml(t["admin.planning.shortcut_0159"])}</span></ha-button><ha-button type="button" variant="neutral" appearance="outlined" size="l" data-planning-shortcut="03:00" data-planning-shortcut-field="${escapeHtml(field)}"><span class="btn-label">${escapeHtml(t["admin.planning.shortcut_0300"])}</span></ha-button></div>`
          : "";
      return `<div class="field">
        <label for="planning-${escapeHtml(field)}">${escapeHtml(t[labelKey])}</label>
        <input class="time-input" id="planning-${escapeHtml(field)}" type="text" inputmode="numeric" maxlength="5" placeholder="${escapeHtml(placeholder)}" autocomplete="off" spellcheck="false" data-planning-field="${escapeHtml(field)}" data-editor="planning" data-focus-key="planning-${escapeHtml(field)}" value="${escapeHtml(value)}" aria-label="${escapeHtml(t[ariaKey])}" aria-describedby="${escapeHtml(errId)}" aria-invalid="${invalid}" ${busyAttr}>
        <div class="field-error" id="${escapeHtml(errId)}" data-error-for="${escapeHtml(field)}" role="alert" ${errorKey ? "" : "hidden"}>${errorText}</div>
        ${dstShortcuts}
      </div>`;
    };
    const tempStepper = (which, temp, ariaDecKey, ariaIncKey, ariaTempKey) => {
      const errorKey = errors.fields[which === "day" ? "dayTemp" : "nightTemp"];
      const errId = "planning-err-" + (which === "day" ? "dayTemp" : "nightTemp");
      const tempNumber = Number(temp);
      const decDisabled = busy || !Number.isFinite(tempNumber) || tempNumber <= TEMP_RANGE.min;
      const incDisabled = busy || !Number.isFinite(tempNumber) || tempNumber >= TEMP_RANGE.max;
      return `<div class="temp-stepper" role="group" aria-label="${escapeHtml(t[ariaTempKey].replace("{temp}", String(temp)))}">
        <ha-button type="button" variant="neutral" appearance="outlined" size="l" data-planning-temp="${which}" data-planning-dir="dec" data-focus-key="planning-temp-${which}-dec" aria-label="${escapeHtml(t[ariaDecKey])}" ${decDisabled ? "disabled" : ""}><ha-icon icon="mdi:minus"></ha-icon></ha-button>
        <span class="temp-value" aria-hidden="true">${escapeHtml(this._formatTempDeg(temp))}</span>
        <ha-button type="button" variant="neutral" appearance="outlined" size="l" data-planning-temp="${which}" data-planning-dir="inc" data-focus-key="planning-temp-${which}-inc" aria-label="${escapeHtml(t[ariaIncKey])}" ${incDisabled ? "disabled" : ""}><ha-icon icon="mdi:plus"></ha-icon></ha-button>
        <div class="field-error" id="${escapeHtml(errId)}" data-error-for="${which === "day" ? "dayTemp" : "nightTemp"}" role="alert" ${errorKey ? "" : "hidden"}>${errorKey ? escapeHtml(t[errorKey] || "") : ""}</div>
      </div>`;
    };
    return `<div class="slot-grid">
      <article class="slot-card slot-card--day">
        <div class="slot-head"><h4><ha-icon icon="mdi:white-balance-sunny"></ha-icon><span>${escapeHtml(t["admin.planning.slot.jour"])}</span></h4>${tempStepper("day", edit.jourTemp, "admin.planning.aria.day_dec", "admin.planning.aria.day_inc", "admin.planning.aria.day_temp")}</div>
        <div class="slot-times">
          ${timeField("jourStart", "admin.planning.day_start_handle", "admin.planning.aria.day_start", edit.jourStart, "07:00")}
          <span class="time-sep" aria-hidden="true"><ha-icon icon="mdi:arrow-right"></ha-icon></span>
          ${timeField("jourEnd", "admin.planning.day_end_handle", "admin.planning.aria.day_end", edit.jourEnd, "21:00")}
        </div>
      </article>
      <article class="slot-card slot-card--night">
        <div class="slot-head"><h4><ha-icon icon="mdi:weather-night"></ha-icon><span>${escapeHtml(t["admin.planning.slot.nuit"])}</span></h4>${tempStepper("night", edit.nuitTemp, "admin.planning.aria.night_dec", "admin.planning.aria.night_inc", "admin.planning.aria.night_temp")}</div>
        <div class="slot-times slot-times--linked">
          <span class="slot-time-static" data-night-start aria-hidden="true">${escapeHtml(nightStartText)}</span>
          <span class="time-sep" aria-hidden="true"><ha-icon icon="mdi:arrow-right"></ha-icon></span>
          <span class="slot-time-static" data-night-end aria-hidden="true">${escapeHtml(nightEndText)}</span>
        </div>
        <p class="slot-linked-note"><ha-icon icon="mdi:link-variant"></ha-icon><span>${escapeHtml(t["admin.planning.night_linked"].replace("{range}", nightRange))}</span></p>
      </article>
    </div>`;
  }

  _renderHeader(t) {
    const runtime = this._runtimeView();
    const active = runtime.anyActive === true;
    const statusText = active
      ? t["admin.security.active_note"]
      : t["admin.status.observation_none"] || t["admin.readonly"];
    const statusIcon = active ? "mdi:shield-check" : "mdi:eye-outline";
    const tabs = [
      { key: "diagnostic", labelKey: "admin.tab.diagnostic", icon: "mdi:chart-line" },
      { key: "planning", labelKey: "admin.tab.planning", icon: "mdi:calendar-clock" },
      { key: "security", labelKey: "admin.tab.security", icon: "mdi:shield-search" },
    ];
    const tabsHtml = tabs
      .map((tab) => {
        const selected = this._tab === tab.key;
        const variant = selected ? "brand" : "neutral";
        const appearance = selected ? "accent" : "plain";
        return `<ha-button type="button" role="tab" id="admin-tab-${escapeHtml(tab.key)}" data-tab="${escapeHtml(tab.key)}" data-focus-key="tab-${escapeHtml(tab.key)}" aria-selected="${selected ? "true" : "false"}" aria-controls="admin-panel-${escapeHtml(tab.key)}" tabindex="${selected ? "0" : "-1"}" variant="${escapeHtml(variant)}" appearance="${escapeHtml(appearance)}" size="l">
          <ha-icon icon="${escapeHtml(tab.icon)}"></ha-icon>
          <span class="btn-label">${escapeHtml(t[tab.labelKey])}</span>
        </ha-button>`;
      })
      .join("");
    return `<ha-card class="header-card">
      <header class="view-head">
        <h2 class="view-title">${escapeHtml(t["admin.title"])}</h2>
        <div class="authority-pill"><ha-icon icon="${escapeHtml(statusIcon)}"></ha-icon><span>${escapeHtml(statusText)}</span></div>
      </header>
      <div class="tabs" role="tablist" aria-label="${escapeHtml(t["admin.title"])}">
        ${tabsHtml}
      </div>
    </ha-card>`;
  }

  _renderConnectivity(t) {
    const conn = this._connectivity();
    if (conn.online) return "";
    return `<div class="connectivity-banner connectivity-banner--${escapeHtml(conn.id)}" role="status">
      <ha-icon icon="mdi:alert-triangle"></ha-icon>
      <div class="connectivity-text"><strong>${escapeHtml(t[conn.labelKey])}</strong><span>${escapeHtml(t[conn.detailKey])}</span></div>
    </div>`;
  }

  _renderTabPanel(t) {
    let body = "";
    if (this._tab === "planning") body = this._renderPlanning(t);
    else if (this._tab === "security") body = this._renderSecurity(t);
    else body = this._renderDiagnostic(t);
    return `<ha-card class="main-card">
      <div class="card-content" role="tabpanel" id="admin-panel-${escapeHtml(this._tab)}" aria-labelledby="admin-tab-${escapeHtml(this._tab)}" tabindex="0">
        ${body}
      </div>
    </ha-card>`;
  }

  _renderDiagnostic(t) {
    const alertsAttrs = this._attrs("active_alerts");
    const alerts = Array.isArray(alertsAttrs.alerts) ? alertsAttrs.alerts : [];
    const alertsBody = `<ul class="alert-list">${alerts
      .map((item) => {
        const title = item.title || item.key || "";
        const ackText = item.acknowledged
          ? t["admin.diag.alert_ack"]
          : t["admin.diag.alert_open"];
        return `<li><strong>${escapeHtml(title)}</strong> <span class="meta">${escapeHtml(item.severity)} · ${escapeHtml(ackText)}</span><div>${escapeHtml(item.admin_message || "")}</div></li>`;
      })
      .join("")}</ul>`;
    const alertsExpanded = this._isExpanded("diag-alerts", alerts.length > 0);
    const alertsSection = alerts.length
      ? `<ha-expansion-panel data-panel-key="diag-alerts" data-focus-key="panel-diag-alerts" header="${escapeHtml(t["admin.diag.active_alerts"])}" secondary="${escapeHtml(t["admin.diag.alerts_count"].replace("{count}", String(alerts.length)))}" outlined${alertsExpanded ? " expanded" : ""}>
          ${alertsExpanded ? alertsBody : ""}
        </ha-expansion-panel>`
      : `<section class="admin-section">
          <div class="section-head"><h3>${escapeHtml(t["admin.diag.active_alerts"])}</h3></div>
          <p class="empty-line"><ha-icon icon="mdi:check-circle-outline"></ha-icon><span>${escapeHtml(t["admin.diag.no_active_alerts"])}</span></p>
        </section>`;
    const conn = this._connectivity();
    const bridgeValue =
      conn.id === "offline"
        ? t["admin.diag.bridge_offline_value"]
        : this._value("bridge_online", "") === "on"
          ? t["admin.diag.bridge_online_value"]
          : t["admin.diag.unknown"];
    const stoveValue =
      conn.id === "offline" || conn.id === "degraded"
        ? t["admin.diag.stove_unreachable_value"]
        : this._value("stove_reachable", "") === "on"
          ? t["admin.diag.stove_reachable_value"]
          : t["admin.diag.unknown"];
    const freshInfo = this._freshnessInfo();
    const infoValue =
      conn.id === "stale" || freshInfo.stale
        ? t["admin.diag.stale_value"]
        : conn.id === "online" && freshInfo.known && freshInfo.fresh
          ? t["admin.diag.fresh_value"]
          : t["admin.diag.unknown"];
    const timeValue = this._value("time_valid", "");
    const clockValue =
      timeValue === "on"
        ? t["admin.diag.clock_ok"]
        : timeValue === "off"
          ? t["admin.diag.clock_invalid"]
          : t["admin.diag.unknown"];
    const authValue = String(this._value("authority_mode", "")).toLowerCase();
    const authorityValue =
      authValue === "shadow"
        ? t["admin.diag.authority_shadow_value"]
        : authValue === "esp"
          ? t["admin.diag.authority_esp_value"]
          : t["admin.diag.unknown"];
    const healthBody = `<table>
      ${this._row(t["admin.diag.bridge"], bridgeValue)}
      ${this._row(t["admin.diag.stove"], stoveValue)}
      ${this._row(t["admin.diag.information"], infoValue)}
      ${this._row(t["admin.diag.clock"], clockValue)}
      ${this._row(t["admin.diag.authority"], authorityValue)}
      ${this._row(t["admin.diag.last_result"], this._value("last_result", t["admin.diag.none"]))}
      ${this._row(t["admin.diag.freshness"], freshInfo.stale ? t["admin.diag.stale_value"] : freshInfo.fresh ? t["admin.diag.fresh_value"] : t["admin.diag.unknown"])}
    </table>`;
    const healthExpanded = this._isExpanded("diag-health", true);
    const chartsExpanded = this._isExpanded("diag-charts", false);
    const chartsBody = `
      <div class="native-charts">
        <div data-native-card="admin-gauge-target" hidden></div>
        <div data-native-card="admin-gauge-room" hidden></div>
        <div data-native-card="admin-sparkline-room" hidden></div>
        <div data-native-card="admin-history" hidden></div>
        <div data-native-card="admin-chart-fallback" hidden></div>
      </div>`;
    const entryId = this._entryId() || "config_entry";
    const diagUrl = String(
      t["admin.diag.download_url"] || "/api/diagnostics/config_entry/{entry_id}"
    ).replace("{entry_id}", encodeURIComponent(entryId));
    const rawExpanded = this._isExpanded("diag-raw", false);
    const rawBody = `
      <a class="download-link" href="${escapeHtml(diagUrl)}" target="_blank" rel="noopener" data-focus-key="diag-download"><ha-icon icon="mdi:download"></ha-icon> ${escapeHtml(t["admin.diag.download"])}</a>
      <p class="note"><ha-icon icon="mdi:information-outline"></ha-icon><span>${escapeHtml(t["admin.diag.raw_states_note"])}</span></p>
      <table>
        ${this._row(t["admin.diag.raw_states"], this._value("raw_states", "—"))}
        ${this._row(t["admin.diag.journal"], this._value("journal", "—"))}
        ${this._row(t["admin.security.no_secret"], t["admin.security.no_secret"])}
      </table>`;
    const alertKeys =
      alerts
        .map((item) => String(item.key || ""))
        .filter(Boolean)
        .join(", ") || t["admin.diag.none"];
    const heatingState = this._findState("heating_state");
    const freshness = (heatingState && heatingState.attributes) || {};
    const firmwareState = this._findState("firmware_version");
    const firmwareValue =
      firmwareState && firmwareState.state && firmwareState.state !== "unknown" && firmwareState.state !== "unavailable"
        ? firmwareState.state
        : "—";
    const techExpanded = this._isExpanded("diag-tech", false);
    const techBody = `<table>
      ${this._row(t["admin.diag.planner_state"], this._value("planner_state", t["admin.diag.unknown"]))}
      ${this._row(t["admin.diag.heartbeat_age_s"], freshness.age_s === undefined ? "—" : String(freshness.age_s))}
      ${this._row(t["admin.planning.schedule_state"], this._value("schedule_status", "—"))}
      ${this._row(t["admin.planning.hash"], this._value("schedule_hash", "—"))}
      ${this._row(t["admin.diag.raw_states"], this._value("raw_states", "—"))}
      ${this._row(t["admin.diag.journal"], this._value("journal", "—"))}
      ${this._row(t["admin.security.observe"], this._value("observation_mode", t["admin.diag.unknown"]))}
      ${this._row(t["admin.security.alert_section"], alertKeys)}
      ${this._row(t["admin.diag.bridge_id"], this._bridgeId() || "—")}
      ${this._row(t["admin.diag.entry_id"], this._entryId() || "—")}
      ${this._row(t["admin.diag.bridge_online"], this._value("bridge_online", t["admin.diag.unknown"]))}
      ${this._row(t["admin.diag.stove_reachable"], this._value("stove_reachable", t["admin.diag.unknown"]))}
      ${this._row(t["admin.diag.firmware"], firmwareValue)}
      ${this._row(t["admin.diag.integration_version"], "0.6.0")}
      ${this._row(t["admin.diag.topics"], "edilkamin/heat/status · edilkamin/heat/schedule/state")}
      ${this._row(t["admin.diag.gates"], t["admin.security.lock_parent_actions"])}
    </table>`;
    return `
      <section class="admin-section">
        <div class="section-head"><h3><ha-icon icon="mdi:chart-line"></ha-icon> ${escapeHtml(t["admin.diag.title"])}</h3></div>
      </section>
      ${alertsSection}
      <ha-expansion-panel data-panel-key="diag-health" data-focus-key="panel-diag-health" header="${escapeHtml(t["admin.diag.section_health"])}" outlined${healthExpanded ? " expanded" : ""}>
        ${healthExpanded ? healthBody : ""}
      </ha-expansion-panel>
      <ha-expansion-panel data-panel-key="diag-charts" data-focus-key="panel-diag-charts" header="${escapeHtml(t["admin.diag.section_charts"])}" secondary="${escapeHtml(t["admin.diag.section_charts_secondary"])}" outlined${chartsExpanded ? " expanded" : ""}>
        ${chartsExpanded ? chartsBody : ""}
      </ha-expansion-panel>
      <ha-expansion-panel data-panel-key="diag-raw" data-focus-key="panel-diag-raw" header="${escapeHtml(t["admin.diag.section_raw"])}" secondary="${escapeHtml(t["admin.diag.section_raw_secondary"])}" outlined${rawExpanded ? " expanded" : ""}>
        ${rawExpanded ? rawBody : ""}
      </ha-expansion-panel>
      <ha-expansion-panel data-panel-key="diag-tech" data-focus-key="panel-diag-tech" header="${escapeHtml(t["admin.diag.section_technical"])}" outlined${techExpanded ? " expanded" : ""}>
        ${techExpanded ? techBody : ""}
      </ha-expansion-panel>
    `;
  }

  _adminButton(t, labelKey, prepareKey, enabled, disabledAttr, ariaDisabled) {
    const disabledPart = enabled ? "" : `${disabledAttr} ${ariaDisabled}`;
    const icon = ADMIN_ACTION_ICONS[prepareKey] || "mdi:shield-search";
    const iconHtml = `<ha-icon icon="${escapeHtml(icon)}"></ha-icon>`;
    const labelHtml = `<span class="btn-label">${escapeHtml(t[labelKey])}</span>`;
    const focusAttr = ` data-focus-key="prepare-${escapeHtml(prepareKey)}"`;
    if (prepareKey === "reset_alarm") {
      return `<ha-button type="button" variant="danger" appearance="filled" size="l" data-prepare="${escapeHtml(prepareKey)}"${focusAttr} ${disabledPart}>${iconHtml}${labelHtml}</ha-button>`;
    }
    if (prepareKey === "safe_on" || prepareKey === "safe_off" || prepareKey === "authority") {
      return `<ha-button type="button" variant="warning" appearance="outlined" size="l" data-prepare="${escapeHtml(prepareKey)}"${focusAttr} ${disabledPart}>${iconHtml}${labelHtml}</ha-button>`;
    }
    if (prepareKey === "sync_time") {
      return `<ha-button type="button" variant="brand" appearance="accent" size="l" data-prepare="${escapeHtml(prepareKey)}"${focusAttr} ${disabledPart}>${iconHtml}${labelHtml}</ha-button>`;
    }
    return `<ha-button type="button" variant="neutral" appearance="outlined" size="l" data-prepare="${escapeHtml(prepareKey)}"${focusAttr} ${disabledPart}>${iconHtml}${labelHtml}</ha-button>`;
  }

  _renderControls(t, enabled, disabledAttr, ariaDisabled) {
    const disabledPart = enabled ? "" : `${disabledAttr} ${ariaDisabled}`;
    const noteText = enabled
      ? t["admin.security.actions_enabled_note"]
      : t["admin.security.obs_note"];
    const disabledPill = enabled
      ? ""
      : `<span class="pill pill--muted"><ha-icon icon="mdi:lock"></ha-icon><span>${escapeHtml(t["admin.security.commands_disabled"])}</span></span>`;
    const unlockNote = enabled
      ? ""
      : `<p class="note"><ha-icon icon="mdi:key"></ha-icon><span>${escapeHtml(t["admin.security.unlock_note"])}</span></p>`;
    const epochValue =
      this._formState.epoch !== null && this._formState.epoch !== undefined
        ? Number(this._formState.epoch)
        : Math.floor(Date.now() / 1000);
    const epochPreview = this._epochPreview(t, epochValue);
    return `
      <section class="admin-section">
        <div class="section-head">
          <h3><ha-icon icon="mdi:shield-search"></ha-icon> ${escapeHtml(t["admin.security.actions_title"])}</h3>
          ${disabledPill}
        </div>
        <p class="note${enabled ? "" : " note--warn"}" id="admin-locked-note"><ha-icon icon="${enabled ? "mdi:shield-check" : "mdi:lock"}"></ha-icon><span>${escapeHtml(noteText)}</span></p>
        ${unlockNote}
        <div role="group" aria-describedby="admin-locked-note" class="controls">
          <section class="group" aria-label="${escapeHtml(t["admin.security.group_emergency"])}">
            <h4><ha-icon icon="mdi:alert-octagon"></ha-icon> ${escapeHtml(t["admin.security.group_emergency"])}</h4>
            <div class="control-row">
              ${this._adminButton(t, "admin.action.safe_on", "safe_on", enabled, disabledAttr, ariaDisabled)}
              ${this._adminButton(t, "admin.action.safe_off", "safe_off", enabled, disabledAttr, ariaDisabled)}
            </div>
            <div class="control-row">
              <div class="label">${escapeHtml(t["admin.action.reset_cause"])}</div>
              <ha-form id="reset-cause-form" data-admin-form="reset_cause" data-focus-key="reset-cause-form" ${disabledPart}></ha-form>
              <span class="help">${escapeHtml(t["admin.action.reset_cause_help"])}</span>
              ${this._adminButton(t, "admin.action.reset_alarm", "reset_alarm", enabled, disabledAttr, ariaDisabled)}
            </div>
          </section>
          <section class="group" aria-label="${escapeHtml(t["admin.security.group_clock"])}">
            <h4><ha-icon icon="mdi:clock-outline"></ha-icon> ${escapeHtml(t["admin.security.group_clock"])}</h4>
            <div class="control-row">
              <div class="label">${escapeHtml(t["admin.action.authority_mode"])}</div>
              <ha-form id="authority-form" data-admin-form="authority" data-focus-key="authority-form" ${disabledPart}></ha-form>
              <span class="help">${escapeHtml(t["admin.action.authority_help"])}</span>
              ${this._adminButton(t, "admin.action.authority_apply", "authority", enabled, disabledAttr, ariaDisabled)}
            </div>
            <div class="control-row">
              <div class="label">${escapeHtml(t["admin.action.sync_epoch"])}</div>
              <ha-form id="sync-epoch-form" data-admin-form="sync_epoch" data-focus-key="sync-epoch-form" ${disabledPart}></ha-form>
              <span class="help">${escapeHtml(t["admin.action.sync_epoch_help"])}</span>
              <p class="note" data-sync-preview>${escapeHtml(epochPreview)}</p>
              ${this._adminButton(t, "admin.action.sync_time", "sync_time", enabled, disabledAttr, ariaDisabled)}
            </div>
            <div class="control-row">
              ${this._adminButton(t, "admin.action.maintenance_on", "maintenance_on", enabled, disabledAttr, ariaDisabled)}
              ${this._adminButton(t, "admin.action.maintenance_off", "maintenance_off", enabled, disabledAttr, ariaDisabled)}
              ${this._adminButton(t, "admin.action.reload_diagnostics", "reload_diagnostics", enabled, disabledAttr, ariaDisabled)}
            </div>
          </section>
        </div>
      </section>
    `;
  }

  _epochPreview(t, value) {
    const number = Number(value);
    if (!Number.isFinite(number) || number < 1600000000 || number > 4102444800) {
      return t["admin.action.sync_epoch_preview_none"];
    }
    const dateText = this._formatDate(Math.floor(number));
    if (dateText === "—") return t["admin.action.sync_epoch_preview_none"];
    return t["admin.action.sync_epoch_preview"].replace("{date}", dateText);
  }

  _renderSecurity(t) {
    const runtime = this._runtimeView();
    const enabled = runtime.adminActions;
    const disabledAttr = "disabled";
    const ariaDisabled = 'aria-disabled="true" aria-describedby="admin-locked-note"';
    const autoView = runtime.autoView;
    const yesText = t["admin.diag.yes"];
    const noText = t["admin.diag.no"];
    const authValue = this._value("authority_mode", t["admin.diag.unknown"]);
    const authIsShadow = String(authValue).toLowerCase() === "shadow";
    const authText = authIsShadow
      ? `${t["admin.diag.authority_shadow_value"]} — ${t["admin.security.authority_shadow"]}`
      : authIsShadow === false && String(authValue).toLowerCase() === "esp"
        ? t["admin.diag.authority_esp_value"]
        : String(authValue);
    const stateText =
      autoView.current === true
        ? t["admin.security.auto_ignite_state_on"]
        : autoView.current === false
          ? t["admin.security.auto_ignite_state_off"]
          : t["admin.diag.unknown"];
    const currentText = autoView.currentFresh
      ? stateText
      : `${stateText} (${t["admin.security.auto_ignite_state_stale"]})`;
    const effectiveText = t["admin.security.auto_ignite_state_off"];
    const capabilityText = autoView.capability ? yesText : noText;
    const u1Text = autoView.u1 ? yesText : noText;
    const diagText = autoView.diagFresh
      ? yesText
      : `${noText}${autoView.diagProvenance ? " (" + autoView.diagProvenance + ")" : ""}`;
    const killSwitchText = autoView.killSwitch
      ? autoView.killConfirmed
        ? t["admin.security.auto_ignite_kill_switch_confirmed_false"]
        : t["admin.security.auto_ignite_kill_switch_active"]
      : t["admin.security.auto_ignite_kill_switch_inactive"];
    const lockReasonText = t["admin.security.auto_ignite_locked"];
    const capsRows = [
      [t["admin.security.cap_parent"], runtime.parentActions ? t["admin.security.state_allowed"] : t["admin.security.state_locked"]],
      [t["admin.security.cap_publication"], runtime.adminPlanning ? t["admin.security.state_publication_allowed"] : t["admin.security.state_publication_locked"]],
      [t["admin.security.cap_emergency"], runtime.adminActions ? t["admin.security.state_allowed"] : t["admin.security.state_locked"]],
      [t["admin.security.cap_auto"], t["admin.security.state_locked"]],
    ];
    const activeCount = capsRows.filter((row) => row[1] === t["admin.security.state_allowed"] || row[1] === t["admin.security.state_publication_allowed"]).length;
    const lockedCount = capsRows.length - activeCount;
    const capsSecondary = t["admin.security.capabilities_summary"]
      .replace("{active}", String(activeCount))
      .replace("{locked}", String(lockedCount));
    const capsBody = `<table>${capsRows.map((row) => this._row(row[0], row[1])).join("")}</table>`;
    const activeList = `<ul class="capability-list"><li>${escapeHtml(runtime.parentActions ? t["admin.security.parent_actions_active"] : t["admin.security.lock_parent_actions"])}</li></ul>`;
    const lockedList = `<ul class="capability-list">
      ${runtime.adminPlanning ? "" : `<li>${escapeHtml(t["admin.security.lock_admin_planning"])}</li>`}
      ${runtime.adminActions ? "" : `<li>${escapeHtml(t["admin.security.lock_safe_reset_admin"])}</li>`}
      <li>${escapeHtml(t["admin.security.lock_auto_ignite"])}</li>
    </ul>`;
    const autoBody = `<table>
      ${this._row(t["admin.security.auto_ignite"], `${t["admin.security.auto_ignite_locked"]} (${effectiveText})`)}
      ${this._row(t["admin.security.auto_ignite_current"], currentText)}
      ${this._row(t["admin.security.auto_ignite_effective"], effectiveText)}
      ${this._row(t["admin.security.auto_ignite_fresh"], autoView.diagFresh ? yesText : noText)}
      ${this._row(t["admin.security.auto_ignite_reason"], lockReasonText)}
      ${this._row(t["admin.security.auto_ignite_diag"], diagText)}
      ${this._row(t["admin.security.auto_ignite_capability"], capabilityText)}
      ${this._row(t["admin.security.auto_ignite_u1"], u1Text)}
      ${this._row(t["admin.security.auto_ignite_kill_switch"], killSwitchText)}
      ${this._row(t["admin.security.auto_ignite_count"], t["admin.security.auto_ignite_count_value"].replace("{count}", String(autoView.count)).replace("{max}", String(autoView.max)))}
      ${this._row(t["admin.security.auto_ignite_max"], t["admin.security.auto_ignite_max_value"])}
      ${this._row(t["admin.security.auto_ignite_no_retroactive"], t["admin.security.auto_ignite_no_retroactive"])}
      ${this._row(t["admin.security.auto_ignite_m5_note"], t["admin.security.auto_ignite_m5_note"])}
    </table>
    <p class="help">${escapeHtml(t["admin.security.auto_ignite_reason_detail"])}</p>
    <p class="help"><ha-icon icon="mdi:lock"></ha-icon> <span>${escapeHtml(t["admin.action.auto_ignite_locked"])}</span></p>`;
    const autoExpanded = this._isExpanded("security-auto", false);
    const autoSecondary = autoView.diagFresh
      ? t["admin.security.auto_ignite_locked"]
      : t["admin.security.auto_ignite_unavailable"];
    const maintenanceValue = `${this._value("maintenance", "off")} — ${t["admin.security.maintenance_note"]}`;
    const phase = this._publishPhase;
    const publicationStatus =
      phase === "idle"
        ? t["admin.security.publication_status_idle"]
        : phase === "confirmed"
          ? t["admin.security.publication_status_confirmed"]
          : phase === "refused"
            ? t["admin.security.publication_status_refused"]
            : phase === "timeout"
              ? t["admin.security.publication_status_timeout"]
              : phase === "sending"
                ? t["admin.security.publication_status_sending"]
                : t["admin.security.publication_status_awaiting"];
    const publicationBody = `<table>
      ${this._row(t["admin.security.publication"], publicationStatus)}
      ${this._row(t["admin.security.ack_note"], t["admin.security.ack_note"])}
      ${this._row(t["admin.security.maintenance"], maintenanceValue)}
      ${this._row(t["admin.security.safe"], this._value("safe_active", t["admin.diag.no"]))}
      ${this._row(t["admin.security.observe"], this._value("observation_mode", "on"))}
      ${this._row(t["admin.security.authority"], authText)}
      ${this._row(t["admin.security.auto_ignite"], t["admin.security.auto_ignite_locked"])}
      ${this._row(t["admin.security.actions_title"], runtime.anyActive ? t["admin.security.actions_enabled_note"] : t["admin.security.publication_none"])}
    </table>`;
    const publicationExpanded = this._isExpanded("security-publication", false);
    const capsExpanded = this._isExpanded("security-caps", false);
    const capsOpen = capsExpanded;
    return `
      <section class="admin-section">
        <div class="section-head"><h3><ha-icon icon="mdi:shield-search"></ha-icon> ${escapeHtml(t["admin.security.title"])}</h3></div>
      </section>
      <section class="capabilities-card">
        <div class="section-head">
          <h3>${escapeHtml(t["admin.security.capabilities_title"])}</h3>
          <span class="pill ${activeCount > 0 ? "pill--ok" : "pill--muted"}"><ha-icon icon="${activeCount > 0 ? "mdi:shield-check" : "mdi:eye-outline"}"></ha-icon><span>${escapeHtml(capsSecondary)}</span></span>
        </div>
        <table>
          ${capsRows.map((row) => this._row(row[0], row[1])).join("")}
        </table>
        ${activeList}${lockedList}
      </section>
      <ha-expansion-panel data-panel-key="security-auto" data-focus-key="panel-security-auto" header="${escapeHtml(t["admin.security.auto_ignite"])}" secondary="${escapeHtml(autoSecondary)}" outlined${autoExpanded ? " expanded" : ""}>
        ${autoExpanded ? autoBody : ""}
      </ha-expansion-panel>
      ${this._renderControls(t, enabled, disabledAttr, ariaDisabled)}
      <ha-expansion-panel data-panel-key="security-publication" data-focus-key="panel-security-publication" header="${escapeHtml(t["admin.security.publication"])}" secondary="${escapeHtml(runtime.anyActive ? t["admin.security.publication_active"] : t["admin.security.publication_none"])}" outlined${publicationExpanded ? " expanded" : ""}>
        ${publicationExpanded ? publicationBody : ""}
      </ha-expansion-panel>
    `;
  }

  _specForPrepare(prepareKey) {
    const enabled = this._adminActionsEnabled();
    if (!enabled) return null;
    if (prepareKey === "safe_on" || prepareKey === "safe_off") {
      return {
        service: "safe",
        params: { enabled: prepareKey === "safe_on" },
        labelKey: prepareKey === "safe_on" ? "admin.action.safe_on" : "admin.action.safe_off",
        consequenceKey: prepareKey === "safe_on"
          ? "admin.confirm.safe_on_consequence"
          : "admin.confirm.safe_off_consequence",
      };
    }
    if (prepareKey === "reset_alarm") {
      const cause = String(this._formState.cause || "").trim();
      if (!cause) {
        this._status = { key: "admin.action.reset_cause_required" };
        return null;
      }
      return {
        service: "reset_alarm",
        params: { cause: cause.slice(0, 120) },
        labelKey: "admin.action.reset_alarm",
        consequenceKey: "admin.confirm.reset_alarm_consequence",
      };
    }
    if (prepareKey === "authority") {
      const mode = String(this._formState.authority || "");
      if (mode !== "esp" && mode !== "shadow") {
        this._status = { key: "admin.status.uncertain" };
        return null;
      }
      return {
        service: "set_authority",
        params: { mode: mode },
        labelKey: "admin.action.authority_apply",
        consequenceKey: "admin.confirm.authority_consequence",
      };
    }
    if (prepareKey === "sync_time") {
      const rawEpoch =
        this._formState.epoch !== null && this._formState.epoch !== undefined
          ? this._formState.epoch
          : Math.floor(Date.now() / 1000);
      const epoch = Number(rawEpoch);
      if (!Number.isFinite(epoch) || epoch < 1600000000 || epoch > 4102444800) {
        this._status = { key: "admin.action.sync_epoch_invalid" };
        return null;
      }
      return {
        service: "sync_time",
        params: { epoch: Math.floor(epoch) },
        labelKey: "admin.action.sync_time",
        consequenceKey: "admin.confirm.sync_time_consequence",
      };
    }
    if (prepareKey === "maintenance_on" || prepareKey === "maintenance_off") {
      return {
        service: "set_maintenance",
        params: { enabled: prepareKey === "maintenance_on" },
        labelKey: prepareKey === "maintenance_on" ? "admin.action.maintenance_on" : "admin.action.maintenance_off",
        consequenceKey: prepareKey === "maintenance_on"
          ? "admin.confirm.maintenance_on_consequence"
          : "admin.confirm.maintenance_off_consequence",
      };
    }
    if (prepareKey === "reload_diagnostics") {
      return {
        service: "reload_diagnostics",
        params: {},
        labelKey: "admin.action.reload_diagnostics",
        consequenceKey: "admin.confirm.reload_diagnostics_consequence",
      };
    }
    return null;
  }

  _onPlanningPrepare(prepareKey) {
    if (this._planningBusy() || this._busy) return;
    this._ensurePlanningState();
    const edit = this._planningEdit;
    if (!edit) {
      this._status = { key: "admin.planning.unavailable_none" };
      this.render();
      return;
    }
    const errors = this._planningErrors();
    if (errors.keys.length) {
      this._status = null;
      this.render();
      this._focusFirstInvalid();
      return;
    }
    const mapping = this._mappingFromEdit(edit);
    if (!mapping) {
      this._status = { key: "admin.planning.err.invalid_schedule" };
      this.render();
      return;
    }
    if (prepareKey === "schedule_save") {
      this._pending = {
        service: "schedule_save_draft",
        params: { schedule: mapping },
        labelKey: "admin.planning.save_short",
        titleKey: "admin.planning.save_title",
        consequenceKey: "admin.planning.save_consequence",
        successKey: "admin.planning.draft_saved",
      };
      this._status = null;
      this.render();
      return;
    }
    if (prepareKey === "schedule_adopt") {
      const scheduleAttrs = this._attrs("schedule_hash");
      if (!this._planningEsp || !this._planningFresh() || scheduleAttrs.valid !== true) {
        this._status = { key: "admin.planning.diff_esp_missing" };
        this.render();
        return;
      }
      this._pending = {
        service: "adopt_schedule",
        params: {},
        labelKey: "admin.planning.adopt_stove",
        titleKey: "admin.planning.adopt_title",
        consequenceKey: "admin.planning.adopt_consequence",
        successKey: "admin.planning.adopted_stove",
      };
      this._status = null;
      this.render();
      return;
    }
    if (prepareKey === "schedule_publish") {
      const reason = this._publishReason(adminStrings((this._hass && this._hass.language) || "fr"), {
        busy: this._planningBusy() || this._busy,
        observe: this._isObserve(),
        conn: this._connectivity(),
        fresh: this._planningFresh(),
        adminPlanning: this._adminPlanningEnabled(),
        edit: edit,
        valid: true,
      });
      if (reason) {
        this._status = { key: "admin.planning.publish_disabled_note" };
        this.render();
        return;
      }
      this._pending = {
        service: "publish_schedule",
        params: { schedule: mapping },
        labelKey: "admin.planning.publish",
        titleKey: "admin.planning.publish_title",
        consequenceKey: "admin.planning.publish_consequence",
        successKey: "admin.planning.published",
      };
      this._status = null;
      this.render();
      return;
    }
    this.render();
  }

  _onPrepareClick(prepareKey) {
    if (
      prepareKey === "schedule_save" ||
      prepareKey === "schedule_adopt" ||
      prepareKey === "schedule_publish"
    ) {
      this._onPlanningPrepare(prepareKey);
      return;
    }
    if (!this._adminActionsEnabled()) return;
    if (this._busy) return;
    const spec = this._specForPrepare(prepareKey);
    if (!spec) {
      this.render();
      return;
    }
    this._pending = spec;
    this._status = null;
    this.render();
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
    await this._run(spec);
  }

  _onDialogClosed() {
    if (this._pending) {
      this._pending = null;
      this.render();
      return;
    }
    if (this._pendingRender) {
      this._pendingRender = false;
      this.render();
    }
  }

  async _run(spec) {
    this._busy = true;
    this._status = null;
    this._planningOutcomeDetail = "";
    const isPublish = spec.service === "publish_schedule";
    const isPlanning =
      spec.service === "schedule_save_draft" ||
      spec.service === "adopt_schedule" ||
      isPublish;
    if (isPublish) {
      this._publishPhase = "sending";
    } else if (!isPlanning) {
      this._status = { key: "admin.status.sending" };
    }
    this._pendingRender = false;
    this.render();
    const payload = { config_entry_id: this._entryId(), confirmed: true };
    for (const key of Object.keys(spec.params || {})) {
      payload[key] = spec.params[key];
    }
    try {
      const call = this._invokeService(spec.service, payload);
      if (isPublish) {
        this._publishPhase = "awaiting";
        this.render();
      }
      await call;
      if (isPublish) {
        this._publishPhase = "confirmed";
        this._planningDirty = false;
        this._planningAdjust = null;
        this._planningSavedAt = null;
        this._status = { key: spec.successKey || "admin.planning.published" };
      } else if (spec.service === "schedule_save_draft") {
        this._planningDirty = false;
        this._planningSavedAt = Date.now();
        this._status = {
          key: this._isObserve()
            ? "admin.planning.draft_saved_observe"
            : "admin.planning.draft_saved_at",
          time: this._formatClockShort(
            new Date().getHours() * 60 + new Date().getMinutes()
          ),
        };
      } else if (spec.service === "adopt_schedule") {
        this._planningDirty = false;
        this._planningEdit = this._editFromMapping(this._planningEsp);
        this._planningAdjust = null;
        this._planningSavedAt = null;
        this._publishPhase = "idle";
        this._status = { key: spec.successKey || "admin.planning.adopted_stove" };
      } else {
        this._status = { key: spec.successKey || "admin.status.confirmed" };
      }
    } catch (err) {
      const message = String((err && (err.message || err.error || err)) || "");
      const lower = message.toLowerCase();
      const t = adminStrings((this._hass && this._hass.language) || "fr");
      if (isPublish) {
        const timedOut = lower.includes("uncertain_timeout") || lower.includes("timeout");
        this._publishPhase = timedOut ? "timeout" : "refused";
        const mapped = this._rejectionText(t, message);
        this._planningOutcomeDetail = mapped;
        this._status = {
          key: timedOut
            ? "admin.planning.state.timeout"
            : "admin.planning.state.refused",
        };
      } else if (spec.service === "schedule_save_draft" || spec.service === "adopt_schedule") {
        this._status = {
          key: "admin.status.refused",
          reason: this._rejectionText(t, message),
        };
      } else if (lower.includes("uncertain_timeout") || lower.includes("timeout")) {
        this._status = { key: "admin.status.uncertain" };
      } else {
        const reason = this._safeRefusal(t, message);
        this._status = { key: "admin.status.refused", reason: reason };
      }
    } finally {
      this._busy = false;
    }
    this.render();
  }

  _safeRefusal(t, message) {
    const raw = String(message || "").toLowerCase();
    const known = [
      "observe_read_only",
      "shadow_read_only",
      "role_forbidden",
      "invalid_params",
      "capability_locked_until_gates",
      "capability_locked_until_m4",
      "capability_locked_until_m3",
      "capability_disabled",
      "maintenance_active",
      "safe_active",
      "alarm_active",
      "bridge_offline",
      "stale_state",
      "stove_unreachable",
      "confirm_required",
      "command_in_flight",
      "unknown_action",
      "publish_failed",
      "publisher_unavailable",
    ];
    for (const token of known) {
      if (raw.includes(token)) {
        const key = "admin.planning.reject." + token;
        if (t[key]) return t[key];
      }
    }
    return t["admin.status.refusal_generic"];
  }

  _invokeService(service, payload) {
    if (!ADMIN_PANEL_SERVICES.includes(service)) {
      return Promise.reject(new Error("service_not_allowed"));
    }
    if (service === "safe") {
      return this._hass.callService("edilkamin_heat", "safe", payload);
    }
    if (service === "reset_alarm") {
      return this._hass.callService("edilkamin_heat", "reset_alarm", payload);
    }
    if (service === "set_authority") {
      return this._hass.callService("edilkamin_heat", "set_authority", payload);
    }
    if (service === "sync_time") {
      return this._hass.callService("edilkamin_heat", "sync_time", payload);
    }
    if (service === "set_maintenance") {
      return this._hass.callService("edilkamin_heat", "set_maintenance", payload);
    }
    if (service === "reload_diagnostics") {
      return this._hass.callService("edilkamin_heat", "reload_diagnostics", payload);
    }
    if (service === "publish_schedule") {
      return this._hass.callService("edilkamin_heat", "publish_schedule", payload);
    }
    if (service === "schedule_save_draft") {
      return this._hass.callService("edilkamin_heat", "schedule_save_draft", payload);
    }
    if (service === "adopt_schedule") {
      return this._hass.callService("edilkamin_heat", "adopt_schedule", payload);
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
    if (this._tab !== "diagnostic") return [];
    if (!this._isExpanded("diag-charts", false)) return [];
    const roomId = this._findEntityId("room_temperature");
    const targetId = this._findEntityId("target_temperature");
    const specs = [];
    if (targetId) {
      specs.push({
        container: "admin-gauge-target",
        config: {
          type: "gauge",
          entity: targetId,
          name: t["admin.chart.target_title"],
          min: 10,
          max: 30,
        },
      });
    }
    if (roomId) {
      specs.push({
        container: "admin-gauge-room",
        config: {
          type: "gauge",
          entity: roomId,
          name: t["admin.chart.room_title"],
          min: 0,
          max: 40,
        },
      });
      specs.push({
        container: "admin-sparkline-room",
        config: {
          type: "sensor",
          entity: roomId,
          graph: "line",
          hours_to_show: 24,
          name: t["admin.chart.sparkline_title"],
        },
      });
    }
    const historyEntities = [];
    if (roomId) historyEntities.push({ entity: roomId, name: t["admin.chart.room_title"] });
    if (targetId) historyEntities.push({ entity: targetId, name: t["admin.chart.target_title"] });
    if (historyEntities.length) {
      specs.push({
        container: "admin-history",
        config: {
          type: "history-graph",
          entities: historyEntities,
          hours_to_show: 24,
          title: t["admin.chart.history_title"],
        },
      });
    }
    return specs;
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

  _hideNativeContainers(keys) {
    if (!this.shadowRoot) return;
    for (const key of keys) {
      const el = this.shadowRoot.querySelector('[data-native-card="' + key + '"]');
      if (!el) continue;
      el.hidden = true;
      while (el.firstChild) el.removeChild(el.firstChild);
    }
  }

  _mountNativeCards(t) {
    if (!this.shadowRoot) return;
    if (this._tab !== "diagnostic") return;
    if (!this._isExpanded("diag-charts", false)) return;
    const keys = ["admin-gauge-target", "admin-gauge-room", "admin-sparkline-room", "admin-history"];
    const showFallback = (text) => {
      if (!this.shadowRoot) return;
      this._hideNativeContainers(keys);
      const fallback = this.shadowRoot.querySelector('[data-native-card="admin-chart-fallback"]');
      if (!fallback) return;
      fallback.hidden = false;
      this._showNativeAlert(fallback, text);
    };
    const specs = this._nativeCardSpecs(t);
    if (!specs.length) {
      if (!this.shadowRoot.querySelector('[data-native-card="admin-chart-fallback"]')) return;
      showFallback(t["admin.chart.no_data"]);
      return;
    }
    this._loadCardHelpers()
      .then((helpers) => {
        if (!this.shadowRoot) return;
        if (this._tab !== "diagnostic" || !this._isExpanded("diag-charts", false)) return;
        if (!helpers || typeof helpers.createCardElement !== "function") {
          showFallback(t["admin.chart.unavailable"]);
          return;
        }
        const liveFallback = this.shadowRoot.querySelector(
          '[data-native-card="admin-chart-fallback"]'
        );
        if (liveFallback) {
          liveFallback.hidden = true;
          while (liveFallback.firstChild) liveFallback.removeChild(liveFallback.firstChild);
        }
        const wanted = new Set(specs.map((item) => item.container));
        this._hideNativeContainers(keys.filter((key) => !wanted.has(key)));
        for (const spec of specs) {
          const container = this.shadowRoot.querySelector(
            '[data-native-card="' + spec.container + '"]'
          );
          if (!container) continue;
          container.hidden = false;
          const signature = JSON.stringify(spec.config);
          const cached = this._nativeCards[spec.container];
          let card = cached && cached.signature === signature ? cached.card : null;
          try {
            if (!card) {
              card = helpers.createCardElement(spec.config);
              this._nativeCards[spec.container] = { signature, card };
            }
            card.hass = this._hass;
            while (container.firstChild) container.removeChild(container.firstChild);
            container.appendChild(card);
          } catch (err) {
            container.hidden = false;
            this._showNativeAlert(container, t["admin.chart.unavailable"]);
          }
        }
      })
      .catch(() => {
        if (!this.shadowRoot) return;
        if (this._tab !== "diagnostic" || !this._isExpanded("diag-charts", false)) return;
        showFallback(t["admin.chart.unavailable"]);
      });
  }

  _configureForms(t, enabled) {
    if (!this.shadowRoot) return;
    const bindForm = (id, schema, data, label, onChange) => {
      const form = this.shadowRoot.querySelector("#" + id);
      if (!form) return;
      form.hass = this._hass;
      form.schema = schema;
      form.data = data;
      form.computeLabel = typeof label === "function" ? label : () => label;
      form.disabled = !enabled;
      if (enabled) form.removeAttribute("disabled");
      else form.setAttribute("disabled", "");
      form.addEventListener("value-changed", (event) => {
        const value = (event && event.detail && event.detail.value) || {};
        onChange(value);
      });
    };
    const cause = String(this._formState.cause || "");
    bindForm(
      "reset-cause-form",
      [{ name: "cause", selector: { text: {} } }],
      { cause: cause },
      t["admin.action.reset_cause"],
      (value) => {
        this._formState.cause = String(value.cause || "");
      }
    );
    const authority = this._formState.authority === "esp" ? "esp" : "shadow";
    bindForm(
      "authority-form",
      [
        {
          name: "mode",
          selector: {
            select: {
              options: [
                { value: "shadow", label: t["admin.action.authority_shadow"] },
                { value: "esp", label: t["admin.action.authority_esp"] },
              ],
            },
          },
        },
      ],
      { mode: authority },
      t["admin.action.authority_mode"],
      (value) => {
        this._formState.authority = String(value.mode || "shadow");
      }
    );
    const epoch =
      this._formState.epoch !== null && this._formState.epoch !== undefined
        ? this._formState.epoch
        : Math.floor(Date.now() / 1000);
    bindForm(
      "sync-epoch-form",
      [
        {
          name: "epoch",
          selector: {
            number: {
              min: 1600000000,
              max: 4102444800,
              step: 1,
              unit_of_measurement: "s",
            },
          },
        },
      ],
      { epoch: epoch },
      t["admin.action.sync_epoch"],
      (value) => {
        this._formState.epoch = value.epoch;
        const preview = this.shadowRoot
          ? this.shadowRoot.querySelector("[data-sync-preview]")
          : null;
        if (preview) {
          preview.textContent = this._epochPreview(t, value.epoch);
        }
      }
    );
    const planningBounds = { min: 17, max: 23, step: 1 };
    const outsideSelector = this.shadowRoot.querySelector("#planning-outside");
    if (outsideSelector) {
      outsideSelector.hass = this._hass;
      outsideSelector.selector = {
        select: { options: [{ value: "eco", label: "Eco" }] },
      };
      outsideSelector.value = "eco";
      outsideSelector.label = t["admin.planning.outside"];
      outsideSelector.disabled = true;
      outsideSelector.setAttribute("disabled", "");
    }
  }

  _renderConfirm(t) {
    if (!this._pending) return "";
    const spec = this._pending;
    const label = t[spec.labelKey] || "";
    const generic = t["admin.action.confirm_question"].replace("{action}", label);
    const question = (spec.titleKey && t[spec.titleKey]) || generic;
    let consequenceKey = null;
    const mapped = ADMIN_CONFIRM_CONSEQUENCES[spec.service];
    if (typeof mapped === "string") {
      consequenceKey = mapped;
    } else if (mapped && typeof mapped === "object") {
      const enabled = spec.params && spec.params.enabled === true;
      consequenceKey = enabled ? mapped.on : mapped.off;
    }
    if (spec.consequenceKey) consequenceKey = spec.consequenceKey;
    const consequence = (consequenceKey && t[consequenceKey]) || label;
    const confirmAttrs =
      spec.service === "reset_alarm" || spec.service === "safe"
        ? 'variant="danger" appearance="filled"'
        : 'variant="warning" appearance="filled"';
    const extraHtml = this._renderConfirmExtra(t, spec);
    return `<ha-dialog open header-title="${escapeHtml(question)}">
      <div class="dialog-body">
        <p>${escapeHtml(consequence)}</p>
        ${extraHtml}
      </div>
      <ha-button slot="secondaryAction" variant="neutral" appearance="plain" size="l" data-confirm="no" data-focus-key="confirm-no">
        <ha-icon icon="mdi:close"></ha-icon>
        <span class="btn-label">${escapeHtml(t["admin.action.cancel"])}</span>
      </ha-button>
      <ha-button slot="primaryAction" ${confirmAttrs} size="l" data-confirm="yes" data-focus-key="confirm-yes">
        <ha-icon icon="mdi:check"></ha-icon>
        <span class="btn-label">${escapeHtml(label)}</span>
      </ha-button>
    </ha-dialog>`;
  }

  _renderConfirmExtra(t, spec) {
    if (spec.service !== "publish_schedule") {
      if (spec.service === "adopt_schedule") {
        return "";
      }
      return "";
    }
    const schedule = spec.params && spec.params.schedule;
    const summary = this._scheduleSummary(t, schedule);
    const draft = this._normalizeScheduleMapping(schedule);
    const esp = this._normalizeScheduleMapping(this._planningEsp);
    const diffHtml = esp && draft ? this._renderPlanningDiff(t, esp, draft) : "";
    return `<p class="dialog-summary">${escapeHtml(summary)}</p>${diffHtml}`;
  }

  _renderStatus(t) {
    const text = this._statusText(t);
    if (!text) return "";
    let alertType = "info";
    const key = this._status ? this._status.key : "";
    if (
      key === "admin.status.confirmed" ||
      key === "admin.planning.draft_saved" ||
      key === "admin.planning.draft_saved_at" ||
      key === "admin.planning.draft_saved_observe" ||
      key === "admin.planning.adopted" ||
      key === "admin.planning.adopted_stove" ||
      key === "admin.planning.published"
    ) {
      alertType = "success";
    } else if (
      key === "admin.status.refused" ||
      key === "admin.planning.state.refused" ||
      key === "admin.planning.state.timeout" ||
      key === "admin.action.reset_cause_required" ||
      key === "admin.action.sync_epoch_invalid" ||
      key === "admin.planning.invalid_status" ||
      key === "admin.planning.esp_invalid" ||
      key === "admin.planning.err.invalid_schedule"
    ) {
      alertType = "error";
    } else if (
      key === "admin.status.uncertain" ||
      key === "admin.planning.not_confirmed" ||
      key === "admin.planning.publish_disabled_note" ||
      key === "admin.planning.limit_reached"
    ) {
      alertType = "warning";
    }
    return `<ha-alert alert-type="${escapeHtml(alertType)}">${escapeHtml(text)}</ha-alert>`;
  }

  _focusFirstInvalid() {
    if (!this.shadowRoot) return false;
    const target = this.shadowRoot.querySelector('[aria-invalid="true"]');
    if (!target) return false;
    if (typeof target.focus === "function") target.focus();
    if (typeof target.scrollIntoView === "function") {
      try {
        target.scrollIntoView({ block: "nearest", inline: "nearest" });
      } catch (err) {
        // Scroll is best-effort.
      }
    }
    return true;
  }

  _syncPlanningErrors() {
    return this._planningErrors();
  }

  _resetPlanningOutcome() {
    if (this._planningBusy()) return;
    if (this._publishPhase !== "idle") {
      this._publishPhase = "idle";
      this._planningOutcomeDetail = "";
    }
    if (
      this._status &&
      (this._status.key === "admin.planning.state.refused" ||
        this._status.key === "admin.planning.state.timeout")
    ) {
      this._status = null;
    }
  }

  _setPlanningFieldRaw(field, raw) {
    if (!this._planningEdit) return;
    this._planningEdit[field] = String(raw === null || raw === undefined ? "" : raw).slice(0, 5);
    this._planningDirty = true;
    this._resetPlanningOutcome();
    this._planningSkipField = field;
    if (this._planningRefreshTimer) clearTimeout(this._planningRefreshTimer);
    this._planningRefreshTimer = setTimeout(() => {
      this._planningRefreshTimer = null;
      this._planningSkipField = null;
      if (this._pending) {
        this._pendingRender = true;
        return;
      }
      this.render();
    }, 280);
  }

  _applyPlanningField(field, raw, final) {
    if (!this._planningEdit || this._planningBusy() || this._busy) return;
    this._resetPlanningOutcome();
    const value = String(raw === null || raw === undefined ? "" : raw).trim();
    const minute = this._parsePlanningTime(value);
    const prevStart = String(this._planningEdit.jourStart || "");
    const prevEnd = String(this._planningEdit.jourEnd || "");
    this._planningSkipField = null;
    if (minute !== null) {
      const normalized = this._formatClockShort(minute);
      this._planningEdit[field] = normalized;
      this._planningDirty = true;
      if (normalized !== (field === "jourStart" ? prevStart : prevEnd)) {
        this._planningAdjust = {
          range:
            this._formatClockShort(
              this._parsePlanningTime(String(this._planningEdit.jourEnd || "")) || 0
            ) +
            "–" +
            this._formatClockShort(
              this._parsePlanningTime(String(this._planningEdit.jourStart || "")) || 0
            ),
          prev: { jourStart: prevStart, jourEnd: prevEnd },
        };
      }
    } else {
      this._planningEdit[field] = value.slice(0, 5);
      this._planningDirty = true;
    }
    if (this._planningRefreshTimer) {
      clearTimeout(this._planningRefreshTimer);
      this._planningRefreshTimer = null;
    }
    if (final) this.render();
  }

  _stepPlanningTemp(which, direction) {
    if (!this._planningEdit || this._planningBusy() || this._busy) return;
    this._resetPlanningOutcome();
    const key = which === "day" ? "jourTemp" : "nuitTemp";
    const current = Number(this._planningEdit[key]);
    if (!Number.isFinite(current)) return;
    const rounded = Math.round(current);
    const next = Math.max(
      TEMP_RANGE.min,
      Math.min(TEMP_RANGE.max, rounded + (direction === "inc" ? TEMP_RANGE.step : -TEMP_RANGE.step))
    );
    if (next === rounded) {
      this._status = { key: "admin.planning.limit_reached", temp: next };
      this.render();
      return;
    }
    this._planningEdit[key] = next;
    this._planningDirty = true;
    this._status = null;
    this.render();
  }

  render() {
    if (!this.shadowRoot) return;
    const focus = this._captureFocus();
    this._pendingRender = false;
    const lang = (this._hass && this._hass.language) || "fr";
    const t = adminStrings(lang);
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
          font-family: inherit;
          font-size: var(--ha-font-size-m, 16px);
          line-height: var(--ha-line-height-normal, 1.5);
        }
        * { box-sizing: border-box; }
        ha-card {
          --ha-card-border-radius: var(--ha-border-radius-l, 16px);
        }
        .wrap {
          max-width: 1100px;
          margin: 0 auto;
          padding: var(--ha-space-4, 16px);
          display: flex;
          flex-direction: column;
          gap: var(--ha-space-4, 16px);
        }
        .view-head {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          justify-content: space-between;
          gap: var(--ha-space-2, 8px);
          padding: var(--ha-space-4, 16px);
        }
        .view-title {
          margin: 0;
          font-size: var(--ha-font-size-xl, 20px);
          font-weight: var(--ha-font-weight-bold, 700);
        }
        .authority-pill, .pill {
          display: inline-flex;
          align-items: center;
          gap: var(--ha-space-1, 4px);
          padding: var(--ha-space-1, 4px) var(--ha-space-3, 12px);
          border-radius: var(--ha-border-radius-full, 999px);
          border: 1px solid var(--ha-color-border-secondary, var(--divider-color, currentColor));
          font-size: var(--ha-font-size-s, 14px);
        }
        .pill--ok { color: var(--ha-color-success, var(--success-color, currentColor)); }
        .pill--warn { color: var(--ha-color-warning, var(--warning-color, currentColor)); }
        .pill--danger { color: var(--ha-color-danger, var(--error-color, currentColor)); }
        .pill--muted { color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor)); }
        .tabs {
          display: flex;
          flex-wrap: wrap;
          gap: var(--ha-space-2, 8px);
          padding: 0 var(--ha-space-4, 16px) var(--ha-space-4, 16px);
        }
        .tabs ha-button, ha-button {
          min-height: var(--ha-button-min-height, 48px);
          --ha-button-height: var(--ha-button-min-height, 48px);
          font-size: var(--ha-font-size-m, 16px);
        }
        .card-content {
          display: flex;
          flex-direction: column;
          gap: var(--ha-space-3, 12px);
          padding: var(--ha-space-4, 16px);
        }
        h3, h4 {
          font-size: var(--ha-font-size-l, 18px);
          margin: 0;
          display: flex;
          align-items: center;
          gap: var(--ha-space-2, 8px);
        }
        .section-head {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          justify-content: space-between;
          gap: var(--ha-space-2, 8px);
        }
        .head-pills { display: flex; flex-wrap: wrap; gap: var(--ha-space-2, 8px); }
        .admin-section, .capabilities-card, .plan-root {
          display: flex;
          flex-direction: column;
          gap: var(--ha-space-3, 12px);
          padding: var(--ha-space-3, 12px);
          border-radius: var(--ha-border-radius-m, 12px);
        }
        .plan-summary {
          display: grid;
          grid-template-columns: 1fr;
          gap: var(--ha-space-3, 12px);
          padding: var(--ha-space-3, 12px);
          border-radius: var(--ha-border-radius-m, 12px);
          border: 1px solid var(--ha-color-border-secondary, var(--divider-color, currentColor));
        }
        .world { display: flex; flex-direction: column; gap: var(--ha-space-1, 4px); }
        .world-label, .label { font-weight: var(--ha-font-weight-medium, 500); font-size: var(--ha-font-size-m, 16px); }
        .world-line, .world-sub, .plan-status-text { margin: 0; font-size: var(--ha-font-size-m, 16px); }
        .world-sub, .help, .meta { font-size: var(--ha-font-size-s, 14px); color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor)); }
        .note, .reason, .slot-linked-note, .adjust-note {
          display: flex;
          align-items: center;
          gap: var(--ha-space-2, 8px);
          font-size: var(--ha-font-size-s, 14px);
          color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor));
        }
        .note--warn, .reason { color: var(--ha-color-warning, var(--warning-color, currentColor)); }
        .slot-grid, .controls, .control-row, .native-charts, .group, .slot-times {
          display: grid;
          grid-template-columns: 1fr;
          gap: var(--ha-space-3, 12px);
        }
        .slot-card {
          display: flex;
          flex-direction: column;
          gap: var(--ha-space-3, 12px);
          padding: var(--ha-space-3, 12px);
          border-radius: var(--ha-border-radius-m, 12px);
          border: 1px solid var(--ha-color-border-secondary, var(--divider-color, currentColor));
        }
        .slot-head {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          justify-content: space-between;
          gap: var(--ha-space-2, 8px);
        }
        .slot-times { grid-template-columns: 1fr; }
        .slot-times--linked, .time-sep {
          display: flex;
          align-items: center;
          gap: var(--ha-space-2, 8px);
        }
        .slot-time-static {
          font-size: var(--ha-font-size-l, 18px);
          font-weight: var(--ha-font-weight-bold, 700);
          font-variant-numeric: tabular-nums;
          min-height: 48px;
          display: inline-flex;
          align-items: center;
        }
        .field { display: flex; flex-direction: column; gap: var(--ha-space-1, 4px); }
        .field label { font-size: var(--ha-font-size-m, 16px); font-weight: var(--ha-font-weight-medium, 500); }
        .time-input {
          min-height: var(--ha-button-min-height, 48px);
          font-size: var(--ha-font-size-m, 16px);
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
          background: transparent;
          border: 1px solid var(--ha-color-border-secondary, var(--divider-color, currentColor));
          border-radius: var(--ha-border-radius-s, 8px);
          padding: var(--ha-space-2, 8px);
          font-variant-numeric: tabular-nums;
        }
        .time-input[aria-invalid="true"] {
          border-color: var(--ha-color-danger, var(--error-color, currentColor));
        }
        .field-error {
          font-size: var(--ha-font-size-s, 14px);
          color: var(--ha-color-danger, var(--error-color, currentColor));
        }
        .field-error[hidden] { display: none; }
        .temp-stepper {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: var(--ha-space-2, 8px);
        }
        .temp-value {
          min-width: 56px;
          text-align: center;
          font-size: var(--ha-font-size-xl, 20px);
          font-weight: var(--ha-font-weight-bold, 700);
          font-variant-numeric: tabular-nums;
        }
        .plan-actions, .control-row, .plan-outcome {
          display: flex;
          flex-wrap: wrap;
          gap: var(--ha-space-2, 8px);
          align-items: center;
        }
        .plan-actions ha-button, .control-row ha-button {
          min-height: var(--ha-button-min-height, 48px);
        }
        .error-summary, .plan-error-summary {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: var(--ha-space-2, 8px);
          padding: var(--ha-space-2, 8px);
          border-radius: var(--ha-border-radius-s, 8px);
          border: 1px solid var(--ha-color-danger, var(--error-color, currentColor));
          font-size: var(--ha-font-size-m, 16px);
        }
        .error-summary ul { margin: 0; padding-left: var(--ha-space-4, 16px); }
        .daybar { display: flex; flex-direction: column; gap: var(--ha-space-2, 8px); }
        .daybar-track {
          position: relative;
          height: 28px;
          border-radius: var(--ha-border-radius-s, 8px);
          border: 1px solid var(--ha-color-border-secondary, var(--divider-color, currentColor));
          overflow: hidden;
        }
        .daybar-seg, .daybar-ghost, .daybar-now { position: absolute; top: 0; bottom: 0; }
        .daybar-seg--day {
          background: var(--ha-color-primary, var(--primary-color, currentColor));
          opacity: 0.7;
        }
        .daybar-seg--night {
          background-image: repeating-linear-gradient(45deg, var(--ha-color-text-secondary, currentColor) 0 2px, transparent 2px 6px);
          border-left: 1px solid var(--ha-color-border-secondary, currentColor);
          border-right: 1px solid var(--ha-color-border-secondary, currentColor);
        }
        .daybar-ghost--day, .daybar-ghost--night { border: 2px dashed var(--ha-color-text-primary, currentColor); opacity: 0.8; }
        .daybar-ghost--night { border-style: dotted; }
        .daybar-now { width: 3px; background: var(--ha-color-danger, var(--error-color, currentColor)); }
        .daybar-ticks { display: flex; justify-content: space-between; font-size: var(--ha-font-size-s, 14px); color: var(--ha-color-text-secondary, currentColor); }
        .daybar-legend { display: flex; flex-wrap: wrap; gap: var(--ha-space-3, 12px); margin: 0; padding: 0; list-style: none; font-size: var(--ha-font-size-s, 14px); }
        .daybar-legend li { display: inline-flex; align-items: center; gap: var(--ha-space-1, 4px); }
        .legend-swatch { display: inline-block; width: 18px; height: 10px; border: 1px solid var(--ha-color-border-secondary, currentColor); }
        .legend-swatch--day { background: var(--ha-color-primary, var(--primary-color, currentColor)); opacity: 0.7; }
        .legend-swatch--night { background-image: repeating-linear-gradient(45deg, var(--ha-color-text-secondary, currentColor) 0 2px, transparent 2px 5px); }
        .legend-swatch--ghost { border: 2px dashed var(--ha-color-text-primary, currentColor); }
        .legend-swatch--now { width: 4px; background: var(--ha-color-danger, var(--error-color, currentColor)); }
        .rules-list, .diff-list, .alert-list, .capability-list { margin: 0; padding-left: var(--ha-space-4, 16px); font-size: var(--ha-font-size-m, 16px); }
        .diff-list { list-style: none; padding-left: 0; }
        .diff-list li { display: flex; align-items: center; gap: var(--ha-space-2, 8px); }
        .empty-line { display: flex; align-items: center; gap: var(--ha-space-2, 8px); margin: 0; font-size: var(--ha-font-size-m, 16px); color: var(--ha-color-text-secondary, currentColor); }
        .connectivity-banner {
          display: flex;
          align-items: flex-start;
          gap: var(--ha-space-2, 8px);
          padding: var(--ha-space-3, 12px);
          border-radius: var(--ha-border-radius-m, 12px);
          border: 1px solid var(--ha-color-warning, var(--warning-color, currentColor));
          font-size: var(--ha-font-size-m, 16px);
        }
        .connectivity-banner--offline, .connectivity-banner--degraded {
          border-color: var(--ha-color-danger, var(--error-color, currentColor));
        }
        .connectivity-text { display: flex; flex-direction: column; gap: var(--ha-space-1, 4px); }
        table { width: 100%; border-collapse: collapse; }
        th, td {
          text-align: left;
          padding: var(--ha-space-2, 8px);
          border-bottom: 1px solid var(--ha-color-border-secondary, var(--divider-color, currentColor));
          vertical-align: top;
          font-size: var(--ha-font-size-m, 16px);
          word-break: break-word;
        }
        th {
          width: 38%;
          color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor));
          font-weight: var(--ha-font-weight-medium, 500);
        }
        a, .download-link {
          color: var(--ha-color-primary, var(--primary-color, currentColor));
          font-weight: var(--ha-font-weight-bold, 700);
          display: inline-flex;
          align-items: center;
          gap: var(--ha-space-1, 4px);
          min-height: var(--ha-button-min-height, 48px);
          font-size: var(--ha-font-size-m, 16px);
        }
        ha-form, ha-selector {
          display: block;
          min-height: var(--ha-button-min-height, 48px);
          font-size: var(--ha-font-size-m, 16px);
        }
        ha-expansion-panel {
          display: block;
          font-size: var(--ha-font-size-m, 16px);
        }
        .dialog-body {
          display: flex;
          flex-direction: column;
          gap: var(--ha-space-3, 12px);
          padding: var(--ha-space-4, 16px);
          font-size: var(--ha-font-size-m, 16px);
        }
        .dialog-summary { margin: 0; font-size: var(--ha-font-size-m, 16px); }
        .native-charts > div {
          border-radius: var(--ha-border-radius-m, 12px);
          overflow: hidden;
        }
        .native-charts [data-native-card][hidden] { display: none; }
        :focus-visible {
          outline: 3px solid var(--ha-color-primary, var(--primary-color, currentColor));
          outline-offset: 2px;
        }
        @media (min-width: 700px) {
          .slot-grid { grid-template-columns: 1fr 1fr; }
          .plan-summary { grid-template-columns: 1fr 1fr; }
        }
      </style>
      <div class="wrap" role="main" aria-label="${escapeHtml(t["admin.title"])}">
        ${this._renderHeader(t)}
        ${this._renderConnectivity(t)}
        ${this._renderTabPanel(t)}
        ${this._renderConfirm(t)}
        <div class="status-zone" role="status" aria-live="polite">${this._renderStatus(t)}</div>
      </div>
    `;
    this.shadowRoot.querySelectorAll("[data-tab]").forEach((button) => {
      button.addEventListener("click", () => {
        this._tab = button.getAttribute("data-tab") || "diagnostic";
        this.render();
      });
    });
    const tablist = this.shadowRoot.querySelector(".tabs");
    if (tablist) {
      tablist.onkeydown = (event) => {
        const keys = ["diagnostic", "planning", "security"];
        const current = Math.max(0, keys.indexOf(this._tab));
        let next = null;
        if (event.key === "ArrowRight") next = (current + 1) % keys.length;
        else if (event.key === "ArrowLeft") next = (current + keys.length - 1) % keys.length;
        else if (event.key === "Home") next = 0;
        else if (event.key === "End") next = keys.length - 1;
        if (next === null) return;
        event.preventDefault();
        this._tab = keys[next];
        this.render();
        this._restoreFocus({ key: "tab-" + this._tab, start: null, end: null });
      };
    }
    this.shadowRoot.querySelectorAll("[data-prepare]").forEach((button) => {
      button.addEventListener("click", () => {
        this._onPrepareClick(button.getAttribute("data-prepare") || "");
      });
    });
    const confirmButtons = this.shadowRoot.querySelectorAll("[data-confirm]");
    this.shadowRoot.querySelectorAll("[data-confirm], [data-planning-action], [data-planning-temp], [data-planning-shortcut]").forEach((button) => {
      button.addEventListener("click", () => {
        if (button.hasAttribute("data-confirm")) {
          this._onConfirm(button.getAttribute("data-confirm") || "");
          return;
        }
        if (button.hasAttribute("data-planning-temp")) {
          const which = button.getAttribute("data-planning-temp") || "day";
          const direction = button.getAttribute("data-planning-dir") || "inc";
          this._stepPlanningTemp(which, direction);
          return;
        }
        if (button.hasAttribute("data-planning-shortcut")) {
          const field = button.getAttribute("data-planning-shortcut-field") || "jourStart";
          const value = button.getAttribute("data-planning-shortcut") || "";
          this._applyPlanningField(field, value, true);
          return;
        }
        const action = button.getAttribute("data-planning-action") || "";
        if (action === "focus-invalid") {
          this._focusFirstInvalid();
        } else if (action === "restore") {
          if (this._planningAdjust && this._planningAdjust.prev && this._planningEdit) {
            this._planningEdit.jourStart = this._planningAdjust.prev.jourStart;
            this._planningEdit.jourEnd = this._planningAdjust.prev.jourEnd;
            this._planningAdjust = null;
            this._planningDirty = true;
            this.render();
          }
        } else if (action === "retry-publish") {
          this._publishPhase = "idle";
          this._planningOutcomeDetail = "";
          this._onPlanningPrepare("schedule_publish");
        } else if (action === "check-stove") {
          this._tab = "diagnostic";
          this.render();
        }
      });
    });
    void confirmButtons.length;
    this.shadowRoot.querySelectorAll("[data-planning-field]").forEach((input) => {
      const field = input.getAttribute("data-planning-field") || "";
      input.oninput = () => {
        this._setPlanningFieldRaw(field, input.value);
      };
      input.onblur = () => {
        this._applyPlanningField(field, input.value, true);
      };
    });
    const wrap = this.shadowRoot.querySelector(".wrap");
    if (wrap) {
      wrap.onfocusout = () => {
        setTimeout(() => {
          if (this._pendingRender && !this._pending && !this._isUserEditing()) {
            this._pendingRender = false;
            this.render();
          }
        }, 0);
      };
    }
    const dialog = this.shadowRoot.querySelector("ha-dialog");
    if (dialog) {
      dialog.addEventListener("closed", () => {
        this._onDialogClosed();
      });
    }
    this.shadowRoot.querySelectorAll("ha-expansion-panel").forEach((panel) => {
      panel.addEventListener("expanded-changed", (event) => {
        const key = panel.getAttribute("data-panel-key") || "";
        if (!key) return;
        const expanded =
          event && event.detail && typeof event.detail.expanded === "boolean"
            ? event.detail.expanded
            : Boolean(panel.expanded);
        if (this._expanded[key] === expanded) return;
        this._expanded[key] = expanded;
        if (this._pending) {
          this._pendingRender = true;
          return;
        }
        this.render();
      });
    });
    this._configureForms(t, this._runtimeView().adminActions);
    this._mountNativeCards(t);
    this._restoreFocus(focus);
  }
}

if (!customElements.get("edilkamin-admin-panel")) {
  customElements.define("edilkamin-admin-panel", EdilkaminAdminPanel);
}
