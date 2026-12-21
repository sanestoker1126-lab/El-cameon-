"""Halos de luz, clima y colores de relleno de los 4 escenarios con fondos 'impacto_*' (data/stages.json).
Lámparas detectadas con luminancia > 200 (componentes conexos) sobre la imagen ORIGINAL y elegidas a ojo
(descartados reflejos en charcos y partes del mismo letrero); las coordenadas se pasan a la imagen recortada por
tools/fondos_impacto_20261213.py. El tinte de cada halo es el color medio del anillo r..2r alrededor de la lámpara.
Uso: python3 tools/luces_fondos_impacto_20261213.py   (desde la raíz; necesita Pillow y numpy)"""
import json
import numpy as np
from PIL import Image
CORTE = {"impacto_mercado": (1.2027, 127, 44), "impacto_patio": (1.2385, 150, 92)}   # escala, recorte x, fila inicial
# (x, y, r) en la imagen ORIGINAL, tipo
LUCES = {
 "impacto_carretera": [((1039,197,28),"farola"),((673,293,18),"farola"),((946,325,16),"farola")],
 "impacto_interior":  [((920,31,46),"farola"),((243,181,37),"ventana"),((843,253,28),"muro"),((1012,224,20),"muro"),
                       ((1036,275,14),"muro"),((1039,316,16),"ventana"),((1150,95,15),"muro")],
 "impacto_mercado":   [((363,214,40),"neon","#ffd84a"),((180,275,33),"farola"),((1000,277,29),"farola"),((749,261,21),"neon"),
                       ((710,186,19),"neon"),((564,202,24),"neon"),((855,280,17),"neon"),((437,309,20),"farola")],
 "impacto_patio":     [((129,150,38),"muro"),((252,159,23),"muro"),((214,298,18),"ventana"),((560,168,14),"torre")],
}
CLIMA = {
 "atardecer_cancha": {"rain": {"count": 38, "speed": 10, "drift": -1.4, "len": 14, "alpha": 0.09}, "wetFloor": {"alpha": 0.18},
                      "lightning": {"every": 900, "jitter": 320, "frames": 3, "alpha": 0.13},
                      "fog": {"count": 5, "alpha": 0.10, "tint": "#8a7a6a", "y": 430, "h": 70, "speed": 0.18}},
 "pasillo_celdas":   {"wetFloor": {"alpha": 0.22}, "fog": {"count": 4, "alpha": 0.09, "tint": "#b39a7a", "y": 440, "h": 60, "speed": 0.08}},
 "patio_morado":     {"rain": {"count": 26, "speed": 9, "drift": -0.8, "len": 12, "alpha": 0.07}, "wetFloor": {"alpha": 0.24},
                      "fog": {"count": 4, "alpha": 0.07, "tint": "#6a7fb0", "y": 440, "h": 60, "speed": 0.12}},
 "patio_verde":      {"wetFloor": {"alpha": 0.08}, "fog": {"count": 4, "alpha": 0.065, "tint": "#7d93b5", "y": 420, "h": 90, "speed": 0.14}},
}
ESCENARIO = {"atardecer_cancha": "impacto_carretera", "pasillo_celdas": "impacto_interior", "patio_morado": "impacto_mercado", "patio_verde": "impacto_patio"}
def hexc(c): return int(c[0]) << 16 | int(c[1]) << 8 | int(c[2])
def main():
    st = json.load(open("data/stages.json"))
    for s in st["stages"]:
        if s["id"] not in ESCENARIO: continue
        n = ESCENARIO[s["id"]]
        orig = np.asarray(Image.open(f"sources/fondos_impacto_originales/{n}.webp").convert("RGB")).astype(float)
        H, W, _ = orig.shape; yy, xx = np.mgrid[0:H, 0:W]
        k, x0, y0 = CORTE.get(n, (1, 0, 0)); luces = []
        for item in LUCES[n]:
            (x, y, r), kind = item[0], item[1]
            d = np.hypot(xx - x, yy - y); m = (d >= r) & (d <= 2 * r)
            col = orig[m].mean(0); col = col * (255 / max(1, col.max()))
            nx, ny, nr = round(x * k - x0), round((y - y0) * k), round(r * k)
            if not (0 <= nx < 1260 and 0 <= ny < 540): continue
            luces.append({"x": nx, "y": ny, "r": nr, "kind": kind, "tint": item[2] if len(item) > 2 else "#%06x" % hexc(col)})
        s["lights"] = luces
        s["_lightsDoc"] = f"tools/luces_fondos_impacto_20261213.py: {len(luces)} lámparas medidas (luminancia > 200) y elegidas a ojo; tinte = color del anillo alrededor (el letrero amarillo del mercado, a mano: su anillo sale blanco). 'neon' parpadea (letreros)."
        s.update(CLIMA[s["id"]])
        # relleno procedural (pantallas muy anchas / zoom): colores medidos de la propia imagen
        cur = np.asarray(Image.open(f"assets/stages/{n}.webp").convert("RGB")).astype(float)
        top, mid, bot = cur[:60].reshape(-1, 3).mean(0), cur[200:320].reshape(-1, 3).mean(0), cur[470:].reshape(-1, 3).mean(0)
        s["theme"] = {"sky": hexc(top), "back": hexc(mid), "pillar": hexc(mid * 0.7), "floor": hexc(bot),
                      "line": hexc(np.minimum(255, mid * 1.8)), "glow": hexc(np.minimum(255, mid * 1.3))}
        s["art"]["_doc"] = f"{n}.webp 1260x540 (entrega del usuario; ver tools/fondos_impacto_20261213.py). Halos, clima y colores: tools/luces_fondos_impacto_20261213.py."
    json.dump(st, open("data/stages.json", "w"), ensure_ascii=False, indent=2); open("data/stages.json", "a").write("\n")
    print("ok")
main()
