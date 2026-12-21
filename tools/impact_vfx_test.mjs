// Prueba integral de partículas explosivas y de impacto cinemáticas personalizadas por personaje (2026-12-19).
// Verifica los 10 estilos de personajes + Modo Vestía, escalado de ráfagas a remate, Súper/Oculto MAX, Rekka ×3,
// proyectiles multigolpe, bloqueo reforzado, tope/reciclaje del pool, calidad simple/full y determinismo PGSim.
// Uso: node tools/impact_vfx_test.mjs
import fs from "node:fs";
import vm from "node:vm";
import crypto from "node:crypto";

const root = new URL("..", import.meta.url).pathname;
const J = p => JSON.parse(fs.readFileSync(root + p, "utf8"));
const cfg = J("data/config.json");
const roster = J("data/roster.json");
const hiddenFx = J("data/hidden_particle_fx.json");
const def = id => {
  const c = roster.characters.find(x => x.id === id);
  const d = J(c.dir + c.char);
  const own = hiddenFx.characters && hiddenFx.characters[id];
  d.hiddenParticles = own ? Object.assign({}, hiddenFx.defaults || {}, own) : null;
  return d;
};

// --- Mock mínimo de PixiJS v8 + Canvas 2D para probar PGFx real ---
function createPixiHarness() {
  const texturesMade = [];
  const makeCtx2d = () => {
    const grad = { addColorStop() {} };
    return {
      fillStyle: "", strokeStyle: "", lineWidth: 1, lineCap: "butt", lineJoin: "miter",
      createRadialGradient: () => grad,
      createLinearGradient: () => grad,
      fillRect() {}, beginPath() {}, moveTo() {}, lineTo() {}, quadraticCurveTo() {},
      bezierCurveTo() {}, arc() {}, ellipse() {}, closePath() {}, fill() {}, stroke() {},
      save() {}, restore() {}, translate() {}
    };
  };
  const document = {
    createElement(tag) {
      return { tag, width: 0, height: 0, getContext: () => makeCtx2d() };
    }
  };
  class Container {
    constructor() { this.children = []; this.parent = null; }
    addChild(...items) {
      for (const it of items) {
        if (it.parent && it.parent !== this) {
          const i = it.parent.children.indexOf(it);
          if (i >= 0) it.parent.children.splice(i, 1);
        }
        it.parent = this;
        if (!this.children.includes(it)) this.children.push(it);
      }
    }
    addChildAt(it, idx) { it.parent = this; this.children.splice(idx, 0, it); }
  }
  class Sprite {
    constructor(tex = null) {
      this.texture = tex; this.parent = null; this.visible = true;
      this.x = 0; this.y = 0; this.rotation = 0; this.alpha = 1; this.tint = 0xffffff;
      this.blendMode = "normal"; this.width = 0; this.height = 0;
      this.anchor = { x: 0, y: 0, set(ax, ay = ax) { this.x = ax; this.y = ay; } };
      this.scale = { x: 1, y: 1, set(sx, sy = sx) { this.x = sx; this.y = sy; } };
    }
  }
  class Point {
    constructor(x = 0, y = 0) { this.x = x; this.y = y; }
    set(x, y) { this.x = x; this.y = y; }
  }
  const PIXI = {
    Container, Sprite, Point,
    Texture: {
      WHITE: { _id: "WHITE" },
      from(c) { const t = { _id: "tex_" + texturesMade.length, w: c.width, h: c.height }; texturesMade.push(t); return t; }
    }
  };
  return { PIXI, document, texturesMade };
}

const pixi = createPixiHarness();
const sb = {
  console, Math, Object, Array, Number, String, Boolean, JSON, Date, WeakSet,
  PIXI: pixi.PIXI,
  document: pixi.document
};
sb.window = sb;
vm.createContext(sb);
for (const s of ["engine/pg_rng.js", "engine/pg_cinematics.js", "engine/pg_sim.js", "engine/pg_fx.js"]) {
  vm.runInContext(fs.readFileSync(root + s, "utf8"), sb, { filename: s });
}
const { PGSim, PGFx } = sb;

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

function simVfx(charId, moveName, { block = false, dist = 46, seed = 23, max = false, opponentId = "mateo", seqChain = null, transformed = false, quality = "full", withVfx = true } = {}) {
  const c = structuredClone(cfg);
  if (c.encounter) c.encounter.enabled = false;
  const dAtt = def(charId), dDef = def(opponentId);
  const mv = dAtt.moves[moveName];
  const D = [dAtt, dDef];
  const m = PGSim.createMatch(seed, c);
  const P = withVfx ? new PGFx.Particles(quality) : null;
  const dir = withVfx ? new PGFx.Director(P) : null;
  const st = (a, b) => PGSim.step(m, D, [Object.assign(N(), a || {}), Object.assign(N(), b || {})]);
  let g = 0; while (m.phase !== "fight" && g++ < 900) { st(); m.events.length = 0; }

  const f = m.fighters[0], o = m.fighters[1];
  f.x = 360; o.x = 360 + dist;
  f.meter = 200;
  o.hp = 900; o.maxHp = 900;
  if (max || mv.hidden) { f.maxMode = true; f.maxT = 600; }
  if (mv.hidden && mv.lowHpPct) f.hp = Math.max(1, Math.floor(f.maxHp * mv.lowHpPct) - 2);
  if (transformed) f.transformed = true;
  const bInp = block ? { block: true, x: 1 } : null;
  for (let i = 0; i < 4; i++) { st(null, bInp); m.events.length = 0; if (dir) { dir.observe(m, 1, D); P.update(1); } }
  if (P) P.clear();
  if (dir) dir.resetVfxStats();

  let q = seqChain ? inputSeqFor(dAtt, seqChain[0]) : inputSeqFor(dAtt, moveName);
  let chainIdx = 0, started = false, ended = false, endT = -1;
  const targetMove = seqChain ? seqChain[seqChain.length - 1] : moveName;
  const hitFrames = [];
  let maxLive = 0;

  for (let t = 0; t < 400; t++) {
    let inp = null;
    if (q.length) inp = q.shift();
    else if (seqChain && chainIdx < seqChain.length - 1 && f.move === seqChain[chainIdx] && f.contact) {
      chainIdx++;
      q = [{ specialPress: true }];
      inp = q.shift();
    }

    st(inp, bInp);
    m.events.length = 0;
    if (!started && f.move === (seqChain ? seqChain[0] : targetMove)) started = true;
    if (started && !ended && f.move !== targetMove && (!seqChain || chainIdx === seqChain.length - 1) && f.state !== "SPECIAL" && f.state !== "SUPER") {
      ended = true; endT = t;
    }

    if (dir) {
      const beforeLive = P.live.length;
      const beforeReinf = dir.stats.reinforcedHits;
      const beforeBlk = dir.stats.blocksReinforced;
      const ev = dir.observe(m, 1, D);
      const spawned = P.live.slice(beforeLive);
      if (P.live.length > maxLive) maxLive = P.live.length;
      if (dir.stats.reinforcedHits > beforeReinf || dir.stats.blocksReinforced > beforeBlk) {
        const texCounts = {};
        for (const sp of spawned) texCounts[sp.tex] = (texCounts[sp.tex] || 0) + 1;
        hitFrames.push({
          frame: m.frame,
          profile: structuredClone(dir.stats.lastProfile),
          spawnedCount: spawned.length,
          texCounts,
          punch: ev.punch,
          edgeCol: ev.edgeCol,
          edgeAmp: ev.edgeAmp,
          impact: ev.impact
        });
      }
      P.update(1);
    }

    if (started && ended && !m.projectiles.length && o.hitstun === 0 && o.blockstun === 0 && t > endT + 14) break;
  }

  // Verificar reciclaje completo del pool tras 140 cuadros sin nuevos eventos
  let liveAfterDrain = 0, poolAfterDrain = 0;
  if (P) {
    for (let k = 0; k < 140; k++) P.update(1);
    liveAfterDrain = P.live.length;
    poolAfterDrain = P.pool.length;
  }

  const digest = crypto.createHash("sha1").update(JSON.stringify({
    hp: [f.hp, o.hp], x: [Math.round(f.x), Math.round(o.x)],
    meter: [f.meter, o.meter], state: [f.state, o.state], frame: m.frame
  })).digest("hex").slice(0, 12);

  return { started, hitFrames, stats: dir ? dir.getVfxStats() : null, maxLive, cap: P ? P.cap : 0, liveAfterDrain, poolAfterDrain, digest };
}

console.log("=== 1) TEXTURAS PROCEDURALES (<= 16 UNIDADES WEBGL) ===");
{
  const tex = PGFx.textures();
  const keys = Object.keys(tex);
  ok(keys.includes("bolt") && keys.includes("burst") && keys.length <= 16,
    `texturas procedurales creadas (${keys.length} <= 16 límite WebGL): incluye bolt y burst`);
}

console.log("\n=== 2) ESCALADO CINEMÁTICO: RÁFAGA ESPECIAL, SÚPER, OCULTO MAX Y REKKA ×3 (TOBI) ===");
{
  const sp = simVfx("tobi", "uppercut");
  const mid = sp.hitFrames.filter(h => !h.profile.isFinal);
  const fin = sp.hitFrames.filter(h => h.profile.isFinal);
  const finMore = fin.length >= 1 && mid.length >= 2 && fin[fin.length - 1].spawnedCount > mid[0].spawnedCount;
  const hasBurst = sp.hitFrames.every(h => (h.texCounts.burst || 0) >= 1 && (h.texCounts.ring || 0) >= 1);
  ok(sp.started && mid.length >= 2 && fin.length >= 1 && finMore && hasBurst,
    `tobi.uppercut (angelic): mid=${mid.length} (${mid[0].spawnedCount} part.) -> remate=${fin[fin.length - 1].spawnedCount} part., burst+ring en todos, punch=${mid[0].punch.toFixed(3)}->${fin[fin.length - 1].punch.toFixed(3)}`);

  const sup = simVfx("tobi", "super");
  const supFin = sup.hitFrames.find(h => h.profile.tier === "super_finisher");
  ok(sup.stats.reinforcedHits >= 5 && sup.stats.superFinishers >= 1 && supFin && supFin.impact >= 1 && supFin.edgeAmp >= 0.45 && (supFin.texCounts.smoke || 0) >= 1,
    `tobi.super: reinforced=${sup.stats.reinforcedHits}, superFinisher=${sup.stats.superFinishers}, finPart=${supFin.spawnedCount}, smoke=${supFin.texCounts.smoke || 0}, impactFrame=${supFin.impact}`);

  const hid = simVfx("tobi", "dm_oculto", { max: true });
  const hidFin = hid.hitFrames.find(h => h.profile.tier === "super_finisher");
  ok(hid.stats.reinforcedHits >= 7 && hidFin && (hidFin.texCounts.feather || 0) >= 1 && hidFin.impact >= 2,
    `tobi.dm_oculto (MAX): reinforced=${hid.stats.reinforcedHits}, finPart=${hidFin.spawnedCount}, plumas=${hidFin.texCounts.feather || 0}, impactFrame=${hidFin.impact}`);

  const rek = simVfx("tobi", "seq_3", { seqChain: ["seq_1", "seq_2", "seq_3"] });
  const stages = [...new Set(rek.hitFrames.map(h => h.profile.seqStage))].sort();
  const s3Fin = rek.hitFrames.some(h => h.profile.seqStage === 3 && h.profile.tier === "reinforced_finisher");
  ok(stages.includes(1) && stages.includes(2) && stages.includes(3) && s3Fin,
    `tobi Rekka 3 etapas: etapas=${stages.join(",")}, impactos=${rek.hitFrames.length}, remateEtapa3=${s3Fin}`);
}

console.log("\n=== 3) FIRMAS VISUALES PERSONALIZADAS POR ESTILO DE PERSONAJE ===");
{
  const pickMove = (cid) => {
    const d = def(cid);
    const e = Object.entries(d.moves).find(([, mv]) => mv.special && !mv.super && !mv.hidden && mv.frames && !mv.transformsInto && mv.type !== "command_grab" && !(mv.spawns && Array.isArray(mv.hitFrames) && mv.hitFrames.length === 0));
    return e ? e[0] : Object.keys(d.moves).find(k => d.moves[k].super && !d.moves[k].hidden && d.moves[k].frames);
  };
  const styleChecks = [
    { cid: "mateo", expectStyle: "blade", expectTex: "slash" },
    { cid: "regente", expectStyle: "electric", expectTex: "bolt" },
    { cid: "calavera", expectStyle: "mist", expectTex: "smoke" },
    { cid: "cadena", expectStyle: "chain_arc", expectTex: "shard" },
    { cid: "wasirris", expectStyle: "glitch", expectTex: "bolt", move: "sentencia_firme" },
    { cid: "morado", expectStyle: "violet_orbit", expectTex: "star", move: "uppercut" },
    { cid: "el_aedillo", expectStyle: "clock_ring", expectTex: "spark", move: "ascendente_fuego" },
    { cid: "personaje_08", expectStyle: "slash", expectTex: "slash", move: "uppercut" }
  ];
  for (const sc of styleChecks) {
    const mvName = sc.move || pickMove(sc.cid);
    const r = simVfx(sc.cid, mvName);
    const matchedStyle = r.hitFrames.length >= 2 && r.hitFrames.every(h => h.profile.style === sc.expectStyle);
    const hasTex = r.hitFrames.some(h => (h.texCounts[sc.expectTex] || 0) >= 1);
    const palStr = r.hitFrames[0] ? r.hitFrames[0].profile.palette.map(c => "0x" + c.toString(16)).join(",") : "none";
    ok(matchedStyle && hasTex,
      `${sc.cid}.${mvName}: style=${sc.expectStyle}, hits=${r.hitFrames.length}, tex '${sc.expectTex}' presente, paleta=[${palStr}]`);
  }

  // Modo Vestía (transformado)
  const rv = simVfx("tobi", "uppercut", { transformed: true });
  const vestOk = rv.hitFrames.length >= 2 && rv.hitFrames.every(h => h.profile.style === "vestia_claw" && h.profile.palette[1] === 0xb44dff) && rv.hitFrames.some(h => (h.texCounts.slash || 0) >= 2);
  ok(vestOk, `Modo Vestía: style=vestia_claw, paleta violeta/magenta, zarpazos múltiples presentes`);

  // Proyectil multigolpe
  const rp = simVfx("personaje_08", "fireball", { dist: 140 });
  const projOk = rp.hitFrames.length >= 2 && rp.hitFrames.every(h => h.profile.isEnergy) && rp.hitFrames.some(h => h.profile.isFinal);
  ok(projOk, `proyectil multigolpe (personaje_08.fireball): hits=${rp.hitFrames.length}, isEnergy=true, remate=true`);
}

console.log("\n=== 4) BLOQUEO REFORZADO, CALIDAD SIMPLE, POOL Y COBERTURA 41 PERSONAJES ===");
{
  const rb = simVfx("tobi", "super", { block: true });
  ok(rb.stats.blocksReinforced >= 4 && rb.hitFrames.some(h => h.profile.isFinal),
    `tobi.super bloqueado: blocksReinforced=${rb.stats.blocksReinforced}, remateEnGuardia=true`);

  const simSimple = simVfx("tobi", "dm_oculto", { max: true, quality: "simple" });
  ok(simSimple.maxLive <= simSimple.cap && simSimple.liveAfterDrain === 0 && simSimple.poolAfterDrain > 0,
    `calidad simple y reciclaje del pool: maxLive=${simSimple.maxLive}/${simSimple.cap}, tras drenar live=${simSimple.liveAfterDrain}, pool=${simSimple.poolAfterDrain}`);

  // Cobertura total 41 personajes jugables
  const stylesSeen = new Set();
  let covered = 0;
  for (const ch of roster.characters) {
    if (ch.status !== "playable") continue;
    const d = def(ch.id);
    const spName = Object.keys(d.moves).find(k => (d.moves[k].special || d.moves[k].super) && !d.moves[k].transformsInto);
    const fakeMatch = { frame: 20, cfg, fighters: [{ side: 0, move: spName, transformed: false, maxMode: false, comboCount: 2 }, { side: 1, state: "HITSTUN" }], projectiles: [], fx: [] };
    const prof = PGFx.resolveImpactProfile({ t: "hit", kind: "heavy", side: 0, x: 480, y: 360, combo: 2 }, fakeMatch, [d, d]);
    if (prof.reinforced && prof.palette.length === 3 && prof.palette.every(v => Number.isInteger(v) && v >= 0 && v <= 0xffffff)) {
      covered++;
      stylesSeen.add(prof.style);
    }
  }
  ok(covered === 41 && stylesSeen.size >= 10,
    `cobertura personalizada en 41/41 personajes jugables (${stylesSeen.size} estilos únicos activos: ${[...stylesSeen].sort().join(", ")})`);
}

console.log("\n=== 5) COMPATIBILIDAD RETROACTIVA Y DETERMINISMO ESTRICTO DE PGSIM ===");
{
  // observe() sin pasar defs (llamada heredada) no debe fallar
  let legacyErr = null;
  try {
    const P = new PGFx.Particles("full"), D = new PGFx.Director(P);
    const m = PGSim.createMatch(5, cfg);
    m.fx.push({ t: "hit", kind: "heavy", x: 480, y: 340, facing: 1, combo: 1, side: 0, heavy: true, life: 10 });
    D.observe(m, 1);
    P.update(1);
  } catch (e) { legacyErr = e; }
  ok(!legacyErr, `Director.observe(match, dt) sin defs mantiene compatibilidad retroactiva sin errores`);

  const a0 = simVfx("tobi", "super", { seed: 61, withVfx: false });
  const a1 = simVfx("tobi", "super", { seed: 61, withVfx: true });
  const b0 = simVfx("tobi", "dm_oculto", { seed: 83, max: true, withVfx: false });
  const b1 = simVfx("tobi", "dm_oculto", { seed: 83, max: true, withVfx: true });
  ok(a0.digest === a1.digest && b0.digest === b1.digest,
    `determinismo PGSim intacto (0 mutación): super=${a0.digest}==${a1.digest}, oculto=${b0.digest}==${b1.digest}`);
}

console.log("\n" + (fails ? `FALLÓ (${fails} fallos)` : "TODO OK — partículas explosivas y de impacto cinemáticas validadas"));
process.exit(fails ? 1 : 0);
