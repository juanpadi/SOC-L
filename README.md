![SOC-L Austral · Space Operations & Cybersecurity Lab. ÑANDÚ-1 en órbita sobre Sudamérica](docs/publicacion/austral.svg)

[**Descargar SOC-L para Windows x64**](https://github.com/juanpadi/SOC-L/releases/download/v0.1.0-alpha/SOC-L-fuentes-v0.1.0-alpha.zip) · [SHA-256](https://github.com/juanpadi/SOC-L/releases/download/v0.1.0-alpha/SHA256SUMS) · [Notas de v0.1.0-alpha](https://github.com/juanpadi/SOC-L/releases/tag/v0.1.0-alpha) · [Tutorial](docs/publicacion/tutorial.md) · [English](docs/publicacion/english.md)

# Una misión satelital en tu computadora

ÑANDÚ-1 está por pasar sobre Córdoba. Tenés una ventana de contacto para tomar una imagen y descargarla. **¿Cómo demostrarías que llegó intacta?**

En **SOC-L Austral** podés planificar la pasada, leer la telemetría y seguir cada orden hasta comprobar su efecto. El mismo laboratorio permite aprender a distinguir una pérdida de contacto prevista de una falla del segmento terrestre.

Es un proyecto abierto, gratuito e independiente para estudiantes, docentes y profesionales. La nave, las estaciones y el enlace son simulados. Las herramientas de ingeniería y seguridad se ejecutan localmente. Sin radiofrecuencia, conexión a satélites reales, certificación ni afiliación institucional.

![Meridiano durante una práctica. A la izquierda se ve la órbita, al centro los subsistemas y a la derecha el tiempo de contacto](docs/etapa9/capturas/meridiano.png)

## Instalación rápida

Necesitás **Windows x64**, un navegador moderno y conexión para preparar las herramientas. El entorno de referencia es Windows 11 Pro. Para empezar con Academia o Essential alcanza con una carpeta local con permisos de escritura.

1. **[Descargá el ZIP de fuentes · 21 MB aprox.](https://github.com/juanpadi/SOC-L/releases/download/v0.1.0-alpha/SOC-L-fuentes-v0.1.0-alpha.zip)** y comprobá su [huella SHA-256](README.es.md#verificar-la-descarga). Elegí el archivo que empieza con `SOC-L-fuentes-`. Los ZIP automáticos de GitHub tienen otra huella.
2. Usá **Extraer todo** en una carpeta nueva y corta. Entrá en la carpeta extraída y hacé doble clic en **`Asistente.cmd`**.
3. Elegí **Essential → Continuar → Abrir SOC-L** para tu primera misión, o **Academia** si preferís estudiar. El asistente prepara las herramientas locales. No necesitás Git.
4. Cuando vuelvas, abrí **`SOC-L.cmd`** desde la misma carpeta. Ahí se conservan el entorno y tus prácticas.

[Guía paso a paso](README.es.md) · [Requisitos y desinstalación](docs/publicacion/instalacion.md) · [Solución de problemas](docs/publicacion/faq.md)

## Primera observación

Abrí **Entrenamiento → Essential → Primera observación → Guiada**. Elegí **Iniciar práctica → Abrir Hub → Abrir Meridiano**.

El reloj arranca en **Pausa** para darte tiempo a planificar. En **Planificación**, reservá las dos órdenes y liberá cada una. Volvé a **Misión** y usá **+40 s** dos veces. Primero vas a ver la imagen almacenada a bordo. Después, comprobá el archivo recibido en tierra y registrá la evidencia en el expediente. [Seguir el ejercicio con los valores de cada paso](README.es.md#de-la-órbita-al-archivo).

En **Guiada** e **Individual** todos los roles pueden avanzar, pausar o acelerar el tiempo desde la barra superior de Meridiano. Los permisos para enviar órdenes dependen del puesto. En modalidades supervisadas el reloj lo controla el instructor.

| Hub de la práctica | Telemetría en NASA Open MCT |
| --- | --- |
| [![Consigna y mapa del primer pase](docs/etapa9/capturas/hub.png)](docs/etapa9/capturas/hub.png) | [![Series térmicas de la batería y de la cámara](docs/etapa9/capturas/mct.png)](docs/etapa9/capturas/mct.png) |

## Elegí tu recorrido

| Perfil | Qué vas a practicar | Entorno |
| --- | --- | --- |
| **Academia** | Estudiar 20 módulos con autoevaluaciones y progreso local | Python y navegador |
| **Essential** | Operar ÑANDÚ-1 en Meridiano y analizar telemetría en Open MCT | El asistente también prepara Node.js y npm |
| **Operations** | Contrastar paquetes en Yamcs y revisar servicios en Zabbix | Aula con virtualización, WSL 2, Java y Keycloak |
| **Cyber Range** | Investigar anomalías con Wazuh, recuperar un componente y reunir evidencia | Aula de Operations y estación de seguridad. Samba AD es opcional |

> [!IMPORTANT]
> **Operations y Cyber Range son experimentales.** Usá únicamente un equipo aislado y autorizado. En la VM de prueba se llegó a Meridiano con asistencia manual para Wazuh. Esta versión corrige la descarga del agente y la espera del indexador. La instalación autónoma y el recorrido completo de recuperación siguen pendientes de validación. Leé los [requisitos del aula](docs/publicacion/aprovisionamiento.md) y las [limitaciones](docs/publicacion/limitaciones.md) antes de comenzar.

## Aprendé con SOC-L Academy

[**Descargar el curso · 1,12 GB**](https://github.com/juanpadi/SOC-L/releases/download/v0.1.0-alpha/SOC-L-Academy-c080c74475b2.zip) · [Ver el programa de los nueve capítulos](docs/publicacion/tutorial.md)

El curso es opcional. Extraé su ZIP y abrí `SOC-L-Tutorial/Indice.html`. Incluye el video completo de 56 min 06 s, capítulos individuales, subtítulos en español e inglés y transcripciones. Es una edición sin audio. El capítulo 7 revela una solución.

![Una lección de Academia con el temario, los objetivos y el progreso de estudio](docs/etapa9/capturas/academia.png)

## Cómo funciona

El simulador genera telemetría de ÑANDÚ-1. El enlace modela el contacto con las estaciones. Control conserva el libro de misión y verifica las órdenes. Las herramientas de ingeniería permiten contrastar las muestras con ese registro.

[Arquitectura y flujo de datos](docs/publicacion/arquitectura.md) · [Modelo de amenazas](docs/publicacion/amenazas.md) · [Inventario de componentes](docs/publicacion/sbom.cdx.json) · [Pruebas y desarrollo](docs/publicacion/desarrollo.md) · [Archivo técnico](docs/historial.md)

## Participá

¿Una instrucción te dejó sin saber cómo seguir? [Informá el problema o proponé una mejora](https://github.com/juanpadi/SOC-L/issues/new/choose). Incluí el perfil y el paso que estabas haciendo. Para vulnerabilidades, usá el [canal privado](SECURITY.md). Evitá compartir credenciales o registros de sesiones.

[Cómo contribuir](CONTRIBUTING.md) · [Código de conducta](CODE_OF_CONDUCT.md) · [Cambios](CHANGELOG.md)

Código propio bajo [AGPL-3.0-only](LICENSE). Textos educativos originales identificados bajo [CC BY 4.0](docs/publicacion/licencia-propuesta.md). Consultá los [avisos de terceros](THIRD_PARTY_NOTICES.md) y [créditos del material audiovisual](docs/publicacion/derechos-medios.md).
