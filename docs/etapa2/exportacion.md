# Exportación local de eventos y métricas

SOCL genera un lote para revisar un ejercicio detenido. La exportación lee la misión local, escribe en G y termina. Funciona sin servidor web, agentes, red ni dependencias nuevas. Wazuh y Zabbix son destinos futuros. Las pruebas de esta etapa cubren el lote y su publicación.

## Generar y comprobar un lote

Cerrá la consola del escenario que vas a revisar. Desde la raíz del proyecto en PowerShell, si ya existe el escenario `etapa2`, ejecutá lo siguiente.

```powershell
.\Iniciar.cmd --escenario etapa2 --exportar turno-01
```

La salida queda en `.local\exportaciones\turno-01`. Si omitís `--escenario` se usa la misión principal. El destino debe ser nuevo, también si está vacío. Para repetir el ejercicio elegí otro nombre de lote.

| Archivo | Esquema | Contenido |
|---|---|---|
| `eventos.jsonl` | `socl.audit.v1` | Un objeto JSON por evento, desde la secuencia 1 hasta la última confirmada. Incluye eventos anteriores a las 2.000 entradas del visor. |
| `metricas.json` | `socl.metrics.v1` | Una muestra de salud y contadores acumulados hasta el corte. |
| `manifiesto.json` | `socl.export.v1` | Identificador de origen, tiempos del corte, cantidades de eventos y tramas, longitud en bytes y SHA-256 de ambos archivos. |

Los tres archivos usan UTF-8 sin BOM y líneas terminadas en LF. Para detectar errores de copia, comprobá los bytes originales antes de abrirlos en un editor que pueda cambiar la codificación o los saltos de línea.

```powershell
$lote = '.local\exportaciones\turno-01'
$manifiesto = Get-Content -LiteralPath (Join-Path $lote 'manifiesto.json') -Raw -Encoding UTF8 | ConvertFrom-Json
if ($manifiesto.schema -ne 'socl.export.v1') { throw 'Versión de lote desconocida' }
foreach ($nombre in 'eventos.jsonl', 'metricas.json') {
    $archivo = Get-Item -LiteralPath (Join-Path $lote $nombre)
    $esperado = $manifiesto.files.$nombre
    $sha = [Security.Cryptography.SHA256]::Create()
    $flujo = $archivo.OpenRead()
    try {
        $huella = [BitConverter]::ToString($sha.ComputeHash($flujo)).Replace('-', '')
    } finally {
        $flujo.Dispose()
        $sha.Dispose()
    }
    if ($huella -ne $esperado.sha256 -or $archivo.Length -ne $esperado.bytes) {
        throw "Revisá la copia de $nombre"
    }
}
$lineas = Get-Content -LiteralPath (Join-Path $lote 'eventos.jsonl') -Encoding UTF8 | Measure-Object
if ($lineas.Count -ne $manifiesto.event_count) { throw 'Faltan o sobran eventos' }
$manifiesto | Select-Object archive_id, observed_at, event_count, tm_count
```

Estas huellas detectan diferencias respecto del manifiesto. Una persona que pueda modificar también el manifiesto podría recalcularlas. Para conservar evidencia, guardá una referencia independiente en un medio controlado. El lote carece de la clave, las cuentas y el archivo de telemetría necesarios para recuperar una misión. Usá `--respaldo` para ese fin.

## Cómo interpretar un evento

Ejemplo ficticio de una denegación por rol en un ejercicio.

```json
{"schema":"socl.audit.v1","archive_id":"11111111111111111111111111111111","event_id":"11111111111111111111111111111111/42","seq":42,"observed_at":"2026-12-12T18:03:09Z","mission_ms":1797087660000,"exercise":true,"actor_ref":"22222222222222222222222222222222","kind":"RECHAZO","category":"action","outcome":"denied","reason":"role","severity":"warn"}
```

- `observed_at` es la UTC real del registro. En el manifiesto y las métricas indica cuándo terminó la verificación del origen. `mission_ms` mide milisegundos Unix del reloj simulado. En el ejemplo equivale al 12 de diciembre de 2026 a las 15:01:00 UTC. Varios eventos pueden compartir ambos tiempos. `seq` fija el orden.
- `exercise` siempre vale `true`. `kind` distingue el tipo original admitido, `category` agrupa eventos y `outcome` identifica el resultado. `severity` conserva `info`, `warn` o `critical`. Un tipo desconocido se representa como `UNKNOWN` con categoría y resultado `unknown`. Una severidad desconocida también se marca como `unknown`.
- `RECHAZO` admite `reason` con valores `role`, `revision`, `catalog`, `no_contact`, `interlock`, `stopped` o `csrf`. Si el registro histórico carece de un código admitido, devuelve `unknown`. Se distingue así una denegación por rol de una orden fuera de contacto. `ACCESO FALLIDO` pertenece a `authentication`.
- Cuando existen, `run_id` identifica la ejecución con 32 dígitos hexadecimales, `tc_id` identifica la orden con `C` y al menos cinco dígitos, y `tm_seq` contiene la secuencia positiva de la trama de verificación. Los campos opcionales inválidos se omiten. El exportador nunca reconstruye esos valores a partir del texto libre. `SEGMENTO` identifica el inicio de procesos y `FALLO IPC` un fallo de comunicación entre procesos.
- `archive_id` y `actor_ref` son seudónimos de 128 bits derivados con HMAC-SHA256, dominios separados y el nombre de escenario normalizado a minúsculas. El alias del actor está vinculado al origen. Quedan fuera los nombres de usuario y escenario, `detail`, el padrón, las credenciales, las etiquetas internas y las tramas completas. Los alias permiten correlación, por lo que conviene proteger el lote.

Cada exportación vuelve a incluir los eventos previos. Antes de acumular resultados, descartá duplicados por `event_id`, que combina `archive_id` y `seq`. La misma misión bajo otro nombre de escenario produce identificadores distintos. Conservá nombres separados para ramas restauradas. Reutilizar la misma clave y el mismo nombre tras retroceder a una copia anterior puede repetir identificadores de secuencias divergentes.

## Qué mide la instantánea

`metricas.json` contiene `archive_id`, `exercise`, `observed_at`, `mission_ms` y un objeto `values` con enteros. Estas rutas permiten preparar ítems dependientes en Zabbix.

| Ruta JSONPath bajo `$.values` | Unidad e interpretación |
|---|---|
| `integrity_ok` | Vale 1 cuando se publica un lote verificado. Si la verificación falla se interrumpe la exportación. La ausencia de lote deja el estado desconocido. |
| `db_bytes` y `storage_free_bytes` | Tamaño lógico SQLite por páginas y bytes libres en G durante la exportación. |
| `events_total` y `tm_total` | Recuentos de la bitácora y de las tramas recibidas hasta el corte. Corresponden a `event_count` y `tm_count` del manifiesto. |
| `failed_logins_total` y `rejections_total` | Eventos `ACCESO FALLIDO` y `RECHAZO`, respectivamente. |
| `command_failures_total` e `ipc_failures_total` | Eventos `TC FALLIDO` y `FALLO IPC`. |
| `unknown_events_total` | Eventos cuyo tipo aún no figura en la lista admitida. |
| `link_up` y `alarm_active` | 1 si había enlace o alarma abierta, respectivamente. En caso contrario, 0. |
| `tm_age_s` | Segundos simulados desde la última trama recibida. Una pérdida prevista de contacto aumenta la edad aunque el archivo esté íntegro. |

Los totales acumulan toda la historia del origen. Para calcular incrementos, compará cortes consecutivos del mismo origen y revisá posibles restauraciones. El lote puntual no demuestra disponibilidad continua, latencia de la red ni pérdida de telemetría.

## Ensayos futuros con los consumidores

**Wazuh.** En un entorno de ensayo aislado, entregá únicamente una copia de los eventos. Probá una línea con [wazuh-logtest](https://documentation.wazuh.com/current/user-manual/ruleset/testing.html) y contrastá los campos extraídos con el JSON original. El [decodificador JSON](https://documentation.wazuh.com/current/user-manual/ruleset/decoders/json-decoder.html) admite objetos y campos simples, con restricciones para arreglos de objetos. La entrada [localfile con log_format json](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/localfile.html) espera un objeto por línea. Revisá `only-future-events` y la posición del lector antes de reproducir un lote cerrado. Como control, compará `role` con `no_contact` y contabilizá una segunda lectura del mismo `event_id` una sola vez. Una alarma térmica describe un estado operativo. Investigarla como incidente de seguridad requiere indicios adicionales.

**Zabbix.** Un importador futuro podría entregar el objeto completo a un [ítem maestro de tipo trapper](https://www.zabbix.com/documentation/7.0/en/manual/config/items/itemtypes/trapper), limitado al origen autorizado. Creá [ítems dependientes](https://www.zabbix.com/documentation/7.0/en/manual/config/items/itemtypes/dependent_items) con preprocesamiento [JSONPath](https://www.zabbix.com/documentation/7.0/en/manual/config/items/preprocessing/jsonpath_functionality), por ejemplo `$.values.tm_age_s` y `$.values.link_up`. Contrastá una muestra en contacto con otra tras la pérdida de señal y verificá los valores contra el lote. El servidor de observación sólo necesita la proyección. Mantené la base, la clave y la interfaz de mando fuera de esa integración.

## Publicación y pruebas

El [exportador](../../socl/exportar.py) trabaja con el bloqueo exclusivo que mantiene el lanzador. Revalida el archivo y recorre la bitácora en una sola transacción de lectura. Escribe y sincroniza los tres archivos en una carpeta temporal hermana del destino. En Windows el cambio de nombre publica el conjunto completo y falla si otro proceso ocupó el nombre. Ante errores de escritura se descarta el temporal. Una interrupción abrupta del proceso puede dejar una carpeta `.socl-*` pendiente de revisión. Los consumidores deben abrir sólo el lote final solicitado.

Las [pruebas específicas](../../tests/test_exportar.py) usan misiones descartables en `.local\tmp`. Incluyen proyección de campos, seudónimos, pérdida de contacto, más de 2.000 eventos, recuentos y huellas, ausencia de cambios en SQLite, corrupción, transacción pendiente, fallo de escritura y una carrera por el destino. El [plan de monitoreo defensivo](../seguridad-futura.md) detalla los pasos posteriores.
