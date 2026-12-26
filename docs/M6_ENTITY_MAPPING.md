# Mapping entités / scripts / automatisations — M6 `edilkamin_heat`

Référence M6 (décommissionnement HA v2 et découverte firmware legacy), dérivée en
**lecture seule** de :

- `ha/v2/helpers.json`, `ha/v2/scripts/*.json` (15), `ha/v2/automations/*.json` (17),
  `ha/v2/dashboards/{parents,admin}.json` ;
- `ha/v2/backups/20261226-121831-916027/entity_registry_before.json` et
  `states_before.json` (snapshot local, aucun accès live) ;
- sources firmware `src/Helper.h`, `src/SensorDiscovery.h`,
  `src/DiagnosticDiscovery.h`, `src/FanDiscovery.h`, `src/main.cpp` (découverte RC1f) ;
- entités propres de l'intégration `custom_components/edilkamin_heat/` (M0–M5,
  `PLATFORMS = sensor, binary_sensor, switch`, 0 plateforme d'écriture ;
  version intégration 0.5.0).

Ce document complète `docs/entity-mapping.md` (compatibilité conservée) et sert de
source au diff de mapping de `tools/m6_audit.py`.

## 1. Espaces de noms et non-collision

| Propriétaire | `unique_id` | Device | Domaine / remarque |
|---|---|---|---|
| Découverte firmware RC1f | `322707E4_edilkamin_<suffix>` (préfixe = `<bridge>`) | MQTT, `identifiers: ["322707E4"]` | Entités firmware-owned, y compris discovery planner |
| Ancienne découverte legacy 2026.11.7 (26 entités) | `322707E4_edilkamin_<legacy_key>` | MQTT | **Obsolètes**, non republiées par RC1f ; clear discovery config uniquement en M6 manuel après backup |
| Intégration `edilkamin_heat` | `edilkamin_heat_<bridge>_<key>` | `identifiers = {("edilkamin_heat", "<bridge>")}` | `sensor` / `binary_sensor` / `switch` lecture seule (switch observation verrouillé) |

- Aucune collision attendue entre `322707E4_edilkamin_*` et
  `edilkamin_heat_322707E4_*`. Toute entité hors plateforme `edilkamin_heat`
  portant un `unique_id` `edilkamin_heat_*`, tout doublon d'`entity_id` ou de
  `unique_id` est une **violation** détectée par `tools/m6_audit.py`.
- Les `entity_id` de l'intégration sont générés par HA à partir du nom de
  l'appareil et du libellé traduit ; **les automatisations doivent cibler le
  `unique_id`** (ou l'entité résolue par le registre), pas un `entity_id`
  supposé stable. Les `entity_id` indiqués ci-dessous sont donc indicatifs
  (`sensor.<device>_<slug>`).

## 2. Mapping découverte planner firmware / v2 → entités `edilkamin_heat`

20 entités découvertes par le firmware RC1f via `plannerPublishDiscoveryDoc`
(toutes en lecture seule côté intégration) :

| Entité v2 / découverte | `unique_id` v2 | Domaine v2 | Cible intégration (`domaine:key`) | `unique_id` intégration | Notes M6 |
|---|---|---|---|---|---|
| `sensor.edilkamin_autorite` | `322707E4_edilkamin_autorite` | sensor | `sensor:authority_mode` | `edilkamin_heat_322707E4_authority_mode` | Attributs `auto_ignite`, `at`, `by` ; `auto_ignite` verrouillé |
| `sensor.edilkamin_consigne_active` | `322707E4_edilkamin_consigne_active` | sensor | `sensor:target_temperature` | `edilkamin_heat_322707E4_target_temperature` | `unknown` si périmé |
| `sensor.edilkamin_chauffage_mode` | `322707E4_edilkamin_chauffage_mode` | sensor | `sensor:override_mode` | `edilkamin_heat_322707E4_override_mode` | Attributs profil/cible/until/last_id |
| `sensor.edilkamin_chauffage_jusqua` | `322707E4_edilkamin_chauffage_jusqua` | sensor | `sensor:override_until` | `edilkamin_heat_322707E4_override_until` | Timestamp diagnostic |
| `sensor.edilkamin_creneau_actif` | `322707E4_edilkamin_creneau_actif` | sensor | `sensor:active_slot` | `edilkamin_heat_322707E4_active_slot` | `jour`/`nuit`/`fallback`/`none` |
| `sensor.edilkamin_planning_prochain` | `322707E4_edilkamin_planning_prochain` | sensor | `sensor:next_action` | `edilkamin_heat_322707E4_next_action` | Attributs `profile`, `temp` |
| `sensor.edilkamin_planning_statut` | `322707E4_edilkamin_planning_statut` | sensor | `sensor:schedule_status` | `edilkamin_heat_322707E4_schedule_status` | Attributs raison/hash/at |
| `sensor.edilkamin_planning_version` | `322707E4_edilkamin_planning_version` | sensor | `sensor:schedule_hash` + `sensor:schedule_accepted_at` | `edilkamin_heat_322707E4_schedule_hash`, `..._schedule_accepted_at` | Scindé en deux capteurs diagnostic |
| `sensor.edilkamin_programme_etat` | `322707E4_edilkamin_programme_etat` | sensor | `sensor:planner_state` | `edilkamin_heat_322707E4_planner_state` | Token brut diagnostic |
| `sensor.edilkamin_dernier_resultat` | `322707E4_edilkamin_dernier_resultat` | sensor | `sensor:last_result` | `edilkamin_heat_322707E4_last_result` | Token brut |
| `sensor.edilkamin_derniere_commande` | `322707E4_edilkamin_derniere_commande` | sensor | `sensor:last_command` | `edilkamin_heat_322707E4_last_command` | Attributs id/origin/field/status/reason/at |
| `sensor.edilkamin_programme_diag` | `322707E4_edilkamin_programme_diag` | sensor | `sensor:planner_ignition_count_today` + `sensor:planner_double_writer_count` + `sensor:planner_boot` | `edilkamin_heat_322707E4_planner_ignition_count_today`, `..._planner_double_writer_count`, `..._planner_boot` | Scindé en trois capteurs |
| `binary_sensor.edilkamin_heure_valide` | `322707E4_edilkamin_heure_valide` | binary_sensor | `sensor:time_valid` | `edilkamin_heat_322707E4_time_valid` | **Changement de domaine** : binary_sensor → sensor enum `on`/`off` |
| `sensor.edilkamin_source_heure` | `322707E4_edilkamin_source_heure` | sensor | `sensor:time_source` | `edilkamin_heat_322707E4_time_source` | enum `sntp`/`lan`/`ha`/`rtc`/`none` |
| `sensor.edilkamin_heure_derniere_sync` | `322707E4_edilkamin_heure_derniere_sync` | sensor | `sensor:time_last_sync` | `edilkamin_heat_322707E4_time_last_sync` | `none` → `unknown` |
| `sensor.edilkamin_pont_vu` | `322707E4_edilkamin_pont_vu` | sensor | `sensor:bridge_last_seen` | `edilkamin_heat_322707E4_bridge_last_seen` | Attributs uptime/heap/rssi/reset_reason/boot_count |
| `binary_sensor.edilkamin_pont_en_ligne` | `322707E4_edilkamin_pont_en_ligne` | binary_sensor | `binary_sensor:bridge_online` | `edilkamin_heat_322707E4_bridge_online` | `bridge/availability` + heartbeat frais |
| `binary_sensor.edilkamin_poele_joignable` | `322707E4_edilkamin_poele_joignable` | binary_sensor | `binary_sensor:stove_reachable` | `edilkamin_heat_322707E4_stove_reachable` | `stove_reachable/state` |
| `binary_sensor.edilkamin_chauffage_attendu` | `322707E4_edilkamin_chauffage_attendu` | binary_sensor | `binary_sensor:heating_expected` | `edilkamin_heat_322707E4_heating_expected` | `unknown` si périmé |
| `sensor.edilkamin_version_firmware` | `322707E4_edilkamin_version_firmware` | sensor | `sensor:firmware_version` | `edilkamin_heat_322707E4_firmware_version` | Diagnostic |

> Les entités planner restent **publiées par le firmware** (découverte RC1f) même
> après M6. Elles ne sont **pas** dans l'allowlist des 26 topics de clear ; un clear
> MQTT serait republié au prochain cycle firmware. La décision Q11 (conserver ou
> désactiver la discovery planner côté firmware) reste séparée.

## 3. Entités propres à l'intégration (sans équivalent v2 direct)

| Clé (`key`) | Domaine | `unique_id` (préfixe `edilkamin_heat_322707E4_`) | Source / rôle |
|---|---|---|---|
| `heating_state` | sensor enum | `..._heating_state` | Synthèse lisible (`heating`/`boost`/`stopped`/`manual`/`safe`/`suspended`/`uncertain`/`disabled`/`off`) |
| `room_temperature` | sensor °C | `..._room_temperature` | Créée seulement si capteur pièce configuré ; pas d'équivalent v2 |
| `auto_ignite` | sensor diagnostic | `..._auto_ignite` | `off` verrouillé avant gates M5/U1 ; natif = effectif autorisé, attributs brut firmware (`current_firmware_auto_ignite` + fraîcheur), preuve diag, kill-switch exact, `locked` |
| `bridge_alert` | sensor diagnostic | `..._bridge_alert` | Texte `bridge/alert/state` |
| `uncertain` | binary_sensor | `..._uncertain` | Jamais `unknown` (booléen + attributs source) |
| `alarm_active` | binary_sensor problem | `..._alarm_active` | Jamais `unknown` |
| `schedule_valid` | binary_sensor | `..._schedule_valid` | `schedule/state.valid` |
| `draft_divergent` | binary_sensor diagnostic | `..._draft_divergent` | Remplace `input_boolean.planning_diverge` (bannière éditeur, 0 publish) |
| `maintenance` | binary_sensor diagnostic | `..._maintenance` | Remplace `input_boolean.chauffage_maintenance` |
| `safe_active` | binary_sensor safety | `..._safe_active` | `safe` / `failsafe:*` |
| `planner_suspended` | binary_sensor diagnostic | `..._planner_suspended` | `suspended:*` |
| `alert_active` | binary_sensor problem | `..._alert_active` | Moteur d'alertes interne |
| `alert_p1_active` | binary_sensor safety | `..._alert_p1_active` | Moteur d'alertes interne |
| `active_alerts` | sensor diagnostic | `..._active_alerts` | Compteur + attributs `alerts` sans secret |
| `observation_mode` | switch verrouillé | `..._observation_mode` | Toujours `on`, lecture seule forcée, 0 publish |

## 4. Helpers v2 : 17 identifiants / 18 entités HA → cible d'intégration

`ha/v2/helpers.json` contient 18 définitions pour **17 identifiants** :
`input_text.retour_immediat` et `timer.retour_immediat` partagent l'id
`retour_immediat`.

| Entité v2 | Type | Cible / équivalent M6 | Action M6 (manuelle, après backup) |
|---|---|---|---|
| `input_datetime.tranche_1_debut` | time | Panneau admin Planning (brouillon) + `publish_schedule` | Archiver puis supprimer |
| `input_datetime.tranche_1_fin` | time | idem | Archiver puis supprimer |
| `input_datetime.tranche_2_debut` | time | idem | Archiver puis supprimer |
| `input_datetime.tranche_2_fin` | time | idem | Archiver puis supprimer |
| `input_number.tranche_1_temperature` | number 17–23 | idem | Archiver puis supprimer |
| `input_number.tranche_2_temperature` | number 17–23 | idem | Archiver puis supprimer |
| `input_number.temperature_eco` | number 17–23 | idem | Archiver puis supprimer |
| `input_select.profil_chauffage` | select | `sensor.override_mode` + service `set_profile` | Archiver puis supprimer |
| `input_boolean.planning_esp_actif` | boolean | Gardes serveur `CommandGateway` (`authority_mode`, `bridge_online`, `planner_state`) | Archiver puis supprimer |
| `input_boolean.planning_ha_autorise` | boolean | **Sans équivalent** : autorité `ha` non exposée, ESP seul écrivain | Archiver puis supprimer |
| `input_boolean.planning_diverge` | boolean | `binary_sensor.draft_divergent` | Archiver puis supprimer |
| `input_boolean.chauffage_maintenance` | boolean | `binary_sensor.maintenance` + service `set_maintenance` | Archiver puis supprimer |
| `input_text.planning_statut` | text | `sensor.schedule_status` + retour UI panneaux | Archiver puis supprimer |
| `input_text.planning_hash_ha` | text | `sensor.schedule_hash` | Archiver puis supprimer |
| `input_text.dernier_plan_ha` | text | `sensor.schedule_hash` / `schedule_accepted_at` + `schedule/state` | Archiver puis supprimer |
| `input_text.retour_immediat` | text | Retour UI interne des panneaux (sans helper) | Archiver puis supprimer |
| `timer.retour_immediat` | timer 8 s | Retour UI interne des panneaux (sans helper) | Archiver puis supprimer |
| `input_text.dernier_boot_count` | text | `sensor.planner_boot` / attribut `boot_count` de `bridge_last_seen` | Archiver puis supprimer |

## 5. Scripts v2 (15) → services `edilkamin_heat`

Tous les services passent par `CommandGateway` (unique chemin d'écriture, gardes
rôle/flag/autorité/fraîcheur, `qos=0 retain=False`, 1 publish max, 0 retry). En
live actuel, gates verrouillées : 0 publish.

| Script v2 | Alias | Service / équivalent intégration | Notes |
|---|---|---|---|
| `chauffage_arreter` | Chauffage – Arrêter | `edilkamin_heat.stop` | Parent ; toujours permis hors observe/shadow, même injoignable |
| `chauffage_plus_chaud` | Chauffage – Plus chaud 2 h | `edilkamin_heat.boost` | Confirmation selon état ; `confirm` lié à l'id |
| `chauffage_annuler_plus_chaud` | Chauffage – Annuler plus chaud | `edilkamin_heat.cancel_boost` | — |
| `chauffage_reprendre` | Chauffage – Reprendre le programme | `edilkamin_heat.resume` | `confirm` admin en incertain |
| `chauffage_allumer` | Chauffage – Allumer | `edilkamin_heat.turn_on` | Confirmation 2 temps, gardes heure/slot |
| `chauffage_ajuster` | Chauffage – Ajuster −/+ | `edilkamin_heat.adjust` | Bornes 17–23 °C |
| `chauffage_profil_confort` | Chauffage – Profil Confort | `edilkamin_heat.set_profile` (`confort`) | Payload aligné firmware |
| `chauffage_profil_eco` | Chauffage – Profil Éco | `edilkamin_heat.set_profile` (`eco`) | Payload aligné firmware |
| `chauffage_noter_retour` | Chauffage – Bandeau retour (8 s) | Retour UI interne des panneaux | Plus de helper `input_text`/`timer` |
| `planning_adopter` | Planning – Adopter le programme du poêle | `edilkamin_heat.adopt_schedule` | Admin local, 0 publish |
| `planning_publier` | Planning – Publier vers le poêle | `edilkamin_heat.publish_schedule` | Admin confirmé, **1** `schedule/set` max, timeout incertain sans retry |
| `chauffage_admin_autorite` | Admin – Autorité et allumage auto | `edilkamin_heat.set_authority` | Admin strict ; `auto_ignite=true` refusé avant gates |
| `chauffage_admin_safe` | Admin – Mode safe | `edilkamin_heat.safe` | Admin strict, confirmation |
| `chauffage_admin_reset_alarme` | Admin – Reset alarme manuel | `edilkamin_heat.reset_alarm` | Admin gaté, jamais automatique |
| `chauffage_admin_recharger_diagnostics` | Admin – Recharger les diagnostics | `edilkamin_heat.reload_diagnostics` | Admin local, 0 publish |

Nouveaux services sans script v2 (M3/M5, selon contrat firmware) : `set_manual`,
`return_to_program`, `enable_program`, `disable_program`, `sync_time`,
`set_maintenance`, `set_capability_flags`, `acknowledge_alert`.

## 6. Automatisations v2 (17) → moteur interne / services / entités

### 6.1 Onze alertes → moteur d'alertes interne (`alerts.py`)

Le moteur réévalue au démarrage HA (`homeassistant_started`), avec anti-doublon,
cooldown, acquittement sans reset, résolution uniquement sur état sain (jamais
`unavailable`), en observe = journal + notification persistante sans push.

| Automatisation v2 | Entité/alerte interne (`key`) | Sévérité |
|---|---|---|
| `chauffage_alerte_alarme` | `alarm_active` | P1 |
| `chauffage_alerte_pont_offline` | `bridge_offline` (+ `binary_sensor.bridge_online`) | P1 |
| `chauffage_alerte_incertain` | `uncertain` | P1 |
| `chauffage_alerte_chauffage_eteint` | `heating_expected_off` | P1 |
| `chauffage_alerte_cible_jour` | `target_day_missed` | P1 |
| `chauffage_alerte_piece_froide` | `cold_room` (si sonde réelle configurée) | P1 |
| `chauffage_alerte_programme_invalide` | `invalid_program` | P1 |
| `chauffage_alerte_redemarrage` | `abnormal_reboot` (dedupe `boot_count`) | P2 |
| `chauffage_alerte_heure_invalide` | `time_invalid` + `sensor.time_valid` | P2 |
| `chauffage_alerte_suspension` | `planner_suspended` (+ `uncertain`) | P2 (+ P1) |
| `chauffage_alerte_planning` | `plan_rejected` + `binary_sensor.draft_divergent` | P2 |

### 6.2 Six automatisations non-alerte

| Automatisation v2 | Rôle v2 | Équivalent intégration M6 | Action M6 |
|---|---|---|---|
| `chauffage_planning_publication` | Publie les helpers vers `schedule/set` après 2 s | Plus d'auto-publication ; seul `publish_schedule` admin confirmé publie | Désactiver avant M4 ; supprimer en M6 |
| `chauffage_planning_comparer` | Pose `planning_diverge` (0 publish) | `binary_sensor.draft_divergent` + diff éditeur admin | Désactiver avant M4 ; supprimer en M6 |
| `chauffage_profil_miroir` | Miroir ESP → `input_select.profil_chauffage` | `sensor.override_mode` + `set_profile` | Supprimer en M6 |
| `chauffage_sync_autorite` | Force `planning_ha_autorise` off | `sensor.authority_mode` + gardes `CommandGateway` | Supprimer en M6 |
| `chauffage_time_sync` | Secours `time/set` automatique | `sync_time` admin gaté uniquement (pas d'auto) | Supprimer en M6 |
| `chauffage_retour_immediat_fin` | Efface le bandeau retour après 8 s | Retour UI interne des panneaux | Supprimer en M6 |

## 7. 26 entités legacy 2026.11.7 → aucun équivalent (clear allowlist M6)

Ces entités figurent dans `entity_registry_before.json` mais **ne sont pas
republiées par la découverte RC1f**. Elles n'ont pas d'équivalent dans
l'intégration (certaines valeurs sont couvertes par les diagnostics/intégration ou
restent disponibles via les topics d'état, qui ne doivent jamais être effacés).
**Action M6** : clear manuel **un par un** du topic discovery `config` retenu
(voir `tools/m6_legacy_allowlist.json` et `docs/M6_DECOMMISSION.md` §5), jamais
un topic `*/state`.

| Entité legacy | `unique_id` legacy | Domaine | Topic discovery à clear (allowlist) | Équivalent intégration |
|---|---|---|---|---|
| `binary_sensor.edilkamin_alarme` | `322707E4_edilkamin_alarm` | binary_sensor | `homeassistant/binary_sensor/edilkamin_322707E4_alarm/config` | `binary_sensor.alarm_active` (et alerte P1 `alarm_active`) |
| `sensor.edilkamin_alarme_en_cours` | `322707E4_edilkamin_alarm_label` | sensor | `homeassistant/sensor/edilkamin_322707E4_alarm_label/config` | Aucun direct (message alerte) |
| `sensor.edilkamin_occupation_du_bluetooth` | `322707E4_edilkamin_ble_occupancy` | sensor | `homeassistant/sensor/edilkamin_322707E4_ble_occupancy/config` | Aucun |
| `sensor.edilkamin_duree_de_connexion_bluetooth` | `322707E4_edilkamin_ble_session` | sensor | `homeassistant/sensor/edilkamin_322707E4_ble_session/config` | Aucun |
| `sensor.edilkamin_compteurs_candidats_brut` | `322707E4_edilkamin_counters_raw` | sensor | `homeassistant/sensor/edilkamin_322707E4_counters_raw/config` | Aucun |
| `sensor.edilkamin_planning_de_secours` | `322707E4_edilkamin_diag_fallback` | sensor | `homeassistant/sensor/edilkamin_322707E4_diag_fallback/config` | Aucun (**NO-GO L0**, doit disparaître) |
| `sensor.edilkamin_esp32_memoire_libre_minimale` | `322707E4_edilkamin_diag_heap_min` | sensor | `homeassistant/sensor/edilkamin_322707E4_diag_heap_min/config` | Attributs heartbeat `bridge_last_seen` |
| `sensor.edilkamin_esp32_cause_du_dernier_redemarrage` | `322707E4_edilkamin_diag_reset` | sensor | `homeassistant/sensor/edilkamin_322707E4_diag_reset/config` | Attribut `reset_reason` de `bridge_last_seen` |
| `sensor.edilkamin_esp32_signal_wifi` | `322707E4_edilkamin_diag_rssi` | sensor | `homeassistant/sensor/edilkamin_322707E4_diag_rssi/config` | Attribut `rssi` de `bridge_last_seen` |
| `sensor.edilkamin_esp32_duree_de_fonctionnement` | `322707E4_edilkamin_diag_uptime` | sensor | `homeassistant/sensor/edilkamin_322707E4_diag_uptime/config` | Attribut `uptime_s` de `bridge_last_seen` |
| `sensor.edilkamin_ecritures_en_echec` | `322707E4_edilkamin_diag_writes_failed` | sensor | `homeassistant/sensor/edilkamin_322707E4_diag_writes_failed/config` | Aucun direct |
| `sensor.edilkamin_ecritures_corrigees` | `322707E4_edilkamin_diag_writes_fixed` | sensor | `homeassistant/sensor/edilkamin_322707E4_diag_writes_fixed/config` | Aucun direct |
| `sensor.edilkamin_ecritures_verifiees` | `322707E4_edilkamin_diag_writes_ok` | sensor | `homeassistant/sensor/edilkamin_322707E4_diag_writes_ok/config` | Aucun direct |
| `sensor.edilkamin_nombre_d_allumages` | `322707E4_edilkamin_ignitions` | sensor | `homeassistant/sensor/edilkamin_322707E4_ignitions/config` | `sensor.planner_ignition_count_today` (planner) |
| `sensor.edilkamin_esp32_adresse_ip` | `322707E4_edilkamin_ip` | sensor | `homeassistant/sensor/edilkamin_322707E4_ip/config` | Aucun (diagnostic) |
| `sensor.edilkamin_ventilation_2_3_reelles_brut` | `322707E4_edilkamin_machine_fan23_raw` | sensor | `homeassistant/sensor/edilkamin_322707E4_machine_fan23_raw/config` | Aucun |
| `sensor.edilkamin_puissance_et_ventilation_1_reelles_brut` | `322707E4_edilkamin_machine_power_raw` | sensor | `homeassistant/sensor/edilkamin_322707E4_machine_power_raw/config` | Aucun |
| `sensor.edilkamin_autonomie_granules_brut` | `322707E4_edilkamin_pellet_remaining` | sensor | `homeassistant/sensor/edilkamin_322707E4_pellet_remaining/config` | Aucun |
| `sensor.edilkamin_ventilation_1_reelle` | `322707E4_edilkamin_real_fan1` | sensor | `homeassistant/sensor/edilkamin_322707E4_real_fan1/config` | Aucun |
| `sensor.edilkamin_ventilation_2_reelle` | `322707E4_edilkamin_real_fan2` | sensor | `homeassistant/sensor/edilkamin_322707E4_real_fan2/config` | Aucun |
| `sensor.edilkamin_puissance_reelle` | `322707E4_edilkamin_real_power` | sensor | `homeassistant/sensor/edilkamin_322707E4_real_power/config` | Aucun |
| `sensor.edilkamin_horloge_du_poele_brut` | `322707E4_edilkamin_stove_clock_raw` | sensor | `homeassistant/sensor/edilkamin_322707E4_stove_clock_raw/config` | Aucun |
| `sensor.edilkamin_horodatage_des_trames_du_poele` | `322707E4_edilkamin_stove_frame_time` | sensor | `homeassistant/sensor/edilkamin_322707E4_stove_frame_time/config` | Aucun |
| `sensor.edilkamin_nombre_d_alarmes` | `322707E4_edilkamin_total_alarms` | sensor | `homeassistant/sensor/edilkamin_322707E4_total_alarms/config` | Aucun |
| `sensor.edilkamin_page_web` | `322707E4_edilkamin_web_page` | sensor | `homeassistant/sensor/edilkamin_322707E4_web_page/config` | Aucun |
| `text.edilkamin_mot_de_passe_de_la_page_web` | `322707E4_edilkamin_web_password` | text | `homeassistant/text/edilkamin_322707E4_web_password/config` | Aucun |

> Les topics d'état legacy sous `edilkamin/322707E4/<key>/state` ne font **pas**
> partie de l'allowlist de clear ; ils restent intacts. Seuls les 26 topics
> `homeassistant/.../config` ci-dessus sont clearables, un par un, après backup.

## 8. Découverte firmware RC1f qui reste « firmware discovery »

Décision Q11 : la découverte publiée par le firmware RC1f n'est **pas** nettoyée
par l'allowlist M6. Le firmware la republie à chaque connexion ; un clear serait
écrasé et pourrait perturber les états. Ce qui reste chez le firmware :

| Famille | Topics / entités (exemples) | Équivalent intégration | Décision M6 |
|---|---|---|---|
| Discovery planner (20) | `sensor.edilkamin_*` / `binary_sensor.edilkamin_*` du §2 | Oui, entités `edilkamin_heat` du §2 | Coexistence ; option firmware ultérieure Q11 |
| Découverte legacy statique (8) | `switch.edilkamin_automatic_mode`, `switch.edilkamin_relax`, `switch.edilkamin_chrono`, `switch.edilkamin_standby`, `sensor.edilkamin_status`, `switch.edilkamin_bluetooth_connect`, `sensor.edilkamin_exhaust_temperature`, `sensor.edilkamin_pellet_level` | Partiel (`alarm_active`, `safe_active`, `heating_state`) ; aucun pour fans/chrono/relax/standby | Rester firmware discovery ; **ne pas** automatiser ces entités (risque 2e écrivain) |
| Capteurs découverte (6) | `sensor.edilkamin_code_alarme`, `sensor.edilkamin_warning_flags_raw`, `binary_sensor.edilkamin_pellet_reserve`, `sensor.edilkamin_channel_2_temperature`, `channel_3_temperature`, `sensor.edilkamin_status_code_raw` | Partiel (`alarm_active`, `uncertain`, `heating_state`) | Rester firmware discovery |
| Diagnostics (30 + 2 boutons + 1 résultat) | `sensor.edilkamin_motherboard_*`, `working_hours_*`, `sensor.edilkamin_alarm_acknowledgment_status`, `button.edilkamin_diagnose_aktualisieren`, `button.edilkamin_alarm_quittieren` | Partiel (`bridge_last_seen` attributs, `firmware_version`, `last_command`) ; actions admin via services gatés (`reload_diagnostics`, `reset_alarm`) | Rester firmware discovery ; boutons non utilisés par les panneaux intégration |
| Ventilation / climat | `climate.edilkamin_edilkamin`, `select.edilkamin_ventilation_2`, `fan3` éventuel | **Aucun** : pas de `climate` dans l'intégration (INV-1/INV-7) | Rester firmware discovery ; entités **inscriptibles** : ne jamais les cibler dans des automatisations génériques (INV-10) |
| Journal | `sensor.edilkamin_journal` (`journal/state`, non retenu) | Journal interne intégration/diagnostics | Rester firmware discovery |

## 9. Checklist de migration des automatisations/dashboards utilisateur

1. Exporter le mapping config `id` → `entity_id` depuis le backup/registre (les
   automatisations v2 utilisent les alias français ; le mapping exact est requis
   pour le rollback et le diff d'audit).
2. Remplacer les cibles v2 par les `unique_id` `edilkamin_heat_<bridge>_<key>`
   (ou les entités résolues) : `sensor.edilkamin_autorite` →
   `edilkamin_heat_322707E4_authority_mode`, etc. (§2).
3. Remplacer les appels `script.chauffage_*` / `script.planning_*` par les
   services `edilkamin_heat.*` (§5), en vérifiant les rôles admin/parent.
4. Remplacer les déclencheurs d'alertes v2 par les entités
   `binary_sensor.alert_active` / `alert_p1_active` et `sensor.active_alerts`
   (§6.1) ; ne jamais recréer d'automatisation d'allumage ou de publication
   planning (INV-1/INV-7/INV-10).
5. Supprimer les références aux 26 entités legacy (§7) et aux helpers v2 (§4).
6. Lancer `tools/m6_audit.py` sur les exports locaux : diff de mapping, collisions,
   topics hors allowlist/interdits, legacy present.
7. Pour les dashboards : basculer la tablette sur les panneaux intégrés
   (`edilkamin-parent-panel` / `edilkamin-admin-panel`) avant de retirer
   `chauffage_parents` / `chauffage_admin` (M6 manuel).

## 10. Outillage associé

- `tools/m6_legacy_allowlist.json` : allowlist gelée des 26 topics discovery.
- `tools/m6_audit.py` : audit hors ligne (legacy v2, legacy 26, collisions,
  topics interdits/hors allowlist, diff mapping).
- `tools/m6_dry_run.py` : plan d'actions manuelles de décommissionnement, refus
  si prérequis non attestés.
- `docs/M6_DECOMMISSION.md` : runbook complet, prérequis, backup/rollback,
  cutover par capacité.
