# Politique de sécurité — Edilkamin Heat

## Périmètre et principes (M5, hors ligne verrouillé, 0 publish)

Cette intégration est une couche d'**observation** Home Assistant. En M5
(version `0.5.0`, phase `M5-locked-offline`), les capacités M3/M4/M5 sont
codées derrière flags/gates mais restent **strictement verrouillées hors
ligne** : live `locked_gates()`, `observe=True`, `auto_ignite=False`,
publisher `_m0_publish_disabled` qui lève ⇒ **0 publish garanti** :

- **INV-1 / unique écrivain** : l'ESP32 reste le seul écrivain du poêle ;
  `publish_schedule` passe exclusivement par `CommandGateway.async_execute`
  (une seule publication `schedule/set`, `qos=0`, `retain=False`, 0 retry).
- **INV-2** : en observation/shadow ou gates verrouillées, toute publication
  est refusée (`observe_read_only`, `shadow_read_only`,
  `capability_locked_until_gates`) ; l'édition locale du brouillon et
  l'adoption du poêle sont locales (0 publish) et ne touchent jamais le poêle.
- **M4 verrouillé par défaut** : `admin_planning` refusé
  `capability_locked_until_m3:admin_planning` sans M3,
  `capability_locked_until_m4:admin_planning` avec M3 seules, accepté
  uniquement avec gates M4 (`m4_planning_validated` + gates M3) en tests ;
  live `locked_gates()`, `observe=True`, flag clampé faux, publisher
  `_m0_publish_disabled` qui lève.
- **Brouillon/confirmation** : brouillon local par pont
  (`edilkamin_heat.<bridge>.schedule_draft`, `Store` v1), jamais appliqué
  automatiquement, invalide ignoré + journal, flush unload, aucun rejeu ;
  succès `publish_schedule` seulement sur preuve fraîche (`schedule/status`
  `validated*` + hash + `schedule/state` correspondant, `at` ≥ sent-5 s) ;
  `rejected:*` jamais succès ; timeout 45 s ⇒ `uncertain_timeout` verrouillé
  sans retry/rejeu.
- **Admin strict** : services M4 (`publish_schedule`, `schedule_save_draft`,
  `adopt_schedule`) exigent `context.user_id` + `is_admin` ; système/anon/non-
  admin refusés avant toute logique ; multi-pont explicite
  (`config_entry_id` requis dès 2 ponts).
- **Coexistence v2** : aucune publication automatique au boot/reconnexion ;
  cutover/rollback E08-S2 documentés dans `docs/M4_CUTOVER.md` (couper
  `chauffage_planning_publication`/`chauffage_planning_comparer`, vérifier
  `input_boolean.planning_esp_actif`, audit broker 1 publish, ESP autonome en
  rollback).
- **Secrets/bornes** : diagnostics caviardés (`async_redact_data` +
  `redact_data`), bornés 32768, section `schedule` sans payload brut ; journal
  borné 200, `recent_commands` 50, hash/`payload_bytes` bornés seulement.

Principes M1–M2/M3 conservés :

- **INV-1** : l'ESP32 reste le seul écrivain du poêle ; Home Assistant n'écrit
  jamais le chauffage, ne fait aucune écriture BLE et n'utilise aucun client
  MQTT direct.
- **INV-2** : en autorité `shadow` ou en mode observation, `CommandGateway`
  refuse toute commande (`observe_read_only`, `shadow_read_only`) sans appeler
  le publisher. Le publisher injecté en M0 ne peut que lever une erreur : aucun
  appel de publication MQTT n'est importé ni appelé par l'intégration.
- **INV-3 / INV-3b (M5 hors ligne)** : `auto_ignite=true` reste interdit en
  live (refus `auto_ignite_locked` dans gateway/flags/options). Le chemin
  test-only exige gates M5 fortes (`g_s3a` + `g_s3` + `u1_resolved`), capacité
  firmware **et U1 annoncés avec provenance fraîche** (`planner/diag/state`
  timestamp ISO à offset, marqueur `schedRC`, âge ≤120 s, sinon
  `firmware_diag_unverified`), flag dédié, observe=false, admin serveur,
  confirmation forte 2 temps, autorité `esp`, pont frais, aucun vol/safe/
  alarme/incertain/suspendu/failsafe, kill-switch inactif ⇒ 1 publish max
  `authority/set` ≤96 o qos=0 retain=False, aucun retry. `rejected:u1_unresolved`
  est mappé FR/EN et jamais succès ; aucun allumage rétroactif/immédiat ;
  compteur firmware ≤1/jour en lecture seule.
- **Kill-switch M5 honnête** : `auto_ignite_kill_switch` (flag local admin via
  `set_capability_flags`, 0 publish live) bloque toute demande future `true`
  (`auto_ignite_kill_switch_active`) ; le firmware actuel est affiché
  séparément et n'est jamais qualifié de « forcé faux » sans preuve fraîche
  `authority/state.auto_ignite === false`. `set_auto_ignite(false)` hors
  kill-switch renvoie un refus explicite `noop_local_firmware_unchanged` ;
  l'extinction réelle unique `authority/set auto_ignite:false` exige gates M5
  test + confirmation.
- **Invariants clés** : ESP seul écrivain ; shadow/observe 0 publish ; zéro
  retry/rejeu (timeout ⇒ incertain verrouillé) ; `stop` barrière INV-6 y
  compris `ROLE_SYSTEM` en état incertain sans jeton `confirm` (payload sans
  confirm, 1 publish max, journalisé) ; admin réel côté serveur
  (`context.user_id` + `is_admin`) ; aucun secret dans diagnostics/journal ;
  rien de destructif (INV-11).
- **INV-4** : tout jeton `confirm` futur reste une convention liée à l'`id`,
  pas une authentification ; l'autorisation réelle est un contrôle serveur
  `context.user_id` + `is_admin`, complété par les ACL MQTT et le firmware.
- **INV-5** : aucun retry, aucun rejeu ; le gateway n'effectue qu'une tentative.
- **INV-8** : le service admin `set_capability_flags` refuse tout appel sans
  `context.user_id` (automatisation/script), non-admin, ou hors M0.
- **INV-9** : aucun secret ni donnée personnelle dans les diagnostics ; pas de
  télémétrie ; MQTT uniquement via l'intégration native `mqtt` de HA ; `qos` et
  `retain` explicites.
- **INV-11** : aucune opération destructive (aucun flash, OTA, reset NVS,
  suppression d'entité/topic retenu).

## Données sensibles et caviardage

Les options peuvent contenir un service de notification, un contact parent
(nom/téléphone) (les clés historiques de caviardage d'URL restent présentes par défense en profondeur). Ces clés sont caviardées en
`**REDACTED**` par `redaction.redact_data` (récursif, insensible casse/
underscore) et par `async_redact_data` dans les diagnostics d'entrée et de
device. Le journal local borné (200 événements) ne contient ni payload de
commande ni secret. L'export diagnostics est plafonné en taille.

## Signaler une vulnérabilité

Merci de **ne pas** ouvrir d'issue publique pour une vulnérabilité exploitable.
Utilisez les signalements privés de sécurité GitHub (« Report a vulnerability »)
du dépôt `Yub0/ha-edilkamin-heat`, ou contactez les mainteneurs
(`@Yub0`) en privé. Incluez : version de l'intégration, version HA,
description, impact et étapes de reproduction **sans secret réel**.

## Modèle de menace et limites connues

- **Contenu communautaire** : l'intégration n'est pas auditée par le projet
  Home Assistant ; elle est distribuée « en l'état » (licence MIT).
- **Broker MQTT** : la sécurité repose aussi sur l'authentification et les ACL
  du broker (séparer lecture/écriture par topic, comptes HA en lecture seule en
  M0). L'intégration ne remplace pas ces contrôles.
- **Actions admin via API** : refusées par défaut sans contexte utilisateur
  admin ; ce comportement est volontaire et documenté (INV-8).
- **Gates firmware** : `L0`, `G-S1`, `G-S2`, `G-S3a` ne sont pas levés ;
  l'intégration ne compense aucun défaut firmware et n'active aucune écriture.
- **Alertes** : en `observe`, uniquement journal borné + `persistent_notification` ;
  aucun push notify (chemin préparé mais inaccessible tant que `observe=True`).
  Acquittement admin local sans reset, refus système/non-admin, 0 publish.
- **Panneaux** : parent non-admin état-aware — en incertain/alarme/safe seul
  Arrêter est affiché/actionnable (confirmation en incertain) ; en périmé/
  hors-ligne (dont LWT `OFFLINE` + heartbeat récent) actions non-stop
  désactivées « Indisponible — utilisez la télécommande », Arrêter reste
  actionnable si pont en ligne ; valeurs cible/pièce masquées si
  `valuesFresh` faux ou capteur pièce non frais ; extensions contrat
  (`set_manual`/`enable_program`/`disable_program`) désactivées avec raison ;
  contact parent affiché si configuré. Admin `require_admin=True`, bannières
  dynamiques selon les capacités réellement actives (plus de « lecture seule /
  0 publish garanti » mensonger), fraîcheur explicite, `auto_ignite` verrouillé
  sans contrôle actif ; aucune écriture par défaut.
- **Alertes / acquittement** : l'acquittement admin local est persisté dans
  `export_state`/`restore_state` (survit au redémarrage HA) ; la ré-émission
  restart-safe des alertes actives reste bornée à une fois puis l'acquittement
  coupe les répétitions ; titres/messages admin disponibles FR/EN ; aucun push
  en observe.
- **M6 préparation** : runbook/docs/outils strictement offline ; `write_report`
  n'écrit que sur `--report` explicite `.json`, refuse écrasement sans
  `--force`, symlinks/traversées/chemins protégés ; plan manuel seulement
  (`manual_required=true`, `executes_now=false`), aucune action destructive.
- **Dead-man hors périmètre M1–M2 (décision utilisateur, réévaluation
  ultérieure)** : aucun module HTTP, aucune URL en option, aucun ping réseau.
  Le flag `deadman` reste à `False` forcé et refusé s'il est activé
  (`capability_deferred_deadman`). Toute supervision de vie reste externe à
  Home Assistant.
- **Dépendances** : aucune dépendance externe hors Home Assistant et la
  bibliothèque standard Python.
