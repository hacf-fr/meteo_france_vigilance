<p align="center">
  <img src="images/logo.svg" width="128" alt="Logo Vigilance Météo France — le profil de la France rayé des quatre couleurs de vigilance">
</p>

# Vigilance Météo France

[![Validate](https://github.com/hacf-fr/meteo_france_vigilance/actions/workflows/validate.yml/badge.svg)](https://github.com/hacf-fr/meteo_france_vigilance/actions/workflows/validate.yml)
[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![Version](https://img.shields.io/github/manifest-json/v/hacf-fr/meteo_france_vigilance?filename=custom_components%2Fmeteo_france_vigilance%2Fmanifest.json&label=version)](https://github.com/hacf-fr/meteo_france_vigilance/blob/main/CHANGELOG.md)
[![License: MIT](https://img.shields.io/github/license/hacf-fr/meteo_france_vigilance)](LICENSE)

La carte de vigilance de Météo-France dans Home Assistant — **métropole et
outre-mer** — avec sa carte Lovelace livrée dans le composant.

Remplace le montage à base de `command_line` + `jq` + `local_file` +
automatisation de rafraîchissement partagé sur le forum HACF : une entrée de
configuration, des capteurs par département ou territoire, les cartes en
entités `image`, une composition de cartes Lovelace.

| Thème clair | Thème sombre |
|:---:|:---:|
| <img src="images/hero-light.png" alt="La carte Vigilance Météo France, thème clair" width="380"> | <img src="images/hero-dark.png" alt="La carte Vigilance Météo France, thème sombre" width="380"> |

---

## ✨ Fonctionnalités

- **Configuration entièrement graphique** : départements, territoires
  d'outre-mer, clé d'API, cartes nationales, intervalle — rien à écrire en
  YAML.
- **Deux capteurs par département** (aujourd'hui / demain) : l'état est la
  couleur de vigilance (`green`, `yellow`, `orange`, `red`), traduite par Home
  Assistant ; les phénomènes, leurs créneaux horaires et le commentaire
  national sont en attributs.
- **Le littoral suivi d'office** : le phénomène vagues-submersion est publié
  sur la zone littorale d'un département, pas sur le département. Une case
  l'ajoute pour chaque département côtier suivi, avec son propre niveau, et la
  carte le range avec les autres phénomènes.
- **L'outre-mer** : Guadeloupe, Martinique, Guyane, La Réunion, Mayotte,
  Saint-Martin et Saint-Barthélemy, Saint-Pierre-et-Miquelon, Polynésie
  française et Nouvelle-Calédonie — avec l'alerte cyclonique et les niveaux
  violet et gris que la métropole ne connaît pas. Aucune clé d'API n'est
  nécessaire pour ces territoires.
- **Trois cartes de France** — aujourd'hui, demain, et les deux jours côte à
  côte — publiées en entités `image` et gardées en mémoire : rien n'est écrit
  dans `www/`.
- **Carte Lovelace embarquée** : servie et enregistrée automatiquement par le
  composant, aucune ressource à déclarer, aucune dépendance (ni mushroom, ni
  auto-entities, ni card-mod).
- **4 dispositions × 4 thèmes** choisis en vignettes cliquables dans l'éditeur
  graphique — dont la **chronologie**, une barre de 24 h par phénomène qui
  n'existait pas dans le montage HACF.
- **Action `refresh`** pour forcer une mise à jour, et **rattrapage
  automatique des bulletins périmés** — relancé à un instant aléatoire sur
  30 minutes pour ménager l'API.
- **Veille de version** : si Météo France déploie une vigilance inconnue du
  composant (V7…) ou un phénomène inédit, l'écart est signalé dans le journal
  et dans **Paramètres → Réparations**, au lieu de passer inaperçu.
- **Thème sombre géré** : l'encre de la vignette officielle (frontières,
  numéros, encart parisien) est re-encrée en clair automatiquement.
- **Bilingue** : intégration, carte et éditeur suivent la langue de Home
  Assistant (français / anglais).

---

## 🚨 Les quatre niveaux

L'état du capteur est la couleur la plus grave du département ; chaque
phénomène garde la sienne. La zone littorale a son propre capteur et son
propre niveau : une submersion orange sur la côte ne change pas la couleur du
département.

| Thème clair | Thème sombre |
|:---:|:---:|
| <img src="images/levels-light.png" alt="Les quatre niveaux de vigilance, thème clair" width="380"> | <img src="images/levels-dark.png" alt="Les quatre niveaux de vigilance, thème sombre" width="380"> |

---

## 📦 Installation

### Via HACS (recommandé)

[![Ouvrir dans HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=hacf-fr&repository=meteo_france_vigilance&category=integration)

1. HACS → menu **⋮** → **Dépôts personnalisés**.
2. Dépôt : `https://github.com/hacf-fr/meteo_france_vigilance`, type
   **Intégration**.
3. Rechercher **Vigilance Météo France**, télécharger, puis redémarrer Home
   Assistant.

### Manuelle

1. Copier `custom_components/meteo_france_vigilance/` dans le dossier
   `custom_components/` de votre configuration.
2. Redémarrer Home Assistant.

> Nécessite Home Assistant **2026.8** ou plus récent.

### Obtenir la clé d'API (gratuite)

> Nécessaire pour les départements métropolitains uniquement : les
> territoires d'outre-mer n'en demandent pas.

1. Créer un compte sur
   [portail-api.meteofrance.fr](https://portail-api.meteofrance.fr) (icône de
   connexion en haut à droite → créer un compte), puis valider l'e-mail reçu.
2. Dans le catalogue des API, ouvrir **Données Publiques Vigilance**
   (« DonneesPubliquesVigilance ») et cliquer **« Souscrire à l'API
   gratuitement »** (offre gratuite, 60 requêtes/min).
3. Sur la page de l'API, générer la clé en choisissant le mode **API Key** —
   pas le token OAuth2 « Generate Token », qui expire au bout d'une heure.
   Indiquer la durée de validité souhaitée (`0` = illimitée).
4. **Copier la clé immédiatement** : le portail ne la réaffichera plus.

> Peu importe si la clé est collée avec son préfixe `Bearer` : l'intégration
> le retire d'elle-même.

### Première configuration

1. **Paramètres → Appareils et services → Ajouter une intégration →
   « Vigilance Météo France »**.
2. Choisir les départements et les territoires d'outre-mer à suivre. La case
   « Suivre aussi le littoral », cochée d'origine, ajoute la zone littorale des
   départements côtiers choisis.
3. Saisir la clé d'API — nécessaire seulement si des départements
   métropolitains sont suivis ; l'outre-mer s'en passe.

Aucune ressource Lovelace à déclarer : le composant sert la carte à
`/meteo_france_vigilance_frontend/meteo-france-vigilance-card.js` et
l'enregistre lui-même.

---

## 🧾 Options

Modifiables à tout moment via **Configurer** sur l'entrée (la clé d'API se
change via **Reconfigurer**).

| Option | Défaut | Rôle |
|---|---|---|
| Départements | — | Codes métropolitains suivis. Une zone littorale se saisit à la main par son code, celui du département suivi de `10` (`2B10`, `3310`…) : utile pour suivre le littoral d'un département que l'on ne suit pas. Andorre, retiré du bulletin par Météo France, n'est plus proposé |
| Suivre aussi le littoral | activé | Météo France publie le phénomène **vagues-submersion** sur la zone littorale, pas sur le département. Cochée, l'option ajoute un appareil « Littoral » avec son propre niveau pour chaque département côtier suivi (`33` donne aussi `3310`). Sans effet pour un département sans façade maritime. Décochée, ces appareils sont retirés. Une zone saisie à la main à côté de son département (`33` et `3310`) suit la case ; saisie sans lui (`2B10` sans `2B`), elle reste suivie que la case soit cochée ou non |
| Territoires d'outre-mer | — | Guadeloupe, Martinique, Guyane, La Réunion, Mayotte, Saint-Martin et Saint-Barthélemy, Saint-Pierre-et-Miquelon, Polynésie française, Nouvelle-Calédonie — sans clé d'API |
| Cartes nationales | activé | Télécharge les trois images de la carte de France (aujourd'hui, demain, et les deux jours côte à côte). Métropole uniquement |
| Intervalle | 30 min | De 5 à 720 min. Le bulletin métropolitain est réémis à 6 h et 16 h, et corrigé entre-temps |

---

## 🧰 Entités

Pour chaque département, un appareil portant deux capteurs :

* `sensor.vigilance_<département>_aujourd_hui`
* `sensor.vigilance_<département>_demain`

Une zone littorale suivie est un appareil de plus, « Vigilance Littoral
<département> », avec les deux mêmes capteurs
(`sensor.vigilance_littoral_<département>_aujourd_hui` et `…_demain`). Son seul
phénomène est vagues-submersion, et son état est la couleur de ce phénomène.
C'est la bande que la vignette nationale dessine le long de la côte, détachée
du département.

État : `green`, `yellow`, `orange`, `red` — une énumération traduite, donc
lisible dans une automatisation (`to: "red"`) comme dans l'historique.

| Attribut | Contenu |
|---|---|
| `color`, `color_id`, `color_name`, `color_hex` | La couleur maximale du département |
| `phenomena` | Tous les phénomènes du bulletin, du plus grave au moins grave |
| `alerts` | Les seuls phénomènes orange ou rouges |
| `expired` | Le bulletin affiché n'est plus dans sa période de validité |
| `unreachable_since` | Météo France ne répond plus depuis cette date : le bulletin affiché est le dernier reçu. Vide quand tout va bien |
| `begin_time`, `end_time`, `update_time` | Bornes de validité et date d'émission |
| `comment` | Le commentaire national de la carte |
| `today`, `tomorrow` | Les mêmes listes, sous la forme exacte du capteur `command_line` du montage HACF |

Chaque entrée de `phenomena` porte `phenomenon_id`, `phenomenon` (libellé),
`slug`, `icon`, `color`, `color_id`, `color_name`, `color_hex`, `begin_time`,
`end_time` — ces deux derniers bornant le créneau **le plus grave**, pas la
journée entière — et `timeline`, la liste des créneaux colorés de la période
(c'est elle qui alimente la disposition *chronologie* de la carte).

`alerts` ne contient que l'orange et le rouge. Pour avoir aussi le jaune, il
suffit de retirer les verts de `phenomena`. Ce capteur, à mettre dans `configuration.yaml`,
affiche par exemple « Orages, Vent violent », ou « Aucune alerte Météo » quand
tout est vert :

```yaml
template:
  - sensor:
      - name: Texte vigilance
        unique_id: texte_vigilance
        # Sans cette ligne, un capteur en panne s'annoncerait « Aucune alerte ».
        availability: "{{ has_value('sensor.vigilance_loiret_aujourd_hui') }}"
        state: >
          {{ state_attr('sensor.vigilance_loiret_aujourd_hui', 'phenomena')
             | rejectattr('color', 'eq', 'green')
             | map(attribute='phenomenon') | join(', ')
             or 'Aucune alerte Météo' }}
```

Et sur l'appareil de l'intégration, les deux vignettes nationales :
`image.vigilance_meteo_france_carte_aujourd_hui` et `…_carte_demain`.

> **Depuis la v2.0**, ce sont des entités `image` et non plus `camera` :
> c'est le type que Home Assistant destine à une image qui change de temps
> en temps, et sa fiche est plus légère que celle d'une caméra. Un tableau
> de bord qui nommait `camera.vigilance_…` en dur est à corriger ; la carte
> livrée avec l'intégration, elle, retrouve les deux formes toute seule.

---

## 🌴 Outre-mer

Neuf territoires suivis, à côté des départements métropolitains ou seuls :
**Guadeloupe, Martinique, Guyane, La Réunion, Mayotte, Saint-Martin et
Saint-Barthélemy, Saint-Pierre-et-Miquelon, Polynésie française et
Nouvelle-Calédonie**. Ils se choisissent dans la même liste que les
départements, à la configuration.

| Thème clair | Thème sombre |
|:---:|:---:|
| <img src="images/outre-mer-light.png" alt="Les six territoires d'outre-mer, thème clair" width="380"> | <img src="images/outre-mer-dark.png" alt="Les six territoires d'outre-mer, thème sombre" width="380"> |

**Aucune clé d'API n'est nécessaire** pour l'outre-mer : ces données ne
viennent pas de DPVigilance, que Météo-France ne publie que pour la métropole,
mais du service qui alimente son site de vigilance. Cet accès n'est pas
contractuel — il peut changer sans préavis, et l'intégration le signale à la
configuration plutôt que de le passer sous silence. La clé n'est donc
demandée que si vous suivez des départements métropolitains.

### Ce que l'outre-mer a de particulier

* **L'alerte cyclonique**, un phénomène que la métropole ignore, avec sa
  propre chronologie.
* **Un capteur de phase cyclonique** par territoire — `Aucune`,
  `Pré-alerte` (océan Indien), `Alerte orange`, `Alerte rouge`, `Alerte
  violette`, `Phase de sauvegarde`. Il est distinct de la couleur : une
  vigilance orange pour fortes pluies n'est pas une alerte orange cyclonique,
  et les deux méritent chacune leur déclencheur. Pas de capteur en Guyane, que
  Météo-France n'inclut pas dans le dispositif, ni dans les trois
  collectivités, dont le bulletin ne porte pas de phénomène cyclone.
* **Le violet et le gris.** L'échelle des Antilles a deux niveaux de plus : le
  violet dit « confinez-vous », le gris « restez prudent » après le passage du
  phénomène. L'état du capteur est `red` pour le violet et `yellow` pour le
  gris — pour qu'une automatisation écrite pour la Gironde vaille aussi pour
  la Guadeloupe — mais l'attribut `color_native` porte le niveau réel, et la
  carte le peint de sa couleur.
* **La carte dessine les territoires**, Météo-France ne publiant de vignette
  que pour trois d'entre eux. La Polynésie, grande comme l'Europe pour des
  îles de quelques kilomètres, montre Tahiti et Moorea en grand et un point
  par île pour les autres archipels.
* **Des phénomènes propres aux collectivités**, chacun avec son `slug` :
  `swell` (forte houle, Nouvelle-Calédonie), `dangerous_sea` (mer dangereuse
  à la côte) et `ice` (verglas, séparé de la neige `snow`) à
  Saint-Pierre-et-Miquelon. La Polynésie sépare pluies (`rain`) et orages
  (`thunderstorm`), comme la métropole.

La chronologie donne l'heure de l'alerte, comme en métropole :

| Thème clair | Thème sombre |
|:---:|:---:|
| <img src="images/outre-mer-chrono-light.png" alt="Chronologie d'une alerte cyclonique, thème clair" width="380"> | <img src="images/outre-mer-chrono-dark.png" alt="Chronologie d'une alerte cyclonique, thème sombre" width="380"> |

Et la disposition compacte les empile, une ligne chacun :

| Thème clair | Thème sombre |
|:---:|:---:|
| <img src="images/outre-mer-compact-light.png" alt="Les six territoires en disposition compacte, thème clair" width="380"> | <img src="images/outre-mer-compact-dark.png" alt="Les six territoires en disposition compacte, thème sombre" width="380"> |

### Correspondance des couleurs

Chaque territoire numérote ses niveaux à sa façon : le 6 est le gris aux
Antilles et le bleu-gris dans l'océan Indien, le violet est le 5 ici et le 10
là-bas. L'état du capteur les ramène aux quatre couleurs de la métropole ;
`color_id` garde le numéro publié, `color_native` le niveau réel quand il
n'existe pas en métropole, et la carte affiche son nom et sa teinte.

| Niveau publié | Antilles¹ | Océan Indien² | Collectivités³ | État du capteur | `color_native` |
|---|:---:|:---:|:---:|---|---|
| Blanc — sans objet | -1 | -1 | | `green` | |
| Bleu — valeur technique | 0 | | | `green` | `blue` |
| Vert | 1 | 1 | 1 | `green` | |
| Jaune | 2 | 2 | 2 | `yellow` | |
| Pré-alerte cyclonique | | 7 | | `yellow` | `pre_alert` |
| Gris — phase de sauvegarde, « restez prudents » | 6 | | | `yellow` | `grey` |
| Bleu-gris — phase de sauvegarde | | 6 | | `yellow` | `blue_grey` |
| Orange | 3 | 3 | 3 | `orange` | |
| Orange cyclonique | | 8 | | `orange` | |
| Rouge | 4 | 4 | 4 | `red` | |
| Rouge cyclonique | | 9 | | `red` | |
| Violet — « confinez-vous » | 5 | 10 | | `red` | `purple` |
| Sépia — non documenté | | | 99 (Nouvelle-Calédonie) | inconnu | |

¹ Guadeloupe, Martinique, Guyane, Saint-Martin et Saint-Barthélemy. La Guyane
ne publie pas les niveaux cycloniques.
² La Réunion et Mayotte.
³ Saint-Pierre-et-Miquelon, Polynésie française, Nouvelle-Calédonie.

Un niveau absent de ce tableau n'a pas de couleur plutôt qu'une couleur
inventée : le phénomène s'affiche sans, et le capteur passe à « inconnu » si
c'est le niveau maximal du bulletin. Un avertissement dans le journal le
signale, et `color_id` dit quel numéro le service a publié.

### Attributs propres aux territoires

| Attribut | Contenu |
|---|---|
| `color_native` | Le niveau réel quand il sort de l'échelle métropolitaine : `purple`, `grey`, `blue`… |
| `cyclone_phase` | La phase en cours, reprise par le capteur du même nom |
| `basin`, `domain` | L'identifiant du territoire chez Météo-France (`VIGI971`…) |
| `scale` | L'échelle du bassin : `antilles`, `indian_ocean`, `saint_pierre`, `polynesia` ou `new_caledonia` |

`department` et `department_name` restent renseignés, avec l'identifiant et le
nom du territoire : les modèles Jinja écrits pour la métropole continuent de
fonctionner.

---

### Action `meteo_france_vigilance.refresh`

Force une mise à jour immédiate du bulletin — et des vignettes s'il a été
réémis — sans attendre l'intervalle configuré. Utile après une coupure
réseau, ou avant une notification qui doit partir avec la carte fraîche :

```yaml
actions:
  - action: meteo_france_vigilance.refresh
```

Sans paramètre : le bulletin est national, une seule entrée de configuration
existe. Si l'intégration n'est pas chargée, l'appel échoue avec un message
traduit plutôt qu'un « service inconnu ». Visible aussi dans **Outils de
développement → Actions**, sous le nom **Rafraîchir**.

> **Rattrapage automatique** : quand le bulletin affiché sort de sa période de
> validité (attribut `expired`), le composant programme lui-même un
> rafraîchissement à un instant **aléatoire dans les 30 minutes** qui suivent.
> Le tirage au sort étale les appels des milliers d'installations qui font le
> même constat à la même heure, au lieu de solliciter l'API Météo France à la
> même seconde. Si le bulletin n'est toujours pas réémis, le cycle suivant
> retire au sort.

> **Météo France injoignable** : une coupure du service ne vide plus les
> capteurs. Le dernier bulletin reçu reste affiché tant que sa validité court
> (jusqu'à la fin de la période « demain »), et l'attribut `unreachable_since`
> dit depuis quand le service ne répond plus. Une période dépassée entre-temps
> passe en `expired`, comme d'habitude. Au-delà de la validité, les capteurs
> deviennent indisponibles. Outre-mer, chaque territoire garde le sien, jusqu'à
> sa fin de validité, ou 24 heures s'il n'en publie pas.
>
> Après un échec, le composant n'attend pas l'intervalle complet : il retente
> à un instant **aléatoire dans les 5 minutes**, et recommence tant que
> l'échec dure. Une coupure de quelques secondes ne laisse donc plus la carte
> figée pendant une demi-heure.

---

## 🃏 La carte Lovelace

```yaml
type: custom:meteo-france-vigilance-card
entity: sensor.vigilance_loiret_aujourd_hui
```

C'est tout : le capteur de demain et les deux cartes de France sont retrouvés seuls,
par les attributs que le composant leur donne. Aucun nom d'entité n'est deviné.

Quand la zone littorale du département est suivie, la carte la retrouve de la
même façon : vagues-submersion s'affiche parmi les phénomènes du département,
et l'en-tête annonce le plus grave des deux niveaux, quelle que soit la
disposition. Les options `alert_only` et le thème `plein` en tiennent compte. Les capteurs, eux, restent distincts.
Une zone littorale suivie sans son département (`2B10` seul) demande sa propre
carte, pointée sur son capteur.

| Thème clair | Thème sombre |
|:---:|:---:|
| <img src="images/littoral-light.png" alt="La carte de la Gironde sans puis avec son littoral : vagues-submersion orange s'ajoute au vent jaune" width="380"> | <img src="images/littoral-dark.png" alt="La carte de la Gironde sans puis avec son littoral, thème sombre" width="380"> |

La même comparaison dans les autres dispositions :

**`focus`**

| Thème clair | Thème sombre |
|:---:|:---:|
| <img src="images/littoral-focus-light.png" alt="Disposition focus : la Gironde sans puis avec son littoral, thème clair" width="380"> | <img src="images/littoral-focus-dark.png" alt="Disposition focus : la Gironde sans puis avec son littoral, thème sombre" width="380"> |

**`compact`**

| Thème clair | Thème sombre |
|:---:|:---:|
| <img src="images/littoral-compact-light.png" alt="Disposition compact : la Gironde sans puis avec son littoral, thème clair" width="380"> | <img src="images/littoral-compact-dark.png" alt="Disposition compact : la Gironde sans puis avec son littoral, thème sombre" width="380"> |

**`chronologie`**

| Thème clair | Thème sombre |
|:---:|:---:|
| <img src="images/littoral-chrono-light.png" alt="Disposition chronologie : la Gironde sans puis avec son littoral, thème clair" width="380"> | <img src="images/littoral-chrono-dark.png" alt="Disposition chronologie : la Gironde sans puis avec son littoral, thème sombre" width="380"> |

### Dispositions — `layout`

| Valeur | Ce qu'elle montre |
|---|---|
| `duo` | Les deux jours à égalité, chacun sa vignette. Défaut. |
| `focus` | Aujourd'hui en grand, demain réduit à une ligne. |
| `compact` | Une ligne, sans vignette. Pour empiler des départements. |
| `chronologie` | Une barre de 24 h par phénomène : à quelle heure. |

#### `duo` — le défaut

| Thème clair | Thème sombre |
|:---:|:---:|
| <img src="images/layout-duo-light.png" alt="Disposition duo, thème clair" width="380"> | <img src="images/layout-duo-dark.png" alt="Disposition duo, thème sombre" width="380"> |

Sous 432 pixels de largeur utile, ce qui est le cas d'un téléphone, les deux
jours s'empilent : chaque colonne garde la place de sa vignette et de ses
phénomènes. Pour les garder côte à côte malgré tout, ajoutez
`force_columns: true`. La carte devient deux fois moins haute, au prix de
vignettes plus petites (environ 170 pixels sur un téléphone) et de phénomènes
répartis sur plus de lignes.

#### `focus` — aujourd'hui en grand

| Thème clair | Thème sombre |
|:---:|:---:|
| <img src="images/layout-focus-light.png" alt="Disposition focus, thème clair" width="380"> | <img src="images/layout-focus-dark.png" alt="Disposition focus, thème sombre" width="380"> |

#### `compact` — une ligne par jour

| Thème clair | Thème sombre |
|:---:|:---:|
| <img src="images/layout-compact-light.png" alt="Disposition compact, thème clair" width="380"> | <img src="images/layout-compact-dark.png" alt="Disposition compact, thème sombre" width="380"> |

#### `chronologie` — quand, pas seulement quoi

> **Nouveauté par rapport au montage HACF** : cette vue n'existait pas. Elle
> exploite l'attribut `timeline` que le composant calcule pour chaque
> phénomène — une barre de 24 h colorée aux heures concernées, les trous
> restant gris.

| Thème clair | Thème sombre |
|:---:|:---:|
| <img src="images/layout-chrono-light.png" alt="Disposition chronologie, thème clair" width="380"> | <img src="images/layout-chrono-dark.png" alt="Disposition chronologie, thème sombre" width="380"> |

### Thèmes — `theme`

| Valeur | La place que prend la couleur |
|---|---|
| `officiel` | Chaque puce porte sa couleur, très atténuée. Défaut. |
| `bandeau` | Une seule couleur, sur la tranche. Se lit de loin. |
| `plein` | La carte prend la couleur de l'alerte, **à partir de l'orange**. |
| `sobre` | Aucun aplat : anneau, soulignement, icône teintée. |

Les deux axes sont indépendants — seize combinaisons.

| Thème clair | Thème sombre |
|:---:|:---:|
| <img src="images/themes-light.png" alt="Les quatre thèmes de la carte, thème clair" width="380"> | <img src="images/themes-dark.png" alt="Les quatre thèmes de la carte, thème sombre" width="380"> |

### Toutes les options

| Option | Défaut | Rôle |
|---|---|---|
| `entity` | — | Un capteur de vigilance de l'intégration. **Obligatoire.** |
| `title` | `Vigilance <département>` | `" "` (une espace) pour ne pas afficher de titre ; vide, le titre par défaut |
| `periods` | `both` | `both`, `today` ou `tomorrow` |
| `layout` | `duo` | `duo`, `focus`, `compact`, `chronologie` |
| `theme` | `officiel` | `officiel`, `bandeau`, `plein`, `sobre` |
| `show_map` | `true` | La vignette nationale |
| `show_phenomena` | `true` | Les puces de phénomènes |
| `show_comment` | `false` | Le commentaire national de Météo-France |
| `hide_green` | `false` | Ne montrer que ce qui n'est pas vert |
| `alert_only` | `false` | La carte disparaît du tableau de bord tant que rien n'atteint l'orange, littoral du département compris |
| `hide_map_inset` | `false` | Masque le libellé « Paris - Petite couronne » de la vignette |
| `map_width` | — | Largeur maxi de la vignette, en pixels — la hauteur de la carte se réduit d'autant |
| `force_columns` | `false` | En `duo`, garde les deux jours côte à côte même sur un écran étroit |
| `transparent_map` | `false` | Retire le fond gris derrière la vignette, qui prend alors le fond de la carte |
| `show_update_time` | `true` | La ligne « Mis à jour » en bas de la carte |
| `tap_action` | `more-info` | Action au clic |
| `hold_action` | `more-info` | Action à l'appui long |
| `double_tap_action` | `none` | Action au double clic |

### Actions

La carte parle la même grammaire d'actions que les cartes livrées avec Home
Assistant : `more-info`, `toggle`, `navigate` (+ `navigation_path`), `url`
(+ `url_path`), `perform-action` (+ `perform_action`, `data`, `target`) et
`none`. Par défaut, un clic ouvre la fiche de **ce qui est cliqué** : le
capteur sur le bloc du jour, la carte de France.

```yaml
type: custom:meteo-france-vigilance-card
entity: sensor.vigilance_loiret_aujourd_hui
tap_action:
  action: navigate
  navigation_path: /lovelace/meteo
```

> **Fiche trop grande ?** Le `more-info` d'une vignette est la boîte de
> dialogue standard de Home Assistant : sa taille ne se règle pas depuis la
> carte. Pour un aperçu compact, pointez `tap_action` vers une popup
> (browser_mod…) ou une vue dédiée — ou réduisez la vignette avec `map_width`.

### Éditeur graphique

L'éditeur propose les dispositions et les thèmes en **vignettes cliquables**,
avec l'aperçu réel de Home Assistant qui se met à jour à chaque clic. Il est
**traduit** (français / anglais), comme la carte, selon la langue de Home
Assistant. La carte apparaît dans le sélecteur sous « Vigilance Météo
France », et se pré-remplit avec l'entité depuis laquelle elle est ajoutée.

Exemple, un badge en tête de vue :

```yaml
type: custom:meteo-france-vigilance-card
entity: sensor.vigilance_loiret_aujourd_hui
layout: compact
theme: bandeau
periods: today
```

---

## 🤖 Automatisation

```yaml
triggers:
  - trigger: state
    entity_id: sensor.vigilance_loiret_aujourd_hui
    to: ["orange", "red"]
actions:
  - action: notify.persistent_notification
    data:
      message: >-
        Vigilance {{ state_attr(trigger.entity_id, 'color_name') }} :
        {{ state_attr(trigger.entity_id, 'alerts')
           | map(attribute='phenomenon') | join(', ') }}
```

---

## 🩹 Ce qui est corrigé par rapport au montage HACF

* **La chronologie** : les créneaux horaires de chaque phénomène, qui
  restaient invisibles dans le montage d'origine.
* **Département retrouvé par son code**, non par sa position (`domain_ids[42]`) :
  l'ordre du tableau change d'un bulletin à l'autre.
* **Bulletin périmé signalé** (`expired`) : une carte hors de sa validité
  annonce « vert » alors qu'une alerte est en cours — le défaut à l'origine de
  tous les contournements publiés sur le forum HACF.
* **Une coupure de Météo France ne vide plus la carte** : le dernier bulletin
  reçu reste affiché tant qu'il est valide, et la carte dit depuis quand le
  service ne répond plus.
* **Nouveaux essais dans le client HTTP**, plus dans une boucle `while` de
  shell ni dans une automatisation toutes les 5 minutes.
* **Vignettes en mémoire** : plus rien n'est écrit dans `www/`, donc plus rien
  n'est lisible sans authentification, et elles ne sont retéléchargées que si
  le bulletin a changé.
* **Clé d'API dans l'entrée de configuration**, plus en clair dans un YAML.

---

## 📄 Licence

[MIT](LICENSE) — les données de vigilance restent la propriété de
[Météo-France](https://meteofrance.com) (attribution requise par les
conditions du portail API).
