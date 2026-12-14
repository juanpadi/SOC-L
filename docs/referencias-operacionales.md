# Cómo se traslada una operación de misión al laboratorio

**Criterios de diseño y de validación · Consulta del 12 de diciembre de 2026**

La pregunta clave ante una anomalía es qué sabe el operador, cuándo lo supo y qué evidencia tiene para darla por resuelta. En una simulación el programa conoce el estado de la nave en todo momento. Un centro de control en tierra sólo conoce la telemetría que recibió, sus predicciones y el registro de acciones. Esa diferencia determina cómo interpretar los indicadores, el historial y las alarmas.

Este documento fundamenta el diseño y propone pruebas. La ejecución de cada prueba se acredita por separado. Las referencias permiten seleccionar prácticas concretas sin atribuir al laboratorio certificación, interoperabilidad de vuelo ni respaldo de las agencias.

## 1. Responsabilidades de un centro de operaciones

La [NASA, *Ground Data Systems and Mission Operations*, §§11.4, 11.6 y 11.6.1, figuras 11.20a–b](https://www.nasa.gov/smallsat-institute/sst-soa/ground-data-systems-and-mission-operations/), describe un centro de operaciones de misión (MOC) que planifica contactos, prepara comandos, coordina estaciones y archiva telemetría. En la preparación de vuelo se ensayan planes e incidentes con datos simulados. Un centro científico puede pedir observaciones y procesar productos por separado. En SOCL, *Cybersecurity Operations* designa supervisión defensiva. En la documentación de misiones, la sigla SOC también puede referirse al centro científico.

La [ESA, *Ground segment: preparing for launch*](https://www.esa.int/articles/about-us/meet-us/sites-and-establishments/esa-esoc/ground-segment-preparing-for-launch), distingue el sistema de control, la dinámica de vuelo, el simulador y la planificación. El [centro de operaciones de la red de estaciones de ESA](https://www.esa.int/articles/about-us/directorates/operations/esa-ground-stations/network-operations-centre) también diferencia el desempeño de la red del estado de la nave. En una PC se pueden mantener esas responsabilidades como módulos con entradas y salidas identificables. Separar procesos o equipos sólo aporta valor cuando hay una necesidad medible de aislamiento, carga o integración.

| Pestaña de Meridiano y función | Pregunta que resuelve | Evidencia a contrastar en un ejercicio |
|---|---|---|
| **Misión** · *Mission Operations* | ¿Qué acción corresponde en este momento del escenario? | Modo observado, instante de misión, próxima oportunidad de contacto y estado de la contingencia. |
| **Salud** · *Spacecraft Health* | ¿Qué subsistema explica el cambio de estado? | Serie temporal con unidades, generación y demanda eléctricas, carga de batería y tendencia térmica. |
| **Estaciones** · *Ground Segment* | ¿Qué estación podría tener acceso y por cuánto tiempo? | Emplazamiento sintético, máscara de elevación, entrada y salida previstas de visibilidad. |
| **Órbita** · *Flight Dynamics* | ¿Dónde predice el modelo que estará la nave? | Época de los elementos, instante propagado, posición, trayectoria sobre la Tierra e iluminación. |
| **Enlace** · *Communications* | ¿Qué datos llegaron realmente al segmento terreno simulado? | Disponibilidad efectiva, último dato recibido, secuencia y resultado de las solicitudes. |
| **Eventos** · *Event and Alarm Management* | ¿Qué condición sigue activa y quién la atendió? | Inicio, severidad, reconocimiento, retorno a límites y verificación posterior. |
| **Seguridad** · *Cybersecurity Operations* | ¿Se puede confiar en la evidencia y atribuir las acciones? | Identidad, autorización, aceptación o rechazo, integridad y salud del registro. |

La octava pestaña, **Historial**, permite contrastar las decisiones de las siete áreas con las tramas recibidas. En el [ejercicio térmico](procedimientos.md#thm-01--calefactor-trabado), por ejemplo, dos tramas consecutivas con igual hora UTC distinguen el estado previo al telecomando de la confirmación posterior.

Esta separación sigue la estructura de [ECSS-E-ST-70C, §4.3](https://ecss.nl/standard/ecss-e-st-70c-ground-systems-and-operations/). Una estación sintética representa una ubicación y una oportunidad geométrica de contacto. Quedan fuera de alcance el control de antenas, la red de estaciones real, el enlace físico y el procesamiento de productos científicos.

En ÑANDÚ-1 conviene leer en conjunto la [ficha de dinámica de vuelo](dinamica.md) y el [modelo operativo](../socl/mission.py). El primero permite predecir el acceso. El segundo define cuándo se recibe TM, cómo evoluciona el estado interno y qué efectos tienen las solicitudes. La primera versión usa el acceso geométrico como condición de enlace. Separar ambos conceptos permite introducir luego una indisponibilidad de estación sin alterar la órbita.

## 2. Qué representa cada dato

### Tiempo, órbita y acceso

- **Dos relojes.** El instante simulado ordena los eventos de la misión. El reloj real en UTC permite investigar accesos y medir disponibilidad del servicio. Acelerar el primero debe preservar el segundo. Para una repetición hay que identificar además el escenario o la ejecución.
- **Geometría.** Una propagación SGP4 parte de elementos medios referidos a una época. El cálculo de elevación usa la posición relativa a la estación en su horizonte local. La latitud y longitud del punto subsatelital por sí solas son insuficientes. Un cruce ascendente de la máscara abre la ventana geométrica y un cruce descendente la cierra. En el laboratorio estas fronteras aproximan adquisición y pérdida de señal (AOS y LOS). La adquisición real dependería también del estado de la estación, potencia, antena y receptor.
- **Casos de borde.** Una búsqueda puede comenzar dentro de una pasada o devolver varias culminaciones entre dos cruces. Conviene clasificar eventos por tipo y comprobar el estado inicial. El cambio de longitud de +180° a −180° exige cortar la línea en el mapa, sin alterar la trayectoria propagada.
- **Límites.** Para repetir resultados se fijan los elementos sintéticos, la época, los datos astronómicos y la versión del propagador. Un conjunto de elementos reales tiene una vigencia limitada alrededor de su época. Una órbita ficticia sólo sirve al escenario. Aquí se ejercita predicción, sin estimar una órbita desde observaciones radiométricas.

La guía [*Earth Satellites* de Skyfield](https://rhodesmill.org/skyfield/earth-satellites.html), en los apartados de época, pases, coordenadas topocéntricas e iluminación, documenta estas distinciones. Para un futuro intercambio orbital, [CCSDS 502.0-B-3, *Orbit Data Messages*, §3.2.3 y tabla 3-2](https://ccsds.org/publications/allpubs/entry/3073/) explicita el objeto, centro, marco de referencia y escala de tiempo del mensaje OPM. Una exportación debe documentar además las unidades, el instante de cada vector y las transformaciones aplicadas. Una trayectoria dibujada en un mapa resulta insuficiente para validar ese intercambio.

### Acoplamiento entre subsistemas

Iluminación y visibilidad de estación son variables independientes. Puede haber contacto en eclipse o generación solar sin contacto. La [NASA, *Power*, §§3.2.1 y 3.4](https://www.nasa.gov/smallsat-institute/sst-soa/power-subsystems/), describe la generación fotovoltaica y el almacenamiento. Un chequeo dimensional para un tramo de potencia constante y rendimiento ideal es `ΔE [Wh] = (Pgenerada − Pconsumida) [W] × Δt [s] / 3600`. Por ejemplo, un déficit de 12 W durante 300 s consume 1 Wh. Las pérdidas, la capacidad disponible y los límites de carga modifican el resultado. Es un caso de control aritmético, independiente de la capacidad elegida para la misión.

La [NASA, *Thermal Control*, §7.1, figura 7.1 y ecuación 1](https://www.nasa.gov/smallsat-institute/sst-soa/thermal-control/), relaciona calor almacenado, generación interna, radiación incidente y disipación. Un modelo de entrenamiento debe conservar memoria térmica entre muestras. Al retirar una fuente de calor hay que observar la evolución posterior. La temperatura puede permanecer fuera de límites aunque ya se haya ejecutado la acción correctiva. Para validar hardware harían falta propiedades de materiales, geometría, actitud, ensayos y correlación del modelo.

### Procedencia y calidad

| Categoría | Uso admisible | Interpretación durante una pérdida de contacto |
|---|---|---|
| Predicción orbital calculada en tierra | Planificar una pasada. | Sigue disponible y conserva la etiqueta de predicción. |
| Estado interno del simulador | Instrucción, depuración o comparación con un resultado esperado. | Sólo sirve como referencia del ejercicio. |
| Telemetría (TM) recibida | Decisiones sobre salud y comprobación del efecto de un telecomando (TC). | La última muestra conserva su instante y envejece. Un tramo sin muestras debe poder distinguirse en el historial. |
| Registro de tierra | Determinar quién solicitó una acción y su resultado local. | Un rechazo local no implica recepción a bordo. |
| Datos diferidos, si se incorpora grabador a bordo | Reconstruir el período sin enlace. | Identificar tiempo de generación y de recepción, y evitar interpretar una descarga histórica como alarma nueva. |

[ECSS-E-ST-70-11C Rev.1, §5.3.1](https://ecss.nl/standard/ecss-e-st-70-11c-rev-1-space-segment-operability-15-october-2025/) trata la información de ingeniería y los eventos autónomos. [ECSS-E-ST-70-31C](https://ecss.nl/standard/ecss-e-st-70-31c-ground-systems-and-operations-monitoring-and-control-data-definition/) trata los datos que permiten integrar, ensayar y operar un producto. Para cada parámetro, el diccionario de misión debería fijar origen, tipo, unidad, conversión, rango físico, límites por modo, cadencia y criterio de validez. Una lectura inválida y una lectura válida fuera de límites exigen diagnósticos distintos.

## 3. De la solicitud a la recuperación

La [norma de utilización de paquetes ECSS-E-ST-70-41C de 2016, §§6.1, 6.3, 6.5 y 6.12](https://ecss.nl/wp-content/uploads/2016/06/ECSS-E-ST-70-41C15April2016.pdf) distingue verificación de solicitudes (servicio 1), telemetría de mantenimiento (3), informes de eventos (5) y supervisión a bordo (12). Una alarma evaluada en tierra y un evento generado por la nave tienen distinto origen. Conviene poder reconstruir ambos. En particular, el §6.1.5.3 permite razonar sobre el fin de ejecución de una solicitud con independencia de su aceptación inicial.

1. **Preparación.** Registrar escenario, última TM válida, modo, estación, ventana y margen para comprobar el resultado. La inyección de un fallo es una acción de entrenamiento. En una práctica individual el operador puede también ejercer el papel de instructor.
2. **Decisión en tierra.** Evaluar en el servidor identidad, permiso, catálogo de comandos, argumentos, precondiciones y disponibilidad. Conservar el motivo de rechazo. Ante un resultado incierto, consultar el registro antes de repetir la solicitud.
3. **Ejecución en el simulador.** Asociar la solicitud con su resultado. En un modelo síncrono, recepción y ejecución pueden compartir instante. Una respuesta satisfactoria del servidor no basta para confirmar la recuperación física.
4. **Verificación.** Contrastar TM posterior a la acción y a la detección. El reconocimiento registra que alguien atendió la alarma. El retorno a límites lo determina la evolución del parámetro. Si se pierde la pasada antes de observarlo, registrar «pendiente de verificación» y retomar en la siguiente.
5. **Cierre.** Conservar una cronología de la anomalía, los comandos, la evidencia de retorno y las desviaciones del procedimiento. Registrar lo que quedó sin comprobar.

En el caso del calefactor de ÑANDÚ-1, el modelo prevé la entrada inmediata en modo seguro por activación no solicitada. La temperatura tiene inercia y puede seguir dentro del rango usual cuando aparece la alarma. Aislar el calefactor modifica la carga y el estado del equipo. Para volver a modo nominal se comprueban también temperatura y reserva eléctrica. En un ejercicio pausado, varias acciones y lecturas pueden compartir instante simulado. Usar la secuencia de cada serie y el identificador de solicitud para ordenar y relacionar la evidencia.

## 4. Camino de interoperabilidad sin transmisión

[CCSDS 133.0-B-2, *Space Packet Protocol*, §§4.1.3.2–4.1.3.5](https://ccsds.org/Pubs/133x0b2e2.pdf) define la cabecera primaria, la identificación de aplicación (APID), el control de secuencia y la longitud. ECSS PUS especifica servicios y contenido de aplicación. Los siguientes pasos proponen validar cada capa por separado con archivos locales.

| Nivel de ensayo | Artefacto de intercambio propuesto | Criterio objetivo |
|---|---|---|
| Diccionario | Versión del catálogo de parámetros y TC más ejemplos de valores físicos. | Un lector independiente reconstruye unidades y estados y rechaza versiones desconocidas. |
| Paquete espacial | Vectores binarios sintéticos, sin transporte, con APID y perfil fijados. | El lector respeta los 6 octetos de cabecera primaria. Un campo de datos de 20 octetos se representa con longitud 19. Debe detectar truncamiento. |
| Continuidad de TM | Series intercaladas de dos APID. | El contador por APID pasa de 16383 a 0 de forma normal. Clasificar aparte reinicio, intervalo sin recepción y discontinuidad inesperada. Un hueco por sí solo no identifica su causa. |
| Servicios | Matriz de servicios y subtipos seleccionados, resultados positivos y negativos asociados a cada solicitud. | Un consumidor distingue aceptación, ejecución, evento y observación posterior. Evaluar PUS sólo tras documentar el perfil y cotejar los paquetes. |

El contador no autentica mensajes. Un ensayo de serialización tampoco demuestra soporte de tramas, codificación de canal ni seguridad de enlace. El [plan defensivo](seguridad-futura.md) trata la integridad y la correlación como tareas independientes.

## 5. Evidencia de preparación operativa

[ECSS-E-ST-70C, §§5.3–5.4, 5.6, 5.8 y anexo I](https://ecss.nl/wp-content/uploads/standards/ecss-e/ECSS-E-ST-70C31July2008.pdf) separa preparación de datos, validación de operaciones, ejecución y procedimientos. Aplicado al laboratorio, una repetición defendible ante una revisión técnica debería reunir los siguientes elementos.

| Ejercicio | Evidencia buscada | Condición que invalida la conclusión |
|---|---|---|
| Pasada nominal | Época, predicción de entrada y salida, primeras y últimas muestras y cadencia. | Equiparar contacto previsto con recepción comprobada. |
| Fallo controlado | Valor anterior, acción de entrenamiento, excursión, alarma y reconocimiento. | Alterar sólo el texto del indicador o borrar la condición al reconocerla. |
| Recuperación | Identidad, resultado de la solicitud y tendencia posterior dentro de límites. | Cerrar por el simple éxito de una petición web. |
| Interrupción de servicio | Estado antes y después, continuidad del historial y de la bitácora, lagunas explicadas. | Tratar el reinicio como prueba suficiente de integridad. |

Para presentar una corrida conviene adjuntar versión del software, escenario, tiempos de inicio y fin, unidades, pasos reproducibles, resultado esperado y observado y pendientes. La demostración se limita al sistema propio y aislado.
