"""Exporta los SVG de marca/logo a PNG con fondo transparente usando Chrome.
Uso: python exportar_png.py"""
import pathlib, re, subprocess

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
AQUI = pathlib.Path(__file__).parent
LOGO, PNG = AQUI / "logo", AQUI / "logo" / "png"
PNG.mkdir(exist_ok=True)

TRABAJOS = [  # (svg, nombre png, ancho px)
    ("willo-icono-app.svg", "willo-icono-app-1024.png", 1024),
    ("willo-icono-app.svg", "willo-icono-app-512.png", 512),
    ("willo-icono-app.svg", "willo-icono-app-192.png", 192),
    ("willo-icono-app.svg", "willo-icono-app-180.png", 180),
    ("willo-favicon.svg", "willo-favicon-32.png", 32),
    ("willo-simbolo-salvia.svg", "willo-simbolo-salvia-1024.png", 1024),
    ("willo-simbolo-blanco.svg", "willo-simbolo-blanco-1024.png", 1024),
    ("willo-wordmark-verde.svg", "willo-wordmark-verde-2400.png", 2400),
    ("willo-wordmark-blanco.svg", "willo-wordmark-blanco-2400.png", 2400),
    ("willo-horizontal-color.svg", "willo-horizontal-color-2400.png", 2400),
    ("willo-horizontal-verde.svg", "willo-horizontal-verde-2400.png", 2400),
    ("willo-horizontal-blanco.svg", "willo-horizontal-blanco-2400.png", 2400),
]

for svg, png, ancho in TRABAJOS:
    vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', (LOGO / svg).read_text(encoding="utf-8"))
    w, h = float(vb.group(1)), float(vb.group(2))
    alto = round(ancho * h / w)
    html = AQUI / "_export.html"
    html.write_text(f'<!doctype html><style>html,body{{margin:0;background:transparent}}img{{display:block;width:{ancho}px;height:{alto}px}}</style>'
                    f'<img src="{(LOGO / svg).as_uri()}">', encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                    "--default-background-color=00000000", f"--window-size={ancho},{alto}",
                    f"--screenshot={PNG / png}", html.as_uri()], capture_output=True)
    print(png, ancho, "x", alto, (PNG / png).exists())
(AQUI / "_export.html").unlink()
