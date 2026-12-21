#!/usr/bin/env python3
"""TRES PERSONAJES NUEVOS de la entrega del usuario 2026-12-12 (tercera del día): Marta Tere, Chimuelo y El Dengue. Idempotente.

Uso (desde legend-of-presos/):
    python3 -I tools/build_trio_20261212.py                 # escribe
    python3 -I tools/build_trio_20261212.py --check         # solo verifica (sale con 1 si algo está desactualizado)
    python3 -I tools/build_trio_20261212.py --preview DIR   # además deja en DIR tiras de control (no toca el repo)

Entrega: sources/entregas_2026-12-12c/ (ver su ORIGEN_SHA256.txt; los ZIP se leen sin extraer y se verifica su SHA-256).
Nombres e identidad (del usuario, 2026-12-12): "agregas a la mujer como Marta Tere i al conserge lo agregas como el dengue i
al otro de naranja como chimuelo". Marta Tere es el MISMO diseño que La Tapia (`calavera`); el usuario eligió "Personaje nuevo
aparte": La Tapia no cambia.
    marta_tere  "Marta Tere"  <- Paquete_6_personajes_normalizado.zip: luchadora_calavera (hoja + JSON)
    chimuelo    "Chimuelo"    <- Paquete_6_personajes_normalizado.zip: peleador_naranja (hoja + JSON)
    el_dengue   "El Dengue"   <- Frames_Conserje.zip: 34 PNG sueltos 336x300, SIN JSON. Se arma con la tabla de cuadros de
                                 peleador_naranja (mismos números de cuadro: es la misma lámina de 34 cuadros).
Las tablas (código, cuadros, impacto) de luchadora_calavera y peleador_naranja son idénticas (se comprueba).

LO QUE LA ENTREGA NO TRAE (no se inventa; el motor dibuja la guardia en su lugar, engine/pg_render.js y pg_sim.js
CLIP_FALLBACK): caminar, correr, recibir golpe, caída, tendido, K.O., levantarse, victoria, mareo y agarre. Por eso no hay
clips walk/run/hurt/damage_fall/down/ko_fall/recovery_pose/victory_pose/dizzy/front_grab ni move `throw`. La guardia (18) es
UN solo cuadro: el personaje se ve quieto al caminar y al recibir golpes. TODO: pedir esos cuadros al usuario.
Entran como PROVISIONALES (se pueden elegir; no salen solos como rivales) hasta que tengan esas animaciones.

Golpes: los 17 del JSON, igual que tools/integrar_aabbc_20261212.py (misma lámina, mismos códigos, mismo motor de 2 botones):
    P = A  K = B  adelante+P = C  adelante+K = D  aire P = Aire_B  aire K = Aire_D
    abajo, abajo-adelante, adelante + P = Especial_1 (proyectil, no viaja: pega donde está dibujado el efecto)
    adelante, abajo, abajo-adelante + P = Especial_2 (ascendente, lanza, invencible al salir)
    abajo, abajo-atrás, atrás + K = 2D (barrida, derriba)     dos medias lunas adelante + P = DM (súper)
  2026-12-13: C_cerca "Gancho" = adelante + P pegado al rival (solo hasta donde alcanza su caja medida; ver cerca() en
  tools/integrar_aabbc_20261212.py), 2A "Puño agachado" = abajo + P y 2B "Patada baja" (baja) = abajo + K (caja baja).
  Comandos: la entrega no trae; son los mismos que El Aedillo, Gasu y Omar (TODO: VERIFICAR con el usuario). Nombres de los
  golpes: los del JSON (genéricos; El Dengue no trae JSON y usa los mismos). Sin ranura: CD (repite D). Tiempos =
  clases de data/normals.json y data/frame_data.json (mismas fórmulas); daños = DISEÑO (TODO: VERIFICAR jugando); cajas
  MEDIDAS del sprite en el cuadro de impacto.

Arreglos a la fuente (medidos; ver ESCALA y CHANGELOG 2026-12-12):
 - TAMAÑO POR CUADRO: algunos cuadros vienen dibujados más grandes o más chicos (arranque y ascendente 60-63, patadas 26-27,
   el agachado 16 del Dengue). Cada cuadro se reduce/agranda por 1/ESCALA. ESCALA se midió buscando la cabeza del cuadro 18
   en cada cuadro a varias escalas y giros (correlación normalizada). Solo se corrige donde la medida es confiable (>= 0.80
   en Chimuelo y El Dengue, foto; >= 0.60 en Marta Tere, pixel art) y el cambio pasa de 6 %; "o" = a ojo comparando tiras
   (la medida no era confiable: efecto encima, coleta, trapeador arriba de la cabeza); "v" = con el cuadro vecino. Los que no
   están en la tabla van a x1.
 - PIVOTE: como tools/integrar_aabbc_20261212.py. ATRAS = pie de atrás fijo (puños, especiales, guardia), CABEZA = la cabeza
   donde está en la guardia (patadas y barrida), AIRE = cabeza fija y el 13 con su punto más bajo en el pivote (golpes en
   el aire y salto). El piso de cada cuadro se mide SIN el efecto (fuego, agua, energía; ver efecto()), para que el
   chapoteo o las llamas no cuenten como pie. Miran a la DERECHA.
 - CAJAS DE GOLPE de El Dengue ("arma": trapeador): en la guardia el trapeador ya sale 67 px por delante, y la regla del
   elenco (la caja empieza donde termina la guardia) dejaba su jab sin pegarle a un rival pegado (medido en navegador: a
   50 px no conectaba). Para él el frente de la guardia es el del CUERPO (última columna con >= ARMA_GROSOR del alto;
   medido en la guardia: cuerpo >= 58 px por columna, palo 13-17, cabeza del trapeador 27-40, de 200) y la caja cubre todo
   lo dibujado de ahí hacia adelante (palo incluido).
 - Escala general: la guardia mide SRC_H px en las hojas y renderScale la lleva a TARGET_H px lógicos (como el elenco).
"""
import hashlib, io, json, math, os, sys, zipfile
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from integrar_aabbc_20261212 import bbox, escalar, gris, ncc_max, png_bytes, offline_list, THR, cerca, NORM_HURT  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TOOL = "tools/build_trio_20261212.py"
ENTREGA = "2026-12-12c"
SRC = "sources/entregas_2026-12-12c/"
ZIPS = {"paquete": ("Paquete_6_personajes_normalizado.zip", "6bcf773ac6663a182b023a84062156d53582970b9a41876e450b8f1930fa9a49"),
        "conserje": ("Frames_Conserje.zip", "a2fb957ddce1981774bca4ad046b1d538b7ad598e99eb59f490d724bd49bc9e2")}
TABLA = "peleador_naranja"            # tabla de cuadros para El Dengue (sin JSON propio)
CELDA, PIES_Y = (336, 300), 285
MARGIN, MAXSIDE = 2, 4096
SRC_H, TARGET_H = 200, 150            # alto de la guardia en las hojas de aquí; alto lógico (como el elenco)
PROT_MIN, ALTO = 0.02, 0.55           # mismas reglas de caja que tools/build_peleadora.py
ARMA_GROSOR = 0.25                    # "arma": el frente del cuerpo es la última columna con al menos esta fracción del alto
CAB_FRAC, CAB_GIROS, CAB_MIN = 0.16, (-20, -10, 0, 10, 20), 0.55   # plantilla: parte alta de la guardia; giros; mínimo
CHECK = "--check" in sys.argv
PREVIEW = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None


def efecto_marta(c):
    """energía roja/rosa y morada (la chamarra roja oscura, la piel y la calavera blanca no entran)"""
    r, g, b = (c[..., i].astype(np.int32) for i in range(3))
    return ((r > 180) & (g < 110) & (b > 70)) | ((b > 150) & (g < 120) & (r > 90))


def efecto_chimuelo(c):
    """fuego amarillo/blanco y las costuras brillantes del gi (la piel y el naranja del gi no entran)"""
    r, g = c[..., 0].astype(np.int32), c[..., 1].astype(np.int32)
    return (r > 235) & (g > 165)


def efecto_dengue(c):
    """agua (celeste y blanca) y los hilos del trapeador: el uniforme azul marino no entra. El trapeador en el piso no es pie."""
    g, b = c[..., 1].astype(np.int32), c[..., 2].astype(np.int32)
    return (g > 175) & (b > 195)


# Tamaño de cada cuadro respecto a la guardia (18). (valor, marca): ver docstring. Lo que no está = 1.
ESCALA = {
    "marta_tere": {20: 0.90, 24: (1.0, "o"), 25: 0.88, 26: (1.14, "o"), 27: (1.07, "o"), 29: (1.0, "o"), 41: (1.09, "o"),
                   42: 0.87, 44: (0.78, "o"), 45: (0.78, "o"), 56: 0.90, 58: (0.88, "o"), 60: 0.69, 61: (0.69, "v"),
                   62: (0.70, "o"), 63: (0.69, "o"), 64: 0.78, 65: 0.87, 67: 0.89},
    "chimuelo": {24: 0.90, 26: 1.23, 27: 1.09, 28: 0.89, 29: 0.94, 30: 0.90, 41: 1.10, 44: 0.90, 45: 0.92, 59: 1.12, 60: 0.73,
                 61: (0.90, "o"), 62: (0.90, "o"), 63: 0.70, 64: 0.84, 66: 0.89},
    "el_dengue": {13: 1.07, 16: 0.82, 22: 1.07, 24: 0.93, 25: 1.11, 27: (1.2, "o"), 44: (0.81, "o"), 47: 1.06, 56: 0.94,
                  57: 1.06, 58: 1.13, 59: (1.1, "o"), 60: (0.87, "o"), 61: (0.75, "o"), 63: (0.75, "o"), 64: 0.90, 66: 0.93},
}
PERSONAJES = {
    "marta_tere": {"name": "Marta Tere", "zip": "paquete", "hoja": "luchadora_calavera", "efecto": efecto_marta,
                   "desc": "luchadora de cara de calavera, chamarra roja; energía roja y morada (mismo diseño que La Tapia)"},
    "chimuelo":   {"name": "Chimuelo", "zip": "paquete", "hoja": "peleador_naranja", "efecto": efecto_chimuelo,
                   "desc": "gi naranja luminiscente, descalzo; fuego"},
    "el_dengue":  {"name": "El Dengue", "zip": "conserje", "hoja": None, "efecto": efecto_dengue, "arma": True,
                   "desc": "conserje de overol azul y gorra, pelea con el trapeador; agua"},
}
# clip -> (código de la animación en el JSON, ancla (o {cuadro: ancla}), hoja de aquí, fps, banderas)
CLIPS = {
    "idle":           ("idle", "atras", "base", 10, {"loop": True}),
    "crouch_guard":   ("agachado", "atras", "base", 14, {"loop": False, "hold": True}),
    "jump_mobility":  ("salto", "aire", "base", 10, {"loop": False, "hold": True}),
    "atk_A":          ("A", "atras", "golpes", None, {"loop": False}),
    "atk_B":          ("B", "cabeza", "golpes", None, {"loop": False}),
    "atk_C":          ("C", "atras", "golpes", None, {"loop": False}),
    "atk_D":          ("D", "cabeza", "golpes", None, {"loop": False}),
    "atk_aire_B":     ("Aire_B", "aire", "golpes", None, {"loop": False}),
    "atk_aire_D":     ("Aire_D", "aire", "golpes", None, {"loop": False}),
    "atk_2D":         ("2D", "cabeza", "golpes", None, {"loop": False}),
    "atk_especial1":  ("Especial_1", "atras", "especiales", None, {"loop": False}),
    "atk_especial2":  ("Especial_2", "atras", "especiales", None, {"loop": False}),
    "atk_DM":         ("DM", "atras", "especiales", None, {"loop": False}),
    # 2026-12-13: las 3 animaciones de la lámina que no tenían ranura (golpe de cerca y golpes agachado)
    "atk_C_cerca":    ("C_cerca", "atras+celda", "golpes", None, {"loop": False}),
    "atk_2A":         ("2A", "atras", "golpes", None, {"loop": False}),
    "atk_2B":         ("2B", "cabeza", "golpes", None, {"loop": False}),
}
SP, SUPER = ["proyectil", "ascendente", "barrida"], "impacto_final"
CINE_SUPER = {"kind": "super", "zoom": 1.85, "freeze": 46, "dur": 74}     # el mismo de los súper del elenco
AIRE = {"hitstun": 15, "blockstun": 10, "hitstop": 6, "pushHit": 3, "pushBlock": 3}
MOVES = {   # = tools/integrar_aabbc_20261212.py (misma lámina y mismo motor)
    "punch":       {"clip": "atk_A", "cls": "jab", "damage": 12, "guardType": "high", "cancelInto": ["kick", "heavy_punch", "heavy_kick"] + SP + [SUPER]},
    "kick":        {"clip": "atk_B", "cls": "kick", "damage": 16, "guardType": "high", "cancelInto": ["heavy_kick"] + SP + [SUPER]},
    "heavy_punch": {"clip": "atk_C", "cls": "fuerte", "guardType": "high", "cancelInto": SP + [SUPER]},
    "heavy_kick":  {"clip": "atk_D", "cls": "patada_fuerte", "guardType": "high", "cancelInto": SP + [SUPER]},
    "j_punch":     {"clip": "atk_aire_B", "cls": "aire_p", "damage": 12, "guardType": "overhead", "air": True, "extra": AIRE},
    "j_kick":      {"clip": "atk_aire_D", "cls": "aire_k", "damage": 14, "guardType": "overhead", "air": True, "extra": AIRE},
    "proyectil":   {"clip": "atk_especial1", "fd": "especial", "mode": "fx", "guardType": "high",
                    "raw": {"damage": 22, "hitstop": 9, "pushHit": 6, "pushBlock": 4, "special": True, "meterCost": 0, "cancelInto": [SUPER]}},
    "ascendente":  {"clip": "atk_especial2", "fd": "especial_lanzador", "mode": "alto", "guardType": "high",
                    "raw": {"damage": 26, "hitstun": 18, "hitstop": 8, "pushHit": 3, "pushBlock": 3, "pushY": -11, "launcher": True,
                            "special": True, "meterCost": 0, "invuln": True, "invulnFrames": 8, "cancelInto": [SUPER]}},
    "barrida":     {"clip": "atk_2D", "fd": "especial_bajo", "mode": "", "guardType": "low",
                    "raw": {"damage": 18, "hitstun": 18, "hitstop": 8, "pushHit": 4, "pushBlock": 3, "pushY": -4, "knockdown": True,
                            "special": True, "meterCost": 0}},
    # 2026-12-13 (= tools/integrar_aabbc_20261212.py): Gancho de cerca y golpes agachado
    "close_punch": {"clip": "atk_C_cerca", "cls": "fuerte", "mode": "alto", "guardType": "high", "cancelInto": SP + [SUPER]},
    "c_punch":     {"clip": "atk_2A", "cls": "jab", "damage": 10, "guardType": "high",
                    "cancelInto": ["c_kick", "heavy_punch", "heavy_kick"] + SP + [SUPER], "extra": {"crouch": True}},
    "c_kick":      {"clip": "atk_2B", "cls": "kick", "damage": 14, "guardType": "low", "cancelInto": SP + [SUPER], "extra": {"crouch": True}},
    SUPER:         {"clip": "atk_DM", "fd": "super", "mode": "fx", "guardType": "high",
                    "raw": {"damage": 55, "hitstop": 14, "pushHit": 8, "pushBlock": 3, "super": True, "meterCost": 100,
                            "invuln": True, "invulnFrames": 22, "cinematic": CINE_SUPER}},
}
INPUTS = {"grounded": {"punch": "punch", "kick": "kick"}, "air": {"punch": "j_punch", "kick": "j_kick"},
          "forward": {"punch": "heavy_punch", "kick": "heavy_kick"},
          "forwardClose": {"punch": "close_punch"}, "closeRange": 72, "crouch": {"punch": "c_punch", "kick": "c_kick"},
          "specials": [{"motion": "qcf", "button": "punch", "move": "proyectil"},
                       {"motion": "dp", "button": "punch", "move": "ascendente"},
                       {"motion": "qcb", "button": "kick", "move": "barrida"}],
          "supers": [{"motion": "qcf2", "button": "punch", "move": SUPER}], "hidden": []}
STYLE = {"walk": 2.6, "run": 4.6, "jumpNormal": -15, "jumpHigh": -18.5, "airMove": 1.9}   # = data/config.json physics
NAME_SRC = ("nombre del golpe: JSON de la entrega (%s); comando = el de esa ranura en El Aedillo/Gasu/Omar "
            "(TODO: VERIFICAR con el usuario)" % ENTREGA)


def sha256b(b): return hashlib.sha256(b).hexdigest()


def esc(tabla, k):
    v = tabla.get(k, 1.0); return v[0] if isinstance(v, tuple) else v


def abrir_zip(clave):
    nombre, h = ZIPS[clave]; b = open(os.path.join(ROOT, SRC, nombre), "rb").read()
    if sha256b(b) != h: sys.exit("%s: SHA-256 distinto del archivado" % nombre)
    return zipfile.ZipFile(io.BytesIO(b))


def tabla_de(J):
    return [(a["codigo"], [(f["frame"], f["impacto"]) for f in a["frames"]]) for a in J["animaciones"]]


def fuente(cid, conf, zs):
    """(celdas {cuadro: RGBA 300x336}, JSON con la tabla de animaciones)"""
    zp = zs["paquete"]; JT = json.loads(zp.read(TABLA + "_atlas_animaciones.json"))
    if conf["hoja"]:
        J = json.loads(zp.read(conf["hoja"] + "_atlas_animaciones.json"))
        if tabla_de(J) != tabla_de(JT): sys.exit("%s: su tabla de cuadros ya no es la de %s" % (conf["hoja"], TABLA))
        sh = np.asarray(Image.open(io.BytesIO(zp.read(J["spritesheet"]))).convert("RGBA")); CEL = {}
        for a in J["animaciones"]:
            for f in a["frames"]:
                c = sh[f["y"]:f["y"] + f["h"], f["x"]:f["x"] + f["w"]]
                if f["frame"] in CEL and not np.array_equal(CEL[f["frame"]], c): sys.exit("%s: el cuadro %d cambia entre filas" % (cid, f["frame"]))
                CEL[f["frame"]] = c
    else:
        J = JT; z = zs[conf["zip"]]; CEL = {}
        for n in z.namelist():
            CEL[int(n[len("frame_"):-len(".png")])] = np.asarray(Image.open(io.BytesIO(z.read(n))).convert("RGBA"))
        usados = {f for _, fs in tabla_de(J) for f, _ in fs}
        if set(CEL) != usados: sys.exit("%s: los cuadros sueltos no son los de la tabla" % cid)
    for k, c in CEL.items():
        if c.shape[:2] != (CELDA[1], CELDA[0]): sys.exit("%s: cuadro %d de tamaño inesperado" % (cid, k))
    if (J["celda"]["ancho"], J["celda"]["alto"], J["celda"]["pies_y"]) != CELDA + (PIES_Y,): sys.exit("celda inesperada")
    return CEL, J


def pies(c, banda, efecto):
    """(fila del piso sin efecto, x izq./der. de lo que no es efecto en la franja de abajo, fila más baja con algo)"""
    op = c[..., 3] > THR; cu = op & ~efecto(c)
    filas = np.nonzero(cu.sum(1) >= 3)[0]; bot = int(filas.max())
    xs = np.nonzero(cu[max(0, bot - banda + 1):bot + 1].any(0))[0]
    return bot, int(xs.min()), int(xs.max()) + 1, int(np.nonzero(op.any(1))[0].max())


def construir(cid, conf, zs, NORM, FD):
    CEL, J = fuente(cid, conf, zs); ANI = {a["codigo"]: a for a in J["animaciones"]}; T = ESCALA[cid]; ef = conf["efecto"]
    c18 = CEL[18]; b18 = bbox(c18); H18 = b18[3] - b18[1]; BANDA = max(3, int(round(0.07 * H18)))
    _, x0_18, x1_18, _ = pies(c18, BANDA, ef); D18 = (x1_18 - x0_18) / 2; K = SRC_H / H18
    a18 = c18[..., 3] > THR; top = b18[1]; hh = int(round(CAB_FRAC * H18)); occ = a18[top:top + hh].any(0)
    l = r = int(np.median(np.nonzero(a18[top])[0]))
    while l > 0 and occ[l - 1]: l -= 1
    while r < occ.size - 1 and occ[r + 1]: r += 1
    y0t, x0t = max(0, top - 3), max(0, l - 3); TPL = gris(c18)[y0t:top + hh, x0t:r + 4]
    H18c = (x0t + TPL.shape[1] / 2, y0t + TPL.shape[0] / 2); P18x = x0_18 + D18; CAB, avisos, REAL = {}, [], {}

    def cabeza(fr):
        if fr not in CAB:
            c, s = CEL[fr], esc(T, fr); g = gris(c); b = bbox(c); F = g[:b[1] + int(0.7 * (b[3] - b[1]))]
            t0 = Image.fromarray(np.uint8(np.clip(TPL, 0, 255))); t0 = t0.resize((max(4, round(t0.width * s)), max(4, round(t0.height * s))), Image.LANCZOS)
            best = (-2, None)
            for giro in CAB_GIROS:
                t = np.asarray(t0.rotate(giro, resample=Image.BICUBIC, expand=True, fillcolor=128)).astype(np.float64)
                v, (iy, ix) = ncc_max(F, t)
                if v > best[0]: best = (v, (ix + t.shape[1] / 2, iy + t.shape[0] / 2))
            CAB[fr] = (best[1][0], best[1][1], best[0])
        return CAB[fr]

    def ancla(fr, modo):
        c, s = CEL[fr], esc(T, fr); bot, cx0, _, allb = pies(c, max(3, int(round(BANDA * s))), ef)
        if modo in ("cabeza", "aire"):
            hx, hy, v = cabeza(fr)
            if v < CAB_MIN:
                avisos.append("cuadro %d (%s): cabeza poco clara (%.2f); se usa %s" % (fr, modo, v, "ATRAS" if modo == "cabeza" else "CAJA"))
                REAL[(fr, modo)] = "%s (pedido %s; cabeza poco clara)" % ("atras" if modo == "cabeza" else "caja", modo)
                if modo == "cabeza": return cx0 + D18 * s, bot + 1
                b = bbox(c); return (b[0] + b[2]) / 2, allb + 1
            px = hx + (P18x - H18c[0]) * s
            if modo == "cabeza": return px, bot + 1
            h13 = cabeza(13); off = (pies(CEL[13], BANDA, ef)[3] + 1 - h13[1]) / esc(T, 13)
            return px, hy + off * s
        if modo == "atras": return cx0 + D18 * s, bot + 1
        if modo == "atras+celda": return cx0 + D18 * s, PIES_Y + 1   # conserva la altura dibujada en la celda (brinco del gancho)
        sys.exit("ancla desconocida " + modo)

    seqs, FR = {}, {}
    for clip, (cod, modo, grupo, _, _) in CLIPS.items():
        a = ANI[cod]; fs = a["frames"]; hit = [i for i, f in enumerate(fs) if f["impacto"]]
        if clip.startswith("atk_") and len(hit) != 1: sys.exit("%s %s: %d cuadros de impacto" % (cid, cod, len(hit)))
        keys = []
        for f in fs:
            key = (f["frame"], modo); keys.append(key)
            if key not in FR:
                px, py = ancla(*key); FR[key] = escalar(CEL[f["frame"]], px, py, K / esc(T, f["frame"]))
        seqs[clip] = (keys, hit[0] if hit else None, a)
    # ---- hojas: celda uniforme por grupo; cada cuadro con su pivote en (L, T) de la celda
    sheets, where, atl = {}, {}, {}
    for g in ("base", "golpes", "especiales"):
        keys = []
        for clip, (_, _, grupo, _, _) in CLIPS.items():
            if grupo == g: keys += [q for q in seqs[clip][0] if q not in keys]
        L = max(FR[q][1] for q in keys) + MARGIN; R = max(FR[q][0].shape[1] - FR[q][1] for q in keys) + MARGIN
        Tt = max(FR[q][2] for q in keys) + MARGIN; B = max(0, max(FR[q][0].shape[0] - FR[q][2] for q in keys)) + MARGIN
        cw, ch = L + R, Tt + B; uniq, index = [], {}
        for q in keys:
            o, PX, PY = FR[q]; cell = np.zeros((ch, cw, 4), np.uint8); cell[Tt - PY:Tt - PY + o.shape[0], L - PX:L - PX + o.shape[1]] = o
            h = sha256b(cell.tobytes())
            if h not in index: index[h] = len(uniq); uniq.append(cell)
            where[q + (g,)] = index[h]
        n = len(uniq); cols = max(1, min(n, MAXSIDE // cw, int(round(math.sqrt(n * ch / cw))))); rows = (n + cols - 1) // cols
        if cols * cw > MAXSIDE or rows * ch > MAXSIDE: sys.exit("%s: la hoja %s pasa de %d px" % (cid, g, MAXSIDE))
        sheet = np.zeros((rows * ch, cols * cw, 4), np.uint8)
        for j, cell in enumerate(uniq): sheet[(j // cols) * ch:(j // cols + 1) * ch, (j % cols) * cw:(j % cols + 1) * cw] = cell
        sheets[g] = Image.fromarray(sheet, "RGBA")
        atl[g] = {"file": "%s_%s.png" % (cid, g), "columns": cols, "rows": rows, "cell": {"w": cw, "h": ch},
                  "anchor": {"x": round(L / cw, 6), "y": round(Tt / ch, 6)}, "_LT": (L, Tt)}
    clips = {}
    for clip, (cod, _, g, fps, flags) in CLIPS.items():
        keys, _, a = seqs[clip]; d = {"atlas": g, "fps": fps or a["fps_sugerido"]}; d.update(flags)
        d["frames"] = [where[q + (g,)] for q in keys]
        d["_src"] = ["%d %s" % (q[0], REAL.get(q, q[1])) for q in keys]
        d["_doc"] = "%s: animación %s \"%s\" de la entrega %s." % (TOOL, cod, a["nombre"], ENTREGA); clips[clip] = d

    # ---- golpes: mismo método que tools/integrar_aabbc_20261212.py
    oi, PXi, PYi = FR[(18, "atras")]; ib = bbox(oi); body_h = ib[3] - ib[1]; rs = round(TARGET_H / body_h, 4)
    front = ib[2] - PXi; REACH = max(8, int(round(0.30 * body_h))); MAXH = int(round(0.40 * body_h))
    if conf.get("arma"):   # frente del CUERPO en la guardia: última columna con >= ARMA_GROSOR del alto (el palo es delgado)
        mi = (oi[..., 3] > THR) & ~ef(oi); cols = np.nonzero(mi.sum(0) >= ARMA_GROSOR * body_h)[0]; front = int(cols.max()) + 1 - PXi
    PROT = int(round(PROT_MIN * (oi[..., 3] > THR).sum())); pad = NORM.get("hitboxPad", 4); warn = []

    def measure(clip, i, mode):
        o, PX, PY = FR[seqs[clip][0][i]]; b = bbox(o); m = o[..., 3] > THR
        if mode == "alto": x0, y0, x1, y1 = PX, b[1], b[2], min(b[3], b[1] + int(round(ALTO * body_h)))
        else:
            xt = PX + front if mode == "fx" or conf.get("arma") else max(PX + front, b[2] - REACH); xt = min(max(xt, 0), b[2])
            ys, xs = np.nonzero(m[b[1]:b[3], xt:b[2]])
            if len(ys) < PROT:
                warn.append("%s[%d]: %s; caja = franja frontal de %d px" % (clip, i, "sobresale de la guardia solo %d px" % len(ys) if len(ys) else "no sobresale de la guardia", REACH))
                xt = max(0, b[2] - REACH); ys, xs = np.nonzero(m[b[1]:b[3], xt:b[2]])
            ys = ys + b[1]; xs = xs + xt
            if ys.max() - ys.min() + 1 > MAXH:
                tip = np.nonzero(m[b[1]:b[3], b[2] - 1])[0] + b[1]; cy = tip.mean(); keep = np.abs(ys - cy) <= MAXH / 2; ys, xs = ys[keep], xs[keep]
            x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        x0, y0, x1, y1 = (x0 - PX) * rs, (y0 - PY) * rs, (x1 - PX) * rs, (y1 - PY) * rs
        hb = {"x": int(math.floor(x0)) - pad, "y": int(math.floor(y0)) - pad, "w": int(math.ceil(x1 - x0)) + 2 * pad, "h": int(math.ceil(y1 - y0)) + 2 * pad}
        if hb["h"] < 20: d = 20 - hb["h"]; hb["y"] -= d // 2; hb["h"] = 20
        if hb["w"] < 16: hb["w"] = 16
        return hb

    moves = {}
    for name, ms in MOVES.items():
        keys, a0, a = seqs[ms["clip"]]; a1 = a0; n = len(keys); mv = {}
        if ms.get("cls"):
            Kc = NORM["classes"][ms["cls"]]; mv["frames"] = {"startup": Kc["startup"], "active": Kc["active"], "recovery": Kc["recovery"]}
            if "advHit" in Kc:
                mv["hitstun"] = Kc["advHit"] + Kc["active"] - 1 + Kc["recovery"]; mv["blockstun"] = Kc["advBlock"] + Kc["active"] - 1 + Kc["recovery"]
                mv["cancelFrames"] = [Kc["startup"] + 1, Kc["startup"] + Kc["active"] + 2]
            for kk in ("hitstop", "pushHit", "pushBlock"):
                if Kc.get(kk) is not None: mv[kk] = Kc[kk]
            mv["damage"] = ms.get("damage", Kc.get("damage")); mv["pushY"] = 0
            if ms.get("air"): mv["air"] = True; mv.pop("cancelFrames", None)
            else: mv["cancelInto"] = ms["cancelInto"]
            mv.update(ms.get("extra", {})); cls = "normal:" + ms["cls"]
        else:
            C = FD["classes"][ms["fd"]]; raw = json.loads(json.dumps(ms["raw"]))
            S = max(C["startup"], min(C["startup"] + FD["startupExtraMax"], FD["startupPerPose"] * a0))
            A_ = max(C["active"], a1 - a0 + 1); Rc = max(C["recovery"], n - 1 - a1); left = A_ + Rc - 1
            mv["frames"] = {"startup": S, "active": A_, "recovery": Rc}; mv.update(raw)
            if "advBlock" in C: mv["blockstun"] = max(4, C["advBlock"] + left)
            if "advHit" in C and not (raw.get("launcher") or raw.get("knockdown")): mv["hitstun"] = C["advHit"] + left
            if raw.get("cancelInto"): mv["cancelFrames"] = [S + 1, S + A_ + 2]
            mv.setdefault("pushY", 0); cls = ms["fd"]
        mv.update({"clip": ms["clip"], "activeIdx": [a0, a1], "guardType": ms["guardType"], "name": a["nombre"], "nameSrc": NAME_SRC})
        mv["hitbox"] = measure(ms["clip"], a0, ms.get("mode", ""))
        mv["_measure"] = "%s: caja medida del sprite en %s[%d] = cuadro %d (modo '%s') + %d px" % (TOOL, ms["clip"], a0, keys[a0][0], ms.get("mode", ""), pad)
        mv["_timing"] = "%s: clase %s; daño y empuje = DISEÑO (TODO: VERIFICAR jugando)" % (TOOL, cls)
        moves[name] = mv

    # ---- ficha / retrato: silueta de la guardia
    b0 = atl["base"]; L0, T0b = b0["_LT"]; f0 = clips["idle"]["frames"][0]; cols0 = b0["columns"]; cw0, ch0 = b0["cell"]["w"], b0["cell"]["h"]
    ox, oy = (f0 % cols0) * cw0 + L0 - PXi + ib[0], (f0 // cols0) * ch0 + T0b - PYi + ib[1]
    head = int(round(0.42 * body_h)); hx = int(round(ox + (ib[2] - ib[0]) / 2 - head / 2))
    for g in atl: atl[g].pop("_LT")
    origen = ("%s%s (%s)" % (SRC, ZIPS[conf["zip"]][0], "hoja %s y su JSON" % conf["hoja"] if conf["hoja"]
                                else "34 cuadros sueltos; tabla de cuadros de %s" % TABLA))
    char = {
        "id": cid, "displayName": conf["name"],
        "source": "Entrega del usuario %s: %s, sha256 %s. Hojas de aquí = los 34 cuadros de la lámina, normalizados por cuadro "
                  "(ESCALA de %s) y reducidos a %d px de guardia." % (ENTREGA, origen, ZIPS[conf["zip"]][1], TOOL, SRC_H),
        "_generated": "GENERADO por %s: no editar a mano." % TOOL,
        "_frame_data_status": "PROVISIONAL: la entrega solo trae guardia, agachado, salto, golpes y especiales. SIN caminar, recibir "
                              "golpe, caída, K.O., victoria ni agarre: el motor dibuja la guardia (un solo cuadro) en su lugar. "
                              "Tiempos = clases del elenco; daños = DISEÑO; cajas MEDIDAS. TODO: VERIFICAR jugando y pedir los "
                              "cuadros que faltan.",
        "frameSize": dict(b0["cell"]), "anchor": dict(b0["anchor"]),
        "pivot_note": "la entrega no trae pivote: se mide en cada cuadro (%s, ancla()): atras = pie de atrás fijo, cabeza = cabeza "
                      "donde está en la guardia, aire = cabeza fija y el salto con su punto más bajo en el pivote; el piso se "
                      "mide sin el efecto. Miran a la DERECHA." % TOOL,
        "pivotMode": "frame_bottom_center", "renderScale": rs,
        "_renderScaleDoc": "alto de la guardia %d px en las hojas (%d en la entrega) -> %d px lógicos (como el resto del elenco)" % (body_h, H18, TARGET_H),
        "atlases": atl, "style": STYLE, "clips": clips, "inputs": cerca(moves, json.loads(json.dumps(INPUTS)), NORM_HURT), "moves": moves,
        "portrait": {"atlas": "base", "frame": f0, "head": [hx, oy, head, head], "body": [ox, oy, ib[2] - ib[0], body_h],
                     "_doc": "%s: body = silueta de la guardia; head = cuadrado de 0.42 x alto en la parte alta." % TOOL},
    }
    info = {"K": K, "H18": H18, "body_h": body_h, "rs": rs, "front": front, "warn": sorted(set(avisos)) + warn,
            "cab": {k: round(v[2], 2) for k, v in sorted(CAB.items())}}
    if PREVIEW: preview(cid, char, sheets, moves, rs, body_h)
    return sheets, char, info


def preview(cid, cd, sheets, moves, rs, body_h):
    """una tira por clip: cada cuadro con su pivote (cruz) y el piso (rojo); caja de golpe en el cuadro de impacto;
    última columna: todos encimados"""
    os.makedirs(PREVIEW, exist_ok=True)

    def cell(clipname, i):
        c = cd["clips"][clipname]; a = cd["atlases"][c["atlas"]]; im = sheets[c["atlas"]]
        fr = c["frames"][i]; cw, ch = a["cell"]["w"], a["cell"]["h"]; x, y = (fr % a["columns"]) * cw, (fr // a["columns"]) * ch
        return im.crop((x, y, x + cw, y + ch)), a["anchor"]["x"] * cw, a["anchor"]["y"] * ch
    W, H = int(2.3 * body_h), int(1.85 * body_h); PXo, PYo = int(0.8 * body_h), int(1.7 * body_h)
    for clip in CLIPS:
        n = len(cd["clips"][clip]["frames"]); tiles = [cell(clip, i) + (cd["clips"][clip]["_src"][i],) for i in range(n)]
        can = Image.new("RGBA", (W * (len(tiles) + 1), H), (128, 128, 128, 255)); d = ImageDraw.Draw(can); ceb = None
        for j, (im, ax, ay, lab) in enumerate(tiles):
            t = Image.new("RGBA", (W, H), (0, 0, 0, 0)); t.alpha_composite(im, (int(PXo - ax), int(PYo - ay))); can.alpha_composite(t, (j * W, 0))
            ceb = t if ceb is None else Image.blend(ceb, t, 1.0 / (j + 1))
            d.text((j * W + 4, 4), lab, fill=(255, 255, 0, 255)); d.line([(j * W, PYo), (j * W + W - 1, PYo)], fill=(255, 0, 0, 255))
            d.line([(j * W + PXo - 6, PYo), (j * W + PXo + 6, PYo)], fill=(0, 255, 255, 255), width=2)
            d.line([(j * W + PXo, PYo - 6), (j * W + PXo, PYo + 6)], fill=(0, 255, 255, 255), width=2)
        mv = next((m for m in moves.values() if m.get("clip") == clip), None)
        if mv and mv.get("hitbox"):
            hb = mv["hitbox"]; i = mv["activeIdx"][0]
            d.rectangle([i * W + PXo + hb["x"] / rs, PYo + hb["y"] / rs, i * W + PXo + (hb["x"] + hb["w"]) / rs, PYo + (hb["y"] + hb["h"]) / rs], outline=(255, 0, 0, 255), width=2)
        can.alpha_composite(ceb, (len(tiles) * W, 0)); d.text((len(tiles) * W + 4, 4), "encimados", fill=(255, 255, 0, 255))
        d.line([(len(tiles) * W, PYo), (len(tiles) * W + W - 1, PYo)], fill=(255, 0, 0, 255))
        can.convert("RGB").save(os.path.join(PREVIEW, "%s_%s.png" % (cid, clip)))


def main():
    zs = {k: abrir_zip(k) for k in ZIPS}
    NORM = json.load(open(os.path.join(ROOT, "data/normals.json"), encoding="utf-8"))
    FD = json.load(open(os.path.join(ROOT, "data/frame_data.json"), encoding="utf-8"))
    files, infos, stale = {}, {}, []
    rp = os.path.join(ROOT, "data/roster.json"); rtxt0 = open(rp, encoding="utf-8").read(); RO = json.loads(rtxt0)
    for cid, conf in PERSONAJES.items():
        sheets, char, infos[cid] = construir(cid, conf, zs, NORM, FD); dst = os.path.join(ROOT, "assets/combat", cid)
        for g, im in sheets.items():
            p = os.path.join(dst, char["atlases"][g]["file"]); data = png_bytes(im, p)
            char["atlases"][g]["sha256"] = sha256b(data); files[p] = data
        cj = os.path.join(dst, cid + ".char.json"); files[cj] = (json.dumps(char, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        keep = {os.path.basename(p) for p in files if os.path.dirname(p) == dst}
        if os.path.isdir(dst): stale += [os.path.join(dst, f) for f in sorted(os.listdir(dst)) if f not in keep]
        entry = {"id": cid, "name": conf["name"], "dir": "assets/combat/%s/" % cid, "char": cid + ".char.json", "status": "playable",
                 "provisional": True,
                 "origen": "entrega del usuario %s (%s): %s; hojas y char.json de %s" % (ENTREGA, SRC, conf["desc"], TOOL),
                 "notes": "Personaje NUEVO (2026-12-12). Nombre del usuario: \"%s\". PROVISIONAL: la entrega no trae caminar, recibir "
                          "golpe, caída, K.O., victoria ni agarre (se ve la guardia). Se puede elegir; no sale como rival "
                          "automático. Frame-data y daños = DISEÑO. Falta ficha e historia (TODO: VERIFICAR con el usuario). "
                          "GENERADO por %s: no editar a mano." % (conf["name"], TOOL),
                 "perfil": {"reo": None, "celda": None, "alias": None, "src": "sin expediente (personaje nuevo)"}}
        lst = RO["characters"]; i = next((k for k, c in enumerate(lst) if c["id"] == cid), None)
        if i is None: lst.append(entry)
        else: lst[i] = entry
    ind = 1 if json.dumps(json.loads(rtxt0), ensure_ascii=False, indent=1) + "\n" == rtxt0 else 2
    files[rp] = (json.dumps(RO, ensure_ascii=False, indent=ind) + "\n").encode("utf-8")
    op = os.path.join(ROOT, "data/offline_assets.json")
    new_assets = [os.path.relpath(p, ROOT).replace(os.sep, "/") for p in files if os.path.relpath(p, ROOT).startswith("assets/")]
    st = {os.path.relpath(p, ROOT).replace(os.sep, "/") for p in stale}
    files[op] = (json.dumps([x for x in offline_list(new_assets) if x not in st], indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    writes = []
    for p, data in files.items():
        old = open(p, "rb").read() if os.path.exists(p) else None
        if p.endswith(".json") and old is not None and not p.endswith(".char.json"):
            if json.loads(old) == json.loads(data): continue
        elif old == data: continue
        writes.append(p)
    for cid, i in infos.items():
        print("%s: x%.4f (guardia %d px en la entrega -> %d aquí), renderScale %s, frente %d px" % (cid, i["K"], i["H18"], i["body_h"], i["rs"], i["front"]))
        print("  cabeza (correlación):", " ".join("%d:%.2f" % kv for kv in i["cab"].items()))
        for w in i["warn"]: print("  AVISO:", w)
    if CHECK:
        ok = not writes and not stale
        print("al día" if ok else "DESACTUALIZADO: " + ", ".join(os.path.relpath(w, ROOT) for w in writes + stale)); sys.exit(0 if ok else 1)
    for p in writes:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as fh: fh.write(files[p])
    for p in stale: os.remove(p)
    print("escritos:", ", ".join(os.path.relpath(w, ROOT) for w in writes) if writes else "(nada; ya estaba al día)")


if __name__ == "__main__":
    main()
