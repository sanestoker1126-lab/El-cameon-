// Prueba de los golpes y animaciones nuevos (2026-12-13) con el motor real en Node, sin navegador.
// Uso: node tools/golpes_nuevos_test.mjs
//  1) Golpes agachado (inputs.crouch): abajo + P / abajo + K; la caja de daño queda baja; la patada baja no se cubre de pie.
//  2) Gancho de cerca (inputs.forwardClose): adelante + P pegado = Gancho; lejos = puño fuerte; sin alcance (Gasu) = puño fuerte.
//  3) Clips opcionales: caminar atrás, guardia de pie / agachado, paso atrás, golpe recibido agachado (Joven elegante);
//     sin ese arte (Tobi) se usa exactamente el clip de antes.
//  4) La carrera y el paso atrás avanzan su animación (antes se veía solo el primer cuadro).
//  5) Secuencia de 3 etapas con arte propio (Personaje nuevo): ↓↙← + P, luego P, luego P.
//  6) Determinismo: dos corridas iguales dan el mismo MatchState.
import fs from "node:fs"; import vm from "node:vm"; import crypto from "node:crypto";
const root = new URL("..", import.meta.url).pathname;
const J = p => JSON.parse(fs.readFileSync(root + p, "utf8"));
const cfg = J("data/config.json"), roster = J("data/roster.json");
const def = id => { const c = roster.characters.find(x => x.id === id); return J(c.dir + c.char); };
const sb = { console, Math, Object, Array, Number, String, Boolean, JSON, Date }; sb.window = sb; vm.createContext(sb);
for (const s of ["engine/pg_rng.js", "engine/pg_cinematics.js", "engine/pg_sim.js", "engine/pg_ai.js"]) vm.runInContext(fs.readFileSync(root + s, "utf8"), sb, { filename: s });
const { PGSim } = sb; let fails = 0; const ok = (c, m) => { console.log((c ? "OK   " : "FALLA") + " " + m); if (!c) fails++; };
const N = () => ({ x: 0, down: false, up: false, block: false, upPress: false, punchPress: false, kickPress: false, specialPress: false, superPress: false });

// partida p1 vs p2; dist = separación inicial; devuelve helpers. in1/in2: entrada de cada lado (x relativo: +1 = adelante)
function partida(p1, p2, dist = 200, seed = 11) {
  const D = [def(p1), def(p2)], m = PGSim.createMatch(seed, structuredClone(cfg)), log = { moves: [], clips: [] };
  const abs = (f, i) => { const o = Object.assign(N(), i || {}); if (o.x) o.x = o.x * f.facing; return o; };
  const step = (i1, i2) => { PGSim.step(m, D, [abs(m.fighters[0], i1), abs(m.fighters[1], i2)]); const f = m.fighters[0];
    if (f.move && log.moves[log.moves.length - 1] !== f.move) log.moves.push(f.move);
    if (log.clips[log.clips.length - 1] !== f.clip) log.clips.push(f.clip); m.events.length = 0; };
  let g = 0; while (m.phase !== "fight" && g++ < 600) step();
  const c = m.cfg.arena.W / 2; m.fighters[0].x = c - dist / 2; m.fighters[1].x = c + dist / 2;
  return { m, D, log, step, f: m.fighters[0], o: m.fighters[1] };
}
const hold = (P, n, i1, i2) => { for (let k = 0; k < n; k++) P.step(i1, i2); };

// 1) golpes agachado
let P = partida("chimuelo", "tobi", 60); hold(P, 6, { down: true });
P.step({ down: true, punchPress: true }); hold(P, 3, { down: true });
const hbC = PGSim.hurtboxOf(P.f);
ok(P.log.moves.includes("c_punch"), `abajo + P = Puño agachado (moves ${P.log.moves.join(",")})`);
ok(Math.round(hbC.h) === cfg.hurtbox.crouchH, `caja de daño baja durante el golpe agachado (alto ${Math.round(hbC.h)})`);
P = partida("chimuelo", "tobi", 60); hold(P, 6, { down: true }, { block: true });
const hp0 = P.o.hp; P.step({ down: true, kickPress: true }, { block: true }); hold(P, 20, { down: true }, { block: true });
ok(P.log.moves.includes("c_kick") && P.o.hp < hp0, `abajo + K = Patada baja y le entra al que se cubre DE PIE (vida ${hp0} -> ${P.o.hp})`);
P = partida("chimuelo", "tobi", 60); hold(P, 6, { down: true }, { block: true, down: true });
const hp1 = P.o.hp; P.step({ down: true, kickPress: true }, { block: true, down: true }); hold(P, 20, { down: true }, { block: true, down: true });
ok(P.o.hp === hp1, `la Patada baja se cubre agachado (vida ${hp1} -> ${P.o.hp})`);

// 2) gancho de cerca
P = partida("el_aedillo", "tobi", 40); P.step({ x: 1, punchPress: true }); hold(P, 4);
ok(P.log.moves[0] === "close_punch", `El Aedillo pegado: adelante + P = Gancho (moves ${P.log.moves.join(",")})`);
P = partida("el_aedillo", "tobi", 160); P.step({ x: 1, punchPress: true }); hold(P, 4);
ok(P.log.moves[0] === "heavy_punch", `El Aedillo lejos: adelante + P = puño fuerte (moves ${P.log.moves.join(",")})`);
P = partida("gasu_harlequin", "tobi", 40); P.step({ x: 1, punchPress: true }); hold(P, 4);
ok(P.log.moves[0] === "heavy_punch", `Gasu (su Gancho no alcanza): adelante + P = puño fuerte (moves ${P.log.moves.join(",")})`);
P = partida("luchador_v2", "tobi", 40); const hp2 = P.o.hp; P.step({ x: 1, punchPress: true }); hold(P, 30);
ok(P.log.moves[0] === "close_punch" && P.o.hp < hp2, `Omar: el Gancho conecta pegado (vida ${hp2} -> ${P.o.hp})`);

// 3) clips opcionales
P = partida("joven_kof", "tobi", 200); hold(P, 4, { x: -1 });
ok(P.f.clip === "walk_back", `Joven: caminar atrás usa su arte (${P.f.clip})`);
P = partida("joven_kof", "tobi", 200); hold(P, 3, { block: true });
ok(P.f.clip === "guard_stand", `Joven: guardia de pie (${P.f.clip})`);
hold(P, 3, { block: true, down: true });
ok(P.f.clip === "crouch_guard", `Joven: guardia agachado al bajar la palanca (${P.f.clip})`);
P = partida("tobi", "joven_kof", 200); hold(P, 4, { x: -1 }); const tw = P.f.clip; hold(P, 3, { block: true });
ok(tw === "walk" && P.f.clip === "crouch_guard", `Tobi (sin ese arte): caminar atrás = ${tw}, guardia = ${P.f.clip} (como antes)`);
P = partida("chimuelo", "joven_kof", 50); hold(P, 4, { down: true }, { down: true }); const hpj = P.o.hp;
P.step({ down: true, kickPress: true }, { down: true }); let vio = false; for (let k = 0; k < 16; k++) { P.step({ down: true }, { down: true }); vio = vio || P.o.clip === "hurt_crouch"; }
ok(P.o.hp < hpj && vio, `Joven golpeado agachado usa su arte hurt_crouch (vida ${hpj} -> ${P.o.hp})`);

// 4) carrera y paso atrás animados
P = partida("joven_kof", "tobi", 300); P.step({ x: 1 }); P.step(); P.step({ x: 1 }); const t0 = P.f.clipTime; hold(P, 6, { x: 1 });
ok(P.f.state === "DASH" && P.f.clip === "run" && P.f.clipTime > t0, `carrera: el clip avanza (${P.f.state}, ${P.f.clip}, t ${t0} -> ${P.f.clipTime})`);
P = partida("joven_kof", "tobi", 200); P.step({ x: -1 }); P.step(); P.step({ x: -1 }); hold(P, 5);
ok(P.f.clip === "backdash" && P.f.clipTime > 0, `paso atrás con su arte y animado (${P.f.clip}, t ${P.f.clipTime})`);

// 5) secuencia de 3 etapas con arte propio
P = partida("personaje_maestro", "tobi", 60);
for (const s of [{ down: true }, { down: true, x: -1 }, { x: -1, punchPress: true }]) { P.step(s); }
for (let k = 0; k < 90; k++) P.step(k % 6 === 0 ? { punchPress: true } : {});
const seq = P.log.moves.filter(x => /^seq_/.test(x));
ok(seq.join(",") === "seq_1,seq_2,seq_3", `Personaje nuevo: ↓↙← + P, P, P = ${seq.join(" → ")}`);
const DM = def("personaje_maestro");
ok(["seq_1", "seq_2", "seq_3"].every(k => /^atk_seq/.test(DM.moves[k].clip)), "sus 3 etapas usan su propio arte (atk_seq1..3)");

// 6) determinismo
const corrida = () => { const Q = partida("marta_tere", "joven_kof", 80, 5);
  for (let k = 0; k < 400; k++) Q.step(k % 9 === 0 ? { down: true, kickPress: true } : k % 7 === 0 ? { x: 1, punchPress: true } : { x: k % 50 < 25 ? 1 : -1 }, k % 11 === 0 ? { block: true, down: true } : {});
  return crypto.createHash("sha1").update(JSON.stringify(Q.m)).digest("hex"); };
ok(corrida() === corrida(), "determinismo (misma entrada = mismo MatchState)");
console.log(fails ? `FALLAS: ${fails}` : "TODO OK"); process.exit(fails ? 1 : 0);
