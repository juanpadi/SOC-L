# Cambios · Changelog

## 0.1.0-alpha · Candidata privada de fuentes · 14 de diciembre de 2026

Primera propuesta de distribución independiente de SOC-L. El número refleja el estado experimental de la instalación en otros equipos. No se ha creado una publicación remota.

- Incluye Academia con veinte módulos, Meridiano, libros de práctica y los perfiles Essential, Operations y Cyber Range.
- Incorpora `Preparar.cmd` para obtener CPython 3.12.16 y, para Essential, Node.js 26.15.0. Verifica cada descarga por SHA-256 y prioriza las herramientas portátiles. Conserva los entornos anteriores incompatibles y pide preparar otra carpeta.
- Añade comprobación de requisitos e instalación guiada de Essential, documentación bilingüe de entrada, inventario de componentes y controles del ZIP.
- Separa el tutorial audiovisual, las identidades y el estado de ejecución del código distribuible.
- Automatiza la secuencia de preparación de Operations y Cyber Range con [confirmación del custodio](docs/publicacion/aprovisionamiento.md). `scripts\Aprovisionar.cmd --plan` permite revisarla sin tocar WSL. Las cuentas, el segundo factor y las comprobaciones del aula requieren intervención.
- Verifica nombres, firmas de archivos, contenido, directorios, fin del ZIP y revisión Git. El [inventario](docs/publicacion/sbom.cdx.json) identifica 108 componentes, incluido Packet Viewer. La CI de Windows reconstruye la distribución y prueba la instalación desde el ZIP extraído.
- Sólo se propone distribuir el ZIP versionado generado por `Distribuir.cmd` junto a su `SHA256SUMS`. Nunca comprimas una copia instalada. Las condiciones del código y los materiales esperan [aprobación](docs/publicacion/licencia-propuesta.md).
- Mantiene la simulación y la interfaz de la [línea base técnica](docs/historial.md). Consultá [límites y pruebas pendientes](docs/publicacion/limitaciones.md).

**English.** Private source candidate. Adds SHA-256 verification for portable Python and Node.js downloads, prerequisite checks, a five-step setup, bilingual entry points and packaging checks. The advanced profiles require a prepared lab. Approval of licensing, publication and clean Windows acceptance remains pending.
