// Auditoría de consolidación integral de Legend of Presos.
// Uso: npm test   (o: node tools/audit.mjs [--quick])
// Revisa sintaxis, JSON, rutas de recursos, integridad de los 33 luchadores, historia y escenarios, y juega
// un combate CPU vs CPU por luchador dos veces con la misma semilla para comprobar el determinismo.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import crypto from "node:crypto";
import { execFileSync } from "node:child_process";

import { fileURLToPath } from "node:url";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..") + "/";
const QUICK = process.argv.includes("--quick");
const problems = [];
const warns = [];
const P = (cat, msg) => problems.push(`[${cat}] ${msg}`);
const W = (cat, msg) => warns.push(`[${cat}] ${msg}`);
const exists = (rel) => fs.existsSync(path.join(root, decodeURIComponent(rel.split("?")[0].split("#")[0])));

// ---------------------------------------------------------------- A. sintaxis JS
const jsFiles = fs.readdirSync(root + "engine").filter(f => f.endsWith(".js") && f !== "pixi.min.js").map(f => "engine/" + f);
jsFiles.push("server.mjs", "build-static.mjs", "sw.js");
for (const f of jsFiles) {
  try { execFileSync(process.execPath, ["--check", root + f], { stdio: "pipe" }); }
  catch (e) { P("SINTAXIS", `${f}: ${String(e.stderr || e.message).split("\n").slice(0, 4).join(" | ")}`); }
}

// ---------------------------------------------------------------- B. JSON válido
function walk(dir, out = []) {
  for (const d of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, d.name);
    if (d.isDirectory()) walk(p, out); else out.push(p);
  }
  return out;
}
const allFiles = walk(root + "assets").concat(walk(root + "data"));
const json = {};
for (const f of allFiles.filter(f => f.endsWith(".json")).concat([root + "manifest.webmanifest"])) {
  try { json[path.relative(root, f).replace(/\\/g, "/")] = JSON.parse(fs.readFileSync(f, "utf8").replace(/^\uFEFF/, "")); }
  catch (e) { P("JSON", `${path.relative(root, f)}: ${e.message}`); }
}

// ---------------------------------------------------------------- C. referencias de archivos en código / css / html / datos
const refRe = /(?:assets|data|engine|styles)\/[A-Za-z0-9_\-./%() ]+?\.(?:png|webp|jpg|jpeg|gif|svg|wav|ogg|mp3|m4a|json|js|css)/g;
const codeFiles = jsFiles.concat(["styles/game.css", "index.html", "game.html", "manifest.webmanifest"]);
for (const f of codeFiles) {
  const src = fs.readFileSync(root + f, "utf8");
  for (const m of new Set(src.match(refRe) || [])) {
    if (m.includes("${") || m.includes("+")) continue;
    if (!exists(m)) P("REF", `${f} -> ${m} (no existe)`);
  }
}
const LEGACY = new Set(["data/runtime_manifest.json", "data/offline_assets.json"]);   // inventarios heredados: el motor no los carga
for (const [jf, data] of Object.entries(json)) {
  if (LEGACY.has(jf)) continue;
  let d = data;
  if (jf === "data/fx_library.json") { d = structuredClone(data); for (const k of Object.keys(d.libs || {})) if (d.libs[k] && d.libs[k].runtime === false) delete d.libs[k]; }
  const s = JSON.stringify(d);
  for (const m of new Set(s.match(refRe) || [])) {
    if (/\s/.test(m)) continue;   // texto libre (documentación), no ruta
    if (!exists(m)) (jf.startsWith("data/") ? P : W)("REF", `${jf} -> ${m} (no existe)`);
  }
}

// ---------------------------------------------------------------- D. integridad de personajes
const cfg = json["data/config.json"];
const roster = json["data/roster.json"];
const hiddenFx = json["data/hidden_particle_fx.json"];
const playable = roster.characters.filter(c => c.status === "playable");
const defs = {};
const REQUIRED_CLIPS = ["idle", "walk", "damage_fall", "dizzy"];
for (const c of roster.characters) {
  const rel = (c.dir || "") + (c.char || "");
  if (c.status !== "playable") continue;
  if (!c.dir || !c.char) { P("ROSTER", `${c.id} sin dir/char`); continue; }
  if (!exists(rel)) { P("ROSTER", `${c.id}: ${rel} no existe`); continue; }
  const def = json[rel.replace(/^\.\//, "")] || JSON.parse(fs.readFileSync(root + rel, "utf8"));
  defs[c.id] = def;
  if (c.status !== "playable") continue;
  if (def.id !== c.id) W("CHAR", `${c.id}: def.id=${def.id}`);
  for (const [an, at] of Object.entries(def.atlases || {})) {
    if (!exists(c.dir + at.file)) P("ATLAS", `${c.id}.${an}: ${at.file} no existe`);
    if (at.anchorsFile && !exists(c.dir + at.anchorsFile)) P("ATLAS", `${c.id}.${an}: ${at.anchorsFile} no existe`);
  }
  for (const k of REQUIRED_CLIPS) if (!def.clips[k]) P("CLIP", `${c.id}: falta clip obligatorio '${k}'`);
  for (const [cn, cl] of Object.entries(def.clips)) {
    const at = def.atlases[cl.atlas];
    if (!at) { P("CLIP", `${c.id}.${cn}: atlas '${cl.atlas}' no existe`); continue; }
    const cap = (at.columns || 1) * (at.rows || 1);
    const bad = (cl.frames || []).filter(i => !(Number.isInteger(i) && i >= 0 && i < cap));
    if (!cl.frames || !cl.frames.length) P("CLIP", `${c.id}.${cn}: sin cuadros`);
    if (bad.length) P("CLIP", `${c.id}.${cn}: cuadros fuera del atlas ${cl.atlas} (${cap}): ${bad.slice(0, 5)}`);
  }
  for (const [mn, mv] of Object.entries(def.moves)) {
    if (!def.clips[mv.clip]) P("MOVE", `${c.id}.${mn}: clip '${mv.clip}' no existe`);
    for (const t of mv.cancelInto || []) if (!def.moves[t]) P("MOVE", `${c.id}.${mn}: cancelInto '${t}' no existe`);
    if (mv.hitFrames) for (const h of mv.hitFrames) {
      const cl = def.clips[mv.clip];
      if (cl && h >= cl.frames.length) W("MOVE", `${c.id}.${mn}: hitFrame ${h} >= ${cl.frames.length} cuadros`);
    }
    for (const k of ["damage", "hitstun", "blockstun", "meterCost"]) if (mv[k] != null && !Number.isFinite(mv[k])) P("MOVE", `${c.id}.${mn}.${k} no numérico`);
  }
  const I = def.inputs || {};
  for (const grp of ["grounded", "air", "forward"]) for (const [b, mn] of Object.entries(I[grp] || {})) if (!def.moves[mn]) P("INPUT", `${c.id}.inputs.${grp}.${b} -> '${mn}' no existe`);
  for (const grp of ["specials", "supers", "hidden"]) for (const s of I[grp] || []) if (!def.moves[s.move]) P("INPUT", `${c.id}.inputs.${grp} -> '${s.move}' no existe`);
  if (!(I.supers || []).length) P("INPUT", `${c.id}: sin súper`);
  if (!(I.hidden || []).length) P("INPUT", `${c.id}: sin oculto`);
  for (const k of ["seq_1", "seq_2", "seq_3"]) if (!def.moves[k]) P("SEQ", `${c.id}: falta ${k}`);
  if (!hiddenFx.characters[c.id]) W("FX", `${c.id}: sin entrada en hidden_particle_fx.json`);
  if (c.mug && !exists(c.mug)) P("ROSTER", `${c.id}: mug ${c.mug} no existe`);
}
// stages
const stages = json["data/stages.json"];
const stageList = Array.isArray(stages) ? stages : (stages.stages || []);
for (const s of stageList) {
  const str = JSON.stringify(s);
  for (const m of new Set(str.match(refRe) || [])) if (!exists(m)) P("STAGE", `${s.id}: ${m}`);
}
// story
const story = json["data/story.json"];
const chapters = [];
for (const camp of Object.values((story && story.arcade) || {})) if (camp && typeof camp === "object") for (const [k, ch] of Object.entries(camp)) if (ch && typeof ch === "object") chapters.push(Object.assign({ id: k }, ch));
if (!chapters.length) P("STORY", "story.json sin capítulos");
for (const ch of chapters) {
  if (ch.placeholder) W("STORY", `capítulo '${ch.id || ch.title}' sigue marcado placeholder`);
  if (ch.rival && !roster.characters.some(c => c.id === ch.rival)) P("STORY", `capítulo ${ch.id}: rival '${ch.rival}' no existe en roster`);
  for (const k of ["bg"]) if (ch[k] && !exists(ch[k])) P("STORY", `${ch.id || ch.title}: ${ch[k]} no existe`);
}
// cinemáticas individuales de los 33 luchadores
const fcines = json["data/fighter_cinematics.json"];
if (!fcines || !fcines.fighters) P("CINE", "falta data/fighter_cinematics.json");
else for (const c of playable) {
  const fc = fcines.fighters[c.id];
  if (!fc || !fc.intro || !fc.ending) P("CINE", `${c.id}: falta cinemática individual`);
  else if (fc.bg && !exists(fc.bg)) P("CINE", `${c.id}: bg '${fc.bg}' no existe`);
}

// ---------------------------------------------------------------- E. simulación: combates completos CPU vs CPU + determinismo
const sandbox = { console: { log() {}, info() {}, warn() {}, error: console.error }, Math, Object, Array, Number, String, Boolean, JSON, Date };
sandbox.window = sandbox; sandbox.self = sandbox;
vm.createContext(sandbox);
for (const s of ["engine/pg_rng.js", "engine/pg_cinematics.js", "engine/pg_sim.js", "engine/pg_ai.js"]) {
  vm.runInContext(fs.readFileSync(root + s, "utf8"), sandbox, { filename: s });
}
const { PGSim, PGAI } = sandbox;
function withFx(id) { const d = structuredClone(defs[id]); const own = hiddenFx.characters[id]; d.hiddenParticles = own ? Object.assign({}, hiddenFx.defaults || {}, own) : null; return d; }

function runMatch(idA, idB, seed, level, frames) {
  const D = [withFx(idA), withFx(idB)];
  const m = PGSim.createMatch(seed, structuredClone(cfg));
  let ev = { hidden: 0, super: 0, rekka: 0, ko: 0 };
  for (let t = 0; t < frames; t++) {
    const i0 = PGAI.decide(m, m.fighters[0], m.fighters[1], level, D[0]);
    const i1 = PGAI.decide(m, m.fighters[1], m.fighters[0], level, D[1]);
    PGSim.step(m, D, [i0, i1]);
    for (const e of m.events || []) { if (e.t === "angelic") ev.hidden++; if (e.t === "super") ev.super++; if (e.t === "rekka") ev.rekka++; if (e.t === "ko") ev.ko++; }
    if (m.events) m.events.length = 0;   // igual que pg_game.js tras pasar los eventos al audio
    for (const f of m.fighters) {
      for (const k of ["x", "y", "vx", "vy", "hp", "meter"]) if (!Number.isFinite(f[k])) throw new Error(`frame ${t}: fighter${f.side}.${k}=${f[k]}`);
      // los clips de ESTADO sin arte propio (p. ej. crouch_guard) los dibuja el render con idle; solo los de MOVIMIENTO deben existir
      if (f.move && D[f.side].moves[f.move] && !D[f.side].clips[D[f.side].moves[f.move].clip]) throw new Error(`frame ${t}: fighter${f.side} move '${f.move}' sin clip`);
      if (f.move && !D[f.side].moves[f.move]) throw new Error(`frame ${t}: fighter${f.side} move inexistente '${f.move}'`);
    }
    if (m.phase === "matchEnd" || m.phase === "end" || m.over) break;
  }
  const snap = JSON.stringify(m);   // también prueba que el MatchState sea serializable (sin ciclos)
  return { hash: crypto.createHash("sha1").update(snap).digest("hex"), frame: m.frame, phase: m.phase, wins: m.wins, ev };
}

const ids = playable.map(c => c.id);
let simOk = 0, simFail = 0, detFail = 0;
const totals = { hidden: 0, super: 0, rekka: 0, ko: 0 };
const FR = QUICK ? 60 * 40 : 60 * 99 * 3;
for (let i = 0; i < ids.length; i++) {
  const a = ids[i], b = ids[(i * 7 + 3) % ids.length];
  const seed = 1000 + i * 7919, level = 1 + (i % 4);
  try {
    const r1 = runMatch(a, b, seed, level, FR);
    const r2 = runMatch(a, b, seed, level, FR);
    if (r1.hash !== r2.hash) { detFail++; P("DETERMINISMO", `${a} vs ${b} seed ${seed}: hashes distintos`); }
    simOk++;
    for (const k in totals) totals[k] += r1.ev[k];
  } catch (e) { simFail++; P("SIM", `${a} vs ${b} (seed ${seed}, nivel ${level}): ${e.message}`); }
}

// ---------------------------------------------------------------- reporte
console.log("=== AUDITORÍA DE CONSOLIDACIÓN ===");
console.log(`Archivos JS revisados: ${jsFiles.length}`);
console.log(`JSON revisados: ${Object.keys(json).length}`);
console.log(`Personajes jugables: ${playable.length}`);
console.log(`Escenarios: ${stageList.length} · Capítulos de historia: ${chapters.length}`);
console.log(`Combates CPU vs CPU: ${simOk} OK / ${simFail} con error · determinismo fallido: ${detFail}`);
console.log(`Eventos en combates: ocultos=${totals.hidden} súpers=${totals.super} secuencias=${totals.rekka} KO=${totals.ko}`);
console.log(`PROBLEMAS: ${problems.length}`);
for (const p of problems.slice(0, 120)) console.log("  " + p);
console.log(`AVISOS: ${warns.length}`);
for (const w of warns.slice(0, 40)) console.log("  " + w);
process.exit(problems.length ? 1 : 0);
