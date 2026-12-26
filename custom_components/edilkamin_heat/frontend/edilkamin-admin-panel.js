/*
 * Edilkamin Heat — admin panel (v0.5.1 UX refresh, M3 actions + M4 schedule editor gated).
 * require_admin=True. Tabs: Diagnostics / Schedule / Security.
 * Built on Home Assistant UI kit elements (ha-card, ha-icon, ha-button,
 * ha-alert, ha-dialog, ha-form, ha-selector, ha-expansion-panel) plus built-in
 * Lovelace cards loaded via window.loadCardHelpers(). No external plugin, CDN
 * or network dependency.
 * Strings are an exact embedded copy of ui_strings.PANEL_STRINGS admin keys.
 * Draft save / adopt / publish require a two-step dialog confirmation; publish
 * is disabled unless admin_planning_enabled === true. Actions only call the
 * edilkamin_heat admin service allowlist inside the single service dispatcher.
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
    "admin.security.auto_ignite_reason_detail": "Verrouillé : auto_ignite=true est interdit avant les gates M5.",
    "admin.security.capabilities_summary": "{active} active · {locked} verrouillées",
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
    "admin.security.no_secret": "Secrets masqués dans le fichier.",
    "admin.security.publication": "Publication et journal",
    "admin.security.publication_none": "Aucune écriture",
    "admin.security.ack_note": "Acquittement local, sans envoi.",
    "admin.security.actions_title": "Actions admin",
    "admin.security.actions_locked": "Actions indisponibles en lecture seule",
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
    "admin.confirm.safe_on_consequence": "Le mode safe sera activé : seuls Arrêter et safe restent possibles.",
    "admin.confirm.safe_off_consequence": "Le mode safe sera désactivé.",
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
    "admin.planning.err.time_format": "Format d'heure invalide (HH:MM).",
    "admin.planning.err.dst_gap": "Borne 02:00–02:59 refusée (changement d'heure).",
    "admin.planning.err.zero_length": "Créneau de durée nulle.",
    "admin.planning.err.unsafe_ignition_time": "Début Jour hors 04:00–12:00.",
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
    "admin.planning.reject.generic": "Refusé : programme refusé. Ancien programme conservé."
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
    "admin.security.auto_ignite_reason_detail": "Locked: auto_ignite=true is forbidden before M5 gates.",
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
    "admin.chart.unavailable": "Charts unavailable: Home Assistant cards or entities not available.",
    "admin.chart.no_data": "No temperature available for this bridge.",
    "admin.dialog.title": "Confirmation",
    "admin.action.reset_cause_help": "Reset reason",
    "admin.action.authority_help": "Observation: no write. ESP: commands allowed when conditions are met.",
    "admin.action.sync_epoch": "Timestamp to sync (epoch)",
    "admin.action.sync_epoch_help": "Unix timestamp (seconds)",
    "admin.action.sync_epoch_invalid": "Invalid timestamp (1600000000 to 4102444800).",
    "admin.confirm.safe_on_consequence": "Safe mode will be enabled: only Stop and safe remain possible.",
    "admin.confirm.safe_off_consequence": "Safe mode will be disabled.",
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
    "admin.planning.err.time_format": "Invalid time format (HH:MM).",
    "admin.planning.err.dst_gap": "02:00–02:59 boundary refused (DST).",
    "admin.planning.err.zero_length": "Zero-length slot.",
    "admin.planning.err.unsafe_ignition_time": "Day start outside 04:00–12:00.",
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
    "admin.planning.reject.generic": "Refused: schedule rejected. Previous schedule kept."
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

const DEFAULT_SCHEDULE_MAPPING = {
  version: 1,
  slots: [
    { id: "jour", start: "07:00", end: "21:00", temperature_dc: 200 },
    { id: "nuit", start: "21:00", end: "07:00", temperature_dc: 170 },
  ],
  fallback: { temperature_dc: 170 },
  outside: "eco",
};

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
    this._status = null;
    this._expanded = {};
    this._formState = { cause: "", authority: "shadow", epoch: null };
    this._planningEdit = null;
    this._planningDirty = false;
    this._planningSourceSig = "";
    this._planningEsp = null;
    this._cardHelpers = null;
    this._cardHelpersPromise = null;
    this._nativeCards = {};
  }

  set hass(value) {
    this._hass = value;
    this._updateNativeCardHass();
    if (this._pending) {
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
    if (this._pending) {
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

  _autoIgniteView() {
    const value = this._value("auto_ignite", "off");
    const p = "auto_ignite_";
    const state = this._findState("auto_ignite");
    const attrs = (state && state.attributes) || {};
    const rawCurrent = attrs[p + "current_firmware"];
    return {
      value: value,
      capability: attrs.firmware_capability === true,
      capabilityAnnounced: attrs.firmware_capability_announced === true,
      u1: attrs.u1_resolved === true,
      u1Announced: attrs.u1_resolved_announced === true,
      diagFresh: attrs.diag_fresh === true,
      diagProvenance: attrs.diag_provenance ? String(attrs.diag_provenance) : "",
      killSwitch: attrs.kill_switch_active === true,
      killState: attrs.kill_switch_state ? String(attrs.kill_switch_state) : "inactive",
      killConfirmed: attrs.kill_switch_firmware_confirmed_false === true,
      current: rawCurrent === true ? true : rawCurrent === false ? false : null,
      currentFresh: attrs[p + "current_firmware_fresh"] === true,
      effective: attrs[p + "effective"] === true,
      lockReason: attrs.lock_reason ? String(attrs.lock_reason) : "",
    };
  }

  _runtimeView() {
    const adminActions = this._adminActionsEnabled();
    const adminPlanning = this._adminPlanningEnabled();
    const parentActions = Boolean(this._config && this._config.parent_actions_enabled === true);
    const autoView = this._autoIgniteView();
    const autoActive = autoView.effective === true;
    const anyActive = Boolean(
      parentActions || adminActions || adminPlanning || autoActive
    );
    return {
      adminActions: adminActions,
      adminPlanning: adminPlanning,
      parentActions: parentActions,
      autoView: autoView,
      autoActive: autoActive,
      anyActive: anyActive,
    };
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

  _statusText(t) {
    if (!this._status) return "";
    const template = t[this._status.key];
    if (!template) return "";
    if (this._status.reason !== undefined) {
      return template.replace("{reason}", String(this._status.reason));
    }
    return template;
  }

  _isExpanded(key, defaultOpen) {
    if (this._expanded[key] === undefined) return Boolean(defaultOpen);
    return Boolean(this._expanded[key]);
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
      return key ? String(key) : null;
    } catch (err) {
      return null;
    }
  }

  _restoreFocus(key) {
    if (!key || !this.shadowRoot) return;
    try {
      const selector = '[data-focus-key="' + String(key).replace(/"/g, "") + '"]';
      const target = this.shadowRoot.querySelector(selector);
      if (target && typeof target.focus === "function") target.focus();
    } catch (err) {
      // Focus restore is best-effort and never breaks state updates.
    }
  }

  _renderDiagnostic(t) {
    const alertsAttrs = this._attrs("active_alerts");
    const alerts = Array.isArray(alertsAttrs.alerts) ? alertsAttrs.alerts : [];
    const alertsSecondary = alerts.length
      ? t["admin.diag.alerts_count"].replace("{count}", String(alerts.length))
      : t["admin.diag.no_active_alerts"];
    const alertsBody = alerts.length
      ? `<ul class="alert-list">${alerts
          .map((item) => {
            const title = item.title || item.key || "";
            const ackText = item.acknowledged
              ? t["admin.diag.alert_ack"]
              : t["admin.diag.alert_open"];
            return `<li><strong>${escapeHtml(title)}</strong> <span class="meta">${escapeHtml(item.severity)} · ${escapeHtml(ackText)}</span><div>${escapeHtml(item.admin_message || "")}</div></li>`;
          })
          .join("")}</ul>`
      : `<div class="help">${escapeHtml(t["admin.diag.no_active_alerts"])}</div>`;
    const heatingState = this._findState("heating_state");
    const freshness = (heatingState && heatingState.attributes) || {};
    const heatingKnown = Boolean(
      heatingState &&
      heatingState.state !== "unknown" &&
      heatingState.state !== "unavailable" &&
      heatingState.state !== ""
    );
    const freshnessProven = Boolean(
      freshness.stale === false || freshness.fresh === true
    );
    const freshnessStale = Boolean(
      freshness.stale === true || freshness.fresh === false
    );
    const yes = t["admin.diag.yes"];
    const no = t["admin.diag.no"];
    const freshText = freshnessStale
      ? no
      : heatingKnown && freshnessProven
        ? yes
        : t["admin.diag.unknown"];
    const healthBody = `<table>
      ${this._row(t["admin.diag.bridge"], this._value("bridge_online", t["admin.diag.unknown"]))}
      ${this._row(t["admin.diag.stove_reachable"], this._value("stove_reachable", t["admin.diag.unknown"]))}
      ${this._row(t["admin.diag.freshness"], freshText)}
      ${this._row(t["admin.diag.time_valid"], this._value("time_valid", t["admin.diag.unknown"]))}
      ${this._row(t["admin.diag.authority"], this._value("authority_mode", t["admin.diag.unknown"]))}
      ${this._row(t["admin.diag.last_result"], this._value("last_result", "—"))}
    </table>`;
    const chartsBody = `
      <div class="native-charts">
        <div data-native-card="admin-gauge-target" hidden></div>
        <div data-native-card="admin-gauge-room" hidden></div>
        <div data-native-card="admin-sparkline-room" hidden></div>
        <div data-native-card="admin-history" hidden></div>
        <div data-native-card="admin-chart-fallback" hidden></div>
      </div>`;
    const entryId = (this._config && this._config.entry_id) || "config_entry";
    const diagUrl = String(
      t["admin.diag.download_url"] || "/api/diagnostics/config_entry/{entry_id}"
    ).replace("{entry_id}", encodeURIComponent(entryId));
    const rawBody = `
      <a href="${escapeHtml(diagUrl)}" target="_blank" rel="noopener" data-focus-key="diag-download"><ha-icon icon="mdi:download"></ha-icon> ${escapeHtml(t["admin.diag.download"])}</a>
      <div class="help">${escapeHtml(t["admin.diag.raw_states_note"])}</div>`;
    const alertKeys =
      alerts
        .map((item) => String(item.key || ""))
        .filter(Boolean)
        .join(", ") || t["admin.diag.none"];
    const techBody = `<table>
      ${this._row(t["admin.diag.planner_state"], this._value("planner_state", t["admin.diag.unknown"]))}
      ${this._row(t["admin.diag.heartbeat_age_s"], freshness.age_s === undefined ? "—" : String(freshness.age_s))}
      ${this._row(t["admin.planning.schedule_state"], this._value("schedule_status", "—"))}
      ${this._row(t["admin.planning.hash"], this._value("schedule_hash", "—"))}
      ${this._row(t["admin.diag.raw_states"], this._value("raw_states", "—"))}
      ${this._row(t["admin.diag.journal"], this._value("journal", "—"))}
      ${this._row(t["admin.security.observe"], this._value("observation_mode", t["admin.diag.unknown"]))}
      ${this._row(t["admin.security.alert_section"], alertKeys)}
    </table>`;
    const alertsExpanded = this._isExpanded("diag-alerts", alerts.length > 0);
    const healthExpanded = this._isExpanded("diag-health", true);
    const chartsExpanded = this._isExpanded("diag-charts", false);
    const rawExpanded = this._isExpanded("diag-raw", false);
    const techExpanded = this._isExpanded("diag-tech", false);
    return `
      <h3><ha-icon icon="mdi:chart-line"></ha-icon> ${escapeHtml(t["admin.diag.title"])}</h3>
      <ha-expansion-panel data-panel-key="diag-alerts" data-focus-key="panel-diag-alerts" header="${escapeHtml(t["admin.diag.active_alerts"])}" secondary="${escapeHtml(alertsSecondary)}" outlined${alertsExpanded ? " expanded" : ""}>
        ${alertsExpanded ? alertsBody : ""}
      </ha-expansion-panel>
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
    const source = this._normalizeScheduleMapping(mapping) || DEFAULT_SCHEDULE_MAPPING;
    const findSlot = (slotId) =>
      source.slots.find((slot) => slot && slot.id === slotId) || {};
    const jour = findSlot("jour");
    const nuit = findSlot("nuit");
    const fallback = (source.fallback && source.fallback.temperature_dc) || 170;
    const timeText = (value, fallbackText) =>
      typeof value === "string" && value.trim()
        ? value.trim().slice(0, 5)
        : fallbackText;
    const tempC = (value, fallbackValue) =>
      typeof value === "number" && Number.isFinite(value)
        ? value / 10
        : fallbackValue;
    return {
      jourStart: timeText(jour.start, "07:00"),
      jourEnd: timeText(jour.end, "21:00"),
      jourTemp: tempC(jour.temperature_dc, 20),
      nuitStart: timeText(nuit.start, "21:00"),
      nuitEnd: timeText(nuit.end, "07:00"),
      nuitTemp: tempC(nuit.temperature_dc, 17),
      fallbackTemp: tempC(fallback, 17),
    };
  }

  _planningEditToMapping() {
    const edit = this._planningEdit || this._editFromMapping(DEFAULT_SCHEDULE_MAPPING);
    const normalizeTime = (value, fallbackText) => {
      if (typeof value !== "string") return fallbackText;
      const trimmed = value.trim();
      if (!trimmed) return fallbackText;
      return trimmed.length > 5 ? trimmed.slice(0, 5) : trimmed;
    };
    const toDc = (value) => {
      const number = Number(value);
      return Number.isFinite(number) ? Math.round(number * 10) : 0;
    };
    return {
      version: 1,
      slots: [
        {
          id: "jour",
          start: normalizeTime(edit.jourStart, "07:00"),
          end: normalizeTime(edit.jourEnd, "21:00"),
          temperature_dc: toDc(edit.jourTemp),
        },
        {
          id: "nuit",
          start: normalizeTime(edit.nuitStart, "21:00"),
          end: normalizeTime(edit.nuitEnd, "07:00"),
          temperature_dc: toDc(edit.nuitTemp),
        },
      ],
      fallback: { temperature_dc: toDc(edit.fallbackTemp) },
      outside: "eco",
    };
  }

  _ensurePlanningState() {
    const scheduleAttrs = this._attrs("schedule_hash");
    const espMapping = this._normalizeScheduleMapping(scheduleAttrs.schedule);
    const draftMapping = this._normalizeScheduleMapping(scheduleAttrs.draft);
    this._planningEsp = espMapping;
    const signature = [
      String(scheduleAttrs.draft_hash || ""),
      String(scheduleAttrs.esp_hash || ""),
      String(scheduleAttrs.draft_updated_at || ""),
      scheduleAttrs.draft_divergent === true ? "1" : "0",
      draftMapping ? "draft" : "no-draft",
    ].join("|");
    if (!this._planningEdit) {
      this._planningEdit = this._editFromMapping(draftMapping || espMapping);
      this._planningSourceSig = signature;
      this._planningDirty = false;
    } else if (!this._planningDirty && signature !== this._planningSourceSig) {
      this._planningEdit = this._editFromMapping(draftMapping || espMapping);
      this._planningSourceSig = signature;
    }
    return this._planningEdit;
  }

  _applyPlanningForm(value) {
    const current = this._planningEdit || this._editFromMapping(DEFAULT_SCHEDULE_MAPPING);
    const data = value && typeof value === "object" ? value : {};
    const normalizeTime = (raw, fallbackText) => {
      if (raw === undefined || raw === null) return fallbackText;
      const text = String(raw).trim();
      return text ? text.slice(0, 5) : fallbackText;
    };
    const numberOrKeep = (raw, fallbackValue) => {
      if (raw === undefined || raw === null || raw === "") return fallbackValue;
      const number = Number(raw);
      return Number.isFinite(number) ? number : fallbackValue;
    };
    this._planningEdit = {
      jourStart: normalizeTime(data.jour_start, current.jourStart),
      jourEnd: normalizeTime(data.jour_end, current.jourEnd),
      jourTemp: numberOrKeep(data.jour_temperature, current.jourTemp),
      nuitStart: normalizeTime(data.nuit_start, current.nuitStart),
      nuitEnd: normalizeTime(data.nuit_end, current.nuitEnd),
      nuitTemp: numberOrKeep(data.nuit_temperature, current.nuitTemp),
      fallbackTemp: numberOrKeep(data.fallback_temperature, current.fallbackTemp),
    };
    this._planningDirty = true;
  }

  _parsePlanningTime(text) {
    if (typeof text !== "string") return null;
    const match = text.trim().match(/^([0-9]{2}):([0-9]{2})$/);
    if (!match) return null;
    const hours = Number(match[1]);
    const minutes = Number(match[2]);
    if (!Number.isFinite(hours) || !Number.isFinite(minutes)) return null;
    if (hours > 23 || minutes > 59) return null;
    return hours * 60 + minutes;
  }

  _planningErrors() {
    const edit = this._planningEdit || this._editFromMapping(DEFAULT_SCHEDULE_MAPPING);
    const errors = [];
    const timeFields = [
      ["jourStart", true],
      ["jourEnd", false],
      ["nuitStart", false],
      ["nuitEnd", false],
    ];
    const minutes = {};
    for (const [field] of timeFields) {
      const minute = this._parsePlanningTime(String(edit[field] === undefined ? "" : edit[field]));
      minutes[field] = minute;
      if (minute === null) {
        errors.push("admin.planning.err.time_format");
      } else if (minute >= 120 && minute <= 179) {
        errors.push("admin.planning.err.dst_gap");
      }
    }
    const temps = [edit.jourTemp, edit.nuitTemp, edit.fallbackTemp];
    for (const rawTemp of temps) {
      const temp = Number(rawTemp);
      if (!Number.isFinite(temp) || temp < 17 || temp > 23) {
        errors.push("admin.planning.err.temperature_range");
      } else if (!Number.isInteger(temp)) {
        errors.push("admin.planning.err.temperature_step");
      }
    }
    const outside = "eco";
    if (outside !== "eco") errors.push("admin.planning.err.outside_mode");
    if (minutes.jourStart !== null && minutes.jourEnd !== null) {
      if (minutes.jourStart === minutes.jourEnd) errors.push("admin.planning.err.zero_length");
    }
    if (minutes.nuitStart !== null && minutes.nuitEnd !== null) {
      if (minutes.nuitStart === minutes.nuitEnd) errors.push("admin.planning.err.zero_length");
    }
    if (minutes.jourStart !== null && (minutes.jourStart < 240 || minutes.jourStart > 720)) {
      errors.push("admin.planning.err.unsafe_ignition_time");
    }
    if (
      minutes.jourStart !== null &&
      minutes.jourEnd !== null &&
      minutes.nuitStart !== null &&
      minutes.nuitEnd !== null
    ) {
      const j1 = minutes.jourStart;
      const j2 = minutes.jourEnd;
      const n1 = minutes.nuitStart;
      const n2 = minutes.nuitEnd;
      if (j1 !== j2 && n1 !== n2) {
        const a1 = j1 < j2;
        const a2 = n1 < n2;
        let overlap = false;
        if (a1 && a2) overlap = j1 < n2 && n1 < j2;
        else if (a1 && !a2) overlap = !(j2 <= n1 && j1 >= n2);
        else if (!a1 && a2) overlap = !(n2 <= j1 && n1 >= j2);
        else overlap = true;
        if (overlap) errors.push("admin.planning.err.overlap");
      }
    }
    return Array.from(new Set(errors));
  }

  _preview24h(mapping) {
    const source = this._normalizeScheduleMapping(mapping);
    if (!source) return [];
    const slots = {};
    for (const slot of source.slots) {
      const start = this._parsePlanningTime(slot.start);
      const end = this._parsePlanningTime(slot.end);
      if (start === null || end === null) return [];
      slots[slot.id] = {
        start,
        end,
        temperature_dc: Number(slot.temperature_dc) || 0,
      };
    }
    if (!slots.jour || !slots.nuit) return [];
    const fallbackTemp =
      (source.fallback && Number(source.fallback.temperature_dc)) || 0;
    const isActive = (slot, minute) => {
      if (!slot || slot.start === slot.end) return false;
      if (slot.start < slot.end) return minute >= slot.start && minute < slot.end;
      return minute >= slot.start || minute < slot.end;
    };
    const segments = [];
    for (let minute = 0; minute < 1440; minute += 1) {
      let slotName = "fallback";
      let temperature = fallbackTemp;
      if (isActive(slots.jour, minute)) {
        slotName = "jour";
        temperature = slots.jour.temperature_dc;
      } else if (isActive(slots.nuit, minute)) {
        slotName = "nuit";
        temperature = slots.nuit.temperature_dc;
      }
      const last = segments[segments.length - 1];
      if (
        last &&
        last.slot === slotName &&
        last.temperature_dc === temperature &&
        last.end_minute === minute
      ) {
        last.end_minute = minute + 1;
      } else {
        segments.push({
          start_minute: minute,
          end_minute: minute + 1,
          slot: slotName,
          temperature_dc: temperature,
        });
      }
    }
    return segments;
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
            field,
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

  _formatPlanningTime(minute) {
    const safe = Math.max(0, Math.min(1439, Number(minute) || 0));
    const hours = String(Math.floor(safe / 60)).padStart(2, "0");
    const minutes = String(safe % 60).padStart(2, "0");
    return hours + ":" + minutes;
  }

  _formatTempDeg(valueDc) {
    const number = Number(valueDc);
    if (!Number.isFinite(number)) return "—";
    const celsius = number / 10;
    return (Number.isInteger(celsius) ? String(celsius) : celsius.toFixed(1)) + "°";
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
          this._formatTempDeg(slot.temperature_dc)
      );
    }
    return parts.length ? parts.join(" · ") : "—";
  }

  _renderPlanningPreview(t, mapping) {
    const segments = this._preview24h(mapping);
    if (!segments.length) {
      return `<ha-alert alert-type="info">${escapeHtml(t["admin.planning.preview_none"])}</ha-alert>`;
    }
    const rows = segments
      .map((segment) =>
        this._row(
          this._formatPlanningTime(segment.start_minute) +
            "–" +
            this._formatPlanningTime(segment.end_minute),
          this._slotLabel(t, segment.slot) +
            " — " +
            (Number(segment.temperature_dc) / 10).toFixed(1) +
            " °C"
        )
      )
      .join("");
    return `<table>${rows}</table>`;
  }

  _renderPlanningDiff(t, espMapping, draftMapping) {
    if (!espMapping) {
      return `<ha-alert alert-type="info">${escapeHtml(t["admin.planning.diff_esp_missing"])}</ha-alert>`;
    }
    const changes = this._diffSchedules(espMapping, draftMapping);
    if (!changes.length) {
      return `<div class="help">${escapeHtml(t["admin.planning.diff_none"])}</div>`;
    }
    const rows = changes
      .map((change) => {
        const text = t["admin.planning.diff_line"]
          .replace("{slot}", this._slotLabel(t, change.slot))
          .replace("{field}", this._fieldLabel(t, change.field))
          .replace("{before}", String(change.before))
          .replace("{after}", String(change.after));
        return this._row(
          this._slotLabel(t, change.slot) + " — " + this._fieldLabel(t, change.field),
          text
        );
      })
      .join("");
    return `<table>${rows}</table>`;
  }

  _renderPlanningWarnings(t, errors) {
    if (!errors.length) return "";
    const items = errors
      .map(
        (key) =>
          `<li>${escapeHtml(t[key] || t["admin.planning.err.invalid_schedule"])}</li>`
      )
      .join("");
    return `<ha-alert alert-type="error"><strong>${escapeHtml(t["admin.planning.errors_title"])}</strong><ul>${items}</ul></ha-alert>`;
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

  _renderPlanning(t) {
    const scheduleAttrs = this._attrs("schedule_hash");
    const statusAttrs = this._attrs("schedule_status");
    this._ensurePlanningState();
    const draftMapping = this._planningEditToMapping();
    const espMapping = this._planningEsp;
    const errors = this._planningErrors();
    const valid = errors.length === 0;
    const adminPlanning = this._adminPlanningEnabled();
    const divergent = this._isPlanningDivergent(scheduleAttrs, espMapping, draftMapping);
    const programSummary = this._scheduleSummary(t, espMapping || draftMapping);
    const validText = valid
      ? t["admin.planning.valid_status"]
      : t["admin.planning.invalid_status"];
    const syncText = divergent
      ? t["admin.planning.divergence_banner"]
      : t["admin.planning.draft_in_sync"];
    const divergenceHtml = divergent
      ? `<ha-alert alert-type="warning"><strong>${escapeHtml(t["admin.planning.divergence_banner"])}</strong><div class="meta">${escapeHtml(t["admin.planning.divergence_detail"])}</div></ha-alert>`
      : "";
    const warningsHtml = this._renderPlanningWarnings(t, errors);
    const previewHtml = this._renderPlanningPreview(t, draftMapping);
    const diffChanges = espMapping ? this._diffSchedules(espMapping, draftMapping) : [];
    const diffSecondary = espMapping
      ? diffChanges.length
        ? t["admin.planning.diff_count"].replace("{count}", String(diffChanges.length))
        : t["admin.planning.diff_none"]
      : t["admin.planning.diff_esp_missing"];
    const diffHtml = this._renderPlanningDiff(t, espMapping, draftMapping);
    const rulesBody = `<ul>
      <li>${escapeHtml(t["admin.planning.dst_note"])}</li>
      <li>${escapeHtml(t["admin.planning.outside_eco_note"])}</li>
      <li>${escapeHtml(t["admin.planning.hole_note"])}</li>
      <li>${escapeHtml(t["admin.planning.temperature_help"])}</li>
    </ul>`;
    const techBody = `<table>
      ${this._row(t["admin.planning.draft_hash"], scheduleAttrs.draft_hash || "—")}
      ${this._row(t["admin.planning.esp_hash"], scheduleAttrs.esp_hash || "—")}
      ${this._row(t["admin.planning.schedule_state"], String(scheduleAttrs.valid === undefined ? "—" : scheduleAttrs.valid))}
      ${this._row(t["admin.planning.accepted_at"], this._value("schedule_accepted_at", "—"))}
      ${this._row(t["admin.planning.draft_updated"], scheduleAttrs.draft_updated_at || "—")}
      ${this._row(t["admin.planning.status"], statusAttrs.status || this._value("schedule_status", "—"))}
      ${this._row(t["admin.planning.valid"], this._value("schedule_valid", t["admin.diag.unknown"]))}
      ${this._row(t["admin.planning.next_action"], this._value("next_action", "—"))}
      ${this._row(t["admin.planning.active_slot"], this._value("active_slot", "—"))}
      ${this._row(t["admin.action.planning_publish"], adminPlanning ? t["admin.security.actions_enabled"] : `${t["admin.action.planning_locked"]} — ${t["admin.planning.publish_disabled_detail"]}`)}
    </table>
    <div class="help">${escapeHtml(t["admin.planning.readonly_note"])}</div>`;
    const saveDisabledPart = valid ? "" : 'disabled aria-disabled="true"';
    const adoptDisabledPart = espMapping ? "" : 'disabled aria-disabled="true"';
    const publishDisabledPart = adminPlanning && valid ? "" : 'disabled aria-disabled="true"';
    const publishNote = adminPlanning
      ? ""
      : `<div class="help" id="planning-publish-note">${escapeHtml(t["admin.planning.publish_disabled_note"] || t["admin.planning.no_edit"])}</div>`;
    const rulesExpanded = this._isExpanded("planning-rules", false);
    const previewExpanded = this._isExpanded("planning-preview", false);
    const diffExpanded = this._isExpanded("planning-diff", false);
    const techExpanded = this._isExpanded("planning-tech", false);
    return `
      <h3><ha-icon icon="mdi:calendar-clock"></ha-icon> ${escapeHtml(t["admin.planning.title"])}</h3>
      <div class="summary">
        <div class="summary-line"><span class="label">${escapeHtml(t["admin.planning.esp_title"])}</span> <span>${escapeHtml(programSummary)}</span></div>
        <div class="summary-line"><span class="label">${escapeHtml(t["admin.planning.draft_title"])}</span> <span>${escapeHtml(validText)} · ${escapeHtml(syncText)}</span></div>
      </div>
      ${divergenceHtml}
      <ha-expansion-panel data-panel-key="planning-rules" data-focus-key="panel-planning-rules" header="${escapeHtml(t["admin.planning.rules_title"])}" outlined${rulesExpanded ? " expanded" : ""}>
        ${rulesExpanded ? rulesBody : ""}
      </ha-expansion-panel>
      <h3><ha-icon icon="mdi:calendar-edit"></ha-icon> ${escapeHtml(t["admin.planning.form_title"])}</h3>
      <ha-form id="planning-form" data-admin-form="planning" data-focus-key="planning-form"></ha-form>
      <ha-selector id="planning-outside" data-planning-selector="outside" data-focus-key="planning-outside" label="${escapeHtml(t["admin.planning.outside"])}"></ha-selector>
      <div class="help">${escapeHtml(t["admin.planning.temperature_help"])}</div>
      <div class="help">${escapeHtml(t["admin.planning.outside_eco_note"])}</div>
      ${warningsHtml}
      <div class="control-row">
        <ha-button type="button" variant="brand" appearance="accent" size="l" data-prepare="schedule_save" data-focus-key="prepare-schedule_save" ${saveDisabledPart}>
          <ha-icon icon="mdi:content-save"></ha-icon>
          <span class="btn-label">${escapeHtml(t["admin.planning.save_draft"])}</span>
        </ha-button>
        <ha-button type="button" variant="warning" appearance="outlined" size="l" data-prepare="schedule_adopt" data-focus-key="prepare-schedule_adopt" ${adoptDisabledPart}>
          <ha-icon icon="mdi:download"></ha-icon>
          <span class="btn-label">${escapeHtml(t["admin.planning.adopt"])}</span>
        </ha-button>
        <ha-button type="button" variant="neutral" appearance="filled" size="l" data-prepare="schedule_publish" data-focus-key="prepare-schedule_publish" aria-describedby="planning-publish-note" ${publishDisabledPart}>
          <ha-icon icon="mdi:cloud-upload"></ha-icon>
          <span class="btn-label">${escapeHtml(t["admin.planning.publish"])}</span>
        </ha-button>
      </div>
      ${publishNote}
      <ha-expansion-panel data-panel-key="planning-preview" data-focus-key="panel-planning-preview" header="${escapeHtml(t["admin.planning.preview_title"])}" outlined${previewExpanded ? " expanded" : ""}>
        ${previewExpanded ? previewHtml : ""}
      </ha-expansion-panel>
      <ha-expansion-panel data-panel-key="planning-diff" data-focus-key="panel-planning-diff" header="${escapeHtml(t["admin.planning.diff_title"])}" secondary="${escapeHtml(diffSecondary)}" outlined${diffExpanded ? " expanded" : ""}>
        ${diffExpanded ? diffHtml : ""}
      </ha-expansion-panel>
      <ha-expansion-panel data-panel-key="planning-tech" data-focus-key="panel-planning-tech" header="${escapeHtml(t["admin.planning.section_technical"])}" outlined${techExpanded ? " expanded" : ""}>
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
    const statusHtml = enabled
      ? `<div class="help">${escapeHtml(t["admin.security.actions_enabled"])}</div>`
      : `<div class="help" id="admin-actions-reason">${escapeHtml(t["admin.security.actions_locked"])} · ${escapeHtml(t["admin.security.reason_conditions"])}</div>`;
    const disabledPart = enabled ? "" : `${disabledAttr} ${ariaDisabled}`;
    return `
      <h3><ha-icon icon="mdi:shield-search"></ha-icon> ${escapeHtml(t["admin.security.actions_title"])}</h3>
      ${statusHtml}
      <div class="controls">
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
            ${this._adminButton(t, "admin.action.sync_time", "sync_time", enabled, disabledAttr, ariaDisabled)}
          </div>
          <div class="control-row">
            ${this._adminButton(t, "admin.action.maintenance_on", "maintenance_on", enabled, disabledAttr, ariaDisabled)}
            ${this._adminButton(t, "admin.action.maintenance_off", "maintenance_off", enabled, disabledAttr, ariaDisabled)}
            ${this._adminButton(t, "admin.action.reload_diagnostics", "reload_diagnostics", enabled, disabledAttr, ariaDisabled)}
          </div>
        </section>
      </div>
    `;
  }

  _renderConfirm(t) {
    if (!this._pending) return "";
    const label = t[this._pending.labelKey] || "";
    const question = t["admin.action.confirm_question"].replace("{action}", label);
    const spec = this._pending;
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
    return `<ha-dialog open header-title="${escapeHtml(question)}">
      <div class="dialog-body">
        <p>${escapeHtml(consequence)}</p>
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

  _renderStatus(t) {
    const text = this._statusText(t);
    if (!text) return "";
    let alertType = "info";
    const key = this._status ? this._status.key : "";
    if (
      key === "admin.status.confirmed" ||
      key === "admin.planning.draft_saved" ||
      key === "admin.planning.adopted" ||
      key === "admin.planning.published"
    ) {
      alertType = "success";
    } else if (
      key === "admin.status.refused" ||
      key === "admin.action.reset_cause_required" ||
      key === "admin.action.sync_epoch_invalid" ||
      key === "admin.planning.invalid_status" ||
      key === "admin.planning.esp_invalid"
    ) {
      alertType = "error";
    } else if (
      key === "admin.status.uncertain" ||
      key === "admin.planning.not_confirmed" ||
      key === "admin.planning.publish_disabled_note"
    ) {
      alertType = "warning";
    }
    return `<ha-alert alert-type="${escapeHtml(alertType)}">${escapeHtml(text)}</ha-alert>`;
  }

  _renderSecurity(t) {
    const authValue = this._value("authority_mode", t["admin.diag.unknown"]);
    const authIsShadow = String(authValue).toLowerCase() === "shadow";
    const authText = authIsShadow
      ? `${authValue} — ${t["admin.security.authority_shadow"]}`
      : String(authValue);
    const runtime = this._runtimeView();
    const enabled = runtime.adminActions;
    const disabledAttr = "disabled";
    const ariaDisabled = 'aria-disabled="true" aria-describedby="admin-actions-reason"';
    const autoView = runtime.autoView;
    const yesText = t["admin.diag.yes"];
    const noText = t["admin.diag.no"];
    const stateText =
      autoView.current === true
        ? t["admin.security.auto_ignite_state_on"]
        : autoView.current === false
          ? t["admin.security.auto_ignite_state_off"]
          : t["admin.diag.unknown"];
    const currentText = autoView.currentFresh
      ? stateText
      : `${stateText} (${t["admin.security.auto_ignite_state_stale"]})`;
    const effectiveText = autoView.effective
      ? t["admin.security.auto_ignite_state_on"]
      : t["admin.security.auto_ignite_state_off"];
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
    const lockReasonText = autoView.lockReason || t["admin.security.auto_ignite_locked"];
    const publicationText = runtime.anyActive
      ? t["admin.security.publication_active"]
      : t["admin.security.publication_none"];
    const titleKey = runtime.anyActive
      ? "admin.security.title_active"
      : "admin.security.title";
    const activeItems = [];
    if (runtime.parentActions) activeItems.push(t["admin.security.parent_actions_active"]);
    if (runtime.adminActions) activeItems.push(t["admin.security.admin_actions_active"]);
    if (runtime.adminPlanning) activeItems.push(t["admin.security.admin_planning_active"]);
    if (runtime.autoActive) activeItems.push(t["admin.security.auto_ignite_active"]);
    const lockedItems = [];
    if (!runtime.parentActions) lockedItems.push(t["admin.security.lock_parent_actions"]);
    if (!runtime.adminPlanning) lockedItems.push(t["admin.security.lock_admin_planning"]);
    if (!runtime.adminActions) lockedItems.push(t["admin.security.lock_safe_reset_admin"]);
    if (!runtime.autoActive) lockedItems.push(t["admin.security.lock_auto_ignite"]);
    const capsSecondary = t["admin.security.capabilities_summary"]
      .replace("{active}", String(activeItems.length))
      .replace("{locked}", String(lockedItems.length));
    const activeListHtml = activeItems.length
      ? `<h4><ha-icon icon="mdi:check-circle"></ha-icon> ${escapeHtml(t["admin.security.active_capabilities"])}</h4><ul>${activeItems.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>`
      : "";
    const lockedListHtml = lockedItems.length
      ? `<h4><ha-icon icon="mdi:lock"></ha-icon> ${escapeHtml(t["admin.security.locked_capabilities"])}</h4><ul>${lockedItems.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>`
      : "";
    const capsBody = `${activeListHtml}${lockedListHtml}`;
    const autoBody = `<table>
      ${this._row(t["admin.security.auto_ignite"], `${autoView.value} (${effectiveText})`)}
      ${this._row(t["admin.security.auto_ignite_current"], currentText)}
      ${this._row(t["admin.security.auto_ignite_effective"], effectiveText)}
      ${this._row(t["admin.security.auto_ignite_fresh"], autoView.currentFresh ? yesText : noText)}
      ${this._row(t["admin.security.auto_ignite_reason"], lockReasonText)}
      ${this._row(t["admin.security.auto_ignite_diag"], diagText)}
      ${this._row(t["admin.security.auto_ignite_capability"], capabilityText)}
      ${this._row(t["admin.security.auto_ignite_u1"], u1Text)}
      ${this._row(t["admin.security.auto_ignite_kill_switch"], killSwitchText)}
      ${this._row(t["admin.security.auto_ignite_no_retroactive"], t["admin.security.auto_ignite_no_retroactive"])}
      ${this._row(t["admin.security.auto_ignite_m5_note"], t["admin.security.auto_ignite_m5_note"])}
    </table>
    <div class="help">${escapeHtml(t["admin.security.auto_ignite_reason_detail"])}</div>
    <div class="help"><ha-icon icon="mdi:lock"></ha-icon> <span class="locked">${escapeHtml(t["admin.action.auto_ignite_locked"])}</span></div>`;
    const maintenanceValue = `${this._value("maintenance", "off")} — ${t["admin.security.maintenance_note"]}`;
    const publicationBody = `<table>
      ${this._row(t["admin.security.publication"], publicationText)}
      ${this._row(t["admin.security.ack_note"], t["admin.security.ack_note"])}
      ${this._row(t["admin.security.maintenance"], maintenanceValue)}
      ${this._row(t["admin.security.safe"], this._value("safe_active", t["admin.diag.no"]))}
      ${this._row(t["admin.security.observe"], this._value("observation_mode", "on"))}
      ${this._row(t["admin.security.authority"], authText)}
    </table>`;
    const capsExpanded = this._isExpanded("security-caps", false);
    const autoExpanded = this._isExpanded("security-auto", false);
    const publicationExpanded = this._isExpanded("security-publication", false);
    return `
      <h3><ha-icon icon="mdi:shield-search"></ha-icon> ${escapeHtml(t[titleKey])}</h3>
      <ha-expansion-panel data-panel-key="security-caps" data-focus-key="panel-security-caps" header="${escapeHtml(t["admin.security.flags"])}" secondary="${escapeHtml(capsSecondary)}" outlined${capsExpanded ? " expanded" : ""}>
        ${capsExpanded ? capsBody : ""}
      </ha-expansion-panel>
      <ha-expansion-panel data-panel-key="security-auto" data-focus-key="panel-security-auto" header="${escapeHtml(t["admin.security.auto_ignite"])}" secondary="${escapeHtml(t["admin.security.auto_ignite_locked"])}" outlined${autoExpanded ? " expanded" : ""}>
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
        params: { cause: cause },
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
    this._ensurePlanningState();
    const errors = this._planningErrors();
    if (errors.length) {
      this._status = null;
      this.render();
      return;
    }
    const mapping = this._planningEditToMapping();
    if (prepareKey === "schedule_save") {
      this._pending = {
        service: "schedule_save_draft",
        params: { schedule: mapping },
        labelKey: "admin.planning.save_draft",
        consequenceKey: "admin.planning.save_consequence",
        successKey: "admin.planning.draft_saved",
      };
      this._status = null;
      this.render();
      return;
    }
    if (prepareKey === "schedule_adopt") {
      if (!this._planningEsp) {
        this._status = { key: "admin.planning.esp_invalid" };
        this.render();
        return;
      }
      this._pending = {
        service: "adopt_schedule",
        params: {},
        labelKey: "admin.planning.adopt",
        consequenceKey: "admin.planning.adopt_consequence",
        successKey: "admin.planning.adopted",
      };
      this._status = null;
      this.render();
      return;
    }
    if (prepareKey === "schedule_publish") {
      if (!this._adminPlanningEnabled()) {
        this._status = { key: "admin.planning.publish_disabled_note" };
        this.render();
        return;
      }
      this._pending = {
        service: "publish_schedule",
        params: { schedule: mapping },
        labelKey: "admin.planning.publish",
        consequenceKey: "admin.planning.publish_consequence",
        successKey: "admin.planning.published",
      };
      this._status = null;
      this.render();
      return;
    }
    this._status = { key: this._status ? this._status.key : "admin.planning.invalid_status" };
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
    this._status = { key: "admin.status.sending" };
    this._pendingRender = false;
    this.render();
    const payload = { config_entry_id: this._entryId(), confirmed: true };
    for (const key of Object.keys(spec.params || {})) {
      payload[key] = spec.params[key];
    }
    try {
      await this._invokeService(spec.service, payload);
      const successKey =
        spec.successKey ||
        (spec.service === "schedule_save_draft"
          ? "admin.planning.draft_saved"
          : spec.service === "adopt_schedule"
          ? "admin.planning.adopted"
          : spec.service === "publish_schedule"
          ? "admin.planning.published"
          : "admin.status.confirmed");
      if (
        spec.service === "schedule_save_draft" ||
        spec.service === "adopt_schedule" ||
        spec.service === "publish_schedule"
      ) {
        this._planningDirty = false;
      }
      this._status = { key: successKey };
    } catch (err) {
      const message = String((err && (err.message || err.error || err)) || "");
      const lower = message.toLowerCase();
      const t = adminStrings((this._hass && this._hass.language) || "fr");
      if (lower.includes("uncertain_timeout") || lower.includes("timeout")) {
        this._status = { key: "admin.planning.not_confirmed" };
      } else if (
        spec.service === "schedule_save_draft" ||
        spec.service === "adopt_schedule" ||
        spec.service === "publish_schedule"
      ) {
        this._status = {
          key: "admin.status.refused",
          reason: this._rejectionText(t, message),
        };
      } else {
        this._status = { key: "admin.status.refused", reason: message || "refused" };
      }
    }
    this.render();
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
      }
    );
    const planningForm = this.shadowRoot.querySelector("#planning-form");
    if (planningForm) {
      const edit = this._ensurePlanningState();
      const planningSchema = [
        { name: "jour_start", selector: { time: {} } },
        { name: "jour_end", selector: { time: {} } },
        {
          name: "jour_temperature",
          selector: {
            number: { min: 17, max: 23, step: 1, unit_of_measurement: "°C" },
          },
        },
        { name: "nuit_start", selector: { time: {} } },
        { name: "nuit_end", selector: { time: {} } },
        {
          name: "nuit_temperature",
          selector: {
            number: { min: 17, max: 23, step: 1, unit_of_measurement: "°C" },
          },
        },
        {
          name: "fallback_temperature",
          selector: {
            number: { min: 17, max: 23, step: 1, unit_of_measurement: "°C" },
          },
        },
      ];
      const planningLabels = (schema) => {
        const name = schema && schema.name;
        if (name === "jour_start") return t["admin.planning.jour_start"];
        if (name === "jour_end") return t["admin.planning.jour_end"];
        if (name === "jour_temperature") return t["admin.planning.jour_temperature"];
        if (name === "nuit_start") return t["admin.planning.nuit_start"];
        if (name === "nuit_end") return t["admin.planning.nuit_end"];
        if (name === "nuit_temperature") return t["admin.planning.nuit_temperature"];
        if (name === "fallback_temperature") return t["admin.planning.fallback_temperature"];
        return t["admin.planning.form_title"];
      };
      bindForm(
        "planning-form",
        planningSchema,
        {
          jour_start: edit.jourStart,
          jour_end: edit.jourEnd,
          jour_temperature: edit.jourTemp,
          nuit_start: edit.nuitStart,
          nuit_end: edit.nuitEnd,
          nuit_temperature: edit.nuitTemp,
          fallback_temperature: edit.fallbackTemp,
        },
        planningLabels,
        (value) => {
          this._applyPlanningForm(value);
          this.render();
        }
      );
      planningForm.disabled = false;
      planningForm.removeAttribute("disabled");
      const outsideSelector = this.shadowRoot.querySelector("#planning-outside");
      if (outsideSelector) {
        outsideSelector.hass = this._hass;
        outsideSelector.selector = {
          select: { options: [{ value: "eco", label: "eco" }] },
        };
        outsideSelector.value = "eco";
        outsideSelector.label = t["admin.planning.outside"];
        outsideSelector.disabled = false;
      }
    }
  }

  _renderTabs(t) {
    const tabs = [
      { key: "diagnostic", labelKey: "admin.tab.diagnostic", icon: "mdi:chart-line" },
      { key: "planning", labelKey: "admin.tab.planning", icon: "mdi:calendar-clock" },
      { key: "security", labelKey: "admin.tab.security", icon: "mdi:shield-search" },
    ];
    return tabs
      .map((tab) => {
        const selected = this._tab === tab.key;
        const variant = selected ? "brand" : "neutral";
        const appearance = selected ? "accent" : "plain";
        return `<ha-button type="button" role="tab" data-tab="${escapeHtml(tab.key)}" data-focus-key="tab-${escapeHtml(tab.key)}" aria-selected="${selected ? "true" : "false"}" variant="${escapeHtml(variant)}" appearance="${escapeHtml(appearance)}" size="l">
          <ha-icon icon="${escapeHtml(tab.icon)}"></ha-icon>
          <span class="btn-label">${escapeHtml(t[tab.labelKey])}</span>
        </ha-button>`;
      })
      .join("");
  }

  render() {
    if (!this.shadowRoot) return;
    const focusKey = this._captureFocus();
    this._pendingRender = false;
    const lang = (this._hass && this._hass.language) || "fr";
    const t = adminStrings(lang);
    let body = "";
    if (this._tab === "planning") body = this._renderPlanning(t);
    else if (this._tab === "security") body = this._renderSecurity(t);
    else body = this._renderDiagnostic(t);
    const runtimeHeader = this._runtimeView();
    const headerActive = runtimeHeader.anyActive === true;
    const statusText = headerActive
      ? t["admin.security.active_note"]
      : `${t["admin.status.observation"]} · ${t["admin.readonly"]}`;
    const statusIcon = headerActive ? "mdi:check-circle" : "mdi:eye-outline";
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          color: var(--ha-color-text-primary, var(--primary-text-color, currentColor));
          font-family: inherit;
          font-size: var(--ha-font-size-m, 16px);
          line-height: var(--ha-line-height-normal, 1.5);
        }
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
        .card-content {
          display: flex;
          flex-direction: column;
          gap: var(--ha-space-3, 12px);
          padding: var(--ha-space-4, 16px);
        }
        h3, h4 {
          font-size: var(--ha-font-size-xl, 20px);
          margin: var(--ha-space-3, 12px) 0 var(--ha-space-2, 8px);
          display: flex;
          align-items: center;
          gap: var(--ha-space-2, 8px);
        }
        h4 {
          font-size: var(--ha-font-size-l, 18px);
        }
        .status-line {
          display: flex;
          align-items: center;
          gap: var(--ha-space-2, 8px);
          font-size: var(--ha-font-size-m, 16px);
          color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor));
        }
        .summary {
          display: grid;
          grid-template-columns: 1fr;
          gap: var(--ha-space-2, 8px);
        }
        .summary-line {
          display: flex;
          flex-wrap: wrap;
          gap: var(--ha-space-2, 8px);
          font-size: var(--ha-font-size-m, 16px);
        }
        .tabs {
          display: flex;
          flex-wrap: wrap;
          gap: var(--ha-space-2, 8px);
        }
        .tabs ha-button, ha-button {
          min-height: var(--ha-button-min-height, 48px);
          --ha-button-height: var(--ha-button-min-height, 48px);
          font-size: var(--ha-font-size-m, 16px);
        }
        table {
          width: 100%;
          border-collapse: collapse;
        }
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
        a {
          color: var(--primary-color, currentColor);
          font-weight: var(--ha-font-weight-bold, 700);
          display: inline-flex;
          align-items: center;
          gap: var(--ha-space-1, 4px);
          min-height: var(--ha-button-min-height, 48px);
          font-size: var(--ha-font-size-m, 16px);
        }
        .controls, .control-row, .native-charts, .group {
          display: grid;
          grid-template-columns: 1fr;
          gap: var(--ha-space-3, 12px);
        }
        .control-row {
          gap: var(--ha-space-2, 8px);
        }
        .group {
          padding: var(--ha-space-3, 12px);
          border-radius: var(--ha-border-radius-m, 12px);
        }
        .label, .help, .meta {
          font-size: var(--ha-font-size-m, 16px);
          color: var(--ha-color-text-secondary, var(--secondary-text-color, currentColor));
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
        .native-charts > div {
          border-radius: var(--ha-border-radius-m, 12px);
          overflow: hidden;
        }
        .native-charts [data-native-card][hidden] {
          display: none;
        }
      </style>
      <div class="wrap" role="main" aria-label="${escapeHtml(t["admin.title"])}">
        <ha-card header="${escapeHtml(t["admin.title"])}">
          <div class="card-content">
            <div class="status-line">
              <ha-icon icon="${escapeHtml(statusIcon)}"></ha-icon>
              <span>${escapeHtml(statusText)}</span>
            </div>
            <div class="tabs" role="tablist" aria-label="${escapeHtml(t["admin.title"])}">
              ${this._renderTabs(t)}
            </div>
          </div>
        </ha-card>
        <ha-card>
          <div class="card-content" role="tabpanel" aria-label="${escapeHtml(t["admin.title"])}">
            ${body}
          </div>
        </ha-card>
        ${this._renderConfirm(t)}
        <div role="status" aria-live="polite">${this._renderStatus(t)}</div>
      </div>
    `;
    this.shadowRoot.querySelectorAll("[data-tab]").forEach((button) => {
      button.addEventListener("click", () => {
        this._tab = button.getAttribute("data-tab") || "diagnostic";
        this.render();
      });
    });
    this.shadowRoot.querySelectorAll("[data-prepare]").forEach((button) => {
      button.addEventListener("click", () => {
        this._onPrepareClick(button.getAttribute("data-prepare") || "");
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
    this._configureForms(t, this._adminActionsEnabled());
    this._mountNativeCards(t);
    this._restoreFocus(focusKey);
  }
}

if (!customElements.get("edilkamin-admin-panel")) {
  customElements.define("edilkamin-admin-panel", EdilkaminAdminPanel);
}
