# Yamcs en el turno integrado

El puesto utiliza **Yamcs Server 5.14.2** y su interfaz oficial. La instancia `austral` y el procesador `realtime` permanecen abiertos durante el ejercicio. Cada ciclo de misión tiene su propio archivo. Un reinicio del mismo ciclo vuelve a abrir ese archivo. Cambiar de ciclo deja intacto el anterior.

La [auditoría del centro](arquitectura.md) identificó dos circuitos previos. El servidor de la escuela clásica empleaba otro diccionario. El [lector de ingeniería](../etapa6/ingenieria.md) comprobaba copias de paquetes en una JVM temporal. Ambos se conservan. La ruta del turno integrado funciona con un servidor continuo, desde la primera recepción hasta el cierre.

## Abrir el puesto

1. Ingresá a Meridiano con tu identidad del turno y segundo factor. Comprobá el ciclo y la conexión con Yamcs, incluida la cantidad pendiente de entrega. Para solicitar mandos se requiere la sesión de **Control de nave** vigente en Meridiano antes de entrar a Yamcs.
2. Abrí **Yamcs** desde el puesto. Seleccioná `austral` y `realtime` si el navegador muestra el selector de instancia. En **Telemetry → Parameter lists**, la descripción de cada lista incluye el ciclo. Si difiere del turno, cerrá la pestaña anterior y volvé a abrir desde Meridiano.
3. Consultá **05 Recepción en tierra** antes de interpretar el último valor. Contrastá `GND_LIVE`, `GND_STALE`, `GND_AGE_MS` y `GND_CONTACT`. Un valor de vuelo puede seguir en pantalla durante una interrupción.
4. Para investigar un intervalo usá **TM / TC → Intervalo de generación** en Meridiano y abrí **Yamcs · paquetes** o **Yamcs · sonda A**. El enlace lleva el intervalo de misión en UTC. El final aumenta 1 ms para incluir la muestra del extremo superior. En **Packets**, actualizá con la flecha circular, seleccioná la fila y usá **Extract**. La [guía oficial de telemetría](https://docs.yamcs.org/yamcs-server-manual/web-interface/telemetry/) explica esta consulta.

| Lista publicada                           | Lectura recomendada                                                                                                |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| 01 Estado de misión                       | Modo, energía, sondas, actitud, memoria, FDIR y tiempos en 12 canales.                                             |
| 02 Regulación térmica                     | Orden, consumo, actuación, aislamiento, temperaturas de las dos sondas y calidad para investigar una discrepancia. |
| 03 Verificación de TC                     | Secuencia, recuento de mandos, marcas de verificación de la computadora y carga útil, reconocimientos y modo.      |
| 04 Tiempo y enlace                        | Generación, recepción, registro civil, contador de cabecera, secuencia de nave y errores de comunicaciones.        |
| 05 Recepción en tierra                    | Doce indicadores derivados del reloj del centro y de entregas confirmadas.                                         |
| ADCS, COMMS, EPS, FDIR, OBC, PAYLOAD, TCS | Respectivamente 23, 17, 29, 16, 20, 15 y 18 parámetros. Cubren los 138 de vuelo.                                   |

La [MDB generada](../../integraciones/yamcs/avanzado/catalogo.py) y las [listas nativas](https://docs.yamcs.org/yamcs-http-api/parameter-lists/) se actualizan al arrancar. El origen son los mismos [parámetros y mandos de la nave](../../socl/avanzado/diccionario.py) que utiliza Control. El [cargador XTCE](https://docs.yamcs.org/yamcs-server-manual/mdb/loaders/xtce/) interpreta el archivo `etc/austral.xml` preparado localmente. El perfil de laboratorio carece de certificación de conformidad CCSDS o XTCE.

## De la recepción al archivo

```mermaid
flowchart LR
    R[Receptor Linux] -->|eco del paquete| C[Control]
    C -->|trama validada| B[Libro de misión]
    B -->|ordinal de entrega| T[Enlace Telemetria]
    T -->|tm_realtime| P[Procesador Yamcs]
    T -->|tm_realtime| A[XtceTmRecorder]
    C -->|reloj y contacto| G[Indicadores GND]
    G --> P
    P -->|proc_param| D[ParameterRecorder]
    P -->|límites XTCE| E[AlarmRecorder]
    A --> V[Archivo y reproducción]
    D --> V
```

El [distribuidor](../../socl/centro/red.py) entrega una copia de cada recepción consolidada. Si Yamcs se retrasa, quedan recepciones pendientes en el libro. Una parada del receptor terrestre, por el contrario, impide que se consoliden nuevas muestras. La generación a bordo y el reloj simulado pueden continuar durante ambas contingencias.

El [enlace de entrada](../../integraciones/yamcs/avanzado/Telemetria.java) recibe paquetes del [perfil experimental 6](../../integraciones/ingenieria/perfil.py) de 954 octetos, APID 43. Comprueba integridad del canal, cabecera, revisión y huella del diccionario. `GenericPacketPreprocessor` procesa el tiempo, la secuencia y el CRC. El flujo `tm_realtime` alimenta al procesador y a `XtceTmRecorder`. El [servicio de recuperación](https://docs.yamcs.org/yamcs-server-manual/services/instance/parameter-retrieval-service/) permite [reproducir el histórico](https://docs.yamcs.org/yamcs-http-api/stream-archive/list-parameter-history/) con `source=replay`.

### Cómo interpretar una fila

| Campo                        | Significado                                                                                                                                                                                                   |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `utc` y `generationTime`     | Instante de generación simulado en ms UNIX y su representación en Yamcs. Eje común con Open MCT.                                                                                                              |
| `received` y `receptionTime` | Instante de recepción simulado. Si la diferencia con la generación supera 5 s, se cuenta como tardía.                                                                                                         |
| `wall`                       | Instante civil del anfitrión al registrar la recepción en SOCL.                                                                                                                                               |
| `seq` y `count`              | Secuencia de origen completa y sus 14 bits inferiores. Se conservan los octetos recibidos.                                                                                                                    |
| `sequenceNumber` de Yamcs    | Ordinal de transporte desde 1, distinto por entrega en cada ciclo. Conserva paquetes reentregados con igual generación e igual `seq`. El histórico ordenado por generación puede intercalar entregas tardías. |
| `Q_<parámetro>`              | Calidad de la muestra según el modelo, `GOOD`, `SUSPECT` o `INVALID`. Este canal acompaña al valor. El indicador interno `ACQUIRED` de Yamcs únicamente confirma la adquisición de un dato.                   |

Los [límites de alarma](https://docs.yamcs.org/yamcs-server-manual/mdb/alarm-definitions/) del diccionario son rangos operacionales. Los valores fuera de límite se archivan. Contrastá las dos sondas y sus calidades antes de interpretar una alarma de temperatura. La alarma del procesador Yamcs y el estado FDIR simulado tienen historiales independientes.

### Diagnóstico de recepción

Los parámetros `GND_*` se producen en tierra y entran por `LocalParameterManager`. Se registran en `proc_param`. Una actualización de reloj no genera un paquete de vuelo. Los indicadores lógicos valen 1 cuando se cumple su condición y 0 en caso contrario.

| Indicadores                              | Lectura y decisión                                                                                                                                                                                                                                                                             |
| ---------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GND_LIVE`, `GND_NOW_MS`                 | Un pulso de Control con menos de 15 s civiles mantiene vigente el reloj simulado. Si falta, tratá el estado como desconocido y comprobá el distribuidor y el proceso de turno.                                                                                                                 |
| `GND_AGE_MS`, `GND_STALE`                | Edad respecto a la generación más reciente recibida. Vale −1 si falta la primera recepción. El dato se considera viejo si falta una muestra, la edad supera 15 s simulados o falta el pulso.                                                                                                   |
| `GND_CONTACT`, `GND_SERVICE`, `GND_LOSS` | Una pérdida prevista de contacto permite edad creciente con `LOSS=0`. Con pulso y contacto, una interrupción del servicio o telemetría vieja lleva `LOSS` a 1 y activa un límite de advertencia. Comprobá en Meridiano si hay estación utilizable y contrastá la [sonda de tierra](tierra.md). |
| `GND_COUNT`, `GND_DUPLICATES`            | Total de entregas y repeticiones de secuencia. Para detectar valores incompatibles de una misma secuencia usá el análisis del intervalo en Meridiano.                                                                                                                                          |
| `GND_GAPS`, `GND_ORDER`, `GND_LATE`      | Secuencias ausentes entre la menor y la mayor recibidas, secuencias nuevas inferiores a la máxima y entregas con más de 5 s de demora. Un hueco puede corresponder a LOS o cerrarse al llegar una muestra. La edad no retrocede a la generación del paquete demorado.                          |

Si cae la recepción, registrá la última secuencia válida y la estación. Verificá el estado del receptor y la conectividad en el aula. Tras recuperarlos, esperá una entrega nueva, comprobá el avance de `GND_COUNT`, la caída de `GND_AGE_MS` y el retorno a `GND_LOSS=0`. El historial puede seguir mostrando una alarma recuperada pendiente de reconocimiento.

## Solicitudes nativas y confirmación

El catálogo contiene 16 [mandos nativos de Yamcs](https://docs.yamcs.org/yamcs-server-manual/tc/). La [emisión](https://docs.yamcs.org/yamcs-http-api/commands/issue-command/) valida permisos, tipos, enumeraciones y rangos. El [enlace de salida](../../integraciones/yamcs/avanzado/Solicitud.java) sólo escribe solicitudes de catálogo para Control. El identificador de un producto debe comenzar por letra mayúscula y admitir hasta 12 caracteres con mayúsculas, dígitos, guion o subrayado. La prioridad se limita a 1–3. El [validador de vuelo](../../socl/avanzado/nave.py) comprueba de nuevo el esquema, las restricciones y el estado operacional.

| Cola nativa en orden de evaluación            | Mandos                                                                                                                                     | Liberación del simulador                                                                |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------- |
| `revision_independiente`, importancia crítica | `ADCS_WHEEL`, `COMMS_SELECT`, `OBC_REBOOT`, `PAY_DELETE`, `SYS_MODE`, `TCS_HEATER`                                                         | Dirección aprueba con otro sujeto en Meridiano. Control debe liberar después.           |
| `solicitudes`, resto del catálogo             | `ADCS_MODE`, `EPS_CHANNEL`, `FDIR_ACK`, `OBC_RESTART`, `PAY_ACQUIRE`, `PAY_DOWNLINK`, `PAY_STOP`, `SYS_QUERY`, `TCS_ISOLATE`, `TCS_SELECT` | Control intenta liberar al admitir la solicitud, sujeto a las comprobaciones del turno. |

Las dos [colas](../../integraciones/yamcs/avanzado/command-queue.yaml) están habilitadas para despachar al [flujo interno](https://docs.yamcs.org/yamcs-server-manual/processors/stream-tc-command-releaser/) `tc_solicitud`. La segunda firma y el enclavamiento de ejecución residen en [Control](../../socl/centro/turno.py). No hay enlace externo, terminal de radio ni intérprete de instrucciones arbitrarias.

1. Desde **Mando en Yamcs**, seleccioná por ejemplo `SYS_QUERY` sin argumentos. Confirmá una vez. En **Historial de TC** cotejá `EjercicioSOCL`, `SolicitudSOCL` y la cola. `Acknowledge_Sent` acredita el depósito local de la petición.
2. El turno comprueba la antigüedad de la petición, hasta 30 s civiles, la sesión de Meridiano, el sujeto y los permisos. La identidad proviene del usuario autenticado de Yamcs. La clave de correlación es el SHA-256 del `CommandId` nativo serializado. Se reentrega hasta el primer acuse y el libro evita tramitar dos veces la misma solicitud.
3. En Meridiano, buscá la orden con origen **Yamcs**. Contrastá su ID con los mensajes `Verifier_*` del historial nativo. Los mensajes incluyen el ID de SOCL, el instante T+ de misión y la razón. El reloj del historial de TC de Yamcs es civil.
4. Comprobá `Verifier_Verificado` y `CommandComplete_Status=OK` junto a la secuencia posterior y los efectos esperados. El recuento y la marca `OBC_TC_TAG` ayudan a distinguir ejecuciones. La recepción, la aceptación y la ejecución por sí solas son fases intermedias. Un rechazo, vencimiento, cancelación o interrupción produce cierre negativo. Ante respuesta incierta, conciliá ambos historiales antes de decidir una nueva emisión.

## Administración y límites

| Ámbito                                    | Yamcs             | Keycloak                     | Directorio bajo `.local/etapa7` |
| ----------------------------------------- | ----------------- | ---------------------------- | ------------------------------- |
| Turno del laboratorio                     | `127.0.0.8:18090` | `127.0.0.4:18082`            | `yamcs`                         |
| Aceptación integrada                      | `127.0.0.9:18090` | `127.0.0.5:18082` restaurado | `yamcs-ensayo`                  |
| [Piloto del transporte](yamcs-pruebas.md) | `127.0.0.9:18090` | `127.0.0.5:18082` restaurado | `verificacion-yamcs`            |

El arranque de [Centro7](../../socl/centro/__main__.py) prepara el servidor con el ZIP y el compilador verificados, Java 17 privado y una [política restringida](../../integraciones/yamcs/avanzado/instancia.py). El proceso se ejecuta en G con directorio de datos, caché y temporales propios. El piloto y la aceptación deben ejecutarse en momentos distintos. El enlace HTTP usa exclusivamente loopback. El aislamiento depende del usuario local de Windows, su directorio privado y la JVM. La política Java 17 tiene alcance limitado, en particular frente a código nativo de RocksDB.

La [autenticación OIDC](https://docs.yamcs.org/yamcs-server-manual/security/authmodules/openid/) asocia el sujeto UUID del realm con [permisos locales](../../integraciones/yamcs/avanzado/Identidad.java). Sólo se admite lectura con grupo de observación o grupo operativo del turno. El privilegio `Command` exige grupo operativo y habilitación del sujeto como `controller` en el turno. El enlace verifica de nuevo una autorización firmada de hasta cinco minutos que el puesto renueva durante la actividad y retira al cerrar la última sesión. Control vuelve a validar la sesión al tramitar cada pedido. Si cambian los permisos, reabrí la sesión oficial antes de evaluar los botones disponibles.

Los clientes de validación son exclusivos de una copia y se distinguen por el prefijo de ensayo. Las claves de cliente y de ciclo se guardan protegidas por DPAPI del usuario actual. El proceso recibe secretos por entrada estándar privada al iniciar. Los YAML usan marcadores de propiedad y un verificador PBKDF2 del monitor. El monitor técnico `monitor_socl` sólo tiene lectura y conserva sus tokens en memoria. Los mensajes de `data/<ciclo>/canal` llevan HMAC-SHA256 ligado al ciclo, ruta y contenido. Los datos de ejercicio y registros privados pueden incluir identificadores de sujetos. El HMAC verifica integridad y procedencia local, sin cifrar esos datos.

**Ante una interrupción del consumidor**, anotá ciclo, pendientes y última generación. Comprobá `.\scripts\Centro7.cmd estado` y el registro privado `yamcs.log`. El distribuidor vuelve a abrir la instancia si termina el proceso Java. Para una parada coordinada usá `.\scripts\Centro7.cmd detener` en el puesto normal o cerrá el aula desde su terminal. Antes de intervenir sobre archivos, esperá el cierre y preservá el libro, los datos y claves del servidor mediante el [respaldo frío del centro](respaldo.md). Preservá por separado el proveedor de identidad correspondiente.

No borres el cursor ni fusiones directorios de ciclos. Una clave ausente, una firma inválida o una entrega pendiente discordante requieren conciliación. Tras volver a iniciar, cotejá el total de entregas y los paquetes históricos. Un acuse del enlace confirma ingreso al flujo. La comprobación de persistencia se hace leyendo el archivo después de reiniciar.
