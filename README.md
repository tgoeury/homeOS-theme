# homeOS — charte graphique « Cyberpunk-Neon »

**Référence unique** du style des services homeOS. Les projets n'en gardent qu'une **copie**,
posée par `sync.py` et verrouillée : on ne modifie jamais la charte dans un projet, on la
modifie ici et on la propage.

Aperçu : ouvrir [specimen.html](specimen.html) dans un navigateur (palette, typographies,
composants).

## Contenu

| Fichier | Rôle |
|---|---|
| `theme/homeos-tokens.css` | **Jetons** : couleurs, polices, formes, halos, décor de fond. Toutes les variables sont préfixées `--hos-` : se charge dans n'importe quelle page sans toucher à ses variables. **Seule source des valeurs.** |
| `theme/homeos-base.css` | **Socle** des applications homeOS natives (dashboards Dash, portail) : alias courts historiques (`--cyan`, `--bg2`…), reset, grille, scanlines, navigation, boutons, `.hos-card`, `.hos-label`, `.hos-value`, `.hos-badge`, `.hos-banner`, `.hos-input`, animations. |
| `theme/homeos_theme.py` | **Module Python** (Dash / Plotly) : `CP`, `FONT_MONO`, `FONT_HUD`, `CUT_*`, `label_style`, `value_style`, `card_style`, `badge_dot_style`, `section_title_style`, `PLOTLY_THEME`, `SERIES_COLORS`. Son bloc `TOKENS` est **généré** depuis les jetons CSS. |
| `theme/fonts/` | Rajdhani 300/400/600/700 et Share Tech Mono (woff2, sous-ensemble latin) + licences OFL. Aucun CDN : le réseau local peut être coupé d'Internet. |
| `consumers.json` | Projets qui utilisent la charte, et où copier chaque fichier. |
| `sync.py` | Génération + propagation (voir plus bas). |
| `VERSION` | Version de la charte, inscrite dans le verrou de chaque projet. |

## La charte

**Palette** — fonds `bg0 #060810` → `bg1 #0a0d15` → `bg2 #0e1220` (cartes) → `bg3 #141828` (champs,
tuiles). Néons : **cyan** `#00e5ff` accent principal, actions, valeurs ; **jaune** `#ffe600` accent
secondaire, mise en avant, attention ; **rouge** `#ff2a6d` alerte, dépassement, suppression ;
**vert** `#39ff14` OK, en ligne ; **orange** `#ff6b35` avertissement. Texte `#c8e8ef`, texte
secondaire `text-mid` (68 %, lisible), libellés et décor `text-dim` (45 %). Filets `border` (cyan à 12 %).

**Typographies** — *Rajdhani* (HUD) : titres en capitales espacées, grandes valeurs, boutons,
navigation. *Share Tech Mono* : libellés en petites capitales espacées (3–4 px), données, montants,
horodatages.

**Formes** — pas d'arrondis : **coins coupés** par `clip-path` (`--hos-cut-sm` 6 px boutons et
champs, `-md` 10 px, `-lg` 14 px cartes). Une carte = fond `bg2`, filet `border`, **liseré supérieur
2 px** dans la couleur de son sujet.

**Lumière** — halos néon (`--hos-glow-*`) sur les valeurs clés, jauges et éléments actifs ; fond
`bg0` avec grille cyan 48 px, lueur cyan en haut à gauche, jaune en bas à droite, scanlines.

## Utiliser la charte dans un projet

1. Déclarer le projet dans `consumers.json` : dépôt (relatif au dossier SmartHome), verrou, et
   pour chaque fichier ou dossier de `theme/` sa destination dans le dépôt. Garder `fonts/` à
   côté de `homeos-tokens.css` (chemins relatifs des `@font-face`).
2. `python3 sync.py --only <projet>`.
3. Charger les fichiers :
   - **page HTML avec son propre style** (ex. Escarcelle) : `homeos-tokens.css` seulement, puis
     habiller ses composants avec `var(--hos-…)` — jamais de couleur de la charte en dur ;
   - **application homeOS native** : `homeos-tokens.css` + `homeos-base.css` (Dash charge tout
     `assets/` automatiquement) ; en Python, `from modules.homeos_theme import CP, card_style, …`.
4. Ajouter au projet un test qui vérifie le verrou (empreintes) et que les jetons `--hos-*` qu'il
   utilise existent : voir `tests/test_homeos_theme.py` d'Escarcelle.

## Modifier la charte

```bash
cd "SmartHome/[prod] homeos_theme"
# 1. modifier theme/homeos-tokens.css (valeurs) ou homeos-base.css / homeos_theme.py (composants)
# 2. incrémenter VERSION
python3 sync.py --check     # ce qui va changer, sans rien écrire
python3 sync.py             # régénère homeos_theme.py et met à jour la copie de chaque projet
python3 sync.py --commit    # … et commite dans chaque dépôt touché
python3 sync.py --push      # … et pousse : CI → image ghcr.io → watchtower redéploie
```

Une copie modifiée à la main dans un projet est signalée (`!`) puis écrasée : la charte gagne
toujours. Renommer ou supprimer un jeton casse les projets qui l'utilisent — leur test le dit
avant le déploiement.

## Projets

| Projet | Fichiers utilisés | Statut |
|---|---|---|
| Escarcelle (serveur, dashboard) | jetons + polices | branché (thème « homeOS ») |
| Escarcelle (Android) | jetons + polices | branché (thème « homeOS » ; couleurs reportées dans `Theme.kt`, polices converties en TTF par `tools/import_homeos_fonts.py`, vérifiés par `HomeosThemeTest`) |
| main_dashboard, extended_dashboard, data_broker | — | copies historiques `assets/cyberpunk.css` + `modules/theme.py`, à migrer |
| portal | — | copie historique `static/homeos-base.css`, à migrer |

Migrer un projet historique : remplacer la partie commune de son `cyberpunk.css` par
`homeos-tokens.css` + `homeos-base.css`, et son `modules/theme.py` par un import de
`homeos_theme` (plus ses constantes propres, ex. `WORLDMAP_HEIGHT`). `PLOTLY_THEME` n'impose plus
de `ticksuffix` : chaque graphe déclare son unité.
