# Ensayo de una instancia local de Yamcs

**Resultado del 12 de diciembre de 2026.** Una instancia real de Yamcs 5.14.2, inicializada en una JVM 17 temporal, recibió **180 paquetes** en el flujo local `tm_lote`. Un suscriptor extrajo 29 parámetros por paquete con el diccionario de la instancia. El SHA-256 calculado sobre los paquetes que recibió el suscriptor coincidió con el del [lote sintético de referencia](perfil.md). La instancia terminó en `OFFLINE`. Se conserva el [resultado estructurado](instancia.json).

El ensayo demuestra que se puede pasar una copia por el mecanismo de flujos de Yamcs y recuperar la secuencia y la UTC sin arrancar su servidor de red. El control de misión y el archivo de SOCL mantienen sus funciones. La prueba operó exclusivamente con datos sintéticos, sin instalar servicios ni habilitar un camino de telecomando.

## Qué se ejecutó

1. El [lanzador](../../integraciones/yamcs/instancia/ensayar.py) comprueba SHA-256 del binario sintético, el XML, el compilador y la distribución de Yamcs. Prepara una carpeta independiente bajo `.local\tmp\instancia-…` en G. Sólo copia el paquete de datos del ejercicio, el diccionario, el código y las dependencias de la prueba. El lector Java no recibe `referencia.jsonl`, archivos de misión ni credenciales.
2. El [adaptador Java](../../integraciones/yamcs/instancia/Instancia.java) carga una configuración propia y registra `socl` mediante [YamcsServer.addInstance](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-core/src/main/java/org/yamcs/YamcsServer.java). La llamada con `offline=false` solicita inicialización. De ahí el mensaje de registro `Loading online instance`. El estado observado es **INITIALIZED**. El adaptador no invoca `YamcsServer.start()` ni inicia la instancia. En [YamcsServerInstance](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-core/src/main/java/org/yamcs/YamcsServerInstance.java), `doInit` carga la base de misión, prepara flujos y construye componentes internos. El arranque de enlaces y servicios corresponde a `doStart`.
3. El lector de paquetes y el preprocesador genérico de Yamcs separan los registros, verifican longitud y CRC y extraen la secuencia completa y la hora simulada. Se entrega cada paquete mediante una tupla de telemetría al [flujo local de Yarch](https://docs.yamcs.org/yamcs-server-manual/data-management/streams/). El segundo flujo, `events_realtime`, queda disponible para diagnósticos internos del preprocesador. Se deshabilita la ejecución local de scripts.
4. Un suscriptor en memoria utiliza [XtceTmExtractor](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-core/src/main/java/org/yamcs/mdb/XtceTmExtractor.java) con la base obtenida de `instance.getMdb()`. Comprueba los 29 valores presentes, APID, contador, hora y secuencia. Contrasta además la transición SAFE → NOMINAL entre las TM 93 y 94 y la readquisición en Ushuaia de la TM 180. La hora de recepción de la tupla se iguala a la de generación para el ensayo. Este dato no permite medir latencia.
5. Se retira el suscriptor, se detiene la instancia y se cierran Yarch y los motores de almacenamiento. El lanzador elimina el directorio temporal y emite un objeto JSON por la salida estándar. Los diagnósticos se dirigen a la salida de error.

| Control | Resultado registrado |
|---|---|
| Flujo y extensión | `tm_lote`, 180 recepciones de 76 octetos, 13.680 octetos en total |
| Tiempo de misión | Del 12/12/2026 a las 15:00:00 UTC hasta las 16:27:08 UTC |
| Misma UTC que la recepción anterior | TM 32, 63 y 94. Se conservaron los dos miembros de cada par. |
| Mando | 0 definiciones, 0 flujos de mando, 0 enlaces de datos |
| Ejecución | 0 servicios globales, 0 servicios de instancia iniciados, 0 procesadores registrados |
| Cierre | `INITIALIZED` → `OFFLINE` |

## Por qué se usa una biblioteca nativa

El paquete del visor incluye el núcleo y el cargador XTCE. Para inicializar una instancia, Yamcs también crea tablas internas de [actividades](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-core/src/main/java/org/yamcs/activities/ActivityDb.java). El [motor de almacenamiento](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-core/src/main/java/org/yamcs/yarch/rocksdb/RdbStorageEngine.java) llama a `RocksDB.loadLibrary()`. La [interfaz nativa de Java, JNI](https://github.com/meta/rocksdb/wiki/RocksJava-Basics), permite que las clases de `rocksdbjni-9.4.0.12.jar` invoquen la implementación en C++ de RocksDB mediante `rocksdbjni.dll`. En este caso crea una base auxiliar descartable en `data\socl.rdb` dentro del directorio temporal. No se configura un grabador de telemetría ni se conserva esta base.

Se usaron las bibliotecas de la [distribución oficial para Windows x64 de Yamcs 5.14.2](https://github.com/yamcs/yamcs/releases/tag/yamcs-5.14.2), extraídas desde el ZIP verificado. Se excluyeron `yamcs-web`, `yamcs-tse` y `jSerialComm`. La única DLL de la carpeta temporal `lib` fue `rocksdbjni.dll`. Las huellas del ZIP, la DLL, el compilador, el XML y los datos recibidos están en [instancia.json](instancia.json).

## Repetición en el equipo preparado

Se necesita el JRE 17 local, el compilador verificado en `.local\etapa3\ecj.jar` y el archivo `.local\etapa3\instancia\yamcs-5.14.2-win64.zip`. El lanzador no descarga componentes. Usá un lote exportado desde el [recorrido de referencia](perfil.md) con sus tres avances de un minuto antes de la readquisición. La prueba rechaza un lote con otra huella. Desde PowerShell en la raíz del proyecto, reemplazá `LOTE` por su nombre.

```powershell
.\.venv\Scripts\python.exe -B -I integraciones\yamcs\instancia\ensayar.py .local\telemetria\LOTE\telemetria.bin
```

El código de salida esperado es 0. El compilador y la JVM usan directorios de trabajo, temporales, datos, perfil y caché de la prueba en G. La [política local](../../integraciones/yamcs/instancia/local.policy) de la JVM del ensayo limita las rutas de archivos de la aplicación y omite permisos de sockets. El adaptador consulta los permisos para conectar, escuchar y leer fuera de esa carpeta, y exige que se denieguen antes de inicializar Yamcs. Estas comprobaciones no abren sockets. El aviso de obsolescencia de [Security Manager en Java 17](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/lang/SecurityManager.html) es esperado. La política depende de esta versión del entorno. No implica aislamiento del código nativo a nivel del sistema operativo ni equivale a una captura de tráfico.

## Alcance de la decisión

El resultado permite conservar este ensayo como comprobación de factibilidad fuera de línea. La comparación detallada de magnitudes y unidades se hace por separado con [Packet Viewer y el lector del perfil](perfil.md). Quedan pendientes, para una evaluación posterior, el funcionamiento sostenido, la persistencia y reproducción en un archivo propio de Yamcs, la recuperación ante fallos y el análisis de permisos de un despliegue con servicios. La instancia ensayada carece de interfaz HTTP y de acceso operativo a SOCL.
