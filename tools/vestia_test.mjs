// Prueba del Modo Vestía (La Sofi) con el motor real en Node, sin navegador. Uso: node tools/vestia_test.mjs
// 1) ↓↘→↓↘→ + Patada con barra llena -> modo_vestia; al terminar: transformed, letrero 'vestia', evento y FX.
// 2) Ya transformada: el mismo comando NO repite la Vestía (una vez por ronda).
// 3) En MAX sin transformar: el comando da la Vestía (no el Arcano); en MAX ya transformada: da el Arcano (dm_oculto).
// 4) Determinismo: dos corridas iguales dan el mismo MatchState.
import fs from "node:fs"; import vm from "node:vm"; import crypto from "node:crypto";
const root = new URL("..", import.meta.url).pathname;
const J = p => JSON.parse(fs.readFileSync(root + p, "utf8"));
const cfg = J("data/config.json"), roster = J("data/roster.json");
const def = id => { const c = roster.characters.find(x => x.id === id); return J(c.dir + c.char); };
const sb = { console, Math, Object, Array, Number, String, Boolean, JSON, Date }; sb.window = sb; vm.createContext(sb);
for (const s of ["engine/pg_rng.js", "engine/pg_cinematics.js", "engine/pg_sim.js", "engine/pg_ai.js"]) vm.runInContext(fs.readFileSync(root + s, "utf8"), sb, { filename: s });
const { PGSim } = sb; let fails = 0; const ok = (c, m) => { console.log((c ? "OK   " : "FALLA") + " " + m); if (!c) fails++; };
const N = () => ({ x: 0, down: false, up: false, block: false, upPress: false, punchPress: false, kickPress: false, specialPress: false, superPress: false });
const QCF2K = [{ down: true }, { down: true, x: 1 }, { x: 1 }, { down: true }, { down: true, x: 1 }, { x: 1, kickPress: true }];
function run(setup, seed = 7) {
  const D = [def("sofi"), def("tobi")], m = PGSim.createMatch(seed, structuredClone(cfg)); const log = { moves: [], ev: [], notice: [], fx: [] };
  const step = (inp0) => { PGSim.step(m, D, [Object.assign(N(), inp0 || {}), N()]); const f = m.fighters[0];
    if (f.move && log.moves[log.moves.length - 1] !== f.move) log.moves.push(f.move);
    for (const e of m.events) log.ev.push(e.t); m.events.length = 0;
    if (m.notice.kind && log.notice[log.notice.length - 1] !== m.notice.kind) log.notice.push(m.notice.kind);
    for (const x of m.fx) if (x.kind === "vestia_burst" && !log.fx.includes(x)) log.fx.push(x); };
  let g = 0; while (m.phase !== "fight" && g++ < 600) step();
  const cmd = () => { for (const s of QCF2K) { step({ x: s.x ? m.fighters[0].facing : 0, down: !!s.down, kickPress: !!s.kickPress }); step(); } for (let i = 0; i < 160; i++) step(); };
  setup(m, cmd, step); return { m, log, hash: crypto.createHash("sha1").update(JSON.stringify(m)).digest("hex") };
}
// 1 y 2
let r = run((m, cmd) => { m.fighters[0].meter = m.fighters[0].maxMeter; cmd(); m.fighters[0].meter = m.fighters[0].maxMeter; cmd(); });
ok(r.log.moves.filter(x => x === "modo_vestia").length === 1, `Vestía una sola vez por ronda (moves: ${r.log.moves.join(",")})`);
ok(r.m.fighters[0].transformed === true, "queda transformada");
ok(r.log.ev.includes("vestia") && r.log.notice.includes("vestia") && r.log.fx.length === 1, `letrero, evento y estallido (ev ${[...new Set(r.log.ev)].join(",")})`);
// 3
r = run((m, cmd) => { const f = m.fighters[0]; f.meter = f.maxMeter; f.maxMode = true; f.maxT = 9999; cmd(); });
ok(r.log.moves[0] === "modo_vestia" && !r.log.moves.includes("dm_oculto"), `MAX sin transformar -> Vestía (moves: ${r.log.moves.join(",")})`);
r = run((m, cmd) => { const f = m.fighters[0]; f.transformed = true; f.maxMode = true; f.maxT = 9999; cmd(); });
ok(r.log.moves[0] === "dm_oculto", `MAX ya transformada -> Arcano Oculto (moves: ${r.log.moves.join(",")})`);
// 4
const a = run((m, cmd) => { m.fighters[0].meter = m.fighters[0].maxMeter; cmd(); }), b = run((m, cmd) => { m.fighters[0].meter = m.fighters[0].maxMeter; cmd(); });
ok(a.hash === b.hash, "determinismo (misma entrada = mismo MatchState)");
console.log(fails ? `FALLAS: ${fails}` : "TODO OK"); process.exit(fails ? 1 : 0);
