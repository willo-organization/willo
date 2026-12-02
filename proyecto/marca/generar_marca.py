"""Genera el logo de Willo en SVG a partir de su geometría.
Uso: <python con fonttools> generar_marca.py   (escribe marca/logo/*.svg)

El símbolo es la vectorización del logo original, con mejoras ligeras y medidas redondas
en función del grosor del trazo S:
- Caja de 7 S de ancho por 5 S de alto.
- Cabeza de 1,75 S de diámetro; 0,75 S de aire hasta el arco, que queda justo a media altura (2,5 S).
- Brazo, valle y pico separados 1,5 S en horizontal.
- Borde superior de los brazos a la altura del centro de la cabeza.
"""
import json, math, pathlib, re, subprocess, sys

AQUI = pathlib.Path(__file__).parent
LOGO = AQUI / "logo"
LOGO.mkdir(exist_ok=True)

SALVIA, BLANCO = "#6A8059", "#FFFFFF"   # salvia Willo (intermedio entre la salvia original y el verde bosque)
VERDE, CREMA, NOCHE, TEXTO = "#3E5A34", "#F4F5EF", "#0E140D", "#1E2A1B"
S = 43  # grosor del trazo en un lienzo de 512


def medidas(S=S):
    """Coordenadas del símbolo a partir de S, centrado en 512 × 512."""
    x0, y0 = 256 - 3.5 * S, 256 - 2.5 * S          # esquina superior izquierda de la caja de 7 S × 5 S
    m = dict(S=S, x0=x0, y0=y0, ancho=7 * S, alto=5 * S)
    m["cabeza"] = (256, y0 + 0.875 * S, 0.875 * S)  # centro y radio (diámetro 1,75 S)
    m["brazo_y"] = y0 + 0.875 * S + S / 2          # borde superior del brazo = centro de la cabeza
    m["pico_y"] = y0 + 3 * S                       # línea central del arco (borde superior a 2,5 S)
    m["fondo_y"] = y0 + 4.5 * S                    # línea central de los valles (borde inferior a 5 S)
    m["xs"] = [x0 + 0.5 * S, x0 + 2 * S, 256, x0 + 5 * S, x0 + 6.5 * S]  # brazo, valle, pico, valle, brazo
    return m


def trazo_w(m):
    S, (xb, xv, xp, xv2, xb2) = m["S"], m["xs"]
    a, f, p = m["brazo_y"], m["fondo_y"], m["pico_y"]
    h = 0.55 * (f - a)  # asa vertical del brazo
    k = 0.6 * S         # asas horizontales
    n = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")
    return (f"M{n(xb)} {n(a)} C{n(xb)} {n(a + h)} {n(xv - k)} {n(f)} {n(xv)} {n(f)} "
            f"C{n(xv + k)} {n(f)} {n(xp - k)} {n(p)} {n(xp)} {n(p)} "
            f"C{n(xp + k)} {n(p)} {n(xv2 - k)} {n(f)} {n(xv2)} {n(f)} "
            f"C{n(xv2 + k)} {n(f)} {n(xb2)} {n(a + h)} {n(xb2)} {n(a)}")


# ---------- Símbolo ----------
def simbolo_geo(pequeno=False):
    """Trazo, grosor y cabeza. La versión pequeña (32 px o menos) tiene trazo de 1,1 S y cabeza de 1,9 S."""
    m = medidas()
    cx, cy, r = m["cabeza"]
    if pequeno:
        return trazo_w(m), 1.1 * S, (cx, cy, 0.95 * S)
    return trazo_w(m), S, (cx, cy, r)


def simbolo(color, pequeno=False):
    d, grosor, (cx, cy, r) = simbolo_geo(pequeno)
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{grosor:g}" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="{color}"/>')


def simbolo_caja(pequeno=False):
    m = medidas()
    return m["x0"], m["y0"], m["x0"] + m["ancho"], m["y0"] + m["alto"]


def svg(contenido, ancho, alto, titulo):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho:.0f} {alto:.0f}" role="img" aria-label="{titulo}">'
            f'<title>{titulo}</title>{contenido}</svg>\n')


# ---------- Wordmark ----------
def wordmark():
    """Trazados de «willo» en Fraunces (wght 580, opsz 144, SOFT 30, WONK 0) con el punto de la i redondo."""
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.boundsPen import BoundsPen
    fuente = AQUI.parent.parent / "web/node_modules/@fontsource-variable/fraunces/files/fraunces-latin-full-normal.woff2"
    f = instancer.instantiateVariableFont(TTFont(fuente), {"wght": 580, "opsz": 144, "SOFT": 30, "WONK": 0})
    upm, cmap, gs, hmtx = f["head"].unitsPerEm, f.getBestCmap(), f.getGlyphSet(), f["hmtx"]
    tracking = -0.012 * upm
    x, trazos, punto = 0.0, [], None
    caja = BoundsPen(gs)
    for ch in "willo":
        g = cmap[ord(ch)]
        if ch == "i" and "dotlessi" in gs:
            # punto de la i: mismo círculo que la cabeza del símbolo
            from fontTools.pens.recordingPen import DecomposingRecordingPen
            rec = DecomposingRecordingPen(gs); gs[g].draw(rec)
            contornos, actual = [], []
            for op, args in rec.value:
                actual.append((op, args))
                if op in ("closePath", "endPath"):
                    contornos.append(actual); actual = []
            def caja_contorno(c):
                pts = [p for _, a in c for p in a]
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                return min(xs), min(ys), max(xs), max(ys)
            cajas = [caja_contorno(c) for c in contornos if c]
            dx0, dy0, dx1, dy1 = max(cajas, key=lambda b: b[1])  # el contorno más alto es el punto
            diam = ((dx1 - dx0) + (dy1 - dy0)) / 2
            punto = (x + (dx0 + dx1) / 2, -(dy0 + dy1) / 2, diam / 2)
            g = "dotlessi"
        pen = SVGPathPen(gs)
        gs[g].draw(TransformPen(pen, (1, 0, 0, -1, x, 0)))
        gs[g].draw(TransformPen(caja, (1, 0, 0, 1, x, 0)))
        trazos.append(pen.getCommands())
        x += hmtx[g][0] + tracking
    x0, y0, x1, y1 = caja.bounds
    alto_l = BoundsPen(gs); gs[cmap[ord("l")]].draw(alto_l)
    ancho_o = BoundsPen(gs); gs[cmap[ord("o")]].draw(ancho_o)
    alto_x = BoundsPen(gs); gs[cmap[ord("x")]].draw(alto_x)
    return dict(d=" ".join(trazos), punto=punto, x0=x0, x1=x1, arriba=-max(y1, -punto[1] + punto[2] if punto else y1),
                abajo=-y0, alto_l=alto_l.bounds[3], ancho_o=ancho_o.bounds[2] - ancho_o.bounds[0], alto_x=alto_x.bounds[3])


def wordmark_svg(wm, color, margen=0.0):
    px, py, pr = wm["punto"]
    g = f'<path d="{wm["d"]}" fill="{color}"/><circle cx="{px:.1f}" cy="{py:.1f}" r="{pr:.1f}" fill="{color}"/>'
    ancho, alto = wm["x1"] - wm["x0"], wm["abajo"] - wm["arriba"]
    m = margen * alto
    return svg(f'<g transform="translate({-wm["x0"] + m:.1f} {-wm["arriba"] + m:.1f})">{g}</g>', ancho + 2 * m, alto + 2 * m, "Willo")


def horizontal_svg(wm, color, color_icono=None):
    """Icono + wordmark: el icono mide 0,92 veces la altura de la «l», se apoya en la línea base con un 2 % de
    compensación óptica y se separa 0,22 veces la altura de la «l».
    Con color_icono, el icono lleva ese fondo y el símbolo en blanco; sin él, el icono es de una tinta con el símbolo calado."""
    al = wm["alto_l"]
    if color_icono:
        icono = f'<rect width="512" height="512" rx="114" fill="{color_icono}"/>' + simbolo(BLANCO)
        defs = ""
    else:
        defs = (f'<defs><mask id="calado"><rect width="512" height="512" fill="#fff"/>{simbolo("#000")}</mask></defs>')
        icono = f'<rect width="512" height="512" rx="114" fill="{color}" mask="url(#calado)"/>'
    px, py, pr = wm["punto"]
    t = 0.92 * al
    y_icono = 0.02 * t - t
    dx = t + 0.22 * al - wm["x0"]
    palabra = f'<g transform="translate({dx:.1f} 0)"><path d="{wm["d"]}" fill="{color}"/><circle cx="{px:.1f}" cy="{py:.1f}" r="{pr:.1f}" fill="{color}"/></g>'
    arriba, abajo = min(y_icono, wm["arriba"]), max(y_icono + t, wm["abajo"])
    contenido = f'{defs}<g transform="translate(0 {-arriba:.1f})"><g transform="translate(0 {y_icono:.1f}) scale({t / 512:.5f})">{icono}</g>{palabra}</g>'
    return svg(contenido, dx + wm["x1"], abajo - arriba, "Willo")


if __name__ == "__main__":
    icono = lambda pequeno=False: f'<rect width="512" height="512" rx="114" fill="{SALVIA}"/>' + simbolo(BLANCO, pequeno)
    salidas = {
        "willo-simbolo-salvia.svg": svg(simbolo(SALVIA), 512, 512, "Símbolo de Willo"),
        "willo-simbolo-verde.svg": svg(simbolo(VERDE), 512, 512, "Símbolo de Willo"),
        "willo-simbolo-blanco.svg": svg(simbolo(BLANCO), 512, 512, "Símbolo de Willo"),
        "willo-simbolo-noche.svg": svg(simbolo(NOCHE), 512, 512, "Símbolo de Willo"),
        "willo-simbolo-pequeno-salvia.svg": svg(simbolo(SALVIA, True), 512, 512, "Símbolo de Willo"),
        "willo-icono-app.svg": svg(icono(), 512, 512, "Willo"),
        "willo-favicon.svg": svg(icono(True), 512, 512, "Willo"),
    }
    wm = wordmark()
    for nombre, color in (("verde", VERDE), ("blanco", BLANCO), ("noche", NOCHE)):
        salidas[f"willo-wordmark-{nombre}.svg"] = wordmark_svg(wm, color)
        salidas[f"willo-horizontal-{nombre}.svg"] = horizontal_svg(wm, color)
    salidas["willo-horizontal-color.svg"] = horizontal_svg(wm, VERDE, SALVIA)
    for nombre, contenido in salidas.items():
        (LOGO / nombre).write_text(contenido, encoding="utf-8")
    json.dump({k: v for k, v in wm.items() if k != "d"}, open(AQUI / "logo" / "medidas-wordmark.json", "w"), indent=1)
    print("ok", len(salidas), "archivos")
