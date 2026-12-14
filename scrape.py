<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0d0b0c">
<meta name="color-scheme" content="dark">
<title>Séances à Paris</title>
<style>
  :root {
    color-scheme: dark;
    --a: #f2b84b; --v: #7cc4ff;            /* couleurs du thème du jour (horaires, badge VO) */
    --fond: #0d0b0c; --carte: #171415; --carte2: #231f21; --texte: #f3eee6; --doux: #a89f95;
    --trait: #2f2a2c; --sur-a: #1a1305; --sur-v: #06121c;
    --serif: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
  }
  * { box-sizing: border-box; }
  [hidden] { display: none !important; }
  html { -webkit-text-size-adjust: 100%; }
  body { margin: 0; background: var(--fond); color: var(--texte);
         font: 17px/1.45 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
  button, input { font: inherit; color: inherit; }
  :focus-visible { outline: 2px solid var(--a); outline-offset: 2px; }

  header { position: sticky; top: 0; z-index: 1000; background: var(--fond); padding: calc(env(safe-area-inset-top, 0px) + 6px) 16px 10px; border-bottom: 1px solid var(--trait); }
  .onglets { display: grid; grid-template-columns: repeat(4, 1fr); margin: 0 -16px 8px; border-bottom: 1px solid var(--trait); }
  .onglets button { min-height: 48px; padding: 0 2px; background: none; border: 0; border-bottom: 3px solid transparent; margin-bottom: -1px; color: var(--doux); font-weight: 600; font-size: 15px; }
  .onglets button[aria-selected="true"] { color: var(--texte); border-bottom-color: var(--a); }
  .jours { display: flex; gap: 8px; overflow-x: auto; scrollbar-width: none; padding-bottom: 10px; }
  .jours::-webkit-scrollbar { display: none; }
  .jours button { flex: none; min-height: 44px; border: 1px solid var(--trait); background: var(--carte); border-radius: 999px;
                  padding: 0 16px; text-transform: capitalize; white-space: nowrap; font-size: 14px; }
  .jours button[aria-pressed="true"] { background: var(--a); border-color: var(--a); color: var(--sur-a); font-weight: 700; }
  .barre { display: flex; gap: 8px; }
  .barre input[type=search] { flex: 1; min-width: 0; min-height: 46px; border: 1px solid var(--trait); background: var(--carte); border-radius: 12px; padding: 0 14px; }
  .barre input::placeholder { color: var(--doux); }
  .barre button { min-height: 46px; border: 1px solid var(--trait); background: var(--carte); border-radius: 12px; padding: 0 16px; }
  .barre button[aria-expanded="true"] { border-color: var(--a); color: var(--a); }

  #panneau { display: none; margin-top: 10px; background: var(--carte); border: 1px solid var(--trait); border-radius: 14px;
             padding: 6px 14px 12px; max-height: 58vh; overflow-y: auto; }
  #panneau.ouvert { display: block; }
  #panneau h2 { margin: 14px 0 4px; font-size: 13px; letter-spacing: .08em; text-transform: uppercase; color: var(--doux); font-weight: 600; }
  .ligne { display: flex; align-items: center; gap: 12px; min-height: 46px; }
  .ligne input[type=checkbox] { width: 22px; height: 22px; accent-color: var(--a); flex: none; }
  .tri { flex-wrap: wrap; gap: 8px; padding: 6px 0; }
  .tri button, .actions button { min-height: 40px; border: 1px solid var(--trait); background: var(--carte2); border-radius: 999px; padding: 0 14px; font-size: 15px; }
  .tri button[aria-pressed="true"] { border-color: var(--a); color: var(--a); }
  .actions { display: flex; gap: 8px; margin: 6px 0; }
  #liste-cinemas label { display: flex; align-items: center; gap: 12px; min-height: 46px; border-top: 1px solid var(--trait); }
  #liste-cinemas input { width: 22px; height: 22px; accent-color: var(--a); flex: none; }

  main { padding: 14px 16px 0; max-width: 760px; margin: 0 auto; display: grid; gap: 10px; }
  details.film { background: var(--carte); border: 1px solid var(--trait); border-radius: 14px; overflow: hidden; }
  details.film[open] { border-color: #4a3f2a; }
  summary { list-style: none; cursor: pointer; display: flex; gap: 12px; align-items: center; padding: 12px; }
  summary::-webkit-details-marker { display: none; }
  summary::after { content: ""; flex: none; width: 10px; height: 10px; margin: 0 6px 0 auto;
                   border-right: 2px solid var(--a); border-bottom: 2px solid var(--a); transform: rotate(45deg); transition: transform .15s; }
  details[open] > summary::after { transform: rotate(-135deg); }
  .po { flex: none; width: 72px; height: 104px; border-radius: 6px; object-fit: cover; background: var(--carte2); }
  .po-vide { display: flex; align-items: flex-end; padding: 6px; font: 700 13px/1.1 var(--serif); color: var(--texte); overflow: hidden;
             background: linear-gradient(160deg, #3a3336, #171415); }
  .po.po-s { width: 48px; height: 70px; }
  .po-vide.po-s { font-size: 9px; padding: 4px; }
  .tx { min-width: 0; }
  .nom-film { display: block; font: 700 20px/1.2 var(--serif); }
  .meta { display: block; color: var(--doux); font-size: 15px; margin-top: 2px; }
  .meta b { color: var(--a); font-weight: 600; font-variant-numeric: tabular-nums; }
  .corps { padding: 0 12px 14px; }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; }
  .chip { min-height: 42px; display: inline-flex; align-items: center; gap: 6px; padding: 0 14px; border: 0; border-radius: 10px;
          background: var(--carte2); color: var(--a); font-size: 19px; font-weight: 600; font-variant-numeric: tabular-nums; }
  button.chip { cursor: pointer; }
  .chip[aria-pressed="true"] { background: var(--a); color: var(--sur-a); }
  .chip.passee { opacity: .38; }
  .chip.passee[aria-pressed="true"] { opacity: 1; }
  .chip small { font-size: 12px; font-weight: 800; letter-spacing: .04em; background: var(--v); color: var(--sur-v); border-radius: 4px; padding: 1px 5px; }
  .rv { margin-top: 12px; border-radius: 10px; background: var(--carte2); font-size: 15px; }
  .aide { margin: 10px 0 0; color: var(--doux); font-size: 14px; }

  details.lieu { border-top: 1px solid var(--trait); }
  .rv details.lieu:first-child { border-top: 0; }
  details.lieu > summary { min-height: 48px; padding: 0 14px; font-weight: 700; font-size: 17px; }
  details.lieu .contenu { padding: 0 14px 12px; display: grid; gap: 8px; }
  .info { display: grid; grid-template-columns: 62px 1fr; gap: 8px; font-size: 15px; }
  .info b { color: var(--doux); font-weight: 600; }
  details.lieu.seul { margin: 0 0 10px; background: var(--carte2); border: 0; border-radius: 10px; }
  details.lieu.seul > summary { font-weight: 600; font-size: 15px; color: var(--a); }

  .rangee { display: flex; gap: 12px; padding: 12px 0; border-top: 1px solid var(--trait); }
  .rangee .nom-film { font-size: 17px; }
  .rangee .chips { margin-top: 8px; }
  .rangee .chip { min-height: 38px; font-size: 17px; padding: 0 12px; }

  .jour-ligne { padding: 12px 0 2px; border-top: 1px solid var(--trait); }
  .jour-ligne:first-of-type { border-top: 0; }
  .jour-ligne h3 { margin: 0 0 8px; font-size: 15px; font-weight: 600; color: var(--doux); text-transform: capitalize; }
  .jour-ligne .rv { margin-bottom: 8px; }
  #carte { height: 60vh; background: var(--carte); }
  #carte-msg { margin: 0; padding: 12px 16px; color: var(--doux); text-align: center; }
  #carte .leaflet-tile-pane { filter: invert(1) hue-rotate(180deg) brightness(.95) contrast(.9); }
  #carte .leaflet-popup-content-wrapper, #carte .leaflet-popup-tip { background: var(--carte); color: var(--texte); }
  #carte .leaflet-popup-content { margin: 12px 14px; font: 15px/1.4 system-ui, sans-serif; }
  #carte .leaflet-popup-content b { font: 700 17px var(--serif); display: block; margin-bottom: 4px; }
  #carte .leaflet-popup-content .info { grid-template-columns: 52px 1fr; margin-top: 4px; }

  .vide { color: var(--doux); text-align: center; padding: 40px 0; }
  .plus { justify-self: center; min-height: 48px; border: 1px solid var(--trait); background: var(--carte); border-radius: 999px; padding: 0 22px; margin-top: 4px; }
  .maj { color: var(--doux); font-size: 13px; text-align: center; margin: 18px 16px calc(env(safe-area-inset-bottom, 0px) + 24px); }
  #alerte-maj { max-width: 760px; margin: 10px 16px 0; padding: 12px 14px; border-radius: 14px;
                font-size: 15px; line-height: 1.4; display: none; }
  #alerte-maj.visible { display: block; }
  #alerte-maj.rouge { background: #3a1215; border: 1px solid #7a2c33; color: #f3c1c6; }
  #alerte-maj.orange { background: #3a2d12; border: 1px solid #7a5c2c; color: #f3dcc1; }
  @media (prefers-reduced-motion: reduce) { summary::after { transition: none; } }
</style>
</head>
<body>
<header>
  <div class="onglets" role="tablist" aria-label="Affichage">
    <button role="tab" id="t-film" data-onglet="film" aria-controls="liste">Film</button>
    <button role="tab" id="t-cinema" data-onglet="cinema" aria-controls="liste">Cinéma</button>
    <button role="tab" id="t-suggestions" data-onglet="suggestions" aria-controls="liste">Suggestions</button>
    <button role="tab" id="t-carte" data-onglet="carte" aria-controls="panneau-carte">Carte</button>
  </div>
  <div id="controles">
    <div class="jours" id="jours" role="group" aria-label="Choisir le jour"></div>
    <div class="barre">
      <input type="search" id="recherche" placeholder="Rechercher un film" aria-label="Rechercher" autocomplete="off">
      <button id="btn-filtres" aria-expanded="false" aria-controls="panneau">Filtres</button>
    </div>
    <div id="panneau">
      <label class="ligne"><input type="checkbox" id="futures" checked> Séances à venir seulement (aujourd'hui)</label>
      <h2>Trier</h2>
      <div class="ligne tri" id="tri" role="group" aria-label="Trier">
        <button data-tri="prochaine" aria-pressed="true">Prochaine séance</button>
        <button data-tri="popularite" aria-pressed="false">Plus de séances</button>
        <button data-tri="alpha" aria-pressed="false">A → Z</button>
      </div>
      <h2>Cinémas</h2>
      <div class="actions"><button id="tout">Tout afficher</button><button id="aucun">Tout masquer</button></div>
      <div id="liste-cinemas"></div>
    </div>
  </div>
</header>
<div id="alerte-maj" role="alert"></div>
<main id="liste" role="tabpanel"><p class="vide">Chargement…</p></main>
<div id="panneau-carte" role="tabpanel" aria-labelledby="t-carte" hidden>
  <div id="carte" role="region" aria-label="Carte des cinémas"></div>
  <p id="carte-msg" hidden></p>
</div>
<p class="maj" id="maj"></p>

<script>
// <pure>
const norm = s => (s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const cmp = (a, b) => a.localeCompare(b, "fr");

// Onglet « Film » : séances d'un jour regroupées par film. Chaque horaire (heure + version)
// devient un bouton qui connaît la liste des cinémas où il a lieu.
function construireGroupes(seances, o) {
  const films = new Map();
  for (const s of seances) {
    if (s.date !== o.jour || o.masques.has(s.cinema)) continue;
    if (o.q && !norm(s.film).includes(o.q)) continue;
    const passee = o.auj && s.heure < o.h;
    if (o.aVenir && passee) continue;
    let f = films.get(s.film);
    if (!f) films.set(s.film, f = { titre: s.film, chips: new Map(), total: 0 });
    const cle = s.heure + "|" + s.version;
    let c = f.chips.get(cle);
    if (!c) f.chips.set(cle, c = { cle, heure: s.heure, version: s.version, passee, cinemas: [] });
    if (!c.cinemas.includes(s.cinema)) c.cinemas.push(s.cinema);
    f.total++;
  }
  const res = [];
  for (const f of films.values()) {
    f.liste = [...f.chips.values()].sort((a, b) => a.heure.localeCompare(b.heure) || a.version.localeCompare(b.version));
    f.terminee = f.liste.every(c => c.passee);
    f.prochaine = (f.liste.find(c => !c.passee) || f.liste[0]).heure;
    res.push(f);
  }
  if (o.tri === "alpha") res.sort((a, b) => cmp(a.titre, b.titre));
  else if (o.tri === "popularite") res.sort((a, b) => b.total - a.total || cmp(a.titre, b.titre));
  else res.sort((a, b) => a.terminee - b.terminee || a.prochaine.localeCompare(b.prochaine) || cmp(a.titre, b.titre));
  return res;
}

// Onglet « Cinéma » : séances d'un jour regroupées par cinéma, puis par film.
function construireParCinema(seances, o) {
  const cins = new Map();
  for (const s of seances) {
    if (s.date !== o.jour || o.masques.has(s.cinema)) continue;
    const nom = (o.cinemas[s.cinema] || {}).nom || s.cinema;
    if (o.q && !norm(s.film).includes(o.q) && !norm(nom).includes(o.q)) continue;
    const passee = o.auj && s.heure < o.h;
    if (o.aVenir && passee) continue;
    let c = cins.get(s.cinema);
    if (!c) cins.set(s.cinema, c = { id: s.cinema, nom, films: new Map(), total: 0 });
    let f = c.films.get(s.film);
    if (!f) c.films.set(s.film, f = { titre: s.film, liste: [] });
    f.liste.push({ heure: s.heure, version: s.version, passee });
    c.total++;
  }
  const res = [];
  for (const c of cins.values()) {
    c.listeFilms = [...c.films.values()];
    for (const f of c.listeFilms) {
      f.liste.sort((a, b) => a.heure.localeCompare(b.heure) || a.version.localeCompare(b.version));
      f.terminee = f.liste.every(x => x.passee);
      f.prochaine = (f.liste.find(x => !x.passee) || f.liste[0]).heure;
    }
    c.listeFilms.sort((a, b) => a.terminee - b.terminee || a.prochaine.localeCompare(b.prochaine) || cmp(a.titre, b.titre));
    const toutes = c.listeFilms.flatMap(f => f.liste);
    c.terminee = toutes.every(x => x.passee);
    c.prochaine = (toutes.filter(x => !x.passee).map(x => x.heure).sort()[0]) || toutes.map(x => x.heure).sort()[0];
    res.push(c);
  }
  if (o.tri === "alpha") res.sort((a, b) => cmp(a.nom, b.nom));
  else if (o.tri === "popularite") res.sort((a, b) => b.total - a.total || cmp(a.nom, b.nom));
  else res.sort((a, b) => a.terminee - b.terminee || a.prochaine.localeCompare(b.prochaine) || cmp(a.nom, b.nom));
  return res;
}

// Onglet « Suggestions » : séances à venir des films de ta liste (films.txt), tous jours confondus.
function construireSuggestions(seances, titres, o) {
  const voulus = new Set(titres), films = new Map();
  for (const s of seances) {
    if (!voulus.has(s.film) || o.masques.has(s.cinema)) continue;
    if (s.date < o.aujourdhui || (s.date === o.aujourdhui && s.heure < o.h)) continue;
    let f = films.get(s.film);
    if (!f) films.set(s.film, f = { titre: s.film, jours: new Map(), total: 0, premiere: s.date + " " + s.heure });
    let j = f.jours.get(s.date);
    if (!j) f.jours.set(s.date, j = new Map());
    const cle = s.heure + "|" + s.version;
    let c = j.get(cle);
    if (!c) j.set(cle, c = { cle, heure: s.heure, version: s.version, cinemas: [] });
    if (!c.cinemas.includes(s.cinema)) c.cinemas.push(s.cinema);
    f.total++;
    if (s.date + " " + s.heure < f.premiere) f.premiere = s.date + " " + s.heure;
  }
  const res = [...films.values()].map(f => ({
    titre: f.titre, total: f.total, premiere: f.premiere,
    jours: [...f.jours.entries()].sort((a, b) => a[0].localeCompare(b[0])).map(([date, m]) => ({
      date, chips: [...m.values()].sort((a, b) => a.heure.localeCompare(b.heure) || a.version.localeCompare(b.version)) }))
  }));
  res.sort((a, b) => a.premiere.localeCompare(b.premiere) || cmp(a.titre, b.titre));
  return res;
}
// </pure>

// Un thème (couleur des horaires, couleur du badge VO) par jour de la semaine, du dimanche au samedi.
const THEMES = [["#f2b84b", "#7cc4ff"], ["#ff7a6b", "#8fe3c0"], ["#4fd1b0", "#ffb26b"], ["#b79cff", "#ffe27a"],
                ["#ff8fc2", "#7be0ff"], ["#9be564", "#ff9e7a"], ["#5db2ff", "#ffd24d"]];
const LEAFLET = "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4";
const ONGLETS = ["film", "cinema", "suggestions", "carte"];

const $ = s => document.querySelector(s);
const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
const NB_PAGE = 20;
let DATA = null, LIEUX = {}, jour = null, tri = "prochaine", visibles = NB_PAGE, ctx = null;
let onglet = ONGLETS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "film";
const ouverts = new Set(), choix = new Map();
let masques = new Set();
try { masques = new Set(JSON.parse(localStorage.getItem("cinemas_masques") || "[]")); } catch (e) {}
const sauver = () => { try { localStorage.setItem("cinemas_masques", JSON.stringify([...masques])); } catch (e) {} };
const aujourdhui = () => new Date().toLocaleDateString("sv-SE", { timeZone: "Europe/Paris" });
const maintenant = () => new Date().toLocaleTimeString("fr-FR", { timeZone: "Europe/Paris", hour: "2-digit", minute: "2-digit" });
const couleurA = () => getComputedStyle(document.documentElement).getPropertyValue("--a").trim();
let carte = null, marqueurs = [];

function appliquerTheme() {
  const [a, v] = THEMES[new Date(jour + "T12:00:00").getDay()];
  document.documentElement.style.setProperty("--a", a);
  document.documentElement.style.setProperty("--v", v);
  marqueurs.forEach(m => m.setStyle({ fillColor: a }));
}

Promise.all([
  fetch("data.json?v=" + Date.now()).then(r => r.json()),
  fetch("lieux.json?v=" + Date.now()).then(r => r.ok ? r.json() : {}).catch(() => ({})),
  fetch("etat.json?v=" + Date.now()).then(r => r.ok ? r.json() : null).catch(() => null)
]).then(([d, l, etat]) => {
  DATA = d; LIEUX = l || {};
  const auj = aujourdhui();
  jour = d.jours.includes(auj) ? auj : d.jours[0];
  $("#maj").textContent = "Mis à jour le " + new Date(d.maj).toLocaleString("fr-FR", { dateStyle: "long", timeStyle: "short" });
  afficherAlerteMaj(d, etat);
  appliquerTheme(); dessinerJours(); dessinerCinemas(); choisirOnglet(onglet, false);
}).catch(() => { $("#liste").innerHTML = '<p class="vide">Impossible de charger les séances.</p>'; });

/* Bandeau d'alerte si la mise à jour a échoué ou si les données datent de plus d'un jour. */
function afficherAlerteMaj(d, etat) {
  const el = $("#alerte-maj");
  const dat = new Date(d.maj);
  const dateTxt = dat.toLocaleString("fr-FR", { dateStyle: "long", timeStyle: "short" });
  let msg = "", classe = "";
  if (etat && etat.statut === "erreur") {
    msg = "La mise à jour de ce matin a échoué" + (etat.message ? " (" + etat.message + ")" : "") +
          ". Les séances affichées ci-dessous datent du " + dateTxt + ".";
    classe = "rouge";
  } else if (Date.now() - dat.getTime() > 30 * 3600 * 1000) {
    msg = "Les séances n'ont pas été rafraîchies depuis le " + dateTxt +
          ". La mise à jour automatique a peut-être un problème.";
    classe = "orange";
  }
  if (msg) { el.textContent = msg; el.className = "visible " + classe; }
}

/* ---------- onglets ---------- */
function choisirOnglet(nom, majHash = true, focus = false) {
  onglet = nom;
  document.querySelectorAll(".onglets [role=tab]").forEach(b => {
    const actif = b.dataset.onglet === nom;
    b.setAttribute("aria-selected", actif); b.tabIndex = actif ? 0 : -1;
    if (actif && focus) b.focus();
  });
  const carteVisible = nom === "carte";
  $("#controles").hidden = carteVisible || nom === "suggestions";
  $("#liste").hidden = carteVisible; $("#panneau-carte").hidden = !carteVisible;
  $("#liste").setAttribute("aria-labelledby", "t-" + (carteVisible ? "film" : nom));
  $("#recherche").placeholder = nom === "cinema" ? "Film ou cinéma" : "Rechercher un film";
  if (majHash) history.replaceState(null, "", "#" + nom);
  visibles = NB_PAGE;
  afficher();
}
document.querySelectorAll(".onglets [role=tab]").forEach(b => {
  b.addEventListener("click", () => choisirOnglet(b.dataset.onglet));
  b.addEventListener("keydown", e => {
    const i = ONGLETS.indexOf(b.dataset.onglet);
    const n = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: ONGLETS.length - 1 }[e.key];
    if (n == null) return;
    e.preventDefault(); choisirOnglet(ONGLETS[(n + ONGLETS.length) % ONGLETS.length], true, true);
  });
});

/* ---------- barre du haut ---------- */
function dessinerJours() {
  const zone = $("#jours"); zone.innerHTML = "";
  DATA.jours.forEach(j => {
    const b = el("button", null, j === aujourdhui() ? "Aujourd'hui" : new Date(j + "T12:00:00").toLocaleDateString("fr-FR", { weekday: "short", day: "numeric" }));
    b.setAttribute("aria-pressed", j === jour);
    b.onclick = () => { jour = j; visibles = NB_PAGE; ouverts.clear(); choix.clear(); appliquerTheme(); dessinerJours(); afficher(); window.scrollTo(0, 0); };
    zone.appendChild(b);
  });
}

function dessinerCinemas() {
  const p = $("#liste-cinemas"); p.innerHTML = "";
  Object.entries(DATA.cinemas).sort((a, b) => cmp(a[1].nom, b[1].nom)).forEach(([id, c]) => {
    const l = el("label"), cb = el("input");
    cb.type = "checkbox"; cb.checked = !masques.has(id);
    cb.onchange = () => { cb.checked ? masques.delete(id) : masques.add(id); sauver(); visibles = NB_PAGE; afficher(); };
    l.append(cb, document.createTextNode(c.nom));
    p.appendChild(l);
  });
}

/* ---------- éléments communs ---------- */
function affiche(titre, petit) {
  const cls = "po" + (petit ? " po-s" : "");
  const vide = () => { const d = el("div", cls + " po-vide", titre); d.setAttribute("aria-hidden", "true"); return d; };
  const url = (DATA.affiches || {})[titre];
  if (!url) return vide();
  const img = document.createElement("img");
  img.className = cls; img.alt = ""; img.loading = "lazy"; img.referrerPolicy = "no-referrer"; img.src = url;
  img.onerror = () => img.replaceWith(vide());
  return img;
}

const duree = titre => (DATA.durees || {})[titre];
const s = n => n > 1 ? "s" : "";

function texteTransport(t, metro) {
  if (!t) return "Non disponible";
  const l = t.lignes && t.lignes.length ? (metro ? "ligne" + s(t.lignes.length) + " " : "bus ") + t.lignes.join(", ") : "";
  return [t.nom, l, t.m ? "~" + t.m + " m" : ""].filter(Boolean).join(" · ");
}

// Adresse, métro et bus les plus proches d'un cinéma.
function infosLieu(id) {
  const info = DATA.cinemas[id] || {}, lieu = LIEUX[id] || {};
  const c = el("div", "contenu");
  [["Adresse", (lieu.adresse || info.adresse || "").replace(/[,\s]*\b\d{5}\b.*$/, "").trim() || "Non disponible"],
   ["Métro", texteTransport(lieu.metro, true)],
   ["Bus", texteTransport(lieu.bus, false)]].forEach(([k, v]) => {
    const r = el("div", "info"); r.append(el("b", null, k), el("span", null, v)); c.appendChild(r);
  });
  return c;
}

// Déroulant d'un cinéma. seul = true : version discrète « Adresse et transports ».
function blocLieu(id, titre, seul) {
  const d = el("details", "lieu" + (seul ? " seul" : ""));
  d.append(el("summary", null, titre), infosLieu(id));
  return d;
}

const chipStatique = x => {
  const c = el("span", "chip" + (x.passee ? " passee" : ""), x.heure);
  if (x.version === "VO") c.appendChild(el("small", null, "VO"));
  return c;
};

/* ---------- onglet Film ---------- */
function carteFilm(f) {
  const d = el("details", "film");
  d.open = ouverts.has(f.titre);
  d.addEventListener("toggle", () => { d.open ? ouverts.add(f.titre) : ouverts.delete(f.titre); });

  const sm = el("summary"), tx = el("span", "tx");
  tx.appendChild(el("span", "nom-film", f.titre));
  const l1 = el("span", "meta");
  if (f.terminee) l1.append("Terminé");
  else { l1.append(ctx.auj ? "Prochaine " : "Dès "); l1.appendChild(el("b", null, f.prochaine)); }
  tx.append(l1, el("span", "meta", f.total + " séance" + s(f.total) + (duree(f.titre) ? " · " + duree(f.titre) : "")));
  sm.append(affiche(f.titre), tx);
  d.appendChild(sm);

  const corps = el("div", "corps"), chips = el("div", "chips");
  const choisie = f.liste.find(c => c.cle === choix.get(f.titre));
  f.liste.forEach(c => {
    const b = el("button", "chip" + (c.passee ? " passee" : ""), c.heure);
    b.type = "button"; b.dataset.cle = c.cle;
    b.setAttribute("aria-pressed", c === choisie);
    if (c.version === "VO") b.appendChild(el("small", null, "VO"));
    b.onclick = () => {
      c === choisie ? choix.delete(f.titre) : choix.set(f.titre, c.cle);
      const n = carteFilm(f); d.replaceWith(n);
      const nb = [...n.querySelectorAll(".chip")].find(x => x.dataset.cle === c.cle);
      if (nb) nb.focus();
    };
    chips.appendChild(b);
  });
  corps.appendChild(chips);
  if (choisie) {
    const rv = el("div", "rv");
    choisie.cinemas.forEach(id => rv.appendChild(blocLieu(id, (DATA.cinemas[id] || {}).nom || id)));
    corps.appendChild(rv);
  } else corps.appendChild(el("p", "aide", "Touche un horaire pour voir le cinéma."));
  d.appendChild(corps);
  return d;
}

/* ---------- onglet Cinéma ---------- */
function carteCinema(c) {
  const cle = "c:" + c.id, d = el("details", "film");
  d.open = ouverts.has(cle);
  d.addEventListener("toggle", () => { d.open ? ouverts.add(cle) : ouverts.delete(cle); });
  const sm = el("summary"), tx = el("span", "tx");
  tx.appendChild(el("span", "nom-film", c.nom));
  const l1 = el("span", "meta");
  if (c.terminee) l1.append("Terminé");
  else { l1.append(ctx.auj ? "Prochaine " : "Dès "); l1.appendChild(el("b", null, c.prochaine)); }
  const n = c.listeFilms.length;
  tx.append(l1, el("span", "meta", n + " film" + s(n) + " · " + c.total + " séance" + s(c.total)));
  sm.appendChild(tx); d.appendChild(sm);

  const corps = el("div", "corps");
  corps.appendChild(blocLieu(c.id, "Adresse et transports", true));
  c.listeFilms.forEach(f => {
    const r = el("div", "rangee"), t = el("div", "tx"), chips = el("div", "chips");
    t.appendChild(el("span", "nom-film", f.titre));
    if (duree(f.titre)) t.appendChild(el("span", "meta", duree(f.titre)));
    f.liste.forEach(x => chips.appendChild(chipStatique(x)));
    t.appendChild(chips);
    r.append(affiche(f.titre, true), t); corps.appendChild(r);
  });
  d.appendChild(corps);
  return d;
}

/* ---------- onglet Suggestions ---------- */
function libelleJour(date) {
  return date === aujourdhui() ? "Aujourd'hui" : new Date(date + "T12:00:00").toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "short" });
}

function carteSuggestion(f) {
  const cle = "s:" + f.titre, d = el("details", "film");
  d.open = ouverts.has(cle);
  d.addEventListener("toggle", () => { d.open ? ouverts.add(cle) : ouverts.delete(cle); });
  const sm = el("summary"), tx = el("span", "tx"), [date1, heure1] = f.premiere.split(" ");
  tx.appendChild(el("span", "nom-film", f.titre));
  const l1 = el("span", "meta");
  l1.append("Prochaine séance : " + libelleJour(date1) + " ");
  l1.appendChild(el("b", null, heure1));
  tx.append(l1, el("span", "meta", f.total + " séance" + s(f.total) + (duree(f.titre) ? " · " + duree(f.titre) : "")));
  sm.append(affiche(f.titre), tx);
  d.appendChild(sm);

  const corps = el("div", "corps");
  f.jours.forEach(j => {
    const ligne = el("div", "jour-ligne"), chips = el("div", "chips"), k = cle + "|" + j.date;
    ligne.appendChild(el("h3", null, libelleJour(j.date)));
    const choisie = j.chips.find(c => c.cle === choix.get(k));
    j.chips.forEach(c => {
      const b = el("button", "chip", c.heure);
      b.type = "button"; b.dataset.cle = c.cle; b.dataset.date = j.date;
      b.setAttribute("aria-pressed", c === choisie);
      if (c.version === "VO") b.appendChild(el("small", null, "VO"));
      b.onclick = () => {
        c === choisie ? choix.delete(k) : choix.set(k, c.cle);
        const n = carteSuggestion(f); d.replaceWith(n);
        const nb = [...n.querySelectorAll(".chip")].find(x => x.dataset.cle === c.cle && x.dataset.date === j.date);
        if (nb) nb.focus();
      };
      chips.appendChild(b);
    });
    ligne.appendChild(chips);
    if (choisie) {
      const rv = el("div", "rv");
      choisie.cinemas.forEach(id => rv.appendChild(blocLieu(id, (DATA.cinemas[id] || {}).nom || id)));
      ligne.appendChild(rv);
    }
    corps.appendChild(ligne);
  });
  d.appendChild(corps);
  return d;
}

function afficherSuggestions() {
  const zone = $("#liste"); zone.innerHTML = "";
  if (!DATA.suivis) { zone.appendChild(el("p", "vide", "Suggestions pas encore disponibles : relance la mise à jour des séances.")); return; }
  const absents = DATA.absents || [];
  const liste = construireSuggestions(DATA.seances, DATA.suivis, { masques, aujourdhui: aujourdhui(), h: maintenant() });
  if (!liste.length) {
    zone.appendChild(el("p", "vide", DATA.suivis.length || absents.length
      ? "Aucun film de ta liste n'est à l'affiche dans tes cinémas cette semaine."
      : "Ta liste est vide : ajoute des films dans le fichier films.txt de ton dépôt."));
  } else liste.forEach(f => zone.appendChild(carteSuggestion(f)));
  if (absents.length) zone.appendChild(el("p", "aide", "Pas à l'affiche cette semaine : " + absents.join(", ") + "."));
}

/* ---------- affichage des listes ---------- */
function afficher() {
  if (!DATA) return;
  if (onglet === "carte") { afficherCarte(); return; }
  if (onglet === "suggestions") { afficherSuggestions(); return; }
  const auj = jour === aujourdhui();
  const q = norm($("#recherche").value.trim());
  const o = { jour, auj, q, h: maintenant(), masques, tri, aVenir: auj && $("#futures").checked, cinemas: DATA.cinemas };
  ctx = { auj };
  const parCinema = onglet === "cinema";
  const groupes = parCinema ? construireParCinema(DATA.seances, o) : construireGroupes(DATA.seances, o);
  if (q && groupes.length <= 3) groupes.forEach(g => ouverts.add(parCinema ? "c:" + g.id : g.titre));
  const zone = $("#liste"); zone.innerHTML = "";
  if (!groupes.length) { zone.appendChild(el("p", "vide", "Aucune séance avec ces filtres.")); return; }
  groupes.slice(0, visibles).forEach(g => zone.appendChild(parCinema ? carteCinema(g) : carteFilm(g)));
  if (groupes.length > visibles) {
    const b = el("button", "plus", "Afficher plus (" + (groupes.length - visibles) + (parCinema ? " cinémas)" : " films)"));
    b.onclick = () => { visibles += NB_PAGE; afficher(); };
    zone.appendChild(b);
  }
}

/* ---------- onglet Carte ---------- */
function chargerLeaflet() {
  if (window.L) return Promise.resolve();
  return new Promise((ok, ko) => {
    const css = el("link"); css.rel = "stylesheet"; css.href = LEAFLET + "/leaflet.css"; document.head.appendChild(css);
    const js = el("script"); js.src = LEAFLET + "/leaflet.js"; js.onload = ok; js.onerror = ko; document.head.appendChild(js);
  });
}

function ajusterCarte() {
  $("#carte").style.height = Math.max(240, window.innerHeight - $("header").offsetHeight - ($("#carte-msg").hidden ? 0 : 50)) + "px";
}

function popupCinema(id) {
  const c = el("div"), info = DATA.cinemas[id] || {};
  c.appendChild(el("b", null, info.nom || id));
  c.appendChild(infosLieu(id));
  return c;
}

async function afficherCarte() {
  const msg = $("#carte-msg");
  try { await chargerLeaflet(); }
  catch (e) { msg.textContent = "Impossible de charger la carte (connexion ?)."; msg.hidden = false; return; }
  if (!carte) {
    carte = L.map("carte").setView([48.8566, 2.3522], 12);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(carte);
    const pts = [];
    Object.keys(DATA.cinemas).forEach(id => {
      const l = LIEUX[id];
      if (!l || l.lat == null) return;
      const m = L.circleMarker([l.lat, l.lon], { radius: 9, weight: 2, color: "#0d0b0c", fillColor: couleurA(), fillOpacity: 1 }).addTo(carte);
      m.bindPopup(() => popupCinema(id));
      marqueurs.push(m); pts.push([l.lat, l.lon]);
    });
    if (pts.length) carte.fitBounds(pts, { padding: [30, 30] });
    else { msg.textContent = "Positions non disponibles : relance la mise à jour des séances."; msg.hidden = false; }
  }
  ajusterCarte(); carte.invalidateSize();
}
window.addEventListener("resize", () => { if (onglet === "carte") { ajusterCarte(); if (carte) carte.invalidateSize(); } });

/* ---------- réglages ---------- */
$("#recherche").addEventListener("input", () => { visibles = NB_PAGE; afficher(); });
$("#futures").addEventListener("change", () => { visibles = NB_PAGE; afficher(); });
$("#btn-filtres").addEventListener("click", e => {
  e.currentTarget.setAttribute("aria-expanded", $("#panneau").classList.toggle("ouvert"));
});
document.querySelectorAll("#tri button").forEach(b => b.addEventListener("click", () => {
  tri = b.dataset.tri; visibles = NB_PAGE;
  document.querySelectorAll("#tri button").forEach(x => x.setAttribute("aria-pressed", x === b));
  afficher();
}));
$("#tout").onclick = () => { masques.clear(); sauver(); dessinerCinemas(); visibles = NB_PAGE; afficher(); };
$("#aucun").onclick = () => { Object.keys(DATA.cinemas).forEach(i => masques.add(i)); sauver(); dessinerCinemas(); afficher(); };
</script>
</body>
</html>
