# Correspondance des entités — HA v2 / découverte firmware → `edilkamin_heat`

En M0, l'intégration est **propriétaire de ses propres entités** :

- unique_id : `edilkamin_heat_<bridge_id>_<key>` (ex. `edilkamin_heat_322707E4_authority_mode`) ;
- device : `identifiers = {("edilkamin_heat", "<bridge_id>")}`, `DeviceInfo` dataclass ;
- aucune collision avec la découverte firmware (`unique_id=322707E4_edilkamin_*`,
  device MQTT) ni avec les entités HA v2.

Les entités v2 et la découverte firmware restent visibles pendant M0–M2
(coexistence assumée, aucun nettoyage avant M6 sur backup vérifié, INV-11).

## Table de correspondance (une entrée = un pont)

| Entité HA v2 / firmware (legacy) | Nouvelle entité `edilkamin_heat` | Type / catégorie | Source MQTT | Notes M0 |
|---|---|---|---|---|
| `sensor.edilkamin_autorite` | `sensor.<device>_autorite` (key `authority_mode`) | sensor enum (`ha`/`shadow`/`esp`) | `authority/state` | lecture seule ; attributs `auto_ignite`, `at`, `by` |
| `sensor.edilkamin_consigne_active` | key `target_temperature` | sensor °C | `override/state` (+ `schedule/state`) | `unknown` si donnée périmée |
| `sensor.edilkamin_chauffage_mode` | key `override_mode` | sensor enum | `override/state` | attributs profil/cible/until/last_id |
| `sensor.edilkamin_chauffage_jusqua` | key `override_until` | sensor timestamp (diagnostic) | `override/until/state` | `none` → `unknown` |
| `sensor.edilkamin_creneau_actif` | key `active_slot` | sensor enum (`jour`/`nuit`/`fallback`/`none`) | `active_slot/state` | — |
| `sensor.edilkamin_planning_prochain` | key `next_action` | sensor timestamp | `next_action/state` | attributs `profile`, `temp` |
| `sensor.edilkamin_planning_statut` | key `schedule_status` | sensor (diagnostic) | `schedule/status` | attributs raison/hash/at |
| `sensor.edilkamin_planning_version` | keys `schedule_hash`, `schedule_accepted_at` | sensors (diagnostic) | `schedule/state` | hash + accepté le |
| `sensor.edilkamin_programme_etat` | key `planner_state` | sensor (diagnostic) | `planner/state` | token brut |
| `sensor.edilkamin_dernier_resultat` | key `last_result` | sensor (diagnostic) | `planner/last_result/state` | token brut |
| `sensor.edilkamin_derniere_commande` | key `last_command` | sensor (diagnostic) | `command_result/state` | attributs id/origin/field/status/reason/at |
| `sensor.edilkamin_programme_diag` | keys `planner_ignition_count_today`, `planner_double_writer_count`, `planner_boot` | sensors (diagnostic) | `planner/diag/state` | — |
| `binary_sensor.edilkamin_heure_valide` / `sensor.edilkamin_heure_valide` | key `time_valid` | sensor enum `on`/`off` (diagnostic) | `time_valid/state` | — |
| `sensor.edilkamin_source_heure` | key `time_source` | sensor enum (diagnostic) | `time_source/state` | — |
| `sensor.edilkamin_heure_derniere_sync` | key `time_last_sync` | sensor timestamp (diagnostic) | `time/last_sync/state` | `none` → `unknown` |
| `sensor.edilkamin_pont_vu` | key `bridge_last_seen` | sensor timestamp (diagnostic) | `bridge/last_seen` | attributs uptime/heap/rssi/reset_reason/boot_count |
| `sensor.edilkamin_version_firmware` | key `firmware_version` | sensor (diagnostic) | — | **limite M0** : topic hors contrat gelé 18 ; reste `unknown` |
| `binary_sensor.edilkamin_pont_en_ligne` | key `bridge_online` | binary_sensor connectivity | `bridge/availability` + `bridge/last_seen` | attributs fraîcheur heartbeat |
| `binary_sensor.edilkamin_poele_joignable` | key `stove_reachable` | binary_sensor connectivity | `stove_reachable/state` | `ON`/`OFF` |
| `binary_sensor.edilkamin_chauffage_attendu` | key `heating_expected` | binary_sensor | `override/state` (`chauffage_attendu`) | `unknown` si périmé |
| `sensor.temperature_piece` (capteur choisi) | key `room_temperature` | sensor °C | capteur HA configuré en option | créé seulement si configuré |
| (nouveau) | key `heating_state` | sensor enum lisible | `planner/state`, `override/state`, `planner/last_result/state` | `unknown` si périmé (jamais mensonger) |
| (nouveau) | key `auto_ignite` | sensor enum `on`/`off` (diagnostic) | `authority/state` | verrouillé M0 (`off`, attribut `locked`) |
| (nouveau) | key `bridge_alert` | sensor (diagnostic) | `bridge/alert/state` | texte du pont |
| (nouveau) | key `uncertain` | binary_sensor | `planner/state`, `planner/last_result/state`, `command_result/state` | **jamais `unknown`** (booléen + attributs source) |
| (nouveau) | key `alarm_active` | binary_sensor problem | `planner/state`, `planner/last_result/state` | **jamais `unknown`** |
| (nouveau) | key `schedule_valid` | binary_sensor | `schedule/state` (`valid`) | — |
| (nouveau) | key `draft_divergent` | binary_sensor diagnostic | — | M0 : `false` documenté (`editor_not_in_m0`) |
| (nouveau) | key `maintenance` | binary_sensor diagnostic | — | M0 : `false` documenté (`maintenance_not_in_m0`) |
| (nouveau) | key `safe_active` | binary_sensor safety (diagnostic) | `planner/state`, `override/state` | `safe` / `failsafe:*` |
| (nouveau) | key `planner_suspended` | binary_sensor diagnostic | `planner/state` | `suspended:*` |
| (nouveau) | key `observation_mode` | switch verrouillé | — | toujours `on`, M0 lecture seule forcée, 0 publish |

## M1–M2 — entités et panneaux ajoutés

| Nouvelle entité | Type / catégorie | Source | Notes |
|---|---|---|---|
| key `alert_active` | binary_sensor PROBLEM | moteur d'alertes | au moins une alerte active |
| key `alert_p1_active` | binary_sensor SAFETY | moteur d'alertes | au moins une alerte P1 active |
| key `active_alerts` | sensor diagnostic | moteur d'alertes | nombre + attributs `alerts` (key, severity, acknowledged, messages) sans secret |
| panneau parent | panneau intégré non-admin | `frontend/edilkamin-parent-panel.js` | lecture seule, 0 jargon, actions désactivées |
| panneau admin | panneau intégré `require_admin=True` | `frontend/edilkamin-admin-panel.js` | Diagnostic / Planning / Sécurité lecture seule |

Dead-man **hors périmètre M1–M2** (décision utilisateur, réévaluation
ultérieure) : aucune entité, aucune URL, aucune requête réseau.

## Entités v2 volontairement absentes en M0

- `climate` (jamais exposé en v1, INV-1/INV-7).
- Boutons, `select`, `number`, `time` d'action (aucune écriture avant les gates).
- Scripts/automatisations v2 de publication planning, synchronisation autorité,
  sync heure, reset alarme, safe : aucune équivalence en M0.
- Alertes : livrées en M1–M2 (journal + notification persistante). Dead-man : hors périmètre M1–M2 (décision utilisateur).

## Multi-poêle

Chaque pont possède son propre préfixe `edilkamin/<bridge_id>/`, son device et
ses unique_ids namespacés `edilkamin_heat_<bridge_id>_<key>`. Les clés de
stockage, le journal, le coordinator et le gateway sont par entrée (aucun état
global partagé). Les noms d'entités générés par HA incluent le device ; les
automatisations doivent cibler les unique_ids (pas les entity_ids) pour rester
stables.

## M6 — décommissionnement, mapping complet et allowlist 26 legacy

Pour la phase M6 (documentaire, hors ligne, **aucune suppression automatique**),
le mapping exhaustif v2/legacy → `edilkamin_heat` (entités planner, entités
propres à l'intégration, 17 helpers / 18 entités, 15 scripts, 17 automatisations,
26 entités legacy 2026.11.7 sans équivalent, découverte firmware RC1f restante)
est maintenu dans **`docs/M6_ENTITY_MAPPING.md`**. Le runbook de
décommissionnement (prérequis 7–14 jours/backup vérifié/restauration testée/
confirmation explicite, backup/rollback, cutover par capacité, clear manuel des
26 topics discovery legacy un par un) est dans **`docs/M6_DECOMMISSION.md`**, avec
l'allowlist gelée `tools/m6_legacy_allowlist.json` et les outils strictement
hors ligne `tools/m6_audit.py` / `tools/m6_dry_run.py`.

Règles M6 rappelées : ne jamais toucher `*/state`, `schedule/status`,
`next_action/*`, LWT `bridge/availability`, `homeassistant/status`, `*/set` ni les
états actifs ; seuls les 26 topics `homeassistant/.../config` de l'allowlist sont
clearables, un par un, après backup vérifié et en phase M6 manuelle. La discovery
planner RC1f reste firmware-owned (décision Q11).
