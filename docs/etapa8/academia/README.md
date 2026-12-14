# SOCL Academy · Guía pública de aprendizaje

**Para empezar**, abrí `SOCL.cmd` en la carpeta `scripts` del paquete de laboratorio. Si el equipo ya está preparado elegí **Essential**, **Primera observación** y **Guiada**. Pulsá **Iniciar práctica** y esperá la confirmación antes de **Abrir Hub**. En **Academia** empezá por _Instalar y abrir la práctica correcta_. El ingreso local se realiza desde el lanzador. Para una nueva instalación, revisá con el responsable los requisitos del [manual del laboratorio](../README.md).

Cada módulo presenta un objetivo comprobable, requisitos, una explicación, un glosario, una captura ampliable, práctica, errores frecuentes y una pregunta con devolución. También incluye referencias técnicas de consulta externa opcional. Las respuestas de práctica son públicas y se pueden repetir. La evaluación del turno se realiza por separado.

![En la pantalla de Práctica, la guía del primer pase aparece debajo del objetivo y del reloj detenido.](capturas/hub.png)

## Elegí un recorrido

Los tiempos son estimaciones de estudio. No incluyen preparación de herramientas, espera de estaciones o intervención de otras personas. Si no tenés la función o el perfil requerido, trabajá con la figura, escribí qué falta comprobar y pedí la sesión correspondiente. La interpretación de una captura no acredita operación real de esa herramienta.

| Trayectoria             | Módulos en el Hub                                                                                                                 | Tiempo orientativo | Producto de aprendizaje                                        |
| ----------------------- | --------------------------------------------------------------------------------------------------------------------------------- | -----------------: | -------------------------------------------------------------- |
| Fundamentos             | F01 instalación y acceso · F02 cliente, red y autenticación · F03 geometría orbital · F04 subsistemas                             |             35 min | Ventana calculada en segundos y balance de potencia con unidad |
| Operaciones de misión   | M01 telemetría · M02 Yamcs y Open MCT · M03 autoridad de mando · M04 plan de contacto · M05 producto · M06 contingencias y relevo |             70 min | Órdenes trazables, producto contrastado y parte de guardia     |
| Ingeniería terrestre    | T01 arquitectura · T02 Linux · T03 Zabbix · T04 recuperación del servicio · T05 continuidad                                       |             60 min | Diagnóstico, límite de alcance y verificación de retorno       |
| Ciberseguridad espacial | C01 riesgo · C02 directorio y permisos · C03 sesiones · C04 Wazuh · C05 integridad y ejercicio de equipo                          |             80 min | Cronología, informe de impacto y riesgo residual asignado      |

**Primera práctica sin experiencia técnica.** Hacé F01 a F04 y M01. Para el plan M04 y la entrega M05 empezá con un libro nuevo en T+0. Los pasos exploratorios de M01 o M03 pueden haber dejado atrás la hora de la primera reserva. Las horas propuestas sólo corresponden a la práctica nominal nueva. Pasá luego por M06 y recorré M02 con un perfil que tenga Yamcs.

**Equipo con puestos separados.** En Operations, orientá la consulta de ingeniería con M02 y T01 a T04. En Cyber Range agregá C01 a C05 según las funciones asignadas. T05 incluye una lista de comprobación para el responsable de continuidad. Una administración de cuenta o servicio sólo se ejecuta en el recurso descartable autorizado. Conservá la práctica y la operación permanente separadas.

### Qué aprender antes de cada práctica

| Práctica                                   | Preparación y referencia                                           | Criterio observable del participante                                                                                            |
| ------------------------------------------ | ------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------- |
| Primera observación                        | F03, F04, M01, M04, M05 y [recursos del simulador](../modelo.md)   | Explica por qué el plan cabe en luz, batería, memoria y contacto. Distingue inicio de actividad de entrega.                     |
| Guardia de misión                          | F03, M01, M02, M06                                                 | Compara estación, cobertura, secuencia y hora. Explicita incertidumbre y próxima revisión.                                      |
| Segunda oportunidad                        | M03 a M06                                                          | Conserva el producto y las órdenes anteriores al decidir sobre una nueva reserva.                                               |
| Protección térmica                         | F04, M01, M03, M06                                                 | Separa temperatura, demanda, solicitud y salida. Contrasta el efecto de una decisión con mediciones posteriores.                |
| Investigación de información y continuidad | M02, T01 a T05, C01, C04, C05 y [segmento terrestre](../tierra.md) | Distingue datos derivados de las pruebas independientes del transporte. Verifica la recuperación o declara qué sigue pendiente. |
| Identidades                                | F02, C02 a C05 y [permisos efectivos](../identidad.md)             | Distingue pertenencia, autorización y sesión vigente. Verifica cada servicio sin exponer credenciales.                          |

## Cuaderno de trabajo

Para cada decisión dejá un registro breve que otra persona pueda comprobar. En un ejercicio con escritura habilitada, usá **Expediente**. Si sólo disponés de lectura, practicá con el siguiente formato sobre datos de demostración.

| Campo          | Qué anotar                                                            |
| -------------- | --------------------------------------------------------------------- |
| Estado inicial | Práctica, función, hora de misión UTC, hora civil y estación          |
| Evidencia      | Fuente, secuencia, valor, unidad, calidad y antigüedad                |
| Hipótesis      | Dos explicaciones compatibles y el hecho que ayudaría a distinguirlas |
| Decisión       | Impacto, margen temporal, acción permitida, alternativa y responsable |
| Recuperación   | Qué cambió, nueva evidencia y condición para interrumpir o revertir   |
| Pendiente      | Qué falta, a quién corresponde y cuándo se revisa                     |

**Autoevaluación.** Contestá la pregunta de cada módulo y justificá la elección con una frase propia. Pedí a otra persona que identifique en tu registro la observación, la decisión y la comprobación posterior. Si una de esas tres partes falta, completala antes de cerrar. En una práctica individual, **Evaluación → Entregar y cerrar** cierra el libro. En modalidad supervisada coordiná el cierre con quien dirige el ejercicio. No se publican consignas reservadas, referencias privadas ni soluciones docentes en esta guía.

## Figuras y materiales de producción

Las capturas corresponden a interfaces ejecutadas en el laboratorio. Su finalidad es orientar la lectura. El perfil, los permisos y la versión de cada servicio pueden cambiar lo que se ve durante la práctica.

| Procedencia                                                           | Figuras                                                                                                                                                                                                                       | Uso                                                                                                                                           |
| --------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| Essential, inicio de práctica nominal                                 | [Hub](capturas/hub.png)                                                                                                                                                                                                       | Elementos de navegación, objetivo y guía                                                                                                      |
| Essential, práctica nominal de demostración con producto DEMO en T+75 | [Misión](capturas/mision.png), [Nave](capturas/nave.png), [Open MCT](capturas/mct.png), [Planificación](capturas/plan.png), [Mando](capturas/mando.png), [Relevo](capturas/relevo.png), [Expediente](capturas/expediente.png) | Contrastar datos de una entrega ya realizada. La figura de Planificación muestra el estado posterior, no los valores a ingresar al iniciar.   |
| Archivo histórico del laboratorio                                     | [Acceso](capturas/archivo-acceso.png), [órbita](capturas/archivo-orbita.png), [Yamcs](capturas/archivo-yamcs.png), [Zabbix](capturas/archivo-zabbix.png), [Wazuh](capturas/archivo-wazuh.png)                                 | Lectura de pantallas históricas de consulta. No uses los equipos, archivos, nombres de canales ni accesos anteriores para intervenir el aula. |

Las figuras de archivo provienen, sin alterar, de [identidad](../../identidad/acceso.png), [escuela clásica](../../capturas/orbita.png) y las evidencias de [Yamcs](../../etapa4/yamcs-parametros.png), [Zabbix](../../etapa4/zabbix-infraestructura.png) y [Wazuh](../../etapa4/wazuh-alertas.png). En la práctica profesional, usá los enlaces que el Hub habilite para el ejercicio actual. Las imágenes de referencia para la administración de Linux y de identidades muestran el monitor o la entrada federada. Se deja fuera de las imágenes públicas el contenido de las sesiones de administración.

Los [diez tutoriales](tutoriales.md) incluyen secuencias de captura, guiones, transcripciones y [pistas WebVTT](subtitulos/). Son insumos para una filmación posterior a la estabilización de las interfaces.

### Reproducir la comprobación local

Desde la raíz del laboratorio instalado en G, con Node, dependencias del proyecto y Chromium de pruebas ya disponibles:

```powershell
$env:TEMP = $env:TMP = "$PWD\.local\tmp"
$env:OPENBLAS_NUM_THREADS = "1"
$env:PLAYWRIGHT_BROWSERS_PATH = "$PWD\.local\browsers"
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_academia8.py -v
.\.venv\Scripts\python.exe -B -m docs.etapa8.academia.capturar
```

La primera orden comprueba las cuatro trayectorias, la secuencia de requisitos, los campos, las imágenes y la correspondencia literal de ochenta subtítulos con sus transcripciones. La segunda prepara una instancia Essential con un libro temporal propio. Usa el mismo control y dos procesos de simulación que el perfil local. Reserva una secuencia nominal, verifica la entrega, abre el Hub en un navegador aislado y recorre las veinte lecciones. Por cada una comprueba el título, la carga de la figura y dos respuestas, una incorrecta y otra correcta. También verifica que la página quepa en una ventana de 390 píxeles de ancho.

El servidor de validación utiliza un puerto efímero de loopback independiente. La prueba bloquea las solicitudes externas del navegador, cierra sus procesos y descarta la sesión al salir. Las capturas candidatas se conservan en una carpeta nueva de `.local/etapa8` para revisión. No se incorporan automáticamente al material público. El Hub de inicio y las capturas históricas tienen una procedencia separada.

**Límite de validación.** La navegación automatizada y la revisión de cobertura no demuestran que una persona sin experiencia pueda completar el recorrido. Falta una evaluación con participantes nuevos. Conviene observar sin asistir el primer ingreso, la interpretación de una trama y el relevo. Medí tiempo, errores, solicitudes de ayuda y la capacidad de explicar el siguiente paso. Repetí tras corregir las dificultades detectadas.

## Referencias y versiones

El [catálogo preparado para traducción](../../../socl/campus/web/academia.js) contiene veinte lecciones en español y una colección inglesa todavía vacía. Las referencias de cada lección incluyen enlaces oficiales. Consulta documental del 13 de diciembre de 2026.

- Para dinámica, subsistemas y mando se consultaron [ESA, tipos de órbitas](https://www.esa.int/Enabling_Support/Space_Transportation/Types_of_orbits), [CONAE, SAOCOM](https://www.argentina.gob.ar/ciencia/conae/misiones-espaciales/saocom), [NASA, sistemas de tierra](https://www.nasa.gov/smallsat-institute/sst-soa/ground-data-systems-and-mission-operations/), [CCSDS 133.0-B-2](https://ccsds.org/Pubs/133x0b2e2.pdf) y [ECSS-E-ST-70-11C Rev.1](https://ecss.nl/standard/ecss-e-st-70-11c-rev-1-space-segment-operability-15-october-2025/). [OPS-SAT Space Lab](https://www.opssat.esa.int/training) aporta un ejemplo de formación por simulación.
- La lectura de pantallas toma como referencia [Yamcs 5.14.2](https://docs.yamcs.org/yamcs-server-manual/web-interface/telemetry/), [Open MCT 4.3.1](https://github.com/nasa/openmct/releases/tag/v4.3.1), [Zabbix 7.0](https://www.zabbix.com/documentation/7.0/en/manual/config/items), [Wazuh 4.14](https://documentation.wazuh.com/current/getting-started/architecture.html) y [Keycloak 26.8](https://www.keycloak.org/docs/latest/server_admin/). Algunos sitios de referencia mantienen un manual actualizado en lugar de conservar el corte instalado.
- Para la distinción entre directorio y aplicación se usaron [Microsoft AD DS](https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/get-started/virtual-dc/active-directory-domain-services-overview) y [Samba](https://www.samba.org/samba/docs/current/man-html/samba-tool.8.html). El módulo exige verificar el alcance efectivo y admite estudio conceptual cuando no haya directorio asignado.
- [NIST IR 8401 de 2022](https://csrc.nist.gov/pubs/ir/8401/final) orienta el contexto terrestre. [CSF 2.0](https://www.nist.gov/cyberframework) y [SP 800-61 Rev. 3 de 2025](https://csrc.nist.gov/pubs/sp/800/61/r3/final) organizan decisiones de prevención, detección, respuesta y recuperación. [SPARTA](https://sparta.aerospace.org/tactic/SPARTA) y [MITRE ATT&CK Enterprise](https://attack.mitre.org/matrices/enterprise/) se usan como vocabulario de análisis defensivo. Las fichas públicas de [ISO/IEC 27001:2022](https://www.iso.org/standard/27001) e [ISO/IEC 27002:2022](https://www.iso.org/standard/75652.html) sitúan gestión y controles.

El programa es formación de laboratorio. No otorga acreditaciones, equivalencia con programas de agencias ni habilitación para infraestructura espacial real.
