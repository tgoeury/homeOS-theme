# homeOS — charte graphique

Habillage de base « Cyberpunk-Neon » (thème **homeOS**), et sept autres thèmes choisis dans le
profil : Clair, Sombre, Flambée, Maroquin, Quinquet, Alcôve (Noël), Soupente.

**Référence unique** du style des services homeOS. Les projets n'en gardent qu'une **copie**,
posée par `sync.py` et verrouillée : on ne modifie jamais la charte dans un projet, on la
modifie ici et on la propage.

Aperçu : ouvrir [specimen.html](specimen.html) dans un navigateur (palette, typographies,
composants).

## Contenu

| Fichier | Rôle |
|---|---|
| `theme/homeos-tokens.css` | **Jetons** : couleurs, polices, formes, halos, décor de fond. Toutes les variables sont préfixées `--hos-` : se charge dans n'importe quelle page sans toucher à ses variables. **Seule source des valeurs.** |
| `theme/homeos-themes.css` | **Thèmes** : chacun redéfinit les jetons sous `<html data-hos-theme="…">` (ou `data-theme` pour les applis qui ont leur propre sélecteur). Mêmes jetons dans tous les thèmes, contraste ≥ 4,5 : vérifiés par `sync.py`. |
| `theme/homeos-theme.js` | **Choix du thème** : lit `prefs.global.theme` du profil courant, pose l'attribut, mémorise le dernier choix (pas de clignotement au chargement) et retraduit les figures Plotly, même à chaud. |
| `theme/scenes/*.svg` | Décors des thèmes douillets (en-tête du portail). |
| `theme/import_homeos_theme.py` | Applis Android : tire des jetons et des woff2 un fichier Kotlin (`HomeosThemes.kt`) et des TTF. |
| `theme/homeos-base.css` | **Socle** des applications homeOS natives (dashboards Dash, portail) : alias courts historiques (`--cyan`, `--bg2`…), reset, grille, scanlines, navigation, boutons, `.hos-card`, `.hos-label`, `.hos-value`, `.hos-badge`, `.hos-banner`, `.hos-input`, animations. |
| `theme/homeos_theme.py` | **Module Python** (Dash / Plotly) : `CP`, `FONT_MONO`, `FONT_HUD`, `CUT_*`, `label_style`, `value_style`, `card_style`, `badge_dot_style`, `section_title_style`, `PLOTLY_THEME`, `SERIES_COLORS`. Son bloc `TOKENS` est **généré** depuis les jetons CSS. |
| `theme/fonts/` | Rajdhani 300/400/600/700, Share Tech Mono et les polices des thèmes douillets (woff2, sous-ensemble latin) + licences OFL. Aucun CDN : le réseau local peut être coupé d'Internet. |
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

## Les thèmes

| Thème | Idée | Polices (titres / texte) |
|---|---|---|
| `homeos` | HUD cyberpunk, défaut (aucun attribut) | Rajdhani / Share Tech Mono |
| `clair`, `sombre` | sobres, sans décor | système |
| `flambee` | cheminée de brique et braises (sombre) | Young Serif / Alegreya |
| `maroquin` | cabinet de lecture : parchemin, bandeaux de cuir vert, filets d'or (clair) | IM Fell English / EB Garamond |
| `quinquet` | veillée prune et miel sous une lampe à huile (sombre) | Marcellus / Mulish |
| `alcove` | Noël : sapin et sucre d'orge (clair) | Petrona / Figtree |
| `soupente` | bois blond, kraft et ficelle (clair) | Special Elite / Alegreya |

Les noms de jetons sont historiques : `--hos-cyan` est « l'accent principal » de chaque thème,
`--hos-yellow` l'accent secondaire. Pour qu'une page suive les thèmes :

- **aucune couleur en dur** : `var(--hos-…)`, `alpha(couleur, %)` en Python pour une teinte
  translucide, `faded(couleur, %)` pour un texte estompé (il reste lisible hors du thème homeOS) ;
- texte posé sur l'accent : `--hos-on-accent` ; fond d'un champ : `--hos-field` ; bandeau : `--hos-bar` ;
- coins coupés propres à un composant : `clip-path: var(--hos-no-cut, polygon(…))`
  (`--hos-no-cut-lg` pour une carte), avec `border-radius: var(--hos-radius-…)` ;
- figures `go.Figure` (Plotly refuse `var(…)`) : garder les valeurs hexadécimales et déclarer la
  table `window.homeosPlotColors` (voir `prod/jobsmith/assets/theme-plotly.js`).

**Ajouter un thème** : un bloc dans `homeos-themes.css` (mêmes jetons que les autres), une ligne
dans `THEMES` de `homeos-theme.js` et de `import_homeos_theme.py`, l'id dans
`prod/portal/app/profiles.py`, et les listes d'Escarcelle (`profiles.py`, `theme-douillets.css`,
`ThemeMode`) et de Vigie (`web/src/lib/theme.ts`, `index.css`).

## Utiliser la charte dans un projet

1. Déclarer le projet dans `consumers.json` : dépôt (chemin dans son dossier d’étape `prod/`, `dev/` ou `lab/`, sans l’étape : `sync.py` le retrouve où qu’il soit), verrou, et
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
cd homeOS/prod/homeos_theme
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

| Projet | Fichiers de la charte | Où | Ce qui reste propre au projet |
|---|---|---|---|
| Escarcelle (serveur, dashboard) | jetons + polices | `src/escarcelle/web/static/homeos/` | `static/theme-homeos.css` (thème homeOS), `static/theme-douillets.css` (les cinq autres), à côté de Clair / Sombre |
| Escarcelle (Android) | jetons + polices | `homeos/` | `ui/theme/Theme.kt` (`HomeosTokens`, `HomeosPalette`) ; TTF tirés des woff2 par `tools/import_homeos_theme.py` ; `HomeosThemeTest` signale une valeur à reporter |
| main_dashboard | jetons, socle, polices, module Python | `assets/00-homeos-*.css`, `assets/fonts/`, `modules/homeos_theme.py` | `assets/cyberpunk.css` (Plex, chat, minuteurs, confort) ; `modules/theme.py` réexporte la charte + `WORLDMAP_HEIGHT`, suffixe « ° » Plotly |
| extended_dashboard | idem | idem | idem + composants Dash 4 (DatePicker, Checklist, champs date) ; Plotly sans suffixe |
| data_broker | idem | idem | idem ; suffixe « ° » Plotly |
| tasker | idem | idem | `assets/cyberpunk.css` (modals, formulaires, liste de tâches) ; `modules/theme.py` réexporte la charte + couleurs de priorité |
| portal | jetons, socle, thèmes, script, décors, polices | `app/static/homeos/` | `app/static/portal.css` |
| file_transfer | jetons, socle, thèmes, script, polices | `static/homeos/` | `static/app.css` |
| JobSmith | jetons, thèmes, script, polices | `assets/00-homeos-*`, `assets/fonts/` | `assets/style.css` (anthracite / ambre, gardé tant qu'aucun autre thème n'est choisi), `assets/theme-homeos.css`, `assets/theme-plotly.js` |
| Vigie (page web) | jetons, thèmes, polices | `web/src/homeos/` | `web/src/index.css`, `web/src/lib/theme.ts` |
| Vigie (Android) | jetons, thèmes, polices, script | `homeos/`, `tools/` | `ui/theme/Theme.kt` ; `HomeosThemes.kt` et TTF générés |

Dans les dashboards Dash, le préfixe `00-` fait charger la charte avant `cyberpunk.css`
(Dash charge `assets/` par ordre alphabétique). `modules/theme.py` reste le point d'import du
projet : il réexporte `homeos_theme` et y ajoute ses constantes.

Ajouter un projet : voir « Utiliser la charte dans un projet » ; copier le test
`tests/test_homeos_theme.py` d'un projet existant.
