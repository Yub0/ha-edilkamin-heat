# Changelog

Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) et le
versioning SemVer. `manifest.json.version` doit correspondre au tag de release.

## [0.6.0] - 2026-01-02 — Portage UX/UI v5 (parent, admin, planning, documentation)

Portage hors ligne de la maquette produit v5 dans les panneaux Home
Assistant (Shadow DOM, UI kit HA). **Aucun changement backend** : gates
verrouillées, `observe=True`, `auto_ignite=False`, `_m0_publish_disabled`,
rôles, confirmations 2 temps, `require_admin=True`, allowlist de services et
redaction inchangés (0 publish).

### Modifié

- **Panneau parent v5** : vues `Mix` (accueil) et `Thermostat` accessibles
  clavier (`role=tablist`/`tab`), cadran borné 17–23 °C en CSS (7 repères,
  bornes `17°`/`23°`, repère pièce, états `Plus chaud` et `Arrêté`),
  stepper compact `−`/`+` borné, `Confort`/`Éco` avec `aria-pressed`,
  `Plus chaud 2 h` (fin et « au lieu de X° »), `Arrêter`/`Reprendre`/
  `Allumer` contextuels, carte `Programme` publié en lecture seule (barre
  24 h Jour/Nuit), `Options` repliées (graphique natif au premier dépliage,
  `Grand confort` local), états chargement squelette `aria-busy`,
  démarrage impossible + `Réessayer`, hors-ligne / poêle injoignable /
  périmé / sécurité / incertain / incident (message unique honnête),
  affichage seul sans bouton grisé, fraîcheur fail-closed par valeur
  (`heating_state`, cible, pièce, programme, pont/poêle), dialogues 2 temps
  avec verbe d'action, allowlist parent inchangée (11 services, aucun
  service planning côté parent). Limite honnête : l'édition du planning
  et la publication restent dans l'onglet `Planning` admin
  (`require_admin=True`, gates M4 et allowlist admin inchangées).
- **Panneau admin v5** : en-tête compact `Chauffage — Administration` avec
  statut sur une ligne (`Observation · aucune commande` ou
  `Actif · 1 envoi par action confirmée`), sans `ha-alert` permanent ; trois
  onglets clavier `Diagnostic`, `Planning`, `Sécurité` conservés
  (`role=tablist`/`tab`/`tabpanel`, `aria-selected`, roving tabindex) ;
  bannière de connectivité partagée `Hors-ligne` / `Poêle injoignable` /
  `Périmé`.
- **Diagnostic** : `Alertes actives` (ouverte si ≥1 alerte, sinon ligne
  discrète `Aucune alerte`), `Santé du système` (Pont, Poêle, Informations,
  Horloge, Autorité, Dernier résultat), `Graphiques` repliés avec cartes
  natives montées au premier dépliage, `Journal et diagnostics` avec lien de
  téléchargement encodé et note secrets masqués, `Détails techniques` repliés
  (hash, versions, topics/gates, identifiants) ; jargon cantonné à ces
  sections, aux erreurs et au journal.
- **Planning** : éditeur v5 sur données réelles (`schedule_hash` attributs
  `schedule`/`draft`/`draft_hash`/`draft_divergent`, état = hash ESP,
  `schedule_status` raison/hash/date) sans jamais présenter de programme par
  défaut ; deux mondes `Chauffe maintenant` (publié, lecture) et `Programme`
  (brouillon) ; barre 24 h CSS/HTML avec repère `Maintenant` et fantôme du
  publié ; poignées liées `Début du Jour`/`Fin du Jour` (Nuit complément) ;
  températures par steppers `−`/`+` 17–23 °C pas de 1 °C ; validation live
  honnête (format horaire, bornes DST 02:00–02:59, `jour.start` 04:00–12:00,
  durée nulle, bornes températures, valeur fautive conservée,
  `aria-invalid`/`aria-describedby`/`role=alert`, focus du premier champ
  invalide, raccourcis 01:59/03:00) ; `Enregistrer` local
  (`schedule_save_draft`, observe/shadow OK), `Reprendre le programme du
  poêle` (`adopt_schedule`, confirmation 2 temps), `Publier`
  (`publish_schedule`, confirmation 2 temps, exige strictement
  `admin_planning_enabled === true` et des données valides/fraîches) ; machine
  réelle envoi → attente de confirmation → confirmé/refusé/délai dépassé
  (aucun succès avant résolution du service, actions verrouillées
  `aria-busy`, brouillon conservé, mapping des tokens de rejet conservé) ;
  états `À jour`/`Modifié`/`Brouillon`/`Publié`/`Envoi…`/`Attente…`/`Refusé`/
  `Délai dépassé` ; en observation, pastille `Affichage seul · Observation`,
  brouillon local modifiable et `Publier` désactivé avec motif nommant
  l'observation ; hors-ligne/périmé, motifs exacts et brouillon conservé ;
  sections repliées `Règles du planning`, `Aperçu 24 h`, `Différences avec le
  poêle`, `Détails techniques` (hash, Unix secondes, dates).
- **Sécurité** : `Capacités` (résumé `x actives · y verrouillées`, lignes
  détaillées), `Allumage automatique` replié et toujours verrouillé ou
  indisponible sans aucun contrôle actif (firmware, U1, preuve, kill-switch,
  compteur ≤1/jour, note M5, fail-closed), actions regroupées `Urgence` et
  `Horloge et maintenance` (safe, reset alarm avec cause, autorité via
  `ha-form`, synchronisation d'heure bornée avec aperçu de date lisible,
  maintenance, rechargement des diagnostics local), confirmations 2 temps,
  actions indisponibles désactivées avec motif court, `Publication et
  journal` repliés, aucune alerte redondante ; en observation, l'onglet reste
  consultable et toutes les actions restent désactivées (gates serveur
  respectées, `reload_diagnostics` refusé en observation par le backend).
- **Copie et alertes** : messages canoniques parent alignés sur la v5
  (`Le chauffage ne répond pas. Utilisez la télécommande.`,
  `Le chauffage s'est arrêté. Utilisez la télécommande.`) dans `alerts.py`,
  sans invitation à rallumer ni phrase « il ne redémarre pas tout seul » ;
  titres/messages admin courts et bornés ; aucune erreur brute non bornée
  affichée pour les actions admin non-planning ; parité FR/EN stricte
  `ui_strings.py` ↔ `EDILKAMIN_STRINGS` admin, `parent_text_violations()` et
  `parity_violations()` vides.
- **Docs et version** : `docs/UI_KIT.md` mis à jour v5 (Mix / Planning /
  Thermostat, états chargement/hors-ligne/périmé/affichage seul, Grand
  confort, kiosque/tablette, publication, limites honnêtes dont `ha-*` non
  API publique et validation visuelle HA 2026.12.3 requise) ; README statut
  UI v0.6.0/v5 ; version `0.6.0` (manifest, pyproject, const).

## [0.5.1] - 2026-12-26 — Refonte UX/UI (parent thermostat, admin hiérarchisé)

Refonte UX/UI hors ligne à partir de la spec UX dédiée. **Aucun changement
backend** : gates verrouillées, `observe=True`, `auto_ignite=False`,
`_m0_publish_disabled`, rôles, confirmations 2 temps, `require_admin=True` et
redaction inchangés (0 publish).

### Modifié

- **Panneau parent épuré (niveau produit)** : une seule colonne, carte héros
  avec température voulue dominante (`—` si périmée), stepper −/+ borné
  17–23 °C, ligne pièce, phrase d'état unique (`role="status"`), sélecteur
  Confort/Éco (`aria-pressed`), au maximum deux actions principales
  (`Plus chaud 2 h` / `Annuler Plus chaud`, `Arrêter`, `Reprendre`/`Allumer`
  exclusifs), `Arrêter` seul en sécurité/alarme/incertain (confirmation 2 temps
  en incertain), `Affichage seul` discret si lecture seule, actions
  indisponibles masquées (plus de boutons grisés ni de rappel télécommande
  permanent). Mode manuel et graphiques dans des sections
  `ha-expansion-panel` repliées ; cartes Lovelace natives montées au premier
  dépliage ; état replié/focus conservé.
- **Incidents silencieux et uniques** : aucun `ha-alert` en état nominal ;
  un seul message court par incident (`parent.incident.*`), télécommande et
  contact configuré (`Ou appelez {contact}.`) affichés uniquement en incident ;
  suppression des messages condescendants (« En cas de doute… », « appelez
  votre fils », « il ne redémarrera pas tout seul » hors incident, disclaimers
  permanents) de `ui_strings.py`, des panneaux JS, d'`alerts.py` et des
  traductions FR/EN. Constantes `PARENT_MESSAGE_*` alignées
  `ui_strings.py` ↔ `alerts.py` ; titres et messages admin d'alertes courts
  (≤ 140 caractères).
- **Panneau admin dense hiérarchisé** : en-tête compact sans alerte
  permanente, trois onglets conservés, sections `ha-expansion-panel` repliées
  par défaut (Alertes actives, Santé du système, Graphiques, États bruts et
  journal, Détails techniques ; Règles du planning, Aperçu 24 h, Différences,
  Détails techniques ; Capacités, Allumage automatique, Publication et
  journal), actions admin en un clic dans Sécurité (Urgence / Horloge et
  maintenance), confirmations 2 temps `ha-dialog` avec le verbe de l'action et
  conséquences courtes, jargon cantonné aux sections « Détails techniques ».
  `auto_ignite` toujours verrouillé, sans contrôle actif ; allowlists JS
  inchangées ; `publish`/`adopt`/`save` confirmés en 2 temps.
- **UI kit HA, accessibilité et i18n** : `ha-card`/`ha-icon`/`ha-button`/
  `ha-alert`/`ha-dialog`/`ha-form`/`ha-selector`/`ha-expansion-panel`, tokens
  `--ha-*` uniquement, thèmes clair/sombre, texte parent ≥ 20 px, cibles
  ≥ 56 px, admin ≥ 16 px/48 px, `aria-live` ciblé, parité FR/EN stricte
  `ui_strings.py` ↔ blocs `EDILKAMIN_STRINGS` ↔ `alerts.py`.
- **Tests** : nouveaux tests statiques anti-régression UX (phrases bannies,
  éléments clés parent/admin, accessibilité, parité FR/EN, invariants de
  sécurité inchangés) ; tests existants adaptés sans relâcher les invariants
  (0 publish, allowlist, gates/flags, confirmations 2 temps, `auto_ignite`
  verrouillé).
- **Docs** : `docs/UI_KIT.md` mis à jour (sections repliées, chargement
  différé des cartes natives, règles de rédaction, accessibilité) ; README
  statut UI v0.5.1 ; version `0.5.1` (manifest, pyproject, const).

## [0.5.0] - 2026-12-26 — M5 `auto_ignite` gaté hors ligne + kill-switch (0 publish)

> **UI provisoire (non finale)** : la release 0.5.0 est une release
> backend/gates/sécurité hors ligne. Les panneaux parent/admin ne sont **pas**
> présentés comme un produit fini (trop de texte/jargon/disclaimers et
> messages non acceptables pour un produit grand public). La refonte UX/design
> est planifiée en **v0.5.1/v0.6** à partir de la spec UX dédiée, sans
> relâcher les invariants serveur (0 publish live, gates, rôles,
> confirmations, redaction).

### Ajouté

- **M5 `auto_ignite` strictement hors ligne et verrouillé par défaut** :
  phase `M5-locked-offline`, live `locked_gates()`, `observe=True`,
  `auto_ignite=False` clampé faux, publisher `_m0_publish_disabled` qui lève
  ⇒ **0 publish garanti**.
- `gates.py` : champ `u1_resolved`, gates M5 fortes
  (`m3_actions_ready() + g_s3a + g_s3 + u1_resolved`), helper test-only
  `m5_unlocked_gates()` ; `auto_ignite_gates_ready()` reste faux en
  défaut/live/M4.
- `flags.py` : `auto_ignite=True` accepté uniquement avec gates M5 prêtes en
  test (`auto_ignite_locked` sinon) ; nouveau flag local admin
  `auto_ignite_kill_switch` (strict bool, toujours reflété, bloque toute
  demande future `true` avec `auto_ignite_kill_switch_active` et garde le flag
  effectif local faux ; ne prétend jamais le firmware faux sans preuve fraîche
  `authority/state`).
- `auto_ignite.py` pur : extraction tolérante des annonces optionnelles
  firmware (`planner/diag/state` : capacité `auto_ignite` et U1 résolu) avec
  **preuve de provenance/fraîcheur** (`diag_at`/timestamp ISO à offset,
  marqueur firmware `schedRC`, âge max 120 s ; absent/périmé/malformé ⇒
  verrouillé `firmware_diag_unverified`, contrat 18 topics inchangé, aucun
  nouvel abonnement MQTT), raisons de verrou, messages de refus FR/EN (dont
  `rejected:u1_unresolved` jamais succès et `noop_local_firmware_unchanged`) et
  vue diagnostic bornée (brut firmware vs effectif, preuve fraîche, kill-switch
  exact sans « forcé faux » non prouvé).
- `commands.py` : `build_authority_payload(..., allow_auto_ignite=...)`
  test-only pour `auto_ignite=true` (mode `esp`, ≤96 o) ; confirmation
  corrélée `authority/state` vérifie aussi `auto_ignite` cible.
- `gateway.py` : `set_auto_ignite` via `CommandGateway` — refus typés 0
  publish en live/défaut/M4 (`auto_ignite_locked`), gates M5/capability/U1
  (`capability_locked_until_m5`, `u1_unresolved`,
  `firmware_capability_missing`), rôle admin, confirmation forte 2 temps,
  observe=false, autorité esp, pont en ligne/frais, pas d'écriture en vol, pas
  de safe/alarme/incertain/suspendu/failsafe/maintenance, heure/planning
  valides, kill-switch inactif ; accepté en test ⇒ 1 publish max
  `authority/set` `auto_ignite:true` qos=0 retain=False ; `rejected:u1_unresolved`
  mappé jamais succès sans retry ; timeout ⇒ incertain verrouillé sans retry ;
  `set_auto_ignite(false)` renvoie un refus explicite
  `noop_local_firmware_unchanged` (firmware inchangé, 0 publish) sauf
  kill-switch actif (désactivation `authority/set auto_ignite:false` unique
  sous gates M5 test + confirmation).
- `command_services.py`/`coordinator.py`/`sensor.py`/`diagnostics.py` :
  service admin strict `set_auto_ignite` (messages FR/EN, événements
  journalisés), snapshot expose capacité firmware/U1/kill-switch/auto_ignite
  courant/compteur ; capteur `auto_ignite` et diagnostics exposent verrou,
  raison, capability, kill-switch et compteur d'allumages/jour en lecture
  seule (plafond 1/jour, aucun allumage immédiat/rétroactif).
- `__init__.py` : journalisation d'engagement/relâchement du kill-switch via
  `set_capability_flags` (admin local, 0 publish live).
- Panneau admin : `auto_ignite` toujours verrouillé avec raison lisible,
  capacité/U1/kill-switch/plafond affichés en lecture, note M5 test-only ;
  aucun contrôle actif, aucun `set_auto_ignite`/`auto_ignite:true` JS.
- Documentation `docs/M5_AUTO_IGNITE.md`, README, `services.yaml`, traductions
  FR/EN paritaires ; version `0.5.0` (manifest, pyproject, const).
- Tests M5 purs + HA `tests/test_m5_*.py` (SpyPublisher mémoire, 0 réseau) :
  refus live/M4/capability/U1/confirm/rôle/kill-switch 0 publish, 1 publish
  max test-only qos=0 retain=False ≤96 o, `rejected:u1_unresolved` jamais
  succès, timeout incertain 0 retry, aucun allumage rétroactif, non-régression
  M0–M4.
- **Préparation M6 (strictement documentaire/hors ligne, aucune action
  destructive)** : runbook `docs/M6_DECOMMISSION.md`, mapping
  `docs/M6_ENTITY_MAPPING.md`, allowlist 26 topics discovery legacy
  `tools/m6_legacy_allowlist.json`, outils stdlib offline
  `tools/m6_audit.py` / `m6_dry_run.py` (plan manuel uniquement
  `manual_required=true`, `executes_now=false`, garde d'écriture `write_report`
  `--report` explicite + extension `.json` + refus écrasement sans `--force` +
  collision `--report`/entrée refusée `report_path_input_collision` + chemins
  protégés/symlinks/traversées refusés), tests `tests/test_m6_scripts.py`
  (+ pentest hors ligne). Aucun clear/suppression/flash en v0.5.0.

### Corrigé (revue sécurité/UX phase 2, F-01..F-16)

- **F-01/F-02/F-06 parent** : panneau état-aware — en incertain/alarme/safe
  seul **Arrêter** est affiché/actionnable (confirmation en incertain) ;
  en périmé/hors-ligne (dont LWT `OFFLINE` + heartbeat récent) toutes les
  actions non-stop sont désactivées avec « Indisponible — utilisez la
  télécommande », Arrêter reste actionnable si pont en ligne ; valeurs cible
  **et** pièce conditionnées par un `valuesFresh` unique (`fresh && !stale &&
  bridge_online && !bridgeOffline`) et fraîcheur propre du capteur pièce
  (`unknown/unavailable`, `stale`/`fresh`, `last_reported`) ; extensions
  contrat `set_manual`/`enable_program`/`disable_program` désactivées avec
  raison tant que non validées ; contact parent affiché si configuré
  (`parent_contact`), sinon repli télécommande.
- **F-03 stop système** : `ROLE_SYSTEM` + `stop` autorisé en état incertain
  **sans jeton confirm** (payload stop sans confirm, 1 publish max, journalisé,
  0 retry), aligné INV-6 ; tests gateway + HA.
- **F-04 admin dynamique** : bandeaux/titres/publication et liste des
  capacités verrouillées dépendants de l'état runtime effectif
  (`admin_actions_enabled`, `admin_planning_enabled`, `auto_ignite` effectif) ;
  « capacité active — 1 seule publication par action confirmée, aucun retry »
  quand actif, « 0 publish garanti » conservé en live verrouillé ; une capacité
  active n'est plus listée verrouillée ; FR/EN paritaires.
- **F-05/F-12 M5 honnête** : `set_auto_ignite(false)` = refus explicite
  `noop_local_firmware_unchanged` (jamais succès no-op ambigu) ; capteur
  `AutoIgniteSensor` sépare brut firmware (`current_firmware_auto_ignite` +
  fraîcheur) et effectif autorisé (`effective_auto_ignite`), `m0_forced_off`
  conditionné, `forced_false` retiré ; UI admin affiche firmware actuel,
  effectif, preuve fraîche et état kill-switch exact (« demandes futures
  bloquées ; firmware encore à confirmer » vs « confirmé faux »).
- **F-07/F-08/F-09/F-11/F-14** : contact parent panel config ; fraîcheur admin
  explicite (`stale === false`/`fresh === true`, sinon inconnu/non frais, plus
  de « Oui » par défaut) ; `binary_sensor.maintenance` reflète
  `coordinator.maintenance_mode` uniquement quand gates/flag l'autorisent
  (toujours faux en live verrouillé) ; titres de panneaux/raison switch/alertes
  admin localisés EN ; acquittement d'alerte persisté dans
  `export_state`/`restore_state` (re-émission restart-safe conservée, puis
  acquittement respecté) ; hiérarchie parent conservée, extensions masquées.
- **F-13/F-15/F-16** : `set_authority` valide `auto_ignite` en booléen strict
  (falsey non booléens ⇒ `invalid_params`) ; `async_send` legacy durci
  (refus auto_ignite non strict-false/action M5, gates explicites verrouillées
  ⇒ refus, jamais utilisé pour M5) ; provenance/fraîcheur diag firmware exigée
  pour capacité/U1 + repair informatif admin `auto_ignite_u1_unresolved` ;
  outils M6 `write_report` durci (`--report` explicite, `.json`, `--force`,
  chemins protégés/symlinks/traversées refusés) + attestations ESP strictes.

### Sécurité / limites

- Aucune activation réelle, aucun déverrouillage live, aucune levée de gates,
  aucun appel réseau/MQTT live, aucune modification de `src/`, `ha/v2/`,
  `webflash-esp32dev/`, aucun flash/NVS/suppression (INV-11).
- M6 (décommission v2/legacy) est **préparé hors ligne uniquement** (docs +
  outils + tests) et non exécuté dans cette release ; aucun clear de topics,
  aucune suppression d'entité/helper/script/automatisation/dashboard, aucun
  flash/NVS.

## [0.4.1] - 2026-12-26

### Corrigé

- Conformité hassfest/HACS : dépendance `http` déclarée, traductions sans balise HTML, icône brand dans `custom_components/edilkamin_heat/brand/icon.png`.
- CI : jobs Python 3.14.2 sur `ubuntu-24.04` (version disponible).

## [0.4.2] - 2026-12-26

### Corrigé

- Callbacks MQTT (coordinateur et probe config flow) marqués `@callback` : exécution sur la boucle événementielle HA 2026.12, plus d'appels `async_write_ha_state`/`async_create_task` depuis un `SyncWorker` (cause des entités non créées / erreurs thread-safety).

## [0.5.2] - 2026-12-26

### Corrigé

- Message parent « chauffage arrêté » adouci et factuel : suppression de « Il ne redémarre pas tout seul » (faux si le chrono du poêle est actif) et de l'injonction ; « Vous pouvez le rallumer avec la télécommande. »
- Anglais aligné (« You can turn it back on with the remote control. »).

## [0.6.1] - 2027-01-02

### Corrigé

- `binary_sensor.safe_active` ne compte plus `failsafe:uncertain` / `failsafe:alarm` comme safe (cohérent avec le snapshot coordinator) : le panneau parent n'affiche plus à tort « Le chauffage s'est arrêté » quand l'état est seulement incertain.

## [Unreleased]

### Ajouté

- **UI kit Home Assistant (E04-UIKIT, rétrofit M1–M2 inclus)** : panneaux
  parent et admin reconstruits sur les éléments natifs HA 2026.12 (`ha-card`
  + `.card-content`/`header`, `ha-icon` MDI sans emoji, `ha-button`
  `variant`/`appearance`/`size`/`disabled`, `ha-alert`, `ha-dialog` de
  confirmation 2 temps avec `slot="primaryAction"`/`"secondaryAction"` et
  événement `closed`, `ha-form` admin, `ha-selector` parent), tokens `--ha-*`
  avec replis sûrs, zéro couleur hexadécimale dans le JS, CSS réduit à la mise
  en page, accessibilité parent conservée (texte ≥ 20 px, cibles ≥ 56 px, une
  colonne, `role=status`/`aria-live`). Graphiques natifs via
  `window.loadCardHelpers().createCardElement` : `sensor` sparkline et `gauge`
  côté parent, `gauge`/`history-graph`/sparkline côté admin Diagnostic,
  conteneurs `data-native-card` montés par `appendChild`, `card.hass` mis à
  jour, sélection stricte `attributes.bridge_id === bridge` configuré, repli
  `ha-alert` traduit si helpers/entités indisponibles. Documentation
  `docs/UI_KIT.md` + README (composants, cartes, tokens, limites : panneau
  custom ≠ dashboard Lovelace, `ha-*` non API promise, validation visuelle HA
  2026.12.3 requise, pas de plugin externe/HACS/CDN).
- **Persistance du verrou incertain (revue sécurité P1-04)** :
  `CommandGateway.export_state()` / `restore_state()` purs (restaure
  strictement `uncertain_locked is True`, ne restaure ni ne rejoue aucune
  commande, n'appelle jamais le publisher) et callback `state_listener`
  notifié sur changement (timeout/incertain firmware → `True`, stop/reprise
  confirmés → `False`). Glue HA : `Store` par pont
  (`edilkamin_heat.<bridge>.command`, version 1), chargement best effort au
  setup avant exposition runtime, sauvegarde asynchrone sur changement,
  flush/annulation propre à l'unload, indépendant de l'option alerts ;
  diagnostics `commands.persisted` / `commands.uncertain_state_store`.
- Chaînes FR/EN paritaires ajoutées dans `ui_strings.py` (graphiques,
  dialogues/conséquences de confirmation, formulaires admin cause/autorité/
  epoch, aides) et copie fidèle embarquée dans les JS.

## [0.4.0] — 2026-12-26 — M4 éditeur de planning admin, verrouillé hors ligne (0 publish)

### Ajouté

- `schedule.py` pur (sans Home Assistant, Python ≥ 3.9) : `ScheduleSlot`/
  `Schedule` gelés, `parse_time`/`format_time`, DST 02:00–02:59, ignition
  04:00–12:00, `parse_schedule` miroir strict `ScheduleModel::parse+validate`
  (tokens firmware exacts), `validate_publication` (règles produit 17–23 °C
  par pas de 1 °C, `temperature_range`/`temperature_step`, `outside: eco`
  uniquement), canonique compact 203 octets et CRC32 `c32cac64` par défaut
  (`c32cac64` vérifié), `from_mapping`, `extract_schedule_state` (hash
  vérifié), `diff_schedules`, `preview_24h`, `summarize`,
  `export_draft_state`/`restore_draft_state` stricts, `draft_diverges`,
  `schedule_publish_outcome` (fraîcheur `at` ≥ sent-5 s, hash status/état,
  canonique état, `rejected:*` jamais succès), messages de refus FR/EN
  fidèles v2 `planning_publier.json`.
- Gates/flags M4 : `GateStatus.m4_planning_ready()` = gates M3 +
  `m4_planning_validated` ; `m4_unlocked_gates()` réservé aux tests ;
  `admin_planning` refusé `capability_locked_until_m3:admin_planning` sans M3,
  `capability_locked_until_m4:admin_planning` avec M3 seules, accepté et
  reflété par `from_options` uniquement avec gates M4 ; live
  `locked_gates()` inchangé (`admin_planning` clampé faux).
- `gateway.py` : `GatewayResult.schedule_hash`,
  `schedule_confirmation_timeout_s=45.0`, `publish_schedule` derrière toutes
  les gardes (admin serveur, `confirmed=true`, observe, gates M3 puis M4, flag
  `admin_planning`, params `schedule` unique, autorité esp/shadow/ha,
  vol/`planner_busy` `applying:*`, maintenance/safe/alarme/incertain/suspendu/
  failsafe, pont hors ligne/état périmé/poêle injoignable), une seule
  publication `schedule/set` canonique ≤1536 o (`qos=0`, `retain=False`),
  confirmation corrélée 45 s (`schedule_publish_outcome`), `rejected:*` mappé
  jamais succès sans verrou ajouté, timeout `uncertain_timeout` verrouillé
  sans retry, journal/récent sans payload brut (+ hash/payload_bytes bornés).
- `command_services.py`/`const.py`/`services.yaml`/`translations` :
  `publish_schedule` réécrit (admin strict, `confirmed`, `schedule`/`draft`
  optionnel sinon brouillon courant, `command_refused:no_schedule_draft`,
  succès `on_schedule_published` + événement `schedule_published`, refus/rejet/
  timeout `command_refused:<reason>` + événement, 0 retry) ; nouveaux services
  locaux admin 0 publish `schedule_save_draft` (validation
  `command_refused:invalid_schedule:<token>`, observe/shadow OK) et
  `adopt_schedule` (lit `schedule/state` ESP, refuse
  `command_refused:schedule_state_invalid`, observe/shadow OK), multi-pont
  explicite (`config_entry_id` requis dès 2 ponts). Allowlist 23 services mise
  à jour (`M4_SERVICES`, `ALL_SERVICES`).
- `coordinator.py`/`__init__.py` : brouillon par pont persisté
  `edilkamin_heat.<bridge>.schedule_draft` via `Store` v1
  (`async_load_schedule_draft`, `async_save_schedule_draft`,
  `async_adopt_schedule`, `on_schedule_published`, `async_flush_schedule_draft`,
  tâches en attente suivies, invalide ignoré + journal, best effort sans
  blocage, jamais de publish/rejeu) ; `command_snapshot()` expose
  `schedule_status`, `schedule_state`, `schedule_hash` ; divergence
  brouillon/ESP ; `_build_snapshot` attributs brouillon ; chargement au setup
  et flush à l'unload. Entités lecture seule : `draft_divergent` câblé
  (`draft_available`, `draft_hash`, `esp_hash`, `draft_updated_at`,
  `draft_applied`, `reason`) et `schedule_hash` enrichi (`schedule`, `draft`,
  `draft_hash`, `draft_divergent`). Aucune plateforme d'écriture ajoutée.
- Panneau admin `panels.py`/`frontend/edilkamin-admin-panel.js`/`ui_strings.py` :
  config 5 clés strict `is True` (`admin_planning_enabled`), activation runtime
  uniquement gates M4 + flag + `observe=false` ; onglet Planning éditeur UI kit
  HA (`ha-card`, `ha-icon`, `ha-button`, `ha-alert`, `ha-dialog`, `ha-form`,
  `ha-selector`, `ha-selector` time/number 17–23 pas 1 °C), aperçu 24 h, diff
  ESP→brouillon, validation live (DST 02:00–02:59, chevauchement, trou
  autorisé, `jour.start` 04:00–12:00, 17–23 pas 1, outside eco), bannière
  « Modifications non appliquées », boutons Enregistrer le brouillon / Adopter
  le poêle / Publier, confirmations `ha-dialog` 2 temps (conséquence explicite :
  une seule publication, ancien programme conservé en cas de refus/timeout,
  aucun renvoi automatique), Publier désactivé + explication si
  `admin_planning_enabled !== true`, messages succès/refus mappés FR/EN ;
  allowlist JS admin étendue (`publish_schedule`, `schedule_save_draft`,
  `adopt_schedule`) uniquement dans `_invokeService`. Chaînes FR/EN paritaires
  `ui_strings.py` ↔ JS.
- Diagnostics : section `schedule` (ESP valid/hash/accepted_at, statut borné,
  brouillon hash/source/applied/diverges/persisted, verrou M4
  `m4_planning_validated`/`m4_ready`/`admin_planning`/`lock_reason`/
  `publish_timeout_s`), `locked_capabilities` M3 conservé + raisons M4,
  caviardage/bornes 32768 conservés, aucun payload brut.

### Modifié / Sécurité

- Version `0.4.0`, phase `M4-locked-offline`.
- **Live strictement verrouillé hors ligne** : gates `locked_gates()` non
  configurables, `observe=True`, `admin_planning` clampé faux, publisher live
  `_m0_publish_disabled` qui lève ; **0 publish garanti**.
- **Cutover/rollback M4 (E08-S2)** documentés dans `docs/M4_CUTOVER.md` et le
  README : couper `chauffage_planning_publication` et
  `chauffage_planning_comparer` v2, vérifier `input_boolean.planning_esp_actif`,
  backups ciblés, A/B payload/CRC dry-run (par défaut 203 octets `c32cac64`),
  canary admin, audit broker 1 publish, rollback désactivation d'entrée (ESP
  autonome), aucune publication automatique au boot.
- Aucune modification de `src/`, `ha/v2/`, `webflash-esp32dev/`, aucun réseau,
  aucun second écrivain, aucune plateforme d'écriture.

## [0.3.0] — 2026-12-26 — M3 actions codées derrière flags/gates, verrouillées hors ligne (0 publish)

### Ajouté

- `gates.py` pur : `GateStatus` figé (L0, P0 fermés, G-S1, G-S2, G-S3a, G-S3,
  gates de contrat manuel/programme/reset, M4), `locked_gates()`,
  `m3_unlocked_gates()` (tests uniquement), `auto_ignite_gates_ready()`
  toujours faux, `gate_status_from_mapping` strict booléens.
- `flags.py` : signatures rétrocompatibles `validate_flags(mapping, gates=None)`
  et `from_options(mapping, gates=None)`. Gates verrouillées en live :
  `observe=True`, flags actifs faux, `auto_ignite=False` forcé. Gates M3
  simulées : `parent_actions`/`safe_reset_admin`/`observe=False` acceptés,
  `admin_planning` refusé `capability_locked_until_m4:admin_planning`,
  `deadman` et `auto_ignite` toujours refusés.
- `commands.py` pur : rôles, catalogue d'actions, IDs uniques
  `ord-YYYYMMDDTHHMMSS-NNN`, validation de consigne 17–23 °C (170–230
  dixièmes), builders JSON canoniques bornés override/authority/time
  (`auto_ignite:true` et `ha` impossibles), règles de confirmation 2 temps,
  modèle de mode manuel pur, corrélation de confirmation fraîche par id/at.
- `gateway.py` : `CommandGateway.async_execute` — gardes rôle/flags/gates/
  autorité/params/extensions/vol/confirmations/états pont-safe-alarme-
  incertain-suspendu-failsafe/heure/planning, publication unique
  (`qos=0, retain=False`), attente de confirmation bornée avec horloge et
  sleep injectables, timeout `uncertain_timeout` verrouillé sans retry,
  rejets firmware jamais transformés en succès, journal borné 200 et
  `recent_commands` borné 50 sans payload brut. `async_send` M0 inchangé.
- `command_services.py` : 19 services M3 parent/admin avec autorisation
  serveur stricte (`context.user_id` + `is_admin`), ciblage multi-pont
  explicite (`config_entry_id` requis dès 2 ponts), résolution de rôle jamais
  issue des données, appels uniques au gateway, journal d'audit.
- `coordinator.command_snapshot()` : snapshot pur (autorité, états retenus,
  fraîcheur, safe/alarme/incertain, heure/planning, commande en vol), sans
  secret.
- Panneaux parent/admin gatés par `parent_actions_enabled`/
  `admin_actions_enabled` (faux par défaut en live), confirmations 2 temps
  inline, feedback parent sans jargon, allowlist JS stricte
  `hass.callService("edilkamin_heat", ...)`, mentions FR/EN paritaires.
- Diagnostics : sections `commands`, `gates`, `capabilities`, `safe_active`,
  `maintenance`, compteurs `double_writer_count`/`uncertain_locked`, redaction
  et bornage conservés.

### Sécurité / limites

- **Live M3 verrouillé hors ligne** : `gates=locked_gates()` non
  configurable par options, `flags.observe=True`, capacités M3 clampées
  `False`, publisher live `_m0_publish_disabled` qui lève ⇒ **0 publish
  garanti**.
- Extensions `manual`/`program_on`/`program_off`/`reset_alarm` refusées avant
  tout publish (`*_contract_unavailable`) tant que les gates de contrat
  firmware sont fausses (jamais en live).
- Aucune plateforme d'écriture, aucun réseau, aucun second écrivain.

## [0.2.0] — 2026-12-26 — M1–M2 observation enrichie (alertes, panneaux, repairs, 0 publish)

### Ajouté

- Module pur `alerts.py` : 11 règles P1/P2, `AlertEvent`, `AlertEngine`
  (`evaluate` tri-état, délais, cooldown 30–60 min, `acknowledge` sans reset,
  maintenance P2 seulement, preuve d'âge au redémarrage, dédup `boot_count`,
  messages admin + 2 messages parent canoniques sans jargon, `active_alerts`,
  `active_summary`).
- Intégration alertes au coordinateur : évaluation sur message MQTT, tick
  périodique, setup et `EVENT_HOMEASSISTANT_STARTED` ; `persistent_notification`
  à id stable avec lien panneau admin, suppression à résolution saine ; 0 push
  en `observe` ; journal borné. Entités `binary_sensor.alert_active`,
  `binary_sensor.alert_p1_active`, `sensor.active_alerts` (diagnostic).
- Service admin local `edilkamin_heat.acknowledge_alert` (contrôle serveur
  `context.user_id`+`is_admin`, refus système/non-admin/clé inconnue, 0 publish).
- Module pur `ui_strings.py` (FR/EN parité stricte, garde anti-jargon
  `parent_text_violations()`, messages canoniques) aligné avec les panneaux.
- Panneaux intégrés lecture seule `frontend/edilkamin-parent-panel.js`
  (non-admin, une colonne, accessibilité, actions désactivées avec
  « Indisponible — utilisez la télécommande ») et
  `frontend/edilkamin-admin-panel.js` (require_admin, Diagnostic / Planning /
  Sécurité, `auto_ignite` verrouillé avec raison, lien diagnostics) enregistrés
  via `panel_custom` + static path (`panels.py`), désenregistrés à l'unload.
- Module `repairs.py` : décisions pures + glue `issue_registry` idempotente
  (firmware < minimum, contrat incompatible, horloge invalide persistante,
  erreur setup, conflit discovery en information).
- Flags M1–M2 : `alerts` capacité d'observation acceptée ; capacités actives
  (`parent_actions`, `admin_planning`, `safe_reset_admin`) refusées
  `capability_locked_until_m3:<key>` ; `auto_ignite_locked`/`observe_locked`
  conservés.
- Options : seuil pièce froide ; diagnostics enrichis (état alertes, verrous
  M3/M4, compteurs) sans secret.

### Modifié

- `INTEGRATION_VERSION`/manifest `0.2.0`, traductions FR/EN complètes et
  paritaires (`services`, `issues`, nouvelles entités/options), `services.yaml`.
- Attribut `edilkamin_key` ajouté aux entités pour la résolution par les
  panneaux (aucune régression des entités M0).

### Hors périmètre / décision

- **Dead-man hors périmètre M1–M2 (décision utilisateur, réévaluation
  ultérieure)** : pas de module, pas d'option d'URL, pas d'entité, aucune
  requête réseau. Flag `deadman` conservé à `False` forcé et refusé
  (`capability_deferred_deadman`).

### Sécurité

- 0 publication MQTT, 0 push notify en `observe`, 0 action chauffage, autorité
  `shadow` inchangée, `observe=True`/`auto_ignite=False` forcés, aucune
  plateforme d'écriture.

## [0.1.0] — 2026-12-26 — M0 observation (lecture seule, 0 publish)

### Ajouté

- Socle d'intégration custom `edilkamin_heat` conforme HA 2026.12.3 /
  Marketplace (`manifest.json`, `hacs.json`, `brand/icon.png`, traductions
  FR/EN, workflows `tests`, `hassfest`, `hacs/action`).
- Module pur `protocol.py` : contrat MQTT (18 topics d'état, 4 topics de
  commande), `parse_message` tolérant (JSON vs token), bornes de payload
  (1536/256/96/64 o, epoch simple 16 o), timestamps ISO à offset obligatoire,
  fraîcheur avec horloge injectée.
- Module pur `flags.py` : `CapabilityFlags` (défauts sûrs), `from_options`
  (observe forcé vrai, auto_ignite forcé faux), `validate_flags` (refuse les
  capacités hors M0 et `auto_ignite=true`).
- Module pur `gateway.py` : `CommandGateway` à publisher injecté, refus typés
  `observe_read_only`, `shadow_read_only`, `authority_ha`, `authority_not_esp`,
  `auto_ignite_locked`, `empty_payload`, `payload_too_large`, `unknown_command`,
  compteurs `publishes`/`refused`, journal borné 200, zéro retry.
- Module pur `redaction.py` : caviardage récursif sans mutation.
- `coordinator.py` : `RawStateStore` par pont, coordinateur push abonné via
  `homeassistant.components.mqtt.async_subscribe` uniquement, fraîcheur, journal
  anneau 200, transitions pont sans spam, silence en shadow.
- Config flow (Probatio si disponible, sinon voluptuous compatible), test en
  lecture seule 10 s (0 publish), création en attente si pont hors ligne,
  aborts `mqtt_required`/`already_configured`/`unsupported_firmware`/
  `cannot_connect`, options avec `OptionsFlowWithReload` sans listener,
  reconfiguration avec revalidation lecture seule.
- Entités lecture seule (capteurs, binaires), device `DeviceInfo` dataclass,
  unique_ids `edilkamin_heat_<bridge>_<key>`, switch « Mode observation »
  verrouillé M0, service admin local `set_capability_flags` (0 publish).
- Diagnostics caviardés et bornés (entrée + device).
- Documentation : README, SECURITY, `docs/entity-mapping.md`.

### Sécurité

- Mode observation forcé, aucune publication MQTT atteignable, `auto_ignite`
  verrouillé, aucune plateforme d'écriture (`climate`, `number`, `time`,
  `select`, `button` absents).
- Prérequis firmware RC1f, gates `L0`/`G-S1`/`G-S2`/`G-S3a` non levés,
  contenu communautaire non audité par Home Assistant.
