// Prueba integral de ráfagas multigolpe y doble duración en especiales, súpers y ocultos MAX (2026-12-18).
// Uso: node tools/special_flurry_test.mjs
import fs from "node:fs";
import vm from "node:vm";
import crypto from "node:crypto";

const root = new URL("..", import.meta.url).pathname;
const J = p => JSON.parse(fs.readFileSync(root + p, "utf8"));
const cfg = J("data/config.json"), roster = J("data/roster.json");
const def = id => { const c = roster.characters.find(x => x.id === id); return J(c.dir + c.char); };
const sb = { console, Math, Object, Array, Number, String, Boolean, JSON, Date };
sb.window = sb;
vm.createContext(sb);
for (const s of ["engine/pg_rng.js", "engine/pg_cinematics.js", "engine/pg_sim.js", "engine/pg_ai.js"]) {
  vm.runInContext(fs.readFileSync(root + s, "utf8"), sb, { filename: s });
}
const { PGSim } = sb;

let fails = 0;
const ok = (c, m) => { console.log((c ? "OK   " : "FALLA") + " " + m); if (!c) fails++; };
const N = () => ({ x: 0, down: false, up: false, block: false, upPress: false, punchPress: false, kickPress: false, specialPress: false, superPress: false });

// Helper: convierte la especificación real de def.inputs del movimiento en secuencia legal de cuadros
function inputSeqFor(dAtt, moveName) {
  const mv = dAtt.moves[moveName];
  const I = dAtt.inputs || {};
  const list = [].concat(I.hidden || [], I.supers || [], I.specials || []);
  const spec = list.find(s => s.move === moveName) || {};
  const m = spec.motion;
  const b = spec.button || (mv.hidden ? "kick" : mv.super ? "punch" : "special");
  const btn = b === "kick" ? { kickPress: true }
    : b === "special" ? { specialPress: true }
    : b === "super" ? { superPress: true }
    : { punchPress: true };
  if (m === "qcb2") return [{ down: true }, { x: -1 }, { down: true }, { x: -1, ...btn }];
  if (m === "qcf2") return [{ down: true }, { x: 1 }, { down: true }, { x: 1, ...btn }];
  if (m === "qcf")  return [{ down: true }, { down: true, x: 1 }, { x: 1, ...btn }];
  if (m === "qcb")  return [{ down: true }, { down: true, x: -1 }, { x: -1, ...btn }];
  if (m === "dp")   return [{ x: 1 }, { down: true }, { down: true, x: 1, ...btn }];
  if (m === "hcf")  return [{ x: -1 }, { down: true }, { x: 1, ...btn }];
  if (m === "hcb")  return [{ x: 1 }, { down: true }, { x: -1, ...btn }];
  if (mv.super || mv.hidden) return [{ superPress: true }];
  return [{ specialPress: true }];
}

// Simula un movimiento específico directamente en 60 Hz y mide golpes, daño, duración, frames válidos y estado final
function simMove(charId, moveName, { flurryOn = true, block = false, dist = 46, seed = 11, max = false, opponentId = "mateo", seqChain = null } = {}) {
  const c = structuredClone(cfg);
  if (c.encounter) c.encounter.enabled = false;
  if (c.specialFlurry) c.specialFlurry.enabled = flurryOn;
  const dAtt = def(charId), dDef = def(opponentId);
  const mv = dAtt.moves[moveName];
  if (!mv) throw new Error(`Move ${charId}.${moveName} not found`);
  const D = [dAtt, dDef];
  const m = PGSim.createMatch(seed, c);
  const st = (a, b) => PGSim.step(m, D, [Object.assign(N(), a || {}), Object.assign(N(), b || {})]);
  let g = 0; while (m.phase !== "fight" && g++ < 900) st();
  const f = m.fighters[0], o = m.fighters[1];
  f.x = 380; o.x = 380 + dist;
  f.meter = 200;
  o.hp = 900; o.maxHp = 900; // evitar KO prematuro para medir todos los golpes del súper/oculto
  if (max || mv.hidden) { f.maxMode = true; f.maxT = 600; }
  if (mv.hidden && mv.lowHpPct) o.hp = 900, f.hp = Math.max(1, Math.floor(f.maxHp * mv.lowHpPct) - 2);
  const bInp = block ? { block: true, x: 1 } : null;
  for (let i = 0; i < 4; i++) st(null, bInp);

  const hp0 = o.hp, guard0 = o.guard;
  const clip = dAtt.clips[mv.clip];
  const maxClipLen = clip ? clip.frames.length : 0;

  // Para movimientos con seqStage > 1 sin seqChain, arrancamos el move de forma limpia o vía seqChain
  let q = seqChain ? inputSeqFor(dAtt, seqChain[0]) : inputSeqFor(dAtt, moveName);
  let chainIdx = 0;
  let started = false, ended = false, durFrames = 0, activeFrames = 0, startT = -1, endT = -1;
  let maxCombo = 0, hitCount = 0, blockHits = 0, dropped = false;
  let oobClip = false, premLaunch = false, premDown = false, finalLaunched = false, finalDown = false;
  let lastCombo = 0, lastHitstopT = 0;
  const targetMove = seqChain ? seqChain[seqChain.length - 1] : moveName;

  for (let t = 0; t < 420; t++) {
    let inp = null;
    if (q.length) {
      inp = q.shift();
    } else if (seqChain && chainIdx < seqChain.length - 1 && f.move === seqChain[chainIdx] && f.contact) {
      chainIdx++;
      q = [{ specialPress: true }];
      inp = q.shift();
    }

    const prevOState = o.state;
    const prevBlockStun = o.blockstun;
    const prevGuard = o.guard;
    const prevCC = f.comboCount;

    st(inp, bInp);

    if (!started && f.move === targetMove) {
      started = true;
      startT = t;
    }
    if (started && !ended) {
      if (f.move === targetMove) {
        if (m.hitstop === 0 && !m.cinematic) durFrames++;
        if (f.clipIdx < -1 || (maxClipLen > 0 && f.clipIdx >= maxClipLen)) oobClip = true;
        if (PGSim.hitboxActive(f, dAtt)) activeFrames++;
      } else {
        ended = true;
        endT = t;
      }
    }

    if (f.comboCount > prevCC) {
      hitCount += (f.comboCount - prevCC);
      if (f.comboCount > maxCombo) maxCombo = f.comboCount;
    }
    if (block && o.guard < prevGuard) blockHits++;
    const fl = PGSim.flurryOf(mv, c, dAtt);
    const inActiveNow = mv.frames && f.move === targetMove && f.moveFrame <= mv.frames.startup + ((fl && fl.active > 0) ? fl.active : mv.frames.active);
    if (!block && maxCombo > 0 && f.comboCount === 0 && started && !ended && inActiveNow) {
      dropped = true;
    }
    // Detectar launcher/knockdown prematuro durante los pulsos intermedios de una ráfaga
    if (!block && started && !ended && f.move === targetMove && fl && !fl.noMelee && fl.hits > 1) {
      const S0 = mv.frames ? mv.frames.startup : 0;
      const A0 = fl.active || (mv.frames ? mv.frames.active : 0);
      const af = f.moveFrame - S0;
      const seg = af > 0 && A0 > 0 ? Math.min(fl.hits - 1, Math.floor((af - 1) * fl.hits / A0)) : 0;
      if (seg < fl.hits - 1 && f.comboCount > 0 && f.comboCount < fl.hits) {
        if (o.vy < -3 && o.y < -1) premLaunch = true;
        if (o.state === PGSim.States.KNOCKDOWN) premDown = true;
      }
    }
    if (o.vy < -3 || o.y < -5) finalLaunched = true;
    if (o.state === PGSim.States.KNOCKDOWN) finalDown = true;
    if (started && ended && !m.projectiles.length && o.hitstun === 0 && o.blockstun === 0 && t > endT + 12) break;
  }

  return {
    started,
    ended,
    durFrames,
    activeFrames,
    damage: hp0 - o.hp,
    guardLost: guard0 - o.guard,
    guardCrushed: o.guard <= 0,
    maxCombo,
    hitCount,
    blockHits,
    dropped,
    oobClip,
    premLaunch,
    premDown,
    finalLaunched,
    finalDown,
    digest: crypto.createHash("sha1").update(JSON.stringify({
      hp: [f.hp, o.hp], x: [Math.round(f.x), Math.round(o.x)],
      cc: f.comboCount, m: f.meter, st: [f.state, o.state], durFrames
    })).digest("hex").slice(0, 12)
  };
}

console.log("=== 1) COBERTURA GLOBAL EN LOS 41 PERSONAJES JUGABLES ===");
{
  let playableCount = 0;
  let eligibleTotal = 0, upgradedTotal = 0;
  let normalsExcluded = 0, normalsLeaked = 0;
  let grabsExcluded = 0, grabsLeaked = 0;
  let transformsExcluded = 0, transformsLeaked = 0;
  let legacySkipped = [];
  const countsByType = { special: 0, seq: 0, super: 0, hidden: 0, projectile: 0 };

  for (const ch of roster.characters) {
    if (ch.status !== "playable") continue;
    playableCount++;
    const d = def(ch.id);
    for (const [name, mv] of Object.entries(d.moves)) {
      const fl = PGSim.flurryOf(mv, cfg, d);
      if (mv.transformsInto) {
        if (fl === null) transformsExcluded++; else transformsLeaked++;
        continue;
      }
      if (mv.type === "throw" || mv.type === "command_grab") {
        if (fl === null) grabsExcluded++; else grabsLeaked++;
        continue;
      }
      if (!(mv.special || mv.super || mv.hidden)) {
        if (fl === null) normalsExcluded++; else normalsLeaked++;
        continue;
      }
      if (!mv.frames && !mv.spawns) {
        legacySkipped.push(`${ch.id}.${name}`);
        continue;
      }
      eligibleTotal++;
      if (fl && fl.hits >= 2) {
        upgradedTotal++;
        if (fl.noMelee && mv.spawns) countsByType.projectile++;
        else if (mv.hidden) countsByType.hidden++;
        else if (mv.super) countsByType.super++;
        else if (mv.seqStage) countsByType.seq++;
        else countsByType.special++;
      } else {
        console.log(`  NO CUBIERTO: ${ch.id}.${name}`);
      }
    }
  }
  ok(playableCount === 41, `roster jugable auditado: ${playableCount}/41 personajes`);
  ok(upgradedTotal === eligibleTotal && eligibleTotal >= 350,
    `cobertura specialFlurry: ${upgradedTotal}/${eligibleTotal} movimientos elegibles (special=${countsByType.special}, seq=${countsByType.seq}, super=${countsByType.super}, hidden=${countsByType.hidden}, proj=${countsByType.projectile})`);
  ok(normalsLeaked === 0 && grabsLeaked === 0 && transformsLeaked === 0,
    `exclusiones limpias: normales=${normalsExcluded}, grabs=${grabsExcluded}, transform=${transformsExcluded} (0 fugas)`);
  console.log(`INFO  movimientos legacy sin mv.frames omitidos intencionalmente (${legacySkipped.length}): ${legacySkipped.join(", ")}`);
}

console.log("\n=== 2) COMPARATIVA FLURRY OFF vs ON EN SIMULACIÓN REAL 60 HZ ===");
{
  const cases = [
    { label: "Especial estándar (tobi.fireball)", charId: "tobi", move: "fireball", minHits: 3, minDurMul: 1.80, maxDmgRatio: 1.25, minDmgRatio: 0.72 },
    { label: "Especial launcher (tobi.uppercut)", charId: "tobi", move: "uppercut", minHits: 3, minDurMul: 1.80, maxDmgRatio: 1.25, minDmgRatio: 0.72, checkDeferredLaunch: true },
    { label: "Especial knockdown (diego_cancha.tackle)", charId: "diego_cancha", move: "tackle", minHits: 3, minDurMul: 1.75, maxDmgRatio: 1.25, minDmgRatio: 0.72, checkDeferredDown: true },
    { label: "Secuencia etapa 1 (tobi.seq_1)", charId: "tobi", move: "seq_1", minHits: 2, minDurMul: 1.80, maxDmgRatio: 1.25, minDmgRatio: 0.72 },
    { label: "Súper estándar (tobi.super)", charId: "tobi", move: "super", minHits: 5, minDurMul: 1.80, maxDmgRatio: 1.25, minDmgRatio: 0.75 },
    { label: "Súper Toker (diego_cancha.tiempo_extra)", charId: "diego_cancha", move: "tiempo_extra", minHits: 5, minDurMul: 1.80, maxDmgRatio: 1.25, minDmgRatio: 0.75 },
    // Nota: en OFF dm_oculto lanzaba al rival en el golpe 1 de 4 (21 dmg) fallando los otros 3 golpes; en ON conecta los 8 golpes dentro del tope hiddenMax (<=115)
    { label: "Oculto MAX (tobi.dm_oculto)", charId: "tobi", move: "dm_oculto", minHits: 7, minDurMul: 1.80, absDmgMin: 70, absDmgMax: 120, max: true }
  ];

  for (const tc of cases) {
    const off = simMove(tc.charId, tc.move, { flurryOn: false, max: !!tc.max });
    const on = simMove(tc.charId, tc.move, { flurryOn: true, max: !!tc.max });
    const durRatio = off.durFrames > 0 ? on.durFrames / off.durFrames : 0;
    const dmgRatio = off.damage > 0 ? on.damage / off.damage : 0;
    const dmgOk = tc.absDmgMin != null
      ? (on.damage >= tc.absDmgMin && on.damage <= tc.absDmgMax)
      : (dmgRatio >= tc.minDmgRatio && dmgRatio <= tc.maxDmgRatio);
    const pass = off.started && on.started &&
      on.maxCombo >= tc.minHits && on.maxCombo > off.maxCombo &&
      durRatio >= tc.minDurMul &&
      dmgOk &&
      !on.dropped && !on.oobClip;
    ok(pass, `${tc.label}: hits ${off.maxCombo}->${on.maxCombo}, dur ${off.durFrames}->${on.durFrames}f (${durRatio.toFixed(2)}x), dmg ${off.damage}->${on.damage} (${(dmgRatio * 100).toFixed(0)}%), drop=${on.dropped}, oob=${on.oobClip}`);
    if (tc.checkDeferredLaunch) {
      ok(!on.premLaunch && on.finalLaunched, `  ${tc.charId}.${tc.move}: launcher diferido al golpe final (premLaunch=${on.premLaunch}, finalLaunched=${on.finalLaunched})`);
    }
    if (tc.checkDeferredDown) {
      ok(!on.premDown && on.finalDown, `  ${tc.charId}.${tc.move}: knockdown diferido al golpe final (premDown=${on.premDown}, finalDown=${on.finalDown})`);
    }
  }
}

console.log("\n=== 3) PROYECTILES ESPECIALES Y SÚPERS MULTIGOLPE ===");
{
  let projSpecial = null, projSuper = null;
  for (const ch of roster.characters) {
    if (ch.status !== "playable") continue;
    const d = def(ch.id);
    for (const [name, mv] of Object.entries(d.moves)) {
      if (!mv.spawns) continue;
      if (mv.special && !mv.super && !mv.hidden && !projSpecial) projSpecial = { charId: ch.id, move: name };
      if (mv.super && !mv.hidden && !projSuper) projSuper = { charId: ch.id, move: name };
    }
  }
  for (const [label, target, minHits] of [
    ["Proyectil especial", projSpecial, 2],
    ["Proyectil súper", projSuper, 3]
  ]) {
    if (!target) { ok(false, `${label}: no encontrado`); continue; }
    const off = simMove(target.charId, target.move, { flurryOn: false, dist: 140 });
    const on = simMove(target.charId, target.move, { flurryOn: true, dist: 140 });
    const dmgRatio = off.damage > 0 ? on.damage / off.damage : 0;
    const pass = off.started && on.started &&
      on.hitCount >= minHits && on.hitCount > off.hitCount &&
      on.maxCombo >= minHits &&
      dmgRatio >= 0.70 && dmgRatio <= 1.30 && !on.oobClip;
    ok(pass, `${label} (${target.charId}.${target.move}): hits ${off.hitCount}->${on.hitCount}, combo ${off.maxCombo}->${on.maxCombo}, dmg ${off.damage}->${on.damage} (${(dmgRatio * 100).toFixed(0)}%)`);
  }
}

console.log("\n=== 4) BLOQUEO DE RÁFAGA (GUARDIA Y BLOCKSTRING) ===");
{
  const blkOff = simMove("tobi", "super", { flurryOn: false, block: true });
  const blkOn = simMove("tobi", "super", { flurryOn: true, block: true });
  ok(blkOn.started && blkOn.blockHits >= 4 && blkOn.maxCombo === 0 && !blkOn.guardCrushed,
    `tobi.super bloqueado: blockHits ${blkOff.blockHits}->${blkOn.blockHits}, unblocked=${blkOn.maxCombo}, guardLost ${blkOff.guardLost}->${blkOn.guardLost}, guardCrushed=${blkOn.guardCrushed}`);
}

console.log("\n=== 5) BARRIDO DE SEGURIDAD EN LOS 41 PERSONAJES (SIN OOB NI DROPS EN SÚPER) ===");
{
  let testedSupers = 0, oobAny = 0, superMultiOk = 0;
  const badSupers = [];
  for (const ch of roster.characters) {
    if (ch.status !== "playable") continue;
    const d = def(ch.id);
    const superEntry = Object.entries(d.moves).find(([, mv]) => mv.super && !mv.hidden && mv.frames && !mv.transformsInto && mv.type !== "command_grab");
    if (!superEntry) continue;
    const [mName, mv] = superEntry;
    const dist = (mv.spawns && Array.isArray(mv.hitFrames) && mv.hitFrames.length === 0) ? 130 : 44;
    const r = simMove(ch.id, mName, { flurryOn: true, dist });
    testedSupers++;
    if (r.oobClip) oobAny++;
    if (r.started && r.maxCombo >= 3) superMultiOk++;
    else badSupers.push(`${ch.id}.${mName}(started=${r.started},combo=${r.maxCombo},hits=${r.hitCount})`);
  }
  ok(oobAny === 0, `índices de sprite dentro de rango en ${testedSupers}/${testedSupers} súpers probados (0 OOB, sin arte inventado)`);
  ok(superMultiOk === testedSupers, `súpers multigolpe conectan en ${superMultiOk}/${testedSupers} personajes${badSupers.length ? " — revisar: " + badSupers.slice(0, 6).join(", ") : ""}`);
}

console.log("\n=== 6) DETERMINISMO ESTRICTO (SHA-1 IDÉNTICO) ===");
{
  const a = simMove("tobi", "super", { flurryOn: true, seed: 42 });
  const b = simMove("tobi", "super", { flurryOn: true, seed: 42 });
  const c1 = simMove("tobi", "dm_oculto", { flurryOn: true, seed: 99, max: true });
  const c2 = simMove("tobi", "dm_oculto", { flurryOn: true, seed: 99, max: true });
  ok(a.digest === b.digest && c1.digest === c2.digest,
    `determinismo exacto: super=${a.digest}==${b.digest}, oculto=${c1.digest}==${c2.digest}`);
}

console.log("\n" + (fails ? `FALLÓ (${fails} fallos)` : "TODO OK — ráfagas multigolpe y doble duración validadas"));
process.exit(fails ? 1 : 0);
