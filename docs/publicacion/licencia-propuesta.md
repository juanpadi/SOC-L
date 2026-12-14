# Decisión de licencia para aprobación del titular

**SOC-L 0.1.0-alpha · 14 de diciembre de 2026 · pendiente de aprobación.** La recomendación es adoptar **GNU Affero General Public License, versión 3 exclusivamente** ([AGPL-3.0-only](https://spdx.org/licenses/AGPL-3.0-only.html)) para el código propio, incluidos todos los adaptadores Java. El objetivo es que quien reciba el programa o interactúe por red con una versión modificada pueda obtener el código correspondiente en las condiciones de la licencia.

La propuesta no concede permisos ni autoriza una publicación. Los [derechos de terceros](../../THIRD_PARTY_NOTICES.md) se mantienen, incluso antes de que el titular decida. Esta evaluación técnica se refiere al árbol de fuentes de la candidata. La aprobación del titular requiere confirmar los derechos sobre cada aporte.

## Alcance propuesto

- **AGPL-3.0-only** para los programas, interfaces, complementos, pruebas, automatizaciones y configuraciones originales de `socl/`, `austral/`, `integraciones/`, `scripts/`, `tests/`, `.github/` y los lanzadores de la raíz. Incluye las plantillas, textos integrados en el programa y definiciones propias necesarias para compilarlo, ejecutarlo o modificarlo. Aplicar el mismo criterio a los ejemplos de código originales de los manuales. No se propone una excepción de enlace.
- **[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es)** para los textos originales autónomos de documentación y material docente que el titular identifique expresamente. Permite traducir, adaptar y redistribuir, también con fines comerciales, con crédito, enlace a la licencia e indicación de cambios. Preparar la lista de archivos y la atribución antes de aplicarla. Los archivos mixtos requieren identificar las partes por separado.
- **Fuera de ambas licencias propuestas** quedan las obras ajenas, tipografías, cartografía, efemérides, capturas, ilustraciones, grabaciones, voces, vídeos y elementos de marca. Conservar las condiciones ya existentes de cada recurso. Para cada pieza propia excluida se requiere una decisión específica. Si un recurso indispensable carece de permisos suficientes para distribuir y modificar el programa, sustituirlo antes de entregar la versión.

## Por qué los adaptadores requieren atención

[Yamcs distingue el servidor de los clientes](https://yamcs.org/about). En la [versión 5.14.2](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/README.md#license), el [proyecto principal](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/pom.xml) declara AGPLv3. [Core](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-core/pom.xml), [XTCE](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-xtce/pom.xml), [Web](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-web/pom.xml) y [Packet Viewer](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/packet-viewer/pom.xml) heredan ese marco. [API](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-api/pom.xml) y [Client](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-client/pom.xml) declaran LGPLv3 de forma expresa.

Los scripts compilan las siguientes clases contra los JAR indicados y las ejecutan en la misma máquina virtual Java que las clases de Yamcs.

- [Ingeniería](../../integraciones/ingenieria/lector.py) e [instancia](../../integraciones/yamcs/instancia/ensayar.py) cargan `Ingenieria` e `Instancia`. Usan `YamcsServer`, extractores XTCE y Yarch. `Instancia` implementa `StreamSubscriber`.
- El [servidor local](../../integraciones/yamcs/servidor/__init__.py) arranca Yamcs con `ServidorLocal`. `ConsultaOIDC` extiende `OpenIDAuthModule`.
- El [control avanzado](../../integraciones/yamcs/avanzado/instancia.py) combina `Centro` y `Canal` con cinco extensiones del servidor. `Identidad`, `Servidor` y `Mandos` especializan autenticación, HTTP y comandos. `Telemetria` y `Solicitud` heredan de los enlaces de datos de Yamcs.
- El [ensayo de Packet Viewer](../../integraciones/yamcs/ensayo.py) carga `EnsayoViewer`, subclase del visor, y usa clases del núcleo. `Preferencias` implementa una interfaz de Java y acompaña al visor y a los dos servidores. Al igual que `Canal`, forma parte de la compilación aunque no importe directamente `org.yamcs`.

**Criterio de compatibilidad.** Tratar cada integración con el núcleo como una obra combinada bajo AGPLv3. La descarga separada de los JAR deja intactas la herencia y las llamadas internas. La LGPL de los clientes no cubre esas extensiones. Por eso se descarta una distribución del conjunto bajo Apache-2.0 exclusivamente. Usar la misma AGPL para el resto del código propio simplifica su mantenimiento y es una elección del proyecto. Una conexión HTTP por sí sola no determina la licencia del proceso remoto.

El [lanzador de identidad](../../integraciones/identidad/Proveedor.java) llama a Quarkus dentro de la JVM de Keycloak. Se analiza por separado de Yamcs. Los [avisos](../../THIRD_PARTY_NOTICES.md) detallan el tratamiento de Apache-2.0, las bibliotecas LGPL, los archivos MPL, las fuentes tipográficas y los recursos entregados al navegador.

## Condiciones antes de cada entrega

Se aplican las secciones 1, 4 a 6 y 13 de la [GNU AGPLv3](https://opensource.org/license/agpl-3.0). Las condiciones de Yamcs deben atenderse aunque SOC-L continúe privado.

1. **Repositorio o ZIP de fuentes.** Tras la aprobación, registrar titulares, alcance y fecha. Incorporar el texto íntegro de la licencia, identificadores por archivo y términos de contribución. Verificar que [el empaquetador](../../scripts/distribuir.py) incluya `LICENSE`, avisos, cambios fechados y originales editables. Conservar los avisos legales de las interfaces cuando corresponda. Las copias de bibliotecas y tipografías deben conservar sus textos propios.
2. **Distribución compilada o instalación preparada.** Queda fuera de esta entrega. Antes de distribuirla, inventariar también JAR, bibliotecas nativas y dependencias internas. Proporcionar el código correspondiente mediante una vía admitida por la sección 6. Para descarga, ofrecer acceso equivalente sin cargo adicional junto al binario. Incluir la información de instalación cuando se exija. Comprobar que se puedan sustituir y volver a enlazar las bibliotecas LGPL.
3. **Interacción remota.** Si se ofrece una versión modificada a través de una red, incluso en un aula o intranet, ofrecer de forma destacada a todas las personas que interactúen con ella la descarga gratuita del código correspondiente de esa versión. Antes de habilitar ese acceso, probar el enlace desde una cuenta ordinaria. La candidata no acredita esa oferta. La ejecución individual local sin interacción remota ni entrega de copias no exige por sí sola publicar un repositorio.
4. **Verificación del código correspondiente.** Para el conjunto integrado, reunir las versiones exactas de Yamcs y SOC-L, modificaciones, interfaces, bibliotecas exigibles, scripts y configuración reproducible sin secretos. Documentar las exclusiones de bibliotecas del sistema y herramientas generales que admita la sección 1. Probar la reconstrucción desde ese material. Un inventario de huellas o un enlace a la rama principal no permiten por sí solos reconstruirlo.

## Aprobación solicitada

Se solicita aprobar **AGPL-3.0-only para el código propio y CC BY 4.0 para los textos autónomos identificados**, con las exclusiones anteriores. Registrar la decisión, el titular, la fecha y la revisión a la que se aplica. La apertura del repositorio, el uso compartido por red y la difusión de medios requieren comprobar las condiciones correspondientes. Hasta completar esas comprobaciones, mantener la candidata en revisión privada.
