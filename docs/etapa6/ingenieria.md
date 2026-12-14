# Ingeniería de telemetría de ÑANDÚ-1

[Arquitectura](arquitectura.md) · [Modelo de vuelo](nave.md) · [Resultados y reproducción](ingenieria-pruebas.md)

**Objetivo de turno.** A partir de la misma serie recibida por el centro, obtener el dictamen de límites de Yamcs, comparar varias magnitudes en NASA Open MCT y volver al control con una hipótesis comprobable. Las dos herramientas reciben sólo datos de ingeniería. Las decisiones de mando pertenecen a SOCL.

## Cómo investigar una condición térmica

1. Identificá el ejercicio, estado del reloj, número y edad de la última TM. Consultá Yamcs desde el centro. La respuesta corresponde al lote tomado al comenzar el pedido. Si el reloj avanzó desde entonces, usá la secuencia y UTC del resultado para correlacionar.
2. Leé el primer cambio `WARNING`, parámetro, unidad y calidad. Distinguí un cruce de umbral de una alarma de protección de vuelo. Una condición `IN_LIMITS` sólo indica que ese valor volvió al intervalo permitido. Si el lote empieza fuera de límite, el primer aviso marca la primera observación disponible. El cruce real puede ser anterior.
3. Abrí Open MCT desde el mismo origen con `/mct6`. En **TCS** compará las dos sondas, la carcasa y la cámara. El indicador **SIM** mide edad respecto del reloj de misión. Desplazá el cursor del gráfico para comparar a la misma hora y consultá mínimos y máximos en la leyenda. Una discrepancia entre sondas exige revisar su calidad.
4. En **ACT** compará la demanda térmica, la lectura de actividad, la potencia consumida y el aislamiento. En **EPS** contrastá la demanda total y el balance. En **FDIR** revisá si hubo respuesta autónoma. En **Recepciones** consultá secuencia, generación, recepción, calidad y valores de la misma entrega. Una lectura retenida durante una pérdida de contacto no confirma el efecto de una acción.
5. Registrá la hipótesis y una observación que podría refutarla. Volvé a la consola, revisá el procedimiento, obtené las autorizaciones correspondientes y exigí una TM posterior. Para evaluar el resultado repetí la consulta y contrastá estado de actuadores, potencia, tendencia y restricciones remanentes. El retorno a temperatura segura no demuestra reparación física.

## Vistas del puesto de ingeniería

La ruta `/mct6?grupo=CLAVE` selecciona una vista inicial. Después de abrirla se puede cambiar de objeto en el árbol nativo. Las carpetas por subsistema contienen todos los canales. No hace falta crear un gráfico por parámetro.

| Clave    | Vista de Open MCT                   | Qué compara                                                                      |
| -------- | ----------------------------------- | -------------------------------------------------------------------------------- |
| TCS      | Superposición en °C                 | Sondas A y B, carcasa y plano focal                                              |
| ACT      | Cuatro gráficos con un eje temporal | Solicitud de calor, calefactor activo, vatios y alimentación aislada             |
| EPS      | Superposición en W                  | Generación, consumo, balance y calefactor                                        |
| ADCS     | Superposición en grados             | Tres ángulos y error de orientación                                              |
| OBC      | Gráficos apilados                   | CPU, memoria, almacenamiento libre y vigilancia                                  |
| COMMS    | Gráficos apilados                   | Calidad sintética, tasa, pérdidas y errores                                      |
| PAYLOAD  | Superposición de cantidades         | Productos capturados, entregados, a bordo y pendientes                           |
| FDIR     | Gráficos apilados                   | Alarmas activas, pendientes y protecciones térmica y energética                  |
| registro | Tabla de entregas                   | Secuencia, siete señales térmicas y eléctricas, excepciones de calidad y tiempos |

El [proveedor local](../../integraciones/ingenieria/mct.js) usa objetos, solicitudes históricas, suscripciones y el conductor de la distribución instalada de **NASA Open MCT 4.3.1**. Los gráficos se configuran con puntos y sin interpolación para no unir dos pases como si hubiera observación continua. Los estados booleanos se representan por 0 y 1. Las enumeraciones siguen el índice de su lista, desde cero. La vista tabular del canal incluye el estado textual. Las muestras inválidas se excluyen de las curvas. El registro y la descarga conservan la información de recepción. Ante un tiempo repetido, la vista gráfica puede superponer o fusionar puntos. Contá secuencias en el lote para comprobar integridad.

## Auditoría y elección del diseño

El [perfil de etapa 3](../etapa3/perfil.md) usa 76 octetos. La [instancia persistente](../etapa4/yamcs.md) conserva un origen histórico y un diccionario propios. Cambiar su MDB durante un ejercicio de etapa 6 expondría ese archivo a una mezcla de perfiles. El [adaptador previo de Open MCT](../../socl/static/mct.js) ofrece una selección de señales del modelo clásico. Conservar esas rutas permite repetir la referencia anterior.

La [integración avanzada](../../integraciones/ingenieria/web.py) recibe del [control](../../socl/avanzado/control.py) una copia de las últimas **2048 recepciones** de una sola corrida y su hora simulada. El archivo de control conserva su propio historial. La descarga y Yamcs se generan en tierra a partir de las filas recibidas. La trama binaria no atraviesa una radio ni sustituye el protocolo entre procesos. El consumidor no recibe el estado de instructor, la causa inyectada, cuentas ni archivos de control.

| GET autenticado del centro | Resultado                                                                                                                                                                                                                                                                                    |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `/api/ingenieria/estado`   | Corrida, reloj, tamaño y calidad de la ventana, primer y último tiempo de generación y contadores de entrega.                                                                                                                                                                                |
| `/api/ingenieria/datos`    | Ventana y metadatos del diccionario. El adaptador usa posición y cursor para recuperar las entregas intermedias. Si la posición caducó solicita otra ventana completa.                                                                                                                       |
| `/api/ingenieria/xtce`     | `austral6.xml` generado en memoria sin catálogo de mando.                                                                                                                                                                                                                                    |
| `/api/ingenieria/binario`  | `austral6.bin` con los paquetes completos concatenados en orden de recepción.                                                                                                                                                                                                                |
| `/api/ingenieria/yamcs`    | Dictamen solicitado bajo demanda, cambios de límite, último valor por canal, excepciones de calidad, tiempos, conteos y SHA-256 de XML y lote. Sin muestras o con secuencias incompatibles se devuelve 409. Sin lector disponible o cuando no se puede cotejar el resultado se devuelve 503. |

El SDK se sirve desde `/openmct/` en el mismo origen. Los recursos y las solicitudes que contienen datos se protegen mediante la [sesión del centro](../../socl/avanzado/web.py). Para cotejar dos descargas independientes, detené el avance del ejercicio y verificá la misma corrida y las huellas del resultado de Yamcs. Mientras siga llegando TM las ventanas pueden cambiar entre consultas.

## Tiempo, origen y continuidad

| Campo      | Semántica y uso                                                                                                                                                                                                                                          |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `run`      | Origen de la consulta, fuera del paquete. Conservarlo junto con las huellas y la revisión del diccionario al exportar.                                                                                                                                   |
| `utc`      | Generación en UTC simulada. Es el dominio de las curvas y la hora de generación del preprocesador de Yamcs.                                                                                                                                              |
| `received` | Recepción simulada en tierra. El modelo de enlace agrega 250 ms. La diferencia con `utc` refleja demora simulada.                                                                                                                                        |
| `wall`     | UTC civil de recepción por el centro, para relacionar una entrega con eventos reales de sesión. En el banco determinista también se fija sintéticamente.                                                                                                 |
| `now`      | Reloj actual de simulación en la respuesta, fuera del paquete. El conductor se abre en la ventana recibida con diez segundos de margen inicial, al menos un minuto de historia y cinco segundos al final. El modo fijo permite inmovilizar el intervalo. |

Los cuatro tiempos son milisegundos Unix. La edad se mide desde la generación hasta `now`. Superado `max_age`, actualmente 15 s, una muestra queda antigua. No se resta el reloj civil del de simulación para inferir demora. El navegador consulta cambios cada 1,5 s nominales, sin acelerar el reloj ni fabricar observaciones durante una pausa. La consulta de Yamcs trabaja sobre la misma ventana y evita buscar en el calendario civil del archivo permanente.

El [analizador](../../integraciones/ingenieria/perfil.py) compara `seq` completo dentro de cada corrida. Cuenta huecos entre extremos visibles, recepciones con más de cinco segundos de demora simulada, secuencias nuevas por debajo del máximo observado y repeticiones con igual generación, valores y calidad. Un reenvío puede tener otra hora de recepción. Si la misma secuencia cambia de contenido, marca un conflicto, inhibe el dictamen Yamcs y excluye esa secuencia de las curvas. Los octetos originales siguen disponibles en la exportación generada. Los tiempos iguales con secuencias distintas son válidos. Los huecos de una pérdida de señal planificada tienen que conciliarse con el pase y la estación antes de abrir un incidente.

## Perfil experimental 6 y XTCE

El [diccionario](../../socl/avanzado/diccionario.py) de este corte reúne **138 parámetros**, 121 de origen a bordo y 17 derivados. Son 58 reales, 33 enteros, 35 booleanos y 12 enumerados. La cadencia de referencia es de 5 s. La calibración es identidad en unidades de ingeniería para las magnitudes numéricas. El diccionario operativo conserva también dependencias, vigencia, condiciones de validez y clasificación de origen. No todos esos metadatos tienen representación en el subconjunto XTCE empleado.

La codificación es de octeto más significativo primero. Los desplazamientos se cuentan desde cero. El paquete del corte ensayado mide **954 octetos**.

| Octetos incluidos   | Campo                                  | Regla                                                                                                                                                          |
| ------------------- | -------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0–1                 | Identificación                         | Versión 0, TM, sin cabecera secundaria, APID local 43.                                                                                                         |
| 2–3                 | Secuencia primaria                     | Indicadores `11` de paquete completo, contador bajo de 14 bits de `seq`.                                                                                       |
| 4–5                 | Longitud                               | 947, correspondiente a 948 octetos después de la cabecera primaria menos uno.                                                                                  |
| 6–9                 | Secuencia completa                     | Entero de 32 bits limitado al intervalo 1–2147483647 por el preprocesador.                                                                                     |
| 10–17, 18–25, 26–33 | Generación, recepción simulada y civil | Tres enteros positivos de 64 bits. Se rechaza una recepción simulada anterior a la generación.                                                                 |
| 34, 35–38           | Versión de perfil y discriminador      | Valor 6 y los cuatro primeros octetos de SHA-256 del diccionario JSON ordenado compacto. El discriminador detecta cambios de esquema y no autentica contenido. |
| 39–813              | Valores                                | En orden lexicográfico de identificador. Entero de 64 bits en complemento a dos, IEEE 754 binary64, booleano de un octeto 0 o 1, enumerado de un octeto.       |
| 814–951             | Calidad por señal                      | Mismo orden. `Q_<id>` con 0 GOOD, 1 SUSPECT o 2 INVALID. El contrato JSON sólo enumera las excepciones a GOOD.                                                 |
| 952–953             | Comprobación                           | CRC-16, polinomio 0x1021, registro inicial 0xFFFF, sin reflexión ni XOR final, sobre los octetos precedentes.                                                  |

El tamaño y los desplazamientos se calculan a partir del esquema. No se admiten valores no finitos, enteros no representables con exactitud en el cliente, identidades fuera de catálogo ni calidad desconocida. Las excursiones térmicas se **conservan**. Un límite operativo define una alarma y no el máximo que se admite al codificar.

La raíz del diccionario de telemetría es `/Austral6/TM`. Hay 290 entradas, sumando 138 valores, 138 estados de calidad y 14 campos de transporte, tiempo y control. El lector compara todos con el patrón de SOCL. Diecisiete canales numéricos tienen intervalos estáticos inclusivos. La valoración de límites de Yamcs y la calidad de la muestra son dimensiones distintas. Una sonda SUSPECT o INVALID no basta para verificar una recuperación, aunque Yamcs la sitúe dentro de límites.

## Límites técnicos y autoridad de mando

El [lanzador](../../integraciones/ingenieria/lector.py) reutiliza los artefactos locales y las [huellas verificadas de etapa 3](../../integraciones/yamcs/instancia/ensayar.py). Crea una carpeta temporal en G por consulta y una JVM privada Java 17 para el [adaptador](../../integraciones/ingenieria/Ingenieria.java). La [política local](../../integraciones/yamcs/instancia/local.policy) limita lectura, escritura y red. La biblioteca nativa de RocksDB procede de la distribución verificada y está dentro de la base de confianza. Los permisos de la JVM no aíslan el código nativo. Se admite una lectura concurrente por proceso, con 256 MiB de heap por JVM, dos procesadores visibles y 30 s de espera por proceso de compilación o lectura. Estos límites no representan el total de memoria física.

Se inicializa una instancia de **Yamcs 5.14.2** sin arrancar servicios de red ni enlaces. Se construye un procesador sin servicios de mando y se aplica el preprocesador genérico, la extracción XTCE y el verificador nativo de límites sobre cada paquete. SOCL compara los valores y resultados y resume las transiciones por generación y secuencia. Si hay discrepancia, el dictamen queda indisponible. La instancia se retira tras el cotejo. Las transiciones no se publican en la lista persistente de alarmas del servidor anterior.

La transición a mando nativo queda condicionada a un reemplazo exclusivo de la autoridad. La significación de Yamcs por sí sola no impone doble aprobación. Antes de transferir la cola habría que comprobar equivalencia de permisos y restricciones, responsables distintos para acciones críticas, cancelación, correlación con TM, persistencia de aprobaciones y prevención de doble ejecución después de reinicio. Un canal de mando paralelo impediría probar esa unicidad. En este perfil hay cero definiciones XTCE de mando y cero enlaces.

## Fuentes primarias y decisiones

- [CCSDS 133.0-B-2, `4.1.2 y 4.1.3](https://ccsds.org/Pubs/133x0b2e2.pdf#page=31) y [`4.1.3.5 y 4.1.4](https://ccsds.org/Pubs/133x0b2e2.pdf#page=36) fundamentan la cabecera y la longitud. El cuerpo, los tiempos, el APID, la CRC y las marcas de calidad son decisiones de este laboratorio. No hay tramas de canal, codificación de radio ni declaración de conformidad CCSDS.
- [Base de misión](https://docs.yamcs.org/yamcs-server-manual/mdb/), [cargador XTCE](https://docs.yamcs.org/yamcs-server-manual/mdb/loaders/xtce/) y [alarmas de Yamcs](https://docs.yamcs.org/yamcs-server-manual/mdb/alarm-definitions/) sustentan la interpretación del perfil. El [verificador de 5.14.2](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-core/src/main/java/org/yamcs/mdb/ParameterAlarmChecker.java) diferencia la comprobación del valor del servicio de alarmas.
- [Mando de Yamcs](https://docs.yamcs.org/yamcs-server-manual/tc/) y [procesamiento de órdenes](https://docs.yamcs.org/yamcs-server-manual/processors/command-processing/) distinguen autorización, colas, restricciones y verificadores. El centro mantiene su propia ejecución.
- [API pública de NASA Open MCT](https://github.com/nasa/openmct/blob/master/API.md) y [guía de uso, conductor de tiempo](https://nasa.github.io/openmct/static/files/Open_MCT_Users_Guide.pdf#page=22) sustentan el proveedor de telemetría y el reloj de misión. Las agrupaciones y la política de calidad son decisiones de SOCL.
