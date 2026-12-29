# Changelog

## 2.6.0 - 2026-12-29

### Nouveautés

- **Une coupure de Météo France ne vide plus la carte** : quand le service ne
  répondait pas, même quelques minutes, tous les capteurs devenaient
  indisponibles, et la carte affichait « Vigilance undefined » sur un seul jour
  vide. Le dernier bulletin reçu reste désormais affiché tant que sa validité
  court, c'est-à-dire jusqu'à la fin de la période « demain ». Une période
  dépassée entre-temps est dite périmée, comme d'habitude. Au-delà, les
  capteurs deviennent indisponibles. Outre-mer, chaque territoire garde son
  dernier bulletin, jusqu'à sa fin de validité ou 24 heures s'il n'en publie
  pas.
- **Nouvel attribut `unreachable_since`** : la date depuis laquelle Météo
  France ne répond plus, vide quand tout va bien. La carte l'affiche en pied :
  « Météo France injoignable depuis 16:31 ». Le journal le dit une fois au
  début de la coupure, et une fois au retour.
- **Un nouvel essai dans les 5 minutes après un échec** : le client HTTP
  ne retente que quelques secondes. Une coupure à peine plus longue, tombée
  au moment d'une mise à jour, faisait attendre la suivante, soit 30 minutes
  avec l'intervalle par défaut. Après un échec, un nouvel essai est tiré à un
  instant aléatoire des 5 minutes qui suivent, et recommencé tant que
  l'échec dure. Le hasard étale les appels de toutes les installations
  tombées en même temps. Rien ne change quand tout va bien, ni pour une clé
  refusée.
- **Un capteur indisponible se lit** : la carte affiche « Vigilance
  Eure-et-Loir Aujourd'hui : indisponible pour le moment » au lieu de
  « Vigilance undefined ». Avec `alert_only`, elle reste masquée : rien de
  connu n'atteint l'orange.

## 2.5.1 — 2026-12-20

### Corrections

- **Une puce ne prend plus deux lignes** ([#5](https://github.com/hacf-fr/meteo_france_vigilance/issues/5)) :
  quand un jour avait plus de puces que l'autre, la puce seule de l'autre
  jour s'étirait jusqu'à la hauteur des siennes. Chaque puce garde
  maintenant sa hauteur, en haut de sa colonne.

## 2.5.0 — 2026-12-17

### Nouveautés

- **Trois territoires de plus** : Saint-Pierre-et-Miquelon, la Polynésie
  française et la Nouvelle-Calédonie, sans clé d'API comme les autres. La
  carte dessine leurs contours ; pour la Polynésie, Tahiti et Moorea en grand
  et un point par île des autres archipels. Leurs phénomènes propres ont leur
  `slug` : `swell` (forte houle), `dangerous_sea` (mer dangereuse à la côte),
  `ice` (verglas). Merci à [Axel Duviella](https://github.com/Axellum), dont
  l'intégration [vigie-api](https://github.com/Axellum/vigie-api) nous a fait
  découvrir ces trois territoires.
- **Correspondance des couleurs dans le README** : un tableau donne, pour
  chaque niveau publié et chaque bassin, son numéro, l'état du capteur et
  `color_native`.
- **Le texte du bulletin outre-mer** : l'attribut `comment` restait vide aux
  Antilles, ce bulletin rangeant son texte autrement que celui de Mayotte. Il
  est lu partout, titres de paragraphe compris.
- **Masquer le titre, écrit dans l'éditeur** ([#4](https://github.com/hacf-fr/meteo_france_vigilance/issues/4)) :
  une espace comme titre le masque, et l'éditeur le dit maintenant sous le
  champ « Titre ». Vider le champ redonne toujours le titre par défaut.
- **L'icône du capteur dès le jaune** ([#4](https://github.com/hacf-fr/meteo_france_vigilance/issues/4)) :
  un capteur jaune affichait le bouclier « rien à signaler ». Il montre
  désormais le phénomène en cause, comme en orange et en rouge. Pour lister
  les phénomènes jaunes, `alerts` gardant l'orange et le rouge, le README
  donne un capteur prêt à copier.

### Changement de comportement

- **La phase de sauvegarde passe au jaune** : après le passage d'un cyclone,
  quand le pire est passé mais qu'il reste des dangers, le même moment donnait
  un état différent selon le territoire. Le gris des Antilles était ramené au
  rouge, et une automatisation « alerte rouge » se déclenchait encore après le
  cyclone ; le bleu-gris de la Réunion et de Mayotte était ramené au vert. Les
  deux sont maintenant jaunes. `color_native` garde `grey` ou `blue_grey`, la
  carte garde leur teinte, et le capteur de phase cyclonique dit toujours
  « Phase de sauvegarde ». Conséquence aux Antilles : `alerts` ne contient plus
  le gris, et une carte en `alert_only` s'efface pendant cette phase.

### Corrections

- **Un niveau inconnu outre-mer se signale** : un phénomène ou un niveau de
  couleur absent des tables s'affichait sans que rien ne dise pourquoi. Comme
  en métropole, un avertissement dans le journal nomme le territoire et le
  numéro publié, une fois par session.
- **« Fortes chaleurs » à la Réunion et à Mayotte** : ce phénomène portait le
  `slug` `unknown` et l'icône d'un phénomène inconnu. Il a maintenant ceux de
  la canicule (`heat`).
- **L'ordre des phénomènes outre-mer** : `phenomena` se triait par numéro de
  couleur, qui outre-mer ne dit pas la gravité. À la Réunion et à Mayotte, un
  phénomène en bleu-gris (phase de sauvegarde) passait devant un rouge, et la
  carte le montrait en premier. Le tri suit désormais la couleur : rouge,
  orange, jaune, vert, puis un niveau inconnu ; à couleur égale, le violet
  passe devant le rouge ordinaire, et la phase de sauvegarde après le jaune.
- **Un département ou un territoire retiré disparaît vraiment** : son appareil
  restait dans Home Assistant après son retrait des options. Seules les zones
  littorales étaient nettoyées. Ceux laissés par d'anciens retraits partent au
  premier démarrage. Le retrait utilise aussi la méthode actuelle de Home
  Assistant, l'ancienne devant cesser de fonctionner en 2027.8.

## 2.4.0 — 2026-12-16

### Nouveautés

- **Une clé refusée dit pourquoi** : au lieu de « Clé refusée par Météo
  France », le formulaire nomme la cause quand la clé la révèle. La clé peut
  être incomplète (coupée au copier-coller), être un token OAuth2 (« Generate
  Token », valable une heure) au lieu d'une API Key, avoir expiré, ou ne pas
  être abonnée à l'API « DonneesPubliquesVigilance ». C'est Météo France qui
  décide : une clé qu'il accepte n'est jamais refusée.
- **Prévenu avant l'expiration de la clé** : trente jours avant que la clé
  n'expire, une réparation l'annonce dans Paramètres > Réparations, avec sa
  date, le temps de la remplacer par « Reconfigurer » avant que les mises à
  jour ne s'arrêtent.
- Une clé collée avec son préfixe « Bearer » est enregistrée sans lui.

### Corrections

- **Des journaux qui disent pourquoi Météo France refuse** : le journal
  n'indiquait que le statut HTTP (« HTTP 401 », « HTTP 500 »), sans dire si
  la clé manquait, était fausse ou expirée, ou si c'était le serveur de
  Météo France qui était en pause. Il donne désormais le code renvoyé par
  Météo France et sa signification, par exemple :
  `HTTP 401, 900901 Invalid Credentials (clé invalide, expirée ou incomplète)`
  ou `HTTP 500, 303001 Runtime Error (serveur Vigilance suspendu par la
  passerelle Météo France)`. Une clé refusée à la saisie est aussi notée dans
  le journal, avec sa raison.
- **Plus d'avertissement `via_device` au démarrage** : Home Assistant
  signalait que l'intégration rattachait ses départements à l'appareil
  « Vigilance Météo France » d'une façon qui cessera de fonctionner en
  2027.8. Le rattachement utilise désormais la nouvelle méthode. L'appareil
  « Vigilance Météo France » est maintenant créé dans tous les cas, même sans
  les cartes nationales ou avec l'outre-mer seul.

### À savoir avant de mettre à jour

- **Home Assistant 2026.8 minimum** (au lieu de 2024.11) : la nouvelle
  méthode de rattachement des appareils n'existe pas avant. Sur une version
  plus ancienne, restez en 2.3.3 ou mettez d'abord Home Assistant à jour.

## 2.3.3 — 2026-11-25

### Corrections

- **Le nom du territoire dans le titre** (outre-mer) : la carte d'un
  territoire s'intitulait « Vigilance VIGI971 » au lieu de « Vigilance
  Guadeloupe ». L'attribut `department_name` du capteur porte de nouveau le
  nom du territoire.
- **Plus de ligne « Demain » vide** (outre-mer) : Météo France ne publie pas
  de vigilance du lendemain pour l'outre-mer, et la carte affichait une ligne
  « Demain » sans rien dedans. Elle n'affiche plus que les jours qui ont un
  capteur.

## 2.3.2 — 2026-11-25

### Corrections

- **La carte ne déborde plus dans une section** : dans une vue
  « sections », la carte demandait une hauteur fixe, trop courte pour son
  contenu. Elle débordait sous la carte suivante, sous le bouton d'ajout de
  carte, et hors de la zone de modification. Sa hauteur est désormais
  automatique. Une hauteur choisie à la poignée est respectée : la carte s'y
  resserre en réduisant ses vignettes.
- **À vérifier si vous aviez réglé la hauteur à la poignée** : jusqu'ici la
  carte ignorait ce réglage et débordait. Elle le respecte désormais ; si la
  hauteur choisie est trop petite, le bas de la carte est coupé. Agrandissez
  la carte à la poignée, ou remettez sa hauteur sur « auto ».

## 2.3.1 — 2026-11-24

### Corrections

- **Les puces ne se chevauchent plus sur téléphone** : sur un écran tactile,
  quand les phénomènes passaient sur deux lignes (colonne étroite, `duo`
  avec `force_columns`…), les puces empiétaient de quelques pixels les unes
  sur les autres. Elles gardent leur taille, avec un vrai espace entre elles.

## 2.3.0 — 2026-11-22

### Nouveautés

- **Vagues-submersion sans saisie manuelle** : Météo France publie ce
  phénomène sur la zone littorale d'un département, pas sur le département
  lui-même. Qui suivait la Haute-Corse ne le voyait donc jamais, sauf à
  saisir `2B10` à la main. La nouvelle option « Suivre aussi le littoral »,
  cochée par défaut, ajoute un appareil « Littoral » pour chaque département
  côtier suivi, avec son propre niveau. Le capteur du département ne change
  pas. Décocher l'option retire ces appareils. Sans effet pour un département
  sans façade maritime.
- **La saisie manuelle reste possible** pour le littoral d'un département que
  l'on ne suit pas (`2B10` sans `2B`) : cette zone est suivie que la case soit
  cochée ou non. Saisie à côté de son département (`33` et `3310`), elle suit
  la case.
- **La carte range le littoral avec le département** : quand la zone
  littorale est suivie, la carte d'un département affiche vagues-submersion
  parmi ses phénomènes, et annonce le plus grave des deux niveaux. L'option
  `alert_only` et le thème `plein` en tiennent compte.

## 2.2.2 — 2026-11-01

### Corrections

- **La Réunion retrouve sa vigilance** : Météo-France a changé de barème pour
  La Réunion et ne publie plus son bulletin sous l'ancienne forme. Le service
  répondait « 502 Bad Gateway », et l'intégration restait en « Échec de la
  configuration, nouvel essai ». Elle demande désormais le nouveau bulletin.
- **Une vigilance orange n'est plus une alerte cyclonique** (La Réunion,
  Mayotte) : les niveaux orange et rouge ordinaires étaient lus comme un
  orange et un rouge « hachurés », doublés d'une menace cyclonique, et
  passaient le capteur de phase cyclonique en alerte orange ou rouge. Seuls
  les niveaux cycloniques le font maintenant.
- **La pré-alerte cyclonique porte son nom** : le capteur de phase affichait
  « Vigilance jaune », il affiche « Pré-alerte ». L'état reste `yellow` : les
  automatisations existantes continuent de fonctionner.

## 2.2.1 — 2026-10-17

### Corrections

- **Un titre fait d'espaces masque le titre** : `title: " "` laissait une
  ligne vide en haut de la carte. Il vaut désormais `title: ""` : plus de
  titre, plus d'espace.

## 2.2.0 — 2026-10-16

### Nouveautés

- **Une carte plus courte** : la nouvelle option `show_update_time`
  (« Afficher l'heure de mise à jour » dans l'éditeur) permet de retirer la
  ligne « Mis à jour » en bas de la carte.
- **Une vignette sans fond** : la nouvelle option `transparent_map`
  (« Vignette sans fond gris ») retire le fond gris derrière la carte de
  France, qui prend alors le fond de la carte Lovelace. Le libellé
  « Paris - Petite couronne » reste masquable : il est découpé dans l'image
  au lieu d'être recouvert.

## 2.1.0 — 2026-10-07

### Nouveautés

- **Les deux jours côte à côte sur un téléphone** : la nouvelle option
  `force_columns` (« Deux jours côte à côte, même à l'étroit » dans
  l'éditeur) garde les deux colonnes du `duo` même sous 432 pixels de large.
  La carte est deux fois moins haute, avec des vignettes plus petites. Sans
  l'option, rien ne change : les jours s'empilent sur un écran étroit.

## 2.0.1 — 2026-10-07

### Corrections

- **Les deux jours s'alignent** : une alerte aujourd'hui et rien demain ne
  donnent plus deux vignettes de tailles différentes, dont l'une pouvait
  déborder de la carte. En-têtes, vignettes, puces et commentaires
  commencent à la même hauteur d'un jour à l'autre.
- **Plus de débordement dans une colonne très étroite** : sous 210 pixels,
  la carte se resserre au lieu de dépasser.

## 2.0.0 — 2026-08-31

**La vigilance outre-mer arrive.** Version majeure : un changement demande
votre attention à la mise à jour.

### À savoir avant de mettre à jour

- **Les vignettes changent de type d'entité** : `camera.vigilance_…` devient
  `image.vigilance_…` — le type que Home Assistant destine aux images qui se
  rafraîchissent de temps en temps. La carte fournie s'adapte toute seule ;
  seuls les tableaux de bord qui nommaient la caméra en dur sont à corriger.
- Rien d'autre ne bouge : capteurs, historiques et automatisations restent
  identiques.

### Nouveautés

- **Six territoires d'outre-mer** : Guadeloupe, Martinique, Guyane,
  La Réunion, Mayotte, Saint-Martin et Saint-Barthélemy — à choisir à la
  configuration, avec ou sans départements métropolitains. **Aucune clé d'API
  n'est nécessaire pour eux**, et elle n'est plus demandée si vous ne suivez
  que l'outre-mer.
- **L'alerte cyclonique**, avec sa chronologie et un capteur de phase dédié
  (aucune, vigilance jaune, alertes orange, rouge, violette, phase de
  sauvegarde) pour vos automatisations.
- **Les niveaux violet et gris** des Antilles : l'état du capteur reste
  `red` — une automatisation écrite pour la Gironde vaut pour la
  Guadeloupe — mais la carte affiche le niveau réel, sa couleur, et la
  consigne officielle en badge : « Confinez-vous », « Restez prudent ».
- **La carte dessine les territoires** : chaque île est peinte de sa couleur
  de vigilance, pour les six territoires — Météo France ne publie de vignette
  que pour trois d'entre eux.
- **Une troisième carte de France, « Carte deux jours »** : les deux
  échéances côte à côte dans une image large, dont la fiche se consulte sans
  faire défiler.
- **Diagnostics téléchargeables** depuis l'entrée (clé d'API masquée) — à
  joindre aux signalements de problème.

### Améliorations

- **La carte tient dans une colonne étroite** — panneau latéral, téléphone en
  portrait : les en-têtes se replient, les noms longs s'abrègent, plus rien
  ne déborde ni n'est coupé en silence. Quand la hauteur manque, le contenu
  défile au lieu de disparaître.
- La place demandée aux tableaux de bord en sections suit la disposition :
  une carte compacte peut enfin être réduite à un quart de vue.
- Une clé d'API saisie est toujours vérifiée immédiatement auprès de Météo
  France, même quand aucun département ne l'exige encore.
- Les cibles tactiles s'élargissent sur écran tactile, sans changer le dessin.

### Le mot honnête sur l'outre-mer

Les données des territoires viennent du service qui alimente le site de
vigilance de Météo France — pas d'une API contractuelle : Météo France n'en
publie pas pour l'outre-mer. Cet accès peut changer sans préavis ; si cela
arrivait, les territoires passeraient indisponibles et la métropole
continuerait, les deux sources étant indépendantes.


## 1.1.1 — 2026-08-20

### Corrections

- **Pulpyyyy crédité comme développeur** de l'intégration (un identifiant
  personnel apparaissait à la place).
- **Andorre retiré de la liste des départements proposés** : Météo France ne
  le publie plus depuis le 29 juin 2026. Le code `99` reste saisissable à la
  main si l'API le réintroduit un jour, et les installations qui le suivaient
  gardent leurs entités.
- **L'outre-mer retiré de la liste également** (971 à 976) : la vigilance des
  DROM est publiée par un service Météo France distinct, que cette intégration
  n'interroge pas — les choisir ne pouvait qu'aboutir à une erreur à la
  configuration.

### Améliorations

- **La hauteur de la carte se règle enfin** dans les tableaux de bord en
  sections : la poignée de redimensionnement verticale fonctionne, comme sur
  les cartes d'origine.
- **Nouvelle option « Largeur maxi de la carte »** (`map_width`) pour réduire
  la vignette France — et avec elle la hauteur totale de la carte.

## 1.1.0 — 2026-08-18

### Nouveautés

- **Un logo** : le profil de la France aux quatre couleurs de la vigilance.
  Il apparaît dans Home Assistant (à partir de la version 2026.3) et en tête
  de la documentation.
- **Action « Rafraîchir »** : forcez une mise à jour immédiate du bulletin —
  depuis une automatisation ou **Outils de développement → Actions** — sans
  attendre le prochain cycle. Utile après une coupure réseau, ou avant une
  notification qui doit partir avec des données fraîches.
- **Le bulletin périmé se rattrape tout seul** : quand le bulletin affiché
  dépasse sa période de validité, l'intégration va chercher le nouveau dans la
  demi-heure qui suit — à un instant tiré au hasard, pour que des milliers
  d'installations ne sollicitent pas Météo France à la même seconde. Le badge
  « Bulletin périmé » disparaît sans intervention.
- **Changement de clé d'API à tout moment** : le bouton **Reconfigurer** de
  l'intégration permet de saisir une nouvelle clé — par exemple avant qu'elle
  n'expire. Elle est vérifiée auprès de Météo France avant d'être enregistrée,
  et vos départements, entités et historiques restent en place.
- **Prévenu si Météo France fait évoluer son service** : si une version, un
  phénomène ou un niveau inconnus apparaissent dans les données, une alerte
  s'affiche dans **Paramètres → Réparations** pour vous inviter à vérifier
  qu'une mise à jour de l'intégration existe. En attendant, tout continue de
  fonctionner.

### Améliorations

- Mises à jour plus légères pour votre machine — sensible sur Raspberry Pi —
  et cartes de France téléchargées plus rapidement.
- À la configuration, la vérification de la clé répond en quelques secondes,
  même quand Météo France est injoignable — plus d'attente d'une minute devant
  le formulaire.
- Sécurité renforcée pour l'action « URL » de la carte : la page externe
  ouverte n'a plus aucun accès à votre tableau de bord.

## 1.0.0 — 2026-08-17

Première publication.

- Configuration entièrement graphique : clé d'API, départements, cartes
  nationales, intervalle de mise à jour.
- Deux capteurs par département (aujourd'hui / demain) : la couleur de
  vigilance en état, les phénomènes et leurs créneaux horaires en attributs,
  et un signal quand le bulletin affiché n'est plus valide.
- Deux caméras pour les cartes de France du jour et du lendemain, gardées en
  mémoire — rien n'est écrit sur le disque.
- Carte Lovelace incluse et installée automatiquement : 4 dispositions,
  4 thèmes, éditeur visuel, thème sombre, français et anglais.
