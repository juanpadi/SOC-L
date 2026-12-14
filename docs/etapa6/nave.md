# Ingeniería de ÑANDÚ-1 · Modelo avanzado

El objetivo primario es obtener una escena de observación terrestre sintética en un intervalo iluminado, conservarla a bordo y entregarla íntegra durante un contacto. El objetivo de continuidad es preservar energía, capacidad de comunicación y evidencia cuando la nave pierde una función. Una tarea abortada puede ser la decisión correcta si preserva la plataforma.

Este documento describe la variante de [vuelo avanzado](../../socl/avanzado/nave.py). La misión clásica mantiene su propio modelo. Ningún estado, ángulo, paquete o comando de la variante avanzada se dirige a un sistema espacial real.

## Arquitectura y referencias

| Referencia pública                                                                                                                                                                                                                                                                                                                                                                                   | Decisión del laboratorio                                                                                                                                         | Límite                                                                                                                               |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| [NASA · Potencia](https://www.nasa.gov/smallsat-institute/sst-soa/power-subsystems/) y [control térmico](https://www.nasa.gov/smallsat-institute/sst-soa/thermal-control/)                                                                                                                                                                                                                           | Separar producción, almacenamiento, distribución, disipación y calefacción. Medir consumo por canal y contrastar demanda con corriente efectiva.                 | Capacidad, eficiencias, tiempos de respuesta y límites son parámetros didácticos.                                                    |
| [NASA · Guiado, navegación y control](https://www.nasa.gov/smallsat-institute/sst-soa/guidance-navigation-and-control/)                                                                                                                                                                                                                                                                              | Combinar indicios de sensores solares, solución estelar, giróscopos y ruedas. Exigir estabilización antes de adquirir una escena.                                | Referencia angular local, sin propagación de cuerpo rígido, órbitas de maniobra ni control de actuadores externos.                   |
| [NASA · Aviónica](https://www.nasa.gov/smallsat-institute/sst-soa/small-spacecraft-avionics/) y [ESA · Ejemplo de protección autónoma de Rosetta](https://blogs.esa.int/rosetta/2016/09/29/how-rosetta-gets-passivated/)                                                                                                                                                                             | Distinguir supervisión por latido, fallo de una tarea, reinicio y transición de modo. Mantener evidencia de la protección.                                       | La lógica de ÑANDÚ-1 es propia. La respuesta de una misión concreta depende de su diseño y fase de vuelo.                            |
| [NASA · Sistemas de tierra y operaciones](https://www.nasa.gov/smallsat-institute/sst-soa/ground-data-systems-and-mission-operations/), [ECSS-E-ST-70-41C](https://ecss.nl/standard/ecss-e-st-70-41c-space-engineering-telemetry-and-telecommand-packet-utilization-15-april-2016/) y [verificación de comandos en Yamcs](https://docs.yamcs.org/yamcs-server-manual/processors/command-processing/) | Separar recepción, ejecución y comprobación por telemetría posterior. Una orden de adquisición y la entrega de un producto tienen criterios de éxito diferentes. | La autoridad reside en [Control](../../socl/avanzado/control.py). El modelo no implementa PUS completo ni acredita conformidad ECSS. |

## Contrato determinista

El proceso de nave sólo recibe estado, argumentos y entorno simulado. `inicial()` crea un estado JSON independiente. `paso(s, dt, env)` lo modifica en pasos de uno a cinco segundos enteros con integración interna de un segundo. El entorno se mantiene constante durante el paso. `env.t` es el instante final, en segundos desde la época. El planificador entrega iluminación, visibilidad efectiva de tierra, estación, elevación y posición. El modelo carece de reloj del anfitrión, acceso a credenciales o conexiones.

La telemetría nominal se produce cada cinco segundos. `telemetria` ofrece un corte plano y `calidad` sus excepciones. `enlace` evalúa la bajada y `subida` la recepción de comandos. Una adquisición ya cargada a bordo puede continuar sin visibilidad. El [segmento](../../socl/avanzado/segmento.py) conserva la distinción entre el estado interno, la muestra enviada y la recibida. La última muestra recibida conserva su tiempo de generación cuando se pierde el contacto. En tierra se registran aparte recepción simulada y hora civil.

El [diccionario ejecutable](../../socl/avanzado/diccionario.py) contiene **138 canales**, de los cuales 58 son decimales, 33 enteros, 35 booleanos y 12 enumeraciones. Cada definición identifica etiqueta, unidad, origen, tipo, calibración, validez, período, antigüedad de referencia y dependencias. Los límites operacionales son opcionales. Los valores de ingeniería se informan sin recortarlos a los límites. Las enumeraciones usan el orden de las opciones desde cero para su codificación. Los límites del diccionario, los avisos del visor y las protecciones autónomas son decisiones distintas.

| Grupo   | Canales | Ejemplos para contrastar                                             |
| ------- | ------: | -------------------------------------------------------------------- |
| EPS     |      29 | `EPS_WH`, `EPS_SOC`, `EPS_CAPACITY`, `EPS_NET`, `EPS_W_AUX`          |
| TCS     |      18 | `TCS_BAT_A`, `TCS_BAT_B`, `TCS_PACK`, `TCS_BAT_CMD`, `TCS_BAT_ON`    |
| ADCS    |      23 | `ADCS_ERROR`, `ADCS_LOCK_S`, `ADCS_GYRO_X`, `ADCS_RPM_X`, `ADCS_I_X` |
| OBC     |      20 | `OBC_MODE`, `OBC_BOOT`, `OBC_PAY_PROC`, `OBC_WD_COUNT`, `OBC_FREE`   |
| COMMS   |      17 | `COMMS_TX`, `COMMS_RX`, `COMMS_UP`, `COMMS_DOWN`, `COMMS_MISSED`     |
| PAYLOAD |      15 | `PAY_READY`, `PAY_STATE`, `PAY_TAG`, `PAY_RESULT`, `PAY_DELIVERED`   |
| FDIR    |      16 | `FDIR_ACTIVE`, `FDIR_UNACK`, `FDIR_MASK` y señales individuales      |

`onboard` identifica muestras de la plataforma virtual y `derived` valores calculados en el modelo. La geometría, la selección de estación, la proyección de reserva y la antigüedad de recepción se calculan en tierra. El valor por defecto de calidad es `GOOD`. Una divergencia de sondas superior a 5 °C marca ambas como `SUSPECT`. La incidencia solar en eclipse, la calidad sin enlace terrestre y las coordenadas de una escena que todavía no existe se marcan `INVALID`. Una muestra de más de 15 s de misión exige revisar su actualidad antes de decidir. La ausencia de paquetes requiere consultar tiempos y visibilidad, sin rellenar huecos con ceros.

## Presupuesto de recursos

### Potencia y reserva

Dos alas entregan hasta 24 W cada una. La generación depende de la incidencia angular efectiva y se anula en eclipse. La tensión nominal del bus es 12 V. El acumulador de 96 Wh empieza con salud del 98 %, capacidad efectiva de 94,08 Wh y carga del 76 %, equivalente a 71,5008 Wh. La capacidad disminuye según el volumen de energía que atraviesa el acumulador, con un coeficiente didáctico de 0,0001 puntos de salud por Wh y piso del 50 %.

En el primer contacto iluminado con actitud estable se obtuvieron **44,50 W generados y 33,46 W demandados**. La demanda inicial se distribuye en 1 W de distribución, 4 W de computadora, 3,26 W de actitud, 5,2 W de comunicaciones, 8 W de cámara en espera y 12 W auxiliares. La adquisición suma 16 W, la transferencia suma 6 W y los calefactores de batería y cámara pueden añadir 38 W y 22 W respectivamente. Las ruedas y los procesos modifican estos valores.

El balance de bus es generación menos demanda. Para un excedente de 10 W durante 60 s, el aumento máximo de energía es `10 × 0,92 × 60 / 3600 ≈ 0,153 Wh`. Para un déficit equivalente se extraen `10 / 0,94 × 60 / 3600 ≈ 0,177 Wh`. `EPS_BAT_W` usa signo positivo durante la descarga. Al alcanzar la capacidad efectiva, el excedente aparece en `EPS_SHUNT`. El [planificador](../../socl/avanzado/plan.py) proyecta recursos a partir del último corte recibido. Contrastá siempre esa estimación con la telemetría posterior.

### Temperaturas y actitud

Siete nodos representan batería, carcasa, cámara, procesador, distribución, etapa de comunicaciones y radiador. Para cada segundo se calcula el equilibrio de cada nodo a partir de los valores anteriores. La temperatura avanza una fracción `1 − exp(−1/τ)` de la distancia al equilibrio. Las constantes van de 29 a 140 s. Hay intercambio con el radiador y la carcasa, iluminación y disipación eléctrica. La regulación automática de batería solicita calor por debajo de 6 °C y lo corta al alcanzar 11 °C. La cámara usa 0 y 6 °C. La indicación eléctrica de salida y la solicitud del termostato permiten investigar una discrepancia.

La orientación se expresa en tres ángulos limitados del marco orbital local. Las referencias son `NADIR`, `SUN` y `HOLD`. Se modela convergencia acotada y seguimiento estable durante tres segundos dentro de 4°. El cambio de referencia ocasiona una desviación transitoria. Tres ruedas modelan los ejes de control y una cuarta puede reemplazar la de X. Las velocidades y corrientes son indicios sintéticos del estado de cada componente.

### Computadora, enlace y productos

El modelo de cómputo dispone de 256 MiB de memoria y 512 MiB de almacenamiento lógico. El uso depende de los procesos y de la actividad. La bitácora local conserva las 64 transiciones más recientes y un contador acumulado. La bitácora de tierra tiene su propia persistencia. La disponibilidad de transmisión y recepción se evalúa por separado. `COMMS_QUALITY` es un índice didáctico basado en elevación. No se mide potencia de radio ni se simula propagación de RF.

Una adquisición requiere iluminación durante 30 s, orientación NADIR estable, canal de cámara alimentado, computadora y proceso disponibles, temperatura entre −10 y 45 °C, carga de al menos 25 % y 48 MiB libres. La prioridad de 1 a 3 se conserva como metadato para que el equipo decida el orden de descarga. Al terminar se almacena el producto con posición, instante y huella SHA-256 de una miniatura PNG sintética reproducible de 128 × 96 píxeles. Los 48 MiB representan volumen lógico. No hay sensor óptico ni imagen geográfica real.

La descarga usa 2 MiB/s durante 24 s de contacto efectivo. La interrupción conserva el saldo y requiere volver a ordenar la transferencia. La entrega se confirma tras comparar la huella. Una discrepancia impide declarar el producto entregado. Los productos entregados continúan ocupando espacio hasta una eliminación autorizada. La prioridad no desplaza silenciosamente otra tarea.

## Mando, límites y verificación

El [catálogo de 16 órdenes](../../socl/avanzado/diccionario.py) incluye finalidad, tipos y opciones válidas, condiciones, rol, criticidad, verificación, tiempo máximo y alternativa. Control de nave libera las órdenes. Dirección debe aprobar las seis críticas con otra identidad. La función de planificación sólo reserva actividades de carga útil. El modelo vuelve a comprobar condiciones al ejecutar y rechaza claves adicionales, tipos incompatibles o argumentos fuera de rango.

| Órdenes                                                 | Comprobación de ingeniería                                                          |
| ------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| `SYS_QUERY`, `SYS_MODE`                                 | Contador de consultas o modo observado                                              |
| `EPS_CHANNEL`                                           | Alimentación efectiva de AUX o PAY                                                  |
| `TCS_ISOLATE`, `TCS_HEATER`, `TCS_SELECT`               | Circuito aislado sin consumo, modo de regulación o sonda utilizada                  |
| `ADCS_MODE`, `ADCS_WHEEL`                               | Referencia o rueda seleccionada y seguimiento estable                               |
| `OBC_RESTART`, `OBC_REBOOT`                             | Respuesta del proceso o finalización del arranque de recuperación                   |
| `COMMS_SELECT`                                          | Cadena elegida y continuidad comprobada                                             |
| `PAY_ACQUIRE`, `PAY_DOWNLINK`, `PAY_STOP`, `PAY_DELETE` | Producto correlacionado y estado de actividad, interrupción o liberación de espacio |
| `FDIR_ACK`                                              | Bit de reconocimiento en el orden de `ALARMAS`, desde el bit cero                   |

La verificación exige una trama posterior, aumento de `OBC_TC_COUNT`, coincidencia de `OBC_TC_TAG` y condición específica. La referencia es un CRC truncado a 31 bits sobre código y argumentos canónicos. Sirve para correlación, sin valor criptográfico. La autoridad serializa las órdenes pendientes de comprobación. Las autorizaciones y la integridad del registro se gestionan fuera de la nave.

Para una adquisición, `VERIFICADO` puede confirmar que empezó la exposición. Para la misión se necesita además un producto almacenado y una entrega comprobada. Si se agota el tiempo de espera, conciliá la próxima trama con la bitácora antes de repetir una orden que pudo haberse ejecutado.

## Protección autónoma y condición residual

La nave arranca en `NOMINAL`. `SAFE` inhibe los canales no esenciales y orienta hacia la referencia solar. La computadora, el enlace y los canales térmicos siguen sujetos a disponibilidad de energía. `OFF` representa agotamiento y pérdida de operación. Con iluminación y reserva recuperada hasta el 5 % se inicia un arranque de recuperación. El retorno a nominal requiere autorización, seguimiento estable, al menos 35 % de carga, batería hasta 37 °C, cámara hasta 40 °C y ausencia de alarmas críticas pendientes o sin reconocer.

Una alarma puede permanecer reconocida y activa. También puede despejarse sin haber sido reconocida. La protección actúa por síntomas y la intervención se contrasta con datos posteriores. Una rueda aislada, un canal abierto o un ala degradada pueden seguir limitando el objetivo después del retorno. Para simular una reparación definitiva se inicia una nueva práctica. El catálogo de vuelo no ofrece una orden para borrar daños físicos.

## Pruebas del modelo

En PowerShell, desde la raíz del proyecto ya preparado en G, ejecutá las [pruebas deterministas](../../tests/test_nave6.py).

```powershell
cmd.exe /d /c "call scripts\entorno.cmd local && .venv\Scripts\python.exe -B -m unittest discover -s tests -p test_nave6*.py -v"
```

Se comprobaron 16 casos de modelo, incluidos continuidad JSON, equivalencia de pasos, comandos incompatibles, entrega parcial, alteración de huella, consumo, redundancia, parada y arranque. La prueba orbital utilizó la geometría local del primer contacto. Las integraciones completas de estación de trabajo requieren sus propios ensayos.
