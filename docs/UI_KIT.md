# UI kit Home Assistant — panneaux `edilkamin_heat`

Ce document décrit la refonte UX/UI **v0.5.1** des panneaux parent et admin
(`frontend/edilkamin-parent-panel.js`, `frontend/edilkamin-admin-panel.js`)
sur le **Home Assistant UI kit / design system** (cible HA 2026.12) et les
**cartes Lovelace built-in** chargées via l'API officielle
`window.loadCardHelpers()`. Le périmètre reste strictement hors ligne : aucun
plugin externe, aucune dépendance réseau, aucun publish et aucun appel de
service au chargement.

Principes : **calme par défaut** (aucune alerte en état nominal), une seule
décision dominante par écran, progressivité via sections repliées et
dialogues, honnêteté sans peur (un incident = un message court), même UI kit
mais deux densités (parent / admin), accessibilité native d'abord et sécurité
serveur inchangée.

## Composants natifs utilisés

| Élément | Usage dans les panneaux |
|---|---|
| `ha-card` | Conteneur unique des cartes ; titre via l'attribut `header`, contenu dans `.card-content`. Aucun fond/bordure/ombre de carte réinventé ; le thème HA porte la carte. Carte héros parent : température voulue dominante, stepper `−`/`+`, ligne pièce, phrase d'état. |
| `ha-icon` | Toutes les icônes passent par des icônes MDI (`mdi:fire`, `mdi:alert`, `mdi:power`, `mdi:thermometer`, `mdi:home`, `mdi:phone`, `mdi:shield-search`, `mdi:download`, etc.). Aucun emoji. |
| `ha-button` | Tous les boutons, y compris les onglets admin (`role="tab"`, `aria-selected`, `role="tablist"`/`role="tabpanel"` conservés) et `aria-pressed` sur `Confort`/`Éco`. Attributs `variant` (`brand`, `neutral`, `danger`, `warning`), `appearance` (`accent`, `filled`, `outlined`, `plain`), `size` (`l`/`xl`), `disabled` natif. Le bouton de confirmation porte le verbe de l'action (`Arrêter`, `Plus chaud 2 h`, `Reprendre`, `Chauffer en continu`, `Revenir au programme`), jamais un libellé générique. |
| `ha-alert` | Un seul message par incident ou retour d'action ; aucun bandeau permanent. Types sémantiques `error`/`warning`/`info`/`success` ; le retour d'action et la phrase d'état utilisent `role="status"`/`aria-live="polite"`. En état nominal connecté, aucun `ha-alert`. |
| `ha-dialog` | Confirmation 2 temps native (`open`, `header-title`) : titre = question, une seule conséquence courte, actions `slot="primaryAction"` (verbe de l'action) et `slot="secondaryAction"` `Annuler` (`appearance="plain"`). Fermeture via l'événement `closed` : fermer ou Annuler n'appelle aucun service ; seul le bouton d'action appelle le service avec `confirmed: true`. Le DOM n'est pas détruit pendant qu'un dialogue est ouvert. |
| `ha-form` | Formulaires admin : cause de réinitialisation d'alarme (`text`), autorité (`select` `shadow`/`esp`), horodatage de synchronisation (`number` borné 1600000000–4102444800). `hass`, `schema`, `data`, `computeLabel` traduit ; écoute `value-changed` et mémorise la valeur sans aucun appel de service sur simple changement. |
| `ha-selector` | Température du mode manuel parent (`number` min 17, max 23, pas 1, unité °C) dans son dialogue dédié ; écoute `value-changed`, valeur conservée, service appelé uniquement après confirmation. |
| `ha-expansion-panel` | Sections secondaires repliées par défaut (`header`, `secondary`, `outlined`, `expanded`) : parent `Températures` et entrée `Mode manuel` ; admin `Alertes actives`, `Santé du système`, `Graphiques`, `États bruts et journal`, `Détails techniques`, `Règles du planning`, `Aperçu 24 h`, `Différences avec le poêle`, `Capacités`, `Allumage automatique`, `Publication et journal`. Le contenu n'est pas monté fermé ; l'état replié/déplié (`expanded-changed`) et le focus sont conservés entre deux mises à jour `hass`. Les cartes natives sont montées au premier dépliage. |

### Sections repliées et état

- Chaque `ha-expansion-panel` porte un identifiant de section ; le panneau
  mémorise `_expanded` par section et écoute `expanded-changed` au lieu de
  réécrire l'état à chaque rendu.
- Le contenu d'un panneau fermé n'est pas rendu (pas de cartes natives, pas
  de tableaux lourds). Au premier dépliage, les cartes sont montées puis mises
  en cache par signature.
- Les mises à jour `hass` ne détruisent pas le DOM pendant qu'un `ha-dialog`
  est ouvert et ne referment pas les sections que l'utilisateur a dépliées.
- Le fallback « Graphique indisponible » reste local au panneau replié.

### Parent thermostat épuré

- En-tête minimal `Chauffage` ; mention discrète `Affichage seul` uniquement
  hors actions parent, sans barre de boutons grisés.
- Hiérarchie : température voulue dominante et stepper `−`/`+` (`aria-label`
  « Baisser de 1 °C » / « Monter de 1 °C », bornes 17–23 °C), ligne secondaire
  `Pièce 19,5°`, phrase d'état (`role="status"`, `aria-live="polite"`).
- Sélecteur `Confort` | `Éco` dans `role="group" aria-label="Mode"` avec
  `aria-pressed` ; l'actif ne repose jamais sur la couleur seule.
- Au maximum deux actions principales visibles : `Plus chaud 2 h` (durée
  toujours visible) et `Arrêter`, ou `Reprendre`/`Allumer` et `Plus chaud 2 h`,
  ou `Annuler Plus chaud` et `Arrêter`. Les actions indisponibles sont
  masquées, jamais affichées grisées avec un motif.
- Incidents : un seul message court (`parent.incident.*`) remplace la phrase
  d'état ; la télécommande n'apparaît qu'en incident (`Utilisez la
  télécommande.`) et le contact configuré sous la forme `Ou appelez
  {contact}.` uniquement s'il existe. En sécurité/incertain, seul `Arrêter`
  reste rendu (confirmation 2 temps en incertain).
- Mode manuel : entrée repliée uniquement si le contrat backend l'autorise ;
  dialogue `Chauffage en continu` avec température 17–23 °C, confirmation 2
  temps, puis `Revenir au programme` comme action primaire.
- Graphiques (`Températures`) dans un `ha-expansion-panel` fermé par défaut,
  chargés au premier dépliage.

### Admin : trois onglets et densité

- En-tête compact `Chauffage — Administration` + statut sur une ligne
  (`Observation · lecture seule` ou `Actif · 1 envoi par action confirmée`),
  sans `ha-alert` permanent.
- Trois onglets clavier `Diagnostic`, `Planning`, `Sécurité` avec les rôles
  ARIA natifs ; sections secondaires en `ha-expansion-panel` repliées par
  défaut avec un `secondary` résumant la valeur.
- Diagnostic : `Alertes actives` (ouvert automatiquement si au moins une
  alerte, sinon ligne `Aucune alerte`), `Santé du système`, `Graphiques`,
  `États bruts et journal`, `Détails techniques`. Les actions admin restent
  accessibles en un clic dans `Sécurité`, regroupées en `Urgence` et
  `Horloge et maintenance`.
- Planning : résumé en deux lignes, formulaire visible, `Règles du planning`,
  `Aperçu 24 h`, `Différences avec le poêle` et `Détails techniques` repliés ;
  erreurs de validation seulement en cas d'erreur ; bandeau de divergence
  seulement si le brouillon diffère ; conséquences des actions en `ha-dialog`.
- Sécurité : `Capacités`, `Allumage automatique` et `Publication et journal`
  repliés ; `auto_ignite` reste verrouillé, sans contrôle actif, aucun
  `set_auto_ignite`/`auto_ignite: true` dans le JS.
- Le jargon technique (`planner`, `schedule/state`, `override`, `shadow`,
  `gates`, `hash`, `retry`, `publish`, `U1`, `G-S3a`, identifiants) reste
  cantonné aux sections `Détails techniques`, aux messages d'erreur et au
  journal.

### Règles de rédaction

- **Silence nominal** : aucun bandeau, aucune alerte, aucun rappel permanent en
  état normal ; le retour d'action est ciblé et éphémère.
- **Incident unique et court** : ce qui se passe puis ce que la personne peut
  faire, une phrase ou deux, ≤ 110 caractères côté parent, sans doublon entre
  état, alerte et rappel. Le contact n'est nommé que s'il est configuré.
- **Télécommande uniquement en incident** : autorisée seulement dans les clés
  `parent.incident.*` et les messages d'incident déclenchés (injoignable,
  sécurité, périmé) ; jamais comme principe permanent.
- **Boutons et confirmations** : libellé 1–3 mots, verbe de l'action sur le
  bouton de confirmation, conséquence ≤ 100 caractères, titre du dialogue en
  question.
- **Vocabulaire parent interdit** : jargon technique et identifiants internes
  (liste dans `FORBIDDEN_PARENT_WORDS`), formulations condescendantes ou
  anxiogènes, avertissements permanents de redémarrage, mentions permanentes
  de disponibilité des commandes ou d'absence d'information, et disclaimers
  permanents ; mots d'incident (télécommande, contact, appel) autorisés
  uniquement sous `parent.incident.*` (`INCIDENT_ONLY_PARENT_WORDS`).
  `parent_text_violations()` doit retourner `[]` ; parité FR/EN stricte dans
  `ui_strings.py`.
- **Vocabulaire parent autorisé** : chauffage, arrêté, en marche, plus chaud,
  moins chaud, Confort/Éco, température voulue, pièce, programme, continu,
  télécommande et contact configuré uniquement en incident.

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

### Accessibilité

- **Parent** : texte ≥ 20 px partout (état 24 px, héros ≈ 60 px dérivé de
  `--ha-font-size-5xl`), cibles ≥ 56 px et 64 px pour le stepper et les actions
  principales, une seule colonne sans scroll horizontal sur tablette
  (768×1024) et mobile (390×844), premier écran sans scroll vertical pour
  l'essentiel.
- **Admin** : texte ≥ 16 px (métadonnées 14 px minimum), cibles ≥ 48 px,
  tableaux lisibles, trois onglets clavier.
- **Contraste AA** en thème clair et sombre via les tokens ; jamais de couleur
  seule (icône + texte + `aria-pressed`/type d'alerte) ; focus visible.
- `role="main"`, `aria-label`, `role="status"`/`aria-live="polite"` réservés à
  la phrase d'état et au retour d'action ; pas d'`aria-live` sur la valeur de
  température.
- Dialogues : focus sur `Annuler` ou le titre, `Échap`/clic extérieur ferment
  sans appel de service ; aucune action déclenchée à la fermeture.

## Graphiques / cartes built-in Home Assistant

Les panneaux n'implémentent aucun graphique custom : ils réutilisent les
cartes Lovelace natives via `window.loadCardHelpers()` puis
`helpers.createCardElement(config)` (API frontend officielle disponible
globalement sur les pages HA 2026.12), sans `fetch`, URL externe, CDN ni
import dynamique.

- **Parent** : section repliée `Températures` fermée par défaut ; au premier
  dépliage, une zone `sensor` avec `graph: "line"` (sparkline 24 h) pour la
  température de pièce si l'entité numérique du pont configuré existe, sinon
  une `gauge` pour la température voulue, sinon un `ha-alert` `info` traduit
  local au panneau.
- **Admin — onglet Diagnostic** : sections `Graphiques` repliées ; au premier
  dépliage, `gauge` température voulue et température de pièce disponibles,
  `sensor` sparkline pièce, `history-graph` 24 h avec les températures
  disponibles. Montage dans des conteneurs dédiés `data-native-card` après le
  render via `appendChild` (jamais `innerHTML`), `card.hass = this._hass` et
  mise à jour à chaque changement de `hass`.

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
  changement. Indices de champ courts uniquement ; les règles détaillées vivent
  dans `Règles du planning` replié.
- **Aperçu 24 h** : panneau replié ; segments contigus générés côté client
  (jour/nuit/fallback, bornes horaires et température) dans un tableau natif
  thémé, sans SVG, canvas ni graphique réinventé.
- **Différences avec le poêle** : panneau replié, comparaison structurée
  (créneaux, début/fin, température, fallback, outside) affichée en lignes
  `_row` échappées ; bannière `ha-alert` « Modifications non appliquées »
  uniquement si le brouillon diffère du poêle.
- **Validation live** : messages `ha-alert` `error` pour format d'heure,
  bornes DST 02:00–02:59 (avertissement dédié), chevauchement, durée nulle,
  `jour.start` hors 04:00–12:00, température hors 17–23 °C ou hors pas de
  1 °C, outside eco ; le trou est autorisé et expliqué (température fallback).
- **Boutons** : `ha-button` « Enregistrer le brouillon »
  (`schedule_save_draft`, local 0 publish, observe/shadow OK), « Adopter le
  poêle » (`adopt_schedule`, confirmation `ha-dialog` 2 temps, local 0
  publish), « Publier » (`publish_schedule`, `ha-dialog` 2 temps avec
  conséquence courte : un seul envoi, ancien programme conservé en cas de
  refus/timeout). « Publier » désactivé affiche une ligne discrète
  `Conditions non réunies`, le détail restant dans `Détails techniques`.
- **Allowlist JS** : `hass.callService("edilkamin_heat", ...)` étendue admin
  uniquement (`publish_schedule`, `schedule_save_draft`, `adopt_schedule`),
  toujours dans `_invokeService` appelé par le handler après geste, jamais
  `callWS`/`fetch`/URL externe/import/autre domaine/`role`/`auto_ignite:true`.
- **i18n** : chaînes FR/EN paritaires `ui_strings.py` ↔ bloc
  `EDILKAMIN_STRINGS` embarqué, incluant les clés de rejet mappées
  (`admin.planning.reject.*`, messages courts normalisés) et les messages
  « Non confirmé. Le poêle garde l'ancien programme. ».

## Sécurité et périmètre inchangés

- Flags `parent_actions_enabled` / `admin_actions_enabled` faux par défaut ;
  actions indisponibles masquées côté parent et jamais activées par défaut
  côté admin. Seule mention parent hors actions : `Affichage seul`.
- Allowlist JS inchangée : seul
  `hass.callService("edilkamin_heat", <service allowlist>, payload)` dans les
  handlers d'événements ; jamais `callWS`, `fetch`, URL externe, autre domaine,
  champ `role`, ni `auto_ignite: true` ; `callService` jamais au chargement.
- Confirmations 2 temps conservées (`confirmed: true` uniquement après clic
  sur l'action) ; en incertain/alarme/safe, `stop` reste la seule action
  parent et `stop` en incertain exige la confirmation.
- `auto_ignite` (M5) affiché verrouillé avec raison lisible, sans aucun
  contrôle actif ; le panneau admin distingue une capacité active
  (`admin.security.active_note`) du mode verrouillé ; planning M4 verrouillé ;
  panneau admin `require_admin=True` conservé dans `panels.py` ; 0 publish,
  0 écriture, 0 requête réseau au chargement.
- Fraîcheur fail-closed côté parent : `valuesFresh` exige explicitement
  `stale === false || fresh === true`, un pont en ligne et l'absence
  d'incident ; sinon les valeurs sont masquées (`—` / `Pièce —`) et jamais
  présentées comme vraies.
- Chaînes FR/EN paritaires dans `ui_strings.py`, copie fidèle embarquée dans
  chaque JS (parent = uniquement les clés `parent.*`, admin = uniquement
  `admin.*`), `parent_text_violations() == []` avec interdits globaux et
  interdits hors `parent.incident.*`.

## Limites honnêtes

- Un panneau custom `panel_custom` **n'est pas** un dashboard Lovelace : la
  page n'est pas un tableau de bord éditable et les cartes natives y sont
  montées manuellement via `createCardElement` (pas de YAML Lovelace).
- Les éléments `ha-*` (`ha-card`, `ha-icon`, `ha-button`, `ha-alert`,
  `ha-dialog`, `ha-form`, `ha-selector`, `ha-expansion-panel`) sont fournis
  par le frontend Home Assistant ; ce ne sont **pas des API publiques promises**
  (voir la documentation contributeurs HA). Une évolution frontend peut faire
  évoluer leurs propriétés/slots/événements. Les tests locaux sont statiques ;
  une **validation visuelle** sur HA 2026.12.3 (CI/HA) reste requise, en thème
  clair et sombre.
- `window.loadCardHelpers` est disponible globalement sur les pages HA
  2026.12 ; son absence ou un échec est géré par un repli traduit, mais le
  rendu réel des cartes (`gauge`, `history-graph`, `sensor` sparkline) doit
  être vérifié visuellement sur HA 2026.12.3.
- Si `ha-dialog` n'est pas défini (contexte de test ou frontend plus ancien),
  le contenu reste rendu dans le DOM du panneau (élément inconnu) et les
  boutons d'action/Annuler restent fonctionnels, mais la fermeture par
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
