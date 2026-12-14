# SOC-L · Talleres guiados

## Primer uso

Una carpeta contiene los archivos del programa. Extraé todo el ZIP en una carpeta propia con permiso de escritura. Abrí Preparar.cmd, elegí Academia o Essential, verificá los requisitos con Comprobar.cmd y abrí SOC-L.cmd. Seguí la [guía de instalación](../publicacion/instalacion.md). El estudio local necesita un navegador y Python. Las fuentes y las clases se sirven desde la carpeta.

En Academia empezá por F01. Leé el objetivo y los requisitos. Al terminar, elegí una respuesta y pulsá Comprobar respuesta. Un error te permite revisar los conceptos. Si la respuesta es correcta, el contador de módulos avanzará y la marca permanecerá al volver. El progreso de estudio se guarda con la cuenta local del equipo.

Para practicar, en Administración abrí Mantenimiento local y comprobá la instalación. Instalar prepara dependencias con Python, pip, Node.js y npm. Requiere una fuente autorizada de paquetes o una caché ya preparada. No habilita por sí solo las máquinas de laboratorio. Después cerrá y volvé a abrir la portada. Comprobá que se pueda iniciar Essential.

**Ejercicio de navegación.** Ubicá el objetivo de Primera observación, averiguá qué instrumentos requiere y volvé a la clase. El resultado es poder describir qué se va a medir antes de abrir el Hub. Registrá el módulo y el nombre de la práctica. Si se abre un inicio de sesión de la escuela clásica, volvé a SOC-L.cmd.

## Primera misión

Una estación escucha a la nave durante una ventana de visibilidad. La telemetría viaja de la nave al control. Un telecomando recorre el camino inverso. El archivo mantiene las muestras recibidas en orden de secuencia. La generación indica cuándo se obtuvo el dato. La recepción marca su llegada a la estación. La hora civil corresponde al equipo que registró el evento.

**Ejercicio de turno.** En Entrenamiento elegí Primera observación y Guiada. Cuando aparezca Abrir Hub, revisá el objetivo. Entrá a Meridiano. Primera observación abre Planificación. En Misión ubicá la estación y el tiempo de contacto. Avanzá cinco segundos con el control disponible y anotá el número de muestra antes y después. Durante un pase con enlace deben cambiar la hora y la secuencia. Fuera de contacto puede avanzar únicamente el reloj.

### Capítulo 03 · Primera misión completa

Para seguir la grabación, elegí una **práctica guiada nueva de Essential**. El reloj debe marcar T+0 en pausa. Si ya avanzaste cinco segundos en el ejercicio de turno, empezá otro libro para usar los mismos horarios de la demostración.

1. En Entrenamiento elegí **Primera observación** y **Guiada**. Iniciá la práctica y pulsá **Abrir Hub**. Revisá el objetivo antes de abrir Meridiano.
2. En Planificación comprobá que Córdoba tenga contacto suficiente. Revisá el espacio y la proyección de energía. En **Actividad** elegí **Secuencia · adquirir y descargar**. Usá IMG01, inicio en T+5 s y bajada en T+45 s.
3. Pulsá **Validar y reservar** y revisá las dos filas en Calendario y cola. La descarga aparece arriba. Liberá primero C0001, la adquisición, y después C0002, la descarga. La reserva por sí sola no ejecuta los mandos.
4. Avanzá 40 segundos. En **Productos de observación** comprobá que la imagen esté a bordo (`STORED`). Ocupa 48 MiB simulados. Avanzá otros 40 segundos. A T+80 s ambos mandos deben figurar verificados y el producto debe indicar entrega (`DELIVERED`). Si falta confirmación, revisá el contacto y la última telemetría antes de repetir una orden.
5. Abrí **PNG** para ver la miniatura y cerrá esa pestaña para volver al registro. El archivo representa la escena simulada. Su tamaño real es menor que la reserva de memoria de la nave. En la grabación, el programa calcula SHA-256 sobre los bytes descargados y comprueba la coincidencia con la huella del producto. Ver la miniatura por sí sola no acredita la integridad.
6. Volvé al Hub. En **Expediente** registrá una evidencia con el producto, la hora de misión, la recepción y el resultado de las comprobaciones que hiciste. En **Evaluación**, dejá la consigna y los pendientes. Elegí **Entregar y cerrar**, confirmá y verificá que el libro indique una imagen entregada y dos mandos verificados. **Salir** cierra la sesión del Hub. En la portada, **Detener** libera el puesto.

**Qué significa T+80 s.** Es el instante en que Control comprueba la entrega después del segundo avance. La orden puede estar verificada antes de que lleguen todos los datos. Para determinar el instante exacto de entrega buscá la primera trama que confirme el producto completo. Distinguí ese instante de la hora de tu comprobación.

**Ejercicio de ingeniería.** En Puestos abrí Open MCT. Elegí TCS y Comparar muestras. Seleccioná una secuencia anterior. Contrastá la solicitud de calefacción, el estado efectivo y los vatios. En Yamcs, disponible en perfiles federados, consultá el paquete de esa secuencia. Una temperatura se expresa en grados Celsius, un consumo en vatios. Un dato puede ser de buena calidad y exceder el límite. Anotá la secuencia, las unidades y el origen de los dos instrumentos. Si los tiempos parecen distantes, comprobá la fecha de misión antes de atribuir un atraso al enlace.

## Investigación y recuperación

Una terminal recibe una línea de texto y devuelve una salida con un código de resultado. El puesto de SOC-L admite un conjunto limitado de herramientas de Linux dentro del ejercicio. Usá exclusivamente el activo indicado por el laboratorio.

1. En Wazuh abrí Threat Hunting y Events. Ajustá el intervalo de tiempo civil. Desde FIM o Discover, identificá el equipo, la ruta, el cambio y las huellas. Una huella SHA-256 permite comparar contenido. Una alerta de modificación no establece por sí misma autoría ni intención.
2. En Zabbix seleccioná el equipo de práctica y Datos más recientes. Comprobá el estado del receptor, la edad de la última muestra y los problemas activos. Correlacioná el intervalo con la ventana de contacto prevista.
3. Desde Puestos entrá a la consola Linux. En la ayuda de esa consola revisá las operaciones permitidas. En el activo de práctica, ls enumera entradas, stat consulta fechas y permisos, cat muestra texto y sha256sum calcula la huella. Registrá el resultado y los límites de cualquier atribución. Conservá una copia antes de intervenir.
4. Abrí una anotación en el expediente y asigná el contraste a Ingeniería. Solicitá acuse. Una aceptación de otra persona exige una sesión independiente. Si estás solo, dejá la solicitud pendiente y explicá por qué.
5. El responsable autorizado repone la referencia del ejercicio. Revisá el recibo y compará las huellas. Corroborá una nueva muestra, el registro del cambio y que el receptor continúe activo. Una anomalía de la nave exige diagnóstico propio.
6. Para el informe conservá identificador, hora, secuencia, hipótesis, datos a favor y en contra, alcance, decisión, permisos utilizados, resultado y pendientes. Excluí claves, sesiones y datos personales. La evidencia de resolución es el expediente saneado y el contraste de una recepción posterior.

**Si falla un acceso.** Un 401 pide volver a identificarse. Ante un 403 revisá el puesto y la acción requerida en Mis accesos. Un grupo de directorio organiza identidades. Keycloak autentica y el servicio decide qué acciones habilitar. No compartas una cuenta para completar el ejercicio.

**Si se cierra una ventana.** Volvé al inicio y elegí Abrir Hub cuando esté disponible. Si el supervisor fue detenido, usá Reanudar en Mantenimiento local sobre el libro correspondiente. Una restauración se ensaya en una copia. Verificá que las secuencias y el producto coincidan antes de dar por recuperado el ejercicio. Salir cierra la sesión. Detener retira la infraestructura temporal.

## Para quien prepara las clases

Las capturas se obtienen con scripts.entrada9 en el perfil local de ensayo. Con la opción --tutorial se graban las páginas de Chromium del recorrido inicial. scripts.narrar9 agrega voz local, una pista de subtítulos y una transcripción por capítulo. El montaje necesita una voz española SAPI de México y FFmpeg con ffprobe ya disponibles. No se necesitan para estudiar. Para cursos de identidad, interrumpí cualquier captura antes de la autenticación. Los ejemplos federados usan las láminas revisadas de los informes de Tierra e Identidad.

Para grabar sólo la misión completa, usá una carpeta de ensayo nueva en cada ejecución. Cerrá otras validaciones de Essential que utilicen el mismo puerto. Desde PowerShell, en la instalación de G, ejecutá lo siguiente.

```powershell
$env:TEMP = $env:TMP = "$PWD\.local\tmp"
$env:PLAYWRIGHT_BROWSERS_PATH = "$PWD\.local\browsers"
$env:OPENBLAS_NUM_THREADS = "1"
$env:SOCL_TUTORIAL_MISION = "1"
try {
    .\.venv\Scripts\python.exe -B -m scripts.entrada9 --tutorial --capturas leccion3
    if ($LASTEXITCODE) { throw "La práctica no se completó" }
} finally {
    Remove-Item Env:SOCL_TUTORIAL_MISION
}
.\.venv\Scripts\python.exe -B -m scripts.narrar9 leccion3 --mision
```

El directorio `.local/etapa9/leccion3/03-Primera-mision` contiene `03-Primera-mision.mp4`, `lectura.vtt` y `transcripcion.md`. El video lleva voz y subtítulos seleccionables en español. Si el reproductor no reconoce la pista incrustada, cargá el VTT. La grabación usa únicamente las páginas de Chromium de una sesión sintética. Alterna entre portada, Hub y miniatura según los instantes de apertura y cierre. Las confirmaciones nativas del navegador se aceptan durante el recorrido y pueden no aparecer en la captura de la página.

En el ensayo del 14 de diciembre de 2026 se montaron cinco tramos a velocidad real en un video H.264 de 1536 × 900 píxeles y 150,08 segundos. Se verificaron la pista de audio AAC, los 23 subtítulos y un fotograma en el centro de cada intervención. La comprobación de la práctica exigió dos mandos verificados, la coincidencia de la huella, la anotación en el relevo y el cierre efectivo del mismo libro.


## Cuatro recorridos con grabación de pantalla

El informe que acompaña a la distribución enlaza los videos desde la carpeta `tutoriales`. Los archivos de medios se conservan fuera del ZIP de fuentes. En el reproductor elegí la pista de subtítulos en español. Al lado de cada archivo hay una transcripción en Markdown y una pista WebVTT independiente.

| Lección | Duración | Subtítulos | Alcance |
| --- | ---: | ---: | --- |
| 01 · Academia y preparación | 38 s | 6 | Entrada y estudio antes de iniciar servicios |
| 02 · Primera visita a Meridiano | 36 s | 5 | Navegación y lectura de la consola |
| 03 · Primera misión | 2 min 30 s | 23 | Adquisición, dos órdenes, entrega y cierre del turno |
| 04 · Investigación y recuperación | 2 min 16 s | 16 | Tramos de la consola y expediente de una guardia CYB-01 autenticada |

En la cuarta lección se seleccionaron pasos de una ejecución de 259,83 s. No incluye las contraseñas ni la autenticación. Para reproducir el ensayo, consultá la [guía de investigación](forense.md). Los cuatro archivos se comprobaron con FFprobe y se extrajeron los 50 subtítulos para cotejar el número de intervenciones. Las voces están sintetizadas en español. La instalación se explica por escrito y se valida aparte.
