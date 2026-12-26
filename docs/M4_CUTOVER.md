# Cutover & rollback M4 — éditeur de planning admin (`edilkamin_heat`)

Cette procédure E08-S2 est **documentaire uniquement** : aucune action live
n'est exécutée par l'intégration, aucune publication MQTT n'est déclenchée au
boot, au reload ou à la reconnexion. En l'état, la phase `M4-locked-offline`
reste verrouillée : `gates = locked_gates()`, `observe=true`,
`admin_planning=false` clampé faux et publisher `_m0_publish_disabled` qui
lève. **0 publish garanti.**

## Principes de cohabitation sans double écrivain (INV-10)

- L'ESP32 reste **seul écrivain du poêle** et la vérité `schedule/state`.
- Une seule capacité planning active à la fois : avant toute activation réelle
  de `admin_planning` dans `edilkamin_heat`, couper les capacités HA v2
  homologues. L'intégration n'écrit jamais à la place du firmware et n'active
  rien automatiquement.
- L'intégration M4 ne publie qu'un seul `schedule/set` par action admin
  confirmée (`qos=0`, `retain=False`), sans retry ni rejeu ; le brouillon local
  (`edilkamin_heat.<bridge>.schedule_draft`) n'est **jamais appliqué
  automatiquement**.

## Checklist AVANT activation réelle (hors ligne / fenêtre planifiée)

1. **Backups ciblés** (sauvegarde vérifiée, restauration testée) :
   - configuration Home Assistant : `.storage` pertinent (config entries,
     entités, helpers `input_boolean`/`input_datetime`/`input_number`/
     `input_text`, tableau de bord) ;
   - snapshot des topics MQTT retenus (`schedule/state`, `schedule/status`,
     `authority/state`, `planner/state`, `bridge/*`, discovery legacy) ;
   - `schedule.json` / NVS côté firmware (lecture seule, sans reset NVS) ;
   - build-info / SHA firmware RC1f et notes de mapping `entity_id`.
2. **Couper les capacités v2 homologues** (sans rien supprimer, INV-11) :
   - désactiver l'automatisation `chauffage_planning_publication` ;
   - désactiver l'automatisation/scénario `chauffage_planning_comparer` ;
   - vérifier que `input_boolean.planning_esp_actif` n'est pas utilisé comme
     second écrivain actif et contrôler `input_boolean.planning_diverge`.
3. **Vérifier l'état de sécurité** :
   - autorité retenue `authority/state.mode == esp` ;
   - `auto_ignite == false` (jamais `true` avant M5) ;
   - aucune alarme/safe/failsafe/incertain/suspendu/maintenance ;
   - pont en ligne, heartbeat frais, poêle joignable ;
   - gates M3 (`L0`, `P0 fermés`, `G-S1`, `G-S2`) **et** M4
     (`m4_planning_validated`) réellement levées hors intégration (jamais via
     une option utilisateur : en live `locked_gates()` reste la seule source).
4. **A/B payload / CRC dry-run** (hors ligne, aucun publish) :
   - comparer le payload canonique Python (`build_schedule_payload`) au payload
     firmware/v2 attendu : ordre fixe
     `version,slots[jour,nuit],fallback,outside`, compact ;
   - planning par défaut : **203 octets**, CRC32 **`c32cac64`** ;
   - vérifier les tokens de refus (`overlap`, `boundary_dst_gap`,
     `unsafe_ignition_time`, `temperature_range`, `temperature_step`,
     `outside_mode`) sur des cas DST 02:00–02:59, chevauchement, trou autorisé,
     `jour.start` 04:00–12:00, 17–23 °C pas de 1 °C.
5. **Canary admin** (uniquement après validation des points précédents) :
   - activer l'entrée en observation, puis lever explicitement les gates de
     test hors production selon le runbook sécurité ; activer le flag
     `admin_planning` seulement avec gates M4 simulées/validées ;
   - éditer un brouillon, enregistrer (0 publish), adopter le poêle (0 publish),
     vérifier la divergence brouillon/ESP ;
   - effectuer **une** publication admin confirmée (`confirmed=true`, double
     confirmation UI `ha-dialog` avec conséquence explicite) ;
   - auditer le broker : **1 seul publish** `edilkamin/<bridge>/schedule/set`,
     `qos=0`, `retain=False`, payload 203 octets/`c32cac64` pour le défaut ;
   - vérifier `schedule/status` frais `validated|validated:unchanged`, hash
     identique, `schedule/state` correspondant ; en cas de refus `rejected:*`,
     vérifier le message FR/EN et l'absence de succès ; en cas de timeout 45 s,
     vérifier `uncertain_timeout` verrouillé sans second publish.

## Checklist APRÈS activation réelle

- [ ] Aucun second écrivain : `chauffage_planning_publication` et
      `chauffage_planning_comparer` restent désactivés ; `double_writer_count`
      stable et aucune alerte `suspended:double_writer`.
- [ ] Journal borné (200) / `recent_commands` (50) sans payload brut, seulement
      hash/bytes bornés.
- [ ] Diagnostics : section `schedule` (ESP/statut/brouillon/verrou M4)
      caviardée et bornée 32768, aucun secret.
- [ ] Entrées v2 conservées (aucune suppression avant M6), dashboards v2
      archivés ou masqués.
- [ ] Rollback testé au moins une fois (voir ci-dessous).

## Rollback (désactivation d'entrée = ESP autonome)

1. Désactiver l'entrée `edilkamin_heat` (Paramètres > Appareils et services)
   ou remettre le flag `admin_planning` à `false` (reload d'entrée) ; le
   brouillon local n'est jamais réappliqué et aucune publication n'est émise
   au boot/reload.
2. Vérifier que l'ESP reste autoritaire (`authority/state.mode == esp`,
   planning `schedule/state` inchangé) : le poêle continue de chauffer seul via
   son planning accepté et la télécommande.
3. Réactiver le package HA v2 gelé (dashboards + `chauffage_planning_publication`
   et `chauffage_planning_comparer`) **seulement** si un retour v2 est décidé ;
   ne jamais laisser les deux capacités actives en même temps.
4. Aucun retry/rejeu d'une commande incertaine : si un timeout est survenu, le
   verrou incertain persiste par pont (`edilkamin_heat.<bridge>.command`) ;
   l'admin doit décider explicitement (arrêt/reprise) sans rejeu automatique.
5. Restauration d'un backup HA si nécessaire (recommandation Marketplace) ;
   ne pas flasher ni reset NVS (INV-11).

## Limites

- Aucune étape de cette checklist n'est exécutée par l'intégration en mode
  `M4-locked-offline` ; les tests hors ligne utilisent uniquement un
  `SpyPublisher` mémoire (0 réseau, 0 broker, 0 HA live).
- La validation visuelle HA 2026.12.3 et les tests HA complets restent à faire
  en CI avant toute activation réelle.
