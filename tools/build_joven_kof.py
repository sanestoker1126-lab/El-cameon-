#!/usr/bin/env python3
"""JOVEN ELEGANTE — personaje NUEVO (entrega del usuario 2026-12-03). Idempotente.
Uso (desde legend-of-presos/):  python3 -I tools/build_joven_kof.py [--check]

Entrega: dos ZIP, archivados tal cual (con su SHA-256) en sources/entregas_2026-12-03/:
 - joven_kof_atlas_2.zip = LA FUENTE: joven_kof_atlas.png (8 x 31 celdas de 424x234) + joven_kof_atlas.json (31 animaciones
   con nombre, fps y etiqueta en español; pivote = pie en (212, 228); mira a la DERECHA) + una copia con etiquetas.
 - joven_kof_atlas.zip = los mismos 193 cuadros sueltos (frames/; revisado el 2026-12-03: idénticos píxel a píxel a las
   celdas del atlas), GIFs de vista previa y las 8 hojas originales. Solo se archiva.
Nombre: el JSON dice "Joven elegante (KOF style)". El usuario no le dio otro: entra como PROVISIONAL (`provisional: true` en
el roster: se puede elegir, pero no sale como rival automático). TODO: VERIFICAR nombre, ficha y lugar en la historia.

Qué hace:
 - Atlas: el de la entrega mide 3392x7254 (24.6 MP, ~98 MB de memoria de video en el teléfono) y trae 31 animaciones, de las
   que el motor usa 20. Se copian SOLO los cuadros usados, a la resolución de la entrega (sin reescalar ni retocar), en 4
   hojas de celda uniforme agrupadas por tamaño de pose (GROUPS); cada hoja declara su celda y su pivote (= el pie de la
   entrega). Cuadros repetidos se guardan una sola vez.
 - Ajustes técnicos (no cambian el dibujo):
   * damage_fall (caída en el aire): los cuadros 0-2 del derribo se bajan al pie y se centran, porque la física del motor
     ya sube y mueve al luchador (si no, se sumaría dos veces el vuelo y la caja de daño quedaría lejos del cuerpo).
   * Bola eléctrica: en los cuadros 5 y 6 la bola se corta delante de la mano (CUT, con 8 px de degradado) y pasa a ser un
     PROYECTIL de verdad: assets/fx/joven_kof_fx.webp (la bola del cuadro 5 y la cabeza del rayo del cuadro 6, alternando)
     + entradas joven_kof_fx / joven_kof_bola en data/fx_library.json. Sale donde la dibuja el cuadro 5.
 - Golpes: tiempos de las clases de data/normals.json (normales) y data/frame_data.json (especiales), con las mismas
   fórmulas que tools/build_personaje_complementario.py y tools/build_frame_data.py: DISEÑO, igual que el resto del elenco.
   Cajas MEDIDAS del sprite en los cuadros de impacto (mismo método que build_personaje_complementario.py / Don Garravas).
   Nombres = las etiquetas en español de la entrega (sin "Especial:", "Súper:" ni "de pie").
 - Chispa de impacto de la bola: azul_explosion (arte que YA estaba en el juego, librería electrico_azul): la entrega no trae
   estallido propio. TODO: VERIFICAR con el usuario.
 - 2026-12-13: walk_back (caminar atrás), backdash (paso atrás), guard_stand (guardia de pie), hit_crouch (golpe recibido
   agachado = clip hurt_crouch), intro (entrada del primer round) y low_LP (abajo + Puño) ya tienen estado en el motor.
   Sin usar: crouch, crouch_idle (la guardia agachada ya lo cubre), taunt y defeat (el motor no tiene burla ni pose de derrota). Sin puño aéreo (la entrega no lo trae). La barrida (crouch_HK) es especial (atrás-abajo + Patada)
   porque el motor no tiene normales agachado.
 - Alta al final de data/roster.json y data/offline_assets.json regenerado (misma regla que integrar_entregas_20261106.py).
"""
import hashlib, io, json, math, os, sys, zipfile
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TOOL = "tools/build_joven_kof.py"
CID, NAME = "joven_kof", "Joven elegante"
SRC_DIR = os.path.join(ROOT, "sources/entregas_2026-12-03")
SRC_ATLAS = ("joven_kof_atlas_2.zip", "e91ed8e13a8a7c06377f1ac4e563adeec3e096326b7e3787b40a426a12ed4063")
SRC_FRAMES = ("joven_kof_atlas.zip", "32e463d9d50745e39a892790d1811bc48e3964055b63294430762a44707b5bab")
DST = os.path.join(ROOT, "assets/combat", CID)
FX_PAGE, FX_LIB_ID, FX_ANIM = "assets/fx/joven_kof_fx.webp", "joven_kof_fx", "joven_kof_bola"
THR, TARGET_H, MARGIN, MAXSIDE = 40, 150, 2, 4096   # alfa de silueta; alto lógico del idle; margen de celda; lado máx. de hoja
CHECK = "--check" in sys.argv


def F(anim, *idx, t=""): return [(anim, i, t) for i in idx]
def R(a, b): return range(a, b + 1)


# clip -> (cuadros [(animación de la entrega, índice, ajuste)], fps, banderas). fps = los de la entrega salvo donde se anota.
CLIPS = {
    "idle":          (F("idle", *R(0, 7)), 10, {"loop": True}),
    "walk":          (F("walk_forward", *R(0, 7)), 12, {"loop": True}),
    "run":           (F("run", *R(0, 7)), 14, {"loop": True}),
    "crouch_guard":  (F("guard_crouch", 0, 1, 2), 14, {"loop": False, "hold": True}),
    # sin el cuadro 0 (agachado para saltar) ni los de aterrizaje: el clip se reinicia al despegar y dura todo el vuelo
    "jump_mobility": (F("jump_neutral", 1, 2, 3, 4), 10, {"loop": False, "hold": True}),
    "hurt":          (F("hit_stand", 0, 1, 2), 14, {"hold": True}),
    "damage_fall":   (F("knockdown", 0, 1, 2, t="aire"), 12, {"loop": False, "hold": True}),
    "down":          (F("knockdown", 6), 10, {"hold": True, "lying": True}),
    "ko_fall":       (F("knockdown", *R(0, 6)), 12, {"loop": False, "hold": True}),
    # la levantada dura lo que este clip (motor): 5 cuadros a 16 fps = 19 frames, como el resto del elenco
    "recovery_pose": (F("get_up", *R(1, 5)), 16, {"loop": False}),
    "victory_pose":  (F("win_pose", *R(0, 7)), 10, {"loop": False, "hold": True}),
    "dizzy":         (F("dizzy", *R(0, 5)), 8, {"loop": True}),
    "front_grab":    (F("throw", *R(1, 6)), 12, {"loop": False}),
    "atk_lp":        (F("stand_LP", *R(1, 5)), 18, {"loop": False}),
    "atk_hp":        (F("stand_HP", *R(0, 6)), 16, {"loop": False}),
    "atk_lk":        (F("stand_LK", *R(0, 5)), 18, {"loop": False}),
    "atk_hk":        (F("stand_HK", *R(0, 7)), 16, {"loop": False}),
    "atk_jk":        (F("jump_kick", *R(0, 5)), 14, {"loop": False}),
    "atk_sweep":     (F("crouch_HK", *R(0, 6)), 16, {"loop": False}),
    "atk_proj":      (F("special_projectile", *R(0, 4)) + F("special_projectile", 5, 6, t="sin_bola"), 14, {"loop": False}),
    "atk_upper":     (F("special_uppercut", *R(0, 7)), 14, {"loop": False}),
    "atk_rush":      (F("special_rush", *R(0, 7)), 16, {"loop": False}),
    "atk_super":     (F("super_move", *R(0, 7)), 12, {"loop": False}),
    # 2026-12-13: animaciones de la entrega que ahora tienen estado en el motor (antes "sin usar")
    "walk_back":     (F("walk_back", *R(0, 7)), 12, {"loop": True}),
    "backdash":      (F("backdash", *R(0, 5)), 14, {"loop": False, "hold": True}),
    "guard_stand":   (F("guard_stand", 0, 1, 2), 14, {"loop": False, "hold": True}),
    "hurt_crouch":   (F("hit_crouch", 0, 1, 2), 14, {"loop": False, "hold": True}),
    "intro":         (F("intro", *R(0, 6)), 10, {"loop": False, "hold": True}),
    "atk_low_lp":    (F("low_LP", *R(0, 4)), 18, {"loop": False}),
}
GROUPS = {   # hoja -> clips. Celda = la pose más grande del grupo (así ninguna hoja carga celdas de 424x234 vacías)
    "base":   ["idle", "walk", "crouch_guard", "jump_mobility", "hurt", "dizzy", "victory_pose",
               "walk_back", "backdash", "guard_stand", "hurt_crouch", "intro"],
    "suelo":  ["damage_fall", "down", "ko_fall", "recovery_pose"],
    "golpes": ["atk_lp", "atk_hp", "atk_lk", "atk_hk", "atk_jk", "front_grab", "atk_upper", "atk_proj", "atk_low_lp"],
    "largos": ["run", "atk_sweep", "atk_rush", "atk_super"],
}
# bola eléctrica: x (relativa al pie) donde se corta delante de la mano. MEDIDO a ojo con zoom 4x (2026-12-03): dedos del
# guante hasta x=86 en el cuadro 5; mano translúcida hasta x=80 en el cuadro 6.
CUT, FADE = {5: 90, 6: 86}, 8
BALL_B_FROM = 140    # cuadro 6: de aquí en adelante es la cabeza del rayo (2do cuadro de la animación del proyectil)

SP = ["bola_electrica", "uppercut_electrico", "embestida_electrica", "barrida", "golpe_relampago"]
SUPER = "golpe_relampago"
NAME_SRC = "entrega del usuario 2026-12-03 (label_es de joven_kof_atlas.json)"
CINE_SUPER = {"kind": "super", "zoom": 1.85, "freeze": 46, "dur": 74}     # el mismo de los súper del elenco
# move -> diseño. "cls" = clase de data/normals.json; "fd" = clase de data/frame_data.json; "hit" = índices del clip con el
# impacto; "mode" = cómo se mide la caja ("" = lo que sobresale del frente del idle, a lo sumo 30 % del alto; "fx" = todo lo
# que sobresale del idle; "alto" = del centro al frente, mitad de arriba del cuadro: el puño que sube del uppercut). Embestida y
# barrida pegan solo en su cuadro de máxima extensión (en el siguiente el brazo/la pierna ya regresa y la caja quedaría en el aire).
MOVES = {
    "punch":       {"clip": "atk_lp", "cls": "jab", "hit": [2, 2], "mode": "", "damage": 12, "guardType": "high",
                    "label": "stand_LP", "cancelInto": ["kick", "heavy_punch", "heavy_kick"] + SP},
    "kick":        {"clip": "atk_lk", "cls": "kick", "hit": [3, 3], "mode": "", "damage": 16, "guardType": "high",
                    "label": "stand_LK", "cancelInto": ["heavy_kick"] + SP},
    "heavy_punch": {"clip": "atk_hp", "cls": "fuerte", "hit": [4, 5], "mode": "", "guardType": "high",
                    "label": "stand_HP", "cancelInto": SP},
    "heavy_kick":  {"clip": "atk_hk", "cls": "patada_fuerte", "hit": [3, 4], "mode": "", "guardType": "high",
                    "label": "stand_HK", "cancelInto": SP},
    # 2026-12-13: abajo + P = "Puño débil bajo" (low_LP). Es un puño en postura baja, NO agachado (se ve de pie): sin caja baja.
    "c_punch":     {"clip": "atk_low_lp", "cls": "jab", "hit": [2, 3], "mode": "", "damage": 10, "guardType": "high",
                    "label": "low_LP", "cancelInto": ["kick", "heavy_punch", "heavy_kick"] + SP},
    "j_kick":      {"clip": "atk_jk", "cls": "aire_k", "hit": [3, 4], "mode": "", "damage": 14, "guardType": "overhead", "air": True,
                    "label": "jump_kick", "extra": {"hitstun": 15, "blockstun": 10, "hitstop": 6, "pushHit": 3, "pushBlock": 3}},
    "bola_electrica":      {"clip": "atk_proj", "fd": "proyectil", "hit": [5, 5], "guardType": "high", "label": "special_projectile",
                            "raw": {"damage": 20, "hitstun": 16, "blockstun": 12, "hitstop": 8, "pushHit": 5, "pushBlock": 3,
                                    "special": True, "meterCost": 0, "hitFrames": [], "cancelInto": [SUPER]}},
    "uppercut_electrico":  {"clip": "atk_upper", "fd": "especial_lanzador", "hit": [3, 5], "mode": "alto", "guardType": "high",
                            "label": "special_uppercut",
                            "raw": {"damage": 26, "hitstun": 18, "hitstop": 8, "pushHit": 3, "pushBlock": 3, "pushY": -11,
                                    "launcher": True, "special": True, "meterCost": 0, "invuln": True, "invulnFrames": 8,
                                    "cancelInto": [SUPER]}},
    "embestida_electrica": {"clip": "atk_rush", "fd": "especial", "hit": [3, 3], "mode": "fx", "guardType": "high",
                            "label": "special_rush",
                            "raw": {"damage": 22, "hitstop": 9, "pushHit": 6, "pushBlock": 4, "special": True, "meterCost": 0,
                                    "cancelInto": [SUPER]}},
    "barrida":             {"clip": "atk_sweep", "fd": "especial_bajo", "hit": [3, 3], "mode": "fx", "guardType": "low",
                            "label": "crouch_HK",
                            "raw": {"damage": 18, "hitstun": 18, "hitstop": 8, "pushHit": 4, "pushBlock": 3, "pushY": -4,
                                    "knockdown": True, "special": True, "meterCost": 0}},   # sin cancelar a súper: derriba y el
                            # súper ya no le pega al rival tendido (tools/qa_20261106/combo_audit.cjs: barrida ⇒ súper = 0 golpes)
    "golpe_relampago":     {"clip": "atk_super", "fd": "super", "hit": [4, 6], "mode": "fx", "guardType": "high",
                            "label": "super_move",
                            "raw": {"damage": 55, "hitstop": 14, "pushHit": 8, "pushBlock": 3, "super": True, "meterCost": 100,
                                    "invuln": True, "invulnFrames": 22, "cinematic": CINE_SUPER}},
}
THROW = {"type": "throw", "clip": "front_grab", "range": 70, "damage": 30, "tossX": 8, "tossY": -10, "tossFrame": 4,
         "hitstop": 10, "label": "throw"}     # tossFrame 4 = throw[5] (brazo adelante, suelta); hold = MEDIDO (mano)
PROJ = {"speed": 8, "life": 85, "damage": 20, "hitstun": 16, "blockstun": 12, "hitstop": 8, "pushHit": 5, "pushBlock": 3,
        "chipDamage": 2, "guardType": "high", "kind": "energy", "hitAnim": "azul_explosion"}
INPUTS = {"grounded": {"punch": "punch", "kick": "kick"}, "air": {"kick": "j_kick"},
          "forward": {"punch": "heavy_punch", "kick": "heavy_kick"},
          "crouch": {"punch": "c_punch"},
          "specials": [{"motion": "qcf", "button": "punch", "move": "bola_electrica"},
                       {"motion": "dp", "button": "punch", "move": "uppercut_electrico"},
                       {"motion": "qcf", "button": "kick", "move": "embestida_electrica"},
                       {"motion": "qcb", "button": "kick", "move": "barrida"}],
          "supers": [{"motion": "qcf2", "button": "punch", "move": SUPER}], "hidden": []}
STYLE = {"walk": 2.6, "run": 4.6, "jumpNormal": -15, "jumpHigh": -18.5, "airMove": 1.9}   # = data/config.json physics
ALTO = 0.55          # modo "alto": fracción de arriba del cuadro que cubre la caja


def sha256b(b): return hashlib.sha256(b).hexdigest()
def bbox(a, thr=THR):
    m = a[..., 3] > thr; ys = np.nonzero(m.any(1))[0]; xs = np.nonzero(m.any(0))[0]
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(ys) else None


def load_source():
    for name, sha in (SRC_ATLAS, SRC_FRAMES):
        p = os.path.join(SRC_DIR, name)
        if not os.path.exists(p): sys.exit("falta la fuente %s (cópiala ahí: sha256 %s)" % (p, sha))
        if sha256b(open(p, "rb").read()) != sha: sys.exit("%s no coincide con su SHA-256" % name)
    with zipfile.ZipFile(os.path.join(SRC_DIR, SRC_ATLAS[0])) as z:
        meta = json.loads(z.read("joven_kof_atlas.json")); atlas = Image.open(io.BytesIO(z.read("joven_kof_atlas.png"))).convert("RGBA")
    return meta, np.array(atlas)


def shift(a, dx, dy):
    out = np.zeros_like(a); H, W = a.shape[:2]
    out[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)] = a[max(0, -dy):H - max(0, dy), max(0, -dx):W - max(0, dx)]
    if int((out[..., 3] > 0).sum()) != int((a[..., 3] > 0).sum()): sys.exit("el ajuste recortaría el dibujo")
    return out


def ramp(W, x0, up):
    """peso por columna: 0 antes de x0, sube a 1 en FADE px (up=True) — o al revés (up=False)"""
    t = np.clip((np.arange(W) - x0) / FADE, 0, 1)
    return t if up else 1 - t


def build():
    meta, SRC = load_source()
    CW, CH = meta["cell_width"], meta["cell_height"]; PX, PY = meta["pivot_px"]
    an = {a["name"]: a for a in meta["animations"]}
    if meta.get("facing") != "right": sys.exit("la entrega ya no mira a la derecha")

    def cell(anim, i):
        f = an[anim]["frames"][i]
        if (f["w"], f["h"]) != (CW, CH): sys.exit("celda de tamaño distinto en %s[%d]" % (anim, i))
        return SRC[f["y"]:f["y"] + CH, f["x"]:f["x"] + CW].astype(np.float64)

    IMG = {}
    for frs, _, _ in CLIPS.values():
        for k in frs:
            if k in IMG: continue
            anim, i, t = k; a = cell(anim, i)
            if t == "aire":          # al pie y centrado (ver docstring)
                b = bbox(a); a = shift(a, int(PX - round((b[0] + b[2]) / 2)), int(PY - b[3]))
            elif t == "sin_bola":    # la bola sale como proyectil: se borra delante de la mano
                a[..., 3] *= ramp(CW, PX + CUT[i] - FADE, False)[None, :]
            elif t: sys.exit("ajuste desconocido " + t)
            IMG[k] = np.clip(np.round(a), 0, 255).astype(np.uint8)

    # ---- hojas: celda uniforme por grupo, pivote = pie de la entrega
    sheets, where, atl = {}, {}, {}
    for g, cl in GROUPS.items():
        keys = []
        for c in cl:
            for k in CLIPS[c][0]:
                if k not in keys: keys.append(k)
        bs = [bbox(IMG[k], 0) for k in keys]
        L = PX - min(b[0] for b in bs) + MARGIN; Rr = max(b[2] for b in bs) - PX + MARGIN
        T = PY - min(b[1] for b in bs) + MARGIN; B = max(0, max(b[3] for b in bs) - PY) + MARGIN
        if PX - L < 0 or PX + Rr > CW or PY - T < 0 or PY + B > CH: sys.exit("la celda de %s se sale de la de la entrega" % g)
        cw, ch = L + Rr, T + B
        uniq, index = [], {}
        for k in keys:
            crop = IMG[k][PY - T:PY + B, PX - L:PX + Rr]; h = sha256b(crop.tobytes())
            if h not in index: index[h] = len(uniq); uniq.append(crop)
            where[k + (g,)] = index[h]
        n = len(uniq); cols = max(1, min(n, MAXSIDE // cw, int(round(math.sqrt(n * ch / cw)))))
        rows = (n + cols - 1) // cols
        if cols * cw > MAXSIDE or rows * ch > MAXSIDE: sys.exit("la hoja %s pasa de %d px" % (g, MAXSIDE))
        sheet = np.zeros((rows * ch, cols * cw, 4), np.uint8)
        for j, crop in enumerate(uniq): sheet[(j // cols) * ch:(j // cols + 1) * ch, (j % cols) * cw:(j % cols + 1) * cw] = crop
        sheets[g] = Image.fromarray(sheet, "RGBA")
        atl[g] = {"file": "%s_%s.png" % (CID, g), "columns": cols, "rows": rows, "cell": {"w": cw, "h": ch},
                  "anchor": {"x": round(L / cw, 6), "y": round(T / ch, 6)}, "_LT": (L, T), "_n": n}
    clips = {}
    for g, cl in GROUPS.items():
        for c in cl:
            frs, fps, flags = CLIPS[c]; d = {"atlas": g, "fps": fps}; d.update(flags)
            d["frames"] = [where[k + (g,)] for k in frs]
            d["_src"] = ["%s[%d]%s" % (a, i, " " + t if t else "") for a, i, t in frs]; clips[c] = d
    clips = {c: clips[c] for c in CLIPS}

    idle0 = CLIPS["idle"][0][0]; ib = bbox(IMG[idle0]); body_h = ib[3] - ib[1]; rs = round(TARGET_H / body_h, 4)
    REACH = max(8, int(round(0.30 * body_h))); MAXH = int(round(0.40 * body_h))
    NORM = json.load(open(os.path.join(ROOT, "data/normals.json"), encoding="utf-8"))
    FD = json.load(open(os.path.join(ROOT, "data/frame_data.json"), encoding="utf-8")); pad = NORM.get("hitboxPad", 4); warn = []

    def measure(clip, hit, mode):
        frs = CLIPS[clip][0]; boxes = []
        for lf in range(hit[0], hit[1] + 1):
            a = IMG[frs[lf]]; b = bbox(a); m = a[..., 3] > THR
            if mode == "alto": x0, y0, x1, y1 = PX, b[1], b[2], min(b[3], b[1] + int(round(ALTO * body_h)))
            else:
                xt = ib[2] if mode == "fx" else max(ib[2], b[2] - REACH); sub = m[b[1]:b[3], xt:b[2]]; ys, xs = np.nonzero(sub)
                if not len(ys):
                    warn.append("%s[%d]: no sobresale del idle; caja = franja frontal de %d px" % (clip, lf, REACH))
                    xt = b[2] - REACH; sub = m[b[1]:b[3], xt:b[2]]; ys, xs = np.nonzero(sub)
                ys = ys + b[1]; xs = xs + xt
                if ys.max() - ys.min() + 1 > MAXH:
                    tip = np.nonzero(m[b[1]:b[3], b[2] - 1])[0] + b[1]; cy = tip.mean(); keep = np.abs(ys - cy) <= MAXH / 2; ys, xs = ys[keep], xs[keep]
                x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
            boxes.append(((x0 - PX) * rs, (y0 - PY) * rs, (x1 - PX) * rs, (y1 - PY) * rs))
        x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes); x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
        hb = {"x": int(math.floor(x0)) - pad, "y": int(math.floor(y0)) - pad, "w": int(math.ceil(x1 - x0)) + 2 * pad, "h": int(math.ceil(y1 - y0)) + 2 * pad}
        if hb["h"] < 20: d = 20 - hb["h"]; hb["y"] -= d // 2; hb["h"] = 20
        if hb["w"] < 16: hb["w"] = 16
        return hb

    def label(anim):
        s = an[anim]["label_es"]
        for p in ("Especial: ", "Súper: "): s = s.replace(p, "")
        return s.replace(" de pie", "")[:1].upper() + s.replace(" de pie", "")[1:]

    moves = {}
    for name, ms in MOVES.items():
        n = len(CLIPS[ms["clip"]][0]); a0, a1 = ms["hit"]; mv = {}
        if a1 >= n: sys.exit("%s: impacto fuera del clip" % name)
        if ms.get("cls"):      # normal: como tools/build_personaje_complementario.py
            K = NORM["classes"][ms["cls"]]; mv["frames"] = {"startup": K["startup"], "active": K["active"], "recovery": K["recovery"]}
            if "advHit" in K:
                mv["hitstun"] = K["advHit"] + K["active"] - 1 + K["recovery"]; mv["blockstun"] = K["advBlock"] + K["active"] - 1 + K["recovery"]
                mv["cancelFrames"] = [K["startup"] + 1, K["startup"] + K["active"] + 2]
            for kk in ("hitstop", "pushHit", "pushBlock"):
                if K.get(kk) is not None: mv[kk] = K[kk]
            mv["damage"] = ms.get("damage", K.get("damage")); mv["pushY"] = 0
            if ms.get("air"): mv["air"] = True; mv.pop("cancelFrames", None)
            else: mv["cancelInto"] = ms["cancelInto"]
            mv.update(ms.get("extra", {})); cls = "normal:" + ms["cls"]
        else:                  # especial: mismas fórmulas que tools/build_frame_data.py (golpe único)
            C = FD["classes"][ms["fd"]]; raw = json.loads(json.dumps(ms["raw"]))
            S = max(C["startup"], min(C["startup"] + FD["startupExtraMax"], FD["startupPerPose"] * a0))
            A = max(C["active"], a1 - a0 + 1); Rc = max(C["recovery"], n - 1 - a1); left = A + Rc - 1
            mv["frames"] = {"startup": S, "active": A, "recovery": Rc}; mv.update(raw)
            if "advBlock" in C: mv["blockstun"] = max(4, C["advBlock"] + left)
            if "advHit" in C and not (raw.get("launcher") or raw.get("knockdown")): mv["hitstun"] = C["advHit"] + left
            if raw.get("cancelInto"): mv["cancelFrames"] = [S + 1, S + A + (FD.get("projectileCancelExtra", 10) if name == "bola_electrica" else 2)]
            mv.setdefault("pushY", 0); cls = ms["fd"]
        mv.update({"clip": ms["clip"], "activeIdx": [a0, a1], "guardType": ms["guardType"], "name": label(ms["label"]), "nameSrc": NAME_SRC})
        if "mode" in ms:
            mv["hitbox"] = measure(ms["clip"], ms["hit"], ms["mode"])
            mv["_measure"] = "%s: caja medida del sprite en %s%s (modo '%s') + %d px" % (TOOL, ms["clip"], ms["hit"], ms["mode"], pad)
        mv["_timing"] = "%s: clase %s; daño y empuje = DISEÑO (TODO: VERIFICAR jugando)" % (TOOL, cls)
        moves[name] = mv

    # ---- agarre: distancia a la que queda el rival = donde llega la mano en throw[2] (sujeta) — MEDIDO
    hand = bbox(IMG[("throw", 2, "")])[2] - PX
    th = {k: v for k, v in THROW.items() if k != "label"}; th["hold"] = int(round(hand * rs))
    th.update({"name": label(THROW["label"]), "nameSrc": NAME_SRC,
               "_measure": "%s: hold = alcance de la mano en throw[2] (%d px de la entrega)" % (TOOL, hand)})
    moves = dict(list(moves.items())[:5] + [("throw", th)] + list(moves.items())[5:])

    # ---- proyectil: la bola del cuadro 5 (+ la cabeza del rayo del cuadro 6) con su núcleo como ancla
    def ball(i, x_from):
        """cuadro i desde x_from (degradado de FADE px, el complemento exacto del corte del cuerpo) -> recorte, ancla en el
        núcleo blanco, núcleo relativo al pie y caja de lo sólido (alfa > 128) de la bola (desde x=100: sin la estela)"""
        a = cell("special_projectile", i); a[..., 3] *= ramp(CW, x_from, True)[None, :]
        a = np.clip(np.round(a), 0, 255).astype(np.uint8); b = bbox(a, 0); crop = a[b[1]:b[3], b[0]:b[2]]
        x_core = max(x_from, PX + 100)
        core = (a[..., 3] > 200) & (a[..., :3] > 235).all(-1); core[:, :x_core] = False
        ys, xs = np.nonzero(core); cx, cy = xs.mean(), ys.mean()
        solid = a[..., 3] > 128; solid[:, :x_core] = False; ys2, xs2 = np.nonzero(solid)
        return crop, ((cx - b[0]) / (b[2] - b[0]), (cy - b[1]) / (b[3] - b[1])), (cx - PX, cy - PY), \
            (int(xs2.min()), int(ys2.min()), int(xs2.max()) + 1, int(ys2.max()) + 1)
    cA, ancA, coreA, solidA = ball(5, PX + CUT[5] - FADE)
    cB, ancB, _, _ = ball(6, PX + BALL_B_FROM)
    PAD = 2; pw = cA.shape[1] + cB.shape[1] + 3 * PAD; ph = max(cA.shape[0], cB.shape[0]) + 2 * PAD
    page = np.zeros((ph, pw, 4), np.uint8); page[PAD:PAD + cA.shape[0], PAD:PAD + cA.shape[1]] = cA
    xB = 2 * PAD + cA.shape[1]; page[PAD:PAD + cB.shape[0], xB:xB + cB.shape[1]] = cB
    fx_page = Image.fromarray(page, "RGBA")
    fx_frames = {"bola_a": [PAD, PAD, cA.shape[1], cA.shape[0], 1.0, cA.shape[1], cA.shape[0]],
                 "bola_b": [xB, PAD, cB.shape[1], cB.shape[0], 1.0, cB.shape[1], cB.shape[0]]}
    animH = int(round(max(cA.shape[0], cB.shape[0]) * rs))
    fx_anim = {"lib": FX_LIB_ID, "frames": ["bola_a", "bola_b"], "fps": 12, "loop": True, "scales": [rs, rs],
               "anchors": [[round(ancA[0], 4), round(ancA[1], 4)], [round(ancB[0], 4), round(ancB[1], 4)]], "use": "proyectil", "h": animH}
    sp = dict(PROJ); sp.update({"offsetX": int(round(coreA[0] * rs)), "offsetY": int(round(coreA[1] * rs)),
                                "hitbox": {"w": int(round((solidA[2] - solidA[0]) * rs)), "h": int(round((solidA[3] - solidA[1]) * rs))},
                                "anim": FX_ANIM, "animH": animH})
    sp = {k: sp[k] for k in ("speed", "life", "offsetX", "offsetY", "hitbox", "damage", "hitstun", "blockstun", "hitstop", "pushHit",
                             "pushBlock", "chipDamage", "guardType", "kind", "anim", "animH", "hitAnim")}
    moves["bola_electrica"]["spawnFrame"] = 5; moves["bola_electrica"]["spawns"] = sp
    moves["bola_electrica"]["_measure"] = ("%s: sale en el cuadro 5 donde la dibuja la entrega (núcleo en x=%d, y=%d px del pie); caja = lo "
                                           "sólido de la bola (alfa>128, x>100)" % (TOOL, round(coreA[0]), round(coreA[1])))

    b0 = atl["base"]; L0, T0 = b0["_LT"]; i0 = clips["idle"]["frames"][0]; cols0 = b0["columns"]; cw0, ch0 = b0["cell"]["w"], b0["cell"]["h"]
    ox, oy = (i0 % cols0) * cw0 + ib[0] - (PX - L0), (i0 // cols0) * ch0 + ib[1] - (PY - T0)
    head = int(round(0.42 * body_h)); hx = int(round(ox + (ib[2] - ib[0]) / 2 - head / 2))
    for g in atl: atl[g].pop("_LT"); atl[g].pop("_n")
    char = {
        "id": CID, "displayName": NAME,
        "source": "ZIPs del usuario (sources/entregas_2026-12-03/): %s (sha256 %s) = atlas %dx%d de %d celdas %dx%d con 31 animaciones "
                  "nombradas; %s (sha256 %s) = los mismos cuadros sueltos + GIFs + hojas originales. Hojas de aquí = copia de los "
                  "cuadros usados, sin reescalar." % (SRC_ATLAS[0], SRC_ATLAS[1], SRC.shape[1], SRC.shape[0], meta["columns"] * meta["rows"],
                                                     CW, CH, SRC_FRAMES[0], SRC_FRAMES[1]),
        "_generated": "GENERADO por %s: no editar a mano." % TOOL,
        "_frame_data_status": "PROVISIONAL: nombre tomado del JSON de la entrega (\"Joven elegante (KOF style)\"); golpes con las "
                              "etiquetas de la entrega; tiempos = clases del elenco y daños de DISEÑO; cajas MEDIDAS. Sin puño aéreo "
                              "(la entrega no lo trae). TODO: VERIFICAR jugando.",
        "frameSize": dict(b0["cell"]), "anchor": dict(b0["anchor"]),
        "pivot_note": "pie en (%d, %d) de la celda %dx%d según la entrega (pivot_px); cada hoja lo declara en su anchor. Miran a la DERECHA."
                      % (PX, PY, CW, CH),
        "pivotMode": "frame_bottom_center", "renderScale": rs,
        "_renderScaleDoc": "alto del idle %d px -> %d px lógicos (como el resto del elenco)" % (body_h, TARGET_H),
        "atlases": atl, "style": STYLE, "clips": clips, "inputs": INPUTS, "moves": moves,
        "portrait": {"atlas": "base", "frame": i0, "head": [hx, oy, head, head], "body": [ox, oy, ib[2] - ib[0], body_h],
                     "_doc": "%s: body = silueta del idle[0]; head = cuadrado de 0.42 x alto en la parte alta." % TOOL},
    }
    return sheets, fx_page, fx_frames, fx_anim, char, warn


def same_img(path, im):
    if not os.path.exists(path): return None
    old = open(path, "rb").read(); o = Image.open(io.BytesIO(old)).convert("RGBA")
    return old if o.size == im.size and o.tobytes() == im.tobytes() else None


def encode(im, fmt):
    buf = io.BytesIO()
    if fmt == "PNG": im.save(buf, "PNG", optimize=True)
    else: im.save(buf, "WEBP", lossless=True, quality=100, method=6, exact=True)
    return buf.getvalue()


def offline_list(extra):
    out = set(extra)
    for r, _, fs in os.walk(os.path.join(ROOT, "assets")):
        for f in fs:
            rp = os.path.relpath(os.path.join(r, f), ROOT).replace(os.sep, "/")
            if not (rp.startswith("assets/icons/") or rp.endswith(".txt")): out.add(rp)
    return sorted(out)


def main():
    sheets, fx_page, fx_frames, fx_anim, char, warn = build()
    writes, stale = [], []
    files = {}
    for g, im in sheets.items():
        p = os.path.join(DST, char["atlases"][g]["file"]); data = same_img(p, im) or encode(im, "PNG")
        char["atlases"][g]["sha256"] = sha256b(data); files[p] = data
    fxp = os.path.join(ROOT, FX_PAGE); files[fxp] = same_img(fxp, fx_page) or encode(fx_page, "WEBP")
    cj = os.path.join(DST, CID + ".char.json"); files[cj] = (json.dumps(char, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    # librería de FX
    lp = os.path.join(ROOT, "data/fx_library.json"); L = json.loads(open(lp, encoding="utf-8").read())
    L["libs"][FX_LIB_ID] = {"image": FX_PAGE, "runtime": True, "size": [fx_page.width, fx_page.height], "sheet": "entrega_2026-12-03",
                            "source": "sources/entregas_2026-12-03/%s (special_projectile[5] y [6])" % SRC_ATLAS[0], "owner": CID,
                            "confidence": "CONFIRMADO", "evidence": "Bola eléctrica dibujada en la propia hoja del personaje (entrega del usuario "
                            "2026-12-03); recortada por %s." % TOOL, "frames": fx_frames}
    L["anims"][FX_ANIM] = fx_anim
    note = " Entradas %s / %s: %s." % (FX_LIB_ID, FX_ANIM, TOOL)
    if note not in L["_doc"]: L["_doc"] += note
    files[lp] = json.dumps(L, ensure_ascii=False, indent=1).encode("utf-8")
    # roster
    rp = os.path.join(ROOT, "data/roster.json"); rtxt0 = open(rp, encoding="utf-8").read(); RO = json.loads(rtxt0)
    entry = {"id": CID, "name": NAME, "dir": "assets/combat/%s/" % CID, "char": CID + ".char.json", "status": "playable", "provisional": True,
             "origen": "ZIPs del usuario %s + %s (sources/entregas_2026-12-03/); hojas y char.json de %s" % (SRC_ATLAS[0], SRC_FRAMES[0], TOOL),
             "notes": "Personaje NUEVO (2026-12-03), PROVISIONAL: nombre \"Joven elegante\" tomado del JSON de la entrega; falta su nombre, "
                      "ficha y lugar en la historia (TODO: VERIFICAR con el usuario). Se puede elegir; no sale como rival automático. "
                      "Frame-data y daños = DISEÑO. GENERADO por %s: no editar a mano." % TOOL,
             "perfil": {"reo": None, "celda": None, "alias": None, "src": "sin expediente (personaje nuevo)"}}
    lst = RO["characters"]; i = next((k for k, c in enumerate(lst) if c["id"] == CID), None)
    if i is None: lst.append(entry)
    else: lst[i] = entry
    ind = 1 if json.dumps(json.loads(rtxt0), ensure_ascii=False, indent=1) + "\n" == rtxt0 else 2
    files[rp] = (json.dumps(RO, ensure_ascii=False, indent=ind) + "\n").encode("utf-8")
    # archivos de la carpeta del personaje que ya no se usan
    keep = {os.path.basename(p) for p in files if os.path.dirname(p) == DST}
    if os.path.isdir(DST): stale = [f for f in sorted(os.listdir(DST)) if f not in keep]
    # lista offline: lo que habrá en assets/ (misma regla que tools/integrar_entregas_20261106.py)
    op = os.path.join(ROOT, "data/offline_assets.json")
    new_assets = [os.path.relpath(p, ROOT).replace(os.sep, "/") for p in files if os.path.relpath(p, ROOT).startswith("assets/")]
    off = [x for x in offline_list(new_assets) if not (x.startswith("assets/combat/%s/" % CID) and os.path.basename(x) in stale)]
    files[op] = (json.dumps(off, indent=2, ensure_ascii=False) + "\n").encode("utf-8")

    for p, data in files.items():
        old = open(p, "rb").read() if os.path.exists(p) else None
        if p.endswith(".json") and old is not None and p != cj:
            if json.loads(old) == json.loads(data): continue
        elif old == data: continue
        writes.append(p)
    for w in warn: print("AVISO:", w)
    if CHECK:
        ok = not writes and not stale
        print("al día" if ok else "DESACTUALIZADO: " + ", ".join([os.path.relpath(p, ROOT) for p in writes] + stale)); sys.exit(0 if ok else 1)
    os.makedirs(DST, exist_ok=True)
    for p in writes:
        with open(p, "wb") as fh: fh.write(files[p])
    for f in stale: os.remove(os.path.join(DST, f))
    print("%s: %d hojas, %d clips, renderScale %s; escritos %d, quitados %d" % (CID, len(sheets), len(char["clips"]), char["renderScale"], len(writes), len(stale)))
    for g, a in char["atlases"].items():
        im = sheets[g]; print("  hoja %-6s %dx%d (%.2f MP) celda %dx%d, %d cols" % (g, im.width, im.height, im.width * im.height / 1e6, a["cell"]["w"], a["cell"]["h"], a["columns"]))
    for k, m in char["moves"].items():
        print("  %-19s %-10s impacto %-7s caja %s" % (k, m["clip"], m.get("activeIdx"), m.get("hitbox") or m.get("spawns", {}).get("hitbox") or ("hold %s" % m.get("hold"))))


if __name__ == "__main__":
    main()
