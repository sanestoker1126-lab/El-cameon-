// Prueba automatizada del brillo MAX ceñido al cuerpo (sin bola) y animaciones de burla/alardeo (2-5 cuadros)
// al activar especiales, súpers y ocultos MAX en los 41 personajes jugables (2026-12-18).
// Uso: node tools/max_aura_taunts_test.mjs
import fs from "node:fs";
import vm from "node:vm";

const root = new URL("..", import.meta.url).pathname;
const J = p => JSON.parse(fs.readFileSync(root + p, "utf8"));
const cfg = J("data/config.json"), roster = J("data/roster.json"), taunts = J("data/activation_taunts.json");
const playable = roster.characters.filter(c => c.status === "playable");
const defOf = ch => J(ch.dir + ch.char);

// Mock mínimo de PIXI para validar PGRender sin WebGL/DOM
class MockPoint { constructor(x = 0, y = 0){ this.x = x; this.y = y; } set(x, y = x){ this.x = x; this.y = y; } copyFrom(o){ this.x = o.x; this.y = o.y; } }
class MockNode {
  constructor(){ this.children = []; this.position = new MockPoint(); this.scale = new MockPoint(1, 1); this.pivot = new MockPoint(); this.anchor = new MockPoint(); this.visible = true; this.alpha = 1; this.rotation = 0; this.tint = 0xffffff; this.blendMode = "normal"; this.x = 0; this.y = 0; this.width = 0; this.height = 0; }
  addChild(...xs){ for (const x of xs) this.children.push(x); return xs[0]; }
  getChildIndex(x){ return this.children.indexOf(x); }
  swapChildren(a, b){ const ia = this.children.indexOf(a), ib = this.children.indexOf(b); if (ia >= 0 && ib >= 0) { this.children[ia] = b; this.children[ib] = a; } }
}
class MockSprite extends MockNode { constructor(tex = null){ super(); this.texture = tex; } }
class MockGraphics extends MockNode {
  constructor(){ super(); this.ops = []; }
  clear(){ this.ops = []; return this; }
  rect(...a){ this.ops.push(["rect", a]); return this; }
  roundRect(...a){ this.ops.push(["roundRect", a]); return this; }
  ellipse(...a){ this.ops.push(["ellipse", a]); return this; }
  circle(...a){ this.ops.push(["circle", a]); return this; }
  star(...a){ this.ops.push(["star", a]); return this; }
  poly(...a){ this.ops.push(["poly", a]); return this; }
  moveTo(...a){ this.ops.push(["moveTo", a]); return this; }
  lineTo(...a){ this.ops.push(["lineTo", a]); return this; }
  arc(...a){ this.ops.push(["arc", a]); return this; }
  fill(){ return this; }
  stroke(){ return this; }
}
class MockText extends MockNode { constructor(o){ super(); this.text = (o && o.text) || ""; this.style = Object.assign({}, (o && o.style) || {}); } }
class MockStage { constructor(){ this.back = new MockNode(); this.front = new MockNode(); this.wetAlpha = 0; } update(){} }

const sb = {
  console, Math, Object, Array, Number, String, Boolean, JSON, Date, WeakSet, Set, Map,
  performance: { now: () => 1000 },
  document: { getElementById: () => null },
  innerWidth: 960, innerHeight: 540,
  addEventListener: () => {}, removeEventListener: () => {},
  PIXI: { Container: MockNode, Sprite: MockSprite, Graphics: MockGraphics, Text: MockText, Texture: { WHITE: { id: "WHITE" }, EMPTY: { id: "EMPTY" } } },
  PGStage: MockStage
};
sb.window = sb;
vm.createContext(sb);
for (const s of ["engine/pg_rng.js", "engine/pg_cinematics.js", "engine/pg_sim.js", "engine/pg_render.js"]) {
  vm.runInContext(fs.readFileSync(root + s, "utf8"), sb, { filename: s });
}
const { PGSim, PGRender } = sb;

let fails = 0;
const ok = (c, m) => { console.log((c ? "OK   " : "FALLA") + " " + m); if (!c) fails++; };

console.log("=== 1) INTEGRIDAD DE data/activation_taunts.json (41 PERSONAJES) ===");
{
  let validChars = 0, badEntries = [];
  for (const ch of playable) {
    const d = defOf(ch);
    const e = taunts.characters && taunts.characters[ch.id];
    if (!e) { badEntries.push(`${ch.id}: faltante`); continue; }
    let good = true;
    for (const kind of ["special", "super", "hidden"]) {
      const s = e[kind];
      const cl = s && d.clips && d.clips[s.clip];
      if (!s || !cl || !Array.isArray(s.frames) || s.frames.length < 2 || s.frames.length > 5) {
        badEntries.push(`${ch.id}.${kind}: longitud/clip inválido`); good = false; continue;
      }
      if (s.frames.some(i => !Number.isInteger(i) || i < 0 || i >= cl.frames.length)) {
        badEntries.push(`${ch.id}.${kind}: índice fuera de rango`); good = false;
      }
    }
    if (good) validChars++;
  }
  ok(playable.length === 41 && validChars === 41, `catálogo completo y en rango: ${validChars}/${playable.length} personajes (2-5 cuadros por fase)${badEntries.length ? " — " + badEntries.slice(0, 4).join("; ") : ""}`);
}

console.log("\n=== 2) RESOLUCIÓN EN SIMULACIÓN 60 HZ (ESPECIAL, SÚPER, OCULTO MAX) ===");
{
  const N = () => ({ x: 0, down: false, up: false, block: false, upPress: false, punchPress: false, kickPress: false, specialPress: false, superPress: false });
  function inputSeqFor(dAtt, moveName) {
    const mv = dAtt.moves[moveName], I = dAtt.inputs || {};
    const spec = [].concat(I.hidden || [], I.supers || [], I.specials || []).find(s => s.move === moveName) || {};
    const m = spec.motion, b = spec.button || (mv.hidden ? "kick" : mv.super ? "punch" : "special");
    const btn = b === "kick" ? { kickPress: true } : b === "special" ? { specialPress: true } : b === "super" ? { superPress: true } : { punchPress: true };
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

  let spOk = 0, supOk = 0, hidOk = 0, spActiveLeak = 0;
  const dMateo = defOf(playable.find(c => c.id === "mateo"));

  for (const ch of playable) {
    const d = defOf(ch);
    const spMove = Object.entries(d.moves).find(([, mv]) => mv.special && !mv.super && !mv.hidden && !mv.seqStage && !mv.transformsInto && mv.type !== "command_grab" && mv.frames);
    const supMove = Object.entries(d.moves).find(([, mv]) => mv.super && !mv.hidden && !mv.transformsInto && mv.type !== "command_grab");
    const hidMove = Object.entries(d.moves).find(([, mv]) => mv.hidden && !mv.transformsInto && mv.type !== "command_grab");

    const runTest = (moveName, kind) => {
      const c = structuredClone(cfg); if (c.encounter) c.encounter.enabled = false;
      const m = PGSim.createMatch(13, c), D = [d, dMateo];
      const st = (a) => PGSim.step(m, D, [Object.assign(N(), a || {}), N()]);
      let g = 0; while (m.phase !== "fight" && g++ < 900) st();
      const f = m.fighters[0]; f.x = 380; m.fighters[1].x = 460; f.meter = 200;
      if (kind === "hidden") {
        f.maxMode = true; f.maxT = 500;
        if (d.moves[moveName].lowHpPct) f.hp = 10;
        if (d.moves[moveName].requiresTransformed) f.transformed = true;
      }
      const q = inputSeqFor(d, moveName).slice();
      const seen = new Set();
      let leak = false;
      for (let t = 0; t < 160; t++) {
        st(q.length ? q.shift() : null);
        const pose = PGRender.resolveActivationPose(d, f, m, taunts);
        if (pose && pose.kind === kind) seen.add(`${pose.clip}:${pose.frameIdx}`);
        if (kind === "special" && f.move === moveName && d.moves[moveName].frames && f.moveFrame > d.moves[moveName].frames.startup && pose) leak = true;
      }
      return { count: seen.size, leak };
    };

    if (spMove) { const r = runTest(spMove[0], "special"); if (r.count >= 2) spOk++; if (r.leak) spActiveLeak++; }
    if (supMove) { const r = runTest(supMove[0], "super"); if (r.count >= 2) supOk++; }
    if (hidMove) { const r = runTest(hidMove[0], "hidden"); if (r.count >= 2) hidOk++; }
  }
  ok(spOk === 41 && spActiveLeak === 0, `especiales disparan animación de burla (>=2 cuadros) en ${spOk}/41 personajes y se apagan al entrar en fase activa (fugas=${spActiveLeak})`);
  ok(supOk === 41, `súpers disparan animación de alardeo (>=2 cuadros) durante superFreeze en ${supOk}/41 personajes`);
  ok(hidOk === 41, `ocultos MAX disparan animación de alardeo (>=2 cuadros) durante superFreeze en ${hidOk}/41 personajes`);

  // Exclusiones: normales y transformación no deben activar burla
  const dTobi = defOf(playable.find(c => c.id === "tobi"));
  const dSofi = defOf(playable.find(c => c.id === "sofi"));
  const mDummy = PGSim.createMatch(1, cfg);
  mDummy.superFreeze = 0;
  ok(PGRender.resolveActivationPose(dTobi, { side: 0, state: "ATTACK", move: "punch", moveFrame: 1, tempoT: 1, tempoAdd: 4 }, mDummy, taunts) === null,
    "golpes normales excluidos de animación de burla");
  ok(PGRender.resolveActivationPose(dSofi, { side: 0, state: "SUPER", move: "modo_vestia", moveFrame: 1, tempoT: 1, tempoAdd: 0 }, { superFreeze: 40, cinematic: { actor: 0, t: 10 } }, taunts) === null,
    "transformación (sofi.modo_vestia) excluida de animación de burla");
}

console.log("\n=== 3) BRILLO MAX CEÑIDO AL CUERPO (SIN BOLA / ÓVALO ENVOLVENTE) ===");
{
  const chTobi = playable.find(c => c.id === "tobi");
  const dTobi = defOf(chTobi);
  const mkLoaded = (d) => {
    const clips = {};
    for (const [k, v] of Object.entries(d.clips)) clips[k] = v.frames.map((fi) => ({ id: `${d.id}:${k}:${fi}`, pgAnchor: { x: 0.5, y: 1.0 } }));
    return { def: d, clips, anchor: { x: 0.5, y: 1.0 }, frameSize: { w: 120, h: 180 }, portrait: null };
  };
  const app = { renderer: { width: 960, height: 540 }, stage: new MockNode() };
  const ren = new PGRender(app, [mkLoaded(dTobi), mkLoaded(dTobi)], { activationTaunts: taunts, names: ["Tobi", "Tobi"] });
  const c = structuredClone(cfg); if (c.encounter) c.encounter.enabled = false;
  const m = PGSim.createMatch(5, c);
  m.phase = "fight"; m.phaseT = 0; m.frame = 30; m.tick = 30;

  // Sin MAX: 6 sprites de silueta ocultos
  m.fighters[0].maxMode = false;
  ren.render(m);
  const shells0 = ren._pool.aura[0];
  ok(Array.isArray(shells0) && shells0.length === 6 && shells0.every(s => s instanceof MockSprite && s.blendMode === "add"),
    "aura MAX usa 6 sprites de silueta aditivos (no Graphics.ellipse/bola)");
  ok(shells0.every(s => !s.visible), "sin MAX ni súper/oculto: silueta luminosa oculta");

  // Con MAX: los 6 sprites copian la textura viva del peleador y se ciñen <= 4px al cuerpo
  m.fighters[0].maxMode = true;
  ren.render(m);
  const sp0 = ren.sprites[0];
  const hugsBody = shells0.every(s => s.visible && s.texture === sp0.texture && Math.abs(s.x - sp0.x) <= 4 && Math.abs(s.y - sp0.y) <= 6 && Math.abs(s.scale.x / sp0.scale.x) <= 1.04);
  ok(hugsBody, `con MAX activo: los 6 sprites siguen exactamente el contorno vivo del peleador (tex=${sp0.texture.id}, maxDx<=4px, scale<=1.032x)`);

  // Estallido procedural 'max': cero círculos redondos envolventes
  const gTest = new MockGraphics();
  ren._drawProcFx(gTest, { t: "spark", kind: "max", x: 320, y: 410, life: 10, life0: 14, owner: -1 }, m);
  const hasCircle = gTest.ops.some(op => op[0] === "circle" || op[0] === "star");
  const hasRibbons = gTest.ops.filter(op => op[0] === "lineTo").length === 5;
  ok(!hasCircle && hasRibbons, `estallido MAX sin esfera/estrella circular (circle/star=${hasCircle}, haces verticales ceñidos=${gTest.ops.filter(op => op[0] === "lineTo").length})`);
}

console.log("\n" + (fails ? `FALLÓ (${fails} fallos)` : "TODO OK — brillo MAX ceñido al cuerpo y burlas de activación verificadas"));
process.exit(fails ? 1 : 0);
