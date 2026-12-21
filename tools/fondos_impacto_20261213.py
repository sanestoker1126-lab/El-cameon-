"""Fondos 'impacto_*' (entrega del usuario, integrados en King el 2026-11-19): quita franjas negras / marco.
Lee los ORIGINALES intactos de sources/fondos_impacto_originales/ y escribe assets/stages/<nombre>.webp a 1260x540.
- impacto_mercado: marco gris de 1 px y franjas negras (filas 0-43 y 493-539) -> se recorta el contenido (filas 44-492).
- impacto_patio:   franja negra arriba (filas 0-91) y degradado a negro abajo (528-539) -> contenido filas 92-527.
El contenido se escala (Lanczos) hasta 540 de alto y se recorta centrado a 1260 de ancho. Los otros dos no cambian.
Uso: python3 tools/fondos_impacto_20261213.py [--check]   (desde la raíz del proyecto; necesita Pillow)"""
import sys, hashlib, io
from PIL import Image
SRC = "sources/fondos_impacto_originales/"; DST = "assets/stages/"
CORTES = {"impacto_mercado": (44, 493), "impacto_patio": (92, 528)}
def procesar(nombre, y0, y1):
    im = Image.open(SRC + nombre + ".webp").convert("RGB")
    c = im.crop((0, y0, im.width, y1)); k = 540 / c.height
    c = c.resize((round(c.width * k), 540), Image.LANCZOS)
    x0 = (c.width - 1260) // 2
    out = io.BytesIO(); c.crop((x0, 0, x0 + 1260, 540)).save(out, "WEBP", quality=90, method=6)
    return out.getvalue(), k, x0
if __name__ == "__main__":
    check = "--check" in sys.argv; mal = 0
    for n, (y0, y1) in CORTES.items():
        data, k, x0 = procesar(n, y0, y1)
        print(f"{n}: filas {y0}-{y1-1}, escala {k:.4f}, recorte x {x0}; sha256 {hashlib.sha256(data).hexdigest()[:16]}")
        if check:
            if open(DST + n + ".webp", "rb").read() != data: print("  DESACTUALIZADO"); mal += 1
        else: open(DST + n + ".webp", "wb").write(data)
    sys.exit(1 if mal else 0)
