# Seguridad · Security policy

## Alcance

La candidata 0.1.0-alpha se evalúa en un laboratorio aislado con datos sintéticos. No hay una política de soporte de producción ni parches garantizados para ediciones históricas. No conectes el laboratorio a directorios corporativos, estaciones reales o servicios expuestos a Internet.

## Canal privado

Ante una posible exposición suspendé la difusión del material. En esta entrega local avisá directamente al responsable que te proporcionó la copia por un canal privado previamente conocido. Evitá enviar secretos o archivos originales. Si una credencial pudo quedar expuesta, su custodio debe revocarla y revisar las sesiones.

Antes de abrir el repositorio, el titular debe habilitar y comprobar un canal confidencial. Cuando esté disponible usá **Security → Report a vulnerability** según la [guía de GitHub](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/report-privately). Si falta ese botón, solicitá únicamente un medio de contacto privado. No publiques detalles en Issues, foros o solicitudes de cambio.

## Qué informar

Indicá la versión, componente, condición necesaria, efecto observado, alcance y un ejemplo mínimo con información ficticia. Omití enlaces de entrada, cuentas, cookies, archivos de sesión, códigos de segundo factor, respaldos y datos personales. No pruebes el hallazgo contra otra instalación. El responsable debe confirmar recepción en privado, limitar acceso al informe, valorar impacto, reproducir en una copia aislada, corregir y volver a verificar antes de coordinar la comunicación.

[Modelo de amenazas](docs/publicacion/amenazas.md) · [Revisión de publicación](docs/publicacion/seguridad.md) · [Inventario](docs/publicacion/sbom.cdx.json)

**English.** Report suspected vulnerabilities privately to the authorized distributor. Use GitHub private vulnerability reporting once enabled. If it is unavailable, ask only for a private contact. Include component, version, impact and a minimal synthetic example. Never post secrets, session files, personal data or exploit details publicly. This alpha is for isolated education only.
