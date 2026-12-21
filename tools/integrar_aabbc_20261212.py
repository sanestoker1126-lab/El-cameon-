#!/usr/bin/env python3
"""Golpes con el arte NUEVO de la entrega Aabbc.zip (2026-12-12) para El Aedillo, Gasu Harlequin y Omar Harfuch. Idempotente.

Uso (desde legend-of-presos/):
    python3 -I tools/integrar_aabbc_20261212.py                 # escribe
    python3 -I tools/integrar_aabbc_20261212.py --check         # solo verifica (sale con 1 si algo está desactualizado)
    python3 -I tools/integrar_aabbc_20261212.py --preview DIR   # además deja en DIR tiras de control (no toca el repo)

Entrega: sources/entregas_2026-12-12b/Aabbc.zip (se verifica su SHA-256; se lee sin extraer). Trae 4 hojas, cada una con su
JSON: peleador_vendas (= El Aedillo), peleador_verde (= Gasu Harlequin), peleador_chaqueta (= Omar Harfuch, id luchador_v2)
y luchadora_calavera (= La Tapia; NO la toca este script). Las tres peleador_* traen el MISMO JSON: 17 animaciones en filas
de celdas de 336x300 (pies en y=285), cada cuadro con su bandera "impacto". Quién es quién lo decidió el usuario
(2026-12-12): los cuadros sueltos de joven_kof_atlas_3.zip "son de El Aedillo" (= peleador_vendas).

Decisión del usuario (2026-12-12), "Cambiar sus golpes": los golpes pasan al arte nuevo con los golpes del JSON y los tres
juegan igual. Caminar, correr, saltar, guardia, recibir golpe, mareo, K.O., victoria y agarre siguen con el arte viejo (se
ven dos estilos en el mismo personaje; el usuario lo aceptó). Lo de antes (moves e inputs) queda en `_antes_2026_12_12`
de cada char.json para volver atrás; los clips y atlas viejos no se borran.

Golpes (motor de 2 botones: P, K, adelante+P, adelante+K, P/K en el aire, comandos):
    P = A "Puño ligero" (jab)        K = B "Patada ligera" (kick)
    adelante+P = C "Puño fuerte"     adelante+K = D "Patada fuerte"
    aire P = aire B "Rodilla en aire" (el JSON no trae puño en el aire)   aire K = aire D "Patada fuerte en aire"
    abajo, abajo-adelante, adelante + P   = especial 1 "Proyectil de fuego"
    adelante, abajo, abajo-adelante + P   = especial 2 "Ascendente de fuego" (invencible al salir, lanza)
    abajo, abajo-atrás, atrás + K         = 2D "Barrida" (baja, derriba)
    dos medias lunas adelante + P         = DM "Impacto Final" (súper)
  Nombres y cuadros: los del JSON de la entrega. Comandos: la entrega no trae; son los que estos personajes ya usaban para
  esas mismas ranuras (TODO: VERIFICAR con el usuario). 2026-12-13: C cerca (Gancho) = adelante + P pegado al rival
  (inputs.forwardClose), 2A (Puño agachado) = abajo + P y 2B (Patada baja, baja) = abajo + K (inputs.crouch; caja baja).
  Sin usar: CD (repite los cuadros de D). Escala de 27, 40, 41, 44 y 45: medida con la plantilla de cabeza del 18
  (correlación 0.54-0.87); solo 41 de Gasu pasó de 0.80. Las demás se revisaron a ojo con tiras normalizadas ("o"): se
  aceptó la medida donde la cabeza queda igual a la de la guardia y x1 donde la medida era absurda (45: 0.66 = borde de la
  búsqueda); Omar 40 queda en x1.1 (la medida, 1.41, lo encogía de más). El 45 del Gancho va con "atras+celda": la altura dibujada
  en su celda (pies_y del JSON) se conserva, así el brinco del gancho no se pega al piso.
  El "Proyectil de fuego" y el "Impacto Final" NO viajan: no viene un sprite aparte para la
  bola; pegan donde está dibujado el fuego (como la bola que ya tenían Gasu y Omar). Tiempos = clases de data/normals.json
  y data/frame_data.json con las fórmulas de tools/build_frame_data.py; daños y empuje = DISEÑO (TODO: VERIFICAR jugando);
  cajas MEDIDAS del sprite en el cuadro de impacto.

Arreglos a la fuente (medidos; ver ESCALA y CHANGELOG 2026-12-12):
 - TAMAÑO POR CUADRO: la fuente dibuja cada cuadro a un tamaño distinto (la cabeza mide de x0.74 a x1.33 de la del cuadro
   18, la guardia). Sin corregir, el personaje "crece" al pegar. Cada cuadro se reduce/agranda por 1/ESCALA. ESCALA se
   midió buscando la cabeza del 18 (y la de 22 y 29) en cada cuadro a varias escalas (correlación normalizada; mediana de
   las que pasan de 0.80); "g" = medida con la plantilla girada (cabeza inclinada); "o" = a ojo con figuras completas
   (fuego encima de la cara o giro fuerte; la medida no era confiable); "v" = con la cabeza del cuadro vecino.
 - Escala general: la guardia nueva (18, ya normalizada) mide lo mismo que el idle viejo del personaje en su atlas (el
   motor usa un solo renderScale por personaje).
 - PIVOTE: la fuente centra cada cuadro por su caja (al patear, el cuerpo se iría hacia atrás). Aquí, medido por cuadro:
   ATRAS = el pie de atrás queda fijo (borde izquierdo de lo que no es fuego en la franja de abajo + media separación de
   pies de la guardia): puños y especiales. CABEZA = la cabeza queda donde está en la guardia (x) y el piso abajo: patadas
   y barrida (en varias patadas el pie de apoyo es el de ADELANTE y con ATRAS el cuerpo brincaba hacia atrás). AIRE = la
   cabeza fija también en alto; el 13 (salto encogido, primer y último cuadro) con su punto más bajo en el pivote, como el
   salto viejo; al patear, la pierna baja de ahí. +VUELO = el piso es lo más bajo dibujado (fuego incluido), así el
   ascendente sube como está dibujado. La cabeza se busca con la de la guardia a la escala del cuadro (correlación
   normalizada, girada de -20 a 20 grados); si no aparece clara (< CAB_MIN) se usa ATRAS / el punto más bajo y se avisa.
   Miran a la DERECHA.
   LÍMITE CONOCIDO de CABEZA: el pie de apoyo no siempre queda quieto entre cuadros (la fuente no es consistente). Medido
   (px del atlas, pie que mejor se conserva): Gasu B 24->25 se corre 32; Omar D 29->30 65 y barrida 24->26 32; El Aedillo
   D 30->31 70 y barrida 26->30 64. Con ATRAS el pie no se mueve pero las patadas se acortan hasta 64 px (el cuerpo se va
   atrás). Ninguna de las dos es "la buena"; se eligió CABEZA (cuerpo estable). TODO: VERIFICAR jugando.
 - Omar (peleador_chaqueta): el cuadro 21 (arranque del puño ligero) trae OTRO atuendo (pelo largo y chamarra rota): se
   quita de su puño ligero. TODO: VERIFICAR con el usuario.
"""
import hashlib, io, json, math, os, statistics, sys, zipfile
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TOOL = "tools/integrar_aabbc_20261212.py"
ENTREGA = "2026-12-12"
SRC_ZIP = ("sources/entregas_2026-12-12b/Aabbc.zip", "e72a746ae50cb53d14d2600296b6ac03dd7fc659f4f1229b0512b3dcd76b16d9")
THR, MARGIN, MAXSIDE = 40, 2, 4096        # alfa de silueta; margen de celda; lado máximo de una hoja
PROT_MIN, ALTO = 0.02, 0.55               # mismas reglas de caja que tools/build_peleadora.py
CAB_FRAC, CAB_GIROS, CAB_MIN = 0.16, (-20, -10, 0, 10, 20), 0.55   # plantilla de cabeza: parte alta de la guardia; giros; mínimo
CELDA = (336, 300)
CHECK = "--check" in sys.argv
PREVIEW = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
ANTES = "_antes_2026_12_12"

# Tamaño de cada cuadro respecto a la guardia (cuadro 18) de su hoja. (valor, marca): ver docstring.
ESCALA = {
    "peleador_vendas": {13: 1.058, 16: 1.037, 18: 0.992, 20: 0.985, 21: 1.136, 22: 1.08, 23: 1.095, 24: 0.955, 25: 1.02, 26: 1.12,
                        28: 0.924, 29: 1.01, 30: 0.994, 31: 0.96, 42: 1.253, 46: 1.055, 47: 1.123, 56: 0.975, 57: 1.02, 58: 0.99,
                        59: 0.949, 60: 0.81, 61: 0.84, 62: (0.778, "g"), 63: (0.82, "g"), 64: 1.172, 65: (1.0, "g"), 66: 1.111,
                        67: 0.94,
                        27: (1.12, "o"), 40: (1.23, "o"), 41: (1.34, "o"), 44: (1.06, "o"), 45: (1.0, "o")},
    "peleador_chaqueta": {13: 1.308, 16: 1.094, 18: 1.003, 20: 0.981, 22: 1.09, 23: 1.06, 24: 0.86, 25: 0.897, 26: 1.308, 28: 0.894,
                          29: 0.96, 30: (1.17, "o"), 31: 1.074, 42: 1.179, 46: 1.084, 47: 1.056, 56: 1.074, 57: 1.0, 58: 1.1,
                          59: 1.22, 60: 0.762, 61: (0.76, "g"), 62: (0.8, "g"), 63: (0.74, "g"), 64: (1.0, "o"), 65: 0.998,
                          66: 1.018, 67: 1.051,
                          27: (1.16, "o"), 40: (1.1, "o"), 41: (1.18, "o"), 44: (1.0, "o"), 45: (1.0, "o")},
    "peleador_verde": {13: 0.91, 16: 1.073, 18: 1.003, 20: (1.0, "o"), 21: 1.063, 22: 1.11, 23: 1.006, 24: 1.07, 25: 1.07, 26: 1.327,
                       28: 1.079, 29: 1.075, 30: 0.94, 31: 1.043, 42: (1.063, "v"), 46: 1.106, 47: 1.042, 56: 1.198, 57: 1.147,
                       58: (1.05, "g"), 59: 1.305, 60: 0.842, 61: 0.91, 62: (0.8, "o"), 63: (0.95, "o"), 64: 1.12, 65: 1.002,
                       66: 0.94, 67: (1.0, "o"),
                       27: (1.0, "o"), 40: (1.18, "o"), 41: 1.07, 44: (1.0, "o"), 45: (1.0, "o")},
}
PERSONAJES = {
    "el_aedillo":     {"hoja": "peleador_vendas", "quitar": {}},
    "gasu_harlequin": {"hoja": "peleador_verde", "quitar": {}},
    "luchador_v2":    {"hoja": "peleador_chaqueta",
                       "quitar": {21: "otro atuendo (pelo largo y chamarra rota) en el arranque del puño ligero"}},
}
# clip -> (código de la animación en el JSON, ancla (o {cuadro: ancla}), hoja de aquí)
CLIPS = {
    "aabbc_A":         ("A", "atras", "golpes"),
    "aabbc_B":         ("B", "cabeza", "golpes"),
    "aabbc_C":         ("C", "atras", "golpes"),
    "aabbc_D":         ("D", "cabeza", "golpes"),
    "aabbc_aire_B":    ("aire_B", "aire", "golpes"),
    "aabbc_aire_D":    ("aire_D", "aire", "golpes"),
    "aabbc_2D":        ("2D", "cabeza", "golpes"),
    "aabbc_especial1": ("especial1", "atras", "especiales"),
    "aabbc_especial2": ("especial2", {60: "atras", 61: "atras+vuelo", 62: "atras+vuelo", 63: "atras+vuelo"}, "especiales"),
    "aabbc_DM":        ("DM", "atras", "especiales"),
    # 2026-12-13: las 3 animaciones de la lámina que no tenían ranura en el motor (ahora: golpe de cerca y golpes agachado)
    "aabbc_C_cerca":   ("C_cerca", "atras+celda", "golpes"),
    "aabbc_2A":        ("2A", "atras", "golpes"),
    "aabbc_2B":        ("2B", "cabeza", "golpes"),
}
SP, SUPER = ["proyectil_fuego", "ascendente_fuego", "barrida"], "impacto_final"
CINE_SUPER = {"kind": "super", "zoom": 1.85, "freeze": 46, "dur": 74}     # el mismo de los súper del elenco
AIRE = {"hitstun": 15, "blockstun": 10, "hitstop": 6, "pushHit": 3, "pushBlock": 3}
MOVES = {
    "punch":       {"clip": "aabbc_A", "cls": "jab", "damage": 12, "guardType": "high", "cancelInto": ["kick", "heavy_punch", "heavy_kick"] + SP + [SUPER]},
    "kick":        {"clip": "aabbc_B", "cls": "kick", "damage": 16, "guardType": "high", "cancelInto": ["heavy_kick"] + SP + [SUPER]},
    "heavy_punch": {"clip": "aabbc_C", "cls": "fuerte", "guardType": "high", "cancelInto": SP + [SUPER]},
    "heavy_kick":  {"clip": "aabbc_D", "cls": "patada_fuerte", "guardType": "high", "cancelInto": SP + [SUPER]},
    "j_punch":     {"clip": "aabbc_aire_B", "cls": "aire_p", "damage": 12, "guardType": "overhead", "air": True, "extra": AIRE},
    "j_kick":      {"clip": "aabbc_aire_D", "cls": "aire_k", "damage": 14, "guardType": "overhead", "air": True, "extra": AIRE},
    "proyectil_fuego":  {"clip": "aabbc_especial1", "fd": "especial", "mode": "fx", "guardType": "high",
                         "raw": {"damage": 22, "hitstop": 9, "pushHit": 6, "pushBlock": 4, "special": True, "meterCost": 0, "cancelInto": [SUPER]}},
    "ascendente_fuego": {"clip": "aabbc_especial2", "fd": "especial_lanzador", "mode": "alto", "guardType": "high",
                         "raw": {"damage": 26, "hitstun": 18, "hitstop": 8, "pushHit": 3, "pushBlock": 3, "pushY": -11, "launcher": True,
                                 "special": True, "meterCost": 0, "invuln": True, "invulnFrames": 8, "cancelInto": [SUPER]}},
    "barrida":          {"clip": "aabbc_2D", "fd": "especial_bajo", "mode": "", "guardType": "low",
                         "raw": {"damage": 18, "hitstun": 18, "hitstop": 8, "pushHit": 4, "pushBlock": 3, "pushY": -4, "knockdown": True,
                                 "special": True, "meterCost": 0}},     # derriba: sin cancelar a súper (como la Peleadora y Joven)
    # 2026-12-13: adelante + P pegado al rival = Gancho; abajo + P / abajo + K = golpes agachado (caja baja; la patada es baja)
    "close_punch":      {"clip": "aabbc_C_cerca", "cls": "fuerte", "mode": "alto", "guardType": "high", "cancelInto": SP + [SUPER]},
    "c_punch":          {"clip": "aabbc_2A", "cls": "jab", "damage": 10, "guardType": "high",
                         "cancelInto": ["c_kick", "heavy_punch", "heavy_kick"] + SP + [SUPER], "extra": {"crouch": True}},
    "c_kick":           {"clip": "aabbc_2B", "cls": "kick", "damage": 14, "guardType": "low", "cancelInto": SP + [SUPER],
                         "extra": {"crouch": True}},
    SUPER:              {"clip": "aabbc_DM", "fd": "super", "mode": "fx", "guardType": "high",
                         "raw": {"damage": 55, "hitstop": 14, "pushHit": 8, "pushBlock": 3, "super": True, "meterCost": 100,
                                 "invuln": True, "invulnFrames": 22, "cinematic": CINE_SUPER}},
}
INPUTS = {"grounded": {"punch": "punch", "kick": "kick"}, "air": {"punch": "j_punch", "kick": "j_kick"},
          "forward": {"punch": "heavy_punch", "kick": "heavy_kick"},
          "forwardClose": {"punch": "close_punch"}, "closeRange": 72, "crouch": {"punch": "c_punch", "kick": "c_kick"},
          "specials": [{"motion": "qcf", "button": "punch", "move": "proyectil_fuego"},
                       {"motion": "dp", "button": "punch", "move": "ascendente_fuego"},
                       {"motion": "qcb", "button": "kick", "move": "barrida"}],
          "supers": [{"motion": "qcf2", "button": "punch", "move": SUPER}], "hidden": []}
NAME_SRC = "entrega Aabbc.zip (nombre del JSON de la animación); comando = el que ya usaba esa ranura (TODO: VERIFICAR con el usuario)"


def sha256b(b): return hashlib.sha256(b).hexdigest()


NORM_HURT = {"w": 46, "sep": 0.8}
CERCA_MAX = 72                      # px lógicos: más lejos, adelante + P es el puño fuerte   # data/config.json hurtbox.w y pg_sim pushApart (separación mínima = w*0.8)


def cerca(moves, inputs, H):
    """2026-12-13: el golpe DE CERCA (Gancho) sale solo hasta donde su caja medida alcanza al rival: closeRange = punta de la
    caja + media caja del rival. Si ni pegado (separación mínima) lo alcanza, no se asigna (adelante + P sigue siendo el
    puño fuerte) y el move se quita."""
    mv = moves.get("close_punch")
    if not mv or not inputs.get("forwardClose"): return inputs
    reach = mv["hitbox"]["x"] + mv["hitbox"]["w"] + H["w"] / 2
    if reach - 2 < H["w"] * H["sep"]:
        moves.pop("close_punch"); inputs.pop("forwardClose"); inputs.pop("closeRange", None)
        for m in moves.values():
            if "close_punch" in (m.get("cancelInto") or []): m["cancelInto"].remove("close_punch")
    else:
        inputs["closeRange"] = int(min(reach - 2, CERCA_MAX))   # "de cerca" nunca pasa de CERCA_MAX (si no, se come el puño fuerte)
    return inputs


def bbox(a, thr=THR):
    ys, xs = np.nonzero(a[..., 3] > thr)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(xs) else None


def fuego(c):
    """naranja/amarillo del fuego (piel, botas negras, tenis blancos y vendas rojas no entran)"""
    r, g, b = (c[..., i].astype(np.int32) for i in range(3))
    return (r > 170) & (g > 70) & (r - b > 100)


def pies(c, banda):
    """(fila del piso sin contar fuego, x izq./der. de lo que no es fuego en la franja de abajo, fila más baja con algo)"""
    op = c[..., 3] > THR; cu = op & ~fuego(c)
    filas = np.nonzero(cu.sum(1) >= 3)[0]; bot = int(filas.max())
    xs = np.nonzero(cu[max(0, bot - banda + 1):bot + 1].any(0))[0]
    return bot, int(xs.min()), int(xs.max()) + 1, int(np.nonzero(op.any(1))[0].max())


def escalar(c, px, py, k):
    """escala el cuadro x k (LANCZOS premultiplicado) dejando el pivote (px, py) EXACTO en un píxel entero (igual que
    tools/build_peleadora.py). Devuelve (img recortada a lo visible, PX, PY)."""
    P = 8; a = np.pad(c, ((P, P), (P, P), (0, 0))); px += P; py += P; H, W = a.shape[:2]
    X, Y = int(math.floor(px * k)), int(math.floor(py * k)); bx0, by0 = px - X / k, py - Y / k
    ow, oh = int((W - bx0) * k), int((H - by0) * k)
    im = Image.fromarray(a, "RGBA").convert("RGBa").resize((ow, oh), Image.LANCZOS, box=(bx0, by0, bx0 + ow / k, by0 + oh / k))
    o = np.array(im.convert("RGBA")); o[o[..., 3] < 8] = 0
    b = bbox(o, 0); return o[b[1]:b[3], b[0]:b[2]], X - b[0], Y - b[1]


def esc(tabla, k):
    v = tabla[k]; return v[0] if isinstance(v, tuple) else v


def gris(c):
    """luminancia sobre gris medio (lo transparente = 128), para comparar formas sin que pese el fondo"""
    a = c.astype(np.float64); al = a[..., 3:4] / 255.0
    return (a[..., :3] * al + 128 * (1 - al)) @ np.array([0.299, 0.587, 0.114])


def ncc_max(F, t):
    """correlación normalizada de la plantilla t sobre F (FFT): (máximo, (fila, col) de la esquina)"""
    th, tw = t.shape; Hh, Ww = F.shape
    if th >= Hh or tw >= Ww: return -1.0, (0, 0)
    n = th * tw; tz = t - t.mean(); tn = np.sqrt((tz ** 2).sum()); s = [Hh + th, Ww + tw]
    corr = np.fft.irfft2(np.fft.rfft2(F, s) * np.conj(np.fft.rfft2(tz, s)), s)[:Hh - th + 1, :Ww - tw + 1]
    I = np.pad(F, ((1, 0), (1, 0))).cumsum(0).cumsum(1); I2 = np.pad(F ** 2, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    w = lambda I: I[th:, tw:] - I[:-th, tw:] - I[th:, :-tw] + I[:-th, :-tw]
    S1, S2 = w(I), w(I2); R = corr / (np.sqrt(np.maximum(S2 - S1 ** 2 / n, 1e-9)) * tn); i = np.unravel_index(np.argmax(R), R.shape)
    return float(R[i]), (int(i[0]), int(i[1]))


def png_bytes(img, old_path):
    """Si los píxeles no cambiaron se conservan los bytes viejos (Pillow no garantiza bytes idénticos entre versiones)."""
    if os.path.exists(old_path):
        o = Image.open(old_path).convert("RGBA")
        if o.size == img.size and o.tobytes() == img.tobytes():
            return open(old_path, "rb").read()
    b = io.BytesIO(); img.save(b, format="PNG", optimize=True); return b.getvalue()


def offline_list(extra):
    out = set(extra)
    for r, _, fs in os.walk(os.path.join(ROOT, "assets")):
        for f in fs:
            rp = os.path.relpath(os.path.join(r, f), ROOT).replace(os.sep, "/")
            if not (rp.startswith("assets/icons/") or rp.endswith(".txt")): out.add(rp)
    return sorted(out)


def idle_viejo(cd, dst):
    """alto (px del atlas) de la silueta del idle actual: mediana de sus cuadros"""
    clip = cd["clips"]["idle"]; an = clip.get("atlas", "base"); at = cd["atlases"][an]
    fw = (at.get("cell") or {}).get("w") or cd["frameSize"]["w"]; fh = (at.get("cell") or {}).get("h") or cd["frameSize"]["h"]
    img = np.asarray(Image.open(os.path.join(dst, at["file"])).convert("RGBA")); hs = []
    for i in clip["frames"]:
        x, y = (i % at["columns"]) * fw, (i // at["columns"]) * fh; b = bbox(img[y:y + fh, x:x + fw]); hs.append(b[3] - b[1])
    return statistics.median(hs), img, at, fw, fh, clip["frames"][0]


def integrar(cid, conf, z, NORM, FD):
    dst = os.path.join(ROOT, "assets/combat", cid); cpath = os.path.join(dst, cid + ".char.json")
    cd = json.loads(open(cpath, encoding="utf-8").read())
    J = json.loads(z.read(conf["hoja"] + "_atlas_animaciones.json"))
    if (J["celda"]["ancho"], J["celda"]["alto"]) != CELDA: sys.exit("%s: celda inesperada" % conf["hoja"])
    sh = np.asarray(Image.open(io.BytesIO(z.read(J["spritesheet"]))).convert("RGBA")); ANI = {a["codigo"]: a for a in J["animaciones"]}
    T = ESCALA[conf["hoja"]]
    # cada número de cuadro sale igual en todas las filas donde aparece (se comprueba)
    CEL = {}
    for a in J["animaciones"]:
        for f in a["frames"]:
            c = sh[f["y"]:f["y"] + f["h"], f["x"]:f["x"] + f["w"]]
            if f["frame"] in CEL and not np.array_equal(CEL[f["frame"]], c): sys.exit("%s: el cuadro %d cambia entre filas" % (conf["hoja"], f["frame"]))
            CEL[f["frame"]] = c
    # ---- referencia: la guardia nueva (18) y el idle viejo
    c18, s18 = CEL[18], esc(T, 18); b18 = bbox(c18); H18 = b18[3] - b18[1]; BANDA = max(3, int(round(0.07 * H18)))
    bot18, x0_18, x1_18, _ = pies(c18, BANDA); D18 = (x1_18 - x0_18) / 2
    h_old, old_img, old_at, ofw, ofh, of0 = idle_viejo(cd, dst); K = h_old * s18 / H18
    # cabeza de la guardia: plantilla (parte alta de la silueta) y su centro; pivote ATRAS de la guardia
    a18 = c18[..., 3] > THR; top = b18[1]; hh = int(round(CAB_FRAC * H18)); occ = a18[top:top + hh].any(0)
    l = r = int(np.median(np.nonzero(a18[top])[0]))
    while l > 0 and occ[l - 1]: l -= 1
    while r < occ.size - 1 and occ[r + 1]: r += 1
    y0t, x0t = max(0, top - 3), max(0, l - 3); TPL = gris(c18)[y0t:top + hh, x0t:r + 4]
    H18c = (x0t + TPL.shape[1] / 2, y0t + TPL.shape[0] / 2); P18x = x0_18 + D18; CAB, avisos = {}, []

    def cabeza(fr):
        """centro de la cabeza en el cuadro (px de la fuente) y qué tan clara salió (correlación)"""
        if fr not in CAB:
            c, s = CEL[fr], esc(T, fr); g = gris(c); b = bbox(c); F = g[:b[1] + int(0.7 * (b[3] - b[1]))]
            t0 = Image.fromarray(np.uint8(np.clip(TPL, 0, 255))); t0 = t0.resize((max(4, round(t0.width * s / s18)), max(4, round(t0.height * s / s18))), Image.LANCZOS)
            best = (-2, None)
            for giro in CAB_GIROS:
                t = np.asarray(t0.rotate(giro, resample=Image.BICUBIC, expand=True, fillcolor=128)).astype(np.float64)
                v, (iy, ix) = ncc_max(F, t)
                if v > best[0]: best = (v, (ix + t.shape[1] / 2, iy + t.shape[0] / 2))
            CAB[fr] = (best[1][0], best[1][1], best[0])
        return CAB[fr]

    REAL = {}   # (cuadro, modo pedido) -> modo usado de verdad, cuando la cabeza no se halla (va a _src del clip)

    def ancla(fr, modo):
        c, s = CEL[fr], esc(T, fr); bot, cx0, _, allb = pies(c, max(3, int(round(BANDA * s / s18)))); k = s / s18
        if modo in ("cabeza", "aire"):
            hx, hy, v = cabeza(fr)
            if v < CAB_MIN:
                avisos.append("cuadro %d (%s): cabeza poco clara (%.2f); se usa %s" % (fr, modo, v, "ATRAS" if modo == "cabeza" else "CAJA"))
                REAL[(fr, modo)] = "%s (pedido %s; cabeza poco clara)" % ("atras" if modo == "cabeza" else "caja", modo)
                if modo == "cabeza": return cx0 + D18 * k, bot + 1
                b = bbox(c); return (b[0] + b[2]) / 2, allb + 1
            px = hx + (P18x - H18c[0]) * k
            if modo == "cabeza": return px, bot + 1
            h13 = cabeza(13); off = (pies(CEL[13], BANDA)[3] + 1 - h13[1]) / esc(T, 13) * s18   # 13: punto más bajo en el pivote
            return px, hy + off * k
        if modo == "atras+celda": return cx0 + D18 * k, J["celda"]["pies_y"] + 1   # conserva la altura dibujada (salto del gancho)
        if modo.startswith("atras"): return cx0 + D18 * k, (allb if modo.endswith("+vuelo") else bot) + 1
        if modo == "caja": b = bbox(c); return (b[0] + b[2]) / 2, allb + 1
        sys.exit("ancla desconocida " + modo)

    seqs, FR = {}, {}
    for clip, (cod, modos, grupo) in CLIPS.items():
        a = ANI[cod]; fs = [f for f in a["frames"] if f["frame"] not in conf["quitar"]]
        hit = [i for i, f in enumerate(fs) if f["impacto"]]
        if len(hit) != 1: sys.exit("%s %s: %d cuadros de impacto" % (cid, cod, len(hit)))
        keys = []
        for f in fs:
            m = modos if isinstance(modos, str) else modos[f["frame"]]; key = (f["frame"], m); keys.append(key)
            if key not in FR:
                px, py = ancla(*key); FR[key] = escalar(CEL[f["frame"]], px, py, K / esc(T, f["frame"]))
        seqs[clip] = (keys, hit[0], a)
    # ---- hojas: celda uniforme por grupo; cada cuadro con su pivote en (L, T) de la celda (como tools/build_peleadora.py)
    sheets, where, atl = {}, {}, {}
    for g in ("golpes", "especiales"):
        keys = []
        for clip, (cod, _, grupo) in CLIPS.items():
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
        atl["aabbc_" + g] = {"file": "%s_aabbc_%s.png" % (cid, g), "columns": cols, "rows": rows, "cell": {"w": cw, "h": ch},
                             "anchor": {"x": round(L / cw, 6), "y": round(Tt / ch, 6)}, "_LT": (L, Tt)}
    clips = {}
    for clip, (cod, _, g) in CLIPS.items():
        keys, _, a = seqs[clip]
        clips[clip] = {"atlas": "aabbc_" + g, "fps": a["fps_sugerido"], "loop": False, "frames": [where[q + (g,)] for q in keys],
                       "_src": ["%d %s" % (q[0], REAL.get(q, q[1])) for q in keys], "_entrega": ENTREGA,
                       "_doc": "%s: animación %s \"%s\" de %s (Aabbc.zip)%s." % (TOOL, cod, a["nombre"], conf["hoja"],
                               "".join("; sin el cuadro %d: %s" % kv for kv in conf["quitar"].items() if kv[0] in [f["frame"] for f in a["frames"]]))}

    # ---- golpes: mismo método que tools/build_peleadora.py, en coordenadas del pivote de cada cuadro
    oi, PXi, PYi = FR[(18, "atras")]; ib = bbox(oi); body_h = ib[3] - ib[1]; rs = cd["renderScale"]
    front = ib[2] - PXi; REACH = max(8, int(round(0.30 * body_h))); MAXH = int(round(0.40 * body_h))
    PROT = int(round(PROT_MIN * (oi[..., 3] > THR).sum())); pad = NORM.get("hitboxPad", 4); warn = []

    def measure(clip, i, mode):
        o, PX, PY = FR[seqs[clip][0][i]]; b = bbox(o); m = o[..., 3] > THR
        if mode == "alto": x0, y0, x1, y1 = PX, b[1], b[2], min(b[3], b[1] + int(round(ALTO * body_h)))
        else:
            xt = PX + front if mode == "fx" else max(PX + front, b[2] - REACH); xt = min(max(xt, 0), b[2])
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

    antes = cd.get(ANTES) or {"moves": cd["moves"], "inputs": cd["inputs"]}
    moves = {}
    for name, ms in MOVES.items():
        keys, a0, a = seqs[ms["clip"]]; a1 = a0; n = len(keys); mv = {}
        if ms.get("cls"):      # normal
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
        else:                  # especial / súper: fórmulas de tools/build_frame_data.py (golpe único)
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
        mv["_measure"] = "%s: caja medida del sprite en %s[%d] = cuadro %d de %s (modo '%s') + %d px" % (
            TOOL, ms["clip"], a0, keys[a0][0], conf["hoja"], ms.get("mode", ""), pad)
        mv["_timing"] = "%s: clase %s; daño y empuje = DISEÑO (TODO: VERIFICAR jugando)" % (TOOL, cls)
        moves[name] = mv
    if "throw" in antes["moves"]:   # el agarre se queda con su arte viejo (front_grab)
        moves = dict(list(moves.items())[:6] + [("throw", antes["moves"]["throw"])] + list(moves.items())[6:])

    # ---- char.json: se parte de lo de antes (idempotente); clips/atlas viejos se quedan
    for k in [k for k in cd["clips"] if k.startswith("aabbc_")]: del cd["clips"][k]
    for k in [k for k in cd["atlases"] if k.startswith("aabbc_")]: del cd["atlases"][k]
    for g in list(atl): atl[g].pop("_LT")
    for g, im in sheets.items():
        p = os.path.join(dst, atl["aabbc_" + g]["file"]); data = png_bytes(im, p)
        atl["aabbc_" + g]["sha256"] = sha256b(data); atl["aabbc_" + g]["source"] = (
            "%s: cuadros de %s (Aabbc.zip, celdas 336x300) normalizados por cuadro (ESCALA) y reducidos x%.5f: guardia nueva "
            "= idle viejo (%s px del atlas). Pivote medido por cuadro (ATRAS / CABEZA / AIRE / +VUELO; el modo de cada "
            "cuadro está en _src de su clip)." % (TOOL, conf["hoja"], K, round(h_old, 1)))
        sheets[g] = (im, p, data)
    cd["atlases"].update(atl); cd["clips"].update(clips)
    inputs = cerca(moves, json.loads(json.dumps(INPUTS)), NORM_HURT)
    cd["moves"] = moves; cd["inputs"] = inputs
    cd["_golpes_aabbc"] = ("%s (entrega %s, Aabbc.zip / %s): moves, inputs, atlas aabbc_* y clips aabbc_* los escribe ese "
                           "script; no editar a mano. Golpes con el arte nuevo (decisión del usuario \"Cambiar sus golpes\"); el resto "
                           "del personaje sigue con su arte de antes. Tiempos = clases del elenco; daños = DISEÑO; cajas MEDIDAS. "
                           "TODO: VERIFICAR jugando." % (TOOL, ENTREGA, conf["hoja"]))
    cd[ANTES] = {"_doc": "moves e inputs de ANTES de %s. Para volver: copiar estos dos a moves e inputs (los clips y atlas viejos "
                         "siguen en el archivo)." % TOOL, "moves": antes["moves"], "inputs": antes["inputs"]}
    files = {p: data for _, (im, p, data) in sheets.items()}
    files[cpath] = (json.dumps(cd, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    info = {"K": K, "h_old": h_old, "H18": H18, "body_h": body_h, "front": front, "warn": sorted(set(avisos)) + warn, "moves": moves,
            "cab": {k: round(v[2], 2) for k, v in sorted(CAB.items())},
            "sheets": {g: (v[0].size, atl["aabbc_" + g]["cell"], atl["aabbc_" + g]["columns"]) for g, v in sheets.items()}}
    if PREVIEW: preview(cid, cd, sheets, old_img, old_at, ofw, ofh, of0, moves, rs, body_h)
    return files, info


def preview(cid, cd, sheets, old_img, old_at, ofw, ofh, of0, moves, rs, body_h):
    """una tira por clip: idle viejo + cada cuadro con su pivote (cruz) y el piso (rojo), la caja de golpe en el cuadro de
    impacto; última columna: todos encimados (si el pie de atrás no se queda quieto, se nota ahí)"""
    os.makedirs(PREVIEW, exist_ok=True)
    def cell(clipname, i):
        c = cd["clips"][clipname]; a = cd["atlases"][c["atlas"]]; im = sheets[c["atlas"][len("aabbc_"):]][0]
        fr = c["frames"][i]; cw, ch = a["cell"]["w"], a["cell"]["h"]; x, y = (fr % a["columns"]) * cw, (fr // a["columns"]) * ch
        return im.crop((x, y, x + cw, y + ch)), a["anchor"]["x"] * cw, a["anchor"]["y"] * ch
    W, H = int(2.3 * body_h), int(1.85 * body_h); PXo, PYo = int(0.8 * body_h), int(1.7 * body_h)
    ox_, oy_ = (of0 % old_at["columns"]) * ofw, (of0 // old_at["columns"]) * ofh
    ovieja = Image.fromarray(old_img[oy_:oy_ + ofh, ox_:ox_ + ofw]); anc = old_at.get("anchor") or cd.get("anchor") or {"x": 0.5, "y": 1.0}
    for clip in CLIPS:
        n = len(cd["clips"][clip]["frames"])
        tiles = [(ovieja, anc["x"] * ofw, anc["y"] * ofh, "idle viejo")] + [cell(clip, i) + (cd["clips"][clip]["_src"][i],) for i in range(n)]
        can = Image.new("RGBA", (W * (len(tiles) + 1), H), (128, 128, 128, 255)); d = ImageDraw.Draw(can); cebolla = None
        for j, (im, ax, ay, lab) in enumerate(tiles):
            t = Image.new("RGBA", (W, H), (0, 0, 0, 0)); t.alpha_composite(im, (int(PXo - ax), int(PYo - ay))); can.alpha_composite(t, (j * W, 0))
            if j: cebolla = t if cebolla is None else Image.blend(cebolla, t, 1.0 / (j))
            d.text((j * W + 4, 4), lab, fill=(255, 255, 0, 255)); d.line([(j * W, PYo), (j * W + W - 1, PYo)], fill=(255, 0, 0, 255))
            d.line([(j * W + PXo - 6, PYo), (j * W + PXo + 6, PYo)], fill=(0, 255, 255, 255), width=2)
            d.line([(j * W + PXo, PYo - 6), (j * W + PXo, PYo + 6)], fill=(0, 255, 255, 255), width=2)
        mv = next((m for m in moves.values() if m.get("clip") == clip), None)
        if mv and mv.get("hitbox"):
            hb = mv["hitbox"]; i = mv["activeIdx"][0] + 1
            d.rectangle([i * W + PXo + hb["x"] / rs, PYo + hb["y"] / rs, i * W + PXo + (hb["x"] + hb["w"]) / rs, PYo + (hb["y"] + hb["h"]) / rs], outline=(255, 0, 0, 255), width=2)
        can.alpha_composite(cebolla, (len(tiles) * W, 0)); d.text((len(tiles) * W + 4, 4), "encimados", fill=(255, 255, 0, 255))
        d.line([(len(tiles) * W, PYo), (len(tiles) * W + W - 1, PYo)], fill=(255, 0, 0, 255))
        can.convert("RGB").save(os.path.join(PREVIEW, "%s_%s.png" % (cid, clip)))


def main():
    zb = open(os.path.join(ROOT, SRC_ZIP[0]), "rb").read()
    if sha256b(zb) != SRC_ZIP[1]: sys.exit("%s: SHA-256 distinto del archivado" % SRC_ZIP[0])
    z = zipfile.ZipFile(io.BytesIO(zb))
    NORM = json.load(open(os.path.join(ROOT, "data/normals.json"), encoding="utf-8"))
    FD = json.load(open(os.path.join(ROOT, "data/frame_data.json"), encoding="utf-8"))
    files, infos = {}, {}
    for cid, conf in PERSONAJES.items():
        f, infos[cid] = integrar(cid, conf, z, NORM, FD); files.update(f)
    op = os.path.join(ROOT, "data/offline_assets.json")
    new_assets = [os.path.relpath(p, ROOT).replace(os.sep, "/") for p in files if p.endswith(".png")]
    files[op] = (json.dumps(offline_list(new_assets), indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    writes = []
    for p, data in files.items():
        old = open(p, "rb").read() if os.path.exists(p) else None
        if p == op and old is not None and json.loads(old) == json.loads(data): continue
        if old != data: writes.append(p)
    for cid, i in infos.items():
        print("%s: escala x%.4f (idle viejo %.1f px / guardia nueva %d px de la fuente); guardia aquí %d px; frente %d px" % (
            cid, i["K"], i["h_old"], i["H18"], i["body_h"], i["front"]))
        for g, (size, cell, cols) in i["sheets"].items():
            print("  hoja %-10s %dx%d celda %dx%d, %d cols" % (g, size[0], size[1], cell["w"], cell["h"], cols))
        print("  cabeza encontrada (correlación) por cuadro:", " ".join("%d:%.2f" % kv for kv in i["cab"].items()))
        for w in i["warn"]: print("  AVISO:", w)
        for k, m in i["moves"].items():
            print("  %-17s %-16s impacto %-6s caja %s" % (k, m["clip"], m.get("activeIdx"), m.get("hitbox") or ("hold %s" % m.get("hold"))))
    if CHECK:
        print("al día" if not writes else "DESACTUALIZADO: " + ", ".join(os.path.relpath(w, ROOT) for w in writes)); sys.exit(1 if writes else 0)
    for p in writes:
        with open(p, "wb") as fh: fh.write(files[p])
    print("escritos:", ", ".join(os.path.relpath(w, ROOT) for w in writes) if writes else "(nada; ya estaba al día)")


if __name__ == "__main__":
    main()
