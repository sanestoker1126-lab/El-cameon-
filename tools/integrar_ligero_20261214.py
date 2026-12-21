#!/usr/bin/env python3
"""LIGERO PARTE 2 (entrega del usuario 2026-12-14): 5 láminas de 34 cuadros (mismo formato y misma tabla de cuadros que
Chimuelo / Aabbc), arte oscuro y "realista". Idempotente.

Uso (desde la raíz del juego; DESPUÉS de los generadores de personajes y de tools/injerto_consolidacion_20261213.py):
    python3 -I tools/integrar_ligero_20261214.py                 # escribe
    python3 -I tools/integrar_ligero_20261214.py --check         # solo verifica (sale con 1 si algo está desactualizado)
    python3 -I tools/integrar_ligero_20261214.py --preview DIR   # además deja en DIR tiras de control (no toca el repo)

Entrega: sources/entregas_2026-12-14/Ligero_parte_2.zip (sha256 en ZIP; se lee sin extraer). Es la PARTE 2: la parte 1
(otros 6 personajes según su manifiesto) NO llegó. El manifiesto dice otro juego ("Escuela Miguel Hidalgo"); el usuario
dijo "Omitelo": se usa el arte en Legend of Presos y se ignora ese nombre.

Decisiones del usuario (2026-12-14):
 - el_verde, el_de_la_chaqueta, el_naranja = el mismo diseño redibujado de Gasu (gasu_harlequin), Omar (luchador_v2) y
   Chimuelo -> "Traje alterno": un SEGUNDO TRAJE que se elige en la selección; el arte actual no cambia.
 - el_prisionero y el_patron -> "Ambos jugables, Garravas jefe": personajes nuevos; Don Garravas sigue de jefe final.
 - Frases -> "Solo las que cuadran": solo las de El Prisionero y El Patrón (frases_cartel_11.json); las de escuela no se usan.

PERSONAJES NUEVOS (el_prisionero "El Prisionero", el_patron "El Patrón"): se arman con tools/build_trio_20261212.py
(construir(): mismos clips, golpes, comandos, tiempos y medición de cajas que Chimuelo) y luego el injerto de consolidación
(secuencia, Arcano Oculto). Nombres de los golpes: los del JSON de la entrega (propios de cada uno). Nombres de personaje:
"sugeridos" en la entrega; El Patrón "confirmado por Viridiana" (nota de la entrega). PROVISIONALES como Chimuelo: la
entrega no trae caminar, recibir golpe, caída, K.O., victoria ni agarre.

TRAJE OSCURO (gasu_harlequin, luchador_v2, chimuelo): SOLO VISUAL, el juego es idéntico.
 - <id>_oscuro.char.json = copia del char.json YA COMPLETO del personaje (mismo id, golpes, cajas, tiempos, entradas,
   estilo de IA), en assets/combat/<id>_oscuro/ (carpeta aparte: los generadores del personaje borran lo que no es suyo).
 - Cada clip conserva su NÚMERO de cuadros, orden y fps (la simulación cuenta cuadros del clip). Los clips de la lámina
   (los que tienen _src "cuadro modo") toman el MISMO número de cuadro de la lámina oscura, con el mismo modo de pivote.
 - idle / walk / run / crouch_guard / jump_mobility que no son de la lámina: la lámina no trae caminar ni correr, así que
   se ve la guardia (18), el agachado (16) o el salto (13) oscuros, repetidos tantas veces como cuadros tenía el clip.
 - Recibir golpe, caída, tendido, levantarse, mareo, victoria, agarre (throw), resultados y demás: se quedan con el arte
   ORIGINAL (la lámina no los trae). Se nota el cambio de ropa en esas poses: TODO: pedir esos cuadros al usuario.
 - Tamaño: los cuadros oscuros se reducen a la MISMA altura de guardia en px que el atlas original de la lámina (medida en
   el cuadro 18 del atlas actual), con el mismo renderScale: el personaje mide lo mismo en pantalla.
 - Escala por cuadro (ESCALA): medida como en build_trio (cabeza del 18 a varias escalas/giros, correlación); se corrige
   solo con correlación >= 0.80 y cambio > 6 %; "o" = a ojo con tiras.
"""
import copy, hashlib, io, json, math, os, sys, zipfile
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_trio_20261212 as TRIO                                                   # noqa: E402
from integrar_aabbc_20261212 import bbox, escalar, gris, ncc_max, png_bytes, offline_list, THR   # noqa: E402
from injerto_consolidacion_20261213 import injertar                                  # noqa: E402

ROOT = TRIO.ROOT
TOOL = "tools/integrar_ligero_20261214.py"
ENTREGA = "2026-12-14"
SRC = "sources/entregas_2026-12-14/"
ZIP = ("Ligero_parte_2.zip", "c9e23ab4ec59ced96476e9c178618e6886bb1e8b3694eeb4773d3209ec415c76")
CHECK = "--check" in sys.argv
PREVIEW = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
MARGIN, MAXSIDE = 2, 4096


def ef_prisionero(c):
    """energía esmeralda (verde brillante); el uniforme beige y las vendas verde oscuro no entran"""
    r, g, b = (c[..., i].astype(np.int32) for i in range(3))
    return (g > 150) & (g > r + 40) & (g > b + 20)


def ef_fuego(c):
    """fuego naranja/amarillo; la piel, el abrigo vino y la chaqueta oscura no entran"""
    r, g, b = (c[..., i].astype(np.int32) for i in range(3))
    return (r > 220) & (g > 120) & (b < 100)


def ef_verde(c):
    r, g = c[..., 0].astype(np.int32), c[..., 1].astype(np.int32)
    return (g > 140) & (g > r + 40)


# Tamaño de cada cuadro respecto a la guardia (18), medido (ver docstring). Lo que no está = 1.
ESCALA = {
    "el_prisionero": {25: 0.89, 30: 0.92, 58: 0.93, 63: 0.70},
    "el_patron": {13: 1.22, 24: 0.91, 27: 1.18, 28: 0.92, 45: 0.91, 47: 0.92, 57: 0.92, 61: 0.89},
    "el_verde": {16: 0.94, 28: 0.88, 29: 0.89, 42: 1.07, 58: 0.91, 66: 0.90, 67: 0.94,
                 13: (1.14, "o"), 25: (1.1, "o"), 26: (1.18, "o"), 40: (1.1, "o"), 41: (1.1, "o"), 47: (1.15, "o")},
    # ninguna medida llegó a 0.80 (máx. 0.63): todo "o" = a ojo, comparando cada cuadro con el mismo cuadro del Omar actual
    "el_de_la_chaqueta": {13: (1.3, "o"), 24: (0.88, "o"), 25: (0.9, "o"), 26: (1.2, "o"), 27: (1.15, "o"), 28: (0.9, "o"),
                          40: (1.1, "o"), 41: (1.15, "o"), 42: (1.08, "o"), 56: (1.08, "o"), 57: (1.08, "o"), 58: (1.12, "o"),
                          59: (1.1, "o")},
    "el_naranja": {13: 1.15, 20: 1.13, 22: 1.06, 24: 0.94, 26: 1.26, 27: 1.21, 28: 0.94, 40: 1.08, 41: 1.24, 42: 1.26, 46: 1.08,
                   56: 1.19, 58: 1.06, 63: 0.94, 65: 1.08, 66: 0.92, 59: (1.35, "o"), 61: (0.8, "o"), 62: (0.8, "o")},
}
NUEVOS = {
    "el_prisionero": {"name": "El Prisionero", "hoja": "el_prisionero", "efecto": ef_prisionero, "zip": "ligero",
                      "bg": "assets/stages/impacto_patio.webp", "rim": "rgba(52,211,153,.40)"},
    "el_patron":     {"name": "El Patrón", "hoja": "el_patron", "efecto": ef_fuego, "zip": "ligero",
                      "bg": "assets/stages/impacto_interior.webp", "rim": "rgba(190,40,60,.42)"},
}
TRAJES = {   # personaje -> lámina oscura
    "gasu_harlequin": {"hoja": "el_verde", "efecto": ef_verde},
    "luchador_v2":    {"hoja": "el_de_la_chaqueta", "efecto": ef_fuego},
    "chimuelo":       {"hoja": "el_naranja", "efecto": TRIO.efecto_chimuelo},
}
TRAJE_ID, TRAJE_NOMBRE = "oscuro", "Traje oscuro"
ESTATICOS = {"idle": (18, "atras"), "walk": (18, "atras"), "run": (18, "atras"), "crouch_guard": (16, "atras"),
             "jump_mobility": (13, "aire")}


def sha256b(b): return hashlib.sha256(b).hexdigest()


def abrir():
    b = open(os.path.join(ROOT, SRC, ZIP[0]), "rb").read()
    if sha256b(b) != ZIP[1]: sys.exit("%s: SHA-256 distinto del archivado" % ZIP[0])
    return zipfile.ZipFile(io.BytesIO(b))


def lamina(z, hoja):
    """(celdas {cuadro: RGBA}, JSON) de personajes/<hoja>/<hoja>_atlas_maestro.json; comprueba la tabla de cuadros"""
    J = json.loads(z.read("personajes/%s/%s_atlas_maestro.json" % (hoja, hoja)))
    sh = np.asarray(Image.open(io.BytesIO(z.read("personajes/%s/%s" % (hoja, J["spritesheet"])))).convert("RGBA")); CEL = {}
    for a in J["animaciones"]:
        for f in a["frames"]:
            c = sh[f["y"]:f["y"] + f["h"], f["x"]:f["x"] + f["w"]]
            if f["frame"] in CEL and not np.array_equal(CEL[f["frame"]], c): sys.exit("%s: el cuadro %d cambia entre filas" % (hoja, f["frame"]))
            CEL[f["frame"]] = c
    for k, c in CEL.items():
        if c.shape[:2] != (TRIO.CELDA[1], TRIO.CELDA[0]): sys.exit("%s: cuadro %d de tamaño inesperado" % (hoja, k))
    if (J["celda"]["ancho"], J["celda"]["alto"], J["celda"]["pies_y"]) != TRIO.CELDA + (TRIO.PIES_Y,): sys.exit("celda inesperada")
    return CEL, J


TABLA_REF = None


def tabla(J): return [(a["codigo"], [(f["frame"], f["impacto"]) for f in a["frames"]]) for a in J["animaciones"]]


def fuente_ligero(cid, conf, zs):
    global TABLA_REF
    CEL, J = lamina(zs["ligero"], conf["hoja"])
    if TABLA_REF is None: TABLA_REF = tabla(J)
    if tabla(J) != TABLA_REF: sys.exit("%s: su tabla de cuadros no es la de las demás láminas" % conf["hoja"])
    return CEL, J


# ------------------------------------------------------------------------------------------------ traje oscuro
def modo_de(label):
    """'61 atras+vuelo' -> (61, 'atras+vuelo'); '20 caja (pedido aire; ...)' -> (20, 'aire') (se pide lo mismo que pidió
    el original; si la cabeza no se halla en la lámina oscura se cae igual que allá)"""
    fr, rest = label.split(" ", 1)
    if "(pedido " in rest: rest = rest.split("(pedido ", 1)[1].split(";", 1)[0]
    return int(fr), rest.strip()


def celda_atlas(path, at, idx):
    im = Image.open(path).convert("RGBA"); cw, ch = at["cell"]["w"], at["cell"]["h"]; c = at["columns"]
    x, y = (idx % c) * cw, (idx // c) * ch
    return np.asarray(im.crop((x, y, x + cw, y + ch)))


def traje(base_id, conf, z):
    dbase = os.path.join(ROOT, "data/roster.json"); RO = json.load(open(dbase, encoding="utf-8"))
    ent = next(c for c in RO["characters"] if c["id"] == base_id); bdir = os.path.join(ROOT, ent["dir"])
    B = json.load(open(os.path.join(bdir, ent["char"]), encoding="utf-8"))
    CEL, J = lamina(z, conf["hoja"]); T = ESCALA[conf["hoja"]]; ef = conf["efecto"]
    # atlas de la lámina = los que usan clips con _src; mapa inverso (atlas, índice) -> (cuadro, modo)
    LAM, inv = set(), {}
    for k, c in B["clips"].items():
        if c.get("_src"):
            LAM.add(c["atlas"])
            for i, lab in zip(c["frames"], c["_src"]): inv.setdefault((c["atlas"], i), modo_de(lab))
    # altura de guardia del original (px de su atlas): el cuadro "18 atras"
    g18 = next(((a, i) for (a, i), q in inv.items() if q == (18, "atras")), None)
    if g18 is None: sys.exit("%s: no hay cuadro '18 atras' en sus clips" % base_id)
    at0 = B["atlases"][g18[0]]; b0 = bbox(celda_atlas(os.path.join(bdir, at0["file"]), at0, g18[1])); SRC_H = b0[3] - b0[1]
    # ---- pivotes (misma lógica que integrar_aabbc / build_trio, con +vuelo y caja)
    c18 = CEL[18]; b18 = bbox(c18); H18 = b18[3] - b18[1]; BANDA = max(3, int(round(0.07 * H18)))
    _, x0_18, x1_18, _ = TRIO.pies(c18, BANDA, ef); D18 = (x1_18 - x0_18) / 2; K = SRC_H / H18
    a18 = c18[..., 3] > THR; top = b18[1]; hh = int(round(TRIO.CAB_FRAC * H18)); occ = a18[top:top + hh].any(0)
    l = r = int(np.median(np.nonzero(a18[top])[0]))
    while l > 0 and occ[l - 1]: l -= 1
    while r < occ.size - 1 and occ[r + 1]: r += 1
    y0t, x0t = max(0, top - 3), max(0, l - 3); TPL = gris(c18)[y0t:top + hh, x0t:r + 4]
    H18c = (x0t + TPL.shape[1] / 2, y0t + TPL.shape[0] / 2); P18x = x0_18 + D18; CAB, avisos = {}, []
    esc = lambda fr: TRIO.esc(T, fr)

    def cabeza(fr):
        if fr not in CAB:
            c, s = CEL[fr], esc(fr); g = gris(c); b = bbox(c); F = g[:b[1] + int(0.7 * (b[3] - b[1]))]
            t0 = Image.fromarray(np.uint8(np.clip(TPL, 0, 255))); t0 = t0.resize((max(4, round(t0.width * s)), max(4, round(t0.height * s))), Image.LANCZOS)
            best = (-2, None)
            for giro in TRIO.CAB_GIROS:
                t = np.asarray(t0.rotate(giro, resample=Image.BICUBIC, expand=True, fillcolor=128)).astype(np.float64)
                v, (iy, ix) = ncc_max(F, t)
                if v > best[0]: best = (v, (ix + t.shape[1] / 2, iy + t.shape[0] / 2))
            CAB[fr] = (best[1][0], best[1][1], best[0])
        return CAB[fr]

    def ancla(fr, modo):
        c, s = CEL[fr], esc(fr); bot, cx0, _, allb = TRIO.pies(c, max(3, int(round(BANDA * s))), ef)
        if modo in ("cabeza", "aire"):
            hx, hy, v = cabeza(fr)
            if v < TRIO.CAB_MIN:
                avisos.append("cuadro %d (%s): cabeza poco clara (%.2f); se usa %s" % (fr, modo, v, "ATRAS" if modo == "cabeza" else "CAJA"))
                if modo == "cabeza": return cx0 + D18 * s, bot + 1
                b = bbox(c); return (b[0] + b[2]) / 2, allb + 1
            px = hx + (P18x - H18c[0]) * s
            if modo == "cabeza": return px, bot + 1
            h13 = cabeza(13); off = (TRIO.pies(CEL[13], BANDA, ef)[3] + 1 - h13[1]) / esc(13)
            return px, hy + off * s
        if modo == "atras+celda": return cx0 + D18 * s, TRIO.PIES_Y + 1
        if modo.startswith("atras"): return cx0 + D18 * s, (allb if modo.endswith("+vuelo") else bot) + 1
        if modo == "caja": b = bbox(c); return (b[0] + b[2]) / 2, allb + 1
        sys.exit("ancla desconocida " + modo)

    FR = {}

    def cuadro(q):
        if q not in FR:
            px, py = ancla(*q); FR[q] = escalar(CEL[q[0]], px, py, K / esc(q[0]))
        return q

    # ---- qué cuadro oscuro va en cada cuadro de cada clip (mismo número de cuadros)
    plan, nota = {}, {}
    for k, c in B["clips"].items():
        if c["atlas"] in LAM:
            qs = [inv.get((c["atlas"], i)) for i in c["frames"]]
            if None in qs: sys.exit("%s/%s: cuadro sin origen en la lámina" % (base_id, k))
            plan[k] = (c["atlas"], [cuadro(q) for q in qs])
        elif k in ESTATICOS:
            plan[k] = ("traje_base", [cuadro(ESTATICOS[k])] * len(c["frames"]))
            nota[k] = "TRAJE: la lámina no trae este movimiento; se ve el cuadro %d oscuro x%d (antes: %s del atlas %s)." % (
                ESTATICOS[k][0], len(c["frames"]), k, c["atlas"])
    # ---- hojas: un atlas por grupo, celda uniforme, pivote en (L, T)
    grupos = {}
    for k, (g, qs) in plan.items():
        lst = grupos.setdefault(g, [])
        for q in qs:
            if q not in lst: lst.append(q)
    sheets, where, atl = {}, {}, {}
    for g, keys in grupos.items():
        L = max(FR[q][1] for q in keys) + MARGIN; R = max(FR[q][0].shape[1] - FR[q][1] for q in keys) + MARGIN
        Tt = max(FR[q][2] for q in keys) + MARGIN; Bm = max(0, max(FR[q][0].shape[0] - FR[q][2] for q in keys)) + MARGIN
        cw, ch = L + R, Tt + Bm; n = len(keys)
        cols = max(1, min(n, MAXSIDE // cw, int(round(math.sqrt(n * ch / cw))))); rows = (n + cols - 1) // cols
        sheet = np.zeros((rows * ch, cols * cw, 4), np.uint8)
        for j, q in enumerate(keys):
            o, PX, PY = FR[q]; y, x = (j // cols) * ch + Tt - PY, (j % cols) * cw + L - PX
            sheet[y:y + o.shape[0], x:x + o.shape[1]] = np.maximum(sheet[y:y + o.shape[0], x:x + o.shape[1]], o)
            where[(g, q)] = j
        sheets[g] = Image.fromarray(sheet, "RGBA")
        atl[g] = {"file": "%s_%s_%s.png" % (base_id, TRAJE_ID, g), "columns": cols, "rows": rows, "cell": {"w": cw, "h": ch},
                  "anchor": {"x": round(L / cw, 6), "y": round(Tt / ch, 6)},
                  "source": "%s: lámina %s de %s%s (cuadros de la entrega %s), guardia a %d px como el atlas original." % (
                      TOOL, conf["hoja"], SRC, ZIP[0], ENTREGA, SRC_H)}
    # ---- char.json del traje
    C = copy.deepcopy(B)
    for k, (g, qs) in plan.items():
        c = C["clips"][k]; c["atlas"] = g; c["frames"] = [where[(g, q)] for q in qs]
        c["_src"] = ["%d %s" % q for q in qs]
        if k in nota: c["_doc"] = nota[k]
    usados = {c["atlas"] for c in C["clips"].values()}
    keep = {}
    for g, a in B["atlases"].items():
        if g in usados and g not in atl:
            a = copy.deepcopy(a)
            for kk in ("file", "anchorsFile"):
                if kk in a: a[kk] = "../%s/%s" % (os.path.basename(os.path.normpath(bdir)), a[kk])
            keep[g] = a
    keep.update(atl); C["atlases"] = keep
    if C.get("portrait", {}).get("atlas") in LAM or C.get("portrait", {}).get("atlas") not in C["atlases"]:
        # retrato: silueta de la guardia oscura (como build_trio)
        g = plan["idle"][0]; a = atl[g]; q = plan["idle"][1][0]; j = where[(g, q)]; o, PX, PY = FR[q]; ib = bbox(o)
        L, Tt = round(a["anchor"]["x"] * a["cell"]["w"]), round(a["anchor"]["y"] * a["cell"]["h"])
        ox, oy = (j % a["columns"]) * a["cell"]["w"] + L - PX + ib[0], (j // a["columns"]) * a["cell"]["h"] + Tt - PY + ib[1]
        bh = ib[3] - ib[1]; head = int(round(0.42 * bh)); hx = int(round(ox + (ib[2] - ib[0]) / 2 - head / 2))
        C["portrait"] = {"atlas": g, "frame": j, "head": [hx, oy, head, head], "body": [ox, oy, ib[2] - ib[0], bh],
                         "_doc": "%s: silueta de la guardia del traje oscuro." % TOOL}
    C["traje"] = {"id": TRAJE_ID, "nombre": TRAJE_NOMBRE, "de": base_id,
                  "_doc": "SOLO VISUAL: mismo id, golpes, cajas, tiempos y número de cuadros por clip que %s.char.json "
                          "(%s). Arte: lámina %s de la entrega %s (%s%s, sha256 %s)." % (base_id, TOOL, conf["hoja"], ENTREGA, SRC, ZIP[0], ZIP[1])}
    C["_generated"] = "GENERADO por %s desde %s%s: no editar a mano (se regenera si cambia el personaje)." % (TOOL, ent["dir"], ent["char"])
    info = {"SRC_H": SRC_H, "H18": H18, "K": K, "warn": sorted(set(avisos)), "cab": {k: round(v[2], 2) for k, v in sorted(CAB.items())}}
    return sheets, C, info, ent


# ------------------------------------------------------------------------------------------------ datos de la entrega
def frases(z):
    F = json.loads(z.read("frases/frases_cartel_11.json")); return {p["id"]: p for p in F["personajes"]}


# Acentos corregidos (la entrega escribe "mia", "aqui", "tu" sin acento en El Patrón); el texto es el mismo.
ACENTOS = {"Esta plaza es mia. Y tu no sales de aqui.": "Esta plaza es mía. Y tú no sales de aquí.",
           "La plaza sigue siendo mia.": "La plaza sigue siendo mía."}


def cine(cid, conf, P):
    f = P["frases"]; a = lambda s: ACENTOS.get(s, s); nm = conf["name"]; NM = nm.upper()
    sub = {"el_prisionero": "Aquí no hay recreo. Aquí se aguanta.",            # su 2.ª frase de intro
           "el_patron": "Frío, autoritario. Pelea Muay Thai."}[cid]               # su "personalidad" en la entrega
    return {"name": nm, "bg": conf["bg"], "loc": "CEFERESO N.º 2 · PUENTE GRANDE, JAL.", "rim": conf["rim"], "provisional": True,
            "_doc": "%s: frases de la entrega %s (frases/frases_cartel_11.json, '%s'): intro.title = su 1.ª frase de intro; "
                    "ending.quote = su 1.ª frase de victoria. Sin historia inventada (TODO: VERIFICAR con el usuario)." % (TOOL, ENTREGA, cid),
            "intro": {"tag": "EXPEDIENTE // %s · NUEVO INGRESO" % NM, "title": a(f["intro"][0]), "sub": sub},
            "ending": {"tag": "CAMPEÓN DEL TORNEO // %s" % NM, "title": "%s conquista Puente Grande." % nm,
                       "sub": "Derrotó a todos los contendientes del torneo.", "quote": a(f["victoria"][0])}}


ESTILO = {"el_prisionero": "potencia", "el_patron": "contra"}


def main():
    z = abrir(); P = frases(z)
    NORM = json.load(open(os.path.join(ROOT, "data/normals.json"), encoding="utf-8"))
    FD = json.load(open(os.path.join(ROOT, "data/frame_data.json"), encoding="utf-8"))
    # build_trio con esta entrega
    TRIO.TOOL, TRIO.ENTREGA, TRIO.SRC = TOOL, ENTREGA, SRC
    TRIO.ZIPS = {"ligero": ZIP}; TRIO.fuente = fuente_ligero; TRIO.PREVIEW = PREVIEW
    TRIO.NAME_SRC = "nombre del golpe: JSON de la entrega (%s); comando = el de esa ranura en El Aedillo/Gasu/Omar (TODO: VERIFICAR con el usuario)" % ENTREGA
    for k in NUEVOS: TRIO.ESCALA[k] = ESCALA[k]
    files, stale, infos = {}, [], {}
    rp = os.path.join(ROOT, "data/roster.json"); rtxt0 = open(rp, encoding="utf-8").read(); RO = json.loads(rtxt0)
    hp = os.path.join(ROOT, "data/hidden_particle_fx.json"); htxt0 = open(hp, encoding="utf-8").read(); HF = json.loads(htxt0)
    cp = os.path.join(ROOT, "data/fighter_cinematics.json"); ctxt0 = open(cp, encoding="utf-8").read(); CI = json.loads(ctxt0)
    gp = os.path.join(ROOT, "data/config.json"); gtxt0 = open(gp, encoding="utf-8").read(); CG = json.loads(gtxt0)

    def lista(dst, mine):
        if os.path.isdir(dst): stale.extend(os.path.join(dst, f) for f in sorted(os.listdir(dst)) if f not in mine)

    for cid, conf in NUEVOS.items():
        sheets, char, infos[cid] = TRIO.construir(cid, conf, {"ligero": z}, NORM, FD)
        char["source"] = ("Entrega del usuario %s: %s%s (lámina personajes/%s/, su atlas_maestro.json), sha256 %s. Hojas de aquí = "
                          "los 34 cuadros normalizados por cuadro (ESCALA de %s) y reducidos a %d px de guardia." % (
                              ENTREGA, SRC, ZIP[0], conf["hoja"], ZIP[1], TOOL, TRIO.SRC_H))
        ch = injertar(char, cid, HF); infos[cid]["injerto"] = ch
        dst = os.path.join(ROOT, "assets/combat", cid)
        for g, im in sheets.items():
            p = os.path.join(dst, char["atlases"][g]["file"]); data = png_bytes(im, p)
            char["atlases"][g]["sha256"] = sha256b(data); files[p] = data
        cj = os.path.join(dst, cid + ".char.json"); files[cj] = (json.dumps(char, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        lista(dst, {os.path.basename(p) for p in files if os.path.dirname(p) == dst})
        p = P[cid]
        entry = {"id": cid, "name": conf["name"], "dir": "assets/combat/%s/" % cid, "char": cid + ".char.json", "status": "playable",
                 "provisional": True,
                 "origen": "entrega del usuario %s (%s%s, personajes/%s/): %s; hojas y char.json de %s" % (ENTREGA, SRC, ZIP[0], cid, p["descripcion"], TOOL),
                 "notes": "Personaje NUEVO (%s). Nombre: el \"sugerido\" de la entrega%s. PROVISIONAL: la entrega no trae caminar, "
                          "recibir golpe, caída, K.O., victoria ni agarre (se ve la guardia). Se puede elegir; no sale como rival "
                          "automático. Don Garravas sigue de jefe final (decisión del usuario). Frame-data y daños = DISEÑO. "
                          "GENERADO por %s: no editar a mano." % (ENTREGA, " (confirmado por Viridiana, según la nota de la entrega)"
                                                                   if cid == "el_patron" else "", TOOL),
                 "perfil": {"reo": None, "celda": None, "alias": None, "src": "sin expediente (personaje nuevo)"}}
        lst = RO["characters"]; i = next((k for k, c in enumerate(lst) if c["id"] == cid), None)
        if i is None: lst.append(entry)
        else: lst[i] = entry
        CI["fighters"][cid] = cine(cid, conf, p)
        CG["ai"]["fighterStyle"][cid] = {"style": ESTILO[cid], "fuente": "entrega %s, personalidad: \"%s\" (PROVISIONAL)" % (ENTREGA, p["personalidad"])}

    for bid, conf in TRAJES.items():
        sheets, C, infos[bid + "_" + TRAJE_ID], ent = traje(bid, conf, z)
        tid = "%s_%s" % (bid, TRAJE_ID); dst = os.path.join(ROOT, "assets/combat", tid)
        for g, im in sheets.items():
            p = os.path.join(dst, C["atlases"][g]["file"]); data = png_bytes(im, p)
            C["atlases"][g]["sha256"] = sha256b(data); files[p] = data
        cj = os.path.join(dst, tid + ".char.json"); files[cj] = (json.dumps(C, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        lista(dst, {os.path.basename(p) for p in files if os.path.dirname(p) == dst})
        e = next(c for c in RO["characters"] if c["id"] == bid)
        e["trajes"] = [{"id": TRAJE_ID, "nombre": TRAJE_NOMBRE, "dir": "assets/combat/%s/" % tid, "char": tid + ".char.json",
                        "origen": "entrega del usuario %s (%s%s, lámina %s); %s" % (ENTREGA, SRC, ZIP[0], conf["hoja"], TOOL)}]

    def dump(path, obj, txt0):
        ind = 1 if json.dumps(json.loads(txt0), ensure_ascii=False, indent=1) + "\n" == txt0 else 2
        files[path] = (json.dumps(obj, ensure_ascii=False, indent=ind) + "\n").encode("utf-8")
    dump(rp, RO, rtxt0); dump(hp, HF, htxt0); dump(cp, CI, ctxt0); dump(gp, CG, gtxt0)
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
    for k, i in infos.items():
        print("%s: %s" % (k, " ".join("%s=%s" % (a, (round(b, 4) if isinstance(b, float) else b)) for a, b in i.items() if a not in ("cab", "warn"))))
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
