#!/usr/bin/env python3
"""PERSONAJE NUEVO, todavía SIN NOMBRE: la «peleadora» (entrega del usuario 2026-12-12). Idempotente.
Uso (desde legend-of-presos/):  python3 -I tools/build_peleadora.py [--check] [--medir]

Entrega: sources/entregas_2026-12-12/peleadora_atlas_maestro_1.zip, archivado tal cual (se verifica su SHA-256):
peleadora_atlas_maestro.png (4096x3427, alfa SUAVE) + .json (219 cuadros: caja en el atlas, grupo de movimiento y su
recorte en 8 hojas fuente peleadora_sin_efectos_01..08.webp, que NO vienen) + la misma copia .jasso + LEEME_peleadora.txt.
El usuario la mandó como "Valentina Niebla", pero no es la Valentina Niebla del juego (pelo negro, traje blanco, 81
cuadros, que NO se toca). Decidió (2026-12-12): "que sean dos personajes" y "usar todo tal cual". Entra como PROVISIONAL:
id `peleadora`, nombre "Peleadora" (sale del JSON: "Atlas maestro — peleadora"); se puede elegir, no sale como rival
automático. TODO: VERIFICAR nombre, ficha y lugar en la historia.

Lo que la entrega NO dice y aquí se decide (TODO: VERIFICAR con el usuario):
 - Qué cuadros forman cada animación y en qué orden. Como en tools/build_personaje_maestro.py (mismo formato de JSON):
   orden de izquierda a derecha en cada fila de la hoja fuente (origen.recorte.x) y la fila de cada clip elegida a ojo
   (tabla CLIPS). Los índices de CLIPS son la posición (desde 0) en `frames` del JSON.
 - Pivote: la entrega no trae. Se mide en cada cuadro (ancla()): PIES = centro de las botas (franja de abajo); ATRAS = pie
   de atrás fijo (jab, agarre, palma); PECHO = la chamarra/camisa azul verdosa donde está en el idle (correr, patadas,
   patada aérea, barrida, gancho, embestida, patada voladora y súper: así el torso no brinca de lado entre cuadros);
   CAJA = centro de la silueta (salto, caídas, tendida); VUELO / X+vuelo = conserva la altura sobre el suelo de su fila
   de la hoja fuente (caída del K.O., gancho, rodillazo de la embestida y patada voladora, que suben dibujados).
 - Nombres: los del resto del elenco para los normales y descriptivos para los especiales (PROVISIONALES).
 - Dos atuendos: pantalón verde olivo con chamarra corta (guardia, golpes, reacciones) y pantalón gris oscuro con camisa
   (caminar, correr, victoria y varios ataques). El usuario pidió usarlo tal cual; cada clip sale de una sola fila.

Defectos de la entrega que se limpian:
 - Borde naranja (resto del fondo naranja) de 1 a 3 px alrededor de TODA la silueta, también en píxeles opacos (medido en
   el pantalón: 1.er px R-B ~70 con alfa ~135, 2.º px opaco R-B ~85, 3.º ~40; por dentro, 3-14). orilla(): el color de
   esos 3 px se toma del píxel de adentro más cercano (5.º px en adelante) y el 4.º se mezcla a la mitad. El alfa no se
   toca. Así el pelo sigue rojizo (su interior es pelo) y las agujetas rojas de las botas (adentro) se quedan.
 - Pedazos del cuadro vecino dentro del recorte (correr: 104, 105, 108, 109): sin_vecinos() + sueltos().
Escala: el idle mide ~304 px en la entrega; las hojas se reducen a 200 px de idle (como Joven elegante y el personaje
maestro) y renderScale 0.75 -> 150 px lógicos, como el resto del elenco (medido: La Sofi 150, La Tapia 150, Valentina
150.6, Wasita 149.4, Carmesí 147.4, Nadia 143.1).
Sin proyectil: las hojas son "sin efectos" (no traen energía dibujada); la palma (hoja 08 fila 1) es un golpe cercano.
Golpes: tiempos de las clases de data/normals.json y data/frame_data.json con las mismas fórmulas que
tools/build_personaje_maestro.py (DISEÑO, igual que el resto del elenco); cajas MEDIDAS del sprite en los cuadros de impacto.
Se usan 133 de los 219 cuadros. Sin usar (el motor no tiene esos estados o están repetidos): filas enteras: hoja 02 filas
1 y 3, hoja 03 filas 3 (entrada) y 4 (burla), hoja 04 fila 2 (caminar relajado), hoja 06 filas 1 y 2, hoja 07 filas 1, 3
y 4, hoja 08 fila 4 (correr con golpes). Sueltos: 0, 13 y 23 (guardia al inicio de su fila), 37-39 (antes y después del
salto), 46-48 (guardia de pie: el motor usa crouch_guard para toda guardia), 51 (coleta naranja chillón), 60 (inicio del
agarre), 110 y 114-116 (golpe en la cabeza y desplome).
"""
import hashlib, io, json, math, os, sys, zipfile
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import secuencia_arte_20261213 as secuencia_arte  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TOOL = "tools/build_peleadora.py"
CID, NAME = "peleadora", "Peleadora"
SRC_ZIP = ("sources/entregas_2026-12-12/peleadora_atlas_maestro_1.zip", "1b49c326891b882fe6bf2ec859452114c59a03b4f9f251d8e5ec1cd381c144bb")
SRC_JSON, SRC_PNG, N_FRAMES, HOJA = "peleadora_atlas_maestro.json", "peleadora_atlas_maestro.png", 219, "peleadora_sin_efectos_"
DST = os.path.join(ROOT, "assets/combat", CID)
THR, SRC_H, TARGET_H, MARGIN, MAXSIDE = 40, 200, 150, 2, 4096   # alfa de silueta; alto del idle en las hojas; alto lógico; margen; lado máx.
MINFRAC = 0.015
ORILLA, MEZCLA, RELLENO = 3, 0.5, 64     # px del borde con color del fondo; mezcla del 4.º px; pasadas máx. de relleno
PROT_MIN = 0.02                  # fracción del idle: si delante de él sobresale menos, la caja usa la franja frontal
ALTO = 0.55                      # modo "alto": fracción de arriba del cuadro que cubre la caja
CHECK, MEDIR = "--check" in sys.argv, "--medir" in sys.argv


def F(*idx, m=""): return [(i, m) for i in idx]


# clip -> (cuadros [(índice, ancla)], fps, banderas). Ancla por omisión: PIES.
CLIPS = {
    "idle":          (F(78, 80, 85, 81, 82, 83, 84, 79), 10, {"loop": True}),                    # hoja 04 fila 1 (guardia)
    "walk":          (F(94, 95, 96, 101, 97, 98, 99, 100), 12, {"loop": True}),                  # hoja 04 fila 3 (en guardia, ropa gris)
    "run":           (F(106, 107, 102, 103, 108, 109, 104, 105, m="pecho"), 14, {"loop": True}),  # hoja 04 fila 4 (ropa gris)
    # sin el 51: su coleta sale naranja chillón (el color del dibujo, no el borde) y es el cuadro que se queda en pantalla
    "crouch_guard":  (F(49, 50), 14, {"loop": False, "hold": True}),                              # final de hoja 02 fila 4
    # sin el agachado previo (37) ni el aterrizaje (39, 38): el clip se reinicia al despegar y dura todo el vuelo
    "jump_mobility": (F(36, 34, 33, 35, m="caja"), 10, {"loop": False, "hold": True}),            # hoja 02 fila 2
    "hurt":          (F(111, 113, 112), 14, {"hold": True}),                                      # hoja 05 fila 1
    "damage_fall":   (F(117, 118, 119, m="caja"), 12, {"loop": False, "hold": True}),             # hoja 05 fila 2
    "down":          (F(123, m="caja"), 10, {"hold": True, "lying": True}),
    "ko_fall":       (F(117, m="caja") + F(118, 119, m="vuelo") + F(120, 121, 122, 123, m="caja"), 12, {"loop": False, "hold": True}),
    # la levantada dura lo que este clip (motor: ceil(60/fps*n)): 6 cuadros a 19 fps = 19 frames, como el resto del elenco
    "recovery_pose": (F(129, 128, 127, 126, 125, 124), 19, {"loop": False}),                      # hoja 05 fila 3
    "victory_pose":  (F(169, 176, 171, 172, 170, 173, 174, 175), 10, {"loop": False, "hold": True}),  # hoja 07 fila 2 (ropa gris)
    "dizzy":         (F(131, 135, 134, 133, 130, 132), 8, {"loop": True}),                        # hoja 05 fila 4
    "front_grab":    (F(61, 62, 59, 63, 65, 64, m="atras"), 12, {"loop": False}),                 # hoja 03 fila 2
    "atk_lp":        (F(1, 4, 5, 2, 3, m="atras"), 18, {"loop": False}),                          # hoja 01 fila 1
    "atk_hp":        (F(7, 9, 6, 11, 10, 12, 8), 16, {"loop": False}),                            # hoja 01 fila 2
    "atk_lk":        (F(14, 17, 15, 18, 16, m="pecho"), 18, {"loop": False}),                     # hoja 01 fila 3
    "atk_hk":        (F(22, 19, 20, 24, 26, 25, 21, m="pecho"), 16, {"loop": False}),             # hoja 01 fila 4
    "atk_jk":        (F(149, 151, 152, m="pecho"), 14, {"loop": False}),                          # hoja 06 fila 3
    "atk_sweep":     (F(52, 54, 57, 58, 56, 55, 53, m="pecho"), 16, {"loop": False}),             # hoja 03 fila 1
    "atk_palm":      (F(188, 190, 192, 189, 191, 193, 194, m="atras"), 14, {"loop": False}),      # hoja 08 fila 1
    # los que suben dibujados (26-31 px de la entrega) conservan esa altura; el resto, en el piso
    "atk_upper":     (F(202, 200, 199, m="pecho") + F(198, 196, 195, 197, m="pecho+vuelo") + F(201, m="pecho"), 14, {"loop": False}),  # hoja 08 fila 2
    "atk_rush":      (F(205, 210, 207, 209, 208, 204, m="pecho") + F(203, m="pecho+vuelo") + F(206, m="pecho"), 16, {"loop": False}),  # hoja 08 fila 3
    "atk_flykick":   (F(150, 148, 149, m="pecho") + F(151, 152, m="pecho+vuelo") + F(153, m="pecho"), 14, {"loop": False}),  # hoja 06 fila 3
    "atk_super":     (F(159, 156, 155, 154, 157, 160, 158, m="pecho"), 12, {"loop": False}),      # hoja 06 fila 4
    # 2026-12-13: filas que antes quedaban sin usar. Entrada del primer round y la secuencia de 3 etapas con su propio arte.
    "intro":         (F(66, 67, 68, 69, 71, 70, 72), 10, {"loop": False, "hold": True}),           # hoja 03 fila 3 (entrada)
    "atk_seq1":      (F(137, 136, 138, 140, 139, m="atras"), 16, {"loop": False}),                 # hoja 06 fila 1 (puño con paso)
    "atk_seq2":      (F(212, 213, 211, 215, 216, 218, 217, 214, m="pecho"), 16, {"loop": False}),  # hoja 08 fila 4 (golpes corriendo)
    "atk_seq3":      (F(142, m="pecho") + F(141, 146, 143, 147, 145, m="pecho+vuelo") + F(144, m="pecho"), 14, {"loop": False}),  # hoja 06 fila 2
}
# "vuelo" / "X+vuelo": el pie queda a la altura que tiene en su fila respecto al piso de este cuadro de la misma fila
# (MEDIDO en la hoja fuente: 118/119 suben 24/34 px sobre el 117; 198-197 suben 26-31 px; el 203, 30; 151/152, ~70)
VUELO_REF = {118: 117, 119: 117, 198: 200, 196: 200, 195: 200, 197: 200, 203: 204, 151: 150, 152: 150,
             141: 144, 146: 144, 143: 144, 147: 144, 145: 144}            # 2026-12-13: brinco de atk_seq3 (hoja 06 fila 2)
GROUPS = {   # hoja -> clips (celda uniforme por hoja = la pose más grande del grupo)
    "base":        ["idle", "walk", "crouch_guard", "hurt", "dizzy", "victory_pose", "intro"],
    "suelo":       ["jump_mobility", "damage_fall", "down", "ko_fall", "recovery_pose"],
    "golpes":      ["atk_lp", "atk_hp", "atk_lk", "atk_hk", "front_grab", "atk_jk", "run", "atk_sweep"],
    "especiales":  ["atk_palm", "atk_upper", "atk_rush", "atk_flykick", "atk_super"],
    "secuencia":   ["atk_seq1", "atk_seq2", "atk_seq3"],
}

SP = ["golpe_palma", "gancho_ascendente", "embestida", "barrida", "patada_voladora"]
SUPER = "punetazo_carrera"
NAME_SRC = "PROVISIONAL (%s): normales con el nombre que usa el resto del elenco; especiales descriptivos. TODO: VERIFICAR con el usuario" % TOOL
CINE_SUPER = {"kind": "super", "zoom": 1.85, "freeze": 46, "dur": 74}     # el mismo de los súper del elenco
MOVES = {
    "punch":       {"clip": "atk_lp", "cls": "jab", "hit": [2, 2], "mode": "", "damage": 12, "guardType": "high", "name": "Puño",
                    "cancelInto": ["kick", "heavy_punch", "heavy_kick"] + SP},
    "kick":        {"clip": "atk_lk", "cls": "kick", "hit": [2, 2], "mode": "", "damage": 16, "guardType": "high", "name": "Patada",
                    "cancelInto": ["heavy_kick"] + SP},
    "heavy_punch": {"clip": "atk_hp", "cls": "fuerte", "hit": [4, 5], "mode": "", "guardType": "high", "name": "Golpe fuerte",
                    "cancelInto": SP},
    "heavy_kick":  {"clip": "atk_hk", "cls": "patada_fuerte", "hit": [3, 4], "mode": "", "guardType": "high", "name": "Patada fuerte",
                    "cancelInto": SP},
    "j_kick":      {"clip": "atk_jk", "cls": "aire_k", "hit": [1, 2], "mode": "", "damage": 14, "guardType": "overhead", "air": True,
                    "name": "Patada Aérea", "extra": {"hitstun": 15, "blockstun": 10, "hitstop": 6, "pushHit": 3, "pushBlock": 3}},
    "golpe_palma":       {"clip": "atk_palm", "fd": "especial", "hit": [3, 5], "mode": "", "guardType": "high", "name": "Golpe de palma",
                          "raw": {"damage": 20, "hitstop": 9, "pushHit": 7, "pushBlock": 4, "special": True, "meterCost": 0,
                                  "cancelInto": [SUPER]}},
    "gancho_ascendente": {"clip": "atk_upper", "fd": "especial_lanzador", "hit": [3, 5], "mode": "alto", "guardType": "high",
                          "name": "Gancho ascendente",
                          "raw": {"damage": 26, "hitstun": 18, "hitstop": 8, "pushHit": 3, "pushBlock": 3, "pushY": -11,
                                  "launcher": True, "special": True, "meterCost": 0, "invuln": True, "invulnFrames": 8,
                                  "cancelInto": [SUPER]}},
    "embestida":         {"clip": "atk_rush", "fd": "especial", "hit": [3, 4], "mode": "", "guardType": "high", "name": "Embestida",
                          "raw": {"damage": 22, "hitstop": 9, "pushHit": 6, "pushBlock": 4, "special": True, "meterCost": 0,
                                  "advance": 6, "advanceFrames": [1, 4], "cancelInto": [SUPER]}},
    "barrida":           {"clip": "atk_sweep", "fd": "especial_bajo", "hit": [2, 4], "mode": "", "guardType": "low", "name": "Barrida",
                          "raw": {"damage": 18, "hitstun": 18, "hitstop": 8, "pushHit": 4, "pushBlock": 3, "pushY": -4,
                                  "knockdown": True, "special": True, "meterCost": 0}},   # sin cancelar a súper (derriba), como Joven
    "patada_voladora":   {"clip": "atk_flykick", "fd": "especial", "hit": [3, 4], "mode": "", "guardType": "high", "name": "Patada voladora",
                          "raw": {"damage": 20, "hitstop": 9, "pushHit": 5, "pushBlock": 4, "special": True, "meterCost": 0,
                                  "advance": 4, "advanceFrames": [1, 4], "cancelInto": [SUPER]}},
    SUPER:               {"clip": "atk_super", "fd": "super", "hit": [5, 5], "mode": "", "guardType": "high", "name": "Puñetazo de carrera",
                          "raw": {"damage": 55, "hitstop": 14, "pushHit": 8, "pushBlock": 3, "super": True, "meterCost": 100,
                                  "invuln": True, "invulnFrames": 22, "advance": 6, "advanceFrames": [1, 5], "cinematic": CINE_SUPER}},
}
THROW = {"type": "throw", "clip": "front_grab", "range": 70, "damage": 30, "tossX": 8, "tossY": -10, "tossFrame": 4,
         "hitstop": 10, "name": "Agarre"}      # hold = MEDIDO (mano en front_grab[0])
INPUTS = {"grounded": {"punch": "punch", "kick": "kick"}, "air": {"kick": "j_kick"},
          "forward": {"punch": "heavy_punch", "kick": "heavy_kick"},
          "specials": [{"motion": "qcf", "button": "punch", "move": "golpe_palma"},
                       {"motion": "dp", "button": "punch", "move": "gancho_ascendente"},
                       {"motion": "qcf", "button": "kick", "move": "embestida"},
                       {"motion": "qcb", "button": "kick", "move": "barrida"},
                       {"motion": "dp", "button": "kick", "move": "patada_voladora"}],
          "supers": [{"motion": "qcf2", "button": "punch", "move": SUPER}], "hidden": []}
STYLE = {"walk": 2.6, "run": 4.6, "jumpNormal": -15, "jumpHigh": -18.5, "airMove": 1.9}   # = data/config.json physics


def sha256b(b): return hashlib.sha256(b).hexdigest()


def bbox(a, thr=THR):
    m = a[..., 3] > thr; ys = np.nonzero(m.any(1))[0]; xs = np.nonzero(m.any(0))[0]
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(ys) else None


# ---------------------------------------------------------------- máscaras (numpy puro: el proyecto no usa scipy)
def lab_(rgb):
    """sRGB (uint8) -> L*, a*, b* (D65)"""
    c = rgb.astype(np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    X = lin @ np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750],
                        [0.0193339, 0.1191920, 0.9503041]]).T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(X > 216 / 24389, np.cbrt(X), (24389 / 27 * X + 16) / 116)
    return 116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])


def componentes(m, conn=8):
    """etiquetas de componentes conexas (0 = fondo) por tramos de fila + unión-búsqueda, y {etiqueta: tamaño}"""
    H, W = m.shape
    d = np.diff(np.pad(m.astype(np.int8), ((0, 0), (1, 1))), axis=1)
    sr, sc = np.nonzero(d == 1); _, ec = np.nonzero(d == -1)          # tramos [sc, ec) por fila, en orden
    n = len(sr)
    if not n: return np.zeros((H, W), np.int64), {}
    par = list(range(n))

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    first = np.searchsorted(sr, np.arange(H + 1)).tolist(); scl = sc.tolist(); ecl = ec.tolist(); tol = 1 if conn == 8 else 0
    for y in range(1, H):
        i, i1, j, j1 = first[y - 1], first[y], first[y], first[y + 1]
        while i < i1 and j < j1:
            if scl[i] < ecl[j] + tol and scl[j] < ecl[i] + tol:
                ri, rj = find(i), find(j)
                if ri != rj: par[max(ri, rj)] = min(ri, rj)
            if ecl[i] < ecl[j]: i += 1
            else: j += 1
    raiz = np.array([find(k) for k in range(n)], np.int64) + 1
    mk = np.zeros((H, W + 1), np.int64)
    np.add.at(mk, (sr, sc), raiz); np.add.at(mk, (sr, ec), -raiz)
    lab = np.cumsum(mk, axis=1)[:, :W]
    u, c = np.unique(lab[m], return_counts=True)
    return lab, dict(zip(u.tolist(), c.tolist()))


def mover(a, dy, dx):
    """a desplazado (dy, dx) SIN dar la vuelta: lo que entra por el borde es 0"""
    o = np.zeros_like(a); H, W = a.shape[:2]
    o[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)] = a[max(0, -dy):H + min(0, -dy), max(0, -dx):W + min(0, -dx)]
    return o


def orilla(c):
    """quita el borde naranja (ver el docstring): RGB de los ORILLA px de la orilla = el del píxel de adentro más cercano
    (distancia de 4 vecinos > ORILLA+1), el siguiente px se mezcla a MEZCLA. El alfa no cambia. Devuelve (img, px tocados)."""
    op = c[..., 3] > 0; d = np.zeros(op.shape, np.int32); cur = op.copy()
    for k in range(1, ORILLA + 3):
        e = cur & mover(cur, 1, 0) & mover(cur, -1, 0) & mover(cur, 0, 1) & mover(cur, 0, -1); d[cur & ~e] = k; cur = e
    d[cur] = ORILLA + 3
    acc = np.where((d > ORILLA + 1)[..., None], c[..., :3].astype(np.float64), 0.0); have = d > ORILLA + 1
    for _ in range(RELLENO):            # relleno hacia afuera: promedio de los vecinos (8) que ya tienen color limpio
        falta = op & ~have
        if not falta.any(): break
        s = np.zeros_like(acc); n = np.zeros(op.shape)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            s += mover(acc, dy, dx); n += mover(have, dy, dx)
        nuevo = falta & (n > 0)
        if not nuevo.any(): break
        acc[nuevo] = s[nuevo] / n[nuevo][:, None]; have = have | nuevo
    out = c[..., :3].astype(np.float64)
    m3 = op & (d <= ORILLA) & have; m4 = op & (d == ORILLA + 1) & have
    out[m3] = acc[m3]; out[m4] = MEZCLA * out[m4] + (1 - MEZCLA) * acc[m4]
    o = c.copy(); o[..., :3] = np.clip(np.round(out), 0, 255).astype(np.uint8)
    return o, int(m3.sum() + m4.sum())


def sin_vecinos(meta, i, c):
    """quita los pedazos (no el cuerpo principal) que caen >= 60 % dentro de la parte del recorte que se encima con el recorte
    de otro cuadro de la misma hoja: son brazos/pies del cuadro vecino"""
    f = meta["frames"][i]; rc = f["origen"]["recorte"]; ov = np.zeros(c.shape[:2], bool)
    for j, g in enumerate(meta["frames"]):
        if j == i or hoja(g) != hoja(f): continue
        r2 = g["origen"]["recorte"]
        x0, x1 = max(rc["x"], r2["x"]), min(rc["x"] + rc["w"], r2["x"] + r2["w"]); y0, y1 = max(rc["y"], r2["y"]), min(rc["y"] + rc["h"], r2["y"] + r2["h"])
        if x0 < x1 and y0 < y1: ov[y0 - rc["y"]:y1 - rc["y"], x0 - rc["x"]:x1 - rc["x"]] = True
    op = c[..., 3] > 0
    if not (ov & op).any(): return c, 0
    lb, n = componentes(op); main = max(n, key=n.get)
    drop = [k for k in n if k != main and int((ov & (lb == k)).sum()) >= 0.6 * n[k]]
    dm = np.isin(lb, drop) & op; c = c.copy(); c[dm] = 0
    return c, int(dm.sum())


def sueltos(a):
    """quita pedazos sueltos chicos (< 30 px o < 1.5 % del más grande)"""
    op = a[..., 3] > 0; lb, n = componentes(op)
    if not n: return a, 0
    big = max(n.values()); drop = [k for k, v in n.items() if v < max(30, MINFRAC * big)]
    dm = np.isin(lb, drop) & op; a = a.copy(); a[dm] = 0
    return a, int(dm.sum())


# ---------------------------------------------------------------- fuente
def load_source():
    p = os.path.join(ROOT, SRC_ZIP[0])
    if not os.path.exists(p): sys.exit("falta la fuente %s (sha256 %s)" % (p, SRC_ZIP[1]))
    if sha256b(open(p, "rb").read()) != SRC_ZIP[1]: sys.exit("%s no coincide con su SHA-256" % SRC_ZIP[0])
    with zipfile.ZipFile(p) as z:
        meta = json.loads(z.read(SRC_JSON))
        atlas = np.array(Image.open(io.BytesIO(z.read(SRC_PNG))).convert("RGBA"))
    if meta.get("total_frames") != len(meta["frames"]) or len(meta["frames"]) != N_FRAMES: sys.exit("la entrega ya no trae %d cuadros" % N_FRAMES)
    for i, f in enumerate(meta["frames"]):
        rc = f["origen"]["recorte"]
        if (rc["w"], rc["h"]) != (f["w"], f["h"]): sys.exit("cuadro %d: recorte de tamaño distinto" % i)
        if not f["origen"]["hoja"].startswith(HOJA): sys.exit("cuadro %d: hoja fuente inesperada %s" % (i, f["origen"]["hoja"]))
    return meta, atlas


def hoja(f): return int(f["origen"]["hoja"][len(HOJA):][:2])


def recorte(meta, A, i):
    f = meta["frames"][i]; return A[f["y"]:f["y"] + f["h"], f["x"]:f["x"] + f["w"]]


def piso_y_pies(c, banda):
    """fila del piso (último renglón con >= 3 px oscuros: botas), x de las botas en la franja de abajo y caja del cuerpo"""
    op = c[..., 3] > THR; osc = op & (lab_(c[..., :3])[0] < 35)
    filas = np.nonzero(osc.sum(1) >= 3)[0]
    if not len(filas): filas = np.nonzero(op.sum(1) >= 3)[0]
    bot = int(filas.max()); f0 = max(0, bot - banda + 1); cont = osc[f0:bot + 1]
    if cont.sum() < 4: cont = op[f0:bot + 1]
    xs = np.nonzero(cont.any(0))[0]; bx = np.nonzero(op.any(0))[0]
    return bot, int(xs.min()), int(xs.max()) + 1, int(bx.min()), int(bx.max()) + 1


def pecho(c):
    """x del pecho: mediana de lo azul verdoso (chamarra o camisa; a* < -5 y b* < -3): solo la ropa de arriba es de ese color"""
    op = c[..., 3] > THR; _, a, b = lab_(c[..., :3]); ys, xs = np.nonzero(op & (a < -5) & (b < -3))
    if len(xs) < 50: sys.exit("sin chamarra/camisa visible para el ancla 'pecho'")
    return float(np.median(xs))


def escalar(c, px, py, k):
    """reduce el cuadro x k (LANCZOS premultiplicado) dejando el pivote (px, py) EXACTO en un píxel entero.
    Devuelve (img recortada a lo visible, PX, PY)."""
    P = 8; a = np.pad(c, ((P, P), (P, P), (0, 0))); px += P; py += P; H, W = a.shape[:2]
    X, Y = int(math.floor(px * k)), int(math.floor(py * k)); bx0, by0 = px - X / k, py - Y / k     # caja desde >= 0
    ow, oh = int((W - bx0) * k), int((H - by0) * k)
    im = Image.fromarray(a, "RGBA").convert("RGBa").resize((ow, oh), Image.LANCZOS, box=(bx0, by0, bx0 + ow / k, by0 + oh / k))
    o = np.array(im.convert("RGBA")); o[o[..., 3] < 8] = 0
    b = bbox(o, 0); return o[b[1]:b[3], b[0]:b[2]], X - b[0], Y - b[1]


def build():
    meta, A = load_source()
    est = {"orilla": 0, "vecinos": 0, "sueltos": 0}
    IMG = {}                              # (índice, ancla) -> (recorte limpio a resolución de la entrega, x0, y0 en su hoja)
    for frs, _, _ in CLIPS.values():
        for key in frs:
            if key in IMG: continue
            i, modo = key; f = meta["frames"][i]
            c, nv = sin_vecinos(meta, i, recorte(meta, A, i).copy()); est["vecinos"] += nv
            c, nq = sueltos(c); est["sueltos"] += nq
            c, no = orilla(c); est["orilla"] += no
            IMG[key] = (c, f["origen"]["recorte"]["x"], f["origen"]["recorte"]["y"])
    # ---- referencia: idle[0] (alto, franja de pies, media separación de los pies)
    k0 = CLIPS["idle"][0][0]; c0 = IMG[k0][0]; ys0 = np.nonzero((c0[..., 3] > THR).any(1))[0]
    idle_h = piso_y_pies(c0, 1)[0] + 1 - int(ys0.min()); BANDA = max(3, int(round(0.07 * idle_h)))
    _, ix0, ix1, _, _ = piso_y_pies(c0, BANDA); D = (ix1 - ix0) / 2; kesc = SRC_H / idle_h; T0 = pecho(c0) - (ix0 + ix1) / 2

    def ancla(key):
        (i, modo), (c, x0, y0) = key, IMG[key]; bot, cx0, cx1, bx0, bx1 = piso_y_pies(c, BANDA); py = bot + 1
        base, vuelo = ("caja", True) if modo == "vuelo" else (modo[:-len("+vuelo")], True) if modo.endswith("+vuelo") else (modo, False)
        if base in ("", "pies"): px = (cx0 + cx1) / 2
        elif base == "atras": px = cx0 + D
        elif base == "caja": px = (bx0 + bx1) / 2
        elif base == "pecho": px = pecho(c) - T0   # el pecho queda donde está en el idle
        else: sys.exit("ancla desconocida " + modo)
        if vuelo:
            rk = next(k for k in IMG if k[0] == VUELO_REF[i]); cr, _, yr = IMG[rk]; py = yr + piso_y_pies(cr, BANDA)[0] + 1 - y0
            if py < bot + 1: sys.exit("cuadro %d: 'vuelo' quedaría bajo el piso" % i)
        return px, py
    PIV = {key: ancla(key) for key in IMG}
    FR = {key: escalar(IMG[key][0], PIV[key][0], PIV[key][1], kesc) for key in IMG}

    # ---- hojas: celda uniforme por grupo; cada cuadro con su pivote en (L, T) de la celda
    sheets, where, atl = {}, {}, {}
    for g, cl in GROUPS.items():
        keys = []
        for c in cl:
            for key in CLIPS[c][0]:
                if key not in keys: keys.append(key)
        L = max(FR[q][1] for q in keys) + MARGIN; Rr = max(FR[q][0].shape[1] - FR[q][1] for q in keys) + MARGIN
        T = max(FR[q][2] for q in keys) + MARGIN; B = max(0, max(FR[q][0].shape[0] - FR[q][2] for q in keys)) + MARGIN
        cw, ch = L + Rr, T + B; uniq, index = [], {}
        for q in keys:
            o, PX, PY = FR[q]; cell = np.zeros((ch, cw, 4), np.uint8); cell[T - PY:T - PY + o.shape[0], L - PX:L - PX + o.shape[1]] = o
            h = sha256b(cell.tobytes())
            if h not in index: index[h] = len(uniq); uniq.append(cell)
            where[q + (g,)] = index[h]
        n = len(uniq); cols = max(1, min(n, MAXSIDE // cw, int(round(math.sqrt(n * ch / cw))))); rows = (n + cols - 1) // cols
        if cols * cw > MAXSIDE or rows * ch > MAXSIDE: sys.exit("la hoja %s pasa de %d px" % (g, MAXSIDE))
        sheet = np.zeros((rows * ch, cols * cw, 4), np.uint8)
        for j, cell in enumerate(uniq): sheet[(j // cols) * ch:(j // cols + 1) * ch, (j % cols) * cw:(j % cols + 1) * cw] = cell
        sheets[g] = Image.fromarray(sheet, "RGBA")
        atl[g] = {"file": "%s_%s.png" % (CID, g), "columns": cols, "rows": rows, "cell": {"w": cw, "h": ch},
                  "anchor": {"x": round(L / cw, 6), "y": round(T / ch, 6)}, "_LT": (L, T)}
    clips = {}
    for g, cl in GROUPS.items():
        for c in cl:
            frs, fps, flags = CLIPS[c]; d = {"atlas": g, "fps": fps}; d.update(flags)
            d["frames"] = [where[q + (g,)] for q in frs]
            d["_src"] = ["%d%s" % (i, " " + m if m else "") for i, m in frs]; clips[c] = d
    if set(clips) != set(CLIPS): sys.exit("hay clips sin hoja: %s" % sorted(set(CLIPS) - set(clips)))
    clips = {c: clips[c] for c in CLIPS}

    # ---- golpes (mismo método que tools/build_personaje_maestro.py, en coordenadas del pivote de cada cuadro)
    oi, PXi, PYi = FR[k0]; ib = bbox(oi); body_h = ib[3] - ib[1]; rs = round(TARGET_H / body_h, 4)
    front = ib[2] - PXi; REACH = max(8, int(round(0.30 * body_h))); MAXH = int(round(0.40 * body_h))
    PROT = int(round(PROT_MIN * (oi[..., 3] > THR).sum()))   # menos que esto delante del idle = casi nada
    NORM = json.load(open(os.path.join(ROOT, "data/normals.json"), encoding="utf-8"))
    FD = json.load(open(os.path.join(ROOT, "data/frame_data.json"), encoding="utf-8")); pad = NORM.get("hitboxPad", 4); warn = []
    if MEDIR:   # alcance (px de las hojas, desde el pivote) y altura sobre el piso de cada cuadro de los clips de ataque
        for c, (frs, _, _) in CLIPS.items():
            if not (c.startswith("atk_") or c == "front_grab"): continue
            print("%-12s" % c, "  ".join("%d:%+d/%d^%d" % (k[0], bbox(FR[k][0])[2] - FR[k][1] - front, bbox(FR[k][0])[2] - FR[k][1],
                                                            FR[k][2] - bbox(FR[k][0])[3]) for k in frs))
        print("front del idle = %d px; idle %d px en la entrega" % (front, idle_h))

    def measure(clip, hit, mode):
        boxes = []
        for lf in range(hit[0], hit[1] + 1):
            o, PX, PY = FR[CLIPS[clip][0][lf]]; b = bbox(o); m = o[..., 3] > THR
            if mode == "alto": x0, y0, x1, y1 = PX, b[1], b[2], min(b[3], b[1] + int(round(ALTO * body_h)))
            else:
                xt = PX + front if mode == "fx" else max(PX + front, b[2] - REACH); xt = min(max(xt, 0), b[2])
                sub = m[b[1]:b[3], xt:b[2]]; ys, xs = np.nonzero(sub)
                if len(ys) < PROT:
                    warn.append("%s[%d]: %s; caja = franja frontal de %d px" % (clip, lf, "sobresale del idle solo %d px" % len(ys) if len(ys) else "no sobresale del idle", REACH))
                    xt = max(0, b[2] - REACH); sub = m[b[1]:b[3], xt:b[2]]; ys, xs = np.nonzero(sub)
                ys = ys + b[1]; xs = xs + xt
                if ys.max() - ys.min() + 1 > MAXH:
                    tip = np.nonzero(m[b[1]:b[3], b[2] - 1])[0] + b[1]; cy = tip.mean(); keep = np.abs(ys - cy) <= MAXH / 2; ys, xs = ys[keep], xs[keep]
                x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
            boxes.append(((x0 - PX) * rs, (y0 - PY) * rs, (x1 - PX) * rs, (y1 - PY) * rs))
        x0 = min(q[0] for q in boxes); y0 = min(q[1] for q in boxes); x1 = max(q[2] for q in boxes); y1 = max(q[3] for q in boxes)
        hb = {"x": int(math.floor(x0)) - pad, "y": int(math.floor(y0)) - pad, "w": int(math.ceil(x1 - x0)) + 2 * pad, "h": int(math.ceil(y1 - y0)) + 2 * pad}
        if hb["h"] < 20: d = 20 - hb["h"]; hb["y"] -= d // 2; hb["h"] = 20
        if hb["w"] < 16: hb["w"] = 16
        return hb

    moves = {}
    for name, ms in MOVES.items():
        n = len(CLIPS[ms["clip"]][0]); a0, a1 = ms["hit"]; mv = {}
        if a1 >= n or a0 > a1: sys.exit("%s: impacto fuera del clip" % name)
        if ms.get("cls"):      # normal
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
            A_ = max(C["active"], a1 - a0 + 1); Rc = max(C["recovery"], n - 1 - a1); left = A_ + Rc - 1
            mv["frames"] = {"startup": S, "active": A_, "recovery": Rc}; mv.update(raw)
            if "advBlock" in C: mv["blockstun"] = max(4, C["advBlock"] + left)
            if "advHit" in C and not (raw.get("launcher") or raw.get("knockdown")): mv["hitstun"] = C["advHit"] + left
            if raw.get("cancelInto"): mv["cancelFrames"] = [S + 1, S + A_ + 2]
            mv.setdefault("pushY", 0); cls = ms["fd"]
        mv.update({"clip": ms["clip"], "activeIdx": [a0, a1], "guardType": ms["guardType"], "name": ms["name"], "nameSrc": NAME_SRC})
        mv["hitbox"] = measure(ms["clip"], ms["hit"], ms["mode"])
        mv["_measure"] = "%s: caja medida del sprite en %s%s (modo '%s') + %d px" % (TOOL, ms["clip"], ms["hit"], ms["mode"], pad)
        mv["_timing"] = "%s: clase %s; daño y empuje = DISEÑO (TODO: VERIFICAR jugando)" % (TOOL, cls)
        moves[name] = mv

    # ---- agarre: distancia a la que queda el rival = alcance de la mano en front_grab[0] (lo sujeta) — MEDIDO
    og, PXg, _ = FR[CLIPS["front_grab"][0][0]]; hand = bbox(og)[2] - PXg
    th = {k: v for k, v in THROW.items()}; th["hold"] = int(round(hand * rs))
    th.update({"nameSrc": NAME_SRC, "_measure": "%s: hold = alcance de la mano en front_grab[0] (%d px de la hoja)" % (TOOL, hand)})
    moves = dict(list(moves.items())[:5] + [("throw", th)] + list(moves.items())[5:])
    inputs = json.loads(json.dumps(INPUTS))
    secuencia_arte.aplicar(moves, inputs, [("atk_seq1", [3], "", "hoja 06 fila 1"), ("atk_seq2", [4, 5], "", "hoja 08 fila 4"),
                                           ("atk_seq3", [3, 4], "", "hoja 06 fila 2")],
                           measure, lambda c: len(CLIPS[c][0]), FD, TOOL)

    # ---- ficha / retrato: silueta del idle[0]
    b0 = atl["base"]; L0, T0b = b0["_LT"]; f0 = clips["idle"]["frames"][0]; cols0 = b0["columns"]; cw0, ch0 = b0["cell"]["w"], b0["cell"]["h"]
    ox, oy = (f0 % cols0) * cw0 + L0 - PXi + ib[0], (f0 // cols0) * ch0 + T0b - PYi + ib[1]
    head = int(round(0.42 * body_h)); hx = int(round(ox + (ib[2] - ib[0]) / 2 - head / 2))
    for g in atl: atl[g].pop("_LT")
    char = {
        "id": CID, "displayName": NAME,
        "source": "ZIP del usuario sources/entregas_2026-12-12/%s (sha256 %s): atlas %dx%d con %d cuadros recortados de 8 hojas "
                  "fuente (no vienen). Hojas de aquí = los cuadros usados, LIMPIOS (borde naranja; ver %s) y reducidos a %d px de "
                  "alto de idle." % (os.path.basename(SRC_ZIP[0]), SRC_ZIP[1], A.shape[1], A.shape[0], N_FRAMES, TOOL, SRC_H),
        "_generated": "GENERADO por %s: no editar a mano." % TOOL,
        "_frame_data_status": "PROVISIONAL: personaje nuevo SIN NOMBRE (el usuario la mandó como Valentina Niebla y decidió que sean "
                              "dos personajes, 2026-12-12). Animaciones armadas a ojo con las filas de las hojas fuente; golpes con "
                              "nombres provisionales; tiempos = clases del elenco y daños de DISEÑO; cajas MEDIDAS. Mezcla dos atuendos "
                              "(así lo pidió el usuario). TODO: VERIFICAR jugando y con el usuario.",
        "frameSize": dict(b0["cell"]), "anchor": dict(b0["anchor"]),
        "pivot_note": "la entrega no trae pivote: se mide en cada cuadro (%s, ancla()): pies = centro de las botas, atras = pie de "
                      "atrás fijo, pecho = chamarra donde está en el idle, caja = centro de la silueta, vuelo = altura sobre el suelo "
                      "de su fila. Miran a la DERECHA." % TOOL,
        "pivotMode": "frame_bottom_center", "renderScale": rs,
        "_renderScaleDoc": "alto del idle %d px en las hojas (%d en la entrega) -> %d px lógicos (como el resto del elenco)" % (body_h, idle_h, TARGET_H),
        "atlases": atl, "style": STYLE, "clips": clips, "inputs": inputs, "moves": moves,
        "portrait": {"atlas": "base", "frame": f0, "head": [hx, oy, head, head], "body": [ox, oy, ib[2] - ib[0], body_h],
                     "_doc": "%s: body = silueta del idle[0]; head = cuadrado de 0.42 x alto en la parte alta." % TOOL},
    }
    return sheets, char, warn, est, FR


def same_img(path, im):
    if not os.path.exists(path): return None
    old = open(path, "rb").read(); o = Image.open(io.BytesIO(old)).convert("RGBA")
    return old if o.size == im.size and o.tobytes() == im.tobytes() else None


def encode(im):
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True); return buf.getvalue()


def offline_list(extra):
    out = set(extra)
    for r, _, fs in os.walk(os.path.join(ROOT, "assets")):
        for f in fs:
            rp = os.path.relpath(os.path.join(r, f), ROOT).replace(os.sep, "/")
            if not (rp.startswith("assets/icons/") or rp.endswith(".txt")): out.add(rp)
    return sorted(out)


def main():
    sheets, char, warn, est, _ = build()
    if MEDIR: return
    writes, stale, files = [], [], {}
    for g, im in sheets.items():
        p = os.path.join(DST, char["atlases"][g]["file"]); data = same_img(p, im) or encode(im)
        char["atlases"][g]["sha256"] = sha256b(data); files[p] = data
    cj = os.path.join(DST, CID + ".char.json"); files[cj] = (json.dumps(char, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    # roster
    rp = os.path.join(ROOT, "data/roster.json"); rtxt0 = open(rp, encoding="utf-8").read(); RO = json.loads(rtxt0)
    entry = {"id": CID, "name": NAME, "dir": "assets/combat/%s/" % CID, "char": CID + ".char.json", "status": "playable", "provisional": True,
             "origen": "ZIP del usuario %s (sources/entregas_2026-12-12/); hojas y char.json de %s" % (os.path.basename(SRC_ZIP[0]), TOOL),
             "notes": "Personaje NUEVO (2026-12-12), PROVISIONAL y SIN NOMBRE: el usuario la mandó como \"Valentina Niebla\" y decidió "
                      "que sean dos personajes (la Valentina Niebla de antes no cambia). Falta nombre, ficha y lugar en la historia "
                      "(TODO: VERIFICAR con el usuario). Se puede elegir; no sale como rival automático. Animaciones armadas a ojo; "
                      "frame-data y daños = DISEÑO. GENERADO por %s: no editar a mano." % TOOL,
             "perfil": {"reo": None, "celda": None, "alias": None, "src": "sin expediente (personaje nuevo)"}}
    lst = RO["characters"]; i = next((k for k, c in enumerate(lst) if c["id"] == CID), None)
    if i is None: lst.append(entry)
    else: lst[i] = entry
    ind = 1 if json.dumps(json.loads(rtxt0), ensure_ascii=False, indent=1) + "\n" == rtxt0 else 2
    files[rp] = (json.dumps(RO, ensure_ascii=False, indent=ind) + "\n").encode("utf-8")
    keep = {os.path.basename(p) for p in files if os.path.dirname(p) == DST}
    if os.path.isdir(DST): stale = [f for f in sorted(os.listdir(DST)) if f not in keep]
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
    print("  limpieza (px de la entrega): %s" % ", ".join("%s %d" % kv for kv in est.items()))
    tot = 0
    for g, a in char["atlases"].items():
        im = sheets[g]; tot += im.width * im.height
        print("  hoja %-10s %dx%d (%.2f MP) celda %dx%d, %d cols" % (g, im.width, im.height, im.width * im.height / 1e6, a["cell"]["w"], a["cell"]["h"], a["columns"]))
    print("  total %.2f MP" % (tot / 1e6))
    for k, m in char["moves"].items():
        print("  %-18s %-12s impacto %-7s caja %s" % (k, m["clip"], m.get("activeIdx"), m.get("hitbox") or ("hold %s" % m.get("hold"))))


if __name__ == "__main__":
    main()
