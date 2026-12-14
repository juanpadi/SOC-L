# Observación continua del segmento terrestre

Cada ejecución modular publica una muestra al iniciar el observador y apunta a una cadencia de **cinco segundos reales**. El simulador puede estar en pausa, a velocidad normal o acelerado. El productor funciona sin puertos adicionales y sin servicios externos. Los lectores sólo necesitan acceso de lectura a la carpeta del escenario.

## Cómo revisar una ejecución

Desde la raíz del proyecto en G, iniciá un escenario independiente. El ejemplo usa `etapa3`.

```powershell
.\Iniciar.cmd --escenario etapa3 --modular
```

En otra terminal, también en la raíz del proyecto, ejecutá el siguiente bloque para revisar el último corte sin iniciar sesión en la consola.

```powershell
$carpeta = '.local\observacion\etapa3'
$muestra = Get-Content -LiteralPath (Join-Path $carpeta 'metricas.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$muestra | Select-Object archive_id, run_id, sample_seq, observed_at, mission_ms
$muestra.values | Select-Object snapshot_valid, control_alive, nandu_alive, enlace_alive, clock_alive, motor_fault, link_expected, link_up, tm_age_s
[DateTimeOffset]::UtcNow.ToUnixTimeSeconds() - $muestra.values.heartbeat
```

La última expresión mide la antigüedad aproximada de la publicación en segundos del anfitrión. Repetí la lectura tras más de cinco segundos. En pausa, `sample_seq` debe avanzar y `mission_ms` puede permanecer igual. Al cerrar la consola, los archivos conservan su último contenido. Para saber si el productor sigue disponible, comprobá el tiempo de publicación y el avance de la secuencia.

## Contrato de archivos

El directorio `.local\observacion\<escenario>` contiene tres archivos UTF-8 con saltos LF. Se reemplaza cada archivo completo desde un temporal en el mismo volumen. El cambio es atómico por archivo. Los tres archivos pueden pertenecer a instantes consecutivos durante una actualización. Reabrilos por nombre en cada lectura.

| Archivo | Contenido y clave para deduplicar |
|---|---|
| `metricas.json` | Última muestra `socl.metrics.v1`. Usá `archive_id`, `run_id` y `sample_seq`. |
| `eventos.1.jsonl` | Bloque de eventos anterior, vacío al principio. Cada línea es un `socl.audit.v1`. |
| `eventos.jsonl` | Bloque activo de hasta 256 eventos. Usá `event_id` o la pareja `archive_id` y `seq`. |

El [contrato del lote puntual](../etapa2/exportacion.md) define los seudónimos y campos de evento. Ambos productores usan la misma proyección. El observador excluye nombres de cuenta, identificadores de sesión web, texto libre, contraseñas, claves y tramas completas. El identificador `run_id` es la referencia de ejecución del segmento modular. Un bloque reciente puede incluir eventos de ejecuciones anteriores de la misma misión.

1. Leé `eventos.1.jsonl` y después `eventos.jsonl`, en orden ascendente. Confirmá el último número procesado en el almacenamiento del consumidor. Conservá esa referencia entre reinicios. Procesá sólo secuencias posteriores del mismo origen.
2. Si el primer número nuevo supera en más de uno al último confirmado, registrá la diferencia como un hueco. Los archivos conservan entre 257 y 512 eventos una vez lleno el primer bloque. Un lector que queda atrasado puede perder eventos aunque el productor no haya omitido ninguno.
3. Para reconstruir un hueco, detené el escenario y generá un [lote completo](../etapa2/exportacion.md). Reconciliá por `event_id`. Al cambiar `archive_id` tratá la fuente como una serie independiente.
4. Para las métricas, un `run_id` nuevo inicia otra secuencia de muestras desde 1. Dentro de una ejecución, una secuencia repetida identifica la misma publicación. Un salto indica que el lector no observó cortes intermedios.

El [consumidor local](../../integraciones/conectores.py) compara la hora del productor con su reloj real. Considera vencida una muestra con más de 30 segundos y descarta fechas más de cinco segundos en el futuro. El vencimiento indica falta de datos recientes. Por sí solo no identifica qué proceso falló.

## Los dos relojes

`observed_at` está en UTC real con milisegundos y sufijo `Z`. `values.heartbeat` expresa ese instante en segundos Unix enteros. `mission_ms` es la UTC simulada en milisegundos Unix al cierre de la última operación confirmada. `exercise` vale `true`. Todos los campos de `values` son enteros no negativos, salvo las tasas, que son decimales no negativos.

| Campos de `values` | Cómo interpretarlos |
|---|---|
| `snapshot_valid`, `snapshot_age_s` | El valor 1 indica un corte utilizable. Si el motor está ocupado o falla la lectura, el indicador pasa a 0 y se conservan los datos del último corte válido, o ceros si todavía no lo hubo. La edad usa tiempo real monotónico desde ese corte. |
| `control_alive`, `nandu_alive`, `enlace_alive` | Estado observado del proceso de control y de los dos hijos. Un proceso vivo puede no responder. Si muere el control, su propio pulso deja de actualizarse. |
| `clock_alive`, `rate`, `motor_fault` | Estado del hilo del reloj, velocidad simulada guardada y presencia de un fallo que bloquea el motor. La pausa normal tiene `clock_alive=1` y `rate=0`. |
| `integrity_known`, `integrity_ok`, `integrity_age_s` | Resultado conocido, resultado satisfactorio y segundos reales desde la verificación completa registrada por el motor. El alcance se detalla más abajo. |
| `tm_total`, `tm_age_s`, `tm_received_delta` | Tramas archivadas, edad de la última recepción en segundos simulados y cantidad de tramas entre cortes válidos publicados. |
| `real_interval_ms`, `mission_interval_ms` | Tiempo real monotónico y avance simulado entre esos cortes. En la primera muestra o con un corte inválido ambos intervalos valen cero. |
| `tm_hz_real`, `tm_hz_mission` | Tramas recibidas divididas por los segundos de cada intervalo. El valor de referencia es cero cuando ese intervalo es cero. Un mando en pausa puede añadir una trama sin avanzar el reloj simulado. |
| `link_expected`, `link_up`, `link_unexpected_loss` | Cobertura prevista por la geometría, enlace registrado en el corte y discrepancia por falta de enlace durante cobertura prevista. |
| `los_total`, `alarm_active`, `alarms_total` | Cantidad de eventos `LOS`, presencia de alarma abierta y aperturas históricas. Un cambio entre estaciones puede originar una pérdida y una nueva adquisición en el mismo instante. |
| `events_total`, `counters_complete` | Cantidad de eventos confirmados y estado de los recuentos por tipo. Para reconstruir una bitácora extensa se procesan hasta 256 eventos por ciclo desde el comienzo. Hasta que el indicador sea 1, los totales por tipo son parciales. |
| `failed_logins_total`, `rejections_total`, `unknown_events_total` | Fallos de autenticación, acciones rechazadas y eventos sin tipo admitido. Las causas estructuradas de cada rechazo se consultan en los JSONL. |
| `command_failures_total`, `ipc_failures_total`, `processing_errors_total` | Eventos de verificación de mando fallida y de fallo entre procesos. El último campo suma ambos contadores. |
| `db_bytes`, `storage_free_bytes` | Tamaño lógico de SQLite por páginas y espacio libre medido en G. |
| `export_errors_total`, `events_pending`, `export_lag_s` | Errores detectados por el observador en esta ejecución, eventos posteriores a la última publicación de la bitácora y segundos reales desde el primer fallo de entrega aún pendiente. |
| `events_missed_total` | Eventos nuevos que quedaron fuera de ambas ventanas entre entregas del productor. El contador empieza en cero al abrir el observador. El lector verifica además su propia continuidad. |

Para ilustrar las tasas, si llegan 30 tramas en cinco segundos reales mientras la misión avanza 60 segundos, el lector verá 6 tramas/s reales y 0,5 tramas/s de misión. El mismo contador en pausa y sin nuevas recepciones produce ambas tasas en cero.

## Decisiones ante ausencia de datos

- **Pulso vencido.** Revisá el control, el observador, el disco y el lector. No interpretes el último `control_alive=1` como prueba de disponibilidad actual.
- **Pulso reciente y corte inválido.** Comprobá `integrity_known` y `integrity_ok` antes de interpretar el resto de la muestra. Si el archivo estaba ocupado, esperá el próximo ciclo. Una consulta SQLite fallida deja el resultado desconocido.
- **Fin de pase previsto.** Con `link_expected=0` y `link_up=0`, la edad simulada puede crecer y la tasa caer a cero. El observador conserva `link_unexpected_loss=0`. Si hay cobertura prevista y el enlace sigue ausente en cortes válidos sucesivos, revisá los procesos, las alarmas y la bitácora.
- **Fallo de integridad conocido.** Un resultado `integrity_known=1` junto a `integrity_ok=0` requiere preservar la evidencia y verificar el escenario detenido. El observador suspende las nuevas proyecciones de eventos hasta reiniciar. El control aplica sus propios procedimientos de bloqueo y recuperación.

## Alcance y límites

El [productor](../../socl/observacion.py) comparte proceso con el control. Su hilo intenta adquirir el bloqueo del archivo sin esperar, copia un conjunto acotado de filas confirmadas y suelta el bloqueo antes de analizar datos, calcular cobertura o escribir. Consulta SQLite con lecturas y usa un propagador privado con los mismos elementos y máscara del simulador. La comparación de cobertura es una comprobación interna del modelo.

En cada corte utilizable se cotejan el HMAC del punto de control, la última trama y las cabeceras de los eventos consultados. La comprobación completa de cadenas y cuentas pertenece al motor al abrir la misión o al ejecutar `VERIFY`. `integrity_ok=1` expresa una verificación registrada satisfactoria sin fallo conocido posterior en las comprobaciones disponibles. No garantiza que se haya vuelto a leer todo el archivo en ese instante. El lector de archivos carece de una interfaz de mando. El hilo interno comparte la frontera de confianza del proceso y los permisos de Windows.

Cada archivo publicado tiene un límite de 1 MiB. Los fallos de publicación se reintentan en el ciclo siguiente. Si falla la escritura de las propias métricas, el lector detecta la ausencia por antigüedad y el contador de errores se hace visible al recuperarse la escritura. El cierre interrumpe la espera periódica y espera al hilo hasta dos segundos. Un bloqueo del sistema de archivos puede retrasar la terminación efectiva. La salida no constituye un respaldo ni un registro inmutable.

Las [pruebas del observador](../../tests/test_observacion.py) usan exclusivamente misiones descartables en G. Cubren las tasas, pérdida prevista y discrepancia de enlace, caída del proceso de enlace, retención, lectura sin duplicados, archivos enlazados, fallos de escritura, integridad y bloqueo concurrente. La [prueba del exportador puntual](../../tests/test_exportar.py) verifica por separado el lote completo.
