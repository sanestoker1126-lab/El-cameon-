// Prueba de los TRAJES (roster: trajes[]; tools/integrar_ligero_20261214.py) y de los 2 personajes nuevos de Ligero parte 2.
// Uso: node tools/trajes_test.mjs
//  1) Cada traje es SOLO VISUAL: mismo id, golpes, entradas, estilo, vida y renderScale que su personaje; mismos clips
//     con el MISMO número de cuadros, fps y bucle (la simulación cuenta cuadros del clip); atlas existentes, sha256
//     correcto y cuadros dentro de la hoja.
//  2) Un combate CPU vs CPU con traje da EXACTAMENTE el mismo MatchState que sin traje (misma semilla).
//  3) El Prisionero y El Patrón: jugables, con expediente (frases de la entrega), estilo y combate completo sin error;
//     Don Garravas sigue de jefe final del Arcade.
import fs from "node:fs"; import vm from "node:vm"; import crypto from "node:crypto"; import path from "node:path";
const root = new URL("..", import.meta.url).pathname;
const J = p => JSON.parse(fs.readFileSync(root + p, "utf8"));
const cfg = J("data/config.json"), roster = J("data/roster.json"), FC = J("data/fighter_cinematics.json").fighters, camp = J("data/campaigns.json");
const sb = { console, Math, Object, Array, Number, String, Boolean, JSON, Date }; sb.window = sb; vm.createContext(sb);
for (const s of ["engine/pg_rng.js", "engine/pg_cinematics.js", "engine/pg_sim.js", "engine/pg_ai.js"]) vm.runInContext(fs.readFileSync(root + s, "utf8"), sb, { filename: s });
const { PGSim, PGAI } = sb; let fails = 0; const ok = (c, m) => { console.log((c ? "OK   " : "FALLA") + " " + m); if (!c) fails++; };
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const sha = b => crypto.createHash("sha256").update(b).digest("hex");

function pngSize(file) { const b = fs.readFileSync(file); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), sha: sha(b) }; }

// ---------- 1) datos
const conTraje = roster.characters.filter(c => c.trajes && c.trajes.length);
ok(conTraje.length === 3, `personajes con traje: ${conTraje.map(c => c.id).join(", ")}`);
const pares = [];
for (const c of conTraje) for (const t of c.trajes) {
  const B = J(c.dir + c.char), T = J(t.dir + t.char); pares.push([c.id, B, T]);
  const n = `${c.id} / ${t.nombre}`;
  ok(T.id === B.id && same(T.moves, B.moves) && same(T.inputs, B.inputs) && same(T.style, B.style) && T.renderScale === B.renderScale && same(T.vida, B.vida),
     `${n}: mismo id, golpes, entradas, estilo, vida y renderScale`);
  const kB = Object.keys(B.clips).sort(), kT = Object.keys(T.clips).sort();
  const mal = kB.filter(k => !T.clips[k] || T.clips[k].frames.length !== B.clips[k].frames.length || T.clips[k].fps !== B.clips[k].fps || (T.clips[k].loop !== false) !== (B.clips[k].loop !== false));
  ok(same(kB, kT) && !mal.length, `${n}: ${kB.length} clips con los mismos cuadros, fps y bucle${mal.length ? " — distintos: " + mal : ""}`);
  let errA = [];
  for (const [g, a] of Object.entries(T.atlases)) {
    const f = path.normalize(path.join(root, t.dir, a.file));
    if (!fs.existsSync(f)) { errA.push(g + ": no existe " + a.file); continue; }
    if (!a.cell) continue;
    const s = pngSize(f); if (a.sha256 && a.sha256 !== s.sha) errA.push(g + ": sha256 distinto");
    const cap = a.columns * a.rows; if (s.w !== a.columns * a.cell.w || s.h !== a.rows * a.cell.h) errA.push(g + ": tamaño de hoja");
    for (const [k, cl] of Object.entries(T.clips)) if (cl.atlas === g && cl.frames.some(i => i < 0 || i >= cap)) errA.push(k + ": cuadro fuera de la hoja");
  }
  ok(!errA.length, `${n}: hojas existentes, sha256 y cuadros válidos${errA.length ? " — " + errA.join("; ") : ""}`);
  const fileOf = (C, dir, k) => path.normalize(path.join(dir, C.atlases[C.clips[k].atlas].file));
  const nuevos = Object.keys(T.clips).filter(k => fileOf(T, t.dir, k) !== fileOf(B, c.dir, k)).length;
  ok(nuevos >= 13, `${n}: ${nuevos} clips usan el arte del traje (los demás conservan el original)`);
}

// ---------- 2) combate idéntico con y sin traje
function pelea(D, seed) {
  const m = PGSim.createMatch(seed, structuredClone(cfg));
  for (let t = 0; t < 60 * 99 * 3 && !m.over; t++) {
    const i0 = PGAI.decide(m, m.fighters[0], m.fighters[1], 3, D[0]), i1 = PGAI.decide(m, m.fighters[1], m.fighters[0], 3, D[1]);
    PGSim.step(m, D, [i0, i1]); m.events.length = 0; pelea.fr = t;
  }
  pelea.info = `${pelea.fr + 1} cuadros, ganó ${m.winner}`;
  return crypto.createHash("sha1").update(JSON.stringify(m)).digest("hex");
}
for (const [id, B, T] of pares) {
  const a = pelea([B, B], 4242), b = pelea([T, B], 4242), c = pelea([T, T], 4242);
  ok(a === b && a === c, `${id}: el combate con traje (de un lado y de los dos) es idéntico al original (${a.slice(0, 10)}; ${pelea.info})`);
}

// ---------- 3) personajes nuevos
for (const id of ["el_prisionero", "el_patron"]) {
  const c = roster.characters.find(x => x.id === id), D = c && J(c.dir + c.char);
  ok(c && c.status === "playable" && D && D.id === id, `${id}: jugable (${c && c.name})`);
  ok(FC[id] && FC[id].intro && FC[id].intro.title && FC[id].ending && FC[id].ending.quote, `${id}: expediente "${FC[id] && FC[id].intro.title}"`);
  ok(cfg.ai.fighterStyle[id] && cfg.ai.styles[cfg.ai.fighterStyle[id].style], `${id}: estilo ${cfg.ai.fighterStyle[id] && cfg.ai.fighterStyle[id].style}`);
  const tobi = J("assets/combat/tobi/tobi.char.json"); let err = null, h1, h2;
  try { h1 = pelea([D, tobi], 7); h2 = pelea([D, tobi], 7); } catch (e) { err = e; }
  ok(!err && h1 === h2, `${id}: combate CPU vs CPU contra Tobi sin error y determinista${err ? " — " + err.message : ""}`);
}
const jefe = (camp.arcade.solo || []).filter(b => b.boss).map(b => b.opponent);
ok(same(jefe, ["garravas"]), `jefe final del Arcade: ${jefe.join(", ")}`);

console.log(fails ? `\n${fails} FALLA(S)` : "\nTODO OK"); process.exit(fails ? 1 : 0);
