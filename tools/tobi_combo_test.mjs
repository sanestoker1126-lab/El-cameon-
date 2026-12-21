// Prueba dedicada del ritmo y combos de Tobi (2026-12-18). Uso: node tools/tobi_combo_test.mjs
// Verifica:
// 1) Neutral más lento que la curva global, estrictamente de menos a más (ligero < fuerte < especial < súper).
// 2) Golpes 1, 2 y 3 del combo van sin aceleración (tempoAdd > 0), y solo al conectar 3 golpes (golpe 4+) acelera (tempoAdd < 0).
// 3) Cancelación en bloqueo nunca acelera (tempoAdd > 0).
// 4) Todas las rutas clave de combo de Tobi conectan realmente dentro del hitstun rival (sin drop), incluyendo
//    normal->normal, normal->especial, normal->súper, cadenas de 4-7 golpes, rekka seq_1->seq_2->seq_3 y especial->súper en MAX.
// 5) Determinismo estricto (dos corridas con la misma semilla producen exactamente el mismo SHA-1).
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

const dTobi = def("tobi");
const dRef = def("mateo");

// 1) Neutral más lento que global y de menos a más
{
  const tiers = ["light", "heavy", "special", "super"];
  const avg = (d, t) => {
    const v = Object.entries(d.moves)
      .filter(([n, m]) => m.frames && PGSim.tempoTier(n, m, false) === t)
      .map(([n, m]) => PGSim.tempoAddOf(n, m, false, cfg, d));
    return v.reduce((s, x) => s + x, 0) / Math.max(1, v.length);
  };
  const A = tiers.map(t => avg(dTobi, t));
  const G = tiers.map(t => avg(dRef, t));
  ok(A[0] < A[1] && A[1] < A[2] && A[2] < A[3],
    `Tobi neutral de menos a más: ligero +${A[0].toFixed(1)} < fuerte +${A[1].toFixed(1)} < especial +${A[2].toFixed(1)} < súper +${A[3].toFixed(1)}`);
  ok(tiers.every((_, i) => A[i] > G[i]),
    `Tobi neutral más lento que global en todos los niveles (${A.map(x => x.toFixed(1)).join("/")} vs ${G.map(x => x.toFixed(1)).join("/")})`);
}

// 2) Curva de arranque por golpe conectado para todos los movimientos principales
{
  const moves = ["punch", "kick", "heavy_punch", "heavy_kick", "fireball", "uppercut", "flying_special", "seismic", "seq_1", "seq_2", "seq_3", "super", "dm_oculto"];
  let allGood = true;
  for (const name of moves) {
    const mv = dTobi.moves[name];
    const S0 = mv.frames.startup;
    const a0 = PGSim.tempoAddOf(name, mv, false, cfg, dTobi);
    const a1 = PGSim.comboSpeedAdd(name, mv, false, 1, cfg, dTobi);
    const a2 = PGSim.comboSpeedAdd(name, mv, false, 2, cfg, dTobi);
    const a3 = PGSim.comboSpeedAdd(name, mv, false, 3, cfg, dTobi);
    const a4 = PGSim.comboSpeedAdd(name, mv, false, 4, cfg, dTobi);
    const a5 = PGSim.comboSpeedAdd(name, mv, false, 5, cfg, dTobi);
    const valid = a0 > a1 && a1 > 0 && a2 > 0 && a2 <= a1 && a3 < 0 && a4 <= a3 && a5 <= a4 && (S0 + a5 >= 1);
    if (!valid) {
      allGood = false;
      console.log(`  DETALLE FALLA ${name}: S0=${S0}, adds=[${a0},${a1},${a2},${a3},${a4},${a5}]`);
    }
  }
  ok(allGood, "todos los golpes de Tobi (13/13) frenan en 1-3 y aceleran a partir del 4º golpe (tras conectar 3)");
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
  seq_1: [{ down: true }, { down: true, x: -1 }, { x: -1, punchPress: true }],
  seq_2: [{ specialPress: true }],
  seq_3: [{ specialPress: true }],
  super: [{ down: true }, { x: 1 }, { down: true }, { x: 1, punchPress: true }]
};

function runRoute(route, { max = false, meter = 200, block = false, seed = 7 } = {}) {
  const c = structuredClone(cfg);
  if (c.encounter) c.encounter.enabled = false;
  const D = [def("tobi"), def("mateo")];
  const m = PGSim.createMatch(seed, c);
  const st = (a, b) => PGSim.step(m, D, [Object.assign(N(), a || {}), Object.assign(N(), b || {})]);
  let g = 0; while (m.phase !== "fight" && g++ < 900) st();
  const f = m.fighters[0], o = m.fighters[1];
  f.x = 400; o.x = 450; f.meter = meter;
  if (max) { f.maxMode = true; f.maxT = 420; }
  const bInp = block ? { block: true, x: 1 } : null;
  for (let i = 0; i < 4; i++) st(null, bInp);

  const steps = [];
  let idx = 0, q = [], waitContact = false, prevMove = null, maxCombo = 0, dropped = false;
  for (let t = 0; t < 420; t++) {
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

// 3) Verificación de rutas reales de combo
const rutas = [
  { name: "Normal -> Normal (2 golpes sin acelerar)", seq: ["punch", "kick"], expectMinHits: 2, check: r => r.steps.every(s => s.add > 0) },
  { name: "Normal -> Fuerte (2 golpes sin acelerar)", seq: ["punch", "heavy_punch"], expectMinHits: 2, check: r => r.steps.every(s => s.add > 0) },
  { name: "Normal -> Especial (2 golpes sin acelerar)", seq: ["punch", "fireball"], expectMinHits: 2, check: r => r.steps.every(s => s.add > 0) },
  { name: "Normal -> Súper (2 golpes sin acelerar)", seq: ["punch", "super"], expectMinHits: 2, check: r => r.steps.every(s => s.add > 0) },
  { name: "Cadena 3 golpes (todos sin acelerar)", seq: ["punch", "kick", "heavy_punch"], expectMinHits: 3, check: r => r.steps.length === 3 && r.steps.every(s => s.add > 0) },
  { name: "4 golpes: 1-3 pausados, 4º (fireball) acelera", seq: ["punch", "kick", "heavy_punch", "fireball"], expectMinHits: 4,
    check: r => r.steps.length === 4 && r.steps[0].add > 0 && r.steps[1].add > 0 && r.steps[2].add > 0 && r.steps[3].add < 0 },
  { name: "5 golpes: 1-3 pausados, 4º y 5º aceleran en aumento", seq: ["punch", "kick", "heavy_punch", "heavy_kick", "fireball"], expectMinHits: 5,
    check: r => r.steps.length === 5 && r.steps.slice(0, 3).every(s => s.add > 0) && r.steps[3].add < 0 && r.steps[4].add < r.steps[3].add },
  { name: "Rekka 6 pasos (seq_1->seq_2->seq_3): acelera tras golpe 3", seq: ["punch", "kick", "heavy_punch", "seq_1", "seq_2", "seq_3"], expectMinHits: 6,
    check: r => r.steps.length === 6 && r.steps.slice(0, 3).every(s => s.add > 0) && r.steps.slice(3).every(s => s.add < 0) },
  { name: "MAX Cancel 7 pasos (Especial -> Súper): conecta y acelera", seq: ["punch", "kick", "heavy_punch", "seq_1", "seq_2", "seq_3", "super"], max: true, expectMinHits: 7,
    check: r => r.steps.length === 7 && r.steps.slice(0, 3).every(s => s.add > 0) && r.steps.slice(3).every(s => s.add < 0) },
  { name: "Ruta Patada Voladora -> seq_2 -> seq_3 (cancelFrames explícitos)", seq: ["punch", "heavy_punch", "flying_special", "seq_2", "seq_3"], expectMinHits: 5,
    check: r => r.steps.length === 5 && r.steps.slice(0, 3).every(s => s.add > 0) && r.steps.slice(3).every(s => s.add < 0) },
  { name: "Ruta Barrida Sísmica -> seq_2 -> seq_3 (cancelFrames explícitos)", seq: ["punch", "kick", "seismic", "seq_2", "seq_3"], expectMinHits: 5,
    check: r => r.steps.length === 5 && r.steps.slice(0, 3).every(s => s.add > 0) && r.steps.slice(3).every(s => s.add < 0) }
];

for (const tc of rutas) {
  const r = runRoute(tc.seq, { max: !!tc.max });
  const seqOk = r.executed.join(",") === tc.seq.join(",");
  const hitOk = !r.dropped && r.maxCombo >= tc.expectMinHits;
  const curveOk = tc.check(r);
  const trace = r.steps.map(s => `${s.move}(${s.add >= 0 ? "+" : ""}${s.add})`).join(" -> ");
  ok(seqOk && hitOk && curveOk, `${tc.name}: ${trace} | hits=${r.maxCombo}, dmg=${r.dmg}, drop=${r.dropped}`);
}

// 4) Cancelación en bloqueo nunca acelera
{
  const rBlk = runRoute(["punch", "heavy_punch"], { block: true });
  const blkTrace = rBlk.steps.map(s => `${s.move}(${s.add >= 0 ? "+" : ""}${s.add})`).join(" -> ");
  ok(rBlk.executed.join(",") === "punch,heavy_punch" && rBlk.steps.every(s => s.add > 0),
    `Cancelación en bloqueo sin acelerar: ${blkTrace}`);
}

// 5) Determinismo estricto en combo completo de 7 pasos
{
  const r1 = runRoute(["punch", "kick", "heavy_punch", "seq_1", "seq_2", "seq_3", "super"], { max: true, seed: 42 });
  const r2 = runRoute(["punch", "kick", "heavy_punch", "seq_1", "seq_2", "seq_3", "super"], { max: true, seed: 42 });
  ok(r1.hash === r2.hash, `Determinismo combo MAX 7 pasos (SHA-1 ${r1.hash.slice(0, 12)})`);
}

console.log(fails ? `FALLAS: ${fails}` : "TODO OK");
process.exit(fails ? 1 : 0);
