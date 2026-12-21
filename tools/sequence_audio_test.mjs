// Prueba integral del motor de audio dinámico por golpe en secuencias activas (2026-12-18).
// Verifica ráfagas especiales, súpers, ocultos MAX, rekkas, proyectiles, bloqueos, perfiles por personaje,
// háptica dinámica, compatibilidad retroactiva y determinismo estricto de PGSim (0 mutaciones).
// Uso: node tools/sequence_audio_test.mjs
import fs from "node:fs";
import vm from "node:vm";
import crypto from "node:crypto";

const root = new URL("..", import.meta.url).pathname;
const J = p => JSON.parse(fs.readFileSync(root + p, "utf8"));
const cfg = J("data/config.json"), roster = J("data/roster.json");
const def = id => { const c = roster.characters.find(x => x.id === id); return J(c.dir + c.char); };

// --- Mock WebAudio instrumentado (registra nodos, frecuencias, duraciones y panorámica) ---
function createAudioHarness() {
  const rec = {
    oscs: [],
    filters: [],
    noises: [],
    panners: [],
    shapers: [],
    comps: [],
    haptics: [],
    now: 1.0
  };

  function makeParam(initial = 0) {
    const p = {
      value: initial,
      events: [],
      setValueAtTime(v, t) { p.value = v; p.events.push({ op: "set", v, t }); },
      linearRampToValueAtTime(v, t) { p.events.push({ op: "lin", v, t }); },
      exponentialRampToValueAtTime(v, t) { p.events.push({ op: "exp", v, t }); }
    };
    return p;
  }

  class MockAudioContext {
    constructor() {
      this.sampleRate = 44100;
      this.state = "running";
      this.destination = { _kind: "dest" };
    }
    get currentTime() { return rec.now; }
    resume() { this.state = "running"; return Promise.resolve(); }
    createGain() {
      return { _kind: "gain", gain: makeParam(1), connect(dst) { this._dst = dst; return dst; } };
    }
    createDynamicsCompressor() {
      const c = {
        _kind: "comp",
        threshold: makeParam(-14), knee: makeParam(18), ratio: makeParam(4),
        attack: makeParam(0.005), release: makeParam(0.18),
        connect(dst) { this._dst = dst; return dst; }
      };
      rec.comps.push(c);
      return c;
    }
    createWaveShaper() {
      const w = { _kind: "shaper", curve: null, oversample: "none", connect(dst) { this._dst = dst; return dst; } };
      rec.shapers.push(w);
      return w;
    }
    createConvolver() {
      return { _kind: "convolver", buffer: null, connect(dst) { this._dst = dst; return dst; } };
    }
    createStereoPanner() {
      const p = { _kind: "panner", pan: makeParam(0), connect(dst) { this._dst = dst; return dst; } };
      rec.panners.push(p);
      return p;
    }
    createBiquadFilter() {
      const f = {
        _kind: "filter", type: "lowpass", frequency: makeParam(1000), Q: makeParam(1), gain: makeParam(0),
        connect(dst) { this._dst = dst; return dst; }
      };
      rec.filters.push(f);
      return f;
    }
    createBuffer(ch, len, sr) {
      const data = Array.from({ length: ch }, () => new Float32Array(len));
      return { numberOfChannels: ch, length: len, sampleRate: sr, getChannelData(i) { return data[i]; } };
    }
    createOscillator() {
      const o = {
        _kind: "osc", type: "sine", frequency: makeParam(440), detune: makeParam(0),
        startT: 0, stopT: 0, dur: 0,
        connect(dst) { this._dst = dst; return dst; },
        start(t = rec.now) { this.startT = t; },
        stop(t = rec.now) { this.stopT = t; this.dur = Math.max(0, t - this.startT); }
      };
      rec.oscs.push(o);
      return o;
    }
    createBufferSource() {
      const s = {
        _kind: "bufsrc", buffer: null, loop: false, playbackRate: makeParam(1),
        startT: 0, stopT: 0, dur: 0,
        connect(dst) { this._dst = dst; return dst; },
        start(t = rec.now, _off = 0, d = 0) { this.startT = t; if (d) this.dur = d; },
        stop(t = rec.now) { this.stopT = t; if (!this.dur) this.dur = Math.max(0, t - this.startT); }
      };
      rec.noises.push(s);
      return s;
    }
  }

  const clearFrameLog = () => ({
    oscStart: rec.oscs.length,
    fltStart: rec.filters.length,
    noiStart: rec.noises.length,
    panStart: rec.panners.length,
    hapStart: rec.haptics.length
  });

  const sliceFrameLog = (mark) => {
    const oscs = rec.oscs.slice(mark.oscStart);
    const filters = rec.filters.slice(mark.fltStart);
    const noises = rec.noises.slice(mark.noiStart);
    const panners = rec.panners.slice(mark.panStart);
    const haptics = rec.haptics.slice(mark.hapStart);
    const maxOscDur = oscs.reduce((m, o) => Math.max(m, o.dur), 0);
    const maxNoiseDur = noises.reduce((m, s) => Math.max(m, s.dur), 0);
    const bpFreqs = filters.filter(f => f.type === "bandpass").map(f => f.frequency.value);
    const subFreqs = oscs.filter(o => o.type === "sine").map(o => o.frequency.value);
    return { oscs, filters, noises, panners, haptics, maxOscDur, maxNoiseDur, bpFreqs, subFreqs };
  };

  return { rec, MockAudioContext, clearFrameLog, sliceFrameLog };
}

const harness = createAudioHarness();
const sb = {
  console, Math, Object, Array, Number, String, Boolean, JSON, Date, Float32Array, WeakSet, Promise,
  AudioContext: harness.MockAudioContext,
  fetch: () => Promise.resolve({ ok: false, json: () => Promise.resolve({ files: [] }) }),
  requestAnimationFrame: () => 0,
  cancelAnimationFrame: () => {},
  AndroidBridge: { playHaptic: t => harness.rec.haptics.push(t) }
};
sb.window = sb;
vm.createContext(sb);
for (const s of ["engine/pg_rng.js", "engine/pg_cinematics.js", "engine/pg_sim.js", "engine/pg_audio.js"]) {
  vm.runInContext(fs.readFileSync(root + s, "utf8"), sb, { filename: s });
}
const { PGSim, PGAudio } = sb;
PGAudio.init({ sfxVoiceCount: 8 });

let fails = 0;
const ok = (c, m) => { console.log((c ? "OK   " : "FALLA") + " " + m); if (!c) fails++; };
const N = () => ({ x: 0, down: false, up: false, block: false, upPress: false, punchPress: false, kickPress: false, specialPress: false, superPress: false });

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

function runSequence(charId, moveName, { block = false, dist = 46, seed = 17, max = false, opponentId = "mateo", seqChain = null, withAudio = true, transformed = false } = {}) {
  if (withAudio) PGAudio.resetStats();
  const c = structuredClone(cfg);
  if (c.encounter) c.encounter.enabled = false;
  const dAtt = def(charId), dDef = def(opponentId);
  const mv = dAtt.moves[moveName];
  const D = [dAtt, dDef];
  const m = PGSim.createMatch(seed, c);
  const st = (a, b) => PGSim.step(m, D, [Object.assign(N(), a || {}), Object.assign(N(), b || {})]);
  let g = 0; while (m.phase !== "fight" && g++ < 900) { st(); m.events.length = 0; }

  const f = m.fighters[0], o = m.fighters[1];
  f.x = 340; o.x = 340 + dist;
  f.meter = 200;
  o.hp = 900; o.maxHp = 900;
  if (max || mv.hidden) { f.maxMode = true; f.maxT = 600; }
  if (mv.hidden && mv.lowHpPct) f.hp = Math.max(1, Math.floor(f.maxHp * mv.lowHpPct) - 2);
  if (transformed) f.transformed = true;
  const bInp = block ? { block: true, x: 1 } : null;
  for (let i = 0; i < 4; i++) { st(null, bInp); m.events.length = 0; }

  let q = seqChain ? inputSeqFor(dAtt, seqChain[0]) : inputSeqFor(dAtt, moveName);
  let chainIdx = 0;
  let started = false, ended = false, endT = -1;
  const targetMove = seqChain ? seqChain[seqChain.length - 1] : moveName;
  const hitFrames = [];
  const activationFrames = [];

  for (let t = 0; t < 400; t++) {
    let inp = null;
    if (q.length) {
      inp = q.shift();
    } else if (seqChain && chainIdx < seqChain.length - 1 && f.move === seqChain[chainIdx] && f.contact) {
      chainIdx++;
      q = [{ specialPress: true }];
      inp = q.shift();
    }

    st(inp, bInp);
    harness.rec.now += 1 / 60;

    if (!started && f.move === (seqChain ? seqChain[0] : targetMove)) started = true;
    if (started && !ended && f.move !== targetMove && (!seqChain || chainIdx === seqChain.length - 1) && f.state !== "SPECIAL" && f.state !== "SUPER") {
      ended = true; endT = t;
    }

    if (m.events.length) {
      const evCopy = m.events.map(e => e.t);
      if (withAudio) {
        const mark = harness.clearFrameLog();
        const prevTotal = PGAudio.getImpactStats().total;
        const prevSupAct = PGAudio.getImpactStats().superActivations;
        PGAudio.events(m.events, m, D);
        const slice = harness.sliceFrameLog(mark);
        const stNow = PGAudio.getImpactStats();
        if (stNow.total > prevTotal) {
          hitFrames.push({ frame: m.frame, events: evCopy, meta: structuredClone(stNow.lastMeta), slice });
        }
        if (stNow.superActivations > prevSupAct || evCopy.includes("angelic") || evCopy.includes("special_angelic")) {
          activationFrames.push({ frame: m.frame, events: evCopy, slice });
        }
      }
      m.events.length = 0;
    }

    if (started && ended && !m.projectiles.length && o.hitstun === 0 && o.blockstun === 0 && t > endT + 14) break;
  }

  const digest = crypto.createHash("sha1").update(JSON.stringify({
    hp: [f.hp, o.hp], x: [Math.round(f.x), Math.round(o.x)],
    meter: [f.meter, o.meter], state: [f.state, o.state], frame: m.frame
  })).digest("hex").slice(0, 12);

  return { started, hitFrames, activationFrames, stats: withAudio ? PGAudio.getImpactStats() : null, digest };
}

console.log("=== 1) CADENA DE MASTERIZACIÓN DE IMPACTOS Y ESTÉREO ===");
ok(harness.rec.shapers.length >= 1 && harness.rec.comps.length >= 2,
  `bus de impactos con saturación suave y compresor dedicado (shapers=${harness.rec.shapers.length}, comps=${harness.rec.comps.length})`);

console.log("\n=== 2) RÁFAGA ESPECIAL (tobi.uppercut): ESCALADO + REMATE FINAL CONTUNDENTE ===");
{
  const r = runSequence("tobi", "uppercut");
  const hits = r.hitFrames;
  const midHits = hits.filter(h => !h.meta.isFinal);
  const finHits = hits.filter(h => h.meta.isFinal);
  const midBpFreqs = midHits.map(h => h.slice.bpFreqs[0] || 0);
  const pitchRises = midBpFreqs.length >= 2 && midBpFreqs[midBpFreqs.length - 1] > midBpFreqs[0];
  const midTight = midHits.length >= 2 && midHits.every(h => h.slice.maxOscDur <= 0.16);
  const finPunchy = finHits.length >= 1 && finHits[finHits.length - 1].slice.maxOscDur >= 0.18;
  const hapticsOk = midHits.every(h => h.slice.haptics.includes("light")) &&
    finHits.some(h => h.slice.haptics.includes("heavy"));
  const stereoUsed = hits.some(h => h.slice.panners.length > 0 && Math.abs(h.meta.pan) > 0.02);
  ok(r.started && hits.length >= 3 && midHits.length >= 2 && finHits.length >= 1,
    `tobi.uppercut ráfaga capturada: totalHits=${hits.length} (intermedios=${midHits.length}, remate=${finHits.length})`);
  ok(pitchRises && midTight && finPunchy,
    `dinámica progresiva: bpFreqs=${midBpFreqs.map(v => Math.round(v)).join("->")} Hz, midMaxDur=${Math.max(...midHits.map(h => h.slice.maxOscDur)).toFixed(3)}s, finDur=${finHits[finHits.length - 1].slice.maxOscDur.toFixed(3)}s`);
  ok(hapticsOk && stereoUsed,
    `háptica escalada (mid=light -> fin=heavy) y panorámica estéreo activa (pan=${hits[0].meta.pan.toFixed(2)})`);
}

console.log("\n=== 3) SÚPER MULTIGOLPE (tobi.super y diego_cancha.tiempo_extra): 1 ACTIVACIÓN + IMPACTOS DINÁMICOS ===");
for (const [cid, mvName] of [["tobi", "super"], ["diego_cancha", "tiempo_extra"]]) {
  const r = runSequence(cid, mvName);
  const midHits = r.hitFrames.filter(h => !h.meta.isFinal);
  const finHits = r.hitFrames.filter(h => h.meta.isFinal);
  const noChoirOverlap = midHits.every(h => h.slice.maxOscDur <= 0.16 && h.slice.oscs.length <= 8);
  const finImpact = finHits.length >= 1 && finHits[finHits.length - 1].slice.maxOscDur >= 0.22;
  const finSuperHaptic = finHits.some(h => h.slice.haptics.includes("super"));
  ok(r.stats.superActivations === 1 && r.stats.superImpacts >= 5 && midHits.length >= 4 && finHits.length >= 1,
    `${cid}.${mvName}: activaciones=${r.stats.superActivations} (sin coros duplicados), impactos=${r.stats.superImpacts} (mid=${midHits.length}, fin=${finHits.length})`);
  ok(noChoirOverlap && finImpact && finSuperHaptic,
    `  claridad en ráfaga: midMaxDur=${Math.max(...midHits.map(h => h.slice.maxOscDur)).toFixed(3)}s, finDur=${finHits[finHits.length - 1].slice.maxOscDur.toFixed(3)}s, hapticFin=super`);
}

console.log("\n=== 4) OCULTO MAX (tobi.dm_oculto): ACTIVACIÓN ANGELICAL + RÁFAGA CRISTALINA + REMATE ===");
{
  const r = runSequence("tobi", "dm_oculto", { max: true });
  const midHits = r.hitFrames.filter(h => !h.meta.isFinal);
  const finHits = r.hitFrames.filter(h => h.meta.isFinal);
  const midClean = midHits.length >= 6 && midHits.every(h => h.slice.maxOscDur <= 0.18);
  const finChord = finHits.length >= 1 && finHits[finHits.length - 1].slice.maxOscDur >= 0.35 && finHits[finHits.length - 1].slice.oscs.length >= 5;
  ok(r.stats.superActivations === 0 && r.stats.hiddenImpacts >= 7 && midClean && finChord,
    `tobi.dm_oculto: hiddenImpacts=${r.stats.hiddenImpacts}, mid=${midHits.length} (maxDur=${Math.max(...midHits.map(h => h.slice.maxOscDur)).toFixed(3)}s), finDur=${finHits[finHits.length - 1].slice.maxOscDur.toFixed(3)}s (acorde=${finHits[finHits.length - 1].slice.oscs.length} oscs)`);
}

console.log("\n=== 5) ESPECIAL SECUENCIAL REKKA 3 ETAPAS (tobi.seq_1 -> seq_2 -> seq_3) ===");
{
  const r = runSequence("tobi", "seq_3", { seqChain: ["seq_1", "seq_2", "seq_3"] });
  const stages = [...new Set(r.hitFrames.map(h => h.meta.seqStage))].sort();
  const hasStage3Fin = r.hitFrames.some(h => h.meta.seqStage === 3 && h.meta.isFinal);
  ok(stages.includes(1) && stages.includes(2) && stages.includes(3) && hasStage3Fin,
    `cadena Rekka 3 etapas sonorizada: etapas=${stages.join(",")}, impactos=${r.hitFrames.length}, remateEtapa3=${hasStage3Fin}`);
}

console.log("\n=== 6) PROYECTIL MULTIGOLPE Y PERFILES ACÚSTICOS (ENERGY / BLADE / VESTÍA / HEAVY) ===");
{
  let projTarget = null;
  for (const ch of roster.characters) {
    if (ch.status !== "playable") continue;
    const d = def(ch.id);
    for (const [name, mv] of Object.entries(d.moves)) {
      if (mv.spawns && mv.special && !mv.super && !mv.hidden) { projTarget = { charId: ch.id, move: name }; break; }
    }
    if (projTarget) break;
  }
  const rp = runSequence(projTarget.charId, projTarget.move, { dist: 140 });
  const allEnergy = rp.hitFrames.length >= 2 && rp.hitFrames.every(h => h.meta.flavor === "energy");
  const hasProjFin = rp.hitFrames.some(h => h.meta.isFinal);
  ok(allEnergy && hasProjFin,
    `proyectil multigolpe (${projTarget.charId}.${projTarget.move}): hits=${rp.hitFrames.length}, flavor=energy, remate=${hasProjFin}`);

  // Perfil Modo Vestía (Sofi transformada)
  const sofi = roster.characters.find(c => c.status === "playable" && def(c.id).autoTransform);
  if (sofi) {
    const ds = def(sofi.id);
    const sp = Object.keys(ds.moves).find(k => ds.moves[k].special && !ds.moves[k].super && !ds.moves[k].transformsInto && ds.moves[k].frames);
    const rv = runSequence(sofi.id, sp, { transformed: true });
    ok(rv.hitFrames.length >= 2 && rv.hitFrames.every(h => h.meta.isVestia && h.meta.flavor === "blade"),
      `Modo Vestía (${sofi.id}.${sp}): hits=${rv.hitFrames.length}, isVestia=true, flavor=blade`);
  }

  // Cobertura de sabores en los 41 personajes jugables
  const flavorCounts = { strike: 0, blade: 0, energy: 0, heavy: 0 };
  let totalMoves = 0;
  for (const ch of roster.characters) {
    if (ch.status !== "playable") continue;
    const d = def(ch.id);
    for (const [mName, mv] of Object.entries(d.moves)) {
      if (!(mv.special || mv.super || mv.hidden) || mv.transformsInto) continue;
      totalMoves++;
      const fakeMatch = { frame: 10, cfg, fighters: [{ side: 0, move: mName, transformed: false, maxMode: false, comboCount: 1 }, { side: 1, state: "HITSTUN" }], projectiles: [], fx: [{ t: "hit", kind: "light", side: 0, x: 500, combo: 1, anim: mv.hitAnim || null }] };
      const meta = PGAudio.describeHit("light", fakeMatch, [d, d]);
      if (flavorCounts[meta.flavor] != null) flavorCounts[meta.flavor]++;
    }
  }
  ok(totalMoves >= 350 && flavorCounts.strike > 0 && flavorCounts.energy > 0 && flavorCounts.heavy > 0,
    `clasificación acústica en 41 personajes (${totalMoves} movimientos): strike=${flavorCounts.strike}, blade=${flavorCounts.blade}, energy=${flavorCounts.energy}, heavy=${flavorCounts.heavy}`);
}

console.log("\n=== 7) RÁFAGA BLOQUEADA (tobi.super EN GUARDIA) ===");
{
  const rb = runSequence("tobi", "super", { block: true });
  const blkHits = rb.hitFrames;
  const bpFreqs = blkHits.map(h => h.slice.bpFreqs[0] || 0);
  const rises = bpFreqs.length >= 3 && bpFreqs[bpFreqs.length - 1] > bpFreqs[0];
  ok(rb.stats.blocks >= 4 && rb.stats.superActivations === 1 && rises,
    `tobi.super bloqueado: blocks=${rb.stats.blocks}, activaciones=${rb.stats.superActivations}, freqBloqueo=${bpFreqs.slice(0, 4).map(v => Math.round(v)).join("->")} Hz`);
}

console.log("\n=== 8) COMPATIBILIDAD RETROACTIVA Y DETERMINISMO ESTRICTO DE PGSIM ===");
{
  let legacyErr = null;
  try {
    PGAudio.events([{ t: "light" }, { t: "heavy" }, { t: "block" }, { t: "ui" }]);
    PGAudio.sfx("confirm");
  } catch (e) { legacyErr = e; }
  ok(!legacyErr, `PGAudio.events(list) sin match/defs compatible sin errores`);

  const noAudioA = runSequence("tobi", "super", { seed: 77, withAudio: false });
  const withAudioA = runSequence("tobi", "super", { seed: 77, withAudio: true });
  const noAudioB = runSequence("tobi", "dm_oculto", { seed: 91, max: true, withAudio: false });
  const withAudioB = runSequence("tobi", "dm_oculto", { seed: 91, max: true, withAudio: true });
  ok(noAudioA.digest === withAudioA.digest && noAudioB.digest === withAudioB.digest,
    `determinismo PGSim intacto (0 mutación): super=${noAudioA.digest}==${withAudioA.digest}, oculto=${noAudioB.digest}==${withAudioB.digest}`);
}

console.log("\n" + (fails ? `FALLÓ (${fails} fallos)` : "TODO OK — audio dinámico de secuencias activas validado"));
process.exit(fails ? 1 : 0);
