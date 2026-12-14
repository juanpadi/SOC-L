# Ñandú-1 · Energía y autoridad de mando

## Qué cambió en este ejercicio

El agotamiento que se veía en la curva de planificación tenía dos causas comprobables en la revisión `d9125ae3d29b`. La proyección mantenía la potencia del contacto inicial durante doce horas, aplicaba 0,90 como eficiencia en ambos sentidos y sumaba 28 W por toma y 18 W por descarga. La nave usaba 0,92 y 0,94 y sumaba 16 W y 6 W respectivamente. Además, aun sin tomar imágenes, los paneles generaban en promedio menos que la demanda continua. El paso a SAFE a las 15 h 23 min 20 s era reproducible sin inyecciones del instructor.

La nueva política de la nave simulada mantiene habilitado el auxiliar y lo pone en espera en eclipse. Consume 12 W con Sol, 1 W en espera y 0 W si se inhibe o actúa la protección. La telemetría `EPS_AUX_ON` indica alimentación. `EPS_W_AUX` permite distinguir el estado de consumo. Esta decisión de diseño supone que la función auxiliar admite reducir su actividad en oscuridad. Se conservan los paneles, capacidad, límites y condiciones iniciales. Los archivos históricos y sus muestras permanecen como fueron registrados.

### Evidencia reproducible

Ensayo local con el modelo de vuelo y la geometría orbital, sin terminales, red, fallas ni tareas programadas. Época 2026-12-12 15:00 UTC, posición NADIR, tres estaciones habilitadas en AUTO, pasos de 5 s y 1 s de integración interna. Las cifras de vuelo de la tabla son del banco de ensayo. Una consola real del laboratorio sólo conoce las tramas que recibe.

| Medida                             | Revisión inicial | Modelo corregido |
| ---------------------------------- | ---------------: | ---------------: |
| Estado de carga inicial            |          76,00 % |          76,00 % |
| Mínimo proyectado a 12 h desde T+0 |           0,00 % |          71,65 % |
| Mínimo de vuelo en 12 h            |          36,05 % |          71,65 % |
| Carga de vuelo a las 12 h          |          41,27 % |          94,29 % |
| Mínimo de vuelo en 24 h            |          23,28 % |          71,65 % |
| Cambio autónomo a SAFE en 24 h     |       T+55 400 s |          Ninguno |

La prueba nueva integra 34 560 pasos en 48 h. El modelo queda en NOMINAL, con 63,63 % de tiempo iluminado y 4,79 % de tiempo con contacto asignado. La generación media es 28,32 W y el consumo medio 25,65 W. La batería termina al 95,60 % con un mínimo de 71,65 %. La temperatura de batería abarca 8,41 a 22,64 °C y la cámara 4,33 a 21,32 °C. La comparación de cuatro horizontes consecutivos de doce horas admite hasta 0,02 puntos porcentuales de diferencia en el extremo final. Se evalúa también un plan con toma en T+5 y descarga en T+45, incluido el cálculo durante cada actividad.

Para repetir desde la raíz con el entorno instalado y el temporal del repositorio:

```powershell
$env:TEMP = $env:TMP = "$PWD\.local\tmp"
$env:OPENBLAS_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p "test_modelo8*.py" -v
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p "test_nave6*.py"
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p "test_turno6.py"
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p "test_integrado7.py"
```

## Cómo se calcula

- **Geometría y comunicaciones.** SGP4 y efemérides DE421 locales. La máscara de elevación es 10°. En selección automática se usa una estación disponible de máxima elevación. Las ventanas son semiabiertas [AOS, LOS). El entorno muestreado al final de cada paso rige los cinco segundos previos. Las aristas de la proyección usan ese mismo criterio. Dos estaciones visibles a la vez cuentan como un enlace. El consumo de comunicaciones es 1,2 W en reposo, más 4 W durante bajada disponible y otros 5 W durante envío de archivos. Disponibilidad geométrica, transmisión de la nave y recepción terrestre son hechos distintos.
- **Actitud.** Para cada eje, velocidad en °/s igual a 0,22 veces el error en grados, limitada a ±2. El seguimiento requiere error de hasta 4° por tres segundos. Se simulan referencias y consumo de ruedas. El ángulo solar efectivo θ es la norma de (0,85 roll, 0,40 (pitch + 55°), 0,20 yaw), acotada a 90°. Es una aproximación didáctica a la incidencia que permite contrastar NADIR con SUN.
- **EPS.** Dos alas de 24 W cada una producen 48 cos(θ) W en iluminación nominal y cero en eclipse. En NADIR inicial son 44,50483 W frente a 33,46 W durante el contacto. La demanda de reposo fuera de contacto cae de 29,46 W a 18,46 W en eclipse. Capacidad en Wh = 96 × SOH / 100. Al inicio vale 94,08 Wh, con 71,5008 Wh almacenados. Para un margen P = generación − demanda, se integran 0,92 × P × Δt / 3600 Wh si P ≥ 0 y P × Δt / (0,94 × 3600) Wh si P < 0, con Δt en segundos. La energía se limita entre cero y la capacidad. El excedente se deriva. `EPS_BAT_W` es positivo al descargar. El desgaste simulado resta 0,0001 puntos porcentuales de salud por Wh intercambiado, con piso de 50 %.
- **Control térmico.** Cada nodo sigue T(t+1) = T(t) + (Tobjetivo − T(t)) × (1 − exp(−1/τ)). Las constantes de tiempo en segundos son 140 exterior, 105 batería, 29 conjunto de batería, 85 cámara, 92 computadora, 105 distribución y 78 transmisor. Por ejemplo, la temperatura objetivo del exterior en °C es 12 con Sol o −22 en eclipse más 0,045 °C/W por la demanda total. Las restantes incluyen acoplamiento y disipaciones en [la integración térmica](../../socl/avanzado/nave.py). Los calefactores de batería y cámara suman 38 W y 22 W cuando conducen. La regulación automática usa histéresis 6/11 °C y 0/6 °C, respectivamente.
- **Computadora y carga útil.** Se requieren 30 s continuos de luz, NADIR estable, estado nominal, proceso de imagen operativo y cámara disponible. Se reservan 48 MiB por producto sobre 512 MiB. Caben diez productos completos, con 32 MiB remanentes. La toma agrega 14 W de cámara y 2 W de cómputo. La descarga agrega 5 W de comunicaciones y 1 W de cómputo. Son 24 s a 2 MiB/s con reserva de 25 s por la grilla. Un corte puede dejar una transferencia parcial. La descarga conserva el producto hasta el borrado autorizado. La vista previa sintética PNG tiene huella SHA-256 y un tamaño real distinto del volumen lógico modelado.
- **FDIR.** El control autónomo mantiene la protección por debajo del 25 % de carga y exige al menos 35 % para volver a nominal. También intervienen márgenes térmicos, estabilidad y reconocimiento de alarmas críticas. Sin energía se interrumpe el funcionamiento. Con iluminación y carga recuperada al 5 %, se intenta arranque en recuperación y SAFE. El watchdog y la selección autónoma de redundancia actúan por temporizadores de la nave. El reconocimiento de una alarma por tierra deja intacta la condición física.

### Alcance de la curva de recursos

[El planificador](../../socl/avanzado/plan.py) parte de la última muestra recibida y de la potencia iluminada observada más reciente. Descuenta de la base los transitorios ya incluidos y aplica por tramos tareas, contactos y eclipses. Reserva una sola vez la memoria de una toma en curso. Para una transferencia parcial usa el volumen restante. `net` expresa el margen en W del tramo que comienza en cada punto, `soc` la carga en ese instante y `free` los MiB libres tras las reservas. `dark_minutes` es la autonomía hasta la reserva bajo oscuridad y consumo sostenido del tramo actual. El horizonte se desplaza desde el presente del simulador.

Durante un hueco de hasta doce horas se propaga la estimación desde el corte anterior. Se conservan su edad y su condición de dato antiguo. Si la edad supera doce horas se muestra el corte retenido como base y se inhiben altas de adquisición hasta recibir telemetría. La curva mantiene la última actitud, consumos térmicos y disponibilidad de estaciones observados. No anticipa eventos privados, cambios futuros de modo, degradaciones, intervenciones ni el recorte autónomo por SAFE. Fuera del caso nominal, una curva que cruza la reserva exige revisar el plan. No predice por sí sola cuándo se apagará la plataforma. La prueba de 48 h tampoco garantiza equilibrio para cualquier orientación, carga, degradación u órbita.

## Evidencia de mando

[La autoridad](../../socl/avanzado/control.py) distingue solicitud, aprobación, cola, transmisión, recepción, aceptación, ejecución y verificación. El controlador libera. Para una orden crítica, dirección debe aprobar con identidad distinta de solicitante y de quien libera. Se valida el diccionario cerrado, sin convertir argumentos. Se comprueban conflictos y restricciones del plan al solicitar y al liberar. La nave comprueba su condición al ejecutar.

La orden requiere un contacto efectivo al transmitir. Con una referencia de más de 15 s sólo se admiten la consulta y la selección de cadena, sujetas a los controles restantes. Una orden de tierra para un AOS posterior se evalúa al transmitir. Una toma ya cargada puede ejecutarse a bordo sin cobertura. Su resultado sólo se acredita al recibir evidencia válida dentro del plazo. Si vence, se concilia antes de volver a ordenar.

La verificación usa la trama que entregó el receptor en este ciclo, con secuencia posterior, generación actual, demora entre 0 y 5 s, aumento de `OBC_TC_COUNT`, coincidencia de `OBC_TC_TAG` y calidad buena en todos los campos del efecto. La referencia anterior conserva secuencia, contador, consultas y espacio libre para contrastar cambios. Las excepciones de calidad en canales ajenos no invalidan el resto. Las tramas tardías se archivan sin actualizar la referencia. Una llegada después del plazo no reabre la orden. La marca CRC del comando sirve para correlación, sin propiedad de autenticación criptográfica.

| Operación    | Evidencia adicional a contador y marca                |
| ------------ | ----------------------------------------------------- |
| SYS_QUERY    | Aumentó el contador de consultas                      |
| SYS_MODE     | Modo solicitado                                       |
| EPS_CHANNEL  | Estado eléctrico solicitado                           |
| TCS_ISOLATE  | Aislamiento, salida apagada y consumo nulo            |
| TCS_HEATER   | Modo, solicitud y salida concordantes                 |
| TCS_SELECT   | Sonda seleccionada                                    |
| ADCS_MODE    | Referencia y seguimiento                              |
| ADCS_WHEEL   | Rueda y seguimiento                                   |
| OBC_RESTART  | Proceso de imágenes operativo                         |
| OBC_REBOOT   | Computadora operativa en perfil de recuperación       |
| COMMS_SELECT | Cadena seleccionada y continuidad                     |
| PAY_ACQUIRE  | Producto correlacionado en toma o almacenado          |
| PAY_DOWNLINK | Producto correlacionado en envío o entregado          |
| PAY_STOP     | Actividad detenida y resultado de interrupción        |
| PAY_DELETE   | Producto correlacionado, borrado y 48 MiB recuperados |
| FDIR_ACK     | Bit de reconocimiento correspondiente                 |

[La matriz automatizada](../../tests/test_modelo8_tc.py) recorre las 16 operaciones locales con 17 ejecuciones en el primer pase. Se repite una adquisición para ensayar interrupción y finalización. Para cada código se comprueban permisos, argumentos ajenos y, donde corresponda, faltantes y mal tipados, computadora no disponible, revisión repetida, reserva duplicada, vencimiento antes de liberar, segunda liberación y falta de calidad del canal probatorio. También se ensaya el vencimiento tras ejecutar una consulta con recepción no confiable. El inicio verificado de una tarea no implica entrega de producto. Este ensayo usa los procesos locales de nave y enlace. Las pruebas del cliente nativo de Yamcs requieren una ejecución separada.

## Referencias y límites

Fuentes consultadas el 13 de diciembre de 2026. NASA, [Small Spacecraft Technology 2026, potencia](https://www.nasa.gov/smallsat-institute/sst-soa/power-subsystems/) y [control térmico](https://www.nasa.gov/smallsat-institute/sst-soa/thermal-control/), orienta la distinción entre potencia, almacenamiento, iluminación y disipación. [ECSS-E-ST-20C Rev.2, 8 de abril de 2022](https://ecss.nl/standard/ecss-e-st-20c-rev-2-electrical-and-electronic-8-april-2022/) aporta contexto de ingeniería eléctrica. [ECSS-E-ST-70-11C Rev.1, 15 de octubre de 2025, p. 40](https://ecss.nl/wp-content/uploads/2025/10/ECSS-E-ST-70-11C-Rev.1-%2815October2025%29.pdf#page=40) orienta la separación entre etapas de mando y determinación de plazos por misión. [ESA OPS-SAT, Sim-Ops](https://www.opssat.esa.int/training) aporta el marco de práctica con segmento de vuelo simulado y herramientas de tierra.

Los valores, temporizadores y políticas pertenecen al laboratorio. No se han validado con un vehículo físico ni mediante un modelo térmico, de baterías o de actitud de alta fidelidad. No hay radiofrecuencia, acceso a infraestructura espacial externa, certificación ni habilitación para misiones reales.
