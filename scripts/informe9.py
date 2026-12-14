"""Informe offline de una distribución generada por Distribuir.cmd, sin datos de ejecución."""

import base64
import html
import re
from zipfile import ZipFile

from .distribuir import DEST, audit, git, sources

LESSONS = (
    ("01-Academia", "Academia y preparación"),
    ("02-Meridiano", "Primera visita a Meridiano"),
    ("03-Primera-mision", "Primera misión"),
    ("04-Investigacion-y-recuperacion", "Investigación y recuperación"),
)


def clean(s):
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 <small>\2</small>", html.escape(s)).replace(
        "`", ""
    )


def tutorials(media):
    if not media.exists() and not media.is_symlink():
        return "<span>Esta copia incluye las fuentes y la documentación. Los tutoriales se distribuyen por separado.</span>"
    links = []
    for key, label in LESSONS:
        for ext in (".mp4", ".md", ".vtt"):
            item = media / (key + ext)
            if item.resolve() != item or not item.is_file() or not item.stat().st_size:
                raise ValueError(f"Entrega audiovisual incompleta. Revisá {item.name}.")
        links.append(
            f'<div><a href="tutoriales/{key}.mp4">{key[:2]} · {label}</a>'
            f'<a download href="tutoriales/{key}.md" aria-label="Transcripción de {label}">Texto</a>'
            f'<a download href="tutoriales/{key}.vtt" aria-label="Subtítulos de {label}">VTT</a></div>'
        )
    return "".join(links)


def render(archive, package, rev, sha, media):
    def data(path):
        return archive.read(package + "/" + path)

    def enc(path):
        return base64.b64encode(data(path)).decode("ascii")

    def view(k):
        return "data:image/png;base64," + enc("docs/etapa9/capturas/" + k + ".png")

    report = data("scripts/informe9.html").decode()
    matrix = data("docs/etapa9/matriz.md").decode()
    results = data("docs/etapa9/pruebas.md").decode()
    rows = [
        [clean(z.strip()) for z in r.strip("|").split("|")]
        for r in matrix.splitlines()
        if re.match(r"^\| [0-9]{2} ", r)
    ]
    if len(rows) != 31 or not all(
        len(r) == 8 and all(r) and r[0].startswith(f"{i:02d} ") for i, r in enumerate(rows, 1)
    ):
        raise ValueError("Matriz incompleta.")
    count = re.findall(r"\b(\d{3,}) pruebas\b", results)
    if not count:
        raise ValueError("Faltan resultados de regresión.")
    listado = "\n".join(
        '<tr><th scope="row">'
        + r[0]
        + "</th>"
        + "".join("<td>" + v + "</td>" for v in r[1:])
        + "</tr>"
        for r in rows
    )
    cards = []
    for i, (group, n, caption) in enumerate(
        [
            (
                "Inicio",
                "inicio",
                "El Hub era el primer punto de trabajo. Ahora se puede estudiar antes de iniciar la misión.",
            ),
            (
                "Meridiano",
                "meridiano",
                "Seguimiento, alarma, subsistemas y tendencia visibles a la vez. Las lecturas corresponden a instantes distintos.",
            ),
            (
                "Academia",
                "academia",
                "Índice por trayectorias, requisitos, autoevaluación y progreso guardado localmente.",
            ),
        ]
    ):
        names = ["antes-" + ("hub" if i == 0 else n), "propuesta-" + n, n]
        pictures = "".join(
            f'<img src="{view(pic)}" alt="{group}, {label}" ' + ("hidden" if j != 2 else "") + ">"
            for j, (pic, label) in enumerate(
                zip(names, ["anterior", "estudio", "integrado"], strict=True)
            )
        )
        cards.append(
            '<section class="ejemplo" '
            + ("hidden" if i != 1 else "")
            + '><div class="frame">'
            + pictures
            + "</div><p>"
            + caption
            + "</p></section>"
        )
    cases = []
    for name, label in [
        ("amenazas-1", "Threat Hunting · primer aviso"),
        ("zabbix", "Zabbix · estado del receptor"),
        ("02-custodia", "Linux · preservación de la evidencia"),
        ("meridiano-antes", "Meridiano · presentación anterior"),
        ("mct-despues", "Open MCT · contraste de las dos muestras"),
        ("fim-2", "Wazuh · segundo cambio de integridad"),
        ("evaluacion", "Instructor · evaluación del ejercicio sintético"),
    ]:
        uri = enc("docs/etapa9/forense/guardia/" + name + ".png")
        cases.append(
            f'<details><summary>{label}</summary><img src="data:image/png;base64,{uri}" alt="{label}"></details>'
        )
    thermal = "".join(
        f'<details><summary>{label}</summary><img src="{view(name)}" alt="{label}"></details>'
        for name, label in [
            ("yamcs-asistente", "Yamcs · aislamiento del calefactor en la copia"),
            ("recuperacion-mct", "Open MCT · demanda, consumo y temperatura"),
        ]
    )
    videos = tutorials(media)
    station = "".join(
        f'<details><summary>{label}</summary><img src="data:image/png;base64,{enc("docs/etapa9/forense/" + name + ".png")}" alt="{label}"></details>'
        for name, label in [
            ("zabbix02", "CYB-02 · caída de la recepción en Zabbix"),
            ("zabbix02-retorno", "CYB-02 · retorno del servicio en Zabbix"),
            ("cierre02", "CYB-02 · secuencia y evaluación desde el Hub"),
            ("estaciones08", "CYB-08 · verificación del puesto de estaciones"),
        ]
    )
    fields = {
        "REVISION": rev[:12],
        "NOMBREZIP": package,
        "HUELLA": sha,
        "FUENTE": enc("socl/ui/plex-sans.woff2"),
        "MARCA": enc("socl/ui/brand/socl.svg"),
        "PRUEBAS": count[-1],
        "LECCIONES": videos,
        "EVIDENCIAS": "".join(cases),
        "TERMICA": thermal,
        "ESTACION": station,
        "FILAS": listado,
        "GALERIA": "".join(cards),
    }
    if not all(t in report for t in fields):
        raise ValueError("Plantilla de auditoría incompleta.")
    return re.sub("|".join(fields), lambda m: fields[m.group()], report)


def main():
    rev = git("rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    package = "SOC-L-fuentes-" + rev[:12]
    root = DEST / package
    src = root / (package + ".zip")
    checksum = root / "SHA256SUMS"
    if any(p.resolve() != p for p in (root, src, checksum)):
        raise ValueError("Ruta de distribución no válida.")
    sha = audit(src, package + "/", sources(rev))
    if sha != checksum.read_text("ascii").split()[0]:
        raise ValueError("Cambió la huella de la distribución.")
    with ZipFile(src) as archive:
        if archive.comment != rev.encode():
            raise ValueError("El ZIP pertenece a otra revisión.")
        report = render(archive, package, rev, sha, root / "tutoriales")
    path = root / "Informe-SOC-L.html"
    if path.exists():
        if path.resolve() != path or path.read_bytes() != report.encode():
            raise FileExistsError("Se conservó el informe anterior.")
    else:
        with path.open("xb") as f:
            f.write(report.encode())
    print(path)


if __name__ == "__main__":
    main()
