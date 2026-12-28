"""
homeOS — Charte graphique « Cyberpunk-Neon » — module Python.

SOURCE DE RÉFÉRENCE : homeOS/prod/homeos_theme/theme/homeos_theme.py
Copie gérée par sync.py : ne pas modifier dans un projet (le test du projet
le refuse). Les valeurs viennent de homeos-tokens.css : modifier les jetons,
puis lancer `python3 sync.py` dans la charte, qui régénère le bloc TOKENS
ci-dessous et propage le tout.

Usage (dashboards Dash) :

    from modules.homeos_theme import CP, FONT_MONO, FONT_HUD, card_style, PLOTLY_THEME

Aucune dépendance hors bibliothèque standard.
"""

from __future__ import annotations

# ── Jetons ─────────────────────────────────────────────────────────────────────
# BEGIN TOKENS — généré par sync.py depuis homeos-tokens.css, ne pas modifier à la main
TOKENS: dict[str, str] = {
    "bg0": "#060810",
    "bg1": "#0a0d15",
    "bg2": "#0e1220",
    "bg3": "#141828",
    "cyan": "#00e5ff",
    "cyan2": "#00b8cc",
    "cyan-dim": "rgba(0,229,255,0.12)",
    "yellow": "#ffe600",
    "yellow-dim": "rgba(255,230,0,0.10)",
    "red": "#ff2a6d",
    "green": "#39ff14",
    "orange": "#ff6b35",
    "on-accent": "#060810",
    "blue": "#00b4d8",
    "coral": "#ff6b6b",
    "amber": "#ffa94d",
    "pink": "#ff8fab",
    "violet": "#c77dff",
    "indigo": "#7b9cff",
    "silver": "#c8c8d8",
    "text": "#c8e8ef",
    "text-mid": "rgba(200,232,239,0.68)",
    "text-dim": "rgba(200,232,239,0.45)",
    "border": "rgba(0,229,255,0.12)",
    "bar": "rgba(6,8,16,0.97)",
    "bar2": "rgba(10,13,21,0.95)",
    "veil": "rgba(6,8,16,0.90)",
    "field": "rgba(14,18,32,0.90)",
    "track": "rgba(255,255,255,0.06)",
    "font-mono": "'Share Tech Mono', 'Courier New', monospace",
    "font-hud": "'Rajdhani', 'Arial Narrow', sans-serif",
    "font-body": "'Rajdhani', 'Arial Narrow', sans-serif",
    "cut-sm": "polygon(0 0,calc(100% - 6px) 0,100% 6px,100% 100%,6px 100%,0 calc(100% - 6px))",
    "cut-md": "polygon(0 0,calc(100% - 10px) 0,100% 10px,100% 100%,10px 100%,0 calc(100% - 10px))",
    "cut-lg": "polygon(0 0,calc(100% - 14px) 0,100% 14px,100% 100%,14px 100%,0 calc(100% - 14px))",
    "radius-sm": "0px",
    "radius-md": "0px",
    "radius-lg": "0px",
    "shadow": "none",
    "glow-cyan": "0 0 12px rgba(0,229,255,0.45)",
    "glow-yellow": "0 0 12px rgba(255,230,0,0.4)",
    "glow-red": "0 0 12px rgba(255,42,109,0.45)",
    "grid": "linear-gradient(rgba(0,229,255,0.025) 1px,transparent 1px),linear-gradient(90deg,rgba(0,229,255,0.025) 1px,transparent 1px)",
    "grid-size": "48px",
    "corner-tl": "radial-gradient(ellipse at top left,rgba(0,229,255,0.08) 0%,transparent 70%)",
    "corner-br": "radial-gradient(ellipse at bottom right,rgba(255,230,0,0.05) 0%,transparent 70%)",
    "scanlines": "repeating-linear-gradient(0deg,transparent,transparent 3px,rgba(0,0,0,0.14) 3px,rgba(0,0,0,0.14) 4px)",
    "page": "none",
    "card-deco": "none",
    "bar-edge": "none",
    "label-spacing": "3px",
    "title-spacing": "4px",
    "tracking": "1",
    "case": "uppercase",
    "scheme": "dark",
    "transition": ".15s",
}
# END TOKENS

# ── Palette ────────────────────────────────────────────────────────────────────
# Clés historiques des dashboards : CP["cyan_dim"] ↔ var(--hos-cyan-dim).
# Les valeurs sont des variables CSS : le navigateur les résout selon le thème choisi
# (homeos-themes.css), y compris dans les figures Plotly (homeos-theme.js). Donner les
# figures en dict : go.Figure refuse var(…). HEX garde les valeurs du thème homeOS.
HEX: dict[str, str] = {
    name.replace("-", "_"): value
    for name, value in TOKENS.items()
    if value.startswith(("#", "rgb"))
}
CP: dict[str, str] = {key: f"var(--hos-{key.replace('_', '-')})" for key in HEX}


def alpha(color: str, percent: float) -> str:
    """Couleur (jeton ou valeur CSS) rendue translucide : alpha(CP["cyan"], 20)."""
    return f"color-mix(in srgb, {color} {percent:g}%, transparent)"


def faded(color: str, percent: float) -> str:
    """Texte estompé : translucide en homeOS, fondu dans text-dim (lisible) dans les autres thèmes."""
    return f"color-mix(in srgb, {color} {percent:g}%, var(--hos-faint, transparent))"


# ── Typographies ───────────────────────────────────────────────────────────────
FONT_MONO = "var(--hos-font-mono)"
FONT_HUD = "var(--hos-font-hud)"

# ── Formes : coins coupés (clipPath) ───────────────────────────────────────────
CUT_SM = "var(--hos-cut-sm)"
CUT_MD = "var(--hos-cut-md)"
CUT_LG = "var(--hos-cut-lg)"


# ── Helpers de style inline ────────────────────────────────────────────────────
def label_style(color: str = CP["text_dim"]) -> dict:
    """Libellé : petites capitales mono espacées (≙ .hos-label)."""
    return {
        "fontSize": "14px",
        "letterSpacing": "var(--hos-label-spacing)",
        "textTransform": "var(--hos-case)",
        "color": color,
        "fontFamily": FONT_MONO,
        "marginBottom": "4px",
    }


def value_style(size: str = "42px", color: str = CP["cyan"]) -> dict:
    """Valeur : grand chiffre HUD (≙ .hos-value)."""
    return {
        "fontSize": size,
        "fontWeight": "700",
        "fontFamily": FONT_HUD,
        "color": color,
        "lineHeight": "1",
    }


def card_style(accent: str = CP["cyan"], extra: dict | None = None) -> dict:
    """Carte : fond bg2, liseré supérieur `accent`, coins coupés (≙ .hos-card)."""
    style = {
        "background": CP["bg2"],
        "border": f"1px solid {CP['border']}",
        "borderTop": f"2px solid {accent}",
        "padding": "18px 20px",
        "marginBottom": "8px",
        "clipPath": CUT_LG,
    }
    if extra:
        style.update(extra)
    return style


def badge_dot_style(color: str) -> dict:
    """Pastille ronde d'un badge de statut (≙ .hos-dot).

    À utiliser à la fois pour l'état initial et dans le callback qui la
    recolore : un style différent ferait changer la pastille de taille au
    premier rafraîchissement.
    """
    return {
        "width": "9px", "height": "9px", "borderRadius": "50%",
        "background": color, "flexShrink": "0",
    }


def section_title_style() -> dict:
    """Titre de section (≙ .hos-section-title)."""
    return {
        "fontSize": "13px",
        "letterSpacing": "var(--hos-title-spacing)",
        "textTransform": "var(--hos-case)",
        "color": faded(CP["cyan"], 50),
        "fontFamily": FONT_MONO,
        "marginBottom": "12px",
    }


# ── Thème Plotly ───────────────────────────────────────────────────────────────
# Pas de ticksuffix : chaque graphe déclare son unité (°C, %, kWh…).
PLOTLY_THEME = {
    "paper_bgcolor": "rgba(0,0,0,0)",
    "plot_bgcolor":  "rgba(0,0,0,0)",
    "font": {"color": CP["text_dim"], "family": FONT_MONO, "size": 13},
    "xaxis": {
        "showgrid": False, "zeroline": False,
        "tickfont": {"size": 12, "color": CP["text_dim"], "family": FONT_MONO},
    },
    "yaxis": {
        "showgrid": True, "gridcolor": alpha(CP["cyan"], 6),
        "zeroline": False,
        "tickfont": {"size": 12, "color": CP["text_dim"], "family": FONT_MONO},
    },
    "margin": {"l": 40, "r": 14, "t": 8, "b": 32},
    "showlegend": False,
}

# Séquence de couleurs des séries (graphes multi-courbes), dans l'ordre de la charte.
SERIES_COLORS = [CP["cyan"], CP["yellow"], CP["red"], CP["green"], CP["orange"], CP["cyan2"]]
