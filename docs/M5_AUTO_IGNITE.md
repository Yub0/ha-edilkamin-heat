# M5 — `auto_ignite` derrière flags fortes, strictement hors ligne (0 publish)

Statut : phase **`M5-locked-offline`**, version `0.5.0`. Aucune activation
réelle, aucun publish MQTT réel, aucun réseau, aucun flash/NVS/suppression
(INV-11). En live :

- `gates = locked_gates()` (aucune option ne peut déclarer les gates levées) ;
- `observe = True`, flags actifs `False`, `auto_ignite = False` clampé faux ;
- publisher live `_m0_publish_disabled` qui lève ;
- **0 publish garanti**.

## 1. Triple barrière INV-3 / INV-3b

1. **UI** : le panneau admin affiche `auto_ignite` verrouillé avec une raison
   lisible, la capacité firmware annoncée, U1 résolu, l'état du kill-switch et
   le rappel « aucun allumage immédiat/rétroactif ; compteur firmware ≤ 1/jour
   (lecture seule) ». Aucun contrôle actif, aucun appel JS `auto_ignite:true`,
   `set_auto_ignite` n'est jamais câblé dans le JS (`allowlist` inchangée).
2. **Service admin `set_auto_ignite`** : contrôle serveur strict
   (`context.user_id` + `is_admin`), système/anonyme/non-admin ⇒ `Unauthorized`
   (0 publish), confirmation forte explicite `confirmed=true` (deux temps),
   routage unique par `CommandGateway`.
3. **Gateway** : refuse tout avant publish sauf si **toutes** les conditions M5
   sont réunies (section 2). Le firmware doit en plus refuser
   `auto_ignite:true` tant que `plannerU12Resolved=false`
   (`rejected:u1_unresolved`) ; ce token n'est jamais transformé en succès.

## 2. Conditions cumulatives d'exposition (tests hors ligne uniquement)

Une publication `authority/set` avec `auto_ignite:true` n'est possible que si :

- **gates M5 fortes** : gates M3 (`L0`, `P0 fermés`, `G-S1`, `G-S2`) +
  `g_s3a` + `g_s3` + `u1_resolved` (`GateStatus.auto_ignite_gates_ready()`),
  construites uniquement par le helper de test `m5_unlocked_gates()` ; en
  live `locked_gates()` retourne toujours `False` ;
- **annonce firmware explicite et provenance fraîche** :
  `planner/diag/state` (topic existant, aucun nouvel abonnement MQTT — contrat
  18 topics inchangé) doit porter un booléen strict `true` pour
  `auto_ignite_capability` (alias tolérés : `auto_ignite_capable`,
  `auto_ignite_supported`, `capabilities.auto_ignite`,
  `capabilities.auto_ignite_allowed`) **et** pour U1 (`u1_resolved`, alias
  `planner_u12_resolved`, `u12_resolved`, `u1_12_resolved`, `u1.resolved`).
  En plus du heartbeat, le diagnostic doit prouver sa fraîcheur/provenance :
  timestamp ISO à offset (`diag_at`/`at`/`updated_at`/`timestamp`) âgé de
  ≤120 s et marqueur firmware `schedRC` (`firmware_version`/`fw_version` ou
  version configurée) ; absent/malformé/périmé/ancien ⇒ verrouillé
  (`firmware_diag_unverified`, `firmware_capability_missing`, `u1_unresolved`) ;
- **flag dédié** `auto_ignite=True` (accepté par `validate_flags` seulement
  avec gates M5 prêtes en test ; `from_options` le clampe faux sinon) ;
  `auto_ignite_kill_switch` doit être faux ;
- **`observe=False`** ;
- **rôle serveur admin** (`context.user_id` + `is_admin`) ;
- **autorité retenue `esp`** (shadow/ha/non-esp refusés) ;
- **confirmation forte** `confirmed=True` strict (2 temps UI/service) ;
- **pont en ligne et frais** (`bridge_online=true`, `fresh=true`,
  `stove_reachable=true`) ;
- **pas d'écriture en vol** (`command_in_flight is False` explicite,
  `planner/state` hors `applying:*`) ;
- **états sûrs uniquement** : pas de `safe`, alarme, incertain, suspendu,
  failsafe, maintenance ; heure valide `time_valid=ON`, planning valide
  `schedule_valid=True` ; pas de verrou incertain (`uncertain_locked`) ;
- **kill-switch inactif**.

Succès : **1 seul publish** `edilkamin/<bridge>/authority/set`, payload
canonique `{"v":1,"id":"ord-...","mode":"esp","auto_ignite":true}` ≤ 96 octets,
`qos=0`, `retain=False`, aucun retry. Confirmation corrélée par
`command_result/state` (`id` + statut + `at` frais) ou `authority/state`
(`mode=esp` + `auto_ignite=true` + `at` frais ≥ envoi − 5 s).

## 3. Refus typés (0 publish sauf rejet/timeout après publish)

| Token | Signification |
|---|---|
| `role_forbidden` | rôle non admin / système / anonyme |
| `auto_ignite_locked` | défaut/live/M3/M4 : gates M5 non levées (0 publish) |
| `capability_locked_until_m5` | gates partielles (G-S3a/G-S3) non complètes |
| `u1_unresolved` | gate U1 ou annonce firmware U1 non vraie |
| `firmware_capability_missing` | capacité `auto_ignite` non annoncée |
| `capability_disabled:auto_ignite` | flag dédié `auto_ignite` faux |
| `auto_ignite_kill_switch_active` | kill-switch local engagé |
| `confirm_required` | `confirmed` absent ou non strict `true` |
| `observe_read_only`, `shadow_read_only`, `authority_ha`, `authority_not_esp` | mode/état/ autorité |
| `command_in_flight`, `command_uncertain_locked` | concurrence ou verrou incertain |
| `bridge_offline`, `stale_state`, `stove_unreachable` | pont/état non sûr |
| `safe_active`, `alarm_active`, `uncertain`, `suspended`, `maintenance_active` | état non sûr |
| `time_invalid`, `schedule_invalid` | horloge/planning non valides |
| `rejected:u1_unresolved` | refus firmware (publié 1 fois, jamais succès, 0 retry, pas de verrou incertain ajouté) |
| `uncertain_timeout` | timeout de confirmation ⇒ `uncertain_locked=True`, 0 retry |
| `invalid_params` | booléen strict `auto_ignite`/`enabled`/`value` attendu (alias contradictoires refusés) |

Messages FR/EN : `auto_ignite_refusal_message(token, language)` dans `auto_ignite.py`.
`rejected:u1_unresolved` est mappé explicitement en « Refusé par le poêle :
U1 non résolu (rejected:u1_unresolved). Aucun nouvel essai. » / « Rejected by
the stove: U1 unresolved (rejected:u1_unresolved). No retry. » et n'est jamais
un succès.

## 4. `set_auto_ignite(false)` et kill-switch

- **`set_auto_ignite(false)`** hors kill-switch : **refus explicite**
  `noop_local_firmware_unchanged` (journal `auto_ignite_locked_noop`, 0
  publish, firmware inchangé ; jamais un succès no-op ambigu). En live c'est
  toujours le cas.
- **Kill-switch local admin explicite** : flag `auto_ignite_kill_switch`
  (défaut `false`), modifiable uniquement par le service admin local strict
  `set_capability_flags` (`context.user_id` + `is_admin`, options locales de
  l'entrée, journal `auto_ignite_kill_switch_engaged`/`_released`, 0 publish).
  - engagé ⇒ bloque toute demande future `true` avec
    `auto_ignite_kill_switch_active` et garde le flag effectif local faux ;
    le firmware actuel (`authority/state.auto_ignite`) est exposé séparément :
    jamais « forcé faux » sans preuve fraîche `authority/state.auto_ignite ===
    false` (`kill_switch_state = active_firmware_confirmed_false` seulement
    dans ce cas, sinon `active_firmware_unconfirmed`) ;
  - en live/défaut, sous gates non levées : 0 publish garanti et
    `set_auto_ignite(false)` renvoie le refus explicite
    `noop_local_firmware_unchanged` (firmware encore à confirmer) ;
  - **sous gates M5 de test uniquement**, `set_auto_ignite(false)` avec
    `confirmed=true` peut publier **une seule fois** `authority/set` avec
    `auto_ignite:false` (confirmation requise, corrélée, timeout incertain
    verrouillé, aucun retry) ; journalisé (`auto_ignite_kill_switch_deactivated`
    ou événement gateway) ;
  - le kill-switch est persisté dans les options de l'entrée et exposé en
    lecture dans capteur/diagnostics/panneau admin.

## 5. Aucun allumage rétroactif

L'intégration ne déclenche jamais d'ordre d'allumage, ne planifie rien, ne
force pas l'arête `jour.start`, n'ajoute aucune automatisation interne et ne
publie qu'un `authority/set` (jamais `override/set` d'allumage) lors de
l'activation test. L'activation n'entraîne **aucun allumage immédiat ni
rétroactif** ; le compteur firmware reste la seule source du nombre
d'allumages/jour, plafonné à **1/jour**, affiché en lecture seule
(`sensor.planner_ignition_count_today`, attributs `max_per_day=1`, `read_only`,
`retroactive_ignition=false`, `immediate_ignition_on_enable=false`).

## 6. Observabilité (lecture seule)

- Capteur `auto_ignite` : état natif = **effectif autorisé** seulement
  (`on` uniquement si gates+flag+capability/U1 fraîches+observe=false+kill
  inactif+snapshot frais) ; attributs séparés `current_firmware_auto_ignite`
  (brut, avec `current_firmware_auto_ignite_fresh`/`_stale`),
  `firmware_auto_ignite_confirmed_false`, `kill_switch_state`,
  `kill_switch_active`, `effective_auto_ignite`, `diag_fresh`/`diag_provenance`/
  `diag_age_s`, `firmware_capability`, `u1_resolved`, `locked`, `lock_reason`,
  `m0_forced_off` conditionné (live verrouillé sans preuve contraire et kill
  inactif), compteur du jour, plafond 1, `no_retry`, `read_only`.
- Diagnostics : section `auto_ignite` (verrou/raison, gates, flag,
  kill-switch exact, capability/U1 + provenance fraîche, firmware actuel vs
  effectif, dernier refus, compteur/plafond, aucun allumage immédiat/rétroactif,
  no_retry, read_only) + `locked_capabilities.auto_ignite` conservé (live :
  `auto_ignite_locked`). Repair informatif admin `auto_ignite_u1_unresolved`
  créé sans bruit lorsqu'une demande a été refusée pour U1 non résolu / rejet
  firmware, supprimé après succès ou résolution.
- Journal borné 200 / `recent_commands` borné 50 ; jamais de payload brut.

## 7. Limites / non-périmètre

- Aucune activation réelle, aucun déverrouillage live, aucune levée de gates,
  aucun publish réseau : les tests utilisent un `SpyPublisher` mémoire et le
  helper `m5_unlocked_gates()`.
- Les champs optionnels de capacité/U1 sont attendus sur `planner/diag/state`
  (ou tolérés dans le snapshot de test) ; si le firmware ne les annonce pas,
  l'intégration reste verrouillée par construction.
- `rejected:u1_unresolved` suppose le correctif firmware P0 n°4 côté firmware
  (autre sous-agent) ; l'intégration ne compense jamais un refus firmware.
- M6 (décommission v2/legacy) est préparé **hors ligne uniquement**
  (`docs/M6_DECOMMISSION.md`, `docs/M6_ENTITY_MAPPING.md`, `tools/m6_*`,
  `tests/test_m6_scripts.py`) ; aucune action destructive (INV-11).
