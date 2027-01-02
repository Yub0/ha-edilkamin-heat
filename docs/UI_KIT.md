# UI kit Home Assistant — panneaux `edilkamin_heat` (v5)

Ce document décrit la refonte UX/UI **v5 / v0.6.0** des panneaux parent et
admin (`frontend/edilkamin-parent-panel.js`, `frontend/edilkamin-admin-panel.js`)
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

## Vues v5

- **Mix (accueil parent)** : thermostat à cadran borné 270° (`− 20° +`),
  `Plus chaud 2 h`, `Arrêter` et carte `Programme` **en lecture seule**
  (programme publié : barre 24 h Jour/Nuit, températures et horaires). Le
  cadran suit toujours le **programme publié** (source unique). Le panneau
  parent étant `require_admin=False` et l'allowlist M4 étant strictement
  admin, l'édition du brouillon et la publication vivent dans l'onglet
  `Planning` du panneau admin ; le parent n'appelle aucun service de
  planning.
- **Planning (1er niveau, panneau admin)** : deux mondes explicites
  (`Chauffe maintenant` / `Programme`), Nuit liée au Jour, note d'ajustement
  persistante et annulable (`Rétablir`), aperçu 24 h avec repère `Maintenant`
  et fantôme du programme publié, brouillon local (`Annuler les
  modifications`, `Reprendre le programme du poêle`), erreurs honnêtes et
  machine de publication réelle.
- **Thermostat (parent)** : même cadran que Mix, `−` / `+`,
  `Confort` / `Éco`, `Plus chaud 2 h`, carte `Programme`, `Options` repliées
  (graphique 24 h natif monté au premier dépliage, `Grand confort` local ;
  le mode manuel reste totalement absent tant que le contrat d'extension
  n'est pas validé).
- **Admin** : `Diagnostic`, `Planning` (même éditeur + différences, règles,
  détails techniques) et `Sécurité` (capacités, actions regroupées, horloge
  avec aperçu de date, maintenance). Autorité, connectivité et verrous sont
  partagés avec le parent.

## États produit (chargement, connectivité, observation, confort, mur)

- **Chargement initial** : coquille squelette, aucun chiffre, aucun bouton,
  `aria-busy`, étapes annoncées (`Connexion au chauffage…`, `Lecture du
  programme du poêle…`, `Synchronisation de l'état…`). **Démarrage
  impossible** : message persistant + `Réessayer`.
- **Connectivité partagée parent / Planning / Admin** : `Hors-ligne` (pont),
  `Poêle injoignable` (pont en ligne, poêle muet), `Périmé`. En Planning, le
  brouillon local reste modifiable et `Publier` est désactivé avec un motif
  exact (`Publication impossible hors-ligne. Votre brouillon est conservé.`
  / `Publication impossible : les informations ne sont pas à jour.`). Admin
  reflète Pont / Poêle / Informations sans changer de scénario.
- **Affichage seul / Observation** : parent (Mix et Thermostat) : pastille
  `Affichage seul`, aucune commande (même pas grisée), programme consultable
  en lecture. Planning : pastille `Affichage seul · Observation`, brouillon
  local modifiable + `Enregistrer` local, `Publier` désactivé avec motif
  nommant l'observation. Admin : `Observation · aucune commande`,
  `Commandes désactivées` ; toutes les actions admin (y compris le
  rechargement des diagnostics) sont désactivées tant que les flags/gates et
  l'autorité ESP ne sont pas réunis côté serveur.
- **Grand confort** : texte agrandi, cibles élargies (steppers 72 px,
  boutons 68 px), contraste renforcé via les tokens HA. Option locale dans
  `Options` du Thermostat (aucun service appelé), conservée tant que le
  panneau est monté.
- **Tablette / mur** : trame responsive une colonne centrée (max ~680 px),
  grilles adaptatives, cibles ≥ 56 px, aucune barre horizontale sur tablette
  (768×1024, 1024×768) et mobile (390×844, 320×568). Limite honnête : un
  panneau `panel_custom` s'affiche dans la coque Home Assistant (barre
  latérale) ; aucun mode plein viewport/kiosque intégré ni verrouillage
  d'orientation n'est fourni, le zoom navigateur reste disponible.
- **Fraîcheur fail-closed** : aucune valeur périmée ou absente n'est
  présentée comme vraie (`—` / état honnête) ; le panneau Planning ne
  présente jamais de programme par défaut inventé quand `schedule_hash`,
  `schedule` ou `draft` sont absents, invalides ou périmés.

## Composants natifs utilisés

| Élément | Usage dans les panneaux |
|---|---|
| `ha-card` | Conteneur des cartes ; le thème HA porte fond/bordure/rayon (`--ha-card-border-radius`). Aucun fond, bordure ou ombre de carte réinventé. |
| `ha-icon` | Toutes les icônes passent par des icônes MDI (`mdi:fire`, `mdi:alert`, `mdi:power`, `mdi:thermometer`, `mdi:home`, `mdi:shield-search`, `mdi:download`, etc.). Aucun emoji. |
| `ha-button` | Tous les boutons, y compris les onglets admin (`role="tab"`, `aria-selected`, `role="tablist"`/`role="tabpanel"`, roving tabindex) et `aria-pressed` sur `Confort`/`Éco`. Attributs `variant` (`brand`, `neutral`, `danger`, `warning`), `appearance` (`accent`, `filled`, `outlined`, `plain`), `size` (`l`/`xl`), `disabled` natif. Le bouton de confirmation porte le verbe de l'action, jamais un libellé générique. |
| `ha-alert` | Un seul message par incident ou retour d'action ; aucun bandeau permanent. Types sémantiques `error`/`warning`/`info`/`success` ; le retour d'action et la phrase d'état utilisent `role="status"`/`aria-live="polite"`. En état nominal connecté, aucun `ha-alert` permanent. |
| `ha-dialog` | Confirmation 2 temps native (`open`, `header-title`) : titre = question, conséquence courte, actions `slot="primaryAction"` (verbe de l'action) et `slot="secondaryAction"` `Annuler` (`appearance="plain"`). Fermeture via l'événement `closed` : fermer ou Annuler n'appelle aucun service ; seul le bouton d'action appelle le service avec `confirmed: true`. Le DOM n'est pas détruit pendant qu'un dialogue est ouvert. |
| `ha-form` | Formulaires admin : cause de réinitialisation d'alarme (`text`), autorité (`select` `shadow`/`esp`), horodatage de synchronisation (`number` borné 1600000000–4102444800). `hass`, `schema`, `data`, `computeLabel` traduit ; écoute `value-changed` et mémorise la valeur sans aucun appel de service sur simple changement. |
| `ha-selector` | Contrôle non-température : mode hors créneau verrouillé `eco` en admin ; côté parent, température du mode manuel (`number` min 17, max 23, pas 1, unité °C) dans son dialogue dédié. Écoute `value-changed`, valeur conservée, service appelé uniquement après confirmation. Les températures du planning admin utilisent des steppers `−`/`+` (pas de Select température). |
| `ha-expansion-panel` | Sections secondaires repliées par défaut (`header`, `secondary`, `outlined`, `expanded`) : parent `Options` (graphique natif et `Grand confort`) ; admin `Santé du système`, `Graphiques`, `Journal et diagnostics`, `Détails techniques`, `Règles du planning`, `Aperçu 24 h`, `Différences avec le poêle`, `Allumage automatique`, `Publication et journal`. Le contenu n'est pas monté fermé ; l'état replié/déplié (`expanded-changed`) et le focus sont conservés entre deux mises à jour `hass`. Les cartes natives sont montées au **premier dépliage**. |

### Sections repliées et état

- Chaque `ha-expansion-panel` porte un identifiant de section ; le panneau
  mémorise `_expanded` par section et écoute `expanded-changed` au lieu de
  réécrire l'état à chaque rendu.
- Le contenu d'un panneau fermé n'est pas rendu (pas de cartes natives, pas
  de tableaux lourds). Au premier dépliage, les cartes sont montées puis mises
  en cache par signature.
- Les mises à jour `hass` ne détruisent pas le DOM pendant qu'un `ha-dialog`
  ou un formulaire est ouvert et ne referment pas les sections que
  l'utilisateur a dépliées.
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
  reste rendu (confirmation 2 temps en incertain) ; aucun conseil de
  rallumage en sécurité.
- Mode manuel : entrée repliée uniquement si le contrat backend l'autorise ;
  dialogue `Chauffage en continu` avec température 17–23 °C, confirmation 2
  temps, puis `Revenir au programme` comme action primaire.
- Graphiques (`Options`) dans un `ha-expansion-panel` fermé par défaut,
  chargés au premier dépliage.

### Admin : trois onglets et densité

- En-tête compact `Chauffage — Administration` + statut sur une ligne
  (`Observation · aucune commande` ou `Actif · 1 envoi par action confirmée`),
  sans `ha-alert` permanent. Bannière de connectivité partagée
  (`Hors-ligne` / `Poêle injoignable` / `Périmé`).
- Trois onglets clavier `Diagnostic`, `Planning`, `Sécurité` avec les rôles
  ARIA natifs, `aria-selected`, `role="tablist"`/`role="tabpanel"` et roving
  tabindex (flèches, Début, Fin) ; sections secondaires en
  `ha-expansion-panel` repliées par défaut avec un `secondary` résumant la
  valeur.
- Diagnostic : `Alertes actives` (ouverte automatiquement si au moins une
  alerte, sinon ligne discrète `Aucune alerte`), `Santé du système` (Pont,
  Poêle, Informations/Fraîcheur, Horloge, Autorité, Dernier résultat),
  `Graphiques` (24 h, replié), `Journal et diagnostics` (lien de
  téléchargement `/api/diagnostics/config_entry/{entry_id}` encodé, note
  secrets masqués), `Détails techniques` replié (hash, versions, topics/gates,
  identifiants). Les actions admin restent accessibles dans `Sécurité`,
  regroupées en `Urgence` et `Horloge et maintenance`.
- Planning : même éditeur v5 que la maquette sur données réelles
  (`schedule_hash` expose `valid`, `reason`, `accepted_at`, `schedule`,
  `draft`, `draft_hash`, `draft_divergent` ; état = hash ESP ;
  `schedule_status` expose le statut et `reason`/`hash`/`at`) ; deux mondes
  `Chauffe maintenant` / `Programme` ; barre 24 h CSS/HTML sans SVG avec
  repère `Maintenant` et fantôme pointillé du publié ; poignées liées
  `Début du Jour` / `Fin du Jour`, Nuit = complément ; steppers de température
  17–23 °C pas de 1 °C ; validation live honnête (format, DST 02:00–02:59,
  `jour.start` 04:00–12:00, durée nulle, bornes températures) conservant la
  valeur fautive avec `aria-invalid`/`aria-describedby`/`role=alert` et focus
  du premier champ invalide ; erreurs affichées seulement en cas d'erreur.
  Sections repliées `Règles du planning`, `Aperçu 24 h`, `Différences avec le
  poêle`, `Détails techniques` (hash, horodatage Unix secondes, dates).
- Sécurité : `Capacités` (résumé `x actives · y verrouillées`, lignes
  détaillées), `Allumage automatique` replié avec secondary
  `Verrouillé`/`Indisponible` (firmware/U1/preuve/kill-switch/compteur
  ≤1/jour/note M5, **aucun contrôle actif**, jamais `set_auto_ignite` ni
  `auto_ignite: true` dans le JS), `Publication et journal` repliés ; actions
  en deux groupes `Urgence` et `Horloge et maintenance` avec confirmations
  2 temps, actions indisponibles désactivées avec motif court, aperçu de date
  lisible pour l'horloge ; pas d'alertes redondantes.
- Le jargon technique (`planner`, `schedule/state`, `override`, `shadow`,
  `gates`, `hash`, `retry`, `publish`, `U1`, `G-S3a`, identifiants) reste
  cantonné aux sections `Détails techniques`, aux messages d'erreur et au
  journal ; jamais dans les titres, boutons, résumés ou confirmations de
  surface.

### Règles de rédaction

- **Voix / copie** : calme, courte, factuelle, sans peur ni jargon de
  surface ; une action = un verbe ; aucun disclaimer permanent.
- **Silence nominal** : aucun bandeau, aucune alerte, aucun rappel permanent en
  état normal ; le retour d'action est ciblé et éphémère.
- **Incident unique et court** : ce qui se passe puis ce que la personne peut
  faire, une phrase ou deux, ≤ 110 caractères côté parent, sans doublon entre
  état, alerte et rappel. Le contact n'est nommé que s'il est configuré.
- **Télécommande uniquement en incident** : autorisée seulement dans les clés
  `parent.incident.*` et les messages d'incident déclenchés (injoignable,
  sécurité, périmé) ; jamais comme principe permanent. En sécurité, aucun
  conseil de rallumage.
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
- **Copie admin / erreurs** : aucun message brut long ou non borné n'est
  affiché pour les actions admin ; les refus sont mappés vers des messages
  courts et bornés.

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
  tableaux lisibles, trois onglets clavier, focus visible.
- **Contraste AA** en thème clair et sombre via les tokens ; jamais de couleur
  seule (icône + texte + `aria-pressed`/type d'alerte + libellés de la barre
  24 h) ; focus visible.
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
import dynamique. Aucun SVG ni canvas n'est généré par les panneaux (la barre
24 h du planning est en CSS/HTML avec motifs et libellés).

- **Parent** : section repliée `Options` (vue Thermostat) fermée par
  défaut ; au premier dépliage, une zone `sensor` avec `graph: "line"`
  (sparkline 24 h) pour la température de pièce si l'entité numérique du pont
  configuré existe, sinon une `gauge` pour la température voulue, sinon un
  `ha-alert` `info` traduit local au panneau.
- **Admin — onglet Diagnostic** : section `Graphiques` repliée ; au premier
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

## Onglet Planning M4 — éditeur de planning v5 (UI kit natif)

L'onglet Planning du panneau admin (`require_admin=True`) reste construit sur
les composants natifs HA et ne publie rien tant que `admin_planning_enabled`
n'est pas strictement vrai :

- **Formulaires natifs** : champs horaires natifs accessibles (`inputmode`
  numérique, format 24 h, valeur fautive conservée, `aria-invalid`,
  `aria-describedby`, `role=alert`, focus du premier champ invalide) et
  steppers `−`/`+` bornés 17–23 °C pas de 1 °C ; un `ha-selector` natif
  verrouille le mode hors créneau sur `eco`. Les champs admin de sécurité
  utilisent `ha-form` (`hass`, `schema`, `data`, `computeLabel`, `disabled`,
  `value-changed` mémorisé sans aucun appel de service). Les règles détaillées
  vivent dans `Règles du planning` replié.
- **Fail-closed** : le programme publié n'est présenté que si le pont est en
  ligne, que `schedule_hash` est frais (`stale === false` / `fresh === true`
  selon attributs disponibles, conflit périmé/pont hors ligne traité) et que
  `schedule` est valide ; sinon état honnête « programme indisponible » /
  « informations pas à jour » avec valeurs `—`. Aucun programme par défaut
  n'est inventé ; seul un brouillon explicitement local (`draft`) ou des
  données réelles permettent l'édition locale.
- **Aperçu 24 h** : panneau replié ; barre CSS/HTML avec motifs hachures
  (Jour) / points (Nuit), libellés, graduations, repère `Maintenant` et
  fantôme pointillé du programme publié, `role="img"` et `aria-label` ; aucun
  SVG, canvas ni graphique réinventé.
- **Différences avec le poêle** : panneau replié, comparaison structurée
  (créneaux, début/fin, température, fallback, outside) affichée en lignes
  échappées ; `Aucune différence` sinon.
- **Validation live** : format d'heure, bornes DST 02:00–02:59 (raccourcis
  `Choisir 01:59`/`Choisir 03:00`), `jour.start` 04:00–12:00, durée nulle,
  bornes températures 17–23 °C pas de 1 °C ; une erreur n'est affichée que
  lorsqu'elle existe, la valeur fautive reste visible et le premier champ
  invalide reçoit le focus.
- **Brouillon et boutons** : `Enregistrer` (`schedule_save_draft`, local
  0 publish, observe/shadow OK, message `Brouillon enregistré à HH:MM · sur
  cet appareil, pas encore sur le poêle.`), `Reprendre le programme du poêle`
  (`adopt_schedule`, confirmation `ha-dialog` 2 temps, local 0 publish),
  `Publier` (`publish_schedule`, confirmation 2 temps avec récap et
  différences, exige strictement `admin_planning_enabled === true` et des
  données valides/fraîches). En observation : pastille
  `Affichage seul · Observation`, brouillon local modifiable et `Publier`
  désactivé avec motif nommant l'observation. Hors-ligne/périmé : motifs
  exacts et brouillon conservé.
- **Machine de publication réelle** : `Envoi…` (service appelé) → `Attente…`
  (attente de confirmation du poêle, actions verrouillées `aria-busy`,
  anti double-clic) → confirmé (résolution du service) / refusé / délai
  dépassé (mapping erreur/token existant, aucun succès avant confirmation, le
  brouillon est conservé). États `À jour`/`Modifié`/`Brouillon`/`Publié`/
  `Envoi…`/`Attente…`/`Refusé`/`Délai dépassé`.
- **Détails techniques** : replié, hash du brouillon et du poêle, statut,
  raison, dates lisibles et horodatages Unix en secondes.
- **Allowlist JS** : `hass.callService("edilkamin_heat", ...)` étendue admin
  uniquement (`publish_schedule`, `schedule_save_draft`, `adopt_schedule`),
  toujours dans `_invokeService` appelé par le handler `_run` après geste,
  jamais `callWS`/`fetch`/URL externe/import/autre domaine/`role`/
  `auto_ignite:true`.
- **i18n** : chaînes FR/EN paritaires `ui_strings.py` ↔ bloc
  `EDILKAMIN_STRINGS` embarqué, incluant les clés de rejet mappées
  (`admin.planning.reject.*`, messages courts normalisés).

## Sécurité et périmètre inchangés

- Flags `parent_actions_enabled` / `admin_actions_enabled` faux par défaut ;
  actions indisponibles masquées côté parent et jamais activées par défaut
  côté admin. Seule mention parent hors actions : `Affichage seul`.
- Allowlist JS inchangée (9 services admin : `safe`, `reset_alarm`,
  `set_authority`, `sync_time`, `set_maintenance`, `reload_diagnostics`,
  `publish_schedule`, `schedule_save_draft`, `adopt_schedule`) : seul
  `hass.callService("edilkamin_heat", <service allowlist>, payload)` dans les
  handlers d'événements ; jamais `callWS`, `fetch`, URL externe, autre domaine,
  champ `role`, ni `auto_ignite: true` ; `callService` jamais au chargement.
- Confirmations 2 temps conservées (`confirmed: true` uniquement après clic
  sur l'action) ; en incertain/alarme/safe, `stop` reste la seule action
  parent et `stop` en incertain exige la confirmation.
- `auto_ignite` (M5) toujours affiché verrouillé/indisponible, fail-closed
  (aucune capacité annoncée sans preuve fraîche), sans aucun contrôle actif ;
  le panneau admin distingue une capacité active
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
  clair et sombre, y compris Grand confort, tablette et mobile.
- Le panneau parent (`require_admin=False`) ne modifie pas le planning : la
  carte `Programme` est en lecture du programme publié. L'édition du brouillon
  et la publication restent dans l'onglet `Planning` du panneau admin
  (`require_admin=True`, allowlist M4 admin inchangée, gates M4 requises).
- Aucun mode kiosque/plein viewport intégré (limite `panel_custom`) : la mise
  en page tablette/mur est responsive dans la coque Home Assistant ; le zoom
  navigateur et les réglages d'affichage HA restent disponibles.
- `window.loadCardHelpers` est disponible globalement sur les pages HA
  2026.12 ; son absence ou un échec est géré par un repli traduit, mais le
  rendu réel des cartes (`gauge`, `history-graph`, `sensor` sparkline) doit
  être vérifié visuellement sur HA 2026.12.3.
- Si `ha-dialog` n'est pas défini (contexte de test ou frontend plus ancien),
  le contenu reste rendu dans le DOM du panneau (élément inconnu) et les
  boutons d'action/Annuler restent fonctionnels, mais la fermeture par
  Échap/clic extérieur et l'événement `closed` peuvent ne pas se déclencher.
- La maquette v5 est une démonstration locale (données simulées, publication
  simulée) ; le panneau réel garde les états, services et gates/verrous du
  backend (observe, confirmation poêle, allowlist, gates M3/M4/M5). Les
  messages de refus réels sont mappés vers des messages courts bornés.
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
