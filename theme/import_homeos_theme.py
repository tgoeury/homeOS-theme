#!/usr/bin/env python3
"""Thèmes de la charte homeOS → Android (Kotlin + polices TTF).

SOURCE DE RÉFÉRENCE : homeOS/prod/homeos_theme/theme/ — copie posée par sync.py dans
tools/ de chaque application Android : ne pas la modifier dans un projet.

sync.py pose aussi les jetons (homeos/homeos-tokens.css, homeos/homeos-themes.css) et les
polices woff2 (homeos/fonts/). Android ne lit ni l'un ni l'autre : ce script en tire

  - …/ui/theme/HomeosThemes.kt : une constante par thème, valeurs de la charte ;
  - app/src/main/res/font/homeos_*.ttf : les polices, converties ;
  - homeos-fonts.lock.json : de quel woff2 vient chaque TTF.

À relancer après chaque sync.py qui change la charte (les tests de l'application échouent
sinon) :

    python3 tools/import_homeos_theme.py

Dépend de fontTools et brotli (pip install fonttools brotli).
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "homeos/fonts"
RES = ROOT / "app/src/main/res/font"
LOCK = ROOT / "homeos-fonts.lock.json"
TOKENS_CSS = ROOT / "homeos/homeos-tokens.css"
THEMES_CSS = ROOT / "homeos/homeos-themes.css"

# Thèmes repris (clair et sombre restent ceux de l'application) : identifiant → nom affiché.
THEMES = {
    "homeos": "homeOS", "flambee": "Flambée", "maroquin": "Maroquin", "quinquet": "Quinquet",
    "alcove": "Alcôve", "soupente": "Soupente",
}
COLORS = ["bg0", "bg1", "bg2", "bg3", "cyan", "yellow", "red", "green", "on-accent",
          "text", "text-mid", "text-dim", "border", "field"]
# Famille CSS → (graisse, woff2, variable). Rajdhani 300 n'est pas utilisée sur Android.
FAMILIES = {
    "Rajdhani": [(400, "rajdhani-400"), (600, "rajdhani-600"), (700, "rajdhani-700")],
    "Share Tech Mono": [(400, "share-tech-mono-400")],
    "Young Serif": [(400, "young-serif")],
    "Alegreya": "alegreya",
    "IM Fell English": [(400, "im-fell-english")],
    "EB Garamond": "eb-garamond",
    "Marcellus": [(400, "marcellus")],
    "Mulish": "mulish",
    "Petrona": "petrona",
    "Figtree": "figtree",
    "Special Elite": [(400, "special-elite")],
}  # chaîne seule : police variable (graisses 400 à 700)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resource(stem: str) -> str:
    return "homeos_" + stem.replace("-", "_")


def declarations(body: str) -> dict[str, str]:
    body = re.sub(r"/\*.*?\*/", "", body, flags=re.S)
    return {k: " ".join(v.split()) for k, v in re.findall(r"--hos-([a-z0-9-]+)\s*:\s*([^;]+);", body)}


def theme_tokens(theme: str) -> dict[str, str]:
    root = re.search(r":root\s*\{(.*?)\n\}", TOKENS_CSS.read_text(), re.S)
    tokens = declarations(root.group(1))
    if theme != "homeos":
        css = THEMES_CSS.read_text()
        for selector, body in re.findall(r"(:root:is\([^{]*\)|:root\[[^{]*\])\s*\{(.*?)\n\}", css, re.S):
            if f'[data-theme="{theme}"]' in selector:
                tokens |= declarations(body)
    return tokens


def argb(value: str) -> str:
    if m := re.fullmatch(r"#([0-9a-fA-F]{6})", value):
        return f"Color(0xFF{m[1].upper()})"
    m = re.fullmatch(r"rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*([\d.]+)\s*\)", value)
    if not m:
        raise SystemExit(f"couleur non reconnue : {value}")
    r, g, b = (int(x) for x in m.groups()[:3])
    return f"Color(0x{int(float(m[4]) * 255 + 0.5):02X}{r:02X}{g:02X}{b:02X})"


def family(css: str) -> str:
    name = css.split(",")[0].strip().strip("'\"")
    if name not in FAMILIES:
        raise SystemExit(f"police « {name} » inconnue de import_homeos_theme.py")
    return name


def kotlin_name(name: str) -> str:
    return re.sub(r"[^A-Za-z]", "", name) + "Family"


def kotlin_font(name: str) -> str:
    spec = FAMILIES[name]
    if isinstance(spec, str):
        fonts = [f"variable(R.font.{resource(spec)}, FontWeight({w}))" for w in (400, 500, 600, 700)]
    else:
        fonts = [f"Font(R.font.{resource(stem)}, FontWeight({w}))" for w, stem in spec]
    return f"private val {kotlin_name(name)} = FontFamily(\n    " + ",\n    ".join(fonts) + ",\n)"


def camel(token: str) -> str:
    head, *rest = token.split("-")
    return head + "".join(x.capitalize() for x in rest)


def render(package: str) -> str:
    themes, used = [], []
    for theme, label in THEMES.items():
        t = theme_tokens(theme)
        title, body = family(t["font-hud"]), family(t["font-mono"])
        if theme == "homeos":  # texte courant en Rajdhani : le mono y est réservé aux petits libellés
            body = title
        used += [f for f in dict.fromkeys((title, body)) if f not in used]
        glow = re.search(r"radial-gradient\([^#]*?(#[0-9a-fA-F]{6})", t.get("page", ""))
        fields = [f'id = "{theme}"', f'label = "{label}"',
                  f"isDark = {'false' if t['scheme'] == 'light' else 'true'}"]
        fields += [f"{camel(c)} = {argb(t[c])}" for c in COLORS]
        fields += [f"glow = {argb(glow[1]) if glow else 'null'}"]
        fields += [f"radius{s.capitalize()} = {int(re.match(r'[0-9]+', t[f'radius-{s}'])[0])}.dp" for s in ("sm", "md", "lg")]
        fields += [f"title = {kotlin_name(title)}", f"body = {kotlin_name(body)}"]
        themes.append("    HomeosTheme(\n        " + ",\n        ".join(fields) + ",\n    ),")
    colors = "\n".join(f"    val {camel(c)}: Color," for c in COLORS)
    fonts = "\n".join(kotlin_font(f) for f in used)
    return f'''// Généré par tools/import_homeos_theme.py depuis homeos/ (charte homeOS) : ne pas modifier à la main.
package {package}.ui.theme

import androidx.compose.runtime.Immutable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import {package}.R

/** Thème de la charte homeOS : jetons --hos-* de même nom, en Compose. */
@Immutable
data class HomeosTheme(
    /** Valeur de prefs.global.theme dans le profil homeOS. */
    val id: String,
    val label: String,
    val isDark: Boolean,
{colors}
    /** Lueur du fond de page, si le thème en a une. */
    val glow: Color?,
    val radiusSm: Dp,
    val radiusMd: Dp,
    val radiusLg: Dp,
    val title: FontFamily,
    val body: FontFamily,
)

/** Empreinte de homeos/homeos-themes.css et homeos-tokens.css au moment de la génération. */
const val HOMEOS_THEMES_SHA256 = "{sha256(THEMES_CSS)}"
const val HOMEOS_TOKENS_SHA256 = "{sha256(TOKENS_CSS)}"

@OptIn(ExperimentalTextApi::class)
private fun variable(font: Int, weight: FontWeight) =
    Font(font, weight, variationSettings = FontVariation.Settings(FontVariation.weight(weight.weight)))

{fonts}

val HomeosThemes: List<HomeosTheme> = listOf(
{chr(10).join(themes)}
)

fun homeosTheme(id: String?): HomeosTheme? = HomeosThemes.firstOrNull {{ it.id == id }}
'''


def convert_fonts() -> None:
    from fontTools.ttLib import TTFont

    RES.mkdir(parents=True, exist_ok=True)
    entries = {}
    for spec in FAMILIES.values():
        for stem in [spec] if isinstance(spec, str) else [s for _, s in spec]:
            src, dest = SOURCE / f"{stem}.woff2", RES / f"{resource(stem)}.ttf"
            font = TTFont(src, recalcTimestamp=False)  # sortie stable : pas de date du jour
            font.flavor = None
            font.save(dest, reorderTables=True)
            entries[dest.relative_to(ROOT).as_posix()] = {
                "from": src.relative_to(ROOT).as_posix(),
                "source_sha256": sha256(src),
                "sha256": sha256(dest),
            }
            print(f"{src.name} → {dest.relative_to(ROOT)} ({dest.stat().st_size} octets)")
    lock = {
        "_doc": "TTF Android des thèmes homeOS, convertis depuis les woff2 de la charte (homeos/fonts, "
                "posés par sync.py) par tools/import_homeos_theme.py. Ne pas modifier à la main.",
        "fonts": entries,
    }
    LOCK.write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n")


def main() -> None:
    package = re.search(r'namespace\s*=\s*"([^"]+)"', (ROOT / "app/build.gradle.kts").read_text())[1]
    out = ROOT / "app/src/main/java" / package.replace(".", "/") / "ui/theme/HomeosThemes.kt"
    out.write_text(render(package))
    print(f"{len(THEMES)} thèmes → {out.relative_to(ROOT)}")
    convert_fonts()


if __name__ == "__main__":
    main()
