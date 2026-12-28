/* ============================================================
   homeOS — Charte graphique — application du thème du profil
   ------------------------------------------------------------
   SOURCE DE RÉFÉRENCE : homeOS/prod/homeos_theme/theme/
   Copie gérée par sync.py : ne pas modifier dans un projet.

   À charger dans le <head>, sans defer (Dash : assets/ suffit). Pose
   <html data-hos-theme="…"> selon prefs.global.theme du profil courant :
     - au chargement, le dernier thème connu de ce navigateur (pas de flash) ;
     - puis celui du profil, reçu par l'évènement `homeos:profile`
       (sélecteur du portail). Portail injoignable : le dernier connu reste.

   Expose window.homeosTheme : THEMES, current(), apply(id), fromProfile(p),
   color(css). Émet `homeos:theme` sur document à chaque changement.

   Graphes Plotly : Plotly ne comprend pas var(--…). Les appels passent par un
   relais qui remplace ces valeurs par la couleur du thème, et redessine les
   graphes quand le thème change. window.homeosPlotColors ({"#hex": "var(--…)"})
   permet à un projet dont les figures ont des couleurs fixes de les traduire.
   ============================================================ */
(function () {
  "use strict";
  if (window.homeosTheme) return;

  const THEMES = [
    { id: "homeos",   label: "homeOS" },
    { id: "clair",    label: "Clair" },
    { id: "sombre",   label: "Sombre" },
    { id: "flambee",  label: "Flambée" },
    { id: "maroquin", label: "Maroquin" },
    { id: "quinquet", label: "Quinquet" },
    { id: "alcove",   label: "Alcôve (Noël)" },
    { id: "soupente", label: "Soupente" },
  ];
  const KEY = "hos_theme";
  const root = document.documentElement;
  const known = (id) => THEMES.some((t) => t.id === id);

  function current() { return root.dataset.hosTheme || "homeos"; }

  function apply(id) {
    const theme = known(id) ? id : "homeos";
    try { localStorage.setItem(KEY, theme); } catch (e) { /* stockage bloqué */ }
    if (theme === current()) return theme;
    if (theme === "homeos") delete root.dataset.hosTheme;
    else root.dataset.hosTheme = theme;
    redraw();
    document.dispatchEvent(new CustomEvent("homeos:theme", { detail: theme }));
    return theme;
  }

  function fromProfile(profile) {
    const prefs = (profile && profile.prefs && profile.prefs.global) || {};
    return apply(prefs.theme);
  }

  // ── Couleurs résolues ────────────────────────────────────────
  let probe = null;
  let cache = new Map();

  // Valeur CSS (var(), color-mix()…) → rgba() lisible par Plotly.
  function color(value) {
    if (cache.has(value)) return cache.get(value);
    if (!probe) {
      probe = document.createElement("span");
      probe.style.display = "none";
      root.append(probe);
    }
    probe.style.color = "";
    probe.style.color = value;
    let out = probe.style.color ? getComputedStyle(probe).color : value;
    // color-mix() se calcule en « color(srgb r v b / a) », inconnu de Plotly.
    const m = /^color\(srgb ([\d.e-]+) ([\d.e-]+) ([\d.e-]+)(?: \/ ([\d.e-]+))?\)$/.exec(out);
    if (m) {
      const [r, g, b] = m.slice(1, 4).map((x) => Math.round(Number(x) * 255));
      out = `rgba(${r},${g},${b},${m[4] === undefined ? 1 : Number(m[4])})`;
    }
    cache.set(value, out);
    return out;
  }

  function text(value) {
    const mapped = (window.homeosPlotColors || {})[value.toLowerCase()];
    if (mapped) return color(mapped);
    if (!value.includes("var(--")) return value;
    const font = /^var\((--hos-font-[a-z]+)\)$/.exec(value);
    if (font) return getComputedStyle(root).getPropertyValue(font[1]).trim();
    // Attribut style d'une étiquette (« <span style="color:var(--…)"> ») ou couleur seule.
    if (/^(var|color-mix)\(/.test(value)) return color(value);
    return value.replace(/color-mix\((?:[^()]|\([^()]*\))*\)|var\(--[a-z0-9-]+\)/g, (v) => color(v));
  }

  // Copie de `node` aux couleurs résolues ; les tableaux de nombres sont repris tels quels.
  function resolve(node) {
    if (typeof node === "string") return text(node);
    if (Array.isArray(node)) {
      return node.some((x) => typeof x === "string" || (x && typeof x === "object")) ? node.map(resolve) : node;
    }
    if (node && Object.getPrototypeOf(node) === Object.prototype) {
      const out = {};
      for (const k of Object.keys(node)) out[k] = resolve(node[k]);
      return out;
    }
    return node;
  }

  // ── Relais Plotly ────────────────────────────────────────────
  const figures = new Map();   // graphe → arguments d'origine
  let plotly;

  function wrap(lib) {
    if (!lib || lib.__homeos || typeof lib.react !== "function") return lib;
    for (const name of ["newPlot", "react"]) {
      const original = lib[name];
      lib[name] = function (target, ...args) {
        const gd = typeof target === "string" ? document.getElementById(target) : target;
        if (gd) figures.set(gd, args);
        return original.call(lib, target, ...args.map(resolve));
      };
    }
    lib.__homeos = true;
    return lib;
  }

  function redraw() {
    cache = new Map();
    for (const [gd, args] of figures) {
      if (!gd.isConnected) { figures.delete(gd); continue; }
      if (plotly) plotly.react(gd, ...args);
    }
  }

  plotly = wrap(window.Plotly);
  try {
    Object.defineProperty(window, "Plotly", {
      configurable: true,
      enumerable: true,
      get() { return plotly; },
      set(lib) { plotly = wrap(lib); },
    });
  } catch (e) { /* Plotly déjà figé : seul le relais direct s'applique */ }

  // ── Démarrage ────────────────────────────────────────────────
  window.homeosTheme = { THEMES, current, apply, fromProfile, color };
  let last = null;
  try { last = localStorage.getItem(KEY); } catch (e) { /* stockage bloqué */ }
  if (known(last) && last !== "homeos") root.dataset.hosTheme = last;

  document.addEventListener("homeos:profile", (ev) => {
    // Profil connu mais portail injoignable : on garde le dernier thème.
    if (!ev.detail && window.homeos && window.homeos.profileId) return;
    fromProfile(ev.detail);
  });
  if (window.homeos && window.homeos.ready && window.homeos.profile) fromProfile(window.homeos.profile);
})();
