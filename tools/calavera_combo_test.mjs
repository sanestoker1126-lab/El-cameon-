// Prueba dedicada del ritmo y combos de La Tapia (id interno: calavera, 2026-12-19). Uso: node tools/calavera_combo_test.mjs
// Verifica:
// 1) Neutral más lento que la curva global, estrictamente de menos a más (ligero < fuerte < especial < súper).
// 2) Misma ventaja al pegar y al bloquear en neutral con y sin tempo.
// 3) Golpes 1, 2 y 3 del combo van sin aceleración (tempoAdd > 0), y solo al conectar 3 golpes (golpe 4+) acelera (tempoAdd < 0)
//    con rampa sostenida de estilo presión (intermedia entre Tobi equilibrado y Toker velocidad).
// 4) Cancelación en bloqueo nunca acelera (tempoAdd > 0).
// 5) Todas las rutas clave de combo de La Tapia conectan realmente dentro del hitstun rival (sin drop), incluyendo
//    normal->normal, normal->especial (Corte Sepulcral, Ánima Carmesí, Ánima Roja), normal->súper, cadenas de 4-5 golpes,
//    rekka seq_1->seq_2->seq_3, cancelFrames explícitos de Ánima Carmesí y Barrida Sísmica, y especial->súper / oculto en MAX.
// 6) Determinismo estricto (dos corridas con la misma semilla producen exactamente el mismo SHA-1).
import fs from "node:fs"; import vm from "node:vm"; import crypto from "node:crypto";

const root = new URL("..", import.meta.url).pathname;
const J = p => JSON.parse(fs.readFileSync(root + p, "utf8"));
const cfg = J("data/config.json"), roster = J("data/roster.json");
const def = id => { const c = roster.characters.find(x => x.id === id); return J(c.dir + c.char); };
const sb = { console, Math, Object, Array, Number, String, Boolean, JSON, Date }; sb.window = sb; vm.createContext(sb);
for (const s of ["engine/pg_rng.js", "engine/pg_cinematics.js", "engine/pg_sim.js", "engine/pg_ai.js"]) {
  vm.runInContext(fs.readFileSync(root + s, "utf8"), sb, { filename: s });
}
const { PGSim } = sb;
let fails = 0;
const ok = (c, m) => { console.log((c ? "OK   " : "FALLA") + " " + m); if (!c) fails++; };
const N = () => ({ x: 0, down: false, up: false, block: false, upPress: false, punchPress: false, kickPress: false, specialPress: false, superPress: false });

const dTapia = def("calavera");
const dTobi = def("tobi");
const dToker = def("diego_cancha");
const dRef = def("mateo");

// 1) Neutral más lento que global y estrictamente de menos a más
{
  const tiers = ["light", "heavy", "special", "super"];
  const avg = (d, t) => {
    const v = Object.entries(d.moves)
      .filter(([n, m]) => m.frames && PGSim.tempoTier(n, m, false) === t)
      .map(([n, m]) => PGSim.tempoAddOf(n, m, false, cfg, d));
    return v.reduce((s, x) => s + x, 0) / Math.max(1, v.length);
  };
  const A = tiers.map(t => avg(dTapia, t));
  const G = tiers.map(t => avg(dRef, t));
  ok(A[0] < A[1] && A[1] < A[2] && A[2] < A[3],
    `La Tapia neutral de menos a más: ligero +${A[0].toFixed(1)} < fuerte +${A[1].toFixed(1)} < especial +${A[2].toFixed(1)} < súper +${A[3].toFixed(1)}`);
  ok(tiers.every((_, i) => A[i] > G[i]),
    `La Tapia neutral más lento que global en todos los niveles (${A.map(x => x.toFixed(1)).join("/")} vs ${G.map(x => x.toFixed(1)).join("/")})`);
}

// 2) Ventaja idéntica con y sin tempo en neutral (golpeando y bloqueando)
function golpeNeutral(tempoOn, press, block, seed = 11) {
  const c = structuredClone(cfg); c.tempo.enabled = tempoOn; if (c.encounter) c.encounter.enabled = false;
  const D = [def("calavera"), def("mateo")], m = PGSim.createMatch(seed, c);
  const st = (a, b) => PGSim.step(m, D, [Object.assign(N(), a || {}), Object.assign(N(), b || {})]);
  let g = 0; while (m.phase !== "fight" && g++ < 900) st();
  m.fighters[0].x = 400; m.fighters[1].x = 455; for (let i = 0; i < 4; i++) st(null, { block, x: block ? 1 : 0 });
  const f0 = m.fighters[0], f1 = m.fighters[1]; let hitAt = -1, free0 = -1, free1 = -1, move = null;
  for (let t = 0; t < 160; t++) {
    st(t === 0 ? press : null, { block, x: block ? 1 : 0 }); if (t === 0) move = f0.move;
    if (hitAt < 0 && (f1.state === "HITSTUN" || f1.state === "BLOCKSTUN")) hitAt = t;
    if (hitAt >= 0 && free0 < 0 && ["IDLE", "WALK_F", "WALK_B", "CROUCH"].includes(f0.state)) free0 = t;
    if (hitAt >= 0 && free1 < 0 && ["IDLE", "WALK_F", "WALK_B", "CROUCH"].includes(f1.state)) free1 = t;
  }
  return { hitAt, adv: free1 - free0, move };
}
for (const [nom, press] of [["Puño", { punchPress: true }], ["Patada", { kickPress: true }]]) {
  for (const block of [false, true]) {
    const a = golpeNeutral(false, press, block), b = golpeNeutral(true, press, block);
    const add = PGSim.tempoAddOf(a.move, dTapia.moves[a.move], false, cfg, dTapia);
    ok(a.hitAt >= 0 && b.hitAt - a.hitAt === add && a.adv === b.adv,
      `Neutral ${nom}${block ? " bloqueado" : ""}: +${add}f (${a.hitAt}->${b.hitAt}) y ventaja intacta (${a.adv}/${b.adv})`);
  }
}

// 3) Curva de arranque por golpe conectado en todos los movimientos con frames
{
  const moves = Object.entries(dTapia.moves).filter(([, m]) => !!m.frames).map(([k]) => k);
  let allGood = true;
  for (const name of moves) {
    const mv = dTapia.moves[name];
    const S0 = mv.frames.startup;
    const a0 = PGSim.tempoAddOf(name, mv, !!mv.air, cfg, dTapia);
    const a1 = PGSim.comboSpeedAdd(name, mv, !!mv.air, 1, cfg, dTapia);
    const a2 = PGSim.comboSpeedAdd(name, mv, !!mv.air, 2, cfg, dTapia);
    const a3 = PGSim.comboSpeedAdd(name, mv, !!mv.air, 3, cfg, dTapia);
    const a4 = PGSim.comboSpeedAdd(name, mv, !!mv.air, 4, cfg, dTapia);
    const a5 = PGSim.comboSpeedAdd(name, mv, !!mv.air, 5, cfg, dTapia);
    const valid = a0 > a1 && a1 > 0 && a2 > 0 && a2 <= a1 && a3 < 0 && a4 <= a3 && a5 <= a4 && (S0 + a5 >= 1);
    if (!valid) {
      allGood = false;
      console.log(`  DETALLE FALLA ${name}: S0=${S0}, adds=[${a0},${a1},${a2},${a3},${a4},${a5}]`);
    }
  }
  ok(allGood, `todos los golpes de La Tapia (${moves.length}/${moves.length}) frenan en 1-3 y aceleran a partir del 4º golpe (tras conectar 3)`);
  // Diferenciación entre arquetipos: Tobi (equilibrado) < La Tapia (presión) < Toker (velocidad)
  const tobiSp5 = dTobi.moves.fireball.frames.startup + PGSim.comboSpeedAdd("fireball", dTobi.moves.fireball, false, 5, cfg, dTobi);
  const tapiaSp5 = dTapia.moves.fireball.frames.startup + PGSim.comboSpeedAdd("fireball", dTapia.moves.fireball, false, 5, cfg, dTapia);
  const tapiaH5 = dTapia.moves.heavy_punch.frames.startup + PGSim.comboSpeedAdd("heavy_punch", dTapia.moves.heavy_punch, false, 5, cfg, dTapia);
  const tokerH5 = dToker.moves.heavy_punch.frames.startup + PGSim.comboSpeedAdd("heavy_punch", dToker.moves.heavy_punch, false, 5, cfg, dToker);
  ok(tapiaSp5 < tobiSp5 && tokerH5 < tapiaH5,
    `Identidad Presión intermedia: especial S0=8 Tapia ${tapiaSp5}f < Tobi ${tobiSp5}f | fuerte S0=7 Toker ${tokerH5}f < Tapia ${tapiaH5}f`);
}

// Motor de ejecución de rutas reales con inputs legales de PGSim
const INPUT_SEQ = {
  punch: [{ punchPress: true }],
  kick: [{ kickPress: true }],
  heavy_punch: [{ x: 1, punchPress: true }],
  heavy_kick: [{ x: 1, kickPress: true }],
  fireball: [{ down: true }, { down: true, x: 1 }, { x: 1, punchPress: true }],
  uppercut: [{ x: 1 }, { down: true }, { down: true, x: 1, punchPress: true }],
  flying_special: [{ down: true }, { down: true, x: 1 }, { x: 1, kickPress: true }],
  seismic: [{ down: true }, { down: true, x: -1 }, { x: -1, kickPress: true }],
  anima_roja: [{ down: true }, { down: true, x: -1 }, { x: -1, punchPress: true }],
  seq_1: [{ x: 1 }, { down: true }, { x: -1, punchPress: true }],
  seq_2: [{ specialPress: true }],
  seq_3: [{ specialPress: true }],
  super: [{ down: true }, { x: 1 }, { down: true }, { x: 1, punchPress: true }],
  panteon_final: [{ down: true }, { x: 1 }, { down: true }, { x: 1, kickPress: true }]
};

function runRoute(route, { max = false, meter = 200, block = false, seed = 7, x1 = 450 } = {}) {
  const c = structuredClone(cfg);
  if (c.encounter) c.encounter.enabled = false;
  const D = [def("calavera"), def("mateo")];
  const m = PGSim.createMatch(seed, c);
  const st = (a, b) => PGSim.step(m, D, [Object.assign(N(), a || {}), Object.assign(N(), b || {})]);
  let g = 0; while (m.phase !== "fight" && g++ < 900) st();
  const f = m.fighters[0], o = m.fighters[1];
  f.x = 400; o.x = x1; f.meter = meter;
  if (max) { f.maxMode = true; f.maxT = 420; }
  const bInp = block ? { block: true, x: 1 } : null;
  for (let i = 0; i < 4; i++) st(null, bInp);

  const steps = [];
  let idx = 0, q = [], waitContact = false, prevMove = null, maxCombo = 0, dropped = false;
  for (let t = 0; t < 460; t++) {
    let inp = null;
    if (q.length) {
      inp = q.shift();
    } else if (idx === 0 && !waitContact) {
      q = INPUT_SEQ[route[0]].slice();
      inp = q.shift();
      waitContact = true;
    } else if (waitContact && idx < route.length - 1 && f.move === route[idx] && f.contact) {
      idx++;
      q = INPUT_SEQ[route[idx]].slice();
      inp = q.shift();
      waitContact = true;
    }
    const prevCC = f.comboCount;
    st(inp, bInp);
    if (f.move && f.move !== prevMove) {
      prevMove = f.move;
      steps.push({ move: f.move, add: f.tempoAdd, ccAtStart: prevCC, frame: t });
    }
    if (f.comboCount > maxCombo) maxCombo = f.comboCount;
    if (!block && maxCombo > 0 && f.comboCount === 0 && steps.length < route.length) dropped = true;
  }
  return {
    route: route.join(" -> "),
    executed: steps.map(s => s.move),
    steps,
    maxCombo,
    dropped,
    dmg: o.maxHp - o.hp,
    hash: crypto.createHash("sha1").update(JSON.stringify(m)).digest("hex")
  };
}

// 4) Verificación de rutas reales de combo
const rutas = [
  { name: "Normal -> Normal (2 golpes sin acelerar)", seq: ["punch", "kick"], expectMinHits: 2, check: r => r.steps.every(s => s.add > 0) },
  { name: "Normal -> Golpe de Ánima (2 golpes sin acelerar)", seq: ["punch", "heavy_punch"], expectMinHits: 2, check: r => r.steps.every(s => s.add > 0) },
  { name: "Normal -> Corte Sepulcral (2 pasos sin acelerar)", seq: ["punch", "fireball"], expectMinHits: 2, check: r => r.steps.every(s => s.add > 0) },
  { name: "Normal -> Ánima Carmesí (2 pasos sin acelerar)", seq: ["punch", "flying_special"], expectMinHits: 2, check: r => r.steps.every(s => s.add > 0) },
  { name: "Normal -> Ánima Roja (2 pasos sin acelerar)", seq: ["punch", "anima_roja"], expectMinHits: 2, check: r => r.steps.every(s => s.add > 0) },
  { name: "Normal -> Súper Juicio de Huesos (2 pasos sin acelerar)", seq: ["punch", "super"], expectMinHits: 2, check: r => r.steps.every(s => s.add > 0) },
  { name: "Cadena 3 golpes (todos sin acelerar)", seq: ["punch", "kick", "heavy_punch"], expectMinHits: 3, check: r => r.steps.length === 3 && r.steps.every(s => s.add > 0) },
  { name: "4 golpes: 1-3 pausados, 4º (Corte Sepulcral) acelera", seq: ["punch", "kick", "heavy_punch", "fireball"], expectMinHits: 4,
    check: r => r.steps.length === 4 && r.steps.slice(0, 3).every(s => s.add > 0) && r.steps[3].add < 0 },
  { name: "5 golpes: 1-3 pausados, 4º y 5º aceleran en aumento", seq: ["punch", "kick", "heavy_punch", "heavy_kick", "anima_roja"], expectMinHits: 5,
    check: r => r.steps.length === 5 && r.steps.slice(0, 3).every(s => s.add > 0) && r.steps[3].add < 0 && r.steps[4].add < r.steps[3].add },
  { name: "Rekka 6 pasos (Sombra I -> Fuego II -> Muro III)", seq: ["punch", "kick", "heavy_punch", "seq_1", "seq_2", "seq_3"], expectMinHits: 6,
    check: r => r.steps.length === 6 && r.steps.slice(0, 3).every(s => s.add > 0) && r.steps.slice(3).every(s => s.add < 0) },
  { name: "MAX Cancel 7 pasos (Muro III -> Juicio de Huesos)", seq: ["punch", "kick", "heavy_punch", "seq_1", "seq_2", "seq_3", "super"], max: true, expectMinHits: 7,
    check: r => r.steps.length === 7 && r.steps.slice(0, 3).every(s => s.add > 0) && r.steps.slice(3).every(s => s.add < 0) },
  { name: "MAX Oculto 7 pasos (Muro III -> Ánima Celestial)", seq: ["punch", "kick", "heavy_punch", "seq_1", "seq_2", "seq_3", "panteon_final"], max: true, expectMinHits: 7,
    check: r => r.steps.length === 7 && r.steps.slice(0, 3).every(s => s.add > 0) && r.steps.slice(3).every(s => s.add < 0) },
  { name: "Ruta Ánima Carmesí -> seq_2 -> seq_3 (cancelFrames explícitos)", seq: ["punch", "heavy_punch", "flying_special", "seq_2", "seq_3"], expectMinHits: 5,
    check: r => r.steps.length === 5 && r.steps.slice(0, 3).every(s => s.add > 0) && r.steps.slice(3).every(s => s.add < 0) },
  { name: "Ruta Barrida Sísmica -> seq_2 -> seq_3 (cancelFrames explícitos)", seq: ["punch", "kick", "seismic", "seq_2", "seq_3"], expectMinHits: 5,
    check: r => r.steps.length === 5 && r.steps.slice(0, 3).every(s => s.add > 0) && r.steps.slice(3).every(s => s.add < 0) },
  { name: "Ruta Ánima Roja -> seq_2 -> seq_3", seq: ["punch", "heavy_punch", "anima_roja", "seq_2", "seq_3"], expectMinHits: 5,
    check: r => r.steps.length === 5 && r.steps.slice(0, 3).every(s => s.add > 0) && r.steps.slice(3).every(s => s.add < 0) },
  { name: "Ruta Gancho Ascendente -> seq_2 -> seq_3", seq: ["punch", "heavy_punch", "uppercut", "seq_2", "seq_3"], x1: 440, expectMinHits: 5,
    check: r => r.steps.length === 5 && r.steps.slice(0, 3).every(s => s.add > 0) && r.steps.slice(3).every(s => s.add < 0) }
];

for (const tc of rutas) {
  const r = runRoute(tc.seq, { max: !!tc.max, x1: tc.x1 || 450 });
  const seqOk = r.executed.join(",") === tc.seq.join(",");
  const hitOk = !r.dropped && r.maxCombo >= tc.expectMinHits;
  const curveOk = tc.check(r);
  const trace = r.steps.map(s => `${s.move}(${s.add >= 0 ? "+" : ""}${s.add})`).join(" -> ");
  ok(seqOk && hitOk && curveOk, `${tc.name}: ${trace} | hits=${r.maxCombo}, dmg=${r.dmg}, drop=${r.dropped}`);
}

// 5) Cancelación en bloqueo nunca acelera
{
  const rBlk = runRoute(["punch", "heavy_punch"], { block: true });
  const blkTrace = rBlk.steps.map(s => `${s.move}(${s.add >= 0 ? "+" : ""}${s.add})`).join(" -> ");
  ok(rBlk.executed.join(",") === "punch,heavy_punch" && rBlk.steps.every(s => s.add > 0),
    `Cancelación en bloqueo sin acelerar: ${blkTrace}`);
}

// 6) Determinismo estricto en combo MAX de 7 pasos (Súper y Oculto)
{
  const r1 = runRoute(["punch", "kick", "heavy_punch", "seq_1", "seq_2", "seq_3", "super"], { max: true, seed: 42 });
  const r2 = runRoute(["punch", "kick", "heavy_punch", "seq_1", "seq_2", "seq_3", "super"], { max: true, seed: 42 });
  const h1 = runRoute(["punch", "kick", "heavy_punch", "seq_1", "seq_2", "seq_3", "panteon_final"], { max: true, seed: 42 });
  const h2 = runRoute(["punch", "kick", "heavy_punch", "seq_1", "seq_2", "seq_3", "panteon_final"], { max: true, seed: 42 });
  ok(r1.hash === r2.hash && h1.hash === h2.hash,
    `Determinismo combo MAX 7 pasos (super=${r1.hash.slice(0, 12)}, oculto=${h1.hash.slice(0, 12)})`);
}

console.log(fails ? `FALLAS: ${fails}` : "TODO OK");
process.exit(fails ? 1 : 0);
