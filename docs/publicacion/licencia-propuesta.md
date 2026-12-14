# Licencias de SOC-L Austral · v0.1.0-alpha

**Copyright © 2026 [@juanpadi](https://github.com/juanpadi) y colaboradores de SOC-L, por sus aportes respectivos.** Desde el 14 de diciembre de 2026 se aplican las condiciones siguientes a las contribuciones originales sobre las que sus titulares pueden disponer. Los [componentes ajenos](../../THIRD_PARTY_NOTICES.md) mantienen sus términos. SOC-L es un proyecto independiente y experimental. Se entrega sin garantía, en los términos y con los límites de las licencias aplicables.

## Mapa de licencias por ruta

Los patrones se leen desde la raíz. `**` comprende los subdirectorios. El alcance depende del contenido original de cada archivo. Las excepciones y los avisos específicos tienen prioridad. Las dos licencias no son alternativas para una misma pieza.

| Material | Identificador SPDX y términos |
| --- | --- |
| Programas, interfaces, módulos, adaptadores Java, configuraciones, escenarios, plantillas, pruebas y automatizaciones propios de `socl/**`, `austral/**`, `integraciones/**`, `scripts/**`, `tests/**` y `.github/**` | `SPDX-License-Identifier: AGPL-3.0-only` · [GNU Affero General Public License, sólo versión 3](../../LICENSE) |
| Lanzadores `*.cmd` de la raíz, archivos de configuración de la raíz, declaraciones originales de dependencias, `docs/etapa8/academia/capturar.py` y `capturar.cjs`, otros scripts y ejemplos de código originales incluidos en manuales | `SPDX-License-Identifier: AGPL-3.0-only` |
| Prosa didáctica original autónoma de `README.md`, `README.es.md`, `DESIGN_SYSTEM.md`, `austral/docs/*.md`, `docs/historial.md`, `docs/etapa*/**/*.md`, `docs/identidad/*.md`, `docs/publicacion/*.md` y subtítulos originales de `docs/etapa8/academia/subtitulos/*.vtt` | `SPDX-License-Identifier: CC-BY-4.0` · [Creative Commons Atribución 4.0 Internacional](CC-BY-4.0.txt) |
| Texto docente original del tutorial separado, cuando se distribuya con esta indicación en sus créditos. Se identifica por `Guion.md`, `SOC-L-Austral.md`, `Capitulos/*.md` y las pistas textuales `*.srt` y `*.vtt` del curso y sus capítulos | `SPDX-License-Identifier: CC-BY-4.0` |

Las lecciones, textos y datos de prueba originales integrados en el software siguen la AGPL. En documentos mixtos, el código conserva AGPL y la prosa educativa identificada lleva CC BY. Las citas, datos de terceros, textos legales, normas citadas e inventarios de licencias ajenas conservan su procedencia. Los documentos de gobierno de la comunidad se distribuyen con el proyecto y no se designan aquí como material docente.

**Excepciones.** Los archivos de `socl/ui/vendor/`, las tipografías `*.woff2` y sus avisos se rigen por ISC, MIT u OFL según los [avisos](../../THIRD_PARTY_NOTICES.md). No se otorgan por este medio derechos sobre marcas propias o ajenas, la voz, la pista de audio, los vídeos, capturas, fotografías, ilustraciones editoriales o materiales de referencia. El código de representación de la interfaz y sus diagramas funcionales originales siguen AGPL. El uso de una marca para identificar un origen comercial se analiza por separado. Consultá [derechos y atribuciones de medios](derechos-medios.md) antes de redistribuir una captura o un curso.

## Usar y citar el material

- Para copiar, modificar o redistribuir el código conservá los avisos, la [licencia íntegra](../../LICENSE) y la exclusión de garantía. Identificá los cambios con fecha. Si entregás una obra modificada cubierta, mantené las condiciones aplicables al conjunto y los avisos legales pertinentes de las interfaces. El titular eligió la versión 3 exclusivamente y no concede una excepción de enlace.
- Para traducir, adaptar o compartir los textos CC BY, incluso comercialmente, mantené el crédito, el enlace al original, las indicaciones de copyright, licencia y garantía que acompañen al material, y el historial de cambios. Indicá las adaptaciones propias. No sugieras respaldo ni impongas restricciones adicionales. Consultá el [resumen en castellano](https://creativecommons.org/licenses/by/4.0/deed.es) y el [texto legal completo](CC-BY-4.0.txt).

Ejemplo de crédito para una adaptación de un texto docente original. Sustituí la descripción del cambio según corresponda.

> SOC-L Austral, v0.1.0-alpha. © 2026 @juanpadi y colaboradores de SOC-L. [Proyecto y textos de origen](https://github.com/juanpadi/SOC-L). [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Adaptación con ejemplos propios. Sin garantía.

## Por qué los adaptadores requieren atención

[Yamcs distingue el servidor de los clientes](https://yamcs.org/about). En la [versión 5.14.2](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/README.md#license), el [proyecto principal](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/pom.xml) declara AGPLv3. [Core](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-core/pom.xml), [XTCE](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-xtce/pom.xml), [Web](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-web/pom.xml) y [Packet Viewer](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/packet-viewer/pom.xml) heredan ese marco. [API](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-api/pom.xml) y [Client](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-client/pom.xml) declaran LGPLv3 de forma expresa.

Los scripts compilan las siguientes clases contra los JAR indicados y las ejecutan en la misma máquina virtual Java que las clases de Yamcs.

- [Ingeniería](../../integraciones/ingenieria/lector.py) e [instancia](../../integraciones/yamcs/instancia/ensayar.py) cargan `Ingenieria` e `Instancia`. Usan `YamcsServer`, extractores XTCE y Yarch. `Instancia` implementa `StreamSubscriber`.
- El [servidor local](../../integraciones/yamcs/servidor/__init__.py) arranca Yamcs con `ServidorLocal`. `ConsultaOIDC` extiende `OpenIDAuthModule`.
- El [control avanzado](../../integraciones/yamcs/avanzado/instancia.py) combina `Centro` y `Canal` con cinco extensiones del servidor. `Identidad`, `Servidor` y `Mandos` especializan autenticación, HTTP y comandos. `Telemetria` y `Solicitud` heredan de los enlaces de datos de Yamcs.
- El [ensayo de Packet Viewer](../../integraciones/yamcs/ensayo.py) carga `EnsayoViewer`, subclase del visor, y usa clases del núcleo. `Preferencias` implementa una interfaz de Java y acompaña al visor y a los dos servidores. Al igual que `Canal`, forma parte de la compilación aunque no importe directamente `org.yamcs`.

**Criterio de compatibilidad.** SOC-L trata cada integración con el núcleo como una obra combinada bajo AGPLv3. La descarga separada de los JAR deja intactas la herencia y las llamadas internas. La LGPL de los clientes no cubre esas extensiones. Por eso se descarta una distribución del conjunto bajo Apache-2.0 exclusivamente. Usar la misma AGPL para el resto del código propio simplifica su mantenimiento y es una elección del proyecto. Una conexión HTTP por sí sola no determina la licencia del proceso remoto.

El [lanzador de identidad](../../integraciones/identidad/Proveedor.java) llama a Quarkus dentro de la JVM de Keycloak. Se analiza por separado de Yamcs. Los [avisos](../../THIRD_PARTY_NOTICES.md) detallan el tratamiento de Apache-2.0, las bibliotecas LGPL, los archivos MPL, las fuentes tipográficas y los recursos entregados al navegador.

## Código fuente correspondiente

La distribución de SOC-L contiene **fuentes**. Los adaptadores, definiciones de interfaz, scripts de compilación, configuración y ejecución propios viajan en el mismo árbol. Para recuperar la versión precisa, conservá la revisión Git completa indicada en el comentario del ZIP y verificá la suma del adjunto. El identificador corto del nombre identifica el corte en [el repositorio de SOC-L](https://github.com/juanpadi/SOC-L). Las versiones de dependencias y sus huellas se detallan en [el inventario](sbom.cdx.json).

El instalador obtiene por separado el servidor y el visor originales de Yamcs. Para **Yamcs 5.14.2** se verificó el [commit de origen `be5f7d133df3bc84fc2df624a0de4b29ad144355`](https://github.com/yamcs/yamcs/tree/be5f7d133df3bc84fc2df624a0de4b29ad144355). El [archivo de fuentes de esa revisión](https://codeload.github.com/yamcs/yamcs/zip/be5f7d133df3bc84fc2df624a0de4b29ad144355) contenía 1.789 archivos Java y superó la comprobación CRC. Se revisaron el POM principal y los de Core, XTCE, Web, Packet Viewer, API y Client. El identificador Git fija la referencia incluso si cambia la compresión del ZIP. Esta verificación no demuestra que un compilado local reproduzca los binarios del proveedor.

### Antes de entregar una instalación o servirla a otras personas

1. **Reunir la fuente correspondiente a lo ejecutado.** Para la combinación exacta de SOC-L y Yamcs conservar la revisión de ambos, cambios locales, archivos de interfaz, bibliotecas exigibles y medios de construcción, instalación y ejecución. Probar que se pueda reconstruir y modificar a partir de esa copia. Excluir secretos y datos de prácticas. La sección 1 de la [AGPL](../../LICENSE) define las exclusiones para bibliotecas del sistema y herramientas de uso general.
2. **Si se entregan binarios**, aplicar la sección 6. Para descargas bajo el apartado 6.d, dar acceso equivalente sin cargo adicional a la fuente correspondiente junto a la descarga, con instrucciones claras. Mantener el acceso durante el período exigible. Incluir la información de instalación si corresponde. Para bibliotecas LGPL contemplar sustitución y reenlace. Revisar también los archivos que la aplicación entrega al navegador y los [avisos asociados](../../THIRD_PARTY_NOTICES.md).
3. **Si se ofrece por red una versión modificada**, cumplir la sección 13 incluso en un aula privada. Ofrecer de forma destacada a todas las personas que interactúen remotamente la descarga gratuita del código correspondiente de esa misma versión. El responsable puede conservar una copia íntegra en el entorno aislado y presentar su enlace visible en cada acceso afectado. Comprobar con una cuenta ordinaria que la descarga se completa, coincide con la revisión y permite reconstruirla. Un enlace genérico a la rama principal o a un inventario resulta insuficiente.
4. **Alcance de este paquete.** Uso individual y local con servicios aislados. No se incluyen binarios de Yamcs ni un servidor de descarga para una instalación compartida. No se verificó una oferta de fuente para terceros en un aula por red. Mantener ese acceso deshabilitado hasta resolver los puntos anteriores. La [AGPL, secciones 4 a 6 y 13](https://opensource.org/license/agpl-3.0) distingue distribución de copias e interacción remota. Una ejecución privada individual por sí sola no requiere abrir un repositorio al público.

## English summary

Original software, including the Yamcs adapters, is licensed under [AGPL-3.0-only](../../LICENSE). Identified standalone educational prose is available under [CC BY 4.0](CC-BY-4.0.txt). Code samples remain under the software license. Retain attribution, mark changes, and respect [third-party terms](../../THIRD_PARTY_NOTICES.md). The software is supplied without warranty as provided in the license. For remote access to a modified version, prominently offer all remote users the corresponding source of that version at no charge. See the [contribution terms](../../CONTRIBUTING.md).
