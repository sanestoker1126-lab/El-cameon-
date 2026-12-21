#!/usr/bin/env python3
"""PERSONAJE NUEVO, todavía SIN NOMBRE: el «atlas maestro» (entrega del usuario 2026-12-11). Idempotente.
Uso (desde legend-of-presos/):  python3 -I tools/build_personaje_maestro.py [--check]

Entrega: sources/entregas_2026-12-11/atlas_maestro_personaje.zip, archivado tal cual (se verifica su SHA-256):
atlas_maestro_personaje.png (4096x3378, alfa 0/255) + .json (214 cuadros: caja en el atlas, grupo de movimiento y su
recorte en 8 hojas fuente hoja_personaje_01..08.webp, que NO vienen) + la misma copia .jasso + LEEME.txt.
El usuario confirmó (2026-12-11) que es un personaje NUEVO y no le dio nombre: entra como PROVISIONAL ("Personaje nuevo";
se puede elegir, no sale como rival automático). TODO: VERIFICAR nombre, ficha y lugar en la historia.

Lo que la entrega NO dice y aquí se decide (TODO: VERIFICAR con el usuario):
 - Qué cuadros forman cada animación y en qué orden. El JSON solo agrupa por hoja; `indice_en_hoja` sigue la y del recorte,
   no la animación. Aquí: orden de izquierda a derecha en cada fila de la hoja fuente (origen.recorte.x), y la fila de cada
   clip elegida a ojo (tabla CLIPS). Los índices de CLIPS son la posición (desde 0) en `frames` del JSON (el id del JSON
   cuenta desde 1: guardia_079 = 78).
 - Pivote: la entrega no trae. Se mide en cada cuadro (ancla()), y por clip se usó el modo con el que el pecho se mueve
   menos respecto al idle (medido): PIES = centro de los zapatos (franja de abajo, como tools/build_sofi_vestia_real.py);
   ATRAS = pie de atrás fijo (jab, agarre, bola); PECHO = el pecho (playera) donde está en el idle (correr, patadas,
   embestida y súper: los pies se mueven o hay uno solo en el piso); CAJA = centro de la silueta (poses en el aire o
   tendidas: el motor ya mueve al luchador); VUELO = conserva la altura sobre el suelo de su fila de la hoja fuente (caída
   del K.O. y el gancho de energía, que suben dibujados).
 - Nombres: los del resto del elenco para los normales y descriptivos para los especiales (PROVISIONALES).

Defectos de la entrega que se limpian (limpiar()):
 - Manchas grises opacas ("fantasmas" de un fondo mal quitado) y bordes rojos alrededor de brazos, puños, gorra y zapatos.
   Se quitan solo las manchas GRANDES pegadas al exterior y las líneas rojas del borde: así no se tocan el logo de la gorra,
   la cadena, el reloj ni los brillos de los nudillos. Quedan restos más oscuros/marrones (no se distinguen del cuerpo
   por color sin comerse el brazo). TODO: pedir al usuario los cuadros con transparencia limpia.
 - Hoja 08 (ataques de energía, rejilla exacta de celdas 238x320): bloques azul puro (R,G<=8), franjas cian y motas negras
   tramadas (restos de otro fondo) -> se borran; el brillo azul claro y blanco de la energía se deja. Quedan huecos donde
   el brillo estaba tapado por los bloques (no se repintan: sería inventar arte).
 - Hoja 08: cada bola/aura que se sale de su celda quedó cortada en seco y pegada a la celda vecina. Se rearma la hoja
   completa con los 32 recortes y cada pedazo vuelve al cuadro cuyo cuerpo toca (reunir_hoja_energia()).
 - Hoja 08: el aura que la rejilla cortó en recto (pegada a lo de otro cuadro o al borde de la hoja; en la súper llena la
   celda y se veía como una caja) se desvanece en AURA_R px desde el corte (desvanecer_cortes()). Solo el brillo (azul o
   blanco), nunca el cuerpo (8 px alrededor de lo oscuro). No se pinta nada: solo baja el alfa. La silueta del aura sigue
   siendo casi rectangular en la súper (es como viene dibujada).
 - El cuadro 189 no trae al personaje: es la bola en vuelo (con estela) del cuadro 188 -> es el PROYECTIL
   (assets/fx/personaje_maestro_fx.webp + entradas en data/fx_library.json). En el 188 la estela se corta delante de la mano.
Escala: el idle mide ~300 px en la entrega; las hojas se reducen a 200 px de idle (como Joven elegante: memoria de video
del teléfono) y renderScale 0.75 -> 150 px lógicos, como el resto del elenco.
Golpes: tiempos de las clases de data/normals.json y data/frame_data.json con las mismas fórmulas que
tools/build_joven_kof.py (DISEÑO, igual que el resto del elenco); cajas MEDIDAS del sprite en los cuadros de impacto.
Sin usar (el motor no tiene esos estados o están repetidos): caminar relajado (hoja 04 fila 2), filas 1 y 3 de la hoja 02,
filas 3 (entrada) y 4 (burla) de la hoja 03, la hoja 06 salvo la patada aérea, y las filas 1, 3 y 4 de la hoja 07.
"""
import hashlib, io, json, math, os, sys, zipfile
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import secuencia_arte_20261213 as secuencia_arte  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TOOL = "tools/build_personaje_maestro.py"
CID, NAME = "personaje_maestro", "Personaje nuevo"
SRC_ZIP = ("sources/entregas_2026-12-11/atlas_maestro_personaje.zip", "033da5e95b3b279e888d5b0edca61a0f30df4408723c00ba21bba8219a719d99")
DST = os.path.join(ROOT, "assets/combat", CID)
FX_PAGE, FX_LIB_ID, FX_ANIM = "assets/fx/personaje_maestro_fx.webp", "personaje_maestro_fx", "personaje_maestro_bola"
THR, SRC_H, TARGET_H, MARGIN, MAXSIDE = 40, 200, 150, 2, 4096   # alfa de silueta; alto del idle en las hojas; alto lógico; margen; lado máx.
ENERGIA = 8                     # hoja fuente de los ataques de energía (rejilla exacta)
SIN_CUERPO = {189}              # cuadros sin personaje (189 = la bola en vuelo del 188)
DELANTE = [(183, 184), (184, 185), (185, 186), (186, 187), (187, 188)]   # fila 1: la bola de k se sale hacia la celda de k+1
MOTA, MINFRAC, GRANDE = 250, 0.015, 150
CHECK = "--check" in sys.argv


def F(*idx, m=""): return [(i, m) for i in idx]


# clip -> (cuadros [(índice, ancla)], fps, banderas). Ancla por omisión: PIES.
CLIPS = {
    "idle":          (F(78, 80, 85, 81, 82, 83, 84, 79), 10, {"loop": True}),                    # hoja 04 fila 1 (guardia)
    "walk":          (F(94, 95, 99, 96, 97, 100, 98, 101), 12, {"loop": True}),                  # hoja 04 fila 3 (caminar en guardia)
    "run":           (F(102, 105, 106, 107, 109, 108, 103, 104, m="pecho"), 14, {"loop": True}),  # hoja 04 fila 4
    "crouch_guard":  (F(49, 50, 51), 14, {"loop": False, "hold": True}),                          # final de hoja 02 fila 4
    # sin el agachado previo (39) ni el aterrizaje (38, 37): el clip se reinicia al despegar y dura todo el vuelo
    "jump_mobility": (F(36, 34, 33, 35, m="caja"), 10, {"loop": False, "hold": True}),            # hoja 02 fila 2
    "hurt":          (F(110, 113, 112), 14, {"hold": True}),                                      # hoja 05 fila 1
    "damage_fall":   (F(117, 118, 119, m="caja"), 12, {"loop": False, "hold": True}),             # hoja 05 fila 2
    "down":          (F(123, m="caja"), 10, {"hold": True, "lying": True}),
    "ko_fall":       (F(117, m="caja") + F(118, 119, m="vuelo") + F(120, 121, 122, 123, m="caja"), 12, {"loop": False, "hold": True}),
    # la levantada dura lo que este clip (motor: ceil(60/fps*n)): 6 cuadros a 19 fps = 19 frames, como el resto del elenco
    "recovery_pose": (F(129, 128, 127, 126, 125, 124), 19, {"loop": False}),                      # hoja 05 fila 3
    "victory_pose":  (F(167, 170, 168, 169, 165, 166, 164, 163), 10, {"loop": False, "hold": True}),  # hoja 07 fila 2
    "dizzy":         (F(131, 135, 134, 133, 130, 132), 8, {"loop": True}),                        # hoja 05 fila 4
    "front_grab":    (F(62, 61, 65, 59, 63, 64, m="atras"), 12, {"loop": False}),                 # hoja 03 fila 2
    "atk_lp":        (F(1, 5, 4, 3, 2, m="atras"), 18, {"loop": False}),                          # hoja 01 fila 1
    "atk_hp":        (F(6, 8, 9, 7, 10, 12, 11), 16, {"loop": False}),                            # hoja 01 fila 2
    "atk_lk":        (F(14, 15, 18, 16, 17, m="pecho"), 18, {"loop": False}),                     # hoja 01 fila 3
    "atk_hk":        (F(22, 23, 19, 24, 26, 25, 20, m="pecho"), 16, {"loop": False}),             # hoja 01 fila 4
    "atk_jk":        (F(147, 150, 149, m="caja"), 14, {"loop": False}),                           # hoja 06 fila 3
    "atk_sweep":     (F(52, 54, 57, 58, 56, 55, 53), 16, {"loop": False}),                        # hoja 03 fila 1
    "atk_proj":      (F(182, 183, 184, 185, 186, 187, m="atras") + F(188, m="atras_sin_bola"), 14, {"loop": False}),  # hoja 08 fila 1
    "atk_upper":     (F(190, 191, 192, m="atras") + F(193, 194, 195, 196, m="vuelo") + F(197, m="atras"), 14, {"loop": False}),
    "atk_rush":      (F(198, 199, 200, 201, 202, 203, 204, 205, m="pecho"), 16, {"loop": False}),  # hoja 08 fila 3
    "atk_super":     (F(206, 207, 208, 209, 210, 211, 212, 213, m="pecho"), 12, {"loop": False}),  # hoja 08 fila 4
    # 2026-12-13: filas que antes quedaban sin usar. Entrada del primer round y la secuencia de 3 etapas con su propio arte.
    "intro":         (F(66, 67, 68, 69, 71, 70, 72), 10, {"loop": False, "hold": True}),           # hoja 03 fila 3 (entrada)
    "atk_seq1":      (F(136, 140, 139, 138, 137, m="atras"), 16, {"loop": False}),                 # hoja 06 fila 1 (puño con paso)
    "atk_seq2":      (F(158, 156, 155, 153, 154, 159, 157, m="pecho"), 16, {"loop": False}),       # hoja 06 fila 4 (golpes avanzando)
    # sin el 142: su recorte en la entrega trae DOS poses encimadas (la patada y otra figura); no se recorta a mano
    "atk_seq3":      (F(141, m="pecho") + F(146, 145, 144, m="vuelo") + F(143, m="pecho"), 14, {"loop": False}),  # hoja 06 fila 2 (rodilla en brinco)
}
VUELO_REF = {118: 117, 119: 117, 193: 190, 194: 190, 195: 190, 196: 190,
             146: 143, 145: 143, 144: 143}                      # 2026-12-13: brinco de atk_seq3 (hoja 06 fila 2)   # suelo = el de este cuadro de la misma fila
GROUPS = {   # hoja -> clips (celda uniforme por hoja = la pose más grande del grupo)
    "base":    ["idle", "walk", "crouch_guard", "hurt", "dizzy", "victory_pose", "intro"],
    "suelo":   ["jump_mobility", "damage_fall", "down", "ko_fall", "recovery_pose"],
    "golpes":  ["atk_lp", "atk_hp", "atk_lk", "atk_hk", "front_grab", "atk_jk", "run", "atk_sweep"],
    "energia": ["atk_proj", "atk_upper", "atk_rush", "atk_super"],
    "secuencia": ["atk_seq1", "atk_seq2", "atk_seq3"],
}
# bola: x (de la hoja fuente 08) donde se corta delante de la mano en el cuadro 188, y largo de estela que se conserva
# bola: x de la hoja 08 donde se corta delante del guante en el cuadro 188 (MEDIDO a ojo con zoom 4x, 2026-12-11: el guante
# llega a x~1720, dentro de la celda del 189) y desde dónde empieza la cabeza de la bola (lo de antes es estela)
CUT_X, FADE, HEAD_X = 1726, 24, 1800
CELDA = (238, 320)               # rejilla exacta de la hoja 08 (ancho, alto)
DESTELLO = (10, 3, 60)               # filas de brillo a los dos lados de la frontera; px de halo; ancho máx. desde el borde
PROT_MIN = 0.02                  # fracción del idle: si delante de él sobresale menos, la caja usa la franja frontal
PEGADO = 20                     # px de contorno con otro cuadro para devolverle un pedazo suelto (reunir_hoja_energia)
NEGRO = (6, 150, 0.20, 24)        # fondo negro sólido (restos_oscuros): RGB máx., tamaño mín., fracción vacía del contorno, orilla
AURA_R = 24                     # px de la entrega: el aura cortada en recto por la rejilla se desvanece en esta distancia

SP = ["bola_energia", "gancho_energia", "embestida_energia", "barrida", "super_energia"]
SUPER = "super_energia"
NAME_SRC = "PROVISIONAL (%s): normales con el nombre que usa el resto del elenco; especiales descriptivos. TODO: VERIFICAR con el usuario" % TOOL
CINE_SUPER = {"kind": "super", "zoom": 1.85, "freeze": 46, "dur": 74}     # el mismo de los súper del elenco
MOVES = {
    "punch":       {"clip": "atk_lp", "cls": "jab", "hit": [2, 2], "mode": "", "damage": 12, "guardType": "high", "name": "Puño",
                    "cancelInto": ["kick", "heavy_punch", "heavy_kick"] + SP},
    "kick":        {"clip": "atk_lk", "cls": "kick", "hit": [2, 2], "mode": "", "damage": 16, "guardType": "high", "name": "Patada",
                    "cancelInto": ["heavy_kick"] + SP},
    "heavy_punch": {"clip": "atk_hp", "cls": "fuerte", "hit": [4, 5], "mode": "", "guardType": "high", "name": "Golpe fuerte",
                    "cancelInto": SP},
    "heavy_kick":  {"clip": "atk_hk", "cls": "patada_fuerte", "hit": [2, 3], "mode": "", "guardType": "high", "name": "Patada fuerte",
                    "cancelInto": SP},
    "j_kick":      {"clip": "atk_jk", "cls": "aire_k", "hit": [1, 2], "mode": "", "damage": 14, "guardType": "overhead", "air": True,
                    "name": "Patada Aérea", "extra": {"hitstun": 15, "blockstun": 10, "hitstop": 6, "pushHit": 3, "pushBlock": 3}},
    "bola_energia":      {"clip": "atk_proj", "fd": "proyectil", "hit": [6, 6], "guardType": "high", "name": "Bola de energía",
                          "raw": {"damage": 20, "hitstun": 16, "blockstun": 12, "hitstop": 8, "pushHit": 5, "pushBlock": 3,
                                  "special": True, "meterCost": 0, "hitFrames": [], "cancelInto": [SUPER]}},
    "gancho_energia":    {"clip": "atk_upper", "fd": "especial_lanzador", "hit": [3, 5], "mode": "alto", "guardType": "high",
                          "name": "Gancho de energía",
                          "raw": {"damage": 26, "hitstun": 18, "hitstop": 8, "pushHit": 3, "pushBlock": 3, "pushY": -11,
                                  "launcher": True, "special": True, "meterCost": 0, "invuln": True, "invulnFrames": 8,
                                  "cancelInto": [SUPER]}},
    "embestida_energia": {"clip": "atk_rush", "fd": "especial", "hit": [4, 4], "mode": "fx", "guardType": "high",
                          "name": "Embestida de energía",
                          "raw": {"damage": 22, "hitstop": 9, "pushHit": 6, "pushBlock": 4, "special": True, "meterCost": 0,
                                  "advance": 6, "advanceFrames": [2, 4], "cancelInto": [SUPER]}},
    "barrida":           {"clip": "atk_sweep", "fd": "especial_bajo", "hit": [4, 4], "mode": "fx", "guardType": "low", "name": "Barrida",
                          "raw": {"damage": 18, "hitstun": 18, "hitstop": 8, "pushHit": 4, "pushBlock": 3, "pushY": -4,
                                  "knockdown": True, "special": True, "meterCost": 0}},   # sin cancelar a súper (derriba), como Joven
    "super_energia":     {"clip": "atk_super", "fd": "super", "hit": [5, 7], "mode": "fx", "guardType": "high", "name": "Súper de energía",
                          "raw": {"damage": 55, "hitstop": 14, "pushHit": 8, "pushBlock": 3, "super": True, "meterCost": 100,
                                  "invuln": True, "invulnFrames": 22, "advance": 5, "advanceFrames": [2, 4], "cinematic": CINE_SUPER}},
}
THROW = {"type": "throw", "clip": "front_grab", "range": 70, "damage": 30, "tossX": 8, "tossY": -10, "tossFrame": 4,
         "hitstop": 10, "name": "Agarre"}      # hold = MEDIDO (mano en front_grab[0]); tossFrame = el puñetazo que suelta
PROJ = {"speed": 8, "life": 85, "damage": 20, "hitstun": 16, "blockstun": 12, "hitstop": 8, "pushHit": 5, "pushBlock": 3,
        "chipDamage": 2, "guardType": "high", "kind": "energy", "hitAnim": "azul_explosion"}
INPUTS = {"grounded": {"punch": "punch", "kick": "kick"}, "air": {"kick": "j_kick"},
          "forward": {"punch": "heavy_punch", "kick": "heavy_kick"},
          "specials": [{"motion": "qcf", "button": "punch", "move": "bola_energia"},
                       {"motion": "dp", "button": "punch", "move": "gancho_energia"},
                       {"motion": "qcf", "button": "kick", "move": "embestida_energia"},
                       {"motion": "qcb", "button": "kick", "move": "barrida"}],
          "supers": [{"motion": "qcf2", "button": "punch", "move": SUPER}], "hidden": []}
STYLE = {"walk": 2.6, "run": 4.6, "jumpNormal": -15, "jumpHigh": -18.5, "airMove": 1.9}   # = data/config.json physics
ALTO = 0.55          # modo "alto": fracción de arriba del cuadro que cubre la caja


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


def dil(m, n=1, conn=8):
    for _ in range(n):
        d = m.copy()
        d[1:] |= m[:-1]; d[:-1] |= m[1:]; d[:, 1:] |= m[:, :-1]; d[:, :-1] |= m[:, 1:]
        if conn == 8: d[1:, 1:] |= m[:-1, :-1]; d[1:, :-1] |= m[:-1, 1:]; d[:-1, 1:] |= m[1:, :-1]; d[:-1, :-1] |= m[1:, 1:]
        m = d
    return m


def reconstruir(seed, allowed):
    """lo de `allowed` conectado (8 vecinos) con `seed`"""
    lb, _ = componentes(allowed)
    return np.isin(lb, np.unique(lb[seed & allowed])) & allowed & (lb > 0)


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


def limpiar(a, energia):
    """recorte RGBA (alfa 0/255) -> (limpio, {motivo: píxeles quitados}). Ver el docstring del módulo."""
    a = a.copy(); op = a[..., 3] > 0
    r, g, b = (a[..., k].astype(np.int32) for k in range(3))
    L, A, B = lab_(a[..., :3]); C = np.hypot(A, B); st = {}
    if energia:   # bloques azul puro, franjas cian y verde azulado + motas tramadas. Medido en los 182 cuadros sin energía:
                  # azul puro (R,G<=32, B>=64) = 44 px en total (máx. 18 en uno), cian y verde azulado = 0
        art = op & (((r <= 8) & (g <= 8) & (b > 40)) | ((r <= 32) & (g <= 32) & (b >= 64)) | ((r <= 60) & (g >= 150) & (b >= 150) & (g - r > 110))
                    | ((r <= 24) & (g >= 64) & (b >= 64) & (np.abs(g - b) <= 40)))          # azul puro, cian, verde azulado
        osc = op & ~art & (L < 22)
        lb, n = componentes(osc, conn=4)          # la trama solo se toca en diagonal: con 4 vecinos queda en motas sueltas
        motas = np.isin(lb, [k for k, v in n.items() if v <= MOTA])
        # mota = pedazo oscuro chico que toca los artefactos o cuyo contorno es casi todo brillo/vacío (ojos, cejas: piel)
        brillo = ~op | art | ((B < -10) & (L > 45)) | (L > 85)
        toca = set(np.unique(lb[motas & dil(art, 3)]).tolist()) - {0}
        for k in set(np.unique(lb[motas]).tolist()) - {0} - toca:
            mk = lb == k; ys, xs = np.nonzero(mk); y0, y1, x0, x1 = max(0, ys.min() - 3), ys.max() + 4, max(0, xs.min() - 3), xs.max() + 4
            ring = dil(mk[y0:y1, x0:x1], 2) & ~mk[y0:y1, x0:x1]
            if ring.any() and brillo[y0:y1, x0:x1][ring].mean() >= 0.7: toca.add(k)
        motas = np.isin(lb, sorted(toca))
        # trama densa: lo oscuro que NO se sostiene tras erosionar 2 px (el cuerpo sí: playera, pelo, zapatos; y sus detalles
        # finos se recuperan por estar pegados) y que está a <= 6 px de los bloques azules/cian
        nucleo = osc & ~dil(~osc, 2, conn=4)
        trama = osc & ~reconstruir(nucleo, osc) & dil(art, 6)
        motas |= trama
        st["artefacto"] = int(art.sum()); st["motas"] = int(motas.sum())
        a[art | motas] = 0; op = a[..., 3] > 0
        # puntos de la trama que quedaron pegados al brillo: oscuro con >= 3 de sus 4 vecinos vacíos (3 pasadas). El cuerpo
        # casi no tiene píxeles así (solo puntas de 1 px); los gajos que se desprenden los quita sueltos()
        for _ in range(3):
            v = ~op; nv = np.zeros(op.shape, np.int8)
            nv[1:] += v[:-1]; nv[:-1] += v[1:]; nv[:, 1:] += v[:, :-1]; nv[:, :-1] += v[:, 1:]
            nv[0] += 1; nv[-1] += 1; nv[:, 0] += 1; nv[:, -1] += 1
            q = op & (L < 35) & (nv >= 3); st["motas"] += int(q.sum()); a[q] = 0; op = a[..., 3] > 0
    gris = op & (B > -8) & (L < 85) & (((C < 14) & (L >= 33)) | ((C < 18) & (L > 50)))
    rojo = op & (r > 90) & (r > 1.8 * g) & (r > 1.6 * b)
    ext = ~op
    nucleo = gris & ~dil(~gris, 1)
    lb, n = componentes(nucleo)
    grandes = np.isin(lb, [k for k, v in n.items() if v >= GRANDE])
    gg = dil(reconstruir(dil(ext, 4) & grandes, grandes), 1) & gris
    rj = reconstruir(ext, ext | rojo) & rojo
    st["halo"] = int((gg | rj).sum()); a[gg | rj] = 0
    return a, st


def restos_oscuros(c):
    """hoja 08: manchones oscuros (de la trama) que NO tocan el cuerpo: pedazos oscuros (L*<35) aparte del principal cuyo
    contorno (2 px) casi no tiene color de cuerpo (< 5 %: solo brillo o vacío). Guantes y zapatos sí tocan piel o pantalón.
    Y los manchones de fondo negro sólido (NEGRO), aunque toquen la pierna."""
    op = c[..., 3] > 0; L, _, B = lab_(c[..., :3]); glow = ((B < -10) & (L > 45)) | (L > 85); osc = op & (L < 35)
    cuerpo = op & ~glow & ~osc; lo, no = componentes(osc)
    if not no: return c, 0
    main = max(no, key=no.get); quita = np.zeros(op.shape, bool)
    for k in no:
        if k == main: continue
        mk = lo == k; ys, xs = np.nonzero(mk); y0, y1, x0, x1 = max(0, ys.min() - 3), ys.max() + 4, max(0, xs.min() - 3), xs.max() + 4
        ring = dil(mk[y0:y1, x0:x1], 2) & ~mk[y0:y1, x0:x1]
        if not ring.any() or cuerpo[y0:y1, x0:x1][ring].mean() < 0.05: quita |= mk
    # fondo negro sólido pegado a la pierna (202, 203) o suelto junto al aura (196): casi negro (RGB <= 6) de >= 150 px
    # cuyo contorno de 3 px es >= 20 % vacío (ahí estaban los bloques azules). Lo negro de la playera mide hasta ~470 px
    # pero su contorno es 0-1 % vacío (es todo playera). Se va con 2 px de su orilla oscura (RGB <= 24).
    negro = op & (c[..., :3].max(-1) <= NEGRO[0]); ln, nn = componentes(negro)
    for k, v in nn.items():
        if v < NEGRO[1]: continue
        mk = ln == k; ring = dil(mk, 3) & ~mk
        if (~op)[ring].mean() >= NEGRO[2]:
            quita |= mk | (dil(mk, 2) & op & (c[..., :3].max(-1) <= NEGRO[3]))
    c = c.copy(); c[quita] = 0
    return c, int(quita.sum())


def sin_vecinos(meta, i, c):
    """quita los pedazos (no el cuerpo principal) que caen >= 60 % dentro de la parte del recorte que se encima con el recorte
    de otro cuadro de la misma hoja: son brazos/pies del cuadro vecino (p. ej. el puño del 103 dentro del 104)"""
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
        meta = json.loads(z.read("atlas_maestro_personaje.json"))
        atlas = np.array(Image.open(io.BytesIO(z.read("atlas_maestro_personaje.png"))).convert("RGBA"))
    if meta.get("total_frames") != len(meta["frames"]) or len(meta["frames"]) != 214: sys.exit("la entrega ya no trae 214 cuadros")
    for i, f in enumerate(meta["frames"]):
        rc = f["origen"]["recorte"]
        if (rc["w"], rc["h"]) != (f["w"], f["h"]): sys.exit("cuadro %d: recorte de tamaño distinto" % i)
    if set(np.unique(atlas[..., 3]).tolist()) - {0, 255}: sys.exit("el atlas ya no es de alfa 0/255 (revisar limpiar())")
    return meta, atlas


def hoja(f): return int(f["origen"]["hoja"][len("hoja_personaje_"):][:2])


def recorte(meta, A, i):
    f = meta["frames"][i]; return A[f["y"]:f["y"] + f["h"], f["x"]:f["x"] + f["w"]]


def reunir_hoja_energia(meta, A):
    """Rearma la hoja 08 con sus 32 recortes limpios; cada pedazo conexo va al cuadro cuyo cuerpo toca (si toca uno solo) o
    se queda en su celda. Devuelve {i: (rgba recortado a lo suyo, x0, y0 en la hoja)} y estadísticas."""
    ids = [i for i, f in enumerate(meta["frames"]) if hoja(f) == ENERGIA]
    W = max(meta["frames"][i]["origen"]["recorte"]["x"] + meta["frames"][i]["w"] for i in ids)
    H = max(meta["frames"][i]["origen"]["recorte"]["y"] + meta["frames"][i]["h"] for i in ids)
    lienzo = np.zeros((H, W, 4), np.uint8); celda = np.full((H, W), -1, np.int32); st = {}
    semilla, espalda = {}, {}
    for i in ids:
        rc = meta["frames"][i]["origen"]["recorte"]; x, y, w, h = rc["x"], rc["y"], rc["w"], rc["h"]
        c, s = limpiar(recorte(meta, A, i), True)
        for k, v in s.items(): st[k] = st.get(k, 0) + v
        m = c[..., 3] > 0
        if (celda[y:y + h, x:x + w][m] >= 0).any(): sys.exit("hoja 08: los recortes %d y otro se enciman" % i)
        lienzo[y:y + h, x:x + w][m] = c[m]; celda[y:y + h, x:x + w][m] = i
        if i in SIN_CUERPO: continue
        lb, n = componentes(m)              # cuerpo = el pedazo con más píxeles oscuros (playera, pantalón, zapatos)
        osc = m & (lab_(c[..., :3])[0] < 35)
        cuenta = {k: int((osc & (lb == k)).sum()) for k in n}
        kc = max(cuenta, key=cuenta.get); ys, xs = np.nonzero(lb == kc); semilla[i] = (int(ys[0]) + y, int(xs[0]) + x)
        # contorno de la espalda: por altura, lo más a la izquierda de la parte oscura MÁS GRANDE (playera+pantalón+zapatos,
        # 4 vecinos: no las motas del brillo), suavizado +-6 filas; sin cuerpo a esa altura = el punto más a la izquierda
        lo, no = componentes(osc & (lb == kc), conn=4); cm = lo == max(no, key=no.get)
        xm = np.where(cm.any(1), np.argmax(cm, axis=1), 10 ** 6); xm = np.array([xm[max(0, k - 6):k + 7].min() for k in range(h)])
        xm[xm >= 10 ** 6] = xm.min(); espalda[i] = (y, xm + x)
    lb, n = componentes(lienzo[..., 3] > 0)
    de = {}
    for i, (yy, xx) in semilla.items(): de.setdefault(int(lb[yy, xx]), []).append(i)
    dueno = celda.copy()
    for k, frs in de.items():
        if len(frs) == 1: dueno[lb == k] = frs[0]
    # fila 1 (la bola sale hacia adelante): lo que quedó en la celda del cuadro k+1 DETRÁS de su espalda es la bola del
    # cuadro k que se salió de su celda, aunque el brillo toque los dos cuerpos.
    for k0, k1 in DELANTE:   # lo que está detrás (a la izquierda) del contorno de la espalda de k1, -4 px
        y0, xm = espalda[k1]; ys, xs = np.nonzero(dueno == k1)
        mv = (ys >= y0) & (ys < y0 + len(xm)); mv[mv] = xs[mv] < xm[ys[mv] - y0] - 4
        dueno[ys[mv], xs[mv]] = k0
    # pedazos de un cuadro que NO tocan su pedazo principal pero sí lo de otro cuadro (>= PEGADO px de contorno): son el aura
    # de ese otro cuadro cortada por la rejilla (p. ej. la parte de arriba del aura de la súper que quedó al fondo de las
    # celdas de la embestida) -> van a ese cuadro. No en la fila 1 (ahí manda DELANTE) ni entre 188 y 189 (un solo dibujo).
    fila1 = {i for par in DELANTE for i in par} | {188, 189}; Hc, Wc = dueno.shape
    for i in ids:
        m = dueno == i; ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = max(0, ys.min() - 3), min(Hc, ys.max() + 4), max(0, xs.min() - 3), min(Wc, xs.max() + 4)
        lb2, n2 = componentes(m[y0:y1, x0:x1])
        if len(n2) < 2: continue
        main = max(n2, key=n2.get); dd = dueno[y0:y1, x0:x1]
        for k, v in n2.items():
            if k == main or v < 30: continue
            P = lb2 == k; vec = dd[dil(P, 2) & ~P]; vec = vec[(vec >= 0) & (vec != i)]
            if not len(vec): continue
            u, cnt = np.unique(vec, return_counts=True); j = int(u[np.argmax(cnt)])
            if cnt.max() >= PEGADO and not (i in fila1 and j in fila1): dd[P] = j
    # destellos del puño que la rejilla cortó: si en la frontera entre dos celdas vecinas de la misma fila hay brillo casi
    # blanco (L*>80) de los dos lados en >= DESTELLO[0] filas, lo brillante del cuadro de la derecha pegado a su borde
    # izquierdo es el destello del puño del de la izquierda (todos miran a la derecha) -> vuelve a ese cuadro, con DESTELLO[1]
    # px de su halo (brillo o azul). Pasa en la súper (210-213) y en la embestida (202-203). No en la fila 1 (DELANTE).
    Lc_, _, Bc_ = lab_(lienzo[..., :3]); claro = (dueno >= 0) & (Lc_ > 80)
    pos = {i: (meta["frames"][i]["origen"]["recorte"]["x"] // CELDA[0], meta["frames"][i]["origen"]["recorte"]["y"] // CELDA[1]) for i in ids}
    st["destellos"] = 0; destello = np.zeros(dueno.shape, bool)
    for k0 in ids:
        for k1 in ids:
            if pos[k1] != (pos[k0][0] + 1, pos[k0][1]) or (k0 in fila1 and k1 in fila1): continue
            bx = pos[k1][0] * CELDA[0]
            if int(((dueno[:, bx - 1] == k0) & claro[:, bx - 1] & (dueno[:, bx] == k1) & claro[:, bx]).sum()) < DESTELLO[0]: continue
            own1 = dueno == k1; lo1, no1 = componentes(own1 & (Lc_ < 35), conn=4)
            zona = own1 & ~dil(lo1 == max(no1, key=no1.get), 6); zona[:, bx + DESTELLO[2]:] = False   # lejos del cuerpo, junto al borde
            m1 = zona & claro; lb3, _ = componentes(m1)
            pg = [k for k in np.unique(lb3[:, bx:bx + 2][m1[:, bx:bx + 2]]).tolist() if k > 0]
            mv = np.isin(lb3, pg) & m1
            mv |= dil(mv, DESTELLO[1]) & zona & ((Bc_ < -10) | (Lc_ > 60))
            dueno[mv] = k0; destello |= mv; st["destellos"] += int(mv.sum())
    st["movidos"] = int(((dueno != celda) & (celda >= 0)).sum())
    peso = desvanecer_cortes(lienzo, dueno)
    # el destello devuelto no tiene orilla dibujada (la rejilla lo cortó): su alfa sale de su brillo (L*<=50 -> 0, >=90 -> 1)
    peso[destello] = np.clip((Lc_[destello] - 50) / 40, 0, 1)
    st["aura"] = int((peso < 1).sum())
    lienzo[..., 3] = np.round(lienzo[..., 3] * peso).astype(np.uint8); lienzo[lienzo[..., 3] == 0] = 0
    out = {}
    for i in ids:
        m = dueno == i; ys = np.nonzero(m.any(1))[0]; xs = np.nonzero(m.any(0))[0]
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        c = lienzo[y0:y1, x0:x1].copy(); c[~m[y0:y1, x0:x1]] = 0
        if i not in SIN_CUERPO: c, nq = restos_oscuros(c); st["motas"] += nq
        out[i] = (c, int(x0), int(y0))
    return out, st, lienzo, dueno


def desvanecer_cortes(lienzo, dueno):
    """peso de alfa (0..1) para la hoja 08 rearmada: el brillo de cada cuadro que quedó cortado en recto por la rejilla
    (vecino de 4 de lo de OTRO cuadro o del borde de la hoja) baja a 0 en el corte y vuelve a 1 a AURA_R px, por dentro del
    mismo cuadro (distancia de 4/8 vecinos alternados, suavizada). Brillo = azul (B<-10) o casi blanco (L>85); el cuerpo
    (lo oscuro principal + 8 px) no se toca. 188 y 189 son un solo dibujo (la bola sale de la mano): su unión no es corte."""
    H, W = dueno.shape
    grupo = dueno.copy(); grupo[grupo == 189] = 188
    op = (dueno >= 0) & (lienzo[..., 3] > 0); L, _, Bv = lab_(lienzo[..., :3])
    pad = np.pad(grupo, 1, constant_values=-2); corte = np.zeros_like(op)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        nb = pad[1 + dy:1 + dy + H, 1 + dx:1 + dx + W]; corte |= op & (nb != grupo) & ((nb >= 0) | (nb == -2))
    peso = np.ones((H, W))
    for g in sorted(set(np.unique(grupo[op]).tolist())):
        own = op & (grupo == g); ys, xs = np.nonzero(own); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        o = own[y0:y1, x0:x1]; Lc = L[y0:y1, x0:x1]; Bc = Bv[y0:y1, x0:x1]
        lo, no = componentes(o & (Lc < 35), conn=4)
        cuerpo = dil(lo == max(no, key=no.get), 8) if no else np.zeros_like(o)
        aura = o & ((Bc < -10) | (Lc > 85)) & ~cuerpo
        fte = corte[y0:y1, x0:x1] & aura; d = np.full(o.shape, float(AURA_R)); d[fte] = 0; vis = fte.copy()
        for k in range(1, AURA_R):
            fte = dil(fte, 1, 8 if k % 2 else 4) & o & ~vis
            if not fte.any(): break
            d[fte] = k; vis |= fte
        t = np.clip((d + 0.5) / AURA_R, 0, 1); w = t * t * (3 - 2 * t); w[~aura] = 1
        peso[y0:y1, x0:x1][o] = w[o]
    return peso


def unir(*partes):
    """une recortes (img, x0, y0) de la misma hoja en uno solo"""
    X0 = min(x for _, x, _ in partes); Y0 = min(y for _, _, y in partes)
    X1 = max(x + c.shape[1] for c, x, _ in partes); Y1 = max(y + c.shape[0] for c, _, y in partes)
    out = np.zeros((Y1 - Y0, X1 - X0, 4), np.uint8)
    for c, x, y in partes:
        m = c[..., 3] > 0; out[y - Y0:y - Y0 + c.shape[0], x - X0:x - X0 + c.shape[1]][m] = c[m]
    return out, X0, Y0


def rampa(c, x0, desde, sube):
    """alfa por columna (en x de la hoja): de 1 a 0 en FADE px hasta `desde` (sube=False) o de 0 a 1 desde ahí (sube=True)"""
    xs = np.arange(c.shape[1]) + x0; t = np.clip((xs - (desde - FADE)) / FADE, 0, 1); w = t if sube else 1 - t
    c = c.copy(); c[..., 3] = np.round(c[..., 3] * w[None, :]).astype(np.uint8); c[c[..., 3] == 0] = 0
    b = bbox(c, 0); return c[b[1]:b[3], b[0]:b[2]], x0 + b[0], b[1]


def piso_y_pies(c, banda):
    """fila del piso (último renglón con >= 3 px oscuros: zapatos), x de los zapatos en la franja de abajo y caja del cuerpo
    (sin el brillo de la energía)"""
    op = c[..., 3] > 0; L, _, B = lab_(c[..., :3])
    cuerpo = op & ~(((B < -12) & (L > 50)) | (L > 88)); osc = op & (L < 35)
    filas = np.nonzero(osc.sum(1) >= 3)[0]
    if not len(filas): filas = np.nonzero(cuerpo.sum(1) >= 3)[0]
    bot = int(filas.max()); f0 = max(0, bot - banda + 1); cont = osc[f0:bot + 1]
    if cont.sum() < 4: cont = cuerpo[f0:bot + 1]
    xs = np.nonzero(cont.any(0))[0]; bx = np.nonzero(cuerpo.any(0))[0]
    return bot, int(xs.min()), int(xs.max()) + 1, int(bx.min()), int(bx.max()) + 1


def pecho(c, h):
    """x del pecho: mediana de lo oscuro (playera) entre 28 % y 50 % del alto del idle bajo el primer renglón oscuro"""
    op = c[..., 3] > 0; osc = op & (lab_(c[..., :3])[0] < 35); top = int(np.nonzero(osc.sum(1) >= 5)[0].min())
    ys, xs = np.nonzero(osc[top + int(0.28 * h):top + int(0.50 * h)]); return float(np.median(xs))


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
    energia, est_en, _, _ = reunir_hoja_energia(meta, A)
    est = {"artefacto": est_en["artefacto"], "motas": est_en["motas"], "halo": est_en["halo"], "movidos": est_en["movidos"], "aura": est_en["aura"], "destellos": est_en["destellos"], "vecinos": 0, "sueltos": 0}
    IMG = {}                              # (índice, ancla) -> (recorte limpio a resolución de la entrega, x0, y0 en su hoja)
    for frs, _, _ in CLIPS.values():
        for key in frs:
            if key in IMG: continue
            i, modo = key; f = meta["frames"][i]
            if hoja(f) == ENERGIA: c, x0, y0 = energia[i]
            else:
                c, s = limpiar(recorte(meta, A, i), False); est["halo"] += s["halo"]; x0, y0 = f["origen"]["recorte"]["x"], f["origen"]["recorte"]["y"]
                c, nv = sin_vecinos(meta, i, c); est["vecinos"] += nv
            if modo.endswith("_sin_bola"):       # + la mano y el arranque del rayo, que quedaron en la celda del 189
                c, x0, y0 = unir((c, x0, y0), energia[189]); c, x0, y0b = rampa(c, x0, CUT_X, False); y0 += y0b
            c, nq = sueltos(c); est["sueltos"] += nq
            IMG[key] = (c, x0, y0)
    # ---- referencia: idle[0] (alto, franja de pies, media separación de los pies)
    k0 = CLIPS["idle"][0][0]; c0 = IMG[k0][0]; ys0 = np.nonzero((c0[..., 3] > 0).any(1))[0]
    idle_h = piso_y_pies(c0, 1)[0] + 1 - int(ys0.min()); BANDA = max(3, int(round(0.07 * idle_h)))
    _, ix0, ix1, _, _ = piso_y_pies(c0, BANDA); D = (ix1 - ix0) / 2; kesc = SRC_H / idle_h; T0 = pecho(c0, idle_h) - (ix0 + ix1) / 2

    def ancla(key):
        (i, modo), (c, x0, y0) = key, IMG[key]; bot, cx0, cx1, bx0, bx1 = piso_y_pies(c, BANDA); py = bot + 1
        if modo in ("", "pies"): px = (cx0 + cx1) / 2
        elif modo.startswith("atras"): px = cx0 + D
        elif modo in ("caja", "vuelo"): px = (bx0 + bx1) / 2
        elif modo == "pecho": px = pecho(c, idle_h) - T0   # el pecho queda donde está en el idle
        else: sys.exit("ancla desconocida " + modo)
        if modo == "vuelo":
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

    # ---- golpes (mismo método que tools/build_joven_kof.py, en coordenadas del pivote de cada cuadro)
    oi, PXi, PYi = FR[k0]; ib = bbox(oi); body_h = ib[3] - ib[1]; rs = round(TARGET_H / body_h, 4)
    front = ib[2] - PXi; REACH = max(8, int(round(0.30 * body_h))); MAXH = int(round(0.40 * body_h))
    PROT = int(round(PROT_MIN * (oi[..., 3] > THR).sum()))   # menos que esto delante del idle = casi nada (un destello suelto)
    NORM = json.load(open(os.path.join(ROOT, "data/normals.json"), encoding="utf-8"))
    FD = json.load(open(os.path.join(ROOT, "data/frame_data.json"), encoding="utf-8")); pad = NORM.get("hitboxPad", 4); warn = []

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
        if ms.get("cls"):      # normal: como tools/build_joven_kof.py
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
            if raw.get("cancelInto"): mv["cancelFrames"] = [S + 1, S + A_ + (FD.get("projectileCancelExtra", 10) if name == "bola_energia" else 2)]
            mv.setdefault("pushY", 0); cls = ms["fd"]
        mv.update({"clip": ms["clip"], "activeIdx": [a0, a1], "guardType": ms["guardType"], "name": ms["name"], "nameSrc": NAME_SRC})
        if "mode" in ms:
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
    secuencia_arte.aplicar(moves, inputs, [("atk_seq1", [3], "", "hoja 06 fila 1"), ("atk_seq2", [2, 5], "", "hoja 06 fila 4"),
                                           ("atk_seq3", [2], "", "hoja 06 fila 2 (sin el 142)")],
                           measure, lambda c: len(CLIPS[c][0]), FD, TOOL)

    # ---- proyectil: la bola en vuelo del cuadro 189 (desde CUT_X, con el degradado complementario del corte del 188)
    cb, xb, yb = energia[189]; cb, xb, yb2 = rampa(cb, xb, CUT_X, True); yb += yb2; cb, _ = sueltos(cb)
    Lb = lab_(cb[..., :3])[0]; xsb = np.arange(cb.shape[1]) + xb
    nuc = (cb[..., 3] > 200) & (Lb > 92) & (xsb[None, :] >= HEAD_X); ys, xs = np.nonzero(nuc); cx, cy = xs.mean(), ys.mean()
    sol = (cb[..., 3] > 128) & (xsb[None, :] >= HEAD_X); ys2, xs2 = np.nonzero(sol)
    ball, BX, BY = escalar(cb, cx, cy, kesc)
    PAD = 2; page = np.zeros((ball.shape[0] + 2 * PAD, ball.shape[1] + 2 * PAD, 4), np.uint8); page[PAD:-PAD, PAD:-PAD] = ball
    fx_page = Image.fromarray(page, "RGBA")
    fx_frames = {"bola": [PAD, PAD, ball.shape[1], ball.shape[0], 1.0, ball.shape[1], ball.shape[0]]}
    animH = int(round(ball.shape[0] * rs))
    fx_anim = {"lib": FX_LIB_ID, "frames": ["bola"], "fps": 12, "loop": True, "scales": [rs],
               "anchors": [[round(BX / ball.shape[1], 4), round(BY / ball.shape[0], 4)]], "use": "proyectil", "h": animH}
    q188 = CLIPS["atk_proj"][0][-1]; c188, x188, y188 = IMG[q188]; px188, py188 = PIV[q188]
    ox_src, oy_src = (xb + cx) - (x188 + px188), (yb + cy) - (y188 + py188)
    sp = dict(PROJ); sp.update({"offsetX": int(round(ox_src * kesc * rs)), "offsetY": int(round(oy_src * kesc * rs)),
                                "hitbox": {"w": int(round((xs2.max() + 1 - xs2.min()) * kesc * rs)), "h": int(round((ys2.max() + 1 - ys2.min()) * kesc * rs))},
                                "anim": FX_ANIM, "animH": animH})
    sp = {k: sp[k] for k in ("speed", "life", "offsetX", "offsetY", "hitbox", "damage", "hitstun", "blockstun", "hitstop", "pushHit",
                             "pushBlock", "chipDamage", "guardType", "kind", "anim", "animH", "hitAnim")}
    bm = moves["bola_energia"]; bm["spawnFrame"] = MOVES["bola_energia"]["hit"][0]; bm["spawns"] = sp
    bm["_measure"] = ("%s: sale en atk_proj[%d] (cuadro 188) donde la dibuja la entrega: núcleo de la bola del cuadro 189 a x=%d, "
                      "y=%d px (de la entrega) del pie del 188; caja = lo sólido (alfa>128) de la cabeza de la bola (x>=%d de la hoja 08)"
                      % (TOOL, bm["spawnFrame"], round(ox_src), round(oy_src), HEAD_X))

    # ---- ficha / retrato: silueta del idle[0]
    b0 = atl["base"]; L0, T0 = b0["_LT"]; f0 = clips["idle"]["frames"][0]; cols0 = b0["columns"]; cw0, ch0 = b0["cell"]["w"], b0["cell"]["h"]
    ox, oy = (f0 % cols0) * cw0 + L0 - PXi + ib[0], (f0 // cols0) * ch0 + T0 - PYi + ib[1]
    head = int(round(0.42 * body_h)); hx = int(round(ox + (ib[2] - ib[0]) / 2 - head / 2))
    for g in atl: atl[g].pop("_LT")
    char = {
        "id": CID, "displayName": NAME,
        "source": "ZIP del usuario sources/entregas_2026-12-11/%s (sha256 %s): atlas %dx%d con 214 cuadros recortados de 8 hojas "
                  "fuente (no vienen). Hojas de aquí = los cuadros usados, LIMPIOS (ver %s) y reducidos a %d px de alto de idle."
                  % (os.path.basename(SRC_ZIP[0]), SRC_ZIP[1], A.shape[1], A.shape[0], TOOL, SRC_H),
        "_generated": "GENERADO por %s: no editar a mano." % TOOL,
        "_frame_data_status": "PROVISIONAL: personaje nuevo SIN NOMBRE (el usuario confirmó que es nuevo, 2026-12-11). Animaciones "
                              "armadas a ojo con las filas de las hojas fuente; golpes con nombres provisionales; tiempos = clases del "
                              "elenco y daños de DISEÑO; cajas MEDIDAS. TODO: VERIFICAR jugando y con el usuario.",
        "frameSize": dict(b0["cell"]), "anchor": dict(b0["anchor"]),
        "pivot_note": "la entrega no trae pivote: se mide en cada cuadro (%s, ancla()): pies = centro de los zapatos, atras = pie de "
                      "atrás fijo, caja = centro de la silueta, vuelo = altura sobre el suelo de su fila. Miran a la DERECHA." % TOOL,
        "pivotMode": "frame_bottom_center", "renderScale": rs,
        "_renderScaleDoc": "alto del idle %d px en las hojas (%d en la entrega) -> %d px lógicos (como el resto del elenco)" % (body_h, idle_h, TARGET_H),
        "atlases": atl, "style": STYLE, "clips": clips, "inputs": inputs, "moves": moves,
        "portrait": {"atlas": "base", "frame": f0, "head": [hx, oy, head, head], "body": [ox, oy, ib[2] - ib[0], body_h],
                     "_doc": "%s: body = silueta del idle[0]; head = cuadrado de 0.42 x alto en la parte alta." % TOOL},
    }
    return sheets, fx_page, fx_frames, fx_anim, char, warn, est, FR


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
    sheets, fx_page, fx_frames, fx_anim, char, warn, est, _ = build()
    writes, stale, files = [], [], {}
    for g, im in sheets.items():
        p = os.path.join(DST, char["atlases"][g]["file"]); data = same_img(p, im) or encode(im, "PNG")
        char["atlases"][g]["sha256"] = sha256b(data); files[p] = data
    fxp = os.path.join(ROOT, FX_PAGE); files[fxp] = same_img(fxp, fx_page) or encode(fx_page, "WEBP")
    cj = os.path.join(DST, CID + ".char.json"); files[cj] = (json.dumps(char, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    # librería de FX
    lp = os.path.join(ROOT, "data/fx_library.json"); LB = json.loads(open(lp, encoding="utf-8").read())
    LB["libs"][FX_LIB_ID] = {"image": FX_PAGE, "runtime": True, "size": [fx_page.width, fx_page.height], "sheet": "entrega_2026-12-11",
                             "source": "%s (cuadro 189 = la bola en vuelo, hoja fuente 08)" % SRC_ZIP[0], "owner": CID,
                             "confidence": "CONFIRMADO", "evidence": "Bola de energía dibujada en la propia hoja del personaje (entrega "
                             "del usuario 2026-12-11); limpiada y recortada por %s." % TOOL, "frames": fx_frames}
    LB["anims"][FX_ANIM] = fx_anim
    note = " Entradas %s / %s: %s." % (FX_LIB_ID, FX_ANIM, TOOL)
    if note not in LB["_doc"]: LB["_doc"] += note
    files[lp] = json.dumps(LB, ensure_ascii=False, indent=1).encode("utf-8")
    # roster
    rp = os.path.join(ROOT, "data/roster.json"); rtxt0 = open(rp, encoding="utf-8").read(); RO = json.loads(rtxt0)
    entry = {"id": CID, "name": NAME, "dir": "assets/combat/%s/" % CID, "char": CID + ".char.json", "status": "playable", "provisional": True,
             "origen": "ZIP del usuario %s (sources/entregas_2026-12-11/); hojas y char.json de %s" % (os.path.basename(SRC_ZIP[0]), TOOL),
             "notes": "Personaje NUEVO (2026-12-11), PROVISIONAL y SIN NOMBRE: el usuario confirmó que es nuevo pero no le dio nombre; "
                      "falta nombre, ficha y lugar en la historia (TODO: VERIFICAR con el usuario). Se puede elegir; no sale como rival "
                      "automático. Animaciones armadas a ojo; frame-data y daños = DISEÑO. GENERADO por %s: no editar a mano." % TOOL,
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
        print("  hoja %-7s %dx%d (%.2f MP) celda %dx%d, %d cols" % (g, im.width, im.height, im.width * im.height / 1e6, a["cell"]["w"], a["cell"]["h"], a["columns"]))
    print("  total %.2f MP" % (tot / 1e6))
    for k, m in char["moves"].items():
        print("  %-18s %-12s impacto %-7s caja %s" % (k, m["clip"], m.get("activeIdx"), m.get("hitbox") or m.get("spawns", {}).get("hitbox") or ("hold %s" % m.get("hold"))))


if __name__ == "__main__":
    main()
