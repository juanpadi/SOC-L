# Perfil de telemetría de ÑANDÚ-1 para lectura independiente

La etapa 3 reutiliza el [paquete experimental de 76 octetos](../etapa2/ccsds-yamcs.md) y añade una exportación reproducible, un [diccionario XTCE](../../integraciones/yamcs/socl.xml) y un [lector independiente en Python](../../socl/telemetria.py). La unidad de comparación es una recepción identificada por escenario y secuencia. La UTC puede repetirse en dos recepciones distintas.

## Exportar sin cambiar el archivo de misión

Detené la instancia del escenario. Desde PowerShell, en la raíz del proyecto en G, usá un nombre de lote nuevo. El ejemplo presupone que ya existe el escenario `etapa3`.

```powershell
.\Iniciar.cmd --escenario etapa3 --exportar-tm LOTE
```

El resultado queda en `.local\telemetria\LOTE`. Para repetir la exportación, elegí otro nombre. La herramienta verifica el archivo, recorre toda la tabla de TM por secuencia dentro de una transacción de lectura y contrasta los dos archivos temporales antes de publicar la carpeta. Si la muestra incluye `trace`, la huella del paquete reconstruido debe coincidir con `trace.packet_sha256`. El límite de 20.000 muestras de la consulta web no interviene.

| Archivo | Contenido |
|---|---|
| `telemetria.bin` | Paquetes concatenados, sin delimitadores. El paquete de secuencia `n` empieza en el octeto `76 × (n − 1)`, contando desde cero. |
| `referencia.jsonl` | Una línea UTF-8 con LF por muestra original del archivo, ordenada por `seq`, con las 19 magnitudes y atributos originales. Se excluye `trace`. El lector Java de Yamcs no necesita esta referencia para extraer los parámetros. |
| `manifiesto.json` | Versión, APID, longitud, cantidad, extremos de UTC y secuencia, pares consecutivos con la misma UTC, huella SHA-256 del XML y tamaños y huellas de los dos archivos. `archive_id` es el identificador seudónimo empleado también en la exportación de eventos. |

La misma misión detenida, el mismo nombre de escenario y el mismo diccionario producen archivos idénticos al cambiar el directorio de destino. Una misión recreada con otra clave cambia `archive_id` aunque reproduzca las lecturas. El manifiesto no incorpora fecha de pared, credenciales, bitácora, base SQLite ni clave. Las huellas permiten detectar discrepancias contra una referencia conservada. No autentican un lote que alguien pueda reemplazar junto con su manifiesto.

Para volver a contrastar un lote ya publicado, sin abrir la misión ni iniciar Yamcs, ejecutá desde la misma raíz lo siguiente.

```powershell
@'
from pathlib import Path
from socl.telemetria import verificar_lote

m = verificar_lote(Path(".local/telemetria/LOTE"))
print(m["tm_count"], m["same_utc_pairs"], m["files"]["telemetria.bin"]["sha256"])
'@ | .\.venv\Scripts\python.exe -B -
```

## Diccionario y origen de los datos

El sistema `/SOCL` declara un solo contenedor de telemetría, `/SOCL/TM`. Las 29 entradas usan posiciones absolutas en bits desde el comienzo del paquete, en orden de mayor a menor peso. El XML contiene los tipos, las unidades, las enumeraciones y las escalas. Cada `shortDescription` identifica el origen. El perfil expone `utc` como un entero de 64 bits para comparar directamente milisegundos Unix.

| Origen | Parámetros | Interpretación |
|---|---|---|
| Nave simulada | `mode`, `heater` | Enumeración 0 NOMINAL, 1 SAFE. Calefactor booleano en el bit de menor peso del octeto 25. |
| Nave simulada | `solar`, `load`, `battery`, `voltage`, `temp` | Los enteros de 32 bits con signo se multiplican por 1 W, 1 W, 0,0001 %, 0,0001 V y 0,001 degC respectivamente. |
| Reloj y recepción en tierra | `seq`, `utc`, `t`, `station` | Secuencia completa de 32 bits, UTC en ms, tiempo de misión en s y estación 1 COR, 2 USH o 3 CAN. |
| Geometría en tierra | `sunlit` | Iluminación calculada por el propagador y suministrada al modelo de nave. Indicador booleano de máscara `0x02` en el octeto 25. |
| Geometría en tierra | `lat`, `lon`, `alt_km`, `speed_kms` | Resolución de 0,00001 en deg, deg, km y km/s respectivamente. |
| Geometría en tierra | `el`, `az`, `range_km` | Resolución de 0,0001 en deg, deg y km respectivamente. |
| Datos del paquete | `version`, `type`, `secondary`, `apid`, `flags`, `count`, `length`, `profile`, `reserved`, `crc` | Los siete primeros campos componen la cabecera primaria. `count` es `seq % 16384`. Los tres últimos pertenecen al perfil local. |

La energía, la temperatura y el modo proceden del [modelo de la nave](../../socl/nandu.py). El [segmento de recepción](../../socl/enlace.py) agrega la geometría y la estación. Estos datos representan una observación sintética elaborada en tierra. No proceden de una transmisión de radio.

## Cómo se verifica la interpretación

El escritor usa `encode_tm`. El lector `PerfilXTCE` usa la biblioteca estándar, lee los tipos y entradas del XML y extrae los campos mediante desplazamientos y máscaras. Aplica el complemento a dos, las enumeraciones, los booleanos y la calibración lineal de cada canal. El contraste compara cada uno de los 19 valores y su tipo con la referencia del archivo. Comprueba también continuidad, UTC no decreciente, contador de 14 bits, campos fijos, CRC y cobertura exacta de 608 bits. Los errores impiden publicar el lote.

Las [siete pruebas de telemetría](../../tests/test_telemetria.py) pasaron en G con archivos temporales. Incluyen el vector independiente de TM 31 con el códec del emisor bloqueado, perturbaciones de escalas, etiquetas, posiciones y unidades, repetición de la exportación, corrupción, rechazo de sobrescritura y el [ejercicio de referencia](../../tests/test_referencia.py) con los procesos de la nave y el enlace. Para repetirlas con el entorno local preparado, ejecutá desde la raíz del proyecto lo siguiente.

```powershell
$env:TEMP = $env:TMP = $env:TMPDIR = "$PWD\.local\tmp"
$env:OPENBLAS_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_telemetria.py -v
```

**Patrón de comparación.** Desde una práctica nueva en pausa, ejecutá THM-01 hasta recuperar el modo nominal. Avanzá tres veces con **+60 s** antes de seleccionar **Próximo pase**. El orden de los avances afecta a la integración numérica. Este recorrido produce 180 lecturas entre las 15:00:00 y las 16:27:08 UTC del 12 de diciembre de 2026. Los pares 31/32, 62/63 y 93/94 comparten hora dentro de cada par. La trama 93 indica SAFE y la 94 NOMINAL a las 15:03:00 UTC. La trama 180 corresponde a Ushuaia.

| Archivo de referencia | Octetos | SHA-256 |
|---|---:|---|
| `telemetria.bin` | 13.680 | `ea15fbdff0a6e694108851b11e08dccd9dfb0e2c8b700c50cc35573d8f1e652d` |
| `referencia.jsonl` | 52.591 | `039e6c00e1f806f6287cd86a29081d042478f79ba926e2b2888fbe99418669d7` |

## Lectura con Yamcs y límites

La prueba con **Yamcs Packet Viewer 5.14.2** cargó el diccionario, los 29 parámetros y las 180 muestras. El [visor offline](https://docs.yamcs.org/yamcs-server-manual/programs/packet-viewer/) utiliza el [diccionario local](../../integraciones/yamcs/mdb.yaml) y el [formato SOCL](../../integraciones/yamcs/packet-viewer.yaml). Su [preprocesador genérico](https://docs.yamcs.org/yamcs-server-manual/links/packet-preprocessor/generic/) toma cuatro octetos de secuencia desde el desplazamiento 6 y ocho de tiempo desde el 10. El [ensayo Java](../../integraciones/yamcs/EnsayoViewer.java) recoge los valores del propio visor. Es importante distinguir la secuencia completa del contador corto y verificar por separado las unidades. La representación de la secuencia en un entero Java con signo requiere un ensayo adicional por encima de 2.147.483.647.

El perfil se basa en [OMG XTCE 1.2](https://www.omg.org/spec/XTCE/1.2/) y [CCSDS 660.0-B-2, apartados 6.1.2.1 a 6.1.2.3](https://ccsds.org/Pubs/660x0b2.pdf#page=25). El [cargador XTCE de Yamcs](https://docs.yamcs.org/yamcs-server-manual/mdb/loaders/xtce/) documenta diferencias con el estándar. Los [tipos de datos y calibradores](https://docs.yamcs.org/yamcs-server-manual/mdb/data-types/) permiten separar la codificación entera de los valores de ingeniería. El lector Python implementa únicamente este subconjunto de posiciones fijas y escalas decimales. Las pruebas validan el uso concreto del XML. No constituyen una validación integral del esquema XSD ni una certificación CCSDS.

Siguen vigentes los [límites del perfil SPP](../etapa2/ccsds-yamcs.md). El APID 42, el CRC de aplicación y las convenciones de los datos son locales. No hay cabecera secundaria, tráfico de telecomandos en XTCE, tramas de transferencia TM, sincronización de canal, radio ni garantía de interoperabilidad con otras misiones.
