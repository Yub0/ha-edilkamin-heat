# Fixtures golden — contrat MQTT `edilkamin/{bridge_id}/` (§9.2)

Toutes les fixtures sont **dérivées en lecture seule** du firmware du dépôt principal
— sans modifier le firmware, le package HA v2 ni le
firmware. Elles ne contiennent aucun secret, aucune donnée personnelle, aucune IP.

## Provenance

| Fichier | Source firmware (lecture seule) | Contenu |
|---|---|---|
| `golden_states.json` | `src/PlannerMqtt.h` (builders `buildScheduleState`, `buildScheduleStatus`, `buildAuthorityState`, `buildOverrideState`, `buildNextAction`, `buildPlannerDiag`, `buildCommandResult`, `buildUntilState`), `src/ScheduleModel.h` (JSON canonique + CRC32 `c32cac64`), `src/PosixTz.h` (`formatIsoUtc`, `formatIsoLocalOffset`), `src/main.cpp` (`publishHeartbeatIfDue`, `time_valid`/`time_source`/`time/last_sync`, `bridge/availability`, `stove_reachable`, `bridge/alert/state`), `tests/planner_mqtt_test.cpp` | 1+ payload valide par chacun des **18 suffixes d'état** du §9.2 |
| `invalid_payloads.json` | `src/PlannerMqtt.h` (`parseFlatObject`, `parseTimeSet`), `tests/planner_mqtt_test.cpp` (cas `""`, `not json`, `[]`, `{}` non-objet, type trompeur, `none`) | Payloads vides, espaces, JSON cassé, JSON non-objet, type trompeur, timestamp naïf/sans offset, suffixe inconnu |
| `boundaries.json` | `src/PlannerMqtt.h` constantes `ScheduleSetMaxBytes=1536`, `OverrideSetMaxBytes=256`, `AuthoritySetMaxBytes=96`, `TimeSetAdminMaxBytes=64` ; `tests/planner_mqtt_test.cpp` (`padTo`) | Bornes exactes `256/257`, `96/97`, `64/65`, `1536/1537` (padding par espaces comme dans le test firmware) + epoch décimal 16/17 |

## Format

- `golden_states.json` : `topics.<suffix>.kind` vaut `json` ou `token` ;
  `cases[].payload` est la chaîne brute publiée sur
  `edilkamin/322707E4/<suffix>`.
- `invalid_payloads.json` : `cases[]` (`suffix`, `payload`, `expected`, `reason`) et
  `timestamps[]` pour `parse_iso_offset`.
- `boundaries.json` : `cases[]` par suffixe de commande (`limit`, `at_limit`,
  `above_limit`, longueurs exactes) ; `extra` pour `time/set` en epoch décimal.

## Notes de format firmware

- `schedule/state` : enveloppe `version/valid/hash/accepted_at/schedule` ; le hash
  `c32cac64` correspond au planning par défaut de 203 octets
  (`zlib.crc32` identique au CRC32 réfléchi du firmware).
- `override/state` : `target_temp` en dixièmes formatés (`22.0`), `until` local sans
  offset (`2026-12-25T21:00:00`) ou `null` ; `override/until/state` est un token soit
  `none`, soit ISO local **avec offset** (`+01:00`/`+02:00`) produit par
  `formatIsoLocalOffset`.
- `next_action/state` : `at` ISO avec offset ou `"none"`, `temp` décimal dixièmes ou
  `null`.
- `time_valid/state`, `stove_reachable/state` : jetons `ON`/`OFF` ;
  `bridge/availability` : `ONLINE`/`OFFLINE` (LWT QoS1) ;
  `time_source/state` : `sntp|lan|ha|rtc|none` ;
  `time/last_sync/state` : ISO UTC `Z` ou `none` ;
  `bridge/alert/state` : message court (`ble_scan_failed`, ou vide à la levée —
  payload vide ignoré par `parse_message`).
- `command_result/state` : non retenu (QoS0), JSON `v,id,origin,field,status,reason,at`.

## Utilisation

Les tests chargent ces fichiers via `tests/fixture_loader.py` (chemin relatif au
dossier `tests/`), sans accès réseau. Pour régénérer un payload après évolution
firmware : relire `src/PlannerMqtt.h` et `tests/planner_mqtt_test.cpp` (lecture seule),
ne jamais modifier `src/`.
