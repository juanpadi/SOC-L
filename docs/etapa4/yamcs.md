# Yamcs Mission Control Server · ÑANDÚ-1

La instancia persistente `socl` usa **Yamcs 5.14.2 para Windows x64** y su [interfaz web oficial](http://127.0.0.2:18090/). El procesador `realtime` interpreta las copias de la telemetría de SOCL. El archivo de paquetes, las alarmas y los eventos residen en RocksDB. El servidor puede seguir en ejecución al cerrar la consola. El arranque después de reiniciar Windows es explícito.

## Operación

Desde la raíz del proyecto preparado en G, con Java 17 disponible en `PATH`, abrí una terminal interactiva. La instalación inicial puede requerir Internet para obtener las dos dependencias verificadas. La operación posterior es local.

```powershell
.\Centro.cmd instalar yamcs
.\Centro.cmd iniciar yamcs
.\Centro.cmd estado yamcs
.\Centro.cmd credenciales yamcs
```

`iniciar yamcs` arranca sólo el servidor. Para recibir nuevos datos del escenario modular `etapa4` deben estar funcionando también la misión y el puente. El [lanzador general](../../Centro.cmd) coordina esos componentes. `Yamcs.cmd` sigue dedicado a Packet Viewer de la etapa anterior.

1. Ingresá en [Yamcs](http://127.0.0.2:18090/) con `consulta` y su clave propia. Elegí `socl` y el procesador `realtime`.
2. En **Links** comprobá `tm_socl`. En **Telemetry → Packets** seleccioná `/SOCL/TM`. La fecha corresponde al escenario. Una búsqueda de los últimos minutos de reloj real puede quedar vacía.
3. En **Telemetry → Parameters** elegí `/SOCL/temp`. Para inspeccionar el ejercicio canónico abrí el [gráfico de ingeniería](http://127.0.0.2:18090/telemetry/parameters/SOCL/temp/-/chart?c=socl__realtime&start=2026-12-12T14:59:30Z&stop=2026-12-12T15:06:30Z) o los [datos históricos](http://127.0.0.2:18090/telemetry/parameters/SOCL/temp/-/data?c=socl__realtime&interval=CUSTOM&customStart=2026-12-12T15:01:43Z&customStop=2026-12-12T15:02:08Z). En la tabla, las dos muestras de las 15:02:00 UTC se distinguen consultando también `/SOCL/seq`.
4. Revisá [Alarms → History](http://127.0.0.2:18090/alarms/history?c=socl__realtime&interval=CUSTOM&customStart=2026-12-12T14:59:30Z&customStop=2026-12-12T16:28:10Z). El intervalo completo del ejercicio va del 12 de diciembre de 2026 a las 15:00:00 UTC hasta las 16:27:08 UTC. El tiempo relativo que muestra Yamcs usa el reloj del anfitrión.

Para un diagnóstico de lectura, recuperación individual y cierre ordenado se pueden ejecutar por separado estas órdenes.

```powershell
.\.venv\Scripts\python.exe -B -m integraciones.yamcs.servidor probar
.\Centro.cmd recuperar yamcs
.\Centro.cmd detener yamcs
```

`probar` comprueba autenticación, estado del enlace, última recepción archivada, alarmas históricas disponibles y ausencia de mandos en la base de misión. `recuperar` detiene e inicia sobre los mismos datos. La JVM reconoce una petición de cierre para su propio PID y ejecuta el apagado normal. El bloqueo de archivo evita dos instancias sobre la misma raíz. Si el puerto está ocupado el arranque falla y deja el otro proceso intacto.

Después de reiniciar, el valor actual puede permanecer vacío hasta el próximo paquete. **Historical data** y el archivo de paquetes permiten consultar las muestras anteriores de inmediato. Si un componente está detenido, el puente puede reanudar desde la última secuencia confirmada cuando vuelva a disponer de las copias. No borres el archivo ni el cursor para forzar un reenvío.

## Recorrido de la telemetría

- El [puente](../../integraciones/laboratorio/puente.py) fija un único `archive_id`. En cada ciclo de unos cinco segundos contrasta el total de TM con la última secuencia leída directamente del archivo de Yamcs. Envía bloques de hasta 256 paquetes. La secuencia sólo se considera confirmada al leer el archivo. La ausencia prevista de nuevas muestras fuera de contacto puede coexistir con un enlace de importación saludable.
- [`entregar`](../../integraciones/yamcs/servidor/__init__.py) exige registros completos de 76 bytes, valida perfil, CRC y secuencias consecutivas, escribe un temporal y publica el archivo cerrado mediante un cambio de nombre en el mismo volumen. Una copia pendiente con igual nombre y distinto contenido provoca error. Yamcs sólo lee su bandeja `entrada`. El [enlace de archivos oficial](https://docs.yamcs.org/yamcs-server-manual/links/file-polling-tm-data-link/) elimina las copias importadas. La [implementación 5.14.2](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-core/src/main/java/org/yamcs/tctm/FilePollingTmDataLink.java#L130-L146) espera diez segundos al sondear la carpeta. Hay demora de ingesta y de confirmación.
- [`GenericPacketPreprocessor`](https://docs.yamcs.org/yamcs-server-manual/links/packet-preprocessor/generic/) lee la secuencia completa desde el byte 6 y el tiempo UNIX en milisegundos desde el 10, ambos en orden de red. El perfil de entrega acota `seq` a 2 147 483 647 porque el servidor usa un entero de 32 bits con signo para esa columna. Los paquetes inválidos se descartan. El CRC controla errores de transmisión y carece de autenticación criptográfica.
- El servidor utiliza una copia del [XTCE de la etapa 3](../../integraciones/yamcs/socl.xml) con 29 parámetros, un contenedor de TM y tres alarmas agregadas al instalar. Conserva la distinción entre parámetros de nave y valores de tierra del [perfil experimental](../etapa3/perfil.md). No se declara conformidad integral CCSDS.
- [XtceTmRecorder](https://docs.yamcs.org/yamcs-server-manual/services/instance/xtce-tm-recorder/) conserva las tramas por contenedor, hora de generación y secuencia. Dos secuencias con igual UTC permanecen separadas. Ese identificador carece de `archive_id` y dos escenarios podrían colisionar. Por eso el puente impide cambiar de origen. El último número recibido es un indicador de avance, no una auditoría de todas las secuencias intermedias.
- El [servicio de recuperación de parámetros](https://docs.yamcs.org/yamcs-server-manual/services/instance/parameter-retrieval-service/) y [ReplayServer](https://docs.yamcs.org/yamcs-server-manual/services/instance/replay-server/) reprocesan paquetes con el diccionario activo. Se verificó la consulta `GET /api/archive/socl/parameters/SOCL/seq?source=replay&limit=500&order=asc` y sus equivalentes para `temp` y `mode`. [La API de historial](https://docs.yamcs.org/yamcs-http-api/parameter-archive/list-parameter-history/) crea un procesador de reproducción separado. El registro de arranque indica que `ParameterArchive` está ausente. Se usa el archivo de TM como fuente y se evita una segunda copia de parámetros. Las consultas extensas requieren más CPU y una modificación futura del XTCE podría cambiar la interpretación.

## Alarmas y autoridad

| Parámetro | Advertencia | Crítica |
| --- | --- | --- |
| `/SOCL/mode` | `SAFE` | Sin nivel adicional |
| `/SOCL/temp` | Mayor que 38 °C | Desde 45 °C |
| `/SOCL/battery` | Menor que 35 % | Hasta 25 % inclusive |

Son reglas de observación de este laboratorio. El [registrador de alarmas](https://docs.yamcs.org/yamcs-server-manual/services/instance/alarm-recorder/) guarda la evolución. Una alarma puede volver a rango y seguir pendiente de reconocimiento en Yamcs. Reconocer un incidente en SOCL carece de efecto sobre ese indicador. Las cuentas de consulta tampoco pueden reconocer alarmas en Yamcs. Las acciones operativas corresponden exclusivamente a SOCL.

El [perfil de instancia](../../integraciones/yamcs/servidor/yamcs.socl.yaml) define un solo enlace de entrada y ningún flujo TC. El [lanzador Java](../../integraciones/yamcs/servidor/ServidorLocal.java) comprueba que la base de misión carezca de comandos, que no existan flujos de mando y que haya un único enlace. El ejecutor local de scripts se deshabilitó. El cliente Python admite únicamente GET locales, sin proxy, redirección ni cookies. El origen `127.0.0.2` separa las cookies de las de la consola de misión en `127.0.0.1`. HTTP carece de TLS y queda restringido a esta máquina. No debe publicarse mediante redirección de puertos.

El [módulo de autenticación YAML](https://docs.yamcs.org/yamcs-server-manual/security/authmodules/yaml/) exige clave. Las cuentas carecen de privilegios de superusuario. Los [roles](../../integraciones/yamcs/servidor/roles.yaml) limitan los [objetos legibles](https://docs.yamcs.org/yamcs-server-manual/security/object-privileges/) de `consulta` a los parámetros del sistema SOCL y su paquete, con consulta de enlaces, eventos, alarmas y diccionario. `estado_socl` sólo lee el enlace y los paquetes. En `etc/users.yaml` se guardan hashes PBKDF2 con sales propias. `acceso.json` contiene las claves aleatorias en claro para recuperación local y el secreto de firma. Protegé la carpeta del usuario de Windows. Sus archivos, datos y claves quedan bajo `.local` y se excluyen de la distribución.

La [política exclusiva de Java 17](../../integraciones/yamcs/servidor/servidor.policy) acota el acceso a la instalación, JRE, temporales y datos propios. En cada arranque se comprueban cuatro denegaciones mediante permisos abstractos, sin abrir archivos ni conexiones. Se prueban la lectura fuera del servidor, la lectura de `acceso.json`, la escritura de configuración y una conexión saliente. La escucha se fija en `yamcs.yaml` a `127.0.0.2:18090`. El ensayo aislado usa `127.0.0.2:18091`. Java avisa que Security Manager está obsoleto. Netty puede usar un identificador aleatorio al carecer de acceso a la dirección física. Antes de cambiar de versión de Java habrá que reevaluar esta política.

**Límite de aislamiento.** La cuenta de Windows es compartida. La política acota operaciones Java y la interfaz local aplica autorización. La biblioteca nativa `rocksdbjni.dll` ejecuta operaciones de almacenamiento en el mismo proceso mediante JNI, fuera del control completo del Security Manager. Un administrador o un proceso hostil con el mismo usuario de Windows podría modificar archivos locales. El inventario de huellas detecta modificaciones accidentales, no protege frente a quien también puede editar el inventario.

## Instalación, capacidad y recuperación

Todos los archivos del servicio se encuentran bajo `.local\etapa4\yamcs`. El instalador usa el [ZIP oficial de Yamcs 5.14.2](https://github.com/yamcs/yamcs/releases/tag/yamcs-5.14.2) y el [compilador Eclipse ECJ 3.38.0](https://repo.maven.apache.org/maven2/org/eclipse/jdt/ecj/3.38.0/). Reutiliza los artefactos disponibles de la etapa 3 y, si faltan, descarga las dependencias. Las huellas SHA-256 exigidas antes de cargar código son las siguientes.

| Archivo | SHA-256 |
| --- | --- |
| `yamcs-5.14.2-win64.zip` | `4c4dcead50cef685aa1c4c2830f912cf3fbab0c6cf7bd57c603e2e57edb471f0` |
| `ecj-3.38.0.jar` | `97c566b120009c203a2fc8b291f4a9adbc171cf1ccb70f06f6b4e1828c00ce8e` |

La instalación comprueba el conjunto y las huellas de bibliotecas, clases y configuración antes de cada arranque. Para regenerarlos, detené Yamcs, revisá los archivos extraños si los hubiera y ejecutá de nuevo `instalar yamcs` e `iniciar yamcs`. La reinstalación preserva `data`, las claves existentes y las copias pendientes. Con el servicio activo, `instalar` sólo valida la instalación. Ante daño de bases, detené el puente y la instancia antes de preservar el conjunto completo. Un reinicio normal se ensayó con datos persistentes. No se ensayó recuperación tras corrupción física de RocksDB.

La JVM usa un heap inicial de 64 MiB y máximo de 384 MiB con tres procesadores lógicos visibles. La memoria nativa y los búferes se contabilizan aparte. En la prueba persistente con 180 tramas se midieron 38,27 MiB en bibliotecas, 6,50 MiB en caché y 0,27 MiB en datos. Se conservan los paquetes del ejercicio sin purga automática. `yamcs.log` rota al iniciar si supera 4 MiB y mantiene una generación anterior. Puede superar ese tamaño mientras la instancia siga encendida. Conviene revisar el crecimiento de los datos y del registro antes de dejarla en marcha durante períodos largos.

## Evidencia de aceptación

| Ejecución | Resultado registrado |
| --- | --- |
| [Piloto del servidor](yamcs.json) | Dos entregas, corte caliente en la muestra 62, reinicio y consulta del archivo |
| [Servidor con origen persistente de SOCL](yamcs-persistente.json) | 180 paquetes antes y después de reinstalar y reiniciar. Misma huella, dos alarmas, ninguna orden, HTTP 401 para lectura anónima |
| [Ensayo reproducible con política](yamcs-politica.json) | Dos arranques protegidos, dos alarmas activas en la muestra 62, tres tiempos repetidos y 540 valores históricos contrastados |

La concatenación de los paquetes recuperados en orden ascendente produjo `ea15fbdff0a6e694108851b11e08dccd9dfb0e2c8b700c50cc35573d8f1e652d`, la huella del ejercicio canónico de la etapa 3. La temperatura de la muestra 62 fue 41,133 °C en `SAFE`. La última muestra indicó 29,669 °C en `NOMINAL`. Se compararon valores y marcas de generación de las tres series. La tolerancia numérica de temperatura fue inferior a 10⁻⁹ °C.

Las capturas corresponden al cliente oficial de Yamcs con el usuario `consulta`. La [alarma activa del piloto](yamcs-alarma.png) se obtuvo al pausar la entrega. En la instancia persistente, después de reiniciar, se verificaron el [historial de alarmas](yamcs-historial.png), la [tabla con UTC repetido](yamcs-reproduccion.png) y la evolución térmica.

![Gráfico de temperatura de ÑANDÚ-1 en el cliente oficial de Yamcs](yamcs-parametros.png)

Para repetir el ensayo desde la raíz en G, con el entorno Python ya instalado, ejecutá las siguientes órdenes en una terminal PowerShell. El segundo comando de prueba crea una misión sintética independiente y una instancia bajo `.local\etapa4\yamcs\ensayos`, vuelve a generar las 180 tramas, procesa dos lotes, reinicia, contrasta resultados y elimina el directorio temporal. No requiere detener la instancia persistente.

```powershell
$env:TEMP = $env:TMP = $env:TMPDIR = "$PWD\.local\etapa4\yamcs\tmp"
$env:OPENBLAS_NUM_THREADS = "1"
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe -B -m unittest tests.test_servidor_yamcs -v
.\.venv\Scripts\python.exe -B -m integraciones.yamcs.servidor.aceptacion
```
