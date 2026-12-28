#!/usr/bin/env python3
"""
homeOS — propagation de la charte graphique (thème homeOS « Cyberpunk-Neon » et ses variantes).

La charte (dossier theme/) est la référence unique. Ce script :

  1. régénère le bloc TOKENS de theme/homeos_theme.py depuis theme/homeos-tokens.css
     (les jetons CSS sont la seule source des valeurs) et vérifie les thèmes de
     theme/homeos-themes.css (mêmes jetons partout, contrastes lisibles, liste de
     homeos-theme.js à jour) ;
  2. copie les fichiers de la charte dans chaque projet déclaré dans consumers.json ;
  3. écrit dans chaque projet un verrou (version + empreintes SHA-256) que le test
     du projet vérifie : une copie retouchée à la main y fait échouer les tests.

    python3 sync.py                 # régénère et propage
    python3 sync.py --check         # ne modifie rien ; code 1 si un projet n'est pas à jour
    python3 sync.py --commit        # propage puis commite dans chaque dépôt modifié
    python3 sync.py --push          # idem --commit, puis git push (CI → image → watchtower)
    python3 sync.py --only escarcelle

Bibliothèque standard uniquement (Python ≥ 3.10).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
THEME = HERE / "theme"
HOMEOS_ROOT = HERE.parent.parent          # homeOS/<étape>/homeos_theme
STAGES = ("prod", "dev", "lab")           # dossiers d'étape où chercher les projets
TOKENS_CSS = THEME / "homeos-tokens.css"
THEMES_CSS = THEME / "homeos-themes.css"
THEME_JS = THEME / "homeos-theme.js"
PY_MODULE = THEME / "homeos_theme.py"
BEGIN, END = "# BEGIN TOKENS", "# END TOKENS"

# Jetons dont dépendent homeos_theme.py et les projets : leur disparition casse tout.
REQUIRED = [
    "bg0", "bg1", "bg2", "bg3", "cyan", "cyan2", "cyan-dim", "yellow", "yellow-dim",
    "red", "green", "orange", "text", "text-mid", "text-dim", "border",
    "font-mono", "font-hud", "cut-sm", "cut-md", "cut-lg", "label-spacing", "title-spacing",
]


def version() -> str:
    return (HERE / "VERSION").read_text().strip()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ── 1. Jetons CSS → module Python ──────────────────────────────────────────────
def parse_tokens(css: str) -> dict[str, str]:
    root = re.search(r":root\s*\{(.*?)\n\}", css, re.S)
    if not root:
        sys.exit("homeos-tokens.css : bloc :root introuvable")
    body = re.sub(r"/\*.*?\*/", "", root.group(1), flags=re.S)
    tokens = dict(re.findall(r"--hos-([a-z0-9-]+)\s*:\s*([^;]+);", body))
    tokens = {k: " ".join(v.split()) for k, v in tokens.items()}
    missing = [k for k in REQUIRED if k not in tokens]
    if missing:
        sys.exit(f"homeos-tokens.css : jetons manquants : {', '.join('--hos-' + k for k in missing)}")
    return tokens


def render_tokens_block(tokens: dict[str, str]) -> str:
    lines = [f"{BEGIN} — généré par sync.py depuis homeos-tokens.css, ne pas modifier à la main",
             "TOKENS: dict[str, str] = {"]
    lines += [f"    {json.dumps(k)}: {json.dumps(v)}," for k, v in tokens.items()]
    lines += ["}", END]
    return "\n".join(lines)


def build(write: bool) -> bool:
    """Régénère le bloc TOKENS. Renvoie True si le module était (ou serait) modifié."""
    source = PY_MODULE.read_text()
    pattern = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.S)
    if not pattern.search(source):
        sys.exit(f"{PY_MODULE.name} : marqueurs {BEGIN} / {END} introuvables")
    block = render_tokens_block(parse_tokens(TOKENS_CSS.read_text()))
    updated = pattern.sub(lambda _: block, source, count=1)
    if errors := check_themes(THEMES_CSS.read_text(), THEME_JS.read_text(), parse_tokens(TOKENS_CSS.read_text())):
        sys.exit("homeos-themes.css :\n  " + "\n  ".join(errors))
    # Le module doit s'importer et exposer la palette attendue.
    namespace: dict[str, object] = {}
    exec(compile(updated, str(PY_MODULE), "exec"), namespace)  # noqa: S102 — fichier de la charte
    cp = namespace["CP"]
    assert isinstance(cp, dict) and {"cyan", "cyan_dim", "text_dim", "bg2"} <= cp.keys()
    changed = updated != source
    if changed and write:
        PY_MODULE.write_text(updated)
    return changed


# ── Thèmes ─────────────────────────────────────────────────────────────────────
# Texte et accents doivent rester lisibles sur la page, les cartes et les champs (WCAG AA).
READABLE = ["text", "text-mid", "text-dim", "cyan", "yellow", "red", "green", "orange"]
SURFACES = ["bg0", "bg1", "bg2", "bg3", "field"]
CONTRAST = 4.5


def parse_themes(css: str) -> dict[str, dict[str, str]]:
    """{thème : ses jetons propres}, sans le bloc commun ni les bandeaux."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    themes: dict[str, dict[str, str]] = {}
    for selector, body in re.findall(r"(:root[^{]*)\{([^}]*)\}", css):
        names = set(re.findall(r'data-hos-theme="([a-z0-9-]+)"', selector))
        if len(names) == 1 and ".topbar" not in selector:
            themes[names.pop()] = dict(re.findall(r"--hos-([a-z0-9-]+)\s*:\s*([^;]+);", body))
    return themes


def luminance(color: str) -> float:
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def check_themes(css: str, js: str, tokens: dict[str, str]) -> list[str]:
    themes = parse_themes(css)
    errors = []
    optional = {"page", "card-deco", "bar-edge"}
    reference = set(next(iter(themes.values()), {})) - optional
    for name, own in themes.items():
        if unknown := set(own) - set(tokens):
            errors.append(f"{name} : jetons absents de homeos-tokens.css : {', '.join(sorted(unknown))}")
        if diff := (set(own) - optional) ^ reference:
            errors.append(f"{name} : jetons définis dans un seul thème : {', '.join(sorted(diff))}")
            continue
        pairs = [(fg, bg) for fg in READABLE for bg in SURFACES] + [("on-accent", "cyan"), ("on-accent", "cyan2")]
        errors += [f"{name} : contraste {fg} sur {bg} = {ratio:.2f} (minimum {CONTRAST})"
                   for fg, bg in pairs if (ratio := contrast(own[fg], own[bg])) < CONTRAST]
    offered = set(re.findall(r'\{ id: "([a-z0-9-]+)"', js))
    if offered != set(themes) | {"homeos"}:
        errors.append(f"homeos-theme.js propose {sorted(offered)}, homeos-themes.css définit {sorted(themes)}")
    return errors


# ── 2. Copie dans les projets ──────────────────────────────────────────────────
@dataclass
class Report:
    name: str
    repo: Path
    changed: list[str] = field(default_factory=list)   # chemins relatifs au dépôt
    removed: list[str] = field(default_factory=list)
    hand_edited: list[str] = field(default_factory=list)
    error: str | None = None

    @property
    def dirty(self) -> bool:
        return bool(self.changed or self.removed)


def planned_files(spec: dict) -> dict[str, Path]:
    """{chemin de destination relatif au dépôt : fichier source de la charte}."""
    plan: dict[str, Path] = {}
    for src_rel, dest_rel in spec["files"].items():
        src = THEME / src_rel
        if src.is_dir():
            for f in sorted(p for p in src.rglob("*") if p.is_file()):
                plan[f"{dest_rel}/{f.relative_to(src).as_posix()}"] = f
        elif src.is_file():
            plan[dest_rel] = src
        else:
            sys.exit(f"consumers.json ({spec['name']}) : {src_rel} absent de theme/")
    return plan


def find_repo(rel: str) -> tuple[Path, str | None]:
    """Cherche le projet dans chaque dossier d'étape : une promotion ne touche pas consumers.json."""
    hits = [HOMEOS_ROOT / stage / rel for stage in STAGES if (HOMEOS_ROOT / stage / rel).is_dir()]
    if len(hits) == 1:
        return hits[0], None
    if not hits:
        return HOMEOS_ROOT / rel, f"dépôt introuvable : {rel} absent de {', '.join(STAGES)}"
    return hits[0], f"dépôt ambigu : {rel} présent dans {', '.join(p.parent.name for p in hits)}"


def sync_consumer(spec: dict, write: bool) -> Report:
    repo, error = find_repo(spec["repo"])
    report = Report(spec["name"], repo)
    if error:
        report.error = error
        return report
    plan = planned_files(spec)
    lock_path = repo / spec["lock"]
    old_lock = json.loads(lock_path.read_text()) if lock_path.exists() else {"files": {}}

    for dest_rel, src in plan.items():
        dest = repo / dest_rel
        if dest.exists() and dest.read_bytes() == src.read_bytes():
            continue
        if dest.exists() and old_lock["files"].get(dest_rel) not in (None, sha256(dest)):
            report.hand_edited.append(dest_rel)
        report.changed.append(dest_rel)
        if write:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)

    # Fichiers posés par une version précédente et retirés de la charte depuis.
    for dest_rel in sorted(set(old_lock["files"]) - set(plan)):
        if (repo / dest_rel).exists():
            report.removed.append(dest_rel)
            if write:
                (repo / dest_rel).unlink()

    lock = {
        "_doc": "Copie de la charte graphique homeOS — gérée par homeOS/prod/homeos_theme/sync.py. "
                "Ne pas modifier ces fichiers ici : modifier la charte, puis lancer sync.py.",
        "charte": "homeOS",
        "version": version(),
        "files": {dest_rel: sha256(src) for dest_rel, src in sorted(plan.items())},
    }
    new_text = json.dumps(lock, indent=2, ensure_ascii=False) + "\n"
    if not lock_path.exists() or lock_path.read_text() != new_text:
        report.changed.append(spec["lock"])
        if write:
            lock_path.write_text(new_text)
    return report


# ── 3. Git ─────────────────────────────────────────────────────────────────────
def git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def commit(report: Report, push: bool) -> str:
    if git(report.repo, "rev-parse", "--git-dir").returncode != 0:
        return "pas un dépôt git, non commité"
    paths = report.changed + report.removed
    git(report.repo, "add", "-A", "--", *paths)
    msg = f"Charte graphique homeOS v{version()}\n\nCopie mise à jour par homeos_theme/sync.py."
    done = git(report.repo, "commit", "-m", msg, "--", *paths)
    if done.returncode != 0:
        return f"commit refusé : {done.stderr.strip() or done.stdout.strip()}"
    if push:
        pushed = git(report.repo, "push")
        if pushed.returncode != 0:
            return f"commité, push refusé : {pushed.stderr.strip()}"
        return "commité et poussé"
    return "commité"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="vérifier sans rien modifier")
    parser.add_argument("--commit", action="store_true", help="commiter dans chaque dépôt modifié")
    parser.add_argument("--push", action="store_true", help="commiter puis pousser")
    parser.add_argument("--only", metavar="NOM", action="append", help="limiter à ce(s) projet(s)")
    args = parser.parse_args()
    write = not args.check

    print(f"Charte homeOS v{version()}")
    if build(write):
        print(f"  {PY_MODULE.name} : jetons {'régénérés' if write else 'À RÉGÉNÉRER'}")

    consumers = json.loads((HERE / "consumers.json").read_text())["consumers"]
    if args.only:
        unknown = set(args.only) - {c["name"] for c in consumers}
        if unknown:
            sys.exit(f"projet(s) inconnu(s) : {', '.join(sorted(unknown))}")
        consumers = [c for c in consumers if c["name"] in args.only]

    outdated = False
    for spec in consumers:
        r = sync_consumer(spec, write)
        if r.error:
            print(f"  ✗ {r.name} : {r.error}")
            outdated = True
            continue
        if not r.dirty:
            print(f"  ✓ {r.name} : à jour")
            continue
        outdated = True
        verb = "mis à jour" if write else "PAS À JOUR"
        print(f"  • {r.name} : {verb} ({len(r.changed)} modifié(s), {len(r.removed)} supprimé(s))")
        for p in r.changed:
            print(f"      ~ {p}")
        for p in r.removed:
            print(f"      - {p}")
        for p in r.hand_edited:
            print(f"      ! {p} avait été modifié à la main dans le projet : {'écrasé' if write else 'sera écrasé'}")
        if write and (args.commit or args.push):
            print(f"      → {commit(r, args.push)}")

    if args.check:
        return 1 if outdated else 0
    if outdated and not (args.commit or args.push):
        print("\nCommiter puis pousser chaque projet modifié (ou relancer avec --commit / --push).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
