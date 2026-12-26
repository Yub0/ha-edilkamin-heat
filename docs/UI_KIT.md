# UI kit Home Assistant — panneaux `edilkamin_heat`

Ce document décrit le **rétrofit M1–M2 inclus** des panneaux parent et admin
(`frontend/edilkamin-parent-panel.js`, `frontend/edilkamin-admin-panel.js`)
sur le **Home Assistant UI kit / design system** (cible HA 2026.12) et les
**cartes Lovelace built-in** chargées via l'API officielle
`window.loadCardHelpers()`. Le périmètre reste strictement hors ligne : aucun
plugin externe, aucune dépendance réseau, aucun publish et aucun appel de
service au chargement.

## Composants natifs utilisés

| Élément | Usage dans les panneaux |
|---|---|
| `ha-card` | Conteneur unique des cartes ; titre via l'attribut `header`, contenu dans `.card-content`. Aucun fond/bordure/ombre de carte réinventé ; le thème HA porte la carte. |
| `ha-icon` | Toutes les icônes passent par des icônes MDI (`mdi:fire`, `mdi:alert`, `mdi:power`, `mdi:thermometer`, `mdi:home`, `mdi:phone`, `mdi:shield-search`, `mdi:download`, etc.). Aucun emoji. |
| `ha-button` | Tous les boutons, y compris les onglets admin (`role="tab"`, `aria-selected`, `role="tablist"`/`role="tabpanel"` conservés). Attributs `variant` (`brand`, `neutral`, `danger`, `warning`), `appearance` (`accent`, `filled`, `outlined`, `plain`), `size` (`l`/`xl`), `disabled` natif. `danger` pour Arrêter et Réinitialiser l'alarme ; `plain` pour Annuler. |
| `ha-alert` | Bannières d'état (lecture seule `info`, commandes disponibles `success`), dégradés (`error` sécurité, `warning` injoignable/périmé), notes, feedback d'action (`info`/`success`/`warning`/`error`) et questions de confirmation. Plus de `<p class="note">` custom. |
| `ha-dialog` | Confirmation 2 temps native (`open`, `header-title`) avec conséquence traduite dans un `ha-alert`. Actions `slot="primaryAction"` Confirmer et `slot="secondaryAction"` Annuler (`appearance="plain"`). Fermeture via l'événement `closed` (`addEventListener("closed", ...)`) : fermer ou Annuler n'appelle aucun service ; Confirmer seul appelle le service avec `confirmed: true`. |
| `ha-form` | Formulaires admin : cause de réinitialisation d'alarme (`text`), autorité (`select` `shadow`/`esp`), horodatage de synchronisation (`number` borné 1600000000–4102444800). `hass`, `schema`, `data`, `computeLabel` traduit ; écoute `value-changed` et mémorise la valeur sans aucun appel de service sur simple changement. |
| `ha-selector` | Consigne manuelle parent (`number` min 17, max 23, pas 1, unité °C) ; écoute `value-changed`, valeur conservée, service appelé uniquement au clic sur le bouton puis après confirmation. |

### Tokens de design

Le CSS est réduit à la **mise en page** (une colonne, espacements, grilles).
Les couleurs, rayons, typographies et surfaces viennent des tokens HA avec
repli sûr, sans aucune couleur hexadécimale dans le JS :

- espacement : `--ha-space-*` (repli px) ;
- rayons : `--ha-border-radius-*` / `--ha-card-border-radius` ;
- typographie : `--ha-font-size-*`, `--ha-font-weight-*`, `--ha-line-height-*` ;
- couleurs : `--ha-color-*` (dont `--ha-color-text-primary`/
  `--ha-color-text-secondary`/`--ha-color-border-secondary`), `--primary-color`,
  repli `currentColor` / variables historiques (`--primary-text-color`, etc.) ;
- boutons : `--ha-button-min-height` / `--ha-button-height`.

Accessibilité parent conservée : texte ≥ 20 px (replis px des tokens), cibles
≥ 56 px (repli des boutons et du sélecteur), une seule colonne, contraste AA,
pas de couleur seule (texte + icône + type d'alerte), thème clair/sombre via
les tokens, `role="main"`/`aria-label`, `role="status"`/`aria-live="polite"`,
télécommande rappelée.

## Graphiques / cartes built-in Home Assistant

Les panneaux n'implémentent aucun graphique custom : ils réutilisent les
cartes Lovelace natives via `window.loadCardHelpers()` puis
`helpers.createCardElement(config)` (API frontend officielle disponible
globalement sur les pages HA 2026.12), sans `fetch`, URL externe, CDN ni
import dynamique.

- **Parent** : une zone `sensor` avec `graph: "line"` (sparkline 24 h) pour la
  température de pièce si l'entité numérique du pont configuré existe, sinon
  une `gauge` pour la température voulue, sinon un `ha-alert` `info` traduit.
- **Admin — onglet Diagnostic** : `gauge` température voulue et température de
  pièce disponibles, `sensor` sparkline pièce, `history-graph` 24 h avec les
  températures disponibles. Montage dans des conteneurs dédiés
  `data-native-card` après le render via `appendChild` (jamais `innerHTML`),
  `card.hass = this._hass` et mise à jour à chaque changement de `hass`.

Sélection stricte des entités : état avec `attributes.edilkamin_key` égal à
`room_temperature`/`target_temperature` **et** `attributes.bridge_id`
strictement égal (`===`) au `bridge_id` configuré du panneau — jamais un autre
pont. Les configs utilisent les titres traduits (`ui_strings.py`).

Repli : si aucune entité numérique n'existe ou si `window.loadCardHelpers`
est absent/échoue (tests jsdom, HA ancienne), un `ha-alert` `info` traduit est
affiché dans le conteneur et le render continue sans exception. Les cartes sont
mises en cache par conteneur + signature de config et recréées seulement si
les entités/configs changent.

## Onglet Planning M4 — éditeur de planning (UI kit natif)

L'onglet Planning du panneau admin (`require_admin=True`) reste construit sur
les composants natifs HA et ne publie rien tant que `admin_planning_enabled`
n'est pas strictement vrai :

- **Formulaires natifs** : `ha-form` pour les créneaux Jour/Nuit et la
  température hors créneau, avec `ha-selector` intégrés de type `time` pour les
  heures et `number` borné `min: 17`, `max: 23`, `step: 1`, unité °C ; un
  `ha-selector` natif explicite verrouille le mode hors créneau sur `eco`. La
  valeur est mémorisée sur `value-changed`, sans aucun appel de service au
  changement.
- **Aperçu 24 h** : segments contigus générés côté client (jour/nuit/fallback,
  bornes horaires et température) dans un tableau natif thémé, sans SVG,
  canvas ni graphique réinventé.
- **Diff ESP → brouillon** : comparaison structurée (créneaux, début/fin,
  température, fallback, outside) affichée en lignes `_row` échappées ; bannière
  `ha-alert` « Modifications non appliquées » si le brouillon diffère du poêle.
- **Validation live** : messages `ha-alert` `error` pour format d'heure,
  bornes DST 02:00–02:59 (avertissement dédié), chevauchement, durée nulle,
  `jour.start` hors 04:00–12:00, température hors 17–23 °C ou hors pas de
  1 °C, outside eco ; le trou est autorisé et expliqué (température fallback).
- **Boutons** : `ha-button` « Enregistrer le brouillon »
  (`schedule_save_draft`, local 0 publish, observe/shadow OK), « Adopter le
  poêle » (`adopt_schedule`, confirmation `ha-dialog` 2 temps, local 0
  publish), « Publier » (`publish_schedule`, `ha-dialog` 2 temps avec
  conséquence explicite : une seule publication, ancien programme conservé en
  cas de refus/timeout, aucun renvoi automatique). « Publier » est désactivé
  avec `ha-alert` d'explication si `admin_planning_enabled !== true`.
- **Allowlist JS** : `hass.callService("edilkamin_heat", ...)` étendue admin
  uniquement (`publish_schedule`, `schedule_save_draft`, `adopt_schedule`),
  toujours dans `_invokeService` appelé par le handler après geste, jamais
  `callWS`/`fetch`/URL externe/import/autre domaine/`role`/`auto_ignite:true`.
- **i18n** : chaînes FR/EN paritaires `ui_strings.py` ↔ bloc
  `EDILKAMIN_STRINGS` embarqué, incluant les clés de rejet mappées
  (`admin.planning.reject.*`) et les messages « Non confirmé — le poêle garde
  l'ancien programme ».

## M5 / consolidation phase 2 (état-aware, verrous honnêtes)

- **Parent état-aware** : en incertain/alarme/safe, seul **Arrêter** est rendu
  (confirmation 2 temps en incertain) ; en périmé/hors-ligne (y compris LWT
  `OFFLINE` + heartbeat récent), toutes les actions non-stop sont désactivées
  avec « Indisponible — utilisez la télécommande » et Arrêter reste
  actionnable si le pont est en ligne ; les valeurs cible **et** pièce sont
  masquées (« Information pas à jour ») si `valuesFresh` est faux ou si le
  capteur pièce est `unknown/unavailable`/périmé ; les extensions contrat
  (`set_manual`, `enable_program`, `disable_program`) restent désactivées avec
  raison ; le contact parent configuré (`parent_contact`) remplace le
  placeholder dans le rappel, sinon repli télécommande.
- **Admin dynamique** : le bandeau d'en-tête, le titre Sécurité, la ligne
  Publication et la liste des capacités dépendent de l'état runtime effectif
  (`admin_actions_enabled`, `admin_planning_enabled`, `auto_ignite` effectif) :
  « capacité active — 1 seule publication par action confirmée, aucun retry »
  si actif, « Lecture seule / 0 publish garanti » uniquement en live verrouillé ;
  une capacité active n'est plus listée verrouillée. La fraîcheur diagnostic
  n'affiche « Oui » que si `stale === false` ou `fresh === true` explicite
  (sinon inconnu/non frais). La maintenance affiche l'état réel
  (`binary_sensor.maintenance`, faux en live verrouillé).
- **Auto-ignite M5** : toujours verrouillé en live, raison lisible, capacité/U1
  avec preuve de diagnostic fraîche, kill-switch affiché avec état exact
  (« demandes futures bloquées ; firmware encore à confirmer » ou « firmware
  confirmé faux »), firmware actuel vs effectif séparés, aucun contrôle actif
  ni appel JS `set_auto_ignite`/`auto_ignite:true` (allowlist inchangée).
- **i18n** : titres de panneaux latéraux localisés selon la langue HA,
  raison du switch observation localisée, titres/messages admin d'alertes FR/EN.

## Sécurité et périmètre inchangés

- Flags `parent_actions_enabled` / `admin_actions_enabled` faux par défaut ;
  boutons désactivés avec « Indisponible — utilisez la télécommande » ou
  verrouillé tant que le runtime ne les active pas.
- Allowlist JS inchangée : seul
  `hass.callService("edilkamin_heat", <service allowlist>, payload)` dans les
  handlers d'événements ; jamais `callWS`, `fetch`, URL externe, autre domaine,
  champ `role`, ni `auto_ignite: true` ; `callService` jamais au chargement.
- `auto_ignite` affiché verrouillé avec raison, sans aucun contrôle actif ;
  planning M4 verrouillé ; panneau admin `require_admin=True` conservé dans
  `panels.py`.
- Chaînes FR/EN paritaires dans `ui_strings.py`, copie fidèle embarquée dans
  chaque JS (parent = uniquement les clés `parent.*`, admin = uniquement
  `admin.*`), zéro jargon parent (`parent_text_violations() == []`).

## Limites honnêtes

- Un panneau custom `panel_custom` **n'est pas** un dashboard Lovelace : la
  page n'est pas un tableau de bord éditable et les cartes natives y sont
  montées manuellement via `createCardElement` (pas de YAML Lovelace).
- Les éléments `ha-*` (`ha-card`, `ha-icon`, `ha-button`, `ha-alert`,
  `ha-dialog`, `ha-form`, `ha-selector`) sont fournis par le frontend Home
  Assistant ; ce ne sont **pas** des API publiques promises (voir la
  documentation contributeurs HA). Une évolution frontend peut faire évoluer
  leurs propriétés/slots. Les tests locaux sont statiques ; une validation
  visuelle sur HA 2026.12.3 (CI/HA) reste requise.
- `window.loadCardHelpers` est disponible globalement sur les pages HA
  2026.12 ; son absence ou un échec est géré par un repli traduit, mais le
  rendu réel des cartes (`gauge`, `history-graph`, `sensor` sparkline) doit
  être vérifié visuellement sur HA 2026.12.3.
- Si `ha-dialog` n'est pas défini (contexte de test ou frontend plus ancien),
  le contenu reste rendu dans le DOM du panneau (élément inconnu) et les
  boutons Confirmer/Annuler restent fonctionnels, mais la fermeture par
  Échap/clic extérieur et l'événement `closed` peuvent ne pas se déclencher.
- Aucun plugin externe (Mushroom, card-mod, HACS dépendance frontend), aucun
  thème externe, aucun CDN, aucune requête réseau ; fallback si entité
  `unavailable`/`unknown` ou absente. Aucune action n'est activée par défaut.

## Références consultées (HA 2026.12)

- https://contributors.home-assistant.io/frontend/custom-ui/panel
- https://contributors.home-assistant.io/frontend/architecture/components
- https://contributors.home-assistant.io/design/components/alert
- https://contributors.home-assistant.io/design/components/button
- https://contributors.home-assistant.io/design/components/dialog
- https://contributors.home-assistant.io/design/components/form
- https://contributors.home-assistant.io/design/components/selector
- https://contributors.home-assistant.io/frontend/architecture/theming
- https://developers.home-assistant.io/docs/frontend/custom-ui/custom-card#card-helpers
- https://www.home-assistant.io/dashboards/gauge/
- https://www.home-assistant.io/dashboards/history-graph/
- https://www.home-assistant.io/dashboards/statistics-graph/
- https://developers.home-assistant.io/blog/2026/11/25/frontend-component-updates-2026.12/
