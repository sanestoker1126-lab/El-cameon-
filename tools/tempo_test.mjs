// Prueba del TEMPO de ataques (config.tempo, 2026-12-15) con el motor real en Node. Uso: node tools/tempo_test.mjs
// 1) Desde neutral, el golpe tarda exactamente los cuadros extra de config.tempo en pegar (ligero < fuerte < especial < súper).
// 2) La VENTAJA al pegar y al bloquear es la misma con y sin tempo (activo y recuperación no cambian).
// 3) COMBO EN AUMENTO (config.comboRamp): dentro del combo los golpes salen más rápido y pegan más fuerte.
// 4) Determinismo.
import fs from "node:fs"; import vm from "node:vm"; import crypto from "node:crypto";
const root = new URL("..", import.meta.url).pathname;
const J = p => JSON.parse(fs.readFileSync(root + p, "utf8"));
const cfg = J("data/config.json"), roster = J("data/roster.json");
const def = id => { const c = roster.characters.find(x => x.id === id); return J(c.dir + c.char); };
const sb = { console, Math, Object, Array, Number, String, Boolean, JSON, Date }; sb.window = sb; vm.createContext(sb);
for (const s of ["engine/pg_rng.js", "engine/pg_cinematics.js", "engine/pg_sim.js", "engine/pg_ai.js"]) vm.runInContext(fs.readFileSync(root + s, "utf8"), sb, { filename: s });
const { PGSim } = sb; let fails = 0; const ok = (c, m) => { console.log((c ? "OK   " : "FALLA") + " " + m); if (!c) fails++; };
const N = () => ({ x: 0, down: false, up: false, block: false, upPress: false, punchPress: false, kickPress: false, specialPress: false, superPress: false });
const ID_GLOBAL = "mateo";
const ID_TOBI = "tobi";
// un golpe desde neutral contra un rival quieto (o bloqueando): cuadro del impacto y ventaja (rival libre - atacante libre)
function golpe(id, tempoOn, press, block, seed = 11) {
  const c = structuredClone(cfg); c.tempo.enabled = tempoOn; c.encounter && (c.encounter.enabled = false);
  const D = [def(id), def(id)], m = PGSim.createMatch(seed, c);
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
  return { hitAt, adv: free1 - free0, move, add: f0.tempoAdd, hash: crypto.createHash("sha1").update(JSON.stringify(m)).digest("hex") };
}
for (const id of [ID_GLOBAL, ID_TOBI]) {
  const d0 = def(id);
  const casos = [["Puño (ligero)", { punchPress: true }], ["Patada (ligero)", { kickPress: true }]];
  for (const [nom, press] of casos) for (const block of [false, true]) {
    const a = golpe(id, false, press, block), b = golpe(id, true, press, block), mv = d0.moves[a.move];
    const add = PGSim.tempoAddOf(a.move, mv, false, cfg, d0);
    ok(a.hitAt >= 0 && b.hitAt - a.hitAt === add, `[${id}] ${nom}${block ? " bloqueado" : ""}: pega ${add} cuadros después (${a.hitAt} -> ${b.hitAt})`);
    ok(a.adv === b.adv, `[${id}] ${nom}${block ? " bloqueado" : ""}: misma ventaja con y sin tempo (${a.adv} / ${b.adv})`);
  }
  // orden de menos a más (con los datos de este personaje)
  const avg = t => { const v = Object.entries(d0.moves).filter(([n, m]) => m.frames && PGSim.tempoTier(n, m, false) === t).map(([n, m]) => PGSim.tempoAddOf(n, m, false, cfg, d0)); return v.reduce((s, x) => s + x, 0) / Math.max(1, v.length); };
  const A = ["light", "heavy", "special", "super"].map(avg);
  ok(A[0] < A[1] && A[1] < A[2] && A[2] < A[3], `[${id}] de menos a más: extra medio ligero ${A[0].toFixed(1)} < fuerte ${A[1].toFixed(1)} < especial ${A[2].toFixed(1)} < súper ${A[3].toFixed(1)}`);
}
// 3) COMBO EN AUMENTO global (mateo, sin override): golpe que conecta -> ↓↘→+P (cancelación).
function combo(id, rampOn, seed = 5) {
  const c = structuredClone(cfg); c.encounter && (c.encounter.enabled = false); c.comboRamp.enabled = rampOn;
  const d0 = def(id), D = [d0, def(id)], m = PGSim.createMatch(seed, c); const st = a => PGSim.step(m, D, [Object.assign(N(), a || {}), N()]);
  let g = 0; while (m.phase !== "fight" && g++ < 900) st(); m.fighters[0].x = 400; m.fighters[1].x = 455; st(); st();
  const f = m.fighters[0], o = m.fighters[1]; let spec = null, add = null, q = 0, dmg2 = 0, hs2 = 0, n2 = 0;
  for (let t = 0; t < 90; t++) { let inp = null;
    if (f.contact && spec === null) spec = "pend";
    if (spec === "pend") { q++; inp = q === 1 ? { down: true } : q === 2 ? { down: true, x: 1 } : q === 3 ? { x: 1, punchPress: true } : null; }
    const hpB = o.hp, cc = f.comboCount; st(t === 0 ? { punchPress: true } : inp);
    if (spec === "pend" && d0.moves[f.move] && d0.moves[f.move].special) { spec = f.move; add = f.tempoAdd; }
    if (typeof spec === "string" && cc === 1 && f.comboCount === 2) { dmg2 = hpB - o.hp; hs2 = m.hitstop; n2 = 2; } }
  return { spec, add, dmg2, hs2, n2 };
}
const cOn = combo(ID_GLOBAL, true), cOff = combo(ID_GLOBAL, false);
ok(typeof cOn.spec === "string" && cOn.add <= 0 && cOff.add === 0, `[${ID_GLOBAL}] combo golpe -> ${cOn.spec}: sin arranque lento (rampa ${cOn.add}, sin rampa ${cOff.add})`);
ok(cOn.n2 === 2 && cOn.dmg2 > cOff.dmg2, `[${ID_GLOBAL}] 2º golpe del combo pega más con la rampa (${cOn.dmg2} vs ${cOff.dmg2} con merma)`);
ok(cOn.hs2 > cOff.hs2, `[${ID_GLOBAL}] pausa de impacto mayor en el combo (${cOn.hs2} vs ${cOff.hs2})`);
// curva por personaje (tobi): primeros 3 golpes pausados (add > 0), acelera solo al conectar 3 (n >= 3 -> add < 0)
{ const dT = def(ID_TOBI), mv = dT.moves.heavy_punch, S0 = mv.frames.startup;
  const a0 = PGSim.tempoAddOf("heavy_punch", mv, false, cfg, dT);
  const a1 = PGSim.comboSpeedAdd("heavy_punch", mv, false, 1, cfg, dT);
  const a2 = PGSim.comboSpeedAdd("heavy_punch", mv, false, 2, cfg, dT);
  const a3 = PGSim.comboSpeedAdd("heavy_punch", mv, false, 3, cfg, dT);
  const a4 = PGSim.comboSpeedAdd("heavy_punch", mv, false, 4, cfg, dT);
  const a5 = PGSim.comboSpeedAdd("heavy_punch", mv, false, 5, cfg, dT);
  ok(a0 > a1 && a1 > 0 && a2 > 0 && a2 <= a1, `[tobi] heavy_punch golpes 1-3 sin acelerar: neutral +${a0} -> 2º +${a1} -> 3º +${a2} (arranque ${S0 + a0}, ${S0 + a1}, ${S0 + a2})`);
  ok(a3 < 0 && a4 <= a3 && a5 <= a4 && S0 + a5 >= 1, `[tobi] heavy_punch acelera al conectar 3: 4º ${a3} (${S0 + a3}f), 5º ${a4} (${S0 + a4}f), 6º ${a5} (${S0 + a5}f)`); }
// arranque en combo global: cada golpe conectado lo acorta (hasta speedMax), nunca a menos de 1 cuadro
{ const dG = def(ID_GLOBAL), mv = dG.moves.heavy_punch, S0 = mv.frames.startup;
  const adds = [1, 2, 3, 4, 6, 10].map(n => PGSim.comboSpeedAdd("heavy_punch", mv, false, n, cfg, dG));
  ok(adds.every((a, i) => i === 0 || a <= adds[i - 1]) && S0 + adds[adds.length - 1] >= 1, `[${ID_GLOBAL}] golpe fuerte en combo: arranque ${S0} -> ${adds.map(a => S0 + a).join(", ")} (golpe 1,2,3,4,6,10)`); }
const h1 = golpe(ID_TOBI, true, { kickPress: true }, false), h2 = golpe(ID_TOBI, true, { kickPress: true }, false);
ok(h1.hash === h2.hash, "determinismo (misma entrada = mismo MatchState)");
console.log(fails ? `FALLAS: ${fails}` : "TODO OK"); process.exit(fails ? 1 : 0);
