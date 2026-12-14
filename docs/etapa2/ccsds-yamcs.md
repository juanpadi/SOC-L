# Paquete de telemetría de ÑANDÚ-1 y evaluación de Yamcs

**Decisión de la etapa 2 · 12 de diciembre de 2026.** Ensayar en memoria un único formato binario de 76 octetos por muestra de telemetría (TM). El perfil adopta la estructura de cabecera primaria de *Space Packet Protocol* (SPP) y define sus propios datos de usuario. Yamcs queda como posible lector futuro de copias sintéticas, sin acceso al motor. El alcance excluye instalar Yamcs o configurar enlaces externos. No se declara conformidad CCSDS ni interoperabilidad con otro sistema.

## Qué circula por el segmento experimental

Con `.\Iniciar.cmd --modular --escenario etapa2`, el [segmento local](../../socl/segmento.py) obtiene las lecturas de [ÑANDÚ-1](../../socl/nandu.py). El [enlace simulado](../../socl/enlace.py) elige, entre las tres estaciones, la de mayor elevación si alcanza la máscara de 10°. En contacto combina las lecturas con la geometría, la estación, el instante y la secuencia suministrados por el motor. Es un producto sintético de recepción. Contiene información de tierra que un instrumento a bordo no produciría por sí solo.

El proceso de enlace llama a `encode_tm` y transporta el resultado como texto hexadecimal dentro del mensaje local. El control recupera los octetos, ejecuta `decode_tm` y compara la muestra con la esperada antes de archivarla. Entre contactos no hay paquete. El motor conserva la última TM y sigue avanzando la simulación.

El [códec](../../socl/paquete.py) sólo opera sobre objetos en memoria. No abre archivos, conexiones ni puertos. El identificador de ejecución, el paso y el SHA-256 del paquete se agregan después de la validación en `trace`. Para reproducir los octetos de una fila modular ya archivada, hay que excluir esa extensión de una **copia** de la fila. Ni el texto hexadecimal ni los metadatos del transporte forman parte de los 76 octetos.

## Estándares consultados y límites

| Fuente primaria | Qué especifica y qué se aplica |
|---|---|
| [CCSDS 133.0-B-2, Space Packet Protocol](https://ccsds.org/Pubs/133x0b2e2.pdf#page=7), junio de 2020, cambios editoriales de octubre de 2020 y septiembre de 2024 | Las [figuras 4-1 y 4-2, §§4.1.2–4.1.3](https://ccsds.org/Pubs/133x0b2e2.pdf#page=31) distinguen cabecera primaria de seis octetos y campo de datos de 1 a 65.536 octetos. Se implementa un único tamaño, APID y tipo. Los [§§4.1.4.1–4.1.4.3](https://ccsds.org/Pubs/133x0b2e2.pdf#page=36) permiten datos de usuario sin cabecera secundaria. Se excluyen las primitivas de servicio y la gestión completa de rutas SPP. |
| [CCSDS 132.0-B-3, TM Space Data Link Protocol](https://ccsds.org/Pubs/132x0b3.pdf#page=32), octubre de 2021 | El §3.2.2 distingue el paquete que emplea el servicio de canal virtual. Los [§§4.1.1–4.1.2](https://ccsds.org/Pubs/132x0b3.pdf#page=60) definen la trama de transferencia y el [§4.2.2](https://ccsds.org/Pubs/132x0b3.pdf#page=75) cómo distribuir paquetes en tramas. En SOCL, la palabra *trama* de la consola designa una muestra recibida. Aquí no se generan tramas TM, identificadores de vehículo o canal virtual, contadores de trama ni punteros al primer paquete. |
| [CCSDS 131.0-B-6, TM Synchronization and Channel Coding](https://ccsds.org/view/bluebooks/entry/4803/), abril de 2026, corrección editorial de mayo de 2026 | El [§2.2](https://ccsds.org/wp-content/uploads/gravity_forms/5-448e85c647331d9cbaf66c096458bdd5/2026/06/131x0b6ec1.pdf?gv-iframe=true#page=20) identifica funciones de sincronización, validación y codificación de canal. Quedan fuera de este ensayo, al igual que la radio y el procesamiento de señales. |
| [CCSDS 301.0-B-4, Time Code Formats](https://ccsds.org/Pubs/301x0b4e1.pdf#page=15), noviembre de 2010, cambio editorial de febrero de 2014 | Los §§3.2 y 3.3 especifican CUC y CDS. SOCL conserva milisegundos Unix en datos de usuario. No usa un código CCSDS de tiempo ni el campo temporal de una cabecera secundaria. |
| [CCSDS 660.0-B-2, XML Telemetric and Command Exchange 1.2](https://ccsds.org/Pubs/660x0b2.pdf#page=25), febrero de 2020 | Los §§6.1.2.1–6.1.2.3 describen tipos, parámetros y contenedores de secuencia. Servirían para intercambiar el diccionario de TM con un lector independiente. Esta entrega documenta el diccionario en la tabla siguiente. No incluye una base XTCE validada. |

## Contrato binario de SOCL

Los desplazamientos comienzan en cero, desde el primer octeto de la cabecera. Las palabras se escriben en orden de mayor a menor peso, sin relleno. El bit 0 de la cabecera se lee a la izquierda según el [§1.6.3 de SPP](https://ccsds.org/Pubs/133x0b2e2.pdf#page=14).

### Cabecera primaria de seis octetos

| Bits | Campo | Decisión para el perfil de TM |
|---|---|---|
| 0–2 | Versión | `000`, según [§4.1.3.2](https://ccsds.org/Pubs/133x0b2e2.pdf#page=32). |
| 3 y 4 | Tipo y presencia de cabecera secundaria | Ambos a cero. Sólo telemetría, sin secundaria, según [§§4.1.3.3.2–4.1.3.3.3](https://ccsds.org/Pubs/133x0b2e2.pdf#page=33). |
| 5–15 | Identificador de proceso de aplicación (APID) | `42` es una elección local. Se rechazan otros identificadores, incluido `2047`, reservado a paquetes de relleno en [§4.1.3.3.4.4](https://ccsds.org/Pubs/133x0b2e2.pdf#page=34). |
| 16–17 | Indicadores de secuencia | `11` indica una muestra sin segmentar. |
| 18–31 | Contador por APID | `seq % 16384`. Al pasar de 16.383 a 16.384, el campo vuelve a 0. Los [§§4.1.3.4.2–4.1.3.4.3](https://ccsds.org/Pubs/133x0b2e2.pdf#page=35) describen indicadores y continuidad. El motor proporciona la secuencia. El códec valida la correspondencia dentro del paquete, sin mantener estado entre llamadas. |
| 32–47 | Longitud de datos | `70 − 1 = 69`, palabra `0x0045` según [§4.1.3.5](https://ccsds.org/Pubs/133x0b2e2.pdf#page=36). El tamaño total se recupera como `6 + 69 + 1 = 76`. |

### Datos de usuario de 70 octetos, revisión 1

El perfil emplea enteros sin signo (`u`) y enteros con signo en complemento a dos (`i`). El número indica bits. Para las magnitudes en punto fijo, dividí el entero leído por el factor de la tabla. Los límites son inclusivos y pertenecen al formato local. Las alarmas y las autorizaciones siguen bajo control del motor.

| Octetos | Campo | Formato | Factor o significado | Rango admitido |
|---:|---|---|---|---|
| 6–9 | `seq` | u32 | Secuencia completa de TM del escenario | 1 a 4.294.967.295 |
| 10–17 | `utc` | u64 | Milisegundos Unix de misión | `1797087600000 + 1000 × t` |
| 18–21 | `t` | u32 | Segundos desde el 12/12/2026 a las 15:00:00 UTC | 0 a 2.592.000 |
| 22 | Revisión | u8 | Contrato de datos de usuario | 1 |
| 23 | `station` | u8 | 1 COR, 2 USH, 3 CAN | 1 a 3 |
| 24 | `mode` | u8 | 0 NOMINAL, 1 SAFE | 0 o 1 |
| 25 | `heater` y `sunlit` | u8 | Máscaras `0x01` y `0x02`. Los demás bits deben ser cero. | 0 a 3 |
| 26–29 | `solar` | i32 | 1 | 0 a 100 W |
| 30–33 | `load` | i32 | 1 | 0 a 100 W |
| 34–37 | `battery` | i32 | 10.000 | 0 a 100 % |
| 38–41 | `voltage` | i32 | 10.000 | 0 a 20 V |
| 42–45 | `temp` | i32 | 1.000 | −100 a 150 °C |
| 46–49 | `lat` | i32 | 100.000 | −90 a 90° |
| 50–53 | `lon` | i32 | 100.000 | −180 a 180° |
| 54–57 | `alt_km` | i32 | 100.000 | 0,00001 a 2.000 km |
| 58–61 | `speed_kms` | i32 | 100.000 | 0,00001 a 20 km/s |
| 62–65 | `el` | i32 | 10.000 | 10 a 90° |
| 66–69 | `az` | i32 | 10.000 | 0 a 360° por redondeo |
| 70–73 | `range_km` | i32 | 10.000 | 0,0001 a 10.000 km |
| 74–75 | CRC local | u16 | Calculado sobre los octetos 0–73 | Verificación exacta |

El CRC-16 usa el polinomio `0x1021`, inicio `0xFFFF`, sin reflexión ni XOR final. El control sobre ASCII `123456789` da `0x29B1`. Es una decisión del perfil de aplicación. Detecta errores accidentales y carece de autenticación. El [campo de control de error de una trama TM, §4.1.6](https://ccsds.org/Pubs/132x0b3.pdf#page=71), pertenece a otra unidad de datos. Los mecanismos de integridad del transporte local y del archivo se aplican por separado.

### Uso y comprobación

```python
from hashlib import sha256
from socl.paquete import encode_tm, decode_tm

def comprobar_fila_modular(fila):
    tm = fila.copy()
    trace = tm.pop("trace")
    raw = encode_tm(tm)
    return decode_tm(raw) == tm and sha256(raw).hexdigest() == trace["packet_sha256"]
```

`encode_tm` exige un `dict` con los 19 campos de la muestra. Rechaza valores no finitos, precisión excedente, tipos incorrectos y extensiones desconocidas. `decode_tm` exige un único objeto `bytes` de 76 octetos. Ambos informan incompatibilidades con `PacketError`, subtipo de `ValueError`. Los enteros escalados conservan los valores de las lecturas publicadas y normalizan el cero con signo. Verificar la huella de una fila sirve para reproducir el intercambio. La comprobación de autenticidad del archivo requiere su propio procedimiento.

**Vector independiente de la TM 31.** Instante T+60 s, Córdoba, modo nominal, 27,454 °C y batería al 76,3931 %. El contador es 31 y la segunda palabra vale `0xC01F`. La huella SHA-256 de los 76 octetos es `94623edb530fb9b52cec90488ed898d158053a17b54c2a83c169ffddf80315f3`.

```text
002a c01f 0045 0000001f 000001a26ac587e0 0000003c 01 01 00 02
0000002e 00000018 000ba81b 0002621d 00006b3e ffca4e8c ff9c80a5
0359a07a 000b9121 000788bc 001d57c5 006db9c2 e208
```

La muestra de referencia proviene de una misión sintética descartable. Se calcularon las palabras por separado con el contrato anterior. Las [pruebas](../../tests/test_paquete.py) comparan ambos sentidos contra ese literal y calculan el CRC bit a bit por otra vía. Pasaron las nueve pruebas locales, incluidos los 608 cambios individuales de bit, errores de estructura con CRC recalculado, truncamientos, valores extremos y vuelta del contador. La prueba del formato se repite en PowerShell desde la raíz preparada en G, sin iniciar la consola.

```powershell
$env:TEMP = $env:TMP = $env:TMPDIR = "$PWD\.local\tmp"
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_paquete.py -v
```

## Yamcs como lector futuro de copias sintéticas

La primera comparación propuesta usa [Packet Viewer en modo offline](https://docs.yamcs.org/yamcs-server-manual/programs/packet-viewer/) y un diccionario local de telemetría. El programa admite archivos de paquetes concatenados sin conectarse a un servidor. La referencia de implementación consultada es [Yamcs 5.14.2, del 30/11/2026](https://docs.yamcs.org/yamcs-relnotes/). Este diseño queda pendiente de una prueba independiente.

1. **Separar el material de ensayo.** Para una prueba futura, preparar en G un lote cerrado por escenario con bytes de paquetes ya verificados. El lector recibiría exclusivamente una copia de solo lectura del lote y el diccionario, sin claves, cuentas, archivos SQLite, directorios de misión ni acceso a la API de SOCL. Conservar por separado el identificador del lote, la cantidad de muestras, las secuencias, el intervalo UTC y las huellas. El lector no controla el reloj, los mandos ni el reconocimiento de alarmas.
2. **Delimitar y describir los datos.** [CcsdsPacketInputStream](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-core/src/main/java/org/yamcs/tctm/CcsdsPacketInputStream.java) lee la cabecera y calcula el tamaño. Fijar un máximo de 76 y exigir además tamaño exacto, APID 42 y revisión 1 en la verificación previa. El [cargador XTCE](https://docs.yamcs.org/yamcs-server-manual/mdb/loaders/xtce/) admite definiciones de telemetría con limitaciones documentadas. El futuro diccionario necesitaría un contenedor base, criterios de selección, tipos, escalas, unidades y enumeraciones de esta tabla. Excluir definiciones de mando.
3. **Conservar la hora simulada.** El [preprocesador genérico](https://docs.yamcs.org/yamcs-server-manual/links/packet-preprocessor/generic/) permite proponer `timestampOffset=10`, `timeEncoding` con tipo `FIXED`, época `UNIX`, tamaño 8 y multiplicador 1, `seqCountOffset=6` y `BIG_ENDIAN`. La opción de CRC se escribe literalmente `CRC-16-CCIIT` en el [código de Yamcs](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-core/src/main/java/org/yamcs/tctm/AbstractPacketPreprocessor.java#L284), con [polinomio e inicio coincidentes](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-core/src/main/java/org/yamcs/tctm/ccsds/error/CrcCciitCalculator.java). Validar esos ajustes contra el vector antes de interpretar un lote. El [preprocesador de esa versión](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-core/src/main/java/org/yamcs/tctm/GenericPacketPreprocessor.java) lee la secuencia en un entero Java con signo. Para una primera comparación, limitar el lote a `seq ≤ 2147483647` y ensayar aparte el tratamiento del bit superior.
4. **Evitar colisiones.** El [archivo de paquetes de Yamcs](https://docs.yamcs.org/yamcs-server-manual/links/packet-preprocessor/) trata como duplicados los mismos pares de hora de generación y secuencia. Mantener independientes los escenarios que repiten la misma época. Comprobar que TM 93 y 94, con idéntica UTC, conserven ambos estados tras la recuperación térmica. Revisar también el paso 16.383 → 16.384, el hueco de recepción, las estaciones y la ausencia de muestras inventadas.

Un servidor Yamcs agregaría riesgos innecesarios para esta comparación. El [enlace de lectura periódica de archivos](https://docs.yamcs.org/yamcs-server-manual/links/file-polling-tm-data-link/) borra los ficheros importados por defecto y puede reimportarlos al desactivar el borrado. Por ese motivo se descarta apuntarlo al directorio de SOCL. Si más adelante se evalúa un servidor aislado, exigir [autenticación explícita](https://docs.yamcs.org/yamcs-server-manual/security/configuration/), limitar los [privilegios de objeto](https://docs.yamcs.org/yamcs-server-manual/security/object-privileges/) a `ReadPacket` y `ReadParameter` para el subconjunto sintético, y excluir enlaces de telecomando, permisos de escritura y administración. Una diferencia de valor, unidad, hora, secuencia o huella debe interrumpir la comparación. El archivo de SOCL sigue siendo la referencia.
