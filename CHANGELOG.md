# Cambios · Changelog

## 0.1.0-alpha · 14 de diciembre de 2026

Primera propuesta de distribución independiente de SOC-L Austral. El objetivo es aprender operaciones espaciales, ingeniería del segmento terrestre y ciberseguridad defensiva en una simulación aislada.

- Incluye Academia con veinte módulos, Meridiano, NASA Open MCT y los perfiles Essential, Operations y Cyber Range. Conserva la [línea base de misión](docs/historial.md).
- `Asistente.cmd` guía la selección del perfil, prepara herramientas locales verificadas y coordina la instalación. En los perfiles avanzados ofrece preparar WSL con autorización, crear el aula, recuperar el progreso, registrar usuarios y verificar MFA. Samba AD es opcional.
- Mantiene `Preparar.cmd`, `Comprobar.cmd`, `Instalar.cmd` y `SOC-L.cmd`. Las descargas portátiles se fijan en CPython 3.12.16 y Node.js 26.15.0. El entorno, las dependencias, los datos y las credenciales se crean fuera del paquete.
- Adopta [AGPL-3.0-only](LICENSE) para código propio y [CC BY 4.0 para los textos identificados](docs/publicacion/licencia-propuesta.md). El [tutorial](docs/publicacion/tutorial.md) es una entrega independiente.
- [Instalación](docs/publicacion/instalacion.md) · [Limitaciones](docs/publicacion/limitaciones.md) · [Componentes](docs/publicacion/sbom.cdx.json) · [Seguridad](SECURITY.md).

**Condición de salida.** El ZIP de `Distribuir.cmd` y su `SHA256SUMS` requieren una demostración del recorrido completo de Cyber Range en un Windows nuevo. Ni la prueba de Essential ni la simulación de servicios sustituyen el [protocolo](docs/publicacion/aceptacion.md).

**English.** Independent educational alpha. Start with Academy or Essential. The Windows setup assistant also coordinates isolated professional services, identity enrollment and recovery. A complete Cyber Range installation and exercise on a clean Windows system is a release requirement.
