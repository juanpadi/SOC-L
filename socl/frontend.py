"""Empaquetado local de Meridiano y recursos de identidad de SOCL Austral."""

from base64 import b64encode
from pathlib import Path
from tempfile import NamedTemporaryFile

from socl.ubicacion import en_unidad_local

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "ui"
BRAND = SOURCE / "brand"
ICONS = ("austral.ico", "austral-32.png", "austral.svg", "austral-180.png")
STATIC = ROOT / "static"
SCRIPTS = (
    "vendor/d3-array.min.js",
    "vendor/d3-geo.min.js",
    "symbols.js",
    "drawing.js",
    "surfaces.js",
    "app.js",
)


def source(name):
    return (SOURCE / name).read_text(encoding="utf-8")


def assets():
    """Agrupar sólo recursos propios y de distribución local. Sin Node ni red."""
    font = b64encode((SOURCE / "plex-sans.woff2").read_bytes()).decode("ascii")

    def stylesheet(name):
        return source(name).replace("plex-sans.woff2", "data:font/woff2;base64," + font)

    return {
        "style.css": stylesheet("style.css") + "\n" + source("meridiano.css"),
        "app.js": "\n;\n".join(source(name) for name in SCRIPTS),
        "mct.html": source("mct.html").replace("/* MERIDIANO */", stylesheet("mct.css")),
        "index.html": source("index.html"),
    }


def build():
    """Publicar únicamente los archivos que cambiaron, sin exponer escrituras parciales."""
    if not en_unidad_local(STATIC) or STATIC.resolve() != STATIC:
        raise OSError(
            "La interfaz necesita el directorio del proyecto en la unidad del proyecto, sin enlaces."
        )
    for name, text in assets().items():
        dest = STATIC / name
        content = text.encode("utf-8")
        if dest.is_symlink() or dest.is_junction():
            raise OSError(f"Destino enlazado en la interfaz local: {name}")
        if dest.is_file() and dest.read_bytes() == content:
            continue
        with NamedTemporaryFile(dir=STATIC, delete_on_close=False) as temp:
            temp.write(content)
            temp.close()
            Path(temp.name).replace(dest)


if __name__ == "__main__":
    build()
