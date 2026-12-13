// Tableau de bord du studio : interroge /api/state toutes les 2 secondes.

// Icône Font Awesome, rôle et silhouette (filigrane) de chaque agent. À personnaliser librement.
const AGENTS = {
  "directeur":            { icone: "fa-clapperboard",           role: "Directeur : conçoit, délègue, intègre, commite", silhouette: "homme" },
  "programmeur-gameplay": { icone: "fa-code",                   role: "Code GDScript, mécaniques, tests",              silhouette: "femme" },
  "level-designer":       { icone: "fa-map",                    role: "Niveaux, greybox, rythme",                      silhouette: "homme" },
  "ingenieur-outils":     { icone: "fa-screwdriver-wrench",     role: "Outils, pipeline, plugins",                     silhouette: "femme" },
  "designer-ui":          { icone: "fa-table-columns",          role: "Menus, HUD, thèmes",                            silhouette: "homme" },
  "artiste-vfx":          { icone: "fa-wand-magic-sparkles",    role: "Shaders, particules, effets",                   silhouette: "femme" },
  "concept-artist":       { icone: "fa-palette",                role: "Concept art (ChatGPT images)",                  silhouette: "homme" },
  "artiste-textures":     { icone: "fa-paintbrush",             role: "Textures, icônes, sprites",                     silhouette: "femme" },
  "animateur-2d":         { icone: "fa-person-running",         role: "Animation des sprites",                         silhouette: "homme" },
  "modeleur-3d":          { icone: "fa-cube",                   role: "Modèles 3D (Meshy, Blender)",                   silhouette: "homme" },
  "sound-designer":       { icone: "fa-volume-high",            role: "SFX et voix (ElevenLabs)",                      silhouette: "femme" },
  "compositeur":          { icone: "fa-music",                  role: "Musique (Suno, ElevenLabs)",                    silhouette: "homme" },
  "scenariste":           { icone: "fa-feather-pointed",        role: "Histoire, dialogues, textes",                   silhouette: "homme" },
  "traducteur":           { icone: "fa-language",               role: "Traductions et localisation",                   silhouette: "femme" },
  "marketing-social":     { icone: "fa-bullhorn",               role: "Promo et réseaux sociaux",                     silhouette: "femme" },
  "testeur-qa":           { icone: "fa-bug",                    role: "Contrôle qualité",                              silhouette: "femme" },
  "chercheur-web":        { icone: "fa-magnifying-glass",       role: "Recherche web, documentation",                  silhouette: "homme" },
};
// Décalage vers le bas du filigrane, pour que chaque silhouette soit coupée par le bas de la tuile.
const DECALAGE_SILHOUETTE = { homme: "0%", femme: "7%" };
const AGENT_INCONNU = { icone: "fa-user", role: "", silhouette: "homme" };
const OUTILS = {
  meshy: { icone: "fa-cube", nom: "Meshy" },
  elevenlabs: { icone: "fa-wave-square", nom: "ElevenLabs" },
  openai_images: { icone: "fa-image", nom: "OpenAI images" },
  suno: { icone: "fa-music", nom: "Suno" },
  procedural: { icone: "fa-gears", nom: "Procédural" },
  godot: { icone: "fa-video", nom: "Godot (vidéo)" },
};
const ETATS = { en_cours: "Au travail", attente: "En attente", bloque: "Bloqué", termine: "Terminé", inactif: "Inactif" };

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const fmt = (n) => (n ?? 0).toLocaleString("fr-FR");
const court = (n) => n >= 1e6 ? (n / 1e6).toFixed(1) + " M" : n >= 1e3 ? (n / 1e3).toFixed(1) + " k" : String(n || 0);
const heure = (ts) => ts ? new Date(ts).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "";
const infos = (nom) => AGENTS[nom] || AGENT_INCONNU;
function depuis(ts) {
  if (!ts) return "";
  const s = Math.max(0, (Date.now() - new Date(ts).getTime()) / 1000);
  if (s < 60) return "à l'instant";
  if (s < 3600) return `il y a ${Math.floor(s / 60)} min`;
  if (s < 86400) return `il y a ${Math.floor(s / 3600)} h`;
  return `il y a ${Math.floor(s / 86400)} j`;
}

// ---------------------------------------------------------------- alerte « aval attendu »
let dernierAval = null;
const titreBase = document.title;
let clignote = null;

function bip() {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    [0, 0.25].forEach((t) => {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.value = 880; o.connect(g); g.connect(ctx.destination);
      g.gain.setValueAtTime(0.15, ctx.currentTime + t); g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + t + 0.2);
      o.start(ctx.currentTime + t); o.stop(ctx.currentTime + t + 0.2);
    });
  } catch (e) {}
}

function arreterClignotement() {
  if (clignote) { clearInterval(clignote); clignote = null; document.title = titreBase; }
}

function rendreAlerte(w) {
  const el = $("alerte");
  if (!w) { el.className = "alerte cache"; dernierAval = null; arreterClignotement(); return; }
  const aval = w.kind === "aval";
  el.className = "alerte " + (aval ? "aval" : "reponse");
  $("alerte-titre").textContent = aval ? "Le directeur attend ton aval" : "Le directeur attend ta réponse";
  $("alerte-msg").textContent = w.message || "";
  $("alerte-aide").textContent = (aval ? "Va dans Claude Code pour accepter ou refuser. " : "Réponds-lui dans Claude Code. ") + "Depuis " + heure(w.since) + ".";
  if (aval && dernierAval !== w.since) {
    dernierAval = w.since;
    if ($("alerte-son").checked) {
      bip();
      if ("Notification" in window && Notification.permission === "granted")
        new Notification("Studio : le directeur attend ton aval", { body: w.message || "" });
    }
    if (!clignote) {
      let on = false;
      clignote = setInterval(() => { document.title = (on = !on) ? "⚠ Aval attendu" : titreBase; }, 1000);
    }
  }
  if (!aval) arreterClignotement();
}

// ---------------------------------------------------------------- équipe
function rendreEquipe(agents) {
  $("equipe").innerHTML = agents.map((a) => {
    const i = infos(a.agent);
    const t = a.tokens || {};
    const tot = (t.input || 0) + (t.output || 0) + (t.cache_write || 0);
    return `<article class="agent ${esc(a.state)} ${a.agent === "directeur" ? "directeur" : ""} ${a.agent === filtreAgent ? "filtre-actif" : ""}"
                     data-agent="${esc(a.agent)}" title="Voir l'historique de ${esc(a.agent)}"
                     style="--avatar: url('img/silhouette_${i.silhouette}.png'); --avatar-decalage: ${DECALAGE_SILHOUETTE[i.silhouette] || "0%"}">
      <div class="agent-tete">
        <div class="agent-id">
          <span class="agent-icone"><i class="fa-solid ${esc(i.icone)}"></i></span>
          <div><div class="agent-nom">${esc(a.agent)}</div><div class="agent-role">${esc(i.role)}</div></div>
        </div>
        <span class="puce ${esc(a.state)}">${esc(ETATS[a.state] || a.state)}</span>
      </div>
      <div class="agent-msg">${esc(a.message) || '<span class="vide">—</span>'}</div>
      ${a.task ? `<div class="agent-tache"><i class="fa-regular fa-file-lines"></i> ${esc(a.task)}</div>` : ""}
      <div class="agent-pied">
        <span><i class="fa-regular fa-clock"></i> ${a.updated ? depuis(a.updated) : "pas encore sollicité"}</span>
        <span title="entrée + sortie + écriture cache ; lecture cache : ${fmt(t.cache_read)}"><i class="fa-solid fa-coins"></i> ${court(tot)} tokens</span>
      </div>
    </article>`;
  }).join("");
}

// ---------------------------------------------------------------- bandeau tokens / crédits
function rendreTokens(total) {
  const tot = total.input + total.output + total.cache_write;
  $("tokens").innerHTML = [
    ["total", tot, "entrée + sortie + écriture cache"], ["sortie", total.output], ["entrée", total.input], ["cache lu", total.cache_read],
  ].map(([l, v, title]) => `<span class="mini" ${title ? `title="${title}"` : ""}><b>${court(v)}</b> <span>${l}</span></span>`).join("");
}

let soldes = {};
function libelleSolde(s) {
  if (!s || s.note || s.ok === false) return "";
  if (s.balance !== undefined) return `solde ${fmt(s.balance)}`;
  if (s.used !== undefined && s.limit) return `${fmt(s.limit - s.used)} restants`;
  return "";
}
function libelleCout(c) {
  const e = Object.entries(c || {});
  if (!e.length) return "0";
  return e.map(([k, v]) => `${fmt(v)} ${k.replace(/^(meshy|elevenlabs|openai|suno)_/, "").replace(/_/g, " ")}`).join(", ");
}
function rendreCredits(credits) {
  const noms = new Set([...Object.keys(credits.per_tool), ...Object.keys(soldes.tools || {})]);
  if (!noms.size) { $("credits").innerHTML = '<span class="mini"><span>aucune génération</span></span>'; return; }
  $("credits").innerHTML = [...noms].sort().map((o) => {
    const d = credits.per_tool[o] || { generations: 0, cost: {} };
    const out = OUTILS[o] || { icone: "fa-plug", nom: o };
    const solde = libelleSolde((soldes.tools || {})[o]);
    return `<span class="mini" title="${d.generations} génération(s)"><i class="fa-solid ${out.icone}"></i> <b>${esc(out.nom)}</b>
            ${esc(libelleCout(d.cost))}${solde ? ` <span class="solde">· ${esc(solde)}</span>` : ""}</span>`;
  }).join("");
}

// ---------------------------------------------------------------- historique
// Panneaux de droite : un seul ouvert à la fois ("historique", "commits" ou "" = aucun).
const PANNEAUX = ["historique", "commits"];
let panneauOuvert = PANNEAUX.includes(localStorage.getItem("panneauOuvert")) ? localStorage.getItem("panneauOuvert") : "";

function ouvrirPanneau(nom) {
  panneauOuvert = nom || "";
  localStorage.setItem("panneauOuvert", panneauOuvert);
  for (const p of PANNEAUX) {
    $(p).classList.toggle("ferme", p !== panneauOuvert);
    $("onglet-" + p).classList.toggle("actif", p === panneauOuvert);
    $("onglet-" + p).setAttribute("aria-expanded", String(p === panneauOuvert));
  }
  document.body.classList.toggle("panneau-ouvert", !!panneauOuvert);
}
const pastille = (n) => (n > 999 ? "999+" : String(n));

let filtreAgent = null;      // agent dont on affiche l'historique (null = toute l'équipe)
let dernierEtat = null;       // dernières données reçues, pour réafficher tout de suite quand le filtre change

function filtrerHistorique(agent) {
  filtreAgent = agent;
  $("historique-titre").textContent = agent ? `Historique de ${agent}` : "Historique";
  $("retirer-filtre").classList.toggle("cache", !agent);
  document.querySelectorAll(".agent").forEach((el) => el.classList.toggle("filtre-actif", el.dataset.agent === agent));
  if (dernierEtat) rendreHistorique(dernierEtat.credits, dernierEtat.events);
}

function rendreHistorique(credits, evs) {
  const gens = filtreAgent ? credits.recent.filter((g) => g.agent === filtreAgent) : credits.recent;
  const acts = filtreAgent ? evs.filter((e) => e.agent === filtreAgent) : evs;
  $("generations").innerHTML = gens.length ? gens.map((g) => {
    const out = OUTILS[g.tool] || { icone: "fa-plug", nom: g.tool };
    return `<li><span class="quand">${heure(g.ts)}</span><span class="qui"><i class="fa-solid ${infos(g.agent).icone}"></i>${esc(g.agent)}</span>
      <i class="fa-solid ${out.icone}"></i> ${esc(out.nom)} / ${esc(g.kind)} → ${esc((g.outputs || []).join(", "))}
      <div class="note">${esc(g.prompt)}${Object.keys(g.cost || {}).length ? " · " + esc(libelleCout(g.cost)) : ""}</div></li>`;
  }).join("") : '<li class="vide">Rien pour l\'instant.</li>';
  $("evenements").innerHTML = acts.length ? acts.map((e) =>
    `<li><span class="quand">${heure(e.ts)}</span><span class="qui"><i class="fa-solid ${infos(e.agent).icone}"></i>${esc(e.agent)}</span>${esc(e.message)}</li>`).join("")
    : '<li class="vide">Pas encore d\'activité.</li>';
  $("nb-historique").textContent = pastille(evs.length);   // toute l'activité, même si la liste est filtrée
}

// ---------------------------------------------------------------- commits
const dateCourte = (ts) => ts ? new Date(ts).toLocaleString("fr-FR", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "";

function rendreCommits(c) {
  c = c || { repo: false, list: [], total: 0, branch: "" };
  $("nb-commits").textContent = pastille(c.total || 0);
  $("branche-courante").innerHTML = c.branch ? `sur <span class="branche"><i class="fa-solid fa-code-branch"></i>${esc(c.branch)}</span>` : "";
  if (!c.repo) { $("liste-commits").innerHTML = '<li class="vide">Pas encore de dépôt Git (il est créé à l\'installation).</li>'; return; }
  $("liste-commits").innerHTML = c.list.length ? c.list.map((k) =>
    `<li><span class="hash">${esc(k.hash)}</span><span class="msg">${esc(k.message)}</span>
      <div class="meta"><span><i class="fa-regular fa-clock"></i> ${dateCourte(k.ts)}</span>
      ${k.branch ? `<span class="branche"><i class="fa-solid fa-code-branch"></i>${esc(k.branch)}</span>` : ""}
      <span>${esc(k.author)}</span></div></li>`).join("")
    : '<li class="vide">Aucun commit pour l\'instant.</li>';
}

// ---------------------------------------------------------------- boucle
async function rafraichir() {
  try {
    const s = await (await fetch("/api/state", { cache: "no-store" })).json();
    const p = s.project || {};
    $("projet").textContent = p.name || "Studio";
    $("sous-titre").textContent = `${p.dimension || ""} · commits : ${(s.git || {}).commit_mode || "?"}`;
    rendreAlerte(s.waiting);
    rendreEquipe(s.agents);
    rendreTokens(s.tokens_total);
    rendreCredits(s.credits);
    dernierEtat = s;
    rendreHistorique(s.credits, s.events);
    rendreCommits(s.commits);
    $("maj").textContent = "à jour · " + new Date().toLocaleTimeString("fr-FR");
  } catch (e) {
    $("maj").textContent = "serveur injoignable : relance python dashboard/server.py";
  }
}

async function chargerSoldes(force) {
  try { soldes = await (await fetch("/api/balances" + (force ? "?refresh=1" : ""), { cache: "no-store" })).json(); }
  catch (e) { soldes = {}; }
  rafraichir();
}

$("rafraichir-soldes").addEventListener("click", () => chargerSoldes(true));
$("onglet-historique").addEventListener("click", () => {
  if (panneauOuvert === "historique") return ouvrirPanneau("");
  filtrerHistorique(null);   // ouvrir par l'onglet = historique de toute l'équipe
  ouvrirPanneau("historique");
});
$("onglet-commits").addEventListener("click", () => ouvrirPanneau(panneauOuvert === "commits" ? "" : "commits"));
$("fermer").addEventListener("click", () => ouvrirPanneau(""));
$("fermer-commits").addEventListener("click", () => ouvrirPanneau(""));
$("retirer-filtre").addEventListener("click", () => filtrerHistorique(null));
$("equipe").addEventListener("click", (e) => {
  const carte = e.target.closest(".agent");
  if (!carte) return;
  filtrerHistorique(carte.dataset.agent);
  ouvrirPanneau("historique");
});
$("alerte-son").checked = localStorage.getItem("alerteSon") === "1";
$("alerte-son").addEventListener("change", (e) => {
  localStorage.setItem("alerteSon", e.target.checked ? "1" : "0");
  if (e.target.checked && "Notification" in window && Notification.permission === "default") Notification.requestPermission();
});
ouvrirPanneau(panneauOuvert);
rafraichir();
chargerSoldes(false);
setInterval(rafraichir, 2000);
