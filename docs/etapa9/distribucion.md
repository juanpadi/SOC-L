# Distribución y verificación de fuentes

## Si recibiste el ZIP

Antes de extraer, compará el SHA-256 del archivo con el valor de la entrega recibido por un canal de confianza. En PowerShell, desde la carpeta que contiene un único ZIP de fuentes, podés usar `Get-FileHash -Algorithm SHA256 .\SOC-L-fuentes-*.zip`. La huella contigua en `SHA256SUMS` sirve para detectar una copia dañada. Si alguien sustituyera a la vez el ZIP y esa huella, haría falta una referencia independiente.

Extraé las fuentes en una carpeta local nueva con permiso de escritura. Abrí `Preparar.cmd` y seguí la [guía de instalación vigente](../publicacion/instalacion.md). Para estudiar elegí Academia y usá un navegador. Para practicar elegí Essential e instalá las dependencias. Los perfiles profesionales necesitan su propia infraestructura preparada. El ZIP no incluye las cuentas, la instalación de WSL, los respaldos, el historial de Git ni las cachés del equipo de origen.

El informe HTML y la carpeta `tutoriales` se entregan junto al ZIP. Conservá su ubicación relativa para que funcionen los enlaces. La huella del ZIP sólo cubre ese archivo.

## Si preparás o auditás una entrega

El [distribuidor](../../scripts/distribuir.py), el [ensayo de instalación](../../scripts/validar_distribucion8.py) y el [generador del informe](../../scripts/informe9.py) requieren un **repositorio Git con la revisión completa disponible**. Ejecutalos desde su raíz en Windows. Usá una copia de trabajo de confianza sin cambios pendientes para que el código del verificador corresponda a la revisión entregada. No cambies de revisión entre los pasos.

1. Con Python y Git disponibles, ejecutá `.\Distribuir.cmd`. Obtendrás `.local\distribuciones\SOC-L-fuentes-<12 caracteres>` con el ZIP y su `SHA256SUMS`. El prefijo abreviado identifica la carpeta. El comentario del ZIP y las comprobaciones utilizan el identificador completo.
2. Podés repetir `.\Distribuir.cmd` para contrastar los bytes del ZIP y la huella con una nueva generación en el mismo entorno. Si difieren, el programa conserva los anteriores y se detiene. La coincidencia binaria depende también de la versión de Git y del compresor.
3. Con la instalación de pruebas y las cachés preparadas, ejecutá `.\.venv\Scripts\python.exe -B -m scripts.validar_distribucion8`. El sufijo 8 es histórico. Este paso abre una extracción desechable en una carpeta hermana del proyecto y prueba la versión que contiene el ZIP. Se necesitan permisos para crear esa carpeta.
4. Prepará en el directorio de la entrega la carpeta `tutoriales` con los cuatro videos MP4, sus transcripciones Markdown y los subtítulos WebVTT. Los nombres base figuran en `LESSONS` de `scripts/informe9.py`. Ejecutá `.\.venv\Scripts\python.exe -B -m scripts.informe9`. Revisá el informe y sus enlaces. Registrá el resultado del ensayo fuera del ZIP para no cambiar la revisión verificada.

El ensayo offline depende de los paquetes Python de `.local/pip` cuyas huellas figuran en `requirements.txt`, de la caché de npm en `.local/npm/_cacache`, del instrumental de prueba en `node_modules` y del navegador de Playwright en `.local/browsers`. El proceso de Academia previo a la instalación arranca con Python sin `site-packages`. Su navegador de prueba usa las herramientas del auditor. Después se instalan dependencias en el árbol temporal y se comprueba la procedencia de módulos. Este recorrido mide separación de carpetas y uso de cachés. Sigue utilizando la misma instalación de Windows, sus ejecutables y la misma cuenta de DPAPI. Queda pendiente una instalación en un segundo equipo autorizado.

## Qué comprueba el auditor

`sources(commit)` exige un identificador completo de commit y obtiene las rutas y los identificadores de sus archivos con [git ls-tree](https://git-scm.com/docs/git-ls-tree). El inventario es inmutable. Las consultas deshabilitan los reemplazos locales de objetos. Se excluye el registro histórico `docs/ejecucion.txt` y se restringen nombres, tipos y extensiones. `audit` usa ese inventario en los tres pasos que consumen el ZIP. Comprueba el comentario de revisión, el conjunto de archivos, las entradas repetidas, los tipos, los directorios y las firmas de material reservado que conoce el distribuidor.

Cada archivo debe coincidir en longitud y contenido con el objeto que corresponde a su ruta. Los bytes originales se leen por identificador mediante [git cat-file --batch](https://git-scm.com/docs/git-cat-file#_batch_output). La única conversión de contenido prevista por [los atributos del proyecto](../../.gitattributes) es la salida CRLF de los archivos `.cmd`. Esa conversión se aplica al contenido esperado. Una entrada del ZIP con finales mezclados, cambios en el código, imágenes distintas o retornos de carro añadidos a otros archivos se rechaza aunque su CRC sea correcto. Consultá [los atributos de exportación de Git](https://git-scm.com/docs/git-archive#_attributes) y [los finales de línea](https://git-scm.com/docs/gitattributes#_end_of_line_conversion) antes de introducir otras transformaciones.

Esta comprobación supone que se confía en el repositorio local y en el verificador. No acredita la autoría de un commit, no firma el ZIP y no sustituye la revisión de las imágenes y los datos que se decida distribuir.

## Evidencia de regresión

Se abrió en modo de lectura el ZIP previo del commit `338e92838f70c65f751828596c7f1d1971ba7eda` con el nuevo verificador. Coincidieron los 611 archivos y la huella `bdca328f3ba11eb674f63448b2331b1e3bd00e9ee01d904abdd6b9e1e3356769`. Se conservaron el tamaño del ZIP y su fecha de modificación. Esta huella pertenece al ejemplar histórico. La entrega actual lleva su propia huella.

Las pruebas de `tests.test_distribucion` y `tests.test_distribuir9` usan archivos de ensayo mínimos. Cubren las exclusiones, la normalización de los lanzadores, la sustitución de contenido con CRC nuevo, las revisiones distintas que comparten prefijo, los objetos incompletos, enlaces y directorios inesperados. Se ejecutan con `.\.venv\Scripts\python.exe -B -m unittest tests.test_distribucion tests.test_distribuir9`.

## Armado de las evidencias

Desde el repositorio de la misma revisión, ejecutá `.\Distribuir.cmd` y `.\.venv\Scripts\python.exe -B -u -m scripts.validar_distribucion8`. Este último usa una ruta con espacios y tilde junto al proyecto. Los procesos reciben rutas de perfil y caché privadas del ensayo. Siguen usando la misma identidad de Windows y los mismos ejecutables del anfitrión. El script comprueba el contenido de la distribución antes de extraer. A continuación abre Academia antes de instalar, instala sin red, revisa los orígenes de las dependencias y ejecuta el inventario, la regresión y los recorridos de navegador.

Si se entregan los [tutoriales](tutoriales.md), prepará en la carpeta de la entrega una subcarpeta `tutoriales` con los nombres de `LESSONS` en [informe9.py](../../scripts/informe9.py). Cada lección lleva un MP4, un VTT y un MD con el mismo nombre base. Validá los videos y revisá textos y fotogramas antes de incluirlos. Ejecutá `.\.venv\Scripts\python.exe -B -m scripts.informe9` **después** de reunir todo. Si la carpeta existe, un archivo ausente, vacío o redirigido impide generar el informe. Sin esa carpeta el informe explica que los videos se distribuyen por separado. El generador conserva cualquier HTML previo que difiera de la nueva salida.

La entrega con material didáctico incluye también un acta y un manifiesto junto al ZIP interior. Tras extraer la entrega exterior, comprobá en PowerShell las huellas de fuentes, acta, informe y doce archivos de clase desde su carpeta.

```powershell
Get-Content -LiteralPath .\MANIFIESTO.sha256 | ForEach-Object {
    $hash, $relativa = $_ -split '  ', 2
    if ($relativa -notmatch '^(tutoriales/)?[A-Za-z0-9._-]+$') { throw "Ruta inesperada" }
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $relativa).Hash -ne $hash) {
        throw "Revisar $relativa"
    }
}
```
