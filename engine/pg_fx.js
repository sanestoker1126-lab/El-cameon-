/* PGFx — SISTEMA AVANZADO DE PARTÍCULAS · CÁMARA DINÁMICA · EFECTOS ESPECIALES (Edición Consolidada).
   100% SOLO PRESENTACIÓN: lee el MatchState y nunca lo modifica. La simulación determinista a 60 Hz, la IA,
   el Reto Bluetooth y las auditorías permanecen intactos. Respeta Opciones › Pantalla: "Efectos de golpe"
   (full / simple) y "Sacudida y destellos" (fxK: 1 normal · 0.45 suave · 0 apagado).

   - Particles: pool de sprites con reciclaje (cero basura por cuadro), 4 capas (fondo/frente × normal/aditivo),
     texturas procedurales generadas una sola vez (glow, spark, ring, slash, smoke, star, shard, feather), física
     con gravedad, arrastre, rebote en el suelo, estiramiento por velocidad, cámara lenta durante el hitstop y
     partículas ambientales del penal.
   - Director: observa el estado (FX nuevos, transiciones de estado, proyectiles, contragolpes, roturas de guardia,
     secuencias Rekka ×2/×3, Arcanos Ocultos y K.O.) y dispara los emisores + impulsos de cámara y pantalla.
   - Camera: resorte críticamente amortiguado sobre la cámara de la simulación, seguimiento vertical para launchers
     y combos aéreos, punch-zoom y tirón de foco en impactos, rebote vertical en caídas al piso, plano holandés y
     acercamiento dramático en K.O. con sobre-escaneo para nunca mostrar bordes vacíos, y sacudida orgánica suave.
   - Screen: viñeta cinematográfica Jalisco Noir, pulso rojo con vida crítica (<25%), franjas de cine dinámicas en
     súpers/ocultos/agarres, líneas de velocidad radiales en congelamientos y K.O., destello de borde en contragolpes
     y remates, halo celestial en Arcanos Ocultos e "impact frames" (negativo de 2-3 cuadros) en súpers y K.O. */
(function (global) {
  "use strict";
  const TAU = Math.PI * 2;
  const rnd = Math.random;   // presentación pura: jamás entra en la simulación
  const R = (a, b) => a + (b - a) * rnd();
  function mix(a, b, k){ k = k < 0 ? 0 : (k > 1 ? 1 : k);
    const ar=(a>>16)&255, ag=(a>>8)&255, ab=a&255, br=(b>>16)&255, bg=(b>>8)&255, bb=b&255;
    return ((ar+(br-ar)*k)<<16) | ((ag+(bg-ag)*k)<<8) | (ab+(bb-ab)*k); }

  // ------------------------------------------------------------------ texturas procedurales (una vez, compartidas)
  let TEX = null;
  function cv(w, h){ const c = document.createElement("canvas"); c.width = w; c.height = h; return [c, c.getContext("2d")]; }
  function textures(){
    if (TEX) return TEX; TEX = {};
    // glow radial suave
    { const [c, g] = cv(64, 64), r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
      r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.22, "rgba(255,255,255,.82)");
      r.addColorStop(0.55, "rgba(255,255,255,.22)"); r.addColorStop(1, "rgba(255,255,255,0)");
      g.fillStyle = r; g.fillRect(0, 0, 64, 64); TEX.glow = PIXI.Texture.from(c); }
    // chispa direccional alargada
    { const [c, g] = cv(64, 12), lg = g.createLinearGradient(0, 0, 64, 0);
      lg.addColorStop(0, "rgba(255,255,255,0)"); lg.addColorStop(0.6, "rgba(255,255,255,.85)"); lg.addColorStop(1, "rgba(255,255,255,1)");
      g.fillStyle = lg; g.beginPath(); g.moveTo(0, 6); g.quadraticCurveTo(46, 0.5, 64, 6); g.quadraticCurveTo(46, 11.5, 0, 6); g.fill();
      TEX.spark = PIXI.Texture.from(c); }
    // anillo de onda expansiva
    { const [c, g] = cv(128, 128);
      g.strokeStyle = "rgba(255,255,255,.35)"; g.lineWidth = 12; g.beginPath(); g.arc(64, 64, 52, 0, TAU); g.stroke();
      g.strokeStyle = "rgba(255,255,255,1)"; g.lineWidth = 4; g.beginPath(); g.arc(64, 64, 52, 0, TAU); g.stroke();
      TEX.ring = PIXI.Texture.from(c); }
    // media luna de tajo / golpe fuerte (arco energético)
    { const [c, g] = cv(128, 128);
      g.save(); g.translate(64, 64);
      const rg = g.createRadialGradient(0, 0, 26, 0, 0, 60);
      rg.addColorStop(0, "rgba(255,255,255,0)"); rg.addColorStop(0.58, "rgba(255,255,255,.92)"); rg.addColorStop(0.84, "rgba(255,255,255,.45)"); rg.addColorStop(1, "rgba(255,255,255,0)");
      g.fillStyle = rg;
      g.beginPath(); g.arc(0, 0, 58, -Math.PI * 0.44, Math.PI * 0.44);
      g.arc(-16, 0, 48, Math.PI * 0.36, -Math.PI * 0.36, true); g.closePath(); g.fill();
      g.restore(); TEX.slash = PIXI.Texture.from(c); }
    // humo / polvo suave
    { const [c, g] = cv(64, 64);
      for (let i = 0; i < 7; i++){ const x = 32 + Math.cos(i * 0.9) * 9, y = 32 + Math.sin(i * 1.7) * 8, rr = 14 + (i % 3) * 4;
        const r = g.createRadialGradient(x, y, 0, x, y, rr); r.addColorStop(0, "rgba(255,255,255,.36)"); r.addColorStop(1, "rgba(255,255,255,0)");
        g.fillStyle = r; g.fillRect(0, 0, 64, 64); }
      TEX.smoke = PIXI.Texture.from(c); }
    // estrella de impacto / destello celestial
    { const [c, g] = cv(64, 64), r = g.createRadialGradient(32, 32, 0, 32, 32, 30);
      r.addColorStop(0, "rgba(255,255,255,.55)"); r.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = r; g.fillRect(0, 0, 64, 64);
      g.fillStyle = "#fff"; g.beginPath();
      for (let i = 0; i < 8; i++){ const a = i * Math.PI / 4 - Math.PI / 2, rr = i % 2 ? 5 : 30; g.lineTo(32 + Math.cos(a) * rr, 32 + Math.sin(a) * rr); }
      g.closePath(); g.fill(); TEX.star = PIXI.Texture.from(c); }
    // escombro / cristal de guardia rota
    { const [c, g] = cv(16, 16); g.fillStyle = "#fff"; g.beginPath(); g.moveTo(8, 0); g.lineTo(16, 11); g.lineTo(3, 16); g.closePath(); g.fill();
      TEX.shard = PIXI.Texture.from(c); }
    // pluma de luz angelical
    { const [c, g] = cv(32, 64); const r = g.createLinearGradient(0, 0, 0, 64); r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(1, "rgba(255,255,255,.15)");
      g.fillStyle = r; g.beginPath(); g.moveTo(16, 2); g.bezierCurveTo(31, 18, 27, 48, 16, 62); g.bezierCurveTo(5, 48, 1, 18, 16, 2); g.fill();
      g.strokeStyle = "rgba(255,255,255,.9)"; g.lineWidth = 1.5; g.beginPath(); g.moveTo(16, 4); g.lineTo(16, 62); g.stroke();
      TEX.feather = PIXI.Texture.from(c); }
    // SANGRE (2026-12-15): gota con brillo y borde oscuro, y mancha irregular para el piso (se tiñen de rojo oscuro)
    { const [c, g] = cv(32, 32), r = g.createRadialGradient(13, 12, 1, 16, 16, 15);
      r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.18, "rgba(235,235,235,1)"); r.addColorStop(0.75, "rgba(190,190,190,1)"); r.addColorStop(1, "rgba(120,120,120,0)");
      g.fillStyle = r; g.beginPath(); g.arc(16, 16, 15, 0, TAU); g.fill(); TEX.drop = PIXI.Texture.from(c); }
    { const [c, g] = cv(64, 64); let sd = 7; const q = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
      g.fillStyle = "rgba(200,200,200,.95)"; g.beginPath(); g.ellipse(32, 32, 17, 15, 0, 0, TAU); g.fill();
      for (let i = 0; i < 11; i++){ const a = q() * TAU, d = 12 + q() * 15, rr = 2 + q() * 6; g.beginPath(); g.arc(32 + Math.cos(a) * d, 32 + Math.sin(a) * d, rr, 0, TAU); g.fill(); }
      g.fillStyle = "rgba(255,255,255,1)"; g.beginPath(); g.ellipse(30, 30, 10, 8, 0, 0, TAU); g.fill();
      TEX.splat = PIXI.Texture.from(c); }
    // pantalla: viñeta cinematográfica
    { const [c, g] = cv(512, 512), r = g.createRadialGradient(256, 256, 120, 256, 256, 362);
      r.addColorStop(0, "rgba(0,0,0,0)"); r.addColorStop(0.55, "rgba(0,0,0,.35)"); r.addColorStop(1, "rgba(0,0,0,1)");
      g.fillStyle = r; g.fillRect(0, 0, 512, 512); TEX.vignette = PIXI.Texture.from(c); }
    // pantalla: marco de destello de borde (aditivo para contragolpes / remates / rotura de guardia)
    { const [c, g] = cv(512, 512), r = g.createRadialGradient(256, 256, 145, 256, 256, 355);
      r.addColorStop(0, "rgba(255,255,255,0)"); r.addColorStop(0.68, "rgba(255,255,255,.08)"); r.addColorStop(1, "rgba(255,255,255,1)");
      g.fillStyle = r; g.fillRect(0, 0, 512, 512); TEX.edgeGlow = PIXI.Texture.from(c); }
    // pantalla: líneas de velocidad radiales
    { const [c, g] = cv(512, 512);
      for (let i = 0; i < 150; i++){ const a = (i / 150) * TAU + (i % 7) * 0.013, w = 0.004 + (i % 5) * 0.0035, r0 = 115 + (i * 37 % 92);
        g.fillStyle = "rgba(255,255,255," + (0.26 + (i % 4) * 0.18) + ")"; g.beginPath();
        g.moveTo(256 + Math.cos(a) * r0, 256 + Math.sin(a) * r0);
        g.lineTo(256 + Math.cos(a - w) * 380, 256 + Math.sin(a - w) * 380);
        g.lineTo(256 + Math.cos(a + w) * 380, 256 + Math.sin(a + w) * 380); g.closePath(); g.fill(); }
      TEX.speed = PIXI.Texture.from(c); }
    // rayo / destello eléctrico quebrado (estilos electric, zigzag, glitch)
    { const [c, g] = cv(64, 24);
      g.strokeStyle = "rgba(255,255,255,.35)"; g.lineWidth = 7; g.lineCap = "round"; g.lineJoin = "miter";
      g.beginPath(); g.moveTo(2, 12); g.lineTo(18, 5); g.lineTo(28, 17); g.lineTo(45, 7); g.lineTo(62, 12); g.stroke();
      g.strokeStyle = "rgba(255,255,255,1)"; g.lineWidth = 2.4;
      g.beginPath(); g.moveTo(2, 12); g.lineTo(18, 5); g.lineTo(28, 17); g.lineTo(45, 7); g.lineTo(62, 12); g.stroke();
      TEX.bolt = PIXI.Texture.from(c); }
    // núcleo explosivo cinemático con picos radiales (impactos reforzados, remates y súpers)
    { const [c, g] = cv(128, 128), r = g.createRadialGradient(64, 64, 2, 64, 64, 60);
      r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.24, "rgba(255,255,255,.92)");
      r.addColorStop(0.55, "rgba(255,255,255,.34)"); r.addColorStop(1, "rgba(255,255,255,0)");
      g.fillStyle = r; g.fillRect(0, 0, 128, 128);
      g.fillStyle = "rgba(255,255,255,.92)"; g.beginPath();
      for (let i = 0; i < 24; i++){ const a = (i / 24) * TAU, rr = (i % 2 === 0) ? (44 + (i % 4 === 0 ? 18 : 6)) : 18;
        const px = 64 + Math.cos(a) * rr, py = 64 + Math.sin(a) * rr;
        if (i === 0) g.moveTo(px, py); else g.lineTo(px, py); }
      g.closePath(); g.fill(); TEX.burst = PIXI.Texture.from(c); }
    return TEX;
  }

  // ------------------------------------------------------------------ PARTÍCULAS
  const TEXW = { glow: 64, spark: 12, ring: 104, slash: 116, smoke: 64, star: 64, shard: 16, feather: 64, drop: 32, splat: 64, bolt: 24, burst: 128 };
  class Particles {
    constructor(quality){
      textures();
      this.simple = quality === "simple";
      this.cap = this.simple ? 220 : 880; this.mul = this.simple ? 0.42 : 1;
      this.layers = { decal: new PIXI.Container(), back: new PIXI.Container(), backAdd: new PIXI.Container(), front: new PIXI.Container(), frontAdd: new PIXI.Container() };
      this.pool = []; this.live = []; this._ambAcc = 0;
      this.decals = []; this.decalPool = []; this.blood = { enabled: true, amount: 1, stainSec: 7, maxStains: 70 };
    }
    spawn(o){
      if (this.live.length >= this.cap) return null;
      let p = this.pool.pop();
      if (!p){ p = { sp: new PIXI.Sprite() }; }
      const L = this.layers[o.layer || "frontAdd"], sp = p.sp;
      if (sp.parent !== L) L.addChild(sp);
      sp.texture = TEX[o.tex || "glow"]; sp.blendMode = (o.layer === "back" || o.layer === "front" || o.layer === "decal") ? "normal" : "add";
      sp.visible = true; sp.rotation = 0;
      if (o.tex === "spark") sp.anchor.set(1, 0.5); else sp.anchor.set(0.5, 0.5);
      p.tex = o.tex || "glow"; p.x = o.x; p.y = o.y; p.vx = o.vx || 0; p.vy = o.vy || 0; p.ax = o.ax || 0; p.ay = o.ay || 0;
      p.drag = o.drag != null ? o.drag : 0.96; p.life = p.life0 = o.life || 20; p.s0 = o.s0 != null ? o.s0 : 10; p.s1 = o.s1 != null ? o.s1 : p.s0;
      p.a0 = o.a != null ? o.a : 1; p.c0 = o.c0 != null ? o.c0 : 0xffffff; p.c1 = o.c1 != null ? o.c1 : p.c0;
      p.rot = o.rot != null ? o.rot : rnd() * TAU; p.vr = o.vr || 0; p.stretch = o.stretch || 0; p.align = !!o.align;
      p.floor = o.floor != null ? o.floor : null; p.bounce = o.bounce || 0.3; p.fadeIn = o.fadeIn || 0; p.fadePow = o.fadePow || 1;
      p.sx = o.sx || 1; p.sy = o.sy || 1; p.home = o.home || null; p.splat = o.splat || 0;
      this.live.push(p); return p;
    }
    n(k){ return Math.max(1, Math.round(k * this.mul)); }
    update(dt){
      this.updateDecals(dt);
      const L = this.live;
      for (let i = L.length - 1; i >= 0; i--){
        const p = L[i]; p.life -= dt;
        if (p.life <= 0){ p.sp.visible = false; L[i] = L[L.length - 1]; L.pop(); this.pool.push(p); continue; }
        if (p.home){ const h = p.home; p.vx += (h.x - p.x) * h.k * dt; p.vy += (h.y - p.y) * h.k * dt; }
        p.vx += p.ax * dt; p.vy += p.ay * dt;
        const d = Math.pow(p.drag, dt); p.vx *= d; p.vy *= d;
        p.x += p.vx * dt; p.y += p.vy * dt;
        if (p.floor != null && p.y > p.floor){
          if (p.splat){ this.stain(p.x, p.floor, p.splat, p.vx); p.life = 0; p.sp.visible = false; L[i] = L[L.length - 1]; L.pop(); this.pool.push(p); continue; }
          p.y = p.floor; p.vy = -Math.abs(p.vy) * p.bounce; p.vx *= 0.6; }
        const t = 1 - p.life / p.life0, s = p.s0 + (p.s1 - p.s0) * t;
        let a = p.a0 * Math.pow(1 - t, p.fadePow); if (p.fadeIn && t < p.fadeIn) a *= t / p.fadeIn;
        const sp = p.sp; sp.x = p.x; sp.y = p.y; sp.alpha = a; sp.tint = p.c0 === p.c1 ? p.c0 : mix(p.c0, p.c1, t);
        const tw = TEXW[p.tex] || 64;
        if (p.align){ const v = Math.sqrt(p.vx * p.vx + p.vy * p.vy); sp.rotation = Math.atan2(p.vy, p.vx);
          sp.scale.set((s * 5.3 * (1 + v * p.stretch)) / 64, s / tw); }
        else { p.rot += p.vr * dt; sp.rotation = p.rot; sp.scale.set((s / tw) * p.sx, (s / tw) * p.sy); }
      }
    }
    // MANCHAS en el piso: se quedan unos segundos (blood.stainSec) y se desvanecen; las más viejas se reciclan primero
    stain(x, y, size, vx){
      const B = this.blood; let d;
      if (this.decals.length >= (this.simple ? 24 : B.maxStains)) d = this.decals.shift(); else d = this.decalPool.pop();
      if (!d){ d = { sp: new PIXI.Sprite(TEX.splat) }; d.sp.anchor.set(0.5, 0.5); }
      if (d.sp.parent !== this.layers.decal) this.layers.decal.addChild(d.sp);
      const w = size * R(0.75, 1.2) * (1 + Math.min(0.45, Math.abs(vx || 0) * 0.06));   // si cae rápido de lado, se alarga un poco
      d.sp.visible = true; d.sp.x = x; d.sp.y = y + R(-1, 2); d.sp.rotation = R(-0.12, 0.12);
      d.sp.scale.set(w / 64 * (vx < 0 ? -1 : 1), (w / 64) * R(0.34, 0.46)); d.sp.tint = rnd() < 0.5 ? 0x4a0207 : 0x5c040a;
      d.life = d.life0 = B.stainSec * 60 * R(0.85, 1.15); d.a0 = R(0.6, 0.78); d.sp.alpha = d.a0; this.decals.push(d);
    }
    updateDecals(dt){
      const D = this.decals;
      for (let i = D.length - 1; i >= 0; i--){ const d = D[i]; d.life -= dt;
        if (d.life <= 0){ d.sp.visible = false; D.splice(i, 1); this.decalPool.push(d); continue; }
        const t = d.life / d.life0; d.sp.alpha = d.a0 * Math.min(1, t * 4); }   // el último cuarto se seca y desaparece
    }
    // SANGRE de un impacto: gotas con gravedad que salen del lado contrario al que pega, rocío fino y manchas al caer.
    // power: 0.5 ligero · 1 fuerte · 1.4 lanzamiento/cabeza · 2 súper. Solo dibujo (no toca la simulación).
    bleed(x, y, dir, power, ground){
      const B = this.blood; if (!B.enabled || !(B.amount > 0)) return; const k = B.amount * power;
      const n = this.n(Math.round(1 + 13 * k)), RED = [0xb3121f, 0x8c0a15, 0x6a0710];
      for (let i = 0; i < n; i++){ const sv = rnd() < 0.55; const a = (dir > 0 ? 0 : Math.PI) + R(-0.75, 0.55) * (dir > 0 ? 1 : -1) - (dir > 0 ? 0.35 : -0.35), v = R(2.2, 6.5) * (0.75 + 0.35 * power);
        this.spawn({ tex: "drop", layer: "front", x: x + R(-5, 5), y: y + R(-6, 6), vx: Math.cos(a) * v, vy: Math.sin(a) * v - R(1, 3.2), ay: 0.34, drag: 0.992,
          life: sv ? 90 : R(34, 60), bounce: 0.04, s0: R(3.4, 6.4) * (0.85 + 0.25 * power), s1: R(2.4, 4.4), c0: RED[(rnd() * 3) | 0], c1: 0x4e050b, fadePow: 0.2,
          align: false, floor: ground, splat: sv ? R(7, 15) * (0.85 + 0.25 * power) : 0 }); }
      // hilos alargados (sangre en movimiento) y rocío fino
      for (let i = 0; i < Math.round(5 * k * this.mul); i++){ const a = (dir > 0 ? -0.3 : Math.PI + 0.3) + R(-0.5, 0.5), v = R(5, 10) * (0.8 + 0.3 * power);
        this.spawn({ tex: "spark", layer: "front", x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, ay: 0.3, drag: 0.95, life: R(10, 18), s0: R(2.4, 3.6), s1: 1, c0: 0xa10f1c, c1: 0x5a050c, align: true, stretch: 0.16 }); }
      // trozos más gruesos en golpes fuertes (power >= 1): caen pesados y dejan mancha grande
      if (power >= 1) for (let i = 0; i < this.n(Math.round(2 * k)); i++){ const a = (dir > 0 ? -0.2 : Math.PI + 0.2) + R(-0.35, 0.35), v = R(3, 6.5);
        this.spawn({ tex: "drop", layer: "front", x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - R(2, 4), ay: 0.4, drag: 0.99, life: 90, bounce: 0.02,
          s0: R(7, 10), s1: R(6, 8), c0: 0x7a0812, c1: 0x4a0307, fadePow: 0.2, floor: ground, splat: R(16, 26) }); }
      for (let i = 0; i < this.n(Math.round(1 + 5 * k)); i++)
        this.spawn({ tex: "glow", layer: "front", x: x + R(-8, 8), y: y + R(-8, 8), vx: dir * R(0.6, 2.4), vy: R(-1.4, 0.2), ay: 0.02, drag: 0.93, life: R(14, 24), s0: R(8, 14), s1: R(18, 30) * (0.8 + 0.2 * power), a: 0.34, c0: 0x8a0a14, c1: 0x3a0207, fadePow: 1.3 });
    }
    // MARCADOR DE IMPACTO: destello estrellado en el punto exacto, crece con la fuerza; en los fuertes, líneas de choque
    impactMark(x, y, dir, power, col){
      this.spawn({ tex: "star", x, y, life: 5 + 3 * power, s0: 34 + 40 * power, s1: 60 + 70 * power, a: 1, c0: 0xffffff, c1: col, rot: R(0, TAU), vr: 0.02, fadePow: 2.2 });
      this.spawn({ tex: "glow", x, y, life: 4, s0: 26 + 30 * power, s1: 20, a: 1, c0: 0xffffff, fadePow: 1 });
      if (power >= 1) for (let i = 0; i < Math.round(3 + 3 * power); i++){ const a = (dir > 0 ? 0 : Math.PI) + R(-1.1, 1.1), v = R(14, 22);
        this.spawn({ tex: "spark", x: x + Math.cos(a) * 10, y: y + Math.sin(a) * 10, vx: Math.cos(a) * v, vy: Math.sin(a) * v, drag: 0.72, life: R(5, 8), s0: R(3.4, 5) * power, s1: 1.2, c0: 0xffffff, c1: col, align: true, stretch: 0.2 }); }
    }
    // Motas nocturnas y brasas sutiles flotando en el patio del penal
    ambient(W, H, ground, dt){
      if (this.simple) return;
      this._ambAcc += dt * 0.14;
      while (this._ambAcc >= 1){
        this._ambAcc--;
        const warm = rnd() < 0.35;
        this.spawn({
          tex: "glow", layer: "backAdd", x: R(20, W - 20), y: R(ground - 260, ground - 6),
          vx: R(-0.35, 0.25), vy: R(-0.55, -0.15), drag: 0.995, life: R(75, 130),
          s0: warm ? R(3, 5.5) : R(2.2, 4.2), s1: 1, a: warm ? 0.38 : 0.24,
          c0: warm ? (rnd() < 0.5 ? 0xffb84d : 0xff3b4e) : 0xa8c4e0, fadeIn: 0.22
        });
      }
    }
    clear(){ for (const p of this.live){ p.sp.visible = false; this.pool.push(p); } this.live.length = 0;
      for (const d of this.decals){ d.sp.visible = false; this.decalPool.push(d); } this.decals.length = 0; }
    destroy(){ this.live.length = 0; this.pool.length = 0; }
    // ---------------- emisores ----------------
    sparks(x, y, dir, n, o){
      for (let i = 0; i < this.n(n); i++){
        const a = (o.cone != null ? (dir > 0 ? 0 : Math.PI) + R(-o.cone, o.cone) : rnd() * TAU) + (o.lift ? -o.lift : 0);
        const v = R(o.v0, o.v1);
        this.spawn({ tex: "spark", x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, ay: o.g || 0.18, drag: o.drag || 0.9,
          life: R(o.l0 || 10, o.l1 || 20), s0: o.s || 3.2, s1: (o.s || 3.2) * 0.4, c0: o.c0, c1: o.c1, align: true, stretch: o.stretch || 0.09 });
      }
    }
    glow(x, y, size, col, life, layer){ this.spawn({ tex: "glow", x, y, life: life || 8, s0: size * 0.6, s1: size, a: 0.95, c0: col, layer: layer || "frontAdd", fadePow: 1.6 }); }
    ring(x, y, r0, r1, col, life, sx, sy){
      this.spawn({ tex: "ring", x, y, life: life || 14, s0: r0 * 2, s1: r1 * 2, a: 0.9, c0: col, c1: 0xffffff, rot: 0, sx: sx || 1, sy: sy || 1, fadePow: 1.4 });
    }
    slash(x, y, dir, size, c0, c1, life){
      const baseRot = (dir >= 0 ? 0 : Math.PI) + R(-0.45, 0.45);
      this.spawn({ tex: "slash", x, y, life: life || 11, s0: size * 0.72, s1: size * 1.28, a: 0.92,
        c0: c0 || 0xffffff, c1: c1 || 0xffb347, rot: baseRot, vr: dir * 0.09, fadePow: 1.5 });
    }
    groundCrack(x, ground, big){
      this.ring(x, ground - 2, big ? 18 : 10, big ? 150 : 88, big ? 0xffb84d : 0xd8d0c4, big ? 20 : 14, 1, 0.24);
      this.dust(x, ground, big ? 10 : 5, 0, big);
      this.shards(x, ground - 6, rnd() < 0.5 ? 1 : -1, big ? 8 : 4, 0xc2b7a6, ground);
    }
    embers(x, y, n, col, o){ o = o || {};
      for (let i = 0; i < this.n(n); i++) this.spawn({ tex: "glow", x: x + R(-14, 14), y: y + R(-14, 14), vx: R(-2.4, 2.4) * (o.spread || 1), vy: R(-3.2, -0.6) * (o.up || 1),
        ay: o.g != null ? o.g : 0.03, drag: 0.97, life: R(26, 52) * (o.slow || 1), s0: R(3, 6.5), s1: 1.5, c0: col, c1: o.c1 != null ? o.c1 : 0xff3a1a, fadeIn: 0.1 }); }
    shards(x, y, dir, n, col, floor, add){
      for (let i = 0; i < this.n(n); i++) this.spawn({ tex: "shard", layer: add ? "frontAdd" : "front", x, y, vx: dir * R(1.5, 6.5) + R(-2, 2), vy: R(-7.5, -2.5), ay: 0.42, drag: 0.985,
        life: R(28, 48), s0: R(4, 7.8), s1: 2.8, c0: col, c1: add ? 0x66ccff : 0x3a3330, vr: R(-0.42, 0.42), floor, bounce: 0.36, fadePow: 2 }); }
    dust(x, ground, n, dir, big){
      for (let i = 0; i < this.n(n); i++){ const s = big ? R(26, 46) : R(14, 26);
        this.spawn({ tex: "smoke", layer: big ? "front" : "back", x: x + R(-18, 18), y: ground - R(2, 12), vx: (dir ? dir * R(0.6, 2.6) : R(-2.4, 2.4)), vy: R(-1.3, -0.2),
          drag: 0.93, life: R(28, 48), s0: s * 0.5, s1: s * 1.7, a: big ? 0.52 : 0.36, c0: 0xb5a996, c1: 0x6d655b, vr: R(-0.03, 0.03), fadeIn: 0.08 }); } }
    motes(x, y, n, cols, o){ o = o || {};
      for (let i = 0; i < this.n(n); i++){ const col = cols[(rnd() * cols.length) | 0];
        this.spawn({ tex: o.tex || "glow", x: x + R(-(o.w || 60), o.w || 60), y: y + R(-(o.h || 40), o.h || 40), vx: R(-0.6, 0.6), vy: -R(o.v0 || 0.8, o.v1 || 2.2),
          ay: o.g || -0.01, drag: 0.985, life: R(o.l0 || 34, o.l1 || 70), s0: R(o.s0 || 3, o.s1 || 7), s1: 1, c0: col, fadeIn: 0.15, vr: R(-0.08, 0.08) }); } }
    converge(cx, cy, n, cols, radius){
      for (let i = 0; i < this.n(n); i++){ const a = rnd() * TAU, r = R(radius * 0.7, radius), x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r * 0.8;
        this.spawn({ tex: "spark", x, y, vx: -Math.cos(a) * R(2, 4), vy: -Math.sin(a) * R(2, 4), drag: 1, life: R(14, 22), s0: R(2.4, 3.6), s1: 1.2,
          c0: cols[(rnd() * cols.length) | 0], c1: 0xffffff, align: true, stretch: 0.12, home: { x: cx, y: cy, k: 0.012 }, fadeIn: 0.25 }); } }
    burstFlare(x, y, s0, s1, c0, c1, life, vr){
      this.spawn({ tex: "burst", x, y, life: life || 11, s0: s0 || 48, s1: s1 || 120, a: 0.96, c0: c0 != null ? c0 : 0xffffff, c1: c1 != null ? c1 : c0, rot: R(0, TAU), vr: vr != null ? vr : R(-0.08, 0.08), fadePow: 1.75 });
    }
    bolts(x, y, dir, n, c0, c1, o){
      o = o || {};
      for (let i = 0; i < this.n(n); i++){
        const a = (o.cone != null ? (dir > 0 ? 0 : Math.PI) + R(-o.cone, o.cone) : rnd() * TAU);
        const v = R(o.v0 || 5, o.v1 || 13);
        this.spawn({ tex: "bolt", x: x + Math.cos(a) * R(4, 16), y: y + Math.sin(a) * R(4, 16),
          vx: Math.cos(a) * v, vy: Math.sin(a) * v, drag: o.drag || 0.84, life: R(o.l0 || 7, o.l1 || 14),
          s0: R(o.s0 || 12, o.s1 || 20), s1: 4, a: 0.96, c0: c0 || 0xffffff, c1: c1 || 0x38bdf8,
          rot: a, vr: R(-0.05, 0.05), sx: R(1.1, 1.8), sy: R(0.6, 1.05), fadePow: 1.4 });
      }
    }
    smokePlume(x, y, dir, n, c0, c1, big){
      for (let i = 0; i < this.n(n); i++){
        const a = (dir ? (dir > 0 ? 0 : Math.PI) + R(-1.3, 1.3) : rnd() * TAU);
        const v = R(1.4, big ? 5.6 : 3.4), s = big ? R(24, 44) : R(16, 30);
        this.spawn({ tex: "smoke", layer: "front", x: x + R(-10, 10), y: y + R(-10, 10),
          vx: Math.cos(a) * v, vy: Math.sin(a) * v - R(0.3, 1.4), drag: 0.91,
          life: R(18, big ? 36 : 26), s0: s * 0.55, s1: s * 1.9, a: big ? 0.58 : 0.42,
          c0: c0 != null ? c0 : 0xd8d0c4, c1: c1 != null ? c1 : 0x3a3330, vr: R(-0.08, 0.08), fadeIn: 0.08, fadePow: 1.35 });
      }
    }
    // Explosión cinemática personalizada por personaje, estilo y nivel de golpe activo reforzado
    cinematicImpact(x, y, dir, prof, ground){
      const pal = prof.palette || [0xffffff, 0xffc44d, 0xff5a1f];
      const cCore = pal[0], cPri = pal[1], cSec = pal[2] || pal[1];
      const tier = prof.tier || "reinforced_mid";
      const isSupFin = tier === "super_finisher";
      const isSupMid = tier === "super_mid";
      const isFin = tier === "reinforced_finisher" || isSupFin;
      const stepScale = 1 + Math.min(0.45, (prof.pulseIdx || 0) * 0.08);
      const pw = (isSupFin ? 1.55 : isFin ? 1.25 : isSupMid ? 1.08 : 0.88) * stepScale;
      const st = prof.style || "angelic";

      // 1) Núcleo explosivo cinemático + onda expansiva principal con la paleta del personaje
      this.burstFlare(x, y, 36 * pw, (isSupFin ? 170 : isFin ? 128 : 88) * pw, 0xffffff, cPri, isSupFin ? 16 : isFin ? 13 : 9);
      this.ring(x, y, 10 * pw, (isSupFin ? 150 : isFin ? 102 : 64) * pw, cPri, isSupFin ? 22 : isFin ? 17 : 12, 1, 1);
      if (isFin){
        this.ring(x, y, 16 * pw, (isSupFin ? 195 : 132) * pw, cSec, isSupFin ? 26 : 19, 1.15, 0.42);
        this.glow(x, y, (isSupFin ? 250 : 175) * pw, cCore, isSupFin ? 15 : 11);
      } else {
        this.glow(x, y, 96 * pw, cCore, 8);
      }

      // 2) Chispas explosivas con el color característico del personaje
      const spN = isSupFin ? 28 : isFin ? 18 : isSupMid ? 13 : 9;
      this.sparks(x, y, dir, spN, {
        cone: isFin ? 2.1 : 1.15, v0: 4.6 * pw, v1: (isSupFin ? 18 : isFin ? 14 : 10.5) * pw,
        c0: cCore, c1: cPri, g: 0.14, s: isSupFin ? 4.4 : isFin ? 3.8 : 3.1, l0: 8, l1: isSupFin ? 26 : isFin ? 20 : 14
      });

      // 3) Firma visual personalizada por estilo de personaje / ataque
      if (st === "blade" || st === "vestia_claw"){
        const nSlash = st === "vestia_claw" ? (isFin ? 3 : 2) : (isFin ? 2 : 1);
        for (let i = 0; i < nSlash; i++){
          const ox = (i - (nSlash - 1) * 0.5) * 14, oy = (i - (nSlash - 1) * 0.5) * 14;
          const rot = (dir >= 0 ? 0 : Math.PI) + (i % 2 === 0 ? -0.55 : 0.65) + R(-0.18, 0.18);
          this.spawn({ tex: "slash", x: x + ox, y: y + oy, life: isSupFin ? 16 : isFin ? 13 : 9,
            s0: 66 * pw, s1: 138 * pw, a: 0.96, c0: 0xffffff, c1: i % 2 === 0 ? cPri : cSec,
            rot, vr: dir * (i % 2 === 0 ? 0.11 : -0.11), fadePow: 1.55 });
        }
        this.shards(x, y, dir, isSupFin ? 10 : isFin ? 6 : 3, cCore, ground, true);
      } else if (st === "slash"){
        this.slash(x, y, dir, 108 * pw, 0xffffff, cPri, isSupFin ? 16 : 12);
        if (isFin) this.slash(x, y, -dir, 92 * pw, cCore, cSec, 14);
        this.embers(x, y, isSupFin ? 18 : isFin ? 11 : 6, cPri, { c1: cSec, spread: 1.8, up: 1.3 });
      } else if (st === "electric" || st === "zigzag"){
        this.bolts(x, y, dir, isSupFin ? 12 : isFin ? 8 : 5, 0xffffff, cPri, { cone: isFin ? null : 1.35, s0: 14 * pw, s1: 24 * pw });
        this.ring(x, y, 8, (isSupFin ? 122 : 76) * pw, cSec, 13, 0.65, 1.15);
      } else if (st === "chain_arc"){
        this.shards(x, y, dir, isSupFin ? 14 : isFin ? 9 : 5, cSec, ground, false);
        this.embers(x, y, isSupFin ? 20 : isFin ? 12 : 6, cPri, { c1: cSec, spread: 2.1, up: 1.4 });
        if (isFin) this.groundCrack(x, ground, isSupFin);
      } else if (st === "mist"){
        this.smokePlume(x, y, dir, isSupFin ? 11 : isFin ? 7 : 4, cPri, cSec, isFin);
        this.embers(x, y, isSupFin ? 18 : isFin ? 10 : 5, cCore, { c1: cPri, spread: 1.9, up: 1.6, slow: 1.25 });
      } else if (st === "violet_orbit"){
        const nOrb = isSupFin ? 12 : isFin ? 8 : 5;
        for (let i = 0; i < this.n(nOrb); i++){
          const a = (i / Math.max(1, nOrb)) * TAU + R(-0.2, 0.2), r = 18 * pw;
          this.spawn({ tex: "star", x: x + Math.cos(a) * r, y: y + Math.sin(a) * r,
            vx: Math.cos(a + 1.15) * R(3.5, 8.5) * pw, vy: Math.sin(a + 1.15) * R(3.5, 8.5) * pw,
            drag: 0.91, life: R(14, isSupFin ? 28 : 22), s0: R(10, 18) * pw, s1: 3,
            c0: i % 2 === 0 ? cCore : cPri, c1: cSec, vr: 0.22, fadePow: 1.5 });
        }
        this.ring(x, y, 12, (isSupFin ? 135 : 88) * pw, cSec, 18, 0.7, 1.15);
      } else if (st === "clock_ring"){
        const rays = isSupFin ? 8 : 6;
        for (let i = 0; i < rays; i++){
          const a = (i / rays) * TAU;
          this.spawn({ tex: "spark", x: x + Math.cos(a) * 10, y: y + Math.sin(a) * 10,
            vx: Math.cos(a) * (isSupFin ? 15 : 10.5) * pw, vy: Math.sin(a) * (isSupFin ? 15 : 10.5) * pw,
            drag: 0.82, life: isSupFin ? 16 : 12, s0: 4.2 * pw, s1: 1.2,
            c0: 0xffffff, c1: i % 2 === 0 ? cPri : cSec, align: true, stretch: 0.22 });
        }
        this.ring(x, y, 14, (isSupFin ? 116 : 74) * pw, cCore, 15, 1, 1);
      } else if (st === "glitch"){
        const nGl = isSupFin ? 10 : isFin ? 7 : 4;
        for (let i = 0; i < this.n(nGl); i++){
          const oy = R(-34, 34) * pw;
          this.spawn({ tex: "bolt", x: x + R(-14, 14), y: y + oy,
            vx: dir * R(7, 17) * pw, vy: R(-1.2, 1.2), drag: 0.8, life: R(6, 13),
            s0: R(10, 18) * pw, s1: 4, c0: i % 2 === 0 ? cPri : cSec, c1: 0xffffff,
            rot: 0, sx: R(1.4, 2.4), sy: R(0.35, 0.65), fadePow: 1.2 });
        }
        this.shards(x, y, dir, isFin ? 7 : 3, cPri, ground, true);
      } else {
        // angelic / explosión radiante solar
        const nStar = isSupFin ? 10 : isFin ? 6 : 3;
        for (let i = 0; i < this.n(nStar); i++){
          const a = rnd() * TAU, v = R(3.2, 10.5) * pw;
          this.spawn({ tex: "star", x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 0.8, ay: 0.04, drag: 0.92,
            life: R(14, isSupFin ? 30 : 22), s0: R(12, 22) * pw, s1: 3, c0: 0xffffff, c1: i % 2 === 0 ? cPri : cSec, vr: R(-0.18, 0.18), fadePow: 1.5 });
        }
        this.embers(x, y, isSupFin ? 20 : isFin ? 12 : 6, cPri, { c1: cSec, spread: 1.85, up: 1.45 });
      }

      // 4) Extras explosivos de remate cinemático (Oculto MAX, Súper final, Proyectil final, Launcher o Remate ×3)
      if (prof.isHidden && isFin){
        this.motes(x, y, 14, [0xffffff, cCore, cPri, cSec], { tex: "feather", w: 64, h: 48, v0: 0.9, v1: 2.8, s0: 10, s1: 15, l0: 32, l1: 58, g: 0.01 });
      }
      if (isSupFin || (isFin && (prof.isEnergy || prof.isLauncher || prof.seqStage >= 3))){
        this.smokePlume(x, y, dir, isSupFin ? 7 : 4, cPri, 0x2a2422, isSupFin);
        if (Math.abs(ground - y) < 130) this.dust(x, ground, isSupFin ? 7 : 4, dir, isSupFin);
      }
      if (prof.isCounter){
        this.ring(x, y, 12, 118 * pw, 0xff2a3c, 16, 1, 1);
        this.burstFlare(x, y, 42, 115, 0xffffff, 0xff2a3c, 10);
      }
    }
  }

  // paletas por tipo de impacto
  const PAL = {
    light: [0xfff4d0, 0xffb347], heavy: [0xffd27a, 0xff5a1f], head: [0xffd0c0, 0xe61e2e], launch: [0xffd0c0, 0xe61e2e],
    super: [0xfff2a8, 0xffa020], energy: [0xc8f6ff, 0x2aa8ff], block: [0xe8f6ff, 0x6fbfff], grab: [0xffe6a8, 0xff7a30],
    clash: [0xffffff, 0xffcf4d], counter: [0xffffff, 0xff2a3c]
  };
  const SIDE_COL = [[0xff3344, 0xffc44d, 0xffffff], [0xffc44d, 0x6fe8ff, 0xffffff]];
  const HOLY = [0xffffff, 0xfff1b0, 0xffd15c, 0x9fe8ff];
  const VEST = [0xd98cff, 0xb44dff, 0xff4fd8, 0xffffff];   // Modo Vestía (La Sofi): violeta, magenta y blanco

  function parseCol(v, fallback){
    if (typeof v === "number" && Number.isFinite(v)) return v & 0xffffff;
    if (typeof v === "string"){
      const s = v.trim();
      if (s[0] === "#") { const n = parseInt(s.slice(1), 16); if (Number.isFinite(n)) return n & 0xffffff; }
      else if (s.startsWith("0x") || s.startsWith("0X")) { const n = parseInt(s.slice(2), 16); if (Number.isFinite(n)) return n & 0xffffff; }
    }
    return fallback;
  }

  function inferImpactSide(fx, match){
    if (fx && (fx.side === 0 || fx.side === 1)) return fx.side;
    if (!match || !match.fighters) return 0;
    const f0 = match.fighters[0], f1 = match.fighters[1];
    if (f1 && (f1.state === "BLOCKSTUN" || f1.state === "HITSTUN" || f1.state === "LAUNCHED" || f1.state === "GUARD_CRUSH" || f1.state === "KO") &&
        !(f0 && (f0.state === "BLOCKSTUN" || f0.state === "HITSTUN"))) return 0;
    if (f0 && (f0.state === "BLOCKSTUN" || f0.state === "HITSTUN" || f0.state === "LAUNCHED" || f0.state === "GUARD_CRUSH" || f0.state === "KO") &&
        !(f1 && (f1.state === "BLOCKSTUN" || f1.state === "HITSTUN"))) return 1;
    const a0 = f0 && (f0.state === "SPECIAL" || f0.state === "SUPER" || f0.state === "ATTACK" || f0.state === "AIR_ATTACK");
    const a1 = f1 && (f1.state === "SPECIAL" || f1.state === "SUPER" || f1.state === "ATTACK" || f1.state === "AIR_ATTACK");
    if (a0 && !a1) return 0;
    if (a1 && !a0) return 1;
    return 0;
  }

  function resolveImpactProfile(fx, match, defs, seqTrack, advance){
    const side = inferImpactSide(fx, match);
    const att = match && match.fighters ? match.fighters[side] : null;
    const def = match && match.fighters ? match.fighters[1 - side] : null;
    const attDef = (defs && defs[side]) ? defs[side] : null;
    let proj = null;
    if (match && match.projectiles){
      for (let i = 0; i < match.projectiles.length; i++){
        const p = match.projectiles[i];
        if (p && p.owner === side && p.cool > 0 && p.cool === p.hitEvery){ proj = p; break; }
      }
    }
    const moveName = (att && att.move) ? att.move : (proj && proj.src ? proj.src : "");
    let mv = (attDef && attDef.moves && moveName) ? attDef.moves[moveName] : null;
    if (!mv && proj && proj.src && attDef && attDef.moves) mv = attDef.moves[proj.src] || null;
    const fl = (mv && global.PGSim && typeof global.PGSim.flurryOf === "function")
      ? global.PGSim.flurryOf(mv, match && match.cfg, attDef) : null;

    const frame = (match && typeof match.frame === "number") ? match.frame : 0;
    const tr = (seqTrack && seqTrack[side]) ? seqTrack[side] : null;
    const isBlock = fx && fx.kind === "block";
    const trackKey = moveName || (proj ? ("proj:" + (proj.src || "energy")) : (fx && fx.kind) || "hit");
    const sameSeq = !!(tr && tr.move === trackKey && (frame - tr.frame) <= 55 && frame >= tr.frame);
    const seqIdx = sameSeq ? (isBlock ? tr.blocks : tr.hits) : 0;

    const meleeFlurry = !!(fl && !fl.noMelee && mv && mv.frames && fl.hits > 1);
    const projFlurryActive = !!(proj && proj.flurry && proj.flurry.hits > 1);
    const projFlurryFinish = !!(tr && !proj && tr.projActive && (frame - tr.frame) <= 22 && !meleeFlurry);
    const isFlurry = meleeFlurry || projFlurryActive || projFlurryFinish;
    const totalHits = meleeFlurry ? fl.hits : projFlurryActive ? proj.flurry.hits : (projFlurryFinish ? Math.max(2, seqIdx + 1) : 1);
    let pulseIdx = seqIdx;
    if (meleeFlurry && att && typeof att._hitIdx === "number" && att._hitIdx >= 0) pulseIdx = Math.max(0, Math.min(totalHits - 1, att._hitIdx));
    else if (projFlurryActive) pulseIdx = Math.max(0, Math.min(proj.flurry.hits - 1, proj.flurry.hits - 1 - proj.hits));

    const isSuper = (fx && fx.kind === "super") || !!(mv && mv.super);
    const isHidden = !!(mv && mv.hidden);
    const isSpecial = !!(mv && mv.special) || isFlurry;
    const seqStage = (mv && mv.seqStage) ? Number(mv.seqStage) : 0;
    const isLauncher = (fx && fx.kind === "launch") || !!(def && def.state === "LAUNCHED");
    const isEnergy = !!(proj || projFlurryFinish || (mv && mv.spawns) || (fx && fx.kind === "energy"));
    const isHeavy = !!(fx && (fx.heavy || fx.kind === "heavy" || fx.kind === "head" || fx.kind === "launch"));
    const combo = (fx && fx.combo) || (att && att.comboCount) || (seqIdx + 1);
    const isMax = !!(att && att.maxMode);
    const isVestia = !!(att && att.transformed);
    const isCounter = !!(match && match.notice && match.notice.kind === "counter" && match.notice.frame === frame);

    let isFinal = false;
    if (meleeFlurry) isFinal = (pulseIdx >= totalHits - 1) || !!(fx && fx.heavy) || !!(def && (def.state === "LAUNCHED" || def.state === "KO" || def.state === "GUARD_CRUSH"));
    else if (projFlurryActive) isFinal = (proj.hits <= 0);
    else if (projFlurryFinish) isFinal = true;
    else isFinal = (seqStage >= 3) || isLauncher || !!(mv && (mv.launcher || mv.knockdown || mv.hardKnockdown));

    if (tr && advance){
      if (!sameSeq){ tr.move = trackKey; tr.hits = 0; tr.blocks = 0; }
      if (isBlock) tr.blocks++; else tr.hits++;
      tr.frame = frame;
      tr.projActive = !!(proj && proj.flurry && proj.hits > 0);
    }

    // Paleta y estilo reales del personaje (desde data/hidden_particle_fx.json -> def.hiddenParticles)
    const hp = attDef && attDef.hiddenParticles;
    const basePal = PAL[fx && fx.kind] || PAL.light;
    let palette = (hp && Array.isArray(hp.palette) && hp.palette.length >= 2)
      ? [parseCol(hp.palette[0], 0xffffff), parseCol(hp.palette[1], basePal[1]), parseCol(hp.palette[2] != null ? hp.palette[2] : hp.palette[0], basePal[0])]
      : [0xffffff, basePal[1], SIDE_COL[side][0]];
    let style = (hp && (hp.style || hp.shape)) ? String(hp.style || hp.shape) : "angelic";
    if (isVestia){ palette = [0xffffff, 0xb44dff, 0xff4fd8]; style = "vestia_claw"; }
    else if (isMax && !isHidden){ palette = [0xfff4c2, palette[1], 0xffc44d]; }

    // Clasificación de golpe activo reforzado
    const reinforced = !isBlock && (isFlurry || isSpecial || isSuper || isHidden || seqStage >= 1 || isHeavy || isMax || isVestia || combo >= 4 || isCounter);
    let tier = "normal";
    if (!isBlock && reinforced){
      if ((isSuper || isHidden) && isFinal) tier = "super_finisher";
      else if (isSuper || isHidden) tier = "super_mid";
      else if (isFinal || isHeavy || isLauncher || seqStage >= 3 || isCounter) tier = "reinforced_finisher";
      else tier = "reinforced_mid";
    }

    return {
      side, charId: (attDef && attDef.id) || "", moveName,
      palette, style, reinforced, tier,
      isFlurry, isFinal, pulseIdx, totalHits, combo, seqStage,
      isSuper, isHidden, isSpecial, isMax, isVestia, isEnergy, isHeavy, isLauncher, isCounter, isBlock
    };
  }

  // ------------------------------------------------------------------ DIRECTOR (observa el estado y dispara emisores)
  class Director {
    constructor(particles){ this.P = particles; this.seen = new WeakSet(); this.prev = [null, null]; this.cine = null; this.phase = ""; this.ntFrame = -1;
      this.acc = [0, 0, 0, 0, 0, 0, 0, 0]; this.lastHit = { x: 0, y: 0 }; this.tick = 0; this.round = -1;
      this.seqTrack = [{ move: null, hits: 0, blocks: 0, frame: -999, projActive: false }, { move: null, hits: 0, blocks: 0, frame: -999, projActive: false }];
      this.stats = { reinforcedHits: 0, superFinishers: 0, flurryFinishers: 0, blocksReinforced: 0, stylesUsed: {}, lastProfile: null }; }
    getVfxStats(){ return { reinforcedHits: this.stats.reinforcedHits, superFinishers: this.stats.superFinishers, flurryFinishers: this.stats.flurryFinishers, blocksReinforced: this.stats.blocksReinforced, stylesUsed: Object.assign({}, this.stats.stylesUsed), lastProfile: this.stats.lastProfile }; }
    resetVfxStats(){ this.stats.reinforcedHits = 0; this.stats.superFinishers = 0; this.stats.flurryFinishers = 0; this.stats.blocksReinforced = 0; this.stats.stylesUsed = {}; this.stats.lastProfile = null;
      for (let i = 0; i < 2; i++){ this.seqTrack[i].move = null; this.seqTrack[i].hits = 0; this.seqTrack[i].blocks = 0; this.seqTrack[i].frame = -999; this.seqTrack[i].projActive = false; } }
    observe(match, dt, defs){
      const P = this.P, ev = { punch: 0, fx: 0, fy: 0, ko: false, koX: 0, koY: 0, impact: 0, thud: 0, cine: null, edgeCol: 0, edgeAmp: 0 };
      const AR = PGSim.ARENA, G = AR.GROUND, F = match.fighters; this.tick += dt;
      if (match.round !== this.round){ this.round = match.round; P.clear(); this.prev = [null, null]; this.cine = null; }
      if (this._bcfg !== (match.cfg && match.cfg.render && match.cfg.render.blood)){ const b = this._bcfg = match.cfg && match.cfg.render && match.cfg.render.blood;
        if (b) Object.assign(P.blood, b);
        if (P.bloodPref === "off") P.blood.enabled = false; else if (P.bloodPref === "low") P.blood.amount = (P.blood.amount || 1) * 0.45; }
      const punch = (k, x, y) => { if (k > ev.punch){ ev.punch = k; ev.fx = x; ev.fy = y; } };
      const edge = (col, amp) => { if (amp > ev.edgeAmp){ ev.edgeCol = col; ev.edgeAmp = amp; } };
      P.ambient(AR.W, AR.H, G, dt);
      // ---- FX nuevos de la simulación ----
      const fxs = match.fx || [];
      for (let i = 0; i < fxs.length; i++){ const fx = fxs[i]; if (this.seen.has(fx)) continue; this.seen.add(fx);
        const x = fx.x, y = fx.y, d = fx.facing || 1;
        if (fx.t === "hit"){
          const k = fx.kind, pal = PAL[k] || PAL.light; this.lastHit.x = x; this.lastHit.y = y;
          if (k === "block"){
            const prof = resolveImpactProfile(fx, match, defs, this.seqTrack, true);
            const blkCol = (prof.isFlurry || prof.isSuper || prof.isHidden) ? prof.palette[1] : pal[1];
            const blkN = (prof.isFlurry || prof.isSuper || prof.isHidden) ? (prof.isFinal ? 18 : 13) : 10;
            P.sparks(x, y, -d, blkN, { cone: 0.95, v0: 3.2, v1: prof.isFinal ? 10.5 : 8.0, c0: 0xffffff, c1: blkCol, g: 0.08, l0: 7, l1: 14, s: prof.isFinal ? 3.2 : 2.6 });
            P.ring(x, y, 8, prof.isFinal ? 46 : 30, blkCol, prof.isFinal ? 13 : 10, 0.55);
            P.glow(x, y, prof.isFinal ? 68 : 44, blkCol, 6);
            if (prof.isFlurry || prof.isSuper || prof.isHidden){ this.stats.blocksReinforced++; this.stats.lastProfile = prof; }
            punch(prof.isFinal ? 0.024 : 0.010, x, y);
          }
          else if (k === "clash"){ P.sparks(x, y, d, 24, { v0: 5, v1: 12, c0: 0xffffff, c1: 0xffcf4d, g: 0.12, s: 3.4 });
            P.ring(x, y, 10, 64, 0xffe9a0, 16); P.glow(x, y, 130, 0xfff2b0, 9); edge(0xffcf4d, 0.35); punch(0.038, x, y); }
          else if (k === "fizzle"){ P.embers(x, y, 6, 0xffffff, { c1: 0x6fbfff, slow: 0.5 }); }
          else if (k === "grab"){ P.sparks(x, y, d, 10, { v0: 2.5, v1: 6, c0: pal[0], c1: pal[1], g: 0.15 });
            for (let s = 0; s < P.n(6); s++) P.spawn({ tex: "star", x, y: y - 10, vx: R(-3.2, 3.2), vy: R(-4.5, -1.5), ay: 0.16, life: R(20, 32), s0: R(8, 14), s1: 3, c0: 0xffe27a, vr: R(-0.2, 0.2) });
            P.groundCrack(x, G, false); ev.thud = Math.max(ev.thud, 0.7); punch(0.035, x, y); }
          else {
            const prof = resolveImpactProfile(fx, match, defs, this.seqTrack, true);
            const sup = k === "super" || prof.isSuper || prof.isHidden;
            const hvy = sup || k === "heavy" || k === "launch" || k === "head" || prof.isFinal;
            const nrg = k === "energy" || prof.isEnergy;
            const nC = fx.combo || 1, ramp = 1 + 0.14 * Math.min(nC - 1, 6);
            const pw = sup ? 2 : (k === "launch" || k === "head") ? 1.4 : hvy ? 1 : nrg ? 0.35 : 0.5;
            const markCol = prof.reinforced ? prof.palette[1] : pal[1];
            P.impactMark(x, y, d, Math.min(2.6, pw * ramp), markCol);
            // SANGRE: los golpes FUERTES (y lanzamientos, cabeza, súper) la desprenden de verdad; los ligeros apenas unas gotas
            if (!nrg) P.bleed(x, y, d, (hvy || fx.heavy) ? pw * ramp : 0.1 * ramp + (nC >= 4 ? 0.15 : 0), G);

            if (prof.reinforced){
              // PARTÍCULAS EXPLOSIVAS Y DE IMPACTO CINEMÁTICAS PERSONALIZADAS POR PERSONAJE Y SECUENCIA
              P.cinematicImpact(x, y, d, prof, G);
              this.stats.reinforcedHits++;
              if (prof.tier === "super_finisher") this.stats.superFinishers++;
              if (prof.isFlurry && prof.isFinal) this.stats.flurryFinishers++;
              this.stats.stylesUsed[prof.style] = (this.stats.stylesUsed[prof.style] || 0) + 1;
              this.stats.lastProfile = prof;

              if (prof.tier === "super_finisher"){
                edge(prof.palette[1], 0.52);
                ev.impact = Math.max(ev.impact, prof.isHidden ? 2 : 1);
                punch(prof.isHidden ? 0.10 : 0.085, x, y);
              } else if (prof.tier === "reinforced_finisher"){
                edge(prof.palette[1], prof.seqStage >= 3 ? 0.38 : 0.28);
                punch(prof.isLauncher || prof.seqStage >= 3 ? 0.058 : 0.044, x, y);
              } else if (prof.tier === "super_mid"){
                edge(prof.palette[1], 0.22);
                punch(0.036, x, y);
              } else {
                punch(0.022, x, y);
              }
            } else {
              // Golpe ligero estándar fuera de secuencia reforzada
              P.sparks(x, y, d, 9, { cone: 1.05, v0: 3.6, v1: 8.2, c0: pal[0], c1: pal[1], g: 0.16, s: 3, l0: 9, l1: 18 });
              P.glow(x, y, 74, pal[0], 7);
              punch(0.014, x, y);
            }
          }
        } else if (fx.t === "spark" && fx.kind === "max"){
          // Estallido ceñido al cuerpo del peleador (sin bola envolvente gigante): onda al suelo + chispas verticales del torso
          const f = (fx.owner >= 0 && F[fx.owner]) ? F[fx.owner] : null;
          const bx = f ? f.x : x, by = f ? f.y - 72 : y;
          P.ring(bx, G - 2, 12, 86, 0xffcf4d, 18, 1, 0.24);
          P.glow(bx, by, 76, 0xffe484, 9);
          P.motes(bx, by, 18, [0xffffff, 0xffe484, 0xffb030], { w: 18, h: 62, v0: 1.8, v1: 4.8, s0: 2.6, s1: 5.2, l0: 16, l1: 30 });
          edge(0xffcf4d, 0.28); punch(0.028, bx, by);
        } else if (fx.t === "proc" && fx.kind === "angelic_burst"){
          const f = F[fx.owner] || { x, y };
          P.ring(f.x, f.y - 70, 18, 185, 0xfff1b0, 32); P.ring(f.x, G - 2, 22, 210, 0xffe484, 36, 1, 0.24);
          P.glow(f.x, f.y - 80, 310, 0xfff4c8, 20); P.motes(f.x, f.y - 70, 38, HOLY, { w: 96, h: 76, v0: 1.1, v1: 3.6 });
          P.motes(f.x, f.y - 90, 16, [0xffffff, 0xfff1b0, 0xb8f4ff], { tex: "feather", w: 86, h: 66, v0: 0.45, v1: 1.6, s0: 10, s1: 16, l0: 54, l1: 96, g: 0.004 });
          edge(0xfff1b0, 0.55); punch(0.06, f.x, f.y - 80);
        } else if (fx.t === "proc" && fx.kind === "vestia_burst"){
          // MODO VESTÍA completo: estallido violeta, tres zarpazos cruzados, onda en el piso y brasas que suben
          const f = F[fx.owner] || { x, y: y + 80, facing: d }, cx = f.x, cy = f.y - 80;
          P.ring(cx, cy, 16, 190, 0xd98cff, 30); P.ring(cx, cy, 10, 120, 0xffffff, 18, 1);
          P.ring(cx, G - 2, 20, 230, 0xb44dff, 34, 1, 0.24); P.glow(cx, cy, 330, 0xc070ff, 18);
          for (let s = -1; s <= 1; s++) P.slash(cx + s * 16, cy + s * 18, f.facing || d, 120, 0xffffff, 0xff4fd8, 16);
          P.embers(cx, cy + 30, 30, 0xd98cff, { spread: 2.1, up: 1.8, slow: 1.4, c1: 0x6a1bff });
          P.motes(cx, cy, 26, VEST, { w: 70, h: 90, v0: 1.2, v1: 3.8, s0: 3, s1: 7 });
          P.dust(cx, G, 9, 0, true);
          edge(0xb44dff, 0.6); punch(0.07, cx, cy); ev.impact = Math.max(ev.impact, 1); ev.thud = Math.max(ev.thud, 0.9);
        } else if (fx.t === "proc" && fx.kind === "seq_flash"){
          const stg = fx.stage || 2, fin = stg >= 3, col = fin ? 0xff2a3c : 0xffc44d;
          P.slash(x, y, d, fin ? 105 : 68, 0xffffff, col, fin ? 13 : 10);
          P.sparks(x, y, d, fin ? 18 : 11, { cone: 0.85, v0: 4.2, v1: fin ? 11.5 : 9.5, c0: 0xffffff, c1: col, g: 0.1 });
          P.ring(x, y, 8, fin ? 78 : 48, col, 15);
          if (fin){ edge(0xff2a3c, 0.34); }
          punch(fin ? 0.036 : 0.02, x, y);
        }
      }
      // ---- cambios de estado de los luchadores ----
      for (let i = 0; i < 2; i++){
        const f = F[i], p = this.prev[i];
        if (p){
          if (f.state === "KNOCKDOWN" && p.state !== "KNOCKDOWN"){ P.groundCrack(f.x, G, true); ev.thud = Math.max(ev.thud, 1); }
          else if (f.grounded && !p.grounded && f.state !== "KNOCKDOWN" && f.state !== "KO"){ P.dust(f.x, G, Math.abs(p.vy) > 8 ? 6 : 3, 0, false); ev.thud = Math.max(ev.thud, 0.28); }
          if (f.state === "DASH" && p.state !== "DASH") P.dust(f.x - f.facing * 14, G, 4, -f.facing, false);
          if (f.state === "BACKDASH" && p.state !== "BACKDASH") P.dust(f.x, G, 3, f.facing, false);
          if (f.state === "ROLL" && p.state !== "ROLL") P.dust(f.x, G, 5, f.facing, false);
          if (f.state === "GUARD_CRUSH" && p.state !== "GUARD_CRUSH"){
            P.sparks(f.x, f.y - 70, -f.facing, 22, { v0: 4, v1: 11, c0: 0xe8f6ff, c1: 0x2aa8ff, g: 0.2 });
            P.shards(f.x, f.y - 70, -f.facing, 10, 0x9fe8ff, G, true);
            P.ring(f.x, f.y - 70, 12, 88, 0xa8d8ff, 18); edge(0x7fd4ff, 0.45); punch(0.045, f.x, f.y - 70);
          }
        }
        if (f.state === "DASH" && f.grounded){ this.acc[i] += dt; if (this.acc[i] > 6){ this.acc[i] = 0; P.dust(f.x - f.facing * 10, G, 1, -f.facing, false); } }
        // Modo Vestía: energía que se junta durante la transformación y aura violeta mientras dure
        if (f.move === "modo_vestia"){ this.acc[i + 4] = (this.acc[i + 4] || 0) + dt * 0.9; while (this.acc[i + 4] > 1){ this.acc[i + 4]--; P.converge(f.x, f.y - 80, 1, VEST, 140); } }
        if (f.transformed && f.state !== "KO"){
          this.acc[i + 6] = (this.acc[i + 6] || 0) + dt * 0.55;
          while (this.acc[i + 6] > 1){ this.acc[i + 6]--;
            P.motes(f.x, f.y - 60, 1, VEST, { w: 30, h: 70, v0: 0.7, v1: 2.2, s0: 2.6, s1: 5.2, l0: 26, l1: 48 });
            if (rnd() < 0.18) P.spawn({ tex: "glow", layer: "backAdd", x: f.x + R(-22, 22), y: G - R(2, 8), vx: R(-0.3, 0.3), vy: R(-0.4, -0.1), drag: 0.98, life: R(20, 34), s0: R(14, 22), s1: 6, a: 0.35, c0: 0xb44dff, fadeIn: 0.2 }); }
          // pulso en el piso cada ~1.5 s (por cuadro de la partida: todas las pantallas lo ven igual)
          const pk = (match.frame / 90) | 0; if (pk !== this["_vp" + i]){ this["_vp" + i] = pk; P.ring(f.x, G - 2, 10, 70, 0xb44dff, 26, 1, 0.22); }
        }
        if (f.maxMode){ this.acc[i + 2] += dt * 0.7; while (this.acc[i + 2] > 1){ this.acc[i + 2]--; P.motes(f.x, f.y - 68, 1, [0xffe484, 0xffb030, 0xffffff], { w: 16, h: 58, v0: 0.9, v1: 2.4, s0: 2.0, s1: 3.8 }); } }
        this.prev[i] = { state: f.state, grounded: f.grounded, vy: f.vy };
      }
      // ---- cinemáticas de súper / oculto / agarre ----
      const c = match.cinematic;
      if (c && c !== this.cine){ this.cine = c; ev.cine = c.kind; const a = F[c.actor];
        P.ring(a.x, a.y - 80, 10, 150, c.kind === "hidden" ? 0xfff1b0 : SIDE_COL[c.actor][0], 20);
        P.glow(a.x, a.y - 80, 240, c.kind === "hidden" ? 0xfff4c8 : SIDE_COL[c.actor][1], 15);
        P.dust(a.x, G, 7, 0, true); }
      if (!c) this.cine = null;
      if (c && (match.superFreeze || 0) > 0){ const a = F[c.actor];
        if (c.kind === "hidden") P.motes(a.x, a.y - 60, 2, HOLY, { w: 115, h: 95, v0: 1.1, v1: 3.2 });
        else P.converge(a.x, a.y - 80, 2, SIDE_COL[c.actor], 155); }
      // ---- K.O. ----
      if (match.phase === "ko" && this.phase !== "ko" && match.roundEnd === "ko"){
        const li = F[0].hp <= 0 ? 0 : 1, L = F[li], x = this.lastHit.x || L.x, y = this.lastHit.y || (L.y - 70);
        P.slash(x, y, L.facing < 0 ? 1 : -1, 150, 0xffffff, 0xff2a3c, 18);
        P.sparks(x, y, L.facing < 0 ? 1 : -1, 38, { cone: 1.85, v0: 6.5, v1: 18, c0: 0xffffff, c1: 0xff2a3c, g: 0.12, s: 4.6, l0: 14, l1: 36 });
        P.ring(x, y, 16, 185, 0xffffff, 28); P.ring(x, y, 10, 120, 0xff2a3c, 22); P.glow(x, y, 320, 0xfff0d0, 18);
        P.embers(x, y, 28, 0xffc44d, { spread: 2.3, up: 1.7, slow: 1.6, c1: 0xff2a3c });
        edge(0xff2a3c, 0.65);
        ev.ko = true; ev.koX = L.x; ev.koY = L.y - 80; ev.impact = Math.max(ev.impact, 2);
        P.bleed(L.x, L.y - 95, -(L.facing || 1), 2.2, G);   // remate: la sangre más abundante del round
      }
      this.phase = match.phase;
      // ---- estela luminosa de proyectiles ----
      const prs = match.projectiles || [];
      for (let i = 0; i < prs.length; i++){ const p = prs[i], col = p.kind === "energy" ? 0x6fe8ff : p.kind === "heavy" ? 0xffa030 : 0xfff1c8;
        if (rnd() < 0.8 * dt) P.spawn({ tex: "glow", x: p.x - Math.sign(p.vx || 1) * (p.w || 20) * 0.4 + R(-4, 4), y: (p.ground ? G - 10 : p.y) + R(-6, 6),
          vx: -(p.vx || 0) * 0.15 + R(-0.4, 0.4), vy: R(-0.6, 0.6), drag: 0.92, life: R(12, 22), s0: R(11, 19), s1: 3, c0: col, a: 0.72 }); }
      // ---- contragolpe: anillo y destello de borde ----
      const N = match.notice;
      if (N && N.kind === "counter" && N.frame !== this.ntFrame){ this.ntFrame = N.frame; const h = this.lastHit;
        P.ring(h.x, h.y, 10, 90, 0xff2a3c, 16); P.sparks(h.x, h.y, 1, 12, { v0: 4.5, v1: 10, c0: 0xffffff, c1: 0xff2a3c });
        edge(0xff2a3c, 0.42); punch(0.048, h.x, h.y); }
      return ev;
    }
  }

  // ------------------------------------------------------------------ CÁMARA DINÁMICA (resorte + seguimiento aéreo + K.O.)
  function noise(t, a, b, c){ return (Math.sin(t * a) + 0.6 * Math.sin(t * b + 1.7) + 0.35 * Math.sin(t * c + 4.2)) / 1.95; }
  class Camera {
    constructor(){ this.init = false; this.t = 0; this.kick = 0; this.kickT = 0; this.fw = 0; this.fx = 0; this.fy = 0; this.ko = 0; this.koX = 0; this.koY = 0; this.koDir = 1; this.thud = 0; this.thudV = 0; this.airY = 0; this.round = -1; }
    update(match, base, dt, K, ev){
      const AR = PGSim.ARENA, W = AR.W, H = AR.H, G = AR.GROUND, F = match.fighters;
      const bx = base.x != null ? base.x : W / 2, by = base.y != null ? base.y : H / 2, bz = base.zoom || 1;
      if (!this.init || match.round !== this.round || Math.abs(bx - this.x) > 380){
        this.init = true; this.round = match.round; this.x = bx; this.y = by; this.z = bz; this.vx = this.vy = this.vz = 0; this.ko = 0; this.kick = this.kickT = 0; this.airY = 0; }
      this.t += dt;
      // seguimiento vertical suave cuando hay saltos altos o combos aéreos (launchers)
      const hi = Math.min(F[0].y, F[1].y), lift = Math.max(0, (G - 140) - hi);
      const wantAirY = match.cinematic ? 0 : -Math.min(46, lift * 0.28);
      this.airY += (wantAirY - this.airY) * Math.min(1, 0.14 * dt);
      const tby = by + this.airY;
      // resorte críticamente amortiguado
      const w = match.cinematic ? 0.56 : 0.36, steps = Math.max(1, Math.ceil(dt)), h = dt / steps;
      for (let s = 0; s < steps; s++){
        this.vx += (w * w * (bx - this.x) - 2 * w * this.vx) * h; this.x += this.vx * h;
        this.vy += (w * w * (tby - this.y) - 2 * w * this.vy) * h; this.y += this.vy * h;
        this.vz += (w * w * (bz - this.z) - 2 * w * this.vz) * h; this.z += this.vz * h;
        this.thudV += (-0.5 * this.thud - 0.55 * this.thudV) * h; this.thud += this.thudV * h;
      }
      const KZ = Math.min(1, K * 1.5);
      if (ev){
        if (ev.punch > 0){ this.kickT = Math.max(this.kickT, ev.punch * KZ); this.fw = Math.min(1, this.fw + ev.punch * 9); this.fx = ev.fx; this.fy = ev.fy; }
        if (ev.ko){ this.ko = 1; this.koX = ev.koX; this.koY = ev.koY; this.koDir = rnd() < 0.5 ? -1 : 1; }
        if (ev.thud){ this.thudV += 2.6 * ev.thud * K; }
      }
      this.kick += (this.kickT - this.kick) * Math.min(1, 0.55 * dt); this.kickT *= Math.pow(0.84, dt);
      this.fw *= Math.pow(0.9, dt);
      if (this.ko > 0 && !((match.hitstop || 0) > 0 && match.phase === "ko")) this.ko = Math.max(0, this.ko - 0.016 * dt);
      const koE = this.ko * this.ko * (3 - 2 * this.ko);
      let z = this.z + this.kick + 0.28 * koE * KZ;
      let x = this.x + (this.fx - this.x) * 0.1 * this.fw + (this.koX - this.x) * 0.55 * koE * KZ;
      let y = this.y + (this.fy - this.y) * 0.06 * this.fw + (this.koY - this.y) * 0.4 * koE * KZ;
      // sacudida orgánica (traslación + micro-rotación) a partir de la intensidad de la simulación
      const amp = (match.shake || 0) * K, t = this.t;
      const ox = amp * 0.64 * noise(t, 1.9, 3.7, 6.1), oy = amp * 0.5 * noise(t + 31, 2.3, 4.1, 5.3) + this.thud * 6;
      let rot = amp * 0.0018 * noise(t + 77, 1.3, 2.9, 4.7) + 0.032 * koE * this.koDir * K;
      if (K <= 0) rot = 0;
      z *= 1 + Math.abs(rot) * 1.75;      // sobre-escaneo: la rotación nunca deja ver bordes vacíos
      z = Math.max(1, z);
      const half = W / (2 * z), halfH = H / (2 * z);
      x = Math.min(Math.max(x, Math.min(bx, half)), Math.max(bx, W - half));
      y = Math.max(Math.min(by, halfH), Math.min(y, H - halfH));
      return { x, y, zoom: z, rot, ox, oy };
    }
  }

  // ------------------------------------------------------------------ EFECTOS ESPECIALES DE PANTALLA
  class Screen {
    constructor(overlay, quality){
      textures(); this.q = quality;
      this.vig = new PIXI.Sprite(TEX.vignette); this.vig.alpha = 0.32;
      this.edge = new PIXI.Sprite(TEX.edgeGlow); this.edge.blendMode = "add"; this.edge.visible = false;
      this.speed = new PIXI.Sprite(TEX.speed); this.speed.anchor.set(0.5); this.speed.blendMode = "add"; this.speed.visible = false;
      this.holy = new PIXI.Sprite(TEX.glow); this.holy.anchor.set(0.5); this.holy.blendMode = "add"; this.holy.visible = false;
      this.barT = new PIXI.Sprite(PIXI.Texture.WHITE); this.barB = new PIXI.Sprite(PIXI.Texture.WHITE); this.barT.tint = this.barB.tint = 0x000000;
      overlay.addChildAt(this.vig, 0); overlay.addChild(this.holy, this.speed, this.edge, this.barT, this.barB);
      this.bar = 0; this.impN = 0; this.edgeA = 0; this.edgeC = 0xff2a3c; this.koBurst = 0; this.koPt = { x: 0, y: 0 };
      this.cmf = null; this.pt = new PIXI.Point(); this.t = 0;
      try { if (PIXI.ColorMatrixFilter){ this.cmf = new PIXI.ColorMatrixFilter(); this.cmf.negative(false); } } catch (e){ this.cmf = null; }
    }
    update(match, world, vw, vh, dt, K, ev){
      this.t += dt;
      const c = match.cinematic, frz = (match.superFreeze || 0) > 0;
      // viñeta: base noir + tinte de súper/oculto + pulso carmesí con vida crítica (<25%)
      let va = 0.3, vt = 0x000000;
      if (c){ va = 0.62; vt = c.kind === "hidden" ? 0x2a1c00 : (c.actor === 0 ? 0x3a0006 : 0x2a1600); }
      if (match.phase === "fight"){ const F = match.fighters, low = Math.min(F[0].hp / F[0].maxHp, F[1].hp / F[1].maxHp);
        if (low > 0 && low < 0.25 && !c){ va = 0.38 + 0.15 * (0.5 + 0.5 * Math.sin(this.t * 0.13)); vt = 0x3a0006; } }
      const V = this.vig; V.width = vw * 1.04; V.height = vh * 1.04; V.x = -vw * 0.02; V.y = -vh * 0.02;
      V.alpha += (va - V.alpha) * Math.min(1, 0.15 * dt); V.tint = vt;
      // destello de borde en contragolpes / remates ×3 / rotura de guardia / K.O.
      if (ev && ev.edgeAmp > 0 && K > 0){ this.edgeA = Math.max(this.edgeA, ev.edgeAmp * Math.max(0.5, K)); this.edgeC = ev.edgeCol; }
      if (this.edgeA > 0.01){
        const E = this.edge; E.visible = true; E.width = vw; E.height = vh; E.x = 0; E.y = 0; E.tint = this.edgeC; E.alpha = Math.min(0.85, this.edgeA);
        this.edgeA *= Math.pow(0.86, dt);
      } else { this.edge.visible = false; this.edgeA = 0; }
      // franjas de cine (entran y salen con la cinemática de súper/oculto/agarre)
      const bt = c ? vh * 0.085 : 0; this.bar += (bt - this.bar) * Math.min(1, 0.2 * dt);
      const bh = this.bar < 0.5 ? 0 : this.bar; this.barT.visible = this.barB.visible = bh > 0;
      if (bh > 0){ this.barT.width = this.barB.width = vw; this.barT.height = this.barB.height = bh; this.barT.y = 0; this.barB.y = vh - bh; }
      // punto de pantalla del foco (ejecutante o K.O.)
      if (ev && ev.ko){ this.koBurst = 1; this.koPt.x = ev.koX; this.koPt.y = ev.koY; }
      if (this.koBurst > 0) this.koBurst = Math.max(0, this.koBurst - 0.032 * dt);
      let sx = vw / 2, sy = vh / 2;
      if (c){ const a = match.fighters[c.actor]; this.pt.set(a.x, a.y - 80); const g = world.toGlobal(this.pt, this.pt); sx = g.x; sy = g.y; }
      else if (this.koBurst > 0){ this.pt.set(this.koPt.x, this.koPt.y); const g = world.toGlobal(this.pt, this.pt); sx = g.x; sy = g.y; }
      // líneas de velocidad radiales durante el congelamiento del súper/oculto o el impacto de K.O.
      const S = this.speed, son = !!((c && frz && c.kind !== "grab") || this.koBurst > 0.15);
      S.visible = son && K > 0;
      if (S.visible){ const d = Math.hypot(vw, vh) * 1.25; S.width = S.height = d; S.x = sx; S.y = sy;
        if ((this.t | 0) % 2 === 0) S.rotation = rnd() * TAU;
        if (c){ S.tint = c.kind === "hidden" ? 0xfff1b0 : (c.actor === 0 ? 0xff5a66 : 0xffc44d); S.alpha = 0.28 * Math.max(0.5, K); }
        else { S.tint = 0xff3b4e; S.alpha = 0.34 * this.koBurst * Math.max(0.5, K); }
      }
      // halo celestial del Arcano Oculto
      const Hh = this.holy, hon = !!(c && c.kind === "hidden");
      Hh.visible = hon; if (hon){ const d = Math.max(vw, vh) * (0.92 + 0.08 * Math.sin(this.t * 0.2)); Hh.width = Hh.height = d; Hh.x = sx; Hh.y = sy; Hh.tint = 0xfff1b0; Hh.alpha = 0.34; }
      // impact frames: negativo de 2-3 cuadros en súpers y K.O. (solo con destellos normales y efectos completos)
      if (ev && ev.impact && K >= 0.9 && this.q !== "simple" && this.cmf){ this.impN = ev.impact >= 2 ? 3 : 2; }
      if (this.impN > 0){ world.filters = [this.cmf]; this.impN--; }
      else if (world.filters && world.filters.length) world.filters = null;
    }
    destroy(world){ if (world && world.filters) world.filters = null; }
  }

  global.PGFx = { Particles, Director, Camera, Screen, textures, resolveImpactProfile };
})(window);
