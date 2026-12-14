# Cambios · Changelog

## 0.1.0-alpha · 14 de diciembre de 2026

Primera distribución independiente de SOC-L Austral. El objetivo es aprender operaciones espaciales, ingeniería del segmento terrestre y ciberseguridad defensiva en una simulación aislada.

- Incluye Academia con veinte módulos, Meridiano, NASA Open MCT y los perfiles Essential, Operations y Cyber Range. Conserva la [línea base de misión](docs/historial.md).
- `Asistente.cmd` guía la selección del perfil, prepara herramientas locales verificadas y coordina la instalación. En los perfiles avanzados ofrece preparar WSL con autorización, crear el aula, recuperar el progreso, registrar usuarios y verificar MFA. Samba AD es opcional.
- Mantiene `Preparar.cmd`, `Comprobar.cmd`, `Instalar.cmd` y `SOC-L.cmd`. Las descargas portátiles se fijan en CPython 3.12.16 y Node.js 26.15.0. El entorno, las dependencias, los datos y las credenciales se crean fuera del paquete.
- Adopta [AGPL-3.0-only](LICENSE) para código propio y [CC BY 4.0 para los textos identificados](docs/publicacion/licencia-propuesta.md). El [tutorial](docs/publicacion/tutorial.md) es una entrega independiente.
- [Instalación](docs/publicacion/instalacion.md) · [Limitaciones](docs/publicacion/limitaciones.md) · [Componentes](docs/publicacion/sbom.cdx.json) · [Seguridad](SECURITY.md).

## Correcciones incluidas

- El reloj de Meridiano se puede controlar desde los diez roles en Guiada e Individual. Las restricciones de mando y los modos supervisados se conservan.
- La descarga del agente de Wazuh usa el cliente HTTPS de Windows y verifica SHA-512 en la carpeta privada de la instalación. La preparación del indexador reintenta la primera plantilla ante un HTTP 503 transitorio.

**Alcance probado.** La prueba del aula en una VM requirió intervención manual antes de estas correcciones. Queda pendiente repetir el [recorrido autónomo de Cyber Range](docs/publicacion/aceptacion.md) en un Windows limpio. Los recorridos recomendados son Academia y Essential.

**English.** Independent educational alpha. Start with Academy or Essential. The Windows setup assistant also coordinates isolated professional services, identity enrollment and recovery. A complete Cyber Range installation and exercise on a clean Windows system is a release requirement.
