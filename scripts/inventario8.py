"""SBOM de bloqueos de fuentes. No enumera cuentas ni inspecciona secretos."""

import argparse
import base64
import hashlib
import json
import re
from importlib import metadata
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]


def inventory():
    records = []

    def component(eco, name, version, license_name, alg, digest, usage="required"):
        purl = f"pkg:{eco}/{quote(name, safe='/')}@{version}"
        row = {
            "type": "library",
            "bom-ref": purl,
            "purl": purl,
            "name": name,
            "version": version,
            "scope": usage,
            "hashes": [{"alg": alg, "content": digest}],
        }
        if license_name:
            row["licenses"] = [{"license": {"name": license_name}}]
        records.append(row)

    for line in (ROOT / "requirements.txt").read_text("utf8").splitlines():
        match = re.fullmatch(r"([\w.-]+)==([\w.-]+) --hash=sha256:([0-9a-f]{64})", line)
        if not match:
            raise ValueError("Revisar el bloqueo de Python.")
        name, version, sha = match.groups()
        meta = metadata.metadata(name)
        if version != meta["Version"]:
            raise ValueError("Versión diferente en el entorno para " + name)
        license_name = meta.get("License-Expression") or meta.get("License", "").split("\n")[0]
        if not license_name or len(license_name) > 90:
            license_name = " / ".join(
                x.split(" :: ")[-1]
                for x in meta.get_all("Classifier", [])
                if x.startswith("License ::")
            )
        component("pypi", name.lower(), version, license_name, "SHA-256", sha)

    for directory, item in json.loads((ROOT / "package-lock.json").read_text("utf8"))[
        "packages"
    ].items():
        if not directory:
            continue
        if not item["resolved"].startswith("https://registry.npmjs.org/"):
            raise ValueError("Origen npm desconocido.")
        algo, encoded = item["integrity"].split("-", 1)
        sha = base64.b64decode(encoded, validate=True)
        if algo != "sha512" or len(sha) != 64:
            raise ValueError("Integridad npm inesperada.")
        component(
            "npm",
            directory.split("node_modules/")[-1],
            item["version"],
            item.get("license"),
            "SHA-512",
            sha.hex(),
            "excluded" if item.get("dev") else "required",
        )

    components = sorted(records, key=lambda r: r["purl"])
    if len(set(c["purl"] for c in components)) != len(components):
        raise ValueError("Reconciliar referencias duplicadas.")
    return {"bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1, "components": components}


def markdown(data):
    rows = [
        "# Inventario de la edición de fuentes",
        "",
        "Generado desde los dos archivos de bloqueo con `.venv\\Scripts\\python.exe -B -m scripts.inventario8`. Las huellas son de los artefactos declarados. El comando produce también `.local/etapa8/componentes.cdx.json` con estructura [CycloneDX 1.5](https://cyclonedx.org/docs/1.5/json/). No se ha validado contra el esquema. Alcance `excluded` identifica herramientas de desarrollo fuera del producto en ejecución.",
        "",
        "| Paquete y versión | Uso | Licencia declarada | Huella del paquete |",
        "| --- | --- | --- | --- |",
    ]
    for c in data["components"]:
        lic = c.get("licenses", [{"license": {"name": "Revisión manual"}}])[0]["license"]["name"]
        digest = c["hashes"][0]
        rows.append(
            f"| `{c['purl']}` | {c['scope']} | {lic} | {digest['alg']} `{digest['content']}` |"
        )
    rows += [
        "",
        "## Servicios, datos y fuentes por revisar",
        "",
        "El inventario de dependencias de Python y npm incluye dependencias transitivas fijadas. Los servicios opcionales no se entregan en el ZIP. El alcance excluye sus bibliotecas internas, paquetes del sistema y binarios instalados en WSL. Versiones usadas en el laboratorio histórico y sus referencias de instalación se mantienen en [integración](../etapa4/README.md), [Yamcs](yamcs.md), [identidad](identidad.md) y [tierra](tierra.md). Verificar cada edición y su procedencia antes de instalar o redistribuir.",
        "",
        "| Elemento | Edición observada o referencia | Revisión |",
        "| --- | --- | --- |",
        "| Python / Tk, Node | 3.12 x64 / 8.6 y Node compatible con el bloqueo | Requisitos del anfitrión, instalador fuera del paquete |",
        "| Yamcs, Open MCT | 5.14.2 y 4.3.1 | Adaptadores locales. Revisar módulos y avisos de las distribuciones de terceros |",
        "| Keycloak | 26.8.2 | Distribución y JDK locales separados |",
        "| Zabbix / Wazuh | 7.0.32 / 4.14.11 | Servidor, gestor, agente, interfaz e indexador externos al ZIP |",
        "| WSL y Linux | SOCL-Lab | Confirmar manifiestos de paquetes de la imagen que se restaure |",
        "| IBM Plex Sans / Mono | WOFF2 y licencias OFL | Conservar avisos en el árbol de fuentes |",
        "| Efemérides, atlas y capturas | skyfield-data, world-atlas y documentación | Revisar términos de datos y marcas antes de publicación pública |",
        "",
        "El campo licencia se toma de los metadatos instalados o del bloqueo. Toda declaración ambigua, ausente o múltiple requiere revisión humana. No equivale a autorización de redistribución. El código propio sigue sin licencia de publicación elegida.",
    ]
    return "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actualizar", action="store_true")
    args = parser.parse_args()
    data = inventory()
    target = ROOT / "docs/etapa8/sbom.md"
    if args.actualizar:
        target.write_text(markdown(data), encoding="utf8", newline="\n")
    elif target.read_text("utf8") != markdown(data):
        raise ValueError("Inventario desactualizado.")
    from socl.avanzado.archivo import secure

    dest = secure(ROOT / ".local/etapa8/componentes.cdx.json")
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    public = target.parent / "componentes.cdx.json"
    if args.actualizar:
        public.write_bytes(dest.read_bytes())
    elif public.read_bytes() != dest.read_bytes():
        raise ValueError("SBOM de fuentes diferente.")
    print(len(data["components"]), "componentes", hashlib.sha256(dest.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
