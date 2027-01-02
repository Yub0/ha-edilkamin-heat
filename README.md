# Edilkamin Heat — intégration Home Assistant (M5 hors ligne, verrouillé)

Intégration custom Home Assistant `edilkamin_heat` pour superviser un poêle à
pellets Edilkamin équipé d'un pont ESP32 publiant le contrat MQTT
`edilkamin/<bridge_id>/...` (firmware planner RC1f).

> **Statut M5 — `auto_ignite` codé derrière gates/flags fortes et kill-switch,
> verrouillé hors ligne (phase `M5-locked-offline`, 0 publish garanti).**
> - **Aucune publication MQTT en live** : gates `locked_gates()` non
>   configurables par options, `observe=True`, `auto_ignite=False` et
>   `admin_planning=False` clampés (sauf gates M4/M5 simulées en tests),
>   publisher live `_m0_publish_disabled` qui lève ; 0 publish garanti.
> - **M5 `auto_ignite` derrière gates fortes (G-S3a + G-S3 + U1 + capacité
>   firmware annoncée avec provenance fraîche)** : flag dédié, observe=false,
>   admin serveur, confirmation forte 2 temps, autorité esp, pont frais, aucun
>   vol/safe/alarme/incertain/suspendu/failsafe, kill-switch local admin
>   (bloque les demandes futures ; firmware actuel affiché séparément et
>   jamais « forcé faux » sans preuve fraîche). En test seulement : 1 publish
>   max `authority/set` `auto_ignite:true` qos=0 retain=False.
>   `rejected:u1_unresolved` jamais succès, aucun retry, aucun allumage
>   rétroactif/immédiat, compteur firmware ≤ 1/jour (lecture seule).
>   Détails : [docs/M5_AUTO_IGNITE.md](docs/M5_AUTO_IGNITE.md).
> - **Préparation M6 strictement hors ligne** (aucune action destructive) :
>   runbook [docs/M6_DECOMMISSION.md](docs/M6_DECOMMISSION.md), mapping
>   [docs/M6_ENTITY_MAPPING.md](docs/M6_ENTITY_MAPPING.md), allowlist 26 topics
>   `tools/m6_legacy_allowlist.json`, outils `tools/m6_audit.py`/`m6_dry_run.py`
>   (plan manuel uniquement, rapport `--report`/`--force` contrôlé).
> - **Éditeur de planning M4 codé et testé hors ligne** : modèle pur miroir
>   firmware (`schedule.py`), brouillon local par pont persisté (`Store`
>   `edilkamin_heat.<bridge>.schedule_draft`), adoption du poêle, publication
>   unique confirmée via `CommandGateway` (`schedule/set` canonique, `qos=0`,
>   `retain=False`, confirmation fraîche 45 s, zéro retry/rejeu), onglet
>   Planning admin UI kit HA. Tout reste **verrouillé par défaut** : édition
>   locale et adoption possibles en observe/shadow (0 publish), bouton
>   « Publier » désactivé tant que `admin_planning_enabled !== true`.
> - **Aucun second écrivain / cohabitation v2** : procédure E08-S2 de cutover et
>   rollback documentée dans [docs/M4_CUTOVER.md](docs/M4_CUTOVER.md) (couper
>   `chauffage_planning_publication` et `chauffage_planning_comparer` v2,
>   vérifier `input_boolean.planning_esp_actif`, A/B payload/CRC dry-run,
>   audit broker 1 publish, ESP reste autonome).
> - **Actions M3 codées et testées hors ligne** (`CommandGateway`,
>   `command_services.py`, builders canoniques, confirmations 2 temps,
>   autorité/admin stricts) mais refusées par défaut tant que les gates M3
>   (`L0`, `P0 fermés`, `G-S1`, `G-S2`) ne sont pas levées.
>
> **Statut UI (v0.6.1) — portage UX/UI v5** : maquette produit v5 portée dans
> les panneaux Home Assistant — parent `Mix` (thermostat à cadran + programme
> publié en lecture) et `Thermostat`, admin `Diagnostic` / `Planning` /
> `Sécurité` (édition du planning et publication côté admin `require_admin`,
> allowlist M4 admin inchangée). Le panneau admin reprend l'en-tête compact
> (`Observation · aucune commande` ou
> `Actif · 1 envoi par action confirmée`), la bannière de connectivité
> partagée (`Hors-ligne` / `Poêle injoignable` / `Périmé`), l'éditeur de
> planning v5 sur données réelles (`Chauffe maintenant` vs `Programme`, barre
> 24 h CSS/HTML, steppers `−`/`+`, validation live, machine de publication
> réelle envoi → attente → confirmé/refusé/délai dépassé, brouillon conservé)
> et la sécurité regroupée (`Urgence`, `Horloge et maintenance`,
> `Allumage automatique` toujours verrouillé sans contrôle actif). Les états
> chargement/hors-ligne/périmé/affichage seul, le Grand confort et la mise en
> page tablette sont documentés dans `docs/UI_KIT.md`, avec les limites
> honnêtes (`ha-*` non API publique, validation visuelle HA 2026.12.3
> requise). Les invariants de sécurité serveur restent inchangés :
> 0 publish live, gates verrouillées, `observe=True`, `auto_ignite=False`,
> confirmations 2 temps, rôles, `require_admin=True`, redaction, allowlist
> de services et 9 services admin inchangés. Cette version 0.6.1 prolonge la
> refonte UI v0.5.2 (panneaux parent/admin hiérarchisés) sans relâcher les
> invariants de sécurité.

## M5 — `auto_ignite` gaté hors ligne + kill-switch (0 publish)

- **Verrouillage live inchangé** : `gates=locked_gates()`, `observe=True`,
  `auto_ignite=False`, publisher `_m0_publish_disabled` qui lève. 0 publish
  garanti.
- **Gates M5 fortes** : `GateStatus.auto_ignite_gates_ready()` exige M3 +
  `g_s3a` + `g_s3` + `u1_resolved` ; helper de test uniquement
  `m5_unlocked_gates()`. La capacité firmware doit en plus être explicitement
  annoncée par un champ optionnel tolérant de `planner/diag/state`
  (`auto_ignite_capability`, `u1_resolved`) ; absent ⇒ verrouillé
  (`firmware_capability_missing` / `u1_unresolved`). Aucun nouvel abonnement
  MQTT, contrat 18 topics inchangé.
- **Flag/kill-switch** : `auto_ignite` accepté seulement avec gates M5 prêtes
  en test ; `auto_ignite_kill_switch` local admin (via `set_capability_flags`,
  0 publish live, journalisé) bloque les demandes futures `true`
  (`auto_ignite_kill_switch_active`) et garde le flag effectif local faux ;
  le firmware actuel (`authority/state.auto_ignite`) est affiché séparément et
  n'est jamais qualifié de « forcé faux » sans preuve fraîche. Sous gates M5
  test uniquement, `set_auto_ignite(false)` confirmé peut publier une fois
  `authority/set auto_ignite:false` pour désactivation réelle. Hors
  kill-switch, `set_auto_ignite(false)` renvoie un refus explicite
  `noop_local_firmware_unchanged` (firmware inchangé, 0 publish).
- **Service/gateway** : `set_auto_ignite` admin strict, confirmation forte
  2 temps, refus typés 0 publish (`auto_ignite_locked`,
  `capability_locked_until_m5`, `firmware_diag_unverified`,
  `firmware_capability_missing`, `u1_unresolved`, `confirm_required`,
  `role_forbidden`, etc.), 1 publish max test-only `authority/set`
  `auto_ignite:true` ≤96 o qos=0 retain=False ;
  `rejected:u1_unresolved` mappé FR/EN jamais succès ; timeout incertain
  verrouillé sans retry ; aucun allumage rétroactif/immédiat ; compteur
  firmware ≤ 1/jour en lecture seule.
- **UI/observabilité** : panneau admin verrouillé avec raison lisible,
  capacité/U1/kill-switch/plafond affichés (brut firmware vs effectif, preuve
  fraîche, bannière dynamique « capacité active — 1 seule publication par
  action confirmée, aucun retry »), aucun appel JS `set_auto_ignite` ni
  `auto_ignite:true` ; capteur `auto_ignite` et diagnostics enrichis
  (verrou, raison, capability/U1 fraîches, kill-switch exact, compteur) ;
  parent état-aware (Arrêter seul en incertain/alarme/safe, valeurs et actions
  non-stop bloquées si périmé/hors-ligne, contact parent affiché si configuré,
  extensions contrat désactivées). Docs dédiées :
  [docs/M5_AUTO_IGNITE.md](docs/M5_AUTO_IGNITE.md).

## M6 — préparation décommissionnement (strictement hors ligne)

- Runbook complet : [docs/M6_DECOMMISSION.md](docs/M6_DECOMMISSION.md)
  (prérequis 7–14 jours, backup vérifié/restauration testée, confirmation
  explicite, gates/rollback, procédure manuelle 26 topics legacy, rollback).
- Mapping entités v2/legacy/RC1f : [docs/M6_ENTITY_MAPPING.md](docs/M6_ENTITY_MAPPING.md).
- Allowlist 26 topics discovery legacy : `tools/m6_legacy_allowlist.json`.
- Outils stdlib offline : `tools/m6_audit.py` (audit exports locaux, rapport
  `--report` JSON uniquement, écrasement refusé sans `--force`, chemins
  protégés/symlinks/traversées refusés), `tools/m6_dry_run.py` (plan
  manuel uniquement : `manual_required=true`, `executes_now=false`).
- Tests : `tests/test_m6_scripts.py` + pentests offline. **Aucune action
  destructive, aucun clear/suppression/flash en v0.5.0** (INV-11).

## M4 — éditeur de planning admin, hors ligne (0 publish)

- **Modèle pur (`schedule.py`, sans Home Assistant)** : `ScheduleSlot` /
  `Schedule` gelés, `parse_time`/`format_time` stricts, bornes DST 02:00–02:59
  refusées, `jour.start` 04:00–12:00, `parse_schedule` miroir strict
  `ScheduleModel::parse + validate` (tokens exacts : `invalid_json`,
  `duplicate_key`, `unknown_field`, `missing_field`, `invalid_type`,
  `unsupported_version`, `slot_count`, `slot_id`, `time_format`, `zero_length`,
  `overlap`, `boundary_dst_gap`, `unsafe_ignition_time`, `temperature_range`,
  `outside_mode`, `payload_too_large`, `schedule_too_large`), règles produit de
  publication 17–23 °C par pas de 1 °C (`temperature_range`/`temperature_step`)
  et `outside: eco` uniquement. JSON canonique compact à ordre fixe
  (`version,slots[jour,nuit],fallback,outside`), **203 octets et CRC32
  `c32cac64`** pour le planning par défaut ; `from_mapping`,
  `extract_schedule_state` (hash recalculé vérifié), `diff_schedules`,
  `preview_24h` (24 h couvertes, trous/fallback), `summarize`,
  `export_draft_state`/`restore_draft_state` stricts (`v=1`, brouillon
  publiable, hash cohérent, `applied is False`), `draft_diverges`,
  `schedule_publish_outcome` (preuve fraîche `at` ≥ sent-5 s + hash status +
  hash état + canonique état ; `rejected:*` jamais succès) et messages de refus
  FR/EN fidèles au script v2 `planning_publier.json`.
- **Gates/flags M4** : `GateStatus.m4_planning_ready()` exige les gates M3
  (`L0`, `P0 fermés`, `G-S1`, `G-S2`) **et** `m4_planning_validated` ;
  `m4_unlocked_gates()` est réservé aux tests ; live = `locked_gates()`.
  `validate_flags({"admin_planning": True})` refuse
  `capability_locked_until_m3:admin_planning` sans M3,
  `capability_locked_until_m4:admin_planning` avec M3 seules, accepte
  uniquement avec gates M4 ; `from_options` reflète `admin_planning` strict
  seulement avec gates M4, sinon `False` ; `deadman`/`auto_ignite` toujours
  refusés ; live `observe=True`.
- **Gateway (`publish_schedule`)** : unique chemin d'écriture. Refus typés avant
  tout publish (rôle serveur admin, `confirmed` explicite, observe, gates M3/
  M4, flag `admin_planning`, params `schedule` uniquement, planning invalide
  `invalid_schedule:<token>`, autorité shadow/ha/non-esp, vol/`planner_busy`
  `applying:*`, maintenance/safe/alarme/incertain/suspendu/failsafe, pont hors
  ligne/état périmé/poêle injoignable, verrou incertain). Accepté : **1 seul
  publish** `edilkamin/<bridge>/schedule/set`, payload canonique ≤1536 o,
  `qos=0`, `retain=False`, attente bornée **45 s** corrélée
  `schedule/status` frais `validated|validated:unchanged` + hash +
  `schedule/state` valide correspondant. `rejected:*` mappé FR/EN jamais
  succès, sans verrou ajouté ; timeout ⇒ `uncertain_timeout`, verrou incertain
  sans retry/rejeu. Journal borné 200 / `recent_commands` borné 50 sans payload
  brut (hash et `payload_bytes` bornés seulement).
- **Services M4** : `publish_schedule` (admin strict, `confirmed=true`,
  `schedule`/`draft` optionnel sinon brouillon courant, absent ⇒
  `command_refused:no_schedule_draft`, succès ⇒ brouillon aligné + événement
  `schedule_published`, échec ⇒ `command_refused:<reason>` + événement
  `schedule_rejected`/`schedule_uncertain`/`command_refused`, 0 retry) ;
  `schedule_save_draft` (admin local 0 publish, observe/shadow OK, validation
  stricte, `command_refused:invalid_schedule:<token>`, événement
  `schedule_draft_saved`) ; `adopt_schedule` (admin local 0 publish,
  observe/shadow OK, lit `schedule/state` ESP, refuse
  `command_refused:schedule_state_invalid`, événement `schedule_adopted`) ;
  multi-pont explicite (`config_entry_id` requis dès 2 ponts).
- **Brouillon par pont** : `Store` HA `edilkamin_heat.<bridge>.schedule_draft`
  (v1), chargé au setup, sauvegardé sur édition/adoption/succès publication,
  flush à l'unload, invalide ignoré + journal (fail-closed), **jamais appliqué
  automatiquement ni publié**, aucun rejeu au boot/reconnexion. Divergence
  brouillon/ESP exposée (entité `binary_sensor.draft_divergent`, attributs
  `schedule`/`draft`/`draft_hash`/`draft_divergent` sur `schedule_hash`,
  snapshot/diagnostics) sans compensation. Aucune plateforme d'écriture
  ajoutée.
- **Panneau admin onglet Planning (UI kit HA)** : config 5 clés strict
  `admin_planning_enabled`, activée runtime seulement gates M4 + flag +
  `observe=false` (jamais en live). Formulaires `ha-form` + `ha-selector`
  (heure `time`, température 17–23 °C pas 1 °C), aperçu 24 h, diff
  ESP→brouillon, validation live (DST 02:00–02:59, chevauchement, trou
  autorisé, `jour.start` 04:00–12:00, outside eco), bannière « Modifications
  non appliquées », boutons « Enregistrer le brouillon », « Adopter le poêle »
  et « Publier » (désactivé + explication si `admin_planning_enabled !== true`),
  confirmations 2 temps `ha-dialog` avec conséquence explicite (« une seule
  publication ; en cas de refus/timeout, le poêle garde l'ancien programme ;
  aucun renvoi automatique »), messages succès/refus mappés FR/EN. Allowlist
  JS admin étendue uniquement (`publish_schedule`, `schedule_save_draft`,
  `adopt_schedule`) via `hass.callService("edilkamin_heat", ...)` dans
  `_invokeService`, jamais `callWS`/`fetch`/URL/import/autre domaine/`role`/
  `auto_ignite:true`/`set_auto_ignite`.
- **Diagnostics M4** : section `schedule` (ESP valid/hash/accepted_at, statut
  borné, brouillon hash/source/applied/diverges/persisted, verrou M4
  `m4_planning_validated`/`m4_ready`/`admin_planning`/`lock_reason`/
  `publish_timeout_s`), `locked_capabilities` M3 conservé + raisons M4,
  caviardage et borne 32768 conservés, aucun payload brut.
- **Cutover / rollback M4 (E08-S2)** : voir la checklist complète dans
  [docs/M4_CUTOVER.md](docs/M4_CUTOVER.md) — backups ciblés (config HA,
  snapshot topics retenus, `schedule.json`/NVS), couper
  `chauffage_planning_publication` et `chauffage_planning_comparer` v2,
  vérifier `input_boolean.planning_esp_actif` / autorité `esp` /
  `auto_ignite=false`, A/B payload/CRC dry-run (203 octets `c32cac64`), canary
  admin, audit broker (1 publish), rollback par désactivation de l'entrée
  (l'ESP reste autonome), aucune publication automatique au boot. Aucune
  action live exécutée dans cette phase.
- **Limites M4** : 2 créneaux + fallback uniquement (pas de grille hebdo, pas
  de multi-zone), firmware juge final des refus, validation visuelle HA
  2026.12.3 et tests HA en CI requis, aucune activation réelle hors ligne.

## M3 — actions derrière flags, hors ligne (0 publish)

> Détail M3 ci-dessous (conservé pour l'historique) : actions parent/admin
> codées derrière flags/gates, verrouillées hors ligne (0 publish garanti).
> - **Aucune publication MQTT en live** : gates `locked_gates()` non
>   configurables par options, `observe=True`, capacités M3 clampées `False`,
>   publisher live `_m0_publish_disabled` qui lève ; 0 publish garanti.
> - **Actions M3 codées et testées hors ligne** (`CommandGateway`,
>   `command_services.py`, builders canoniques, confirmations 2 temps,
>   autorité/admin stricts) mais refusées par défaut tant que les gates M3
>   (`L0`, `P0 fermés`, `G-S1`, `G-S2`) ne sont pas levées.
> - **Extensions contrat firmware** (`manual`, activation/désactivation
>   programme, `reset_alarm`) modélisées mais refusées avant publish
>   (`*_contract_unavailable`), jamais actives en live.
> - **Aucune plateforme d'écriture** (`climate`/`button`/`number`/`time`/
>   `select` absentes) : actions via services `edilkamin_heat.*` et panneaux
>   gatés (`parent_actions_enabled`/`admin_actions_enabled` faux par défaut).
> - **Aucune écriture poêle** (ni BLE, ni MQTT de commande), aucun réseau
>   direct, aucun second écrivain.
> - **Contenu communautaire non audité par Home Assistant** : le Marketplace
>   distribue du contenu communautaire « non testé, non audité, non supporté »
>   par le projet Home Assistant. Utilisez-le sous votre responsabilité.
> - **Gates de sécurité non levés** (`L0`, `P0 fermés`, `G-S1`, `G-S2`,
>   `G-S3a`, `G-S3`) et firmware `2026.12.26-schedRC1f` en validation
>   matérielle `pending`. L'intégration ne compense aucun défaut firmware et
>   n'active aucune écriture avant les gates.

## M3 — actions derrière flags, hors ligne (0 publish)

- **Gates pures (`gates.py`)** : `GateStatus` figé, `locked_gates()` en live,
  `m3_unlocked_gates()` réservé aux tests, `auto_ignite_gates_ready()` toujours
  faux.
- **Flags (`flags.py`)** : `validate_flags(mapping, gates=None)` et
  `from_options(mapping, gates=None)` rétrocompatibles ; gates verrouillées ⇒
  `observe_locked`, `capability_locked_until_m3:<key>`, `deadman` différé,
  `auto_ignite=true` toujours refusé ; gates M3 simulées ⇒ actions parent et
  safe/reset admin acceptées, planning toujours verrouillé M4.
- **Builders et confirmations (`commands.py`)** : IDs uniques
  `ord-YYYYMMDDTHHMMSS-NNN`, consigne 17–23 °C (170–230 dixièmes), JSON
  canoniques bornés (`override/set` 256 o, `authority/set` 96 o, `time/set`
  64 o), `confirm` lié à l'`id` jamais déduit par défaut, `auto_ignite:false`
  forcé, évaluation de confirmation fraîche et corrélée (rejets jamais
  transformés en succès), mode manuel pur.
- **Gateway (`gateway.py`)** : `async_send` M0 inchangé ; `async_execute`
  machine d'états unique (rôles, flags/gates, autorité, params, contrats
  d'extension, vol/concurrence, confirmation 2 temps, safe/alarme/incertain/
  suspendu/failsafe/heure/planning, barrière `stop`), 1 publish maximum
  (`qos=0, retain=False`), timeout `uncertain_timeout` verrouillé sans retry,
  journal borné 200 et commandes récentes bornées 50.
- **Services (`command_services.py`)** : 11 services parent + 8 services admin,
  autorisation serveur stricte (`context.user_id` + `is_admin`, jamais le rôle
  fourni), ciblage multi-pont explicite (`config_entry_id` requis dès 2 ponts),
  `reset_alarm` cause + confirmation, `set_authority` gaté esp/shadow,
  `sync_time` borné, `set_auto_ignite` toujours refusé, `publish_schedule`
  verrouillé M4, `reload_diagnostics`/`set_maintenance` locaux sans publish.
- **Panneaux et i18n** : panneau parent une colonne (gros boutons, mode manuel
  17–23 °C, confirmations 2 temps, zéro jargon, texte ≥ 20 px, cibles
  ≥ 56 px) et panneau admin (onglet Sécurité gaté, `auto_ignite` affiché
  verrouillé, planning M4 verrouillé, confirmations 2 temps, allowlist JS
  stricte) ; chaînes FR/EN paritaires dans `ui_strings.py` et `translations/`.
  Les deux panneaux (rétrofit M1–M2 inclus) utilisent le **UI kit Home
  Assistant** (`ha-card`, `ha-icon`, `ha-button`, `ha-alert`, `ha-dialog`,
  `ha-form`, `ha-selector`, tokens `--ha-*`) et les **cartes Lovelace
  built-in** chargées via `window.loadCardHelpers()` (`gauge`,
  `history-graph`, `sensor` sparkline), sans composant/CSS custom réinventé,
  sans emoji, sans couleur hexadécimale en dur, sans plugin externe/HACS/CDN
  et sans réseau ; fallback `ha-alert` traduit si helpers/entités
  indisponibles. Voir [docs/UI_KIT.md](docs/UI_KIT.md) pour les composants,
  tokens et limites honnêtes (panneau custom `panel_custom` ≠ dashboard
  Lovelace ; `ha-*` non API promise ; validation visuelle HA 2026.12.3
  requise ; tests locaux statiques).
- **Diagnostics** : gates/verrous, capacités, `recent_commands`,
  `uncertain_locked`, `in_flight`, `safe_active`, maintenance, compteurs,
  caviardage et bornage conservés.
- **Tests hors ligne** : `tests/test_m3_*.py` couvrent gates/flags, commands,
  gateway (spy mémoire uniquement, 0 appel réseau), mode manuel, static
  invariants et (si Home Assistant disponible) services/panneaux.

## M1–M2 — ajouts (observation enrichie, 0 publish)

- **Moteur d'alertes pur (`alerts.py`)** : 11 règles P1/P2 alignées sur HA v2
  (alarme, pont hors ligne, incertain, chauffage attendu/poêle éteint, cible
  jour, pièce froide si sonde configurée, programme invalide ; redémarrage
  anormal dédupliqué par `boot_count`, heure invalide, suspension, planning
  refusé/non confirmé/divergent). Activation par la capacité d'observation
  `alerts` (case à cocher dans Options, défaut sûr désactivé ; journal +
  notification persistante uniquement). Tri-état : `unknown`/`unavailable`/
  périmé ne résout jamais une alerte ; résolution sur état sain frais explicite.
  Délais anti-rebond, anti-doublon, cooldown 30–60 min, acquittement admin sans
  effacement de la cause, matrice shadow/maintenance par règle (les P1 sécurité
  ne sont jamais coupés ; les règles dépendant de l'écriture réelle sont
  inactives en shadow), réémission ≤ 2 min au redémarrage via persistance
  d'état + preuve d'âge par règle, journal borné.
- **Notifications & acquittement** : `persistent_notification` admin avec
  `notification_id` stable par pont+clé et lien panneau admin ; suppression
  uniquement à résolution saine. En `observe` : **journal + notification
  persistante uniquement, 0 push notify** (le chemin notify est préparé mais
  inatteignable). Service admin local `edilkamin_heat.acknowledge_alert`
  (contrôle serveur `context.user_id`+`is_admin`, refus système/non-admin/clé
  inconnue ; cible explicite obligatoire s'il y a plusieurs ponts ; 0 publish).
- **Entités** : `binary_sensor` `alert_active` (PROBLEM) et `alert_p1_active`
  (sécurité) ; `sensor` diagnostic `active_alerts` (attributs sans secret).
  Toutes les entités M0 restent présentes (aucune régression).
- **Repairs (`repairs.py`)** : issues idempotentes firmware < minimum, contrat
  incompatible, horloge invalide persistante, erreur de setup, conflit
  discovery (information) ; création/suppression automatiques.
- **Panneaux intégrés lecture seule** : panneau parent non-admin en une
  colonne (texte ≥ 20 px, cibles ≥ 56 px, contraste AA, pas de couleur seule,
  thème clair/sombre via variables HA, zéro jargon, actions visibles mais
  désactivées « Indisponible — utilisez la télécommande », télécommande
  rappelée) et panneau admin `require_admin=True` (onglets Diagnostic /
  Planning / Sécurité, `auto_ignite` verrouillé avec raison, lien de
  téléchargement diagnostics, 0 appel de service d'écriture). Aucun plugin
  externe (Mushroom/card-mod non requis). Chaînes FR/EN paritaires dans
  `ui_strings.py` (copie fidèle embarquée dans les JS, garde anti-jargon
  `parent_text_violations()`).
- **Flags M3/M4 préparés et verrouillés** : seule `alerts` est une capacité
  d'observation acceptée ; `parent_actions`, `admin_planning`,
  `safe_reset_admin` refusés `capability_locked_until_m3:<key>` ;
  `auto_ignite=true` refusé `auto_ignite_locked` ; `observe=false` refusé
  `observe_locked`. `observe=True`/`auto_ignite=False` forcés.
- **Dead-man hors périmètre M1–M2 (décision utilisateur, réévaluation
  ultérieure)** : aucun module, aucune option d'URL, aucune entité, aucune
  requête réseau. Le flag `deadman` reste présent à `False` par défaut, forcé
  `False` dans `from_options`, et refusé s'il est mis à `True`
  (`capability_deferred_deadman`). La supervision de vie reste externe à Home
  Assistant.

## Prérequis

- Home Assistant **≥ 2026.12.3**, Python **≥ 3.14.2**.
- Intégration native **MQTT** configurée et connectée au broker local (le flux
  de configuration s'arrête avec `mqtt_required` si MQTT est absent).
- Pont ESP32 avec firmware **RC1f** (`2026.12.26-schedRC1f`) exposant le contrat
  MQTT planner (18 topics d'état retenus + 4 topics de commande déclarés).
- Autorité retenue du pont : **`shadow`** (l'intégration affiche l'autorité reçue
  et ne la modifie jamais).
- Aucun accès cloud, aucune télémétrie, aucune dépendance hors Home Assistant et
  bibliothèque standard.

## Installation (dépôt custom Marketplace)

1. Publiez ce dossier comme dépôt GitHub public (contenant `custom_components/edilkamin_heat/`,
   `hacs.json`, `README.md`, `LICENSE`, `brand/icon.png`).
2. Dans Home Assistant : **Paramètres > Marketplace > Ajouter depuis un lien**
   (« Add from link ») puis ajoutez le dépôt (connexion GitHub requise).
3. Installez l'intégration : le flux de configuration s'ouvre immédiatement.
4. Renseignez l'identifiant du pont (défaut `322707E4`), le nom et la pièce.
5. Le **test en lecture seule** (souscription MQTT temporaire, 10 s, **0 publish**)
   vérifie le contrat et le firmware. Si le pont est hors ligne, l'entrée peut
   être créée en attente (`unavailable`, réévaluation automatique) sans bloquer.
6. L'entrée démarre en mode **observation** ; les entités lecture seule sont créées.

Reconfiguration : **Reconfigurer** (`async_step_reconfigure`) change le préfixe
pont, le nom et la pièce avec revalidation lecture seule, sans publication.
Le titre de l'entrée suit le nom configuré.
**Migration si l'ID du pont change** : l'entrée et les entités sont namespacées
par `bridge_id` (`edilkamin_heat_<bridge_id>_<key>`, device
`(edilkamin_heat, <bridge_id>)`) ; changer l'ID crée donc de nouveaux
`unique_id`/device côté registre HA. Les anciennes entrées de registre de
l'ancien pont ne sont pas supprimées automatiquement (INV-11 : rien de
destructif en M0) ; l'admin peut les retirer manuellement après vérification,
ou recréer l'entrée pour le nouveau pont. Aucun publish n'est effectué.
Options : réglages locaux de présentation/supervision (capteur pièce, service
notify, contact parent caviardé, seuil de fraîcheur, flags de capacité).
`OptionsFlowWithReload` recharge l'entrée automatiquement, sans listener manuel.

## Ce que fournit M0

### Entités lecture seule

- **Capteurs** : état chauffage lisible (jamais une valeur périmée présentée
  comme vraie), consigne active, température pièce (si capteur configuré), mode /
  override, créneau actif, prochaine action, statut/hash/acceptation du planning,
  chauffage jusqu'à, autorité, auto_ignite (diagnostic verrouillé), heure
  valide/source/dernière synchro, dernier résultat, état programme, dernière
  commande, diagnostics planner (allumages du jour, compteur double écrivain,
  démarrage), pont vu, version firmware (inconnue en M0, cf. limites), alerte pont.
- **Binaires** : pont en ligne, poêle joignable, chauffage attendu, incertain,
  alarme active, planning valide, divergence brouillon/ESP (M0 : `false`
  documenté), maintenance (M0 : `false` documenté), safe actif, programme suspendu.
- **Switch** : « Mode observation » toujours vrai, verrouillé M0 lecture seule,
  aucun publish.
- **Device** : un device par pont (`identifiers={(edilkamin_heat, <bridge_id>)}`),
  `DeviceInfo` dataclass, `has_entity_name=True`, unique_id stable
  `edilkamin_heat_<bridge_id>_<key>` (aucune collision avec la découverte
  firmware `322707E4_edilkamin_*`).
- **Multi-poêle** : une entrée = un pont ; états, journal, coordinator, gateway
  et unique_ids sont namespacés par `bridge_id`. Aucun état global partagé.

### Diagnostics et journal

- Téléchargement **Diagnostics** (entrée et device) : version intégration,
  firmware, options **caviardées** (`async_redact_data` + `redact_data`),
  flags, snapshot des états bruts + âge/fraîcheur, dernière commande/résultat,
  santé horloge, journal borné (≤ 50 événements exportés, anneau interne 200),
  compteurs (`publishes=0`, `refused`, `timeouts`). Taille JSON plafonnée.
- Clés sensibles caviardées : URL dead-man/ping, téléphones, noms/contacts,
  tokens, mots de passe, secrets, clés API, service notify.
- Logs : une ligne à la perte du pont, une au retour, rien par message (debug
  seulement), silence (debug) en autorité `shadow`.

### Service admin local (0 publish)

`edilkamin_heat.set_capability_flags` : vérifie **côté serveur** un contexte
utilisateur authentifié **admin** (`context.user_id` + `is_admin`), refuse sans
utilisateur (automatisation/script) ou non-admin, refuse toute capacité hors
cadre et `auto_ignite=true` en live, accepte le flag local
`auto_ignite_kill_switch` (coupure d'urgence : bloque les demandes futures
`true`, garde le flag effectif local faux, sans prétendre le firmware faux
sans preuve fraîche), ne modifie que les options locales de l'entrée,
journalise, et ne publie jamais. Les services d'action M3/M4/M5 restent
verrouillés par défaut. Le `stop` appelé depuis un contexte système
(automatisation) reste permis en état incertain sans jeton `confirm` (INV-6).

## Contrat MQTT (rappel, lecture seule en M0)

Préfixe configurable `edilkamin/<bridge_id>/` (défaut `edilkamin/322707E4/`).

**18 topics d'état** (souscrits via le helper d'abonnement de l'intégration
MQTT native de Home Assistant uniquement, jamais de client MQTT direct, jamais
d'appel de publication) :

- JSON (8) : `schedule/state`, `schedule/status`, `authority/state`,
  `override/state`, `next_action/state`, `planner/diag/state`,
  `bridge/last_seen`, `command_result/state`.
- Tokens plats (10) : `planner/state`, `active_slot/state`,
  `planner/last_result/state`, `override/until/state`, `time_valid/state`,
  `time_source/state`, `time/last_sync/state`, `bridge/availability`,
  `bridge/alert/state`, `stove_reachable/state`.

**4 topics de commande** (déclarés, **jamais publiés en M0**) : `schedule/set`
(≤ 1536 o), `override/set` (≤ 256 o), `authority/set` (≤ 96 o), `time/set`
(≤ 64 o JSON admin / ≤ 16 o epoch décimal). Toute commande passerait par
`CommandGateway` (publisher injecté, `qos=0, retain=False` explicites, zéro retry)
qui refuse en `observe_read_only`, `shadow_read_only`, `authority_ha`,
`authority_not_esp`, `auto_ignite_locked`, `empty_payload`,
`payload_too_large`, `unknown_command`.

Parseurs tolérants : payload vide/espaces ignoré sans écraser un état valide,
JSON invalide ou non-objet → inconnu + log debug, jamais d'exception ; timestamps
ISO **à offset obligatoire** (`Z` ou `±HH:MM`, naïf refusé). Fraîcheur calculée
avec horloge injectée (`age_s`, `fresh`, `stale`, `online`).

## API pure (testable hors ligne, sans Home Assistant)

- `protocol.py` : constantes du contrat, `topic`, `parse_message`,
  `is_payload_within_limit`, `parse_iso_offset`, `compute_freshness`.
- `flags.py` : `CapabilityFlags`, `default_flags`, `from_options`, `to_dict`,
  `validate_flags` (retourne `None` si valide, sinon un jeton d'erreur).
- `gateway.py` : `GatewayResult`, `CommandGateway` (`async_send`,
  compteurs `publishes`/`refused`, journal borné 200).
- `redaction.py` : `REDACT_KEYS`, `redact_data` (récursif, insensible casse/
  underscore, sans mutation).

## Développement et tests

```bash
# Tests unitaires purs (stdlib, hors ligne, Python >= 3.9)
python3 -m unittest discover -s tests

# Compilation
python3 -m py_compile custom_components/edilkamin_heat/*.py

# CI (ruff + pytest) : Python 3.14.2 / Home Assistant 2026.12.3
# utilise pytest-homeassistant uniquement (pas l'ancien paquet custom-component)
pip install -r requirements_test.txt
ruff check custom_components tests
pytest
```

Workflows CI fournis : `tests.yml` (ruff + pytest), `hassfest.yml`
(`home-assistant/actions/hassfest@master`), `hacs.yml` (`hacs/action@main`,
`category: integration`). Aucun test n'utilise de broker MQTT réel ni le réseau.

## Limites M1–M2 connues

- **Observation seule** : aucune action chauffage, aucun éditeur de planning,
  aucun `climate`, aucun brouillon ; les boutons des panneaux sont désactivés
  (« Indisponible — utilisez la télécommande »).
- **Version firmware** : le topic `firmware_version/state` n'appartient pas au
  contrat gelé des 18 topics d'état suivis par le coordinator ; l'entité
  `firmware_version` existe et le firmware lu au test de configuration est
  conservé pour les repairs, mais n'est pas rafraîchi en continu.
- **Alertes sur contrat 18 topics** : l'état réel de chauffe du poêle et la
  cible réelle du poêle ne sont pas exposés par les 18 topics ; en M1–M2,
  `heating_expected_off` et `target_day_missed` restent donc inertes côté
  intégration (le moteur pur les gère si un snapshot fournit l'état réel) et
  `target_real` vaut `null` dans le snapshot. `alarm_active` s'appuie sur
  `planner/state` (`failsafe:alarm`/`suspended:alarm`), `planner/last_result`
  (`ignored:alarm`) et `bridge/alert/state` (si le jeton contient `alarm`).
- **Auto-ignite** : verrouillé `false` en live (lecture seule de ce que l'ESP annonce) ; M5 codé hors ligne derrière gates fortes + flag + kill-switch, voir [docs/M5_AUTO_IGNITE.md](docs/M5_AUTO_IGNITE.md).
- **Divergence brouillon/ESP** et **maintenance** : entités présentes à `false`
  documenté (pas d'éditeur ni de mode maintenance en M1–M2).
- **Dead-man** : **hors périmètre M1–M2** (décision utilisateur, réévaluation
  ultérieure). Aucun module, aucune option d'URL, aucune requête réseau ; le
  flag `deadman` reste verrouillé `false`.
- **Actions et planning** : hors périmètre M1–M2 (flags verrouillés
  `capability_locked_until_m3:<key>` ; gates requis).
- **`confirm` admin/parent** (futur) : convention liée à l'`id`, jamais une
  authentification ; l'autorisation réelle repose sur le contrôle serveur
  `context.user_id`/`is_admin`, les ACL MQTT et le firmware.
- **Rollback** : désactiver l'entrée ou retirer les flags ; l'ESP reste
  autoritaire et le planning continue. Aucune opération destructive (INV-11).

Voir [docs/entity-mapping.md](docs/entity-mapping.md) pour la correspondance avec
les entités HA v2 et la découverte firmware.
