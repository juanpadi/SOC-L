# Ingeniería con Yamcs Packet Viewer

El [visor oficial](https://docs.yamcs.org/yamcs-server-manual/programs/packet-viewer/) de Yamcs 5.14.2 leyó el binario de ÑANDÚ-1 sin conexión. La prueba compara **3.420 valores de ingeniería**, la hora de generación y la secuencia completa de 180 recepciones. El [resultado JSON](comparacion.json) incluye las huellas del binario y del diccionario. La [instancia de Yamcs](instancia.md) se probó por separado.

El visor permitió contrastar las recepciones 93 y 94 y la vuelta a NOMINAL. La captura original se omite en la copia pública por privacidad. Consultá el [resultado de la comparación](comparacion.json).

## Preparación local

Se usó el JRE 17.0.8.1 ya disponible en Windows x64, con `java.exe` en PATH y `java.desktop` presente. El visor requiere una sesión gráfica incluso para capturar su tabla sin mostrar una ventana. No se encontró `javac` en PATH. El compilador Eclipse compila dos adaptadores en una carpeta temporal de G. La prueba no invoca Maven, Gradle ni un instalador. El JRE de esta máquina es una versión antigua. Para otro entorno se debe evaluar un JRE 17 actualizado y repetir la aceptación. No se instala ni reemplaza Java automáticamente.

En un equipo nuevo, prepará los archivos de la tabla bajo `.local\etapa3` a partir de copias verificadas de las [distribuciones oficiales de Yamcs](https://github.com/yamcs/yamcs/releases/tag/yamcs-5.14.2) y del [artefacto de Eclipse en Maven Central](https://repo.maven.apache.org/maven2/org/eclipse/jdt/ecj/3.38.0/). Los dos primeros bastan para el visor. El tercero corresponde a la instancia. El [contraste Zabbix](conectores.md#contraste-independiente-con-el-cliente-oficial) tiene dos recursos adicionales. La distribución de fuentes omite estas herramientas. Los lanzadores comprueban las huellas y se detienen si faltan recursos o cambian.

| Archivo relativo y procedencia | SHA-256 |
|---|---|
| [packet-viewer-5.14.2.tar.gz](https://github.com/yamcs/yamcs/releases/download/yamcs-5.14.2/packet-viewer-5.14.2.tar.gz) | `b7e251ba496c1b247ced906ff24636b1a168814f83df02ac463cdf499f52ec2d` |
| [ecj.jar](https://repo.maven.apache.org/maven2/org/eclipse/jdt/ecj/3.38.0/ecj-3.38.0.jar) | `97c566b120009c203a2fc8b291f4a9adbc171cf1ccb70f06f6b4e1828c00ce8e` |
| [instancia\yamcs-5.14.2-win64.zip](https://github.com/yamcs/yamcs/releases/download/yamcs-5.14.2/yamcs-5.14.2-win64.zip) | `4c4dcead50cef685aa1c4c2830f912cf3fbab0c6cf7bd57c603e2e57edb471f0` |

## Comparar un escenario

Detené el escenario antes de exportar y utilizá un nombre de lote nuevo. Para generar el caso de 180 paquetes directamente en una misión descartable, ejecutá `.\Probar.cmd etapa3` en su lugar.

```powershell
.\Iniciar.cmd --escenario etapa3 --exportar-tm lote-01
.\Yamcs.cmd lote-01
```

La carpeta `.local\yamcs\lote-01\<fecha-UTC>` contiene las filas de Yamcs en `yamcs.jsonl`, la captura y el resumen. El visor acepta otros lotes del [perfil de TM](perfil.md) completo desde la primera secuencia. Para inspeccionar el paquete seleccionado en la propia ventana de Yamcs se puede usar `.\Yamcs.cmd lote-01 --abrir`. Cerrala para terminar la comparación. La aceptación automática utiliza la tabla sin interacción humana. El visor carga el lote completo en memoria con un máximo de 512 MiB de heap y espera hasta 45 s la carga. El volumen probado fue de 13.680 octetos.

## Cómo se obtiene la evidencia

1. El [lanzador](../../integraciones/yamcs/ensayo.py) verifica el lote con el lector Python. Copia únicamente el binario, el XML y las configuraciones a la carpeta de trabajo del visor junto con sus bibliotecas y clases. El código Java nunca recibe la referencia JSONL de ingeniería.
2. El [adaptador](../../integraciones/yamcs/EnsayoViewer.java) extiende `PacketViewer`, fija las columnas en preferencias volátiles y ejecuta la acción de apertura de archivo del menú. El [formato configurado](../../integraciones/yamcs/packet-viewer.yaml) define la lectura de paquetes y el [preprocesador genérico](https://docs.yamcs.org/yamcs-server-manual/links/packet-preprocessor/generic/). Yamcs interpreta la base de misión [socl.xml](../../integraciones/yamcs/socl.xml) con 29 parámetros, un contenedor y cero definiciones de mando.
3. Después de la carga se leen los `ListPacket` de la tabla Swing, los valores calibrados y las unidades de sus tipos. El preprocesador de Yamcs vuelve a tomar el búfer de cada fila para contrastar CRC, secuencia y tiempo. La captura se obtiene pintando el componente original con la TM 94 seleccionada en el ejercicio de referencia.
4. Al salir de Java, Python compara fila por fila, comprueba cardinalidad, campos, etiquetas, booleanos, los 14 canales con unidad, secuencia de 32 bits, contador de 14 bits y UTC exacta en milisegundos. Para valores decimales admite hasta `1e-9` de diferencia absoluta en la unidad indicada. El máximo observado fue `2,27 × 10⁻¹³`. Las parejas 31/32, 62/63 y 93/94 conservan su orden. Las últimas dos tienen **15:03:00 UTC**, con modo SAFE en la primera y NOMINAL en la segunda.

La [política de la JVM](../../integraciones/yamcs/visor.policy) restringe las rutas legibles y escribibles. El ensayo exige que se deniegue el acceso a la base operacional, la modificación de los paquetes y la conexión a la consola. Son consultas de permisos, sin intento de conexión. La API de [Security Manager está obsoleta desde Java 17](https://openjdk.org/jeps/411). La restricción se aplica a la JVM de lectura. El lanzador y el compilador siguen bajo la cuenta local. Sólo se admiten artefactos de confianza y datos sintéticos. La compatibilidad demostrada se limita a este perfil, esta versión y los casos ensayados.
