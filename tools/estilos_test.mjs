// Prueba del ENCUENTRO (antes de la ronda 1) y de los ESTILOS DE PELEA de la CPU, con el motor real en Node.
// Uso: node tools/estilos_test.mjs [--rapido]
//  1) Datos: los 39 luchadores tienen estilo; cada estilo existe; cada frase citada («…») está en su expediente.
//  2) Encuentro: dura config.encounter.frames + roundIntro; la CPU no se mueve; un botón lo salta; sin encuentro
//     (opts.noEncounter) la ronda empieza como antes; la ronda 2 no lo repite.
//  3) Estilos: a los MISMOS luchadores se les pone cada estilo (y el rival juega siempre Equilibrado), así la diferencia
//     es solo del estilo y no del personaje. Mide lo que la CPU HIZO (distancia media, % de cuadros acercándose y
//     cubriéndose, saltos, agarres, golpes bajos, ataques) y cómo acabó (victorias, rondas por tiempo).
//     Comprueba que cada estilo hace lo que dice, que ninguno se queda esperando hasta el tiempo y que ninguno gana o
//     pierde muchísimo más que Equilibrado (aviso de equilibrio, no prueba de diseño).
//  4) Determinismo: misma semilla = mismo MatchState.
import fs from "node:fs"; import vm from "node:vm"; import crypto from "node:crypto";
const root = new URL("..", import.meta.url).pathname, RAPIDO = process.argv.includes("--rapido");
const J = p => JSON.parse(fs.readFileSync(root + p, "utf8"));
const cfg = J("data/config.json"), roster = J("data/roster.json"), FC = J("data/fighter_cinematics.json").fighters;
const playable = roster.characters.filter(c => c.status === "playable");
const DEF = {}; for (const c of playable) DEF[c.id] = J(c.dir + c.char);
const sb = { console, Math, Object, Array, Number, String, Boolean, JSON, Date }; sb.window = sb; vm.createContext(sb);
for (const s of ["engine/pg_rng.js", "engine/pg_cinematics.js", "engine/pg_sim.js", "engine/pg_ai.js"]) vm.runInContext(fs.readFileSync(root + s, "utf8"), sb, { filename: s });
const { PGSim, PGAI, PGCinematics } = sb; let fails = 0; const ok = (c, m) => { console.log((c ? "OK   " : "FALLA") + " " + m); if (!c) fails++; };
const N = () => ({ x: 0, down: false, up: false, block: false, upPress: false, punchPress: false, kickPress: false, specialPress: false, superPress: false });
const AI = cfg.ai, FS = AI.fighterStyle, SS = AI.styles;

// ---------- 1) datos
const sinEstilo = playable.filter(c => !FS[c.id] || !SS[FS[c.id].style]).map(c => c.id);
ok(!sinEstilo.length, `los ${playable.length} luchadores tienen un estilo válido${sinEstilo.length ? ": faltan " + sinEstilo : ""}`);
let malas = [];
for (const c of playable) { const f = FS[c.id]; if (!f) continue; const txt = JSON.stringify(FC[c.id] && FC[c.id].intro || {});
  for (const q of (f.fuente.match(/«([^»]+)»/g) || [])) if (!txt.includes(q.slice(1, -1))) malas.push(c.id + ": " + q); }
ok(!malas.length, "cada frase citada como fuente está tal cual en su expediente" + (malas.length ? " — " + malas.join(" | ") : ""));
const DEF_ID = playable.filter(c => DEF[c.id].id !== c.id).map(c => c.id);
ok(!DEF_ID.length, "el id de cada char.json coincide con el del elenco (la IA busca el estilo por defs.id)" + (DEF_ID.length ? ": " + DEF_ID : ""));

// ---------- 2) encuentro
{
  const D = [DEF.tobi, DEF.calavera], m = PGSim.createMatch(7, structuredClone(cfg)), E = cfg.encounter.frames, RI = cfg.timing.roundIntro;
  ok(m.encounter === E && m.phaseT === E + RI, `la ronda 1 empieza con el encuentro (${E} + ${RI} cuadros)`);
  const x0 = m.fighters.map(f => f.x); let moved = false, foc = new Set(), n = 0;
  while (m.phase === "intro") { const a = PGAI.decide(m, m.fighters[0], m.fighters[1], 3, D[0]), b = PGAI.decide(m, m.fighters[1], m.fighters[0], 3, D[1]);
    if (a.x || b.x || a.punchPress || b.punchPress) moved = true; const e = PGCinematics.encounterInfo(m); if (e) foc.add(e.focus);
    PGSim.step(m, D, [a, b]); n++; m.events.length = 0; }
  ok(!moved && m.fighters[0].x === x0[0] && m.fighters[1].x === x0[1], "durante el encuentro la CPU no hace nada y nadie se mueve en la simulación");
  ok(n === E + RI, `sin botones dura exactamente ${E + RI} cuadros (${n})`);
  ok(foc.has(0) && foc.has(1) && foc.has(-1), "la cámara presenta a J1, a J2 y vuelve al encuadre abierto");
  const m2 = PGSim.createMatch(7, structuredClone(cfg)); let k = 0, skipEv = false;
  while (m2.phase === "intro") { const i = N(); if (k === 30) i.punchPress = true; PGSim.step(m2, D, [i, N()]); if (k === 30 && m2.phaseT === RI - 1) skipEv = true; m2.events.length = 0; k++; }
  ok(skipEv && k === 30 + RI, `un botón en el cuadro 30 lo salta a la presentación normal (${k} cuadros en total)`);
  const m3 = PGSim.createMatch(7, structuredClone(cfg), { noEncounter: true });
  ok(m3.encounter === 0 && m3.phaseT === RI, "sin encuentro (Entrenamiento) la ronda empieza como antes");
  const c4 = structuredClone(cfg); c4.encounter.enabled = false; const m4 = PGSim.createMatch(7, c4);
  ok(m4.phaseT === RI, "config.encounter.enabled = false lo apaga");
  // botón en los primeros skipAfter cuadros: no salta (evita que la pulsación que cerró el menú lo salte)
  const m5 = PGSim.createMatch(7, structuredClone(cfg)); const i5 = N(); i5.punchPress = true; PGSim.step(m5, D, [i5, N()]);
  ok(m5.phaseT === E + RI - 1, "un botón en el primer cuadro no lo salta (skipAfter)");
}

// ---------- 3) estilos: CPU vs CPU
const ATQ = new Set(["ATTACK", "AIR_ATTACK", "SPECIAL", "SUPER", "THROW"]);
const RIVALES = ["tobi", "calavera", "personaje_08", "el_aedillo"].filter(id => DEF[id]);
const LEVEL = 3, FR = 60 * 99 * 3;
function pelea(a, b, seed, estilo) {
  const C = structuredClone(cfg); if (estilo) { C.ai.fighterStyle[a] = { style: estilo }; C.ai.fighterStyle[b] = { style: "equilibrado" }; }
  const D = [DEF[a], DEF[b]], m = PGSim.createMatch(seed, C);
  const st = { fr: 0, dist: 0, toward: 0, block: 0, jump: 0, thr: 0, low: 0, att: 0, timeR: 0, rounds: 0 };
  for (let t = 0; t < FR && !m.over; t++) {
    const i0 = PGAI.decide(m, m.fighters[0], m.fighters[1], LEVEL, D[0]), i1 = PGAI.decide(m, m.fighters[1], m.fighters[0], LEVEL, D[1]);
    if (m.phase === "fight") { const f = m.fighters[0], o = m.fighters[1], tw = o.x > f.x ? 1 : -1;
      st.fr++; st.dist += Math.abs(o.x - f.x); if (i0.x === tw) st.toward++; if (i0.block && !i0.punchPress) st.block++; if (i0.upPress) st.jump++;
      if (i0.block && i0.punchPress) st.thr++; if (i0.down && i0.kickPress) st.low++; }
    const pm = m.fighters[0].move, ps = m.fighters[0].state;
    PGSim.step(m, D, [i0, i1]);
    // ataque INICIADO (no botón pulsado): el luchador entra en un golpe/especial/súper/agarre o cambia de golpe (cancelación)
    { const f = m.fighters[0]; if (m.phase === "fight" && ATQ.has(f.state) && f.move && (f.move !== pm || !ATQ.has(ps))) st.att++; }
    for (const e of m.events) if (e.t === "round") st.rounds++;
    if (m.phase === "ko" && m.phaseT === cfg.timing.koFreeze && m.roundEnd === "time") st.timeR++;
    m.events.length = 0;
  }
  st.win = m.winner === 0 ? 1 : m.winner === 1 ? 0 : 0.5; st.hash = crypto.createHash("sha1").update(JSON.stringify(m)).digest("hex");
  return st;
}
const porEstilo = {}, SEEDS = RAPIDO ? [3, 17] : [3, 17, 29, 41];
const MUESTRA = RAPIDO ? playable.filter((c, i) => i % 3 === 0) : playable;
for (const k of Object.keys(SS).filter(k => k !== "_doc")) for (const c of MUESTRA) for (const r of RIVALES) for (const s of SEEDS) {
  if (r === c.id) continue;
  const st = pelea(c.id, r, s, k), A = porEstilo[k] || (porEstilo[k] = { n: 0, fr: 0, dist: 0, toward: 0, block: 0, jump: 0, thr: 0, low: 0, att: 0, timeR: 0, rounds: 0, win: 0 });
  A.n++; for (const q of ["fr", "dist", "toward", "block", "jump", "thr", "low", "att", "timeR", "rounds", "win"]) A[q] += st[q];
}
const pct = (a, b) => (100 * a / Math.max(1, b)).toFixed(1).padStart(5);
console.log("\nestilo          peleas  dist.media  acercarse  cubrirse  saltos  agarres/min  bajos/min  ataques/min  rondas x tiempo  victorias");
const R = {};
for (const [k, A] of Object.entries(porEstilo)) { const min = A.fr / 3600;
  R[k] = { dist: A.dist / A.fr, tw: A.toward / A.fr, bl: A.block / A.fr, ju: A.jump / min, th: A.thr / min, lo: A.low / min, at: A.att / min, tr: A.timeR / Math.max(1, A.rounds), w: A.win / A.n };
  console.log(`${(SS[k].label).padEnd(16)}${String(A.n).padStart(5)}  ${R[k].dist.toFixed(0).padStart(9)}  ${pct(A.toward, A.fr)} %  ${pct(A.block, A.fr)} %  ${R[k].ju.toFixed(1).padStart(6)}  ${R[k].th.toFixed(2).padStart(11)}  ${R[k].lo.toFixed(2).padStart(9)}  ${R[k].at.toFixed(1).padStart(11)}  ${pct(A.timeR, A.rounds)} %        ${(100 * R[k].w).toFixed(0).padStart(3)} %`);
}
console.log("");
const E0 = R.equilibrado;
if (E0) {
  if (R.presion) ok(R.presion.dist < E0.dist && R.presion.at > E0.at, "Presión pelea más pegada y ataca más que Equilibrado");
  if (R.contra) ok(R.contra.bl > E0.bl && R.contra.at < E0.at, "Contragolpe se cubre más y ataca menos que Equilibrado");
  if (R.distancia) ok(R.distancia.dist > E0.dist, "Media distancia pelea más lejos que Equilibrado");
  if (R.velocidad) ok(R.velocidad.ju > E0.ju, "Velocidad salta más que Equilibrado");
  if (R.caos) ok(R.caos.ju > E0.ju && R.caos.lo > E0.lo, "Impredecible salta más y tira más golpes bajos que Equilibrado");
  if (R.potencia) ok(R.potencia.th > E0.th, "Potencia agarra más que Equilibrado");
}
const fuera = Object.entries(R).filter(([k, v]) => E0 && Math.abs(v.w - E0.w) > 0.25).map(([k, v]) => `${k} ${(100 * v.w).toFixed(0)} %`);
console.log((fuera.length ? "AVISO" : "OK   ") + " equilibrio: ningún estilo gana 25 puntos más o menos que Equilibrado" + (fuera.length ? " — " + fuera.join(", ") : ""));
const lento = Object.entries(R).filter(([, v]) => v.tr > 0.25).map(([k]) => k);
ok(!lento.length, "ningún estilo termina más de 1 de cada 4 rondas por tiempo" + (lento.length ? ": " + lento : ""));
const a1 = pelea("cartel", "tobi", 99), a2 = pelea("cartel", "tobi", 99);
ok(a1.hash === a2.hash, "determinismo: misma semilla = mismo MatchState (con estilos y encuentro)");
console.log(fails ? `\n${fails} FALLA(S)` : "\nTODO OK");
process.exit(fails ? 1 : 0);
