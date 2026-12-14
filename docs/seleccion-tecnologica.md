# SOCL · Investigación y selección tecnológica

**Decisión de arquitectura de la primera misión · 12 de diciembre de 2026**

Para ÑANDÚ-1 se eligieron **Skyfield y SGP4 para la dinámica, SQLite para el archivo y NASA Open MCT para el análisis de telemetría**. Una aplicación local en Python coordina el reloj, los modelos de subsistemas, los procedimientos, los permisos y el registro de decisiones. La consola [SOCL Austral · Meridiano](manual.md#recorrido-por-meridiano) reúne las acciones del operador. El cliente de ingeniería consume la misma telemetría y carece de controles de mando.

El principal costo de esta decisión es mantener el contrato de datos, los estados de alarma y el ciclo de vida del telecomando. Cuando varias misiones necesiten compartir diccionarios de parámetros, colas de mando o verificadores, **Yamcs** será el primer candidato para asumir esas funciones.

## Método y alcance

Se evaluaron las tecnologías por función. La prioridad fue reproducir un ejercicio completo con una nave ficticia, sin radio, cuentas externas, compras ni servicios accesibles desde otras máquinas. Luego se compararon la compatibilidad con Windows, la instalación confinada a G, la capacidad de repetir un escenario sin red, las funciones ya disponibles, el mantenimiento y las condiciones de reutilización.

El equipo auditado cuenta con Windows 11 Pro x64, Ryzen 5 8400F de 6 núcleos y 12 hilos, 31,6 GiB de RAM física y unos 417 GiB libres en G al inicio. Python 3.12.10 y Node.js 26.13.1 están disponibles. Se identificó un JRE 17. El inventario de comandos no encontró Maven, `javac` ni Docker en `PATH`. Esta observación describe la consola auditada y no descarta instalaciones en otras rutas.

Las versiones de las alternativas son referencias verificables de actividad. Su presencia en la comparación no implica que se hayan instalado. Las mediciones locales aparecen al final. Cuando el proyecto no publica una configuración mínima en las fuentes consultadas, se indica la plataforma o el componente necesario y se evita atribuirle cifras de CPU o memoria.

## Operaciones y visualización

| Alternativa y mantenimiento | Qué aporta | Compatibilidad y decisión |
|---|---|---|
| [NASA Open MCT 4.3.1](https://github.com/nasa/openmct/releases/tag/v4.3.1) · [Apache 2.0](https://github.com/nasa/openmct/blob/v4.3.1/LICENSE.md) | Cliente web con visualizaciones reutilizables. NASA documenta [uso en misiones del JPL y en Ames](https://nasa.github.io/openmct/). | **Adoptado para ingeniería.** El [manifiesto](https://github.com/nasa/openmct/blob/v4.3.1/package.json) pide Node ≥24.14.1 para el proyecto. Se usa la distribución precompilada local en un navegador moderno. No se necesita un proceso Node permanente. |
| [Yamcs 5.14.2](https://docs.yamcs.org/yamcs-relnotes/) · [AGPLv3](https://github.com/yamcs/yamcs#license) | Procesamiento de paquetes, archivo temporal, [alarmas](https://docs.yamcs.org/yamcs-server-manual/processors/alarms/), [colas, historial y verificación de mandos](https://docs.yamcs.org/yamcs-server-manual/processors/command-processing/). | **Siguiente candidato para control de misión.** [Prefiere Linux x64 y admite Windows](https://docs.yamcs.org/yamcs-server-manual/general/). Usa RocksDB. El [proyecto de inicio](https://yamcs.org/getting-started) pide Java ≥17 y Maven ≥3.1. Personalizar sus clases requiere herramientas de desarrollo Java. Sumarlo ahora exigiría definir otra base de misión, transformar los datos y coordinar la hora simulada. |
| [NASA AMMOS AIT-Core 3.1.2](https://github.com/NASA-AMMOS/AIT-Core/releases/tag/3.1.2) · MIT | Alternativa Python orientada a instrumentos y CubeSats. Incluye un [adaptador para Open MCT](https://ait-core.readthedocs.io/en/master/plugin_openmct.html) con datos históricos y en vivo. | El [manifiesto de esa versión](https://github.com/NASA-AMMOS/AIT-Core/blob/3.1.2/pyproject.toml) admite Python ≥3.10 y <3.12. Haría falta otro intérprete. El ejemplo histórico añade un servidor Node, el servicio AIT y un backend InfluxDB. Conviene reevaluarlo si se reciben diccionarios AIT de una misión futura. |
| [OpenC3 COSMOS Core 7.6.0](https://github.com/OpenC3/cosmos/releases/tag/v7.6.0) · [Builder’s License V2](https://github.com/OpenC3/cosmos/blob/v7.6.0/LICENSE.md) | Plataforma integrada de mando, telemetría y procedimientos. | La [instalación Docker](https://docs.openc3.com/docs/getting-started/installation) indica un mínimo de 1 CPU, 8 GB de RAM y 80 GB de disco asignados a Docker. Recomienda 2 CPU o más, 16 GB y 100 GB. La capacidad física alcanza, pero introducir Docker Desktop y virtualización en Windows amplía el alcance de instalación. Su licencia limita, entre otros usos, los servicios alojados para terceros y la distribución comercial de modificaciones. |

### Qué conviene integrar

Open MCT define una [API de proveedores de telemetría](https://github.com/nasa/openmct/blob/v4.3.1/API.md). El proveedor histórico atiende `request` con límites temporales y el proveedor en vivo entrega muestras mediante `subscribe`. La misma secuencia y hora de generación permiten comparar ambos clientes. El dominio temporal del gráfico debe seguir el tiempo de la misión, incluso si el ejercicio se pausa o avanza más rápido que el reloj de la PC. Las órdenes y el reconocimiento de alarmas pertenecen al servidor de la misión.

Una futura integración con Yamcs debería comenzar con una copia de telemetría **de solo lectura**. Primero se comprobarían unidades, escalas, marcas de tiempo, continuidad, umbrales y reproducción contra el archivo original. El [cargador XTCE](https://docs.yamcs.org/yamcs-server-manual/mdb/loaders/xtce/) documenta elementos que omite o no soporta. Hay que probar el diccionario elegido con muestras conocidas. Una migración de control debe dejar una sola autoridad de mando, una única definición de alarma y un archivo de referencia. Operar a la vez Yamcs, COSMOS y AIT para la misma nave duplicaría esas responsabilidades.

## Simulación, vuelo y segmento terrestre

| Alternativa y mantenimiento | Plataforma y función | Decisión técnica |
|---|---|---|
| [Skyfield 1.55](https://pypi.org/project/skyfield/1.55/) y [sgp4 2.27](https://pypi.org/project/sgp4/2.27/) · MIT | Paquetes Python. SGP4 ofrece binarios para Windows x64. Skyfield integra [coordenadas geográficas, visibilidad, eventos de pase e iluminación](https://rhodesmill.org/skyfield/earth-satellites.html). | **Adoptados.** Cubren el ejercicio de órbita baja y la geometría de tres estaciones sin catálogos de satélites reales. El modelo SGP4 tiene [algoritmos y casos de contraste publicados por Vallado y colaboradores](https://celestrak.org/publications/AIAA/2006-6753/). |
| [Basilisk 2.12.2](https://github.com/AVSLab/basilisk/releases/tag/v2.12.2) · [ISC](https://github.com/AVSLab/basilisk/blob/v2.12.2/pyproject.toml) | Python ≥3.9 y <3.15, con [paquetes precompilados para Windows 10/11 x64](https://avslab.github.io/basilisk/Install.html). El ejemplo [scenarioPowerDemo](https://avslab.github.io/basilisk/examples/scenarioPowerDemo.html) combina dinámica, paneles, cargas y batería. | Compatible con este equipo. Es el candidato para modelar actitud, geometría de paneles, sensores y actuadores cuando se disponga de parámetros físicos. Ejecutar dos modelos de energía en paralelo dificultaría determinar cuál gobierna la recuperación. |
| [NASA NOS3 1.7.6](https://github.com/nasa/nos3/releases/tag/v1_07_06) · [NOSA 1.3](https://github.com/nasa/nos3) | Plataforma de integración, simulación de hardware y entrenamiento. La [guía](https://github.com/nasa/nos3/blob/main/docs/wiki/NOS3_Getting_Started.md) ofrece Linux con Docker Compose o una VM con Vagrant y VirtualBox. El [Vagrantfile](https://github.com/nasa/nos3/blob/main/Vagrantfile) asigna 4 CPU, 8192 MB y 64 GB de disco. | Esa VM cabe nominalmente en el equipo. Se posterga hasta que el objetivo sea integrar software de a bordo con modelos de componentes. Su despliegue incorporaría otra estación de control y herramientas de compilación. Las licencias de sus subproyectos deben revisarse por separado. |
| [NASA cFS](https://github.com/nasa/cFS) · Apache 2.0 en el paquete público · [7.0.2-rc1, versión candidata](https://github.com/nasa/cFS/releases) | Arquitectura de software de vuelo con aplicaciones, servicios y abstracción del sistema operativo. El ejemplo `pc-linux` usa Make, CMake, GCC y Git. | Útil para ejecutar lógica de vuelo real en un banco de pruebas. Requiere definir aplicaciones y modelos externos del vehículo. NASA advierte que el paquete de ejemplo no está verificado como sistema operacional y que las correcciones de seguridad públicas avanzan con las versiones sucesivas. |
| [NASA GMAT R2026a](https://github.com/nasa/GMAT/releases/tag/R2026a) · [Apache 2.0](https://github.com/nasa/GMAT/blob/main/License.txt) | Análisis de misión con [distribución comprimida para Windows](https://sourceforge.net/projects/gmat/files/GMAT/GMAT-R2026a/). | Reservado para contrastar trayectorias fuera de línea. La comparación exige acordar época, marcos, modelo de fuerzas y conversión de elementos medios a estado cartesiano. Una diferencia entre propagadores heterogéneos por sí sola no mide el error de implementación. |
| [SatNOGS Client 2.1.4](https://pypi.org/project/satnogs-client/2.1.4/) · AGPLv3 para el cliente | Parte de una [red de observación y planificación](https://wiki.satnogs.org/Introduction). La [plataforma de referencia](https://wiki.satnogs.org/Build) es Raspberry Pi. También se admite Debian 12 y se emplean receptores SDR. | Fuera del escenario. Los contactos son cálculos geométricos locales. El ejercicio no necesita una estación física, inscripción en la red, consulta de observaciones externas ni transmisión de señales. |

### Efemérides y calidad del modelo

El módulo de [dinámica de vuelo](dinamica.md) inicializa SGP4 con elementos medios sintéticos. El archivo DE421 aporta posiciones de cuerpos del sistema solar para el cálculo de iluminación. La órbita del vehículo proviene de SGP4. La [cobertura de DE421 declarada por JPL](https://ssd.jpl.nasa.gov/planets/eph_export.html) incluye diciembre de 2026. El núcleo local ocupa 16.788.480 bytes y su SHA-256 es `a20a7139da04cbc462454634918e9a9ca69127044e2cc9d4f9c16e238d2deedc`.

[skyfield-data 7.0.0](https://pypi.org/project/skyfield-data/7.0.0/) distribuye DE421 junto con `finals2000A.all`. El paquete señala el **18 de octubre de 2026** como vencimiento de ese segundo archivo. Se abre solo `de421.bsp` por ruta local y se usan las [tablas temporales incluidas en Skyfield](https://github.com/skyfielders/python-skyfield/blob/1.55/skyfield/iokit.py) con `builtin=True`. Esto mantiene el entorno reproducible. La precisión de orientación terrestre está limitada por las tablas empaquetadas. Los pases son adecuados para el ejercicio sintético y carecen de validación para seguimiento real.

## Archivo, servidor y dependencias

- **Python 3.12.10**. Se reutiliza el intérprete del equipo, bajo [licencia PSF](https://docs.python.org/3/license.html). La [rama 3.12](https://devguide.python.org/versions/) está en mantenimiento de seguridad hasta octubre de 2028. [3.12.10 ya fue superada por revisiones de seguridad](https://www.python.org/downloads/release/python-31210/). Antes de ampliar el entorno conviene validar una revisión actualizada en G con los mismos ejercicios.
- **SQLite 3.49.1**. El motor de [dominio público](https://sqlite.org/copyright.html) permite [un escritor por archivo](https://sqlite.org/whentouse.html). El [archivo de SOCL](../socl/archive.py) serializa el acceso y usa transacciones, `journal_mode=DELETE` y `synchronous=FULL`. La elección también excluye las condiciones del [fallo WAL-reset](https://sqlite.org/wal.html#the_wal_reset_bug) que puede afectar a esta versión bajo escrituras o puntos de control concurrentes en modo WAL. La verificación completa de integridad crece con la cantidad de registros. Si aparecen escrituras sostenidas desde procesos independientes, [PostgreSQL en Windows](https://www.postgresql.org/download/windows/) con [control de concurrencia multiversión](https://www.postgresql.org/docs/current/mvcc-intro.html) y [licencia PostgreSQL](https://www.postgresql.org/about/licence/) es una alternativa a evaluar.
- **[Flask 3.1.3](https://pypi.org/project/Flask/3.1.3/) y [Waitress 3.0.2](https://pypi.org/project/waitress/3.0.2/)**. Licencias BSD de tres cláusulas y ZPL 2.1, respectivamente. Waitress [funciona en Windows](https://flask.palletsprojects.com/en/stable/deploying/waitress/) y permite fijar la escucha en `127.0.0.1`. El servidor excluye a los clientes de la red local. Otros procesos de la misma PC pueden intentar conectarse. Por eso las acciones requieren autorización en el servidor.
- **[argon2-cffi 25.1.0](https://pypi.org/project/argon2-cffi/)**. Licencia MIT. Su [API de alto nivel](https://argon2-cffi.readthedocs.io/en/stable/api.html) usa Argon2id con sal aleatoria. El perfil predeterminado emplea 65.536 KiB por evaluación. Cuatro verificaciones simultáneas implicarían unos 256 MiB solo para esta función. Es una estimación de capacidad.
- **Cartografía local.** [world-atlas](https://github.com/topojson/world-atlas) y [topojson-client](https://github.com/topojson/topojson-client) declaran ISC. El primero es una redistribución de [Natural Earth, de dominio público](https://www.naturalearthdata.com/about/terms-of-use/), archivada en 2023. Se usa como fondo geográfico de la traza.
- **Proyección y trazado.** [D3 Geo](https://d3js.org/d3-geo) proyecta las coordenadas y genera trazados para Canvas. Usa [D3 Array](https://d3js.org/d3-array). Se incluyen copias locales de [D3 Geo 3.1.1](../socl/ui/vendor/d3-geo.LICENSE) y [D3 Array 3.2.4](../socl/ui/vendor/d3-array.LICENSE) bajo licencia ISC, con avisos adicionales de GeographicLib en la licencia de D3 Geo y de [InternMap](../socl/ui/vendor/internmap.LICENSE) junto a las bibliotecas.
- **Tipografía y símbolos.** [IBM Plex](https://github.com/IBM/plex) se distribuye bajo OFL 1.1. El empaquetador inserta Sans en los estilos y la consola carga Mono para las lecturas desde `/asset/mono.woff2`. Los [símbolos SVG](../socl/ui/symbols.js) también se sirven desde el proyecto.

[requirements.txt](../requirements.txt) fija versiones y huellas de los paquetes Python para el entorno probado. [package-lock.json](../package-lock.json) registra las dependencias de npm y sus valores de integridad. Las licencias anteriores corresponden a los componentes indicados. Al redistribuir binarios hay que revisar también los avisos de paquetes transitivos y datos de terceros, incluidos los que acompañan a NumPy y al paquete de Open MCT. Antes de actualizar conviene repetir las pruebas de geometría, archivo, control de acceso y recuperación con una copia de los datos.

## Evidencia local de capacidad

Medición del módulo [Flight](../socl/flight.py) en el equipo auditado, con la extensión nativa de SGP4 activa y un hilo de OpenBLAS. La tabla muestra la mediana de cinco lotes por operación. El intérprete y los módulos ya estaban cargados. Los resultados excluyen red, renderizado, escritura en disco del archivo de misión y verificación de sesiones.

| Operación | Iteraciones por lote | Mediana por llamada |
|---|---:|---:|
| Estado orbital, iluminación y tres estaciones en el origen | 100 | 0,712 ms |
| Traza de 201 puntos | 10 | 6,003 ms |
| Próximos pases con el calendario en memoria | 1.000 | 0,0031 ms |
| Crear Flight, calcular los pases sin calendario previo y cerrar | 3 | 26,51 ms |

En la medición inicial de v1, los tamaños lógicos observados fueron aproximadamente 64,4 MiB para `.venv` y 97,7 MiB para `node_modules`. La cifra excluye cachés, navegador, datos de misión y archivos auxiliares. El crecimiento del archivo se debe medir con la cadencia efectiva y el plazo de retención del ejercicio. Por ejemplo, una muestra de 1 KiB por segundo durante 24 horas representaría 84,4 MiB antes de índices, eventos y otras estructuras.

Para repetir la medición, ejecutar en una consola PowerShell temporal desde la raíz del proyecto después de instalar las dependencias.

```powershell
$env:TEMP = $env:TMP = $env:TMPDIR = (Resolve-Path .\.local\tmp).Path
$env:OPENBLAS_NUM_THREADS = '1'
@'
from timeit import repeat
from statistics import median
from socl.flight import Flight
from sgp4.api import accelerated

f = Flight()
print(accelerated, len(f.track(0)), len(f.passes(0)), f.at(0)["link"])

def cold():
    g = Flight()
    g.passes(0)
    g.close()

for expr, n in [('f.at(0)', 100), ('f.track(0)', 10), ('f.passes(0)', 1000), ('cold()', 3)]:
    results = [1000*x/n for x in repeat(expr, globals=globals(), number=n, repeat=5)]
    print(expr, n, round(median(results), 4), 'ms')
f.close()
'@ | .\.venv\Scripts\python.exe -B -
```
