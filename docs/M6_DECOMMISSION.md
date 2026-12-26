# Runbook M6 — décommissionnement HA v2 / legacy / allowlist

**Statut** : préparation documentaire et outillage **strictement hors ligne**
(v0.5.0, 2026-12-26, préparation M6 livrée avec M5). **Aucune action live n'est exécutée par ce dépôt** : aucun
appel Home Assistant, aucun publish/clear MQTT, aucune suppression, aucun flash,
aucun changement d'autorité, d'options ou de NVS. La phase M6 reste **future et
manuelle**, uniquement après les prérequis ci-dessous.

Références : plan HACS intégration §11.2 M6 / §12 E08-S1/S2/S3 / §17.1 /
§8 INV-10/INV-11 / §18 ; plan de correction décision 11 (allowlist 26 legacy, jamais
`*/state` planner/status/next_action/LWT/`homeassistant/status`) ; revue
`/Users/zeto/Edilkamin_BT/docs/review-2026-12-26.md` ; mapping détaillé
`docs/M6_ENTITY_MAPPING.md`.

> État de départ rappelé (revue du 26/12) : gates `L0`, `G-S1`, `G-S2`, `G-S3a`
> non levés, firmware RC1f `2026.12.26-schedRC1f` en shadow, `auto_ignite=false`.
> **M6 n'est pas déclenchable aujourd'hui** ; ce runbook prépare son exécution
> ultérieure, sur backup vérifié et confirmation explicite.

---

## 1. Principes et interdits absolus

1. **ESP32 = seule autorité et seul écrivain du poêle.** L'arrêt/désactivation de
   l'intégration `edilkamin_heat` (comme de HA v2) laisse l'ESP autonome : le
   planning accepté continue de chauffer, la télécommande reste le repli.
2. **Aucune suppression ni clear avant M6**, et jamais pendant M0–M5 (INV-11).
3. **M6 strictement manuel et gaté** : l'outillage de ce dépôt produit uniquement
   un rapport d'audit et un plan d'actions marquées `manual_required=true`,
   `executes_now=false`. Rien n'est supprimé, publié, effacé ou flashé.
4. **Backup vérifié + restauration testée + confirmation utilisateur explicite +
   7–14 jours sans défaut** sont obligatoires avant toute action M6.
5. **Topics interdits absolus** (jamais ciblés par un clear, jamais supprimés) :
   - tout topic `*/state` (planner, override, schedule, autorité, heure, pont,
     poêle, alarme, `command_result/state`, etc.) ;
   - `edilkamin/<bridge>/schedule/status` et `next_action/*` ;
   - `edilkamin/<bridge>/bridge/availability` (LWT) et `bridge/last_seen` ;
   - `homeassistant/status` ;
   - tout topic de commande `*/set` ;
   - tout état actif et tout wildcard MQTT `+`/`#`.
6. **Seule exception clearable** : les **26 topics de configuration discovery**
   legacy listés dans `tools/m6_legacy_allowlist.json`, **un par un**, après
   backup, en phase M6 manuelle. Aucun autre topic discovery (notamment ceux
   republiés par RC1f) n'est clearé.
7. **Aucun flash, aucun reset NVS, aucun changement d'autorité** pendant M6. La
   lecture seule du planning/NVS et de `build-info` suffit.

---

## 2. Prérequis stricts (à attester avant de lancer le dry-run M6)

Cocher chaque ligne avec une preuve datée et joindre l'attestation JSON/YAML lue
par `tools/m6_dry_run.py` (schéma §2.1).

- [ ] **7–14 jours sans défaut après M3+M4 stables** (minimum dur **7 jours**,
      **14 jours recommandés**). Preuves : date de début de stabilité, journal des
      commandes/alertes, 0 incident P1 lié à la migration, 0 commande double,
      0 `uncertain` non résolu, `planner_double_writer_count == 0` stable, 1 seul
      écrivain par action (audit broker). Si un défaut survient, **réinitialiser**
      le compteur et attendre une nouvelle fenêtre complète.
- [ ] **Backup vérifié et restauration testée** : archive M6 complète (§5),
      manifeste SHA-256, vérification d'intégrité, **test de restauration** sur
      instance de test ou procédure de restauration documentée et exécutée au moins
      une fois ; restauration des helpers/scripts/automatisations/dashboards/registre
      vérifiée (pas seulement copie de fichiers). Preuve : log de restauration,
      diff/checksum, capture des entités restaurées.
- [ ] **Confirmation utilisateur explicite** : accord écrit/verbal tracé de
      l'utilisateur/admin (nom, date, périmètre : archivage/suppression v2 + clear
      des 26 topics legacy), sans valeur par défaut ni automatisme. Preuve :
      message/entrée datée dans le journal d'exploitation.
- [ ] **Gates et rollback prêts** : M3+M4 stables et validés (gates M3 fermées,
      `m4_planning_validated`), procédure de rollback **testée au moins une fois
      par capacité** (M3/M4), archive v2 immuable disponible, aucun P0 ouvert,
      aucun incident en cours. Preuve : checklists M3/M4 signées + test rollback.
- [ ] **Arrêt de l'intégration = ESP autonome** : `authority/state.mode == esp`,
      `auto_ignite == false` (sauf M5 explicitement gaté, hors défaut M6),
      `schedule/state` valide (hash `c32cac64` pour le planning par défaut),
      poêle continue de chauffer via ESP + télécommande ; test de désactivation
      d'entrée/reload d'intégration effectué sans impact sur le planning ESP.
      Preuve : `authority/state`, `schedule/state`, observation 24 h après test.
- [ ] **Aucun double écrivain** : automatisations/scripts v2 homonymes déjà
      désactivés lors des cutovers M3/M4 ; `double_writer_count` stable ;
      aucune alerte `suspended:double_writer` ; audit broker 0 publish v2.
- [ ] **Outillage hors ligne validé** : `tools/m6_audit.py` et
      `tools/m6_dry_run.py` exécutés sur exports locaux ; dry-run `exit 0` avec
      attestation complète, rapport archivé.

### 2.1 Attestation JSON/YAML attendue par `m6_dry_run.py`

```json
{
  "backup": {
    "verified": true,
    "restore_tested": true,
    "created_at": "2026-12-26T18:00:00+01:00",
    "path": "/backups/edilkamin-m6-20261226.tar.zst",
    "sha256_manifest": "<sha256 du manifeste>",
    "scope": [
      "helpers", "scripts", "automations", "dashboards",
      "entity_registry", "device_registry", "storage_cible",
      "retained_topics", "firmware_schedule_readonly", "build_info"
    ]
  },
  "stability": {
    "stable_since": "2026-12-12",
    "stable_days": 14,
    "incidents": 0
  },
  "confirmation": {
    "explicit": true,
    "user": "admin",
    "confirmed_at": "2026-12-26T18:05:00+01:00",
    "scope": "archivage/suppression v2 + clear allowlist 26 discovery config"
  },
  "gates": {
    "m3_m4_stable": true,
    "rollback_ready": true
  },
  "integration": {
    "authority_mode": "esp",
    "esp_autonomous": true,
    "auto_ignite": false
  }
}
```

Règles de refus de `m6_dry_run.py` (codes retour §10) :
- `backup.verified` ou `backup.restore_tested` non strictement `true` → **refus
  exit 3** ;
- `stable_days < 7` (ou dates < 7 jours, ou `incidents > 0`, ou champ manquant/
  invalide) → **refus exit 3** ;
- confirmation non `true` → **refus exit 3** ;
- gates M3/M4 non attestées ou rollback non prêt → **refus exit 3** ;
- ESP non autonome (`authority_mode` ≠ `esp` et `esp_autonomous` non `true`,
  ou autorité `shadow`/`ha`) → **refus exit 3** ;
- allowlist contenant un topic interdit ou hors format discovery → **refus exit 2**
  (garde-fou absolu, aucune action générée).

---

## 3. Inventaire v2 et ce qui reste MANUEL après 7–14 jours + gates

Inventaire gelé (aucune suppression automatique par ce dépôt) :

| Catégorie | Quantité | Détail (source) | Devenir M6 |
|---|---|---|---|
| Helpers | **17 identifiants / 18 entités** | `ha/v2/helpers.json` : 4 `input_datetime`, 3 `input_number`, 1 `input_select`, 4 `input_boolean`, 5 `input_text`, 1 `timer` (`input_text.retour_immediat` + `timer.retour_immediat` partagent l'id `retour_immediat`) | Archiver puis désactiver/supprimer via UI/API HA, un par un |
| Scripts | **15** | `ha/v2/scripts/*.json` : 7 actions parent, 2 profils, `noter_retour`, `planning_adopter`, `planning_publier`, 4 admin (`autorite`, `recharger_diagnostics`, `reset_alarme`, `safe`) | Archiver puis supprimer config script |
| Automatisations | **17** | `ha/v2/automations/*.json` : 11 alertes, `planning_publication`, `planning_comparer`, `profil_miroir`, `sync_autorite`, `time_sync`, `retour_immediat_fin` | Désactiver d'abord, vérifier 0 publish, puis supprimer config |
| Dashboards | **2** | `ha/v2/dashboards/parents.json` (`chauffage_parents`), `admin.json` (`chauffage_admin`) | Archiver JSON puis retirer de la sidebar/stockage ; basculer tablette sur panneaux intégrés |
| Hors inventaire 2 dashboards | démo + scripts démo | `chauffage-demo`, `demo_chauffage_profil_confort/eco`, helpers `demo_*` | **Protégés** : ne pas supprimer avec v2 ; retirer uniquement la vue `Planning` déjà traitée en M4 |

Détail exhaustif et mapping : `docs/M6_ENTITY_MAPPING.md` §4–§7.

### 3.1 Ce qui reste strictement manuel (aucune suppression automatique)

Chaque étape ci-dessous doit être exécutée **plus tard, à la main**, avec preuve
joignable ; les commandes sont des **modèles** à adapter (ne jamais les lancer
depuis ce dépôt en préparation M6) :

1. **Archiver** (avant toute modification) : copie `ha/v2/`, exports live
   helpers/scripts/automations/dashboards, `.storage` ciblé, registre
   entités/devices, snapshot topics, `build-info` ; `tar` + `sha256sum` + manifeste.
   Preuve : `sha256sum -c manifest.sha256` OK + test de restauration attesté.
2. **Automatisations v2 (17)** : désactiver d'abord via le commutateur UI HA,
   vérifier 0 publish broker et 0 référence restante, puis supprimer la config
   `/api/config/automation/config/<id>` une par une (admin, manuel). Preuve :
   entité absente de `/api/config`, audit broker 0 publish, `m6_audit.py` sans
   `legacy_v2_automation_present`.
3. **Scripts v2 (15)** : supprimer la config `/api/config/script/config/<id>` (ou
   UI) un par un après vérification qu'aucun dashboard/automatisation ne les
   appelle. Preuve : `/api/config` absent, grep dashboards vide, audit exit 0.
4. **Helpers v2 (17 ids / 18 entités)** : retirer via UI ou WebSocket admin HA
   (`input_*/delete`, `timer/delete`) un par un, après disparition des
   scripts/automatisations qui les utilisent. Preuve : `input_*/list` et
   `timer/list` sans les 17 ids, audit exit 0.
5. **Dashboards v2 (2)** : archiver le JSON, basculer la tablette parents et
   l'admin sur les panneaux intégrés, puis supprimer `chauffage_parents` et
   `chauffage_admin` de `lovelace/dashboards` (`lovelace/dashboards/delete`).
   Preuve : `lovelace/dashboards/list` sans ces deux ids, capture tablette.
6. **Clear des 26 topics discovery legacy** : §5, un par un, jamais de wildcard.
7. **Vérification finale + 7 jours supplémentaires** : audit `exit 0`, 7 jours
   sans incident, doc/runbook mis à jour, archive conservée.

---

## 4. Mapping v2/legacy → intégration `edilkamin_heat`

Le mapping complet (entity_ids, unique_ids, domaines, scripts, automatisations,
26 legacy, découverte firmware restante) est dans **`docs/M6_ENTITY_MAPPING.md`**.
Synthèse :

- **Découverte planner firmware (20 entités)** → entités `sensor`/`binary_sensor`
  de l'intégration `edilkamin_heat_<bridge>_<key>` (ex.
  `sensor.edilkamin_autorite` → `edilkamin_heat_322707E4_authority_mode`,
  `binary_sensor.edilkamin_heure_valide` → `sensor` `time_valid`, domaines
  `binary_sensor→sensor` pour ce cas).
- **Entités sans équivalent v2** (créées par l'intégration) : `heating_state`,
  `room_temperature`, `auto_ignite`, `bridge_alert`, `uncertain`,
  `alarm_active`, `schedule_valid`, `draft_divergent`, `maintenance`,
  `safe_active`, `planner_suspended`, `alert_active`, `alert_p1_active`,
  `active_alerts`, `observation_mode`.
- **Helpers v2** → panneau admin Planning/brouillon + services
  (`schedule_save_draft`, `adopt_schedule`, `publish_schedule`) ; `planning_diverge`
  → `binary_sensor.draft_divergent` ; `chauffage_maintenance` →
  `binary_sensor.maintenance` + `set_maintenance` ; `planning_ha_autorise` sans
  équivalent (autorité `ha` non exposée).
- **Scripts v2 (15)** → services `edilkamin_heat.*` (`stop`, `boost`,
  `cancel_boost`, `resume`, `turn_on`, `adjust`, `set_profile`, `set_authority`,
  `safe`, `reset_alarm`, `reload_diagnostics`, `publish_schedule`,
  `adopt_schedule`) ; `chauffage_noter_retour` → retour UI interne.
- **Automatisations v2 (17)** → 11 alertes = moteur interne (`alarm_active`,
  `bridge_offline`, `uncertain`, `heating_expected_off`, `target_day_missed`,
  `cold_room`, `invalid_program`, `abnormal_reboot`, `time_invalid`,
  `planner_suspended`, `plan_rejected`) ; les 6 autres = éditeur/panneau/alertes
  sans publication automatique (`planning_publication` supprimée, remplacée par
  `publish_schedule` admin confirmé ; `planning_comparer` → `draft_divergent` ;
  `profil_miroir` → `override_mode`/`set_profile` ; `sync_autorite` → gardes
  serveur ; `time_sync` → `sync_time` admin gaté ; `retour_immediat_fin` → UI).
- **26 entités legacy 2026.11.7** → **aucun équivalent** (obsolètes, non
  republiées par RC1f) : clear des 26 discovery config topics uniquement, jamais
  les états.
- **Découverte firmware RC1f restante** (planner 20 + legacy statique/capteurs/
  diagnostics/fans/climate/journal) → reste **firmware discovery** (décision Q11) ;
  ne pas clearer (le firmware la republie). `climate`/fans/switches restent des
  entités inscriptibles côté firmware : ne jamais les cibler dans des
  automatisations génériques (INV-10).

---

## 5. Allowlist 26 topics legacy/discovery et procédure de clear manuelle

### 5.1 Liste gelée (26 topics `homeassistant/.../config` uniquement)

Source : `tools/m6_legacy_allowlist.json` (dérivée du snapshot registre
`ha/v2/backups/20261226-121831-916027/entity_registry_before.json` croisé avec les
sources de découverte RC1f ; **à reconfirmer contre le snapshot MQTT L0**
`homeassistant/#` + `edilkamin/322707E4/#` avant tout clear).

| # | Topic discovery à clear (allowlist) | Entité legacy |
|---|---|---|
| 1 | `homeassistant/binary_sensor/edilkamin_322707E4_alarm/config` | `binary_sensor.edilkamin_alarme` |
| 2 | `homeassistant/sensor/edilkamin_322707E4_alarm_label/config` | `sensor.edilkamin_alarme_en_cours` |
| 3 | `homeassistant/sensor/edilkamin_322707E4_ble_occupancy/config` | `sensor.edilkamin_occupation_du_bluetooth` |
| 4 | `homeassistant/sensor/edilkamin_322707E4_ble_session/config` | `sensor.edilkamin_duree_de_connexion_bluetooth` |
| 5 | `homeassistant/sensor/edilkamin_322707E4_counters_raw/config` | `sensor.edilkamin_compteurs_candidats_brut` |
| 6 | `homeassistant/sensor/edilkamin_322707E4_diag_fallback/config` | `sensor.edilkamin_planning_de_secours` |
| 7 | `homeassistant/sensor/edilkamin_322707E4_diag_heap_min/config` | `sensor.edilkamin_esp32_memoire_libre_minimale` |
| 8 | `homeassistant/sensor/edilkamin_322707E4_diag_reset/config` | `sensor.edilkamin_esp32_cause_du_dernier_redemarrage` |
| 9 | `homeassistant/sensor/edilkamin_322707E4_diag_rssi/config` | `sensor.edilkamin_esp32_signal_wifi` |
| 10 | `homeassistant/sensor/edilkamin_322707E4_diag_uptime/config` | `sensor.edilkamin_esp32_duree_de_fonctionnement` |
| 11 | `homeassistant/sensor/edilkamin_322707E4_diag_writes_failed/config` | `sensor.edilkamin_ecritures_en_echec` |
| 12 | `homeassistant/sensor/edilkamin_322707E4_diag_writes_fixed/config` | `sensor.edilkamin_ecritures_corrigees` |
| 13 | `homeassistant/sensor/edilkamin_322707E4_diag_writes_ok/config` | `sensor.edilkamin_ecritures_verifiees` |
| 14 | `homeassistant/sensor/edilkamin_322707E4_ignitions/config` | `sensor.edilkamin_nombre_d_allumages` |
| 15 | `homeassistant/sensor/edilkamin_322707E4_ip/config` | `sensor.edilkamin_esp32_adresse_ip` |
| 16 | `homeassistant/sensor/edilkamin_322707E4_machine_fan23_raw/config` | `sensor.edilkamin_ventilation_2_3_reelles_brut` |
| 17 | `homeassistant/sensor/edilkamin_322707E4_machine_power_raw/config` | `sensor.edilkamin_puissance_et_ventilation_1_reelles_brut` |
| 18 | `homeassistant/sensor/edilkamin_322707E4_pellet_remaining/config` | `sensor.edilkamin_autonomie_granules_brut` |
| 19 | `homeassistant/sensor/edilkamin_322707E4_real_fan1/config` | `sensor.edilkamin_ventilation_1_reelle` |
| 20 | `homeassistant/sensor/edilkamin_322707E4_real_fan2/config` | `sensor.edilkamin_ventilation_2_reelle` |
| 21 | `homeassistant/sensor/edilkamin_322707E4_real_power/config` | `sensor.edilkamin_puissance_reelle` |
| 22 | `homeassistant/sensor/edilkamin_322707E4_stove_clock_raw/config` | `sensor.edilkamin_horloge_du_poele_brut` |
| 23 | `homeassistant/sensor/edilkamin_322707E4_stove_frame_time/config` | `sensor.edilkamin_horodatage_des_trames_du_poele` |
| 24 | `homeassistant/sensor/edilkamin_322707E4_total_alarms/config` | `sensor.edilkamin_nombre_d_alarmes` |
| 25 | `homeassistant/sensor/edilkamin_322707E4_web_page/config` | `sensor.edilkamin_page_web` |
| 26 | `homeassistant/text/edilkamin_322707E4_web_password/config` | `text.edilkamin_mot_de_passe_de_la_page_web` |

**Ne jamais toucher** : tout `*/state` (dont `schedule/state`, `authority/state`,
`override/state`, `planner/state`, `next_action/state`, `active_slot/state`,
`planner/last_result/state`, `planner/diag/state`, `time_valid/state`,
`time_source/state`, `time/last_sync/state`, `bridge/alert/state`,
`stove_reachable/state`, `command_result/state`), `schedule/status`,
`next_action/*`, `bridge/availability` (LWT), `bridge/last_seen`,
`homeassistant/status`, tout `*/set`, et les topics d'état legacy
`edilkamin/322707E4/<key>/state`. Les 26 topics ci-dessus sont les seuls clearables.

### 5.2 Procédure de clear un par un (phase M6 manuelle uniquement)

Préconditions : §2 satisfaits, backup §5.3 vérifié, snapshot L0 reconfirmé, aucun
autre opérateur MQTT, intégration en observation/lecture seule ou désactivée,
autorité ESP inchangée.

1. **Reconfirmer la liste** contre le snapshot MQTT retenu L0 (`homeassistant/#`
   et `edilkamin/322707E4/#`) : exactement 26 topics `config` correspondant à
   l'allowlist ; vérifier qu'aucun n'est republié par RC1f (comparaison aux sources
   `Helper.h`/`SensorDiscovery.h`/`DiagnosticDiscovery.h`/`FanDiscovery.h`/`main.cpp`).
2. **Snapshot avant clear** : sauvegarder payload/topic/qos/retain des 26 topics
   + tous les topics retenus protégés ; vérifier l'archive.
3. Pour **chaque** topic de l'allowlist, dans l'ordre (un seul à la fois, jamais
   de wildcard) :
   ```bash
   # MODÈLE MANUEL — ne pas exécuter depuis ce dépôt ; remplacer broker/user/password
   mosquitto_pub -h <broker> -p <port> -u <user> -P <password> \
     -q 1 -r -n -t '<topic_allowlist_exact>'
   ```
   Vérifier immédiatement :
   ```bash
   mosquitto_sub -h <broker> -p <port> -u <user> -P <password> -v \
     -t 'homeassistant/#' | grep -F '<topic_allowlist_exact>' || true
   ```
   (le topic doit avoir disparu des retenus ; le payload est vide, QoS 1, retain
   actif). Attendre le traitement MQTT HA (ou recharger l'intégration MQTT/HA si
   nécessaire) et vérifier que l'entité legacy correspondante quitte le registre.
   Preuve : ligne de journal horodatée (topic, opérateur, résultat, snapshot
   avant/après). Passer au topic suivant seulement après preuve.
4. **Vérifications après les 26 clears** :
   - registre : 0 entité des 26 (`m6_audit.py` : `legacy_26_entities_present == 0`,
     `legacy_26_topics_present == 0`) ;
   - topics protégés toujours présents et inchangés (`schedule/state` valide,
     `authority/state.mode == esp`, `bridge/availability`, `schedule/status`,
     `next_action/state`, etc.) ;
   - poêle/planning inchangés, aucune alerte, `double_writer_count == 0` ;
   - `m6_audit.py` `exit 0` sur un nouvel export local.

---

## 6. Backup, restauration et rollback

### 6.1 Portée du backup M6 (ciblé, vérifié, sans secret dans les rapports)

| Élément | Contenu | Vérification |
|---|---|---|
| HA `.storage` ciblé | `core.config_entries` (entrées `edilkamin_heat` + options/flags), `core.entity_registry`, `core.device_registry`, `core.restore_state`, `input_boolean`, `input_datetime`, `input_number`, `input_select`, `input_text`, `timer`, `lovelace` + `lovelace.chauffage_parents` / `chauffage_admin` / `chauffage_demo` (selon stockage) | JSON valide, tailles, SHA-256 |
| Helpers / scripts / automatisations / dashboards v2 | Export JSON live complet (ou `ha/v2/backups/<horodatage>/` + `ha/v2/*.json` sources) ; 17 ids/18 entités, 15 scripts, 17 automatisations, 2 dashboards + démo | Comptes exacts, JSON parse, ids |
| Registre entités / devices | `entity_registry` complet, `device_registry`, mapping automation config id → entity_id | Comptes, entités 26 legacy identifiées |
| Snapshot MQTT retenus | `homeassistant/#` et `edilkamin/322707E4/#` avec `topic`, `payload`, `retain`, `qos` ; inclure les 26 topics legacy + états protégés | JSON valide, SHA-256, liste 26 |
| Firmware planning/NVS (lecture seule) | payload retenu `schedule/state`, `authority/state`, `planner/state` ; copie du `schedule.json`/NVS **en lecture seule** si outil existant, **sans reset** ; notes U1/gates | Comparaison hash `c32cac64`, pas d'écriture |
| Build-info / SHA firmware | `webflash-esp32dev/build-info.json` (RC1f `2026.12.26-schedRC1f`, commit `ef17050…`, `dirty=false`, SHA-256 binaires/sources), version intégration `manifest.json` 0.5.0, commit intégration | SHA-256 vérifiés, `dirty=false` |
| Config attestation | fichier §2.1 + journal des décisions | Relu par `m6_dry_run.py` |

- Archive et manifeste conservés **hors ligne** ; aucun secret/téléphone/token ne
  doit apparaître dans le rapport d'audit ou le plan.
- Test de restauration : restaurer sur une instance de test/container ou vérifier
  la conservation des fichiers/JSON + procédure HA de restauration ; consigner la
  date, l'opérateur et le résultat. **Sans restauration testée, pas de M6.**

### 6.2 Rollback (à tester avant M6, puis disponible pendant 7 jours après)

**Rollback global (désactivation d'entrée = ESP autonome)** :
1. Désactiver l'entrée `edilkamin_heat` (ou remettre les flags capacité à `false`
   et `observe=true`) ; vérifier `authority/state.mode == esp` et
   `schedule/state` inchangé : le poêle continue seul, télécommande disponible.
2. Si retour v2 décidé : restaurer l'archive v2 (helpers/scripts/automations/
   dashboards/`.storage` ciblé) ou, à partir de l'archive `ha/v2`, réappliquer la
   configuration gelée via l'outil v2 après vérification qu'aucune capacité
   équivalente de l'intégration n'est active (INV-10 : jamais deux écrivains).
3. Ne jamais flasher, ne jamais reset NVS, ne jamais changer l'autorité pour
   « forcer » un retour.
4. Vérifier après rollback : 0 double écrivain, `double_writer_count == 0`,
   planning ESP inchangé, alertes/tablette opérationnelles, audit broker
   cohérent (0 publish en observe/shadow, 1 publish par commande autorisée).

**Rollback par capacité** : remettre le flag à `false` (reload d'entrée) et
réactiver uniquement la capacité v2 homologue depuis le backup (même règle : une
seule active). Capacités : `alerts`, `parent_actions`, `admin_planning`,
`safe_reset_admin`, `deadman` (différé), `auto_ignite` (M5 gaté hors ligne,
live verrouillé).

**Après clear des 26 topics legacy** : le rollback ne nécessite pas de
re-publier ces découvertes obsolètes ; si nécessaire, les payloads sauvegardés
peuvent être rejoués manuellement (mais le firmware RC1f ne les republie pas). Les
états MQTT n'ont pas été touchés, le firmware et le planning sont intacts.

---

## 7. Flags et cutover par capacité (conditions, preuves, rollback)

Défauts : `observe=true`, `alerts=false`, `parent_actions=false`,
`admin_planning=false`, `deadman=false`, `safe_reset_admin=false`,
`auto_ignite=false`. Les gardes serveur (`CommandGateway`, gates) ne sont jamais
remplacées par une simple option UI. **Aucune capacité n'est activée par ce
document ou ces outils.**

| Capacité / flag | Conditions AVANT | Capacité v2 à couper AVANT | Preuves APRÈS | Test rollback |
|---|---|---|---|---|
| `observe` (défaut `true`) | Aucun gate pour observation lecture seule ; `observe=false` seulement avec gates M3 prêtes | Aucune (lecture seule) | **Audit broker 0 publish** en observe/shadow sur setup/reload/reconnexion/commandes refusées ; aucune écriture BLE | Remettre `observe=true` (reload) ; vérifier 0 publish |
| `alerts` (observation ; push gaté) | M1/M2 ; observation + notification persistante/journal ; push seulement hors observe avec gates | Automatisations `chauffage_alerte_*` v2 désactivées avant bascule pour éviter doublons | 11 règles testées déclenchement/non-déclenchement/résolution/restart ≤2 min ; 0 publish ; pas de push parent en observe ; résolution jamais sur `unavailable` | Désactiver `alerts` → réactiver alertes v2 depuis backup ; vérifier 0 doublon |
| `parent_actions` | **L0 GO + P0 firmware fermés + G-S1 + G-S2**, autorité `esp`, `auto_ignite=false`, pont en ligne/poêle joignable selon action, `stop` prioritaire | Scripts/dashboards v2 parents (`chauffage_arreter`, `plus_chaud`, `annuler_plus_chaud`, `reprendre`, `allumer`, `ajuster`, `profil_*`) et dashboards parents | **1 action = 1 publish** (audit broker) `qos=0 retain=False` ; confirmation fraîche corrélée ; timeout incertain verrouillé sans retry ; stop testé BLE offline/incertain | Flag off + reload ; réactiver scripts/dashboard v2 ; vérifier 0 publish croisé/0 double écrivain |
| `admin_planning` | **M3 + gates M3 + `m4_planning_validated`** + tests BLE planner bout en bout + confirmations fraîches | `chauffage_planning_publication` et `chauffage_planning_comparer` désactivées ; `planning_esp_actif` non second écrivain | A/B payload canonique 203 o / CRC `c32cac64` ; **1 seul `schedule/set`** par publication admin confirmée ; `schedule/status` frais `validated*` + hash + `schedule/state` ; timeout 45 s incertain sans retry ; 0 publish en shadow/observe | Flag off + reload ; réactiver comparaison v2 (sans publication auto) ; vérifier brouillon non réappliqué et planning ESP inchangé |
| `safe_reset_admin` | Gates M3 + contrat reset/safe validé (`reset_alarm_contract_validated`), admin strict, confirmation forte, `safe` ne laisse passer que stop/safe(true) | Scripts `chauffage_admin_safe`, `chauffage_admin_reset_alarme` (et dashboards admin v2 si utilisés) | Refus non-admin/système, 0 publish sur refus ; 1 publish par action admin confirmée ; reset jamais automatique ; journal d'audit | Flag off → réactiver scripts admin v2 ; vérifier 0 publish résiduel |
| `deadman` (différé) | **Refusé** aujourd'hui (`capability_deferred_deadman`, décision Q4) ; plus tard dead-man **externe à HA** (2 checks distincts « HA vivant » / « chauffage sain »), URL secrète caviardée | Aucune capacité v2 homologue (dead-man absent v2) | Pings émis seulement si chauffage sain ; arrêt si pont down/heure invalide/planning invalide ; test manuel documenté ; 0 publish MQTT | Désactiver l'option/URL → plus de ping, aucune alerte HA interne ; procédure test mensuel |
| `auto_ignite` (M5 seulement) | **G-S3a + G-S3 + U1 levés + capacité firmware annoncée** ; firmware doit refuser `auto_ignite:true` tant que U1 non résolu (`rejected:u1_unresolved`) ; sinon jamais publié (INV-3) | Aucune automatisation v2 d'allumage auto (v2 n'expose pas `auto_ignite=true`) ; vérifier absence d'écrivain concurrent | Test poêle froid supervisé réussi (07:00 réel), pas d'allumage rétroactif, compteur ≤1/jour, service admin + confirmation forte, **jamais `auto_ignite:true` avant gates** | Kill switch/flag off + service admin false ; vérifier firmware reste en `esp auto_ignite=false`, aucun allumage résiduel |

**Preuves d'audit broker** (à faire manuellement plus tard, hors ligne pour ce
dépôt) :
- en observe/shadow : 0 publication de l'intégration sur `*/set` et
  `homeassistant/.../config` (capture broker / logs MQTT) ;
- par commande autorisée : exactement 1 publish `qos=0 retain=False`, aucun retry
  après timeout/reconnexion/restart ;
- double écrivain : `planner/diag/state` `double_writer_count` stable, aucune
  alerte `suspended:double_writer`, aucun publish v2 parallèle.

---

## 8. Automatique/hors ligne vs strictement manuel/gaté

| Automatique / hors ligne (ce dépôt, 0 réseau) | Strictement manuel / gaté (jamais exécuté par ce dépôt) |
|---|---|
| `tools/m6_audit.py` : lit exports locaux (registre, états, topics, inventaire, dashboards), détecte legacy v2/26, collisions, topics hors allowlist/interdits, diff mapping ; écrit seulement `--report` explicite `.json` (écrasement refusé sans `--force`, symlinks/traversées/chemins protégés refusés) | Toute action HA live : UI/API, suppression helpers/scripts/automatisations/dashboards, reload/restart |
| `tools/m6_dry_run.py` : lit attestation + inventaire + allowlist + snapshot ; **refuse** si prérequis manquants ; produit un plan JSON `manual_required=true`, `executes_now=false`, clear allowlist un par un avec commande modèle | Tout clear MQTT (`mosquitto_pub`), audit broker, snapshot MQTT live |
| Tests `tests/test_m6_scripts.py` : pytest offline, scan statique 0 réseau/import HA, refus prérequis, garde-fou topics interdits, plan sans écriture hors rapport | Backup live, test de restauration, vérifications registre/entités, confirmation utilisateur datée |
| `docs/M6_*.md`, `tools/m6_legacy_allowlist.json` : runbook, mapping, allowlist gelée | Activation/désactivation de flags/capacités, tests de rollback, observation 7 jours |
| Validation du plan/rapport JSON, codes retour déterministes | Firmware : **aucune action** (pas de flash, pas de reset NVS, pas de changement d'autorité/`auto_ignite`) |

---

## 9. Déroulé M6 proposé (J0 → J+7), 100 % manuel

- **J-1** : vérifier §2 (stabilité 7–14 j, backup vérifié/restauré, confirmation,
  gates/rollback, ESP autonome) ; produire l'attestation ; lancer hors ligne
  `m6_dry_run.py` → `exit 0` et archiver le plan.
- **J0 (matin)** : refaire un backup ciblé frais + snapshot topics ; archiver v2 ;
  vérifier checksums.
- **J0 — automatisations puis scripts** : désactiver les 17 automatisations v2,
  vérifier 0 publish broker, supprimer les configs une par une ; supprimer les 15
  scripts après vérification des références.
- **J0 — helpers puis dashboards** : supprimer 17 ids / 18 entités helpers ;
  basculer tablette sur panneaux intégrés ; archiver/supprimer `chauffage_parents`
  et `chauffage_admin` (ne pas toucher à la démo).
- **J0 — clear allowlist** : les 26 topics discovery legacy un par un (§5.2), avec
  preuve par topic ; vérifier les topics protégés inchangés.
- **J0 — fin** : export registre/états/topics + `m6_audit.py` → **exit 0** ;
  archiver rapport/plan/preuves.
- **J+1 … J+7** : observation 7 jours sans incident (planning ESP, alertes,
  commandes, 0 double écrivain) ; conserver archive et rollback prêts.
- **J+7** : clôture M6, mise à jour doc/runbook, archivage final. Critères de
  sortie : 0 helper/script/automatisation/dashboard v2 actif, 0 des 26 topics
  legacy, 0 collision, topics protégés intacts, audit `exit 0`, 7 jours
  supplémentaires sans incident, décision discovery firmware Q11 tracée.

---

## 10. Outils hors ligne : usage et codes retour

```bash
# Audit (aucun réseau ; sortie stdout + rapport JSON optionnel)
python3 tools/m6_audit.py \
  --entities exports/entity_registry.json \
  --states exports/states.json \
  --topics exports/retained_topics.json \
  --inventory exports/v2_inventory.json \
  --dashboards exports/dashboards.json \
  --report exports/m6_audit_report.json

# Dry-run (refuse si prérequis non attestés ; n'exécute rien)
python3 tools/m6_dry_run.py \
  --backup-config exports/m6_attestation.json \
  --inventory exports/v2_inventory.json \
  --topics exports/retained_topics.json \
  --report exports/m6_plan.json
```

Formats d'entrée acceptés (JSON, ou sous-ensemble YAML simple pour `.yaml/.yml`) :
- **registre entités** : liste HA (`entity_id`, `unique_id`, `platform`, …) ou
  `{"entities": [...]}` (export local uniquement) ;
- **états** : dict `entity_id -> {state, attributes}` (snapshot HA) ou liste ;
- **topics** : dict/liste de `{topic, payload, retain, qos}` et/ou
  `{"clear_candidates": [...]}` / `{"legacy_topics": [...]}` / entrées marquées
  `action: "clear"` ; un simple liste de chaînes est traitée comme candidats de
  clear (donc soumise à l'allowlist et aux interdits) ;
- **inventaire v2** : `{"helpers": [...], "scripts": [...], "automations": [...],
  "dashboards": [...]}` (chaînes ou objets `{domain,id,entity_id}` /
  `{id,entity_id,alias}` / `{id,url_path}`) ; défaut = inventaire gelé
  (17 ids/18 entités helpers, 15 scripts, 17 automatisations, 2 dashboards) ;
- **attestation** : §2.1.

| Code | `m6_audit.py` | `m6_dry_run.py` |
|---|---|---|
| `0` | Aucune violation | Plan prêt (manual only), aucune action exécutée |
| `2` | Violations détectées (legacy v2/26, collision, topic interdit/hors allowlist, mapping) | Violation/garde-fou (allowlist invalide/interdite, topic interdit) → aucune action |
| `3` | — | Prérequis M6 non attestés (backup/restauration, 7–14 j, confirmation, gates, rollback, ESP autonome) → aucune action |
| `4` | Entrée/usage invalide | Entrée/usage invalide |

**Garde-fou absolu** : `m6_dry_run.py` ne génère jamais d'action sur un topic
`*/state`, `schedule/status`, `next_action/*`, `bridge/availability` (LWT),
`bridge/last_seen`, `homeassistant/status`, `*/set`, ni wildcard ; toute
allowlist ou cible hors des 26 discovery config topics est refusée avant
génération du plan. Le plan ne fait aucune écriture hors `--report`
explicite `.json` via la garde `write_report` ; un rapport existant n'est
écrasé qu'avec `--force`, toute collision du `--report` résolu avec un fichier
d'entrée fourni est refusée (`report_path_input_collision`, aucune écriture) et les
symlinks/traversées/chemins protégés sont refusés. Les commandes manuelles
(`mosquitto_pub`, API HA) restent des chaînes de rapport
(`manual_required=true`, `executes_now=false`) jamais exécutées par l'outillage.
Tests : `tests/test_m6_scripts.py` (+ tests pentest offline).

---

## 11. Limites et signature

- Ce runbook et ces scripts sont **préparatoires et hors ligne** : ils ne
  prouvent pas l'exécution M6, ne contactent ni HA ni le broker, ne modifient ni
  firmware ni NVS ni autorité.
- La liste 26 legacy est dérivée du snapshot local du 26/12 et des sources
  firmware ; elle doit être **reconfirmée contre le snapshot MQTT L0** avant le
  clear manuel.
- La discovery firmware RC1f (planner + legacy restante) reste publiée par le
  firmware ; sa désactivation éventuelle est une décision firmware séparée (Q11),
  hors M6.
- Toute exécution réelle reste soumise aux gates, au backup vérifié, à la
  restauration testée et à la confirmation utilisateur explicite.

| Rôle | Nom | Date | Décision / preuve |
|---|---|---|---|
| Utilisateur/admin (confirmation explicite M6) | | | |
| Exploitant (backup vérifié + restauration testée) | | | |
| Relecteur sécurité (gates/rollback/ESP autonome) | | | |
