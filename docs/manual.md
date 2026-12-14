# Manual de instalación y operación

## Operar la etapa 4

En la PC preparada, usá `.\Centro.cmd iniciar` para el conjunto y `.\Centro.cmd estado` para comprobarlo. En [Seguridad](http://127.0.0.1:8765/#seguridad) se ven los enlaces y los últimos cortes. La [guía de operación del centro](etapa4/README.md#operar-el-centro) incluye cuentas, arranque selectivo, diagnóstico, medición de recursos, recuperación y cierre. Para preparar otro entorno consultá la [instalación en G](etapa4/README.md#reproducir-la-instalación).

## Elegir el modo de ejecución

`.\Iniciar.cmd` abre la misión principal en modo clásico. Para iniciar la segunda etapa ejecutá `.\Iniciar.cmd --modular --escenario etapa2`. Usá el mismo comando cada vez que quieras continuar en tres procesos. En **Seguridad** aparece el estado de ÑANDÚ-1, el enlace y el motor. El [procedimiento modular](etapa2/README.md) explica cómo verificar el ejercicio y exportar un lote con el escenario detenido. La [aceptación sin descargas](etapa2/pruebas.md) se ejecuta con `.\Probar.cmd etapa2`.

## Operar la etapa 3

Trabajá en la raíz del proyecto en G. Verificá las [herramientas de ingeniería](etapa3/yamcs.md#preparación-local) antes de comparar paquetes. La consola y el conector de archivos funcionan con las dependencias de la etapa 2. La primera ejecución de un escenario nuevo solicita una cuenta de emergencia local. Las cuentas personales de Keycloak funcionan también en escenarios nuevos. El comando siguiente mantiene la identidad Meridiano y arranca la observación automática.

```powershell
.\Iniciar.cmd --modular --escenario etapa3
```

En otra terminal desde la misma raíz, iniciá el lector. Sin opciones de envío trabaja sólo con archivos.

```powershell
.\.venv\Scripts\python.exe -B -m integraciones.conectores --escenario etapa3
```

1. Confirmá que `.local\observacion\etapa3\metricas.json` renueva `sample_seq` y `observed_at` incluso en pausa. Comprobá `snapshot_valid` antes de usar los valores. La [guía de observación](etapa3/observacion.md) distingue el estado del control y la ausencia de muestras.
2. Revisá `.local\conectores\etapa3\wazuh.jsonl` y `ultimo-zabbix.json`. La terminal informa cambios de estado. La caída prevista de enlace no exige intervención. Ante un aviso de integridad, pausá, preservá el escenario y verificá su archivo detenido. Ante un pulso vencido, revisá primero el productor y el disco. Los [conectores](etapa3/conectores.md) explican la entrega TCP opcional a loopback y los límites de retención.
3. Para repetir el caso de 180 lecturas seguí el [patrón de referencia](etapa3/perfil.md#cómo-se-verifica-la-interpretación) con un escenario nuevo. Pausá la misión, cerrá sesión y detené cada terminal con `Ctrl+C`. Para un escenario ya usado se exporta su historial completo.
4. Ejecutá la verificación y exportación en la raíz. Usá un nombre de lote nuevo en cada exportación. El último comando puede repetirse sobre el mismo lote.

```powershell
.\Iniciar.cmd --escenario etapa3 --verificar
.\Iniciar.cmd --escenario etapa3 --exportar-tm lote-01
.\Yamcs.cmd lote-01
```

La entrada queda en `.local\telemetria\lote-01` y las comparaciones en `.local\yamcs\lote-01`. El [visor oficial](etapa3/yamcs.md) lee una copia. La aceptación completa `.\Probar.cmd etapa3` crea su propio caso temporal y no requiere una cuenta personal. Detené otras consolas antes de ejecutar los recorridos de navegador. El comando no descarga dependencias.

## Distribuir el código fuente

Desde un repositorio Git en G con Python disponible, ejecutá `.\Distribuir.cmd`. El [generador](../scripts/distribuir.py) toma exclusivamente el commit `HEAD`, aunque la carpeta de trabajo tenga cambios pendientes. Leé el identificador impreso para confirmar qué versión compartís. En `.local\distribuciones\SOCL-fuentes-<commit>` quedan un ZIP y un archivo `SHA256SUMS`. La repetición compara ambos con los existentes y se detiene si difieren. Para comprobar un ZIP recibido, usá `Get-FileHash -Algorithm SHA256` sobre su ruta y contrastá con una huella obtenida por un canal de confianza.

El inventario admite código, documentación, capturas seleccionadas, recursos de la interfaz, manifiestos de dependencias, plantillas y ejemplos sintéticos identificados. Excluye `.git`, `.local`, el registro histórico `docs/ejecucion.txt`, escenarios, bases, claves, credenciales locales, perfiles, entornos, módulos instalados y binarios externos. Se comprueban las rutas y el contenido del ZIP contra el inventario, incluidas firmas de bases SQLite, claves privadas y algunos formatos de token. Ese filtro no reconoce cualquier secreto escrito dentro de código o imágenes. Revisá los cambios antes de publicarlos. La huella verifica bytes, sin firmar la autoría.

Para usar las fuentes, extraelas en G, prepará las [dependencias locales](#reproducir-la-instalación-en-g) y, para la aceptación de interoperabilidad, los artefactos oficiales documentados. Las fuentes no trasladan una misión ni incluyen un repositorio Git. El [respaldo y la recuperación](#respaldar-y-recuperar) tienen un procedimiento separado.

## Arranque en esta PC

En la prueba original, las dependencias ya estaban instaladas en la raíz del proyecto.

1. Ejecutá **Iniciar.cmd** desde el Explorador o desde PowerShell. No hace falta elevar privilegios.
2. En la primera ejecución aceptá `operador` con Enter o escribí otro usuario. Ingresá dos veces una contraseña propia de 12 a 256 caracteres. La terminal oculta la escritura. Las cuentas se guardan como hashes Argon2id y no hay una contraseña compartida.
3. Cuando aparezca el mensaje de SOCL con la dirección, abrí [http://127.0.0.1:8765/](http://127.0.0.1:8765/) en la misma PC. Usá la dirección numérica exacta. El control de origen rechaza aliases, otros puertos y otros equipos.
4. En **Austral / Meridiano**, ingresá la cuenta creada en la terminal. El planisferio de acceso presenta las estaciones simuladas de Córdoba, Ushuaia y Canarias. Una misión nueva aparece en pausa, en contacto con Córdoba y a las 15:01:00 UTC simuladas. Una misión existente recupera la última transacción y queda pausada.
5. Para la primera práctica, seguí [THM-01](procedimientos.md#thm-01--calefactor-trabado). Para observar la simulación continua, pulsá **1×**.
6. Antes de terminar, **pausá el reloj**. Cerrá la sesión con el icono de salida junto al usuario en la cabecera. En la terminal pulsá `Ctrl+C` y confirmá con `S` si Windows lo solicita. Cerrar la pestaña o la sesión deja el proceso y el reloj en su estado actual.

![Pantalla de acceso local](capturas/acceso.png)

## Recorrido por Meridiano

**Meridiano** es la propuesta A de SOCL Austral, integrada al inicio habitual. Leé primero la cabecera. Identificá tu cuenta y rol, el modo de la nave, la estación, la última trama de telemetría (TM) y la hora UTC de misión. En el pie, confirmá qué escenario estás operando.

Con rol `operador` podés pausar el reloj o elegir **1×**, **10×** o **60×**. A **60×**, cada segundo real equivale a un minuto simulado. Para avanzar **un solo minuto** y quedar en pausa, pulsá **+60 s**. Al confirmar **Próximo pase**, el simulador integra el intervalo hasta la siguiente adquisición de señal y se pausa. El rol `observador` permite consultar la misión sin intervenir.

Las ocho pestañas están arriba. Si la [pantalla es angosta](capturas/movil.png), desplazá la fila horizontalmente para acceder a las últimas. Los enlaces de esta tabla abren capturas de referencia.

| Pestaña | Qué revisar |
|---|---|
| [Misión](capturas/mision.png) | Ubicá la nave y leé la cuenta regresiva hasta la pérdida de señal (LOS) o la próxima adquisición (AOS). Elegí **Batería**, **Temperatura**, **Generación solar** o **Consumo** para abrir su historial. |
| [Salud](capturas/salud.png) | Compará la generación eléctrica con el consumo. Revisá la reserva de batería y la temperatura antes de decidir un cambio de modo. |
| [Estaciones](capturas/terreno.png) | Consultá las ventanas de contacto en UTC y la elevación máxima de cada pase. |
| [Órbita](capturas/orbita.png) | Contrastá posición, altitud, velocidad e iluminación con la traza calculada. |
| [Enlace](capturas/enlace.png) | Comprobá la recepción y las condiciones que habilitan cada telecomando. |
| [Eventos](capturas/eventos.png) | Reconstruí la secuencia de alarma, reconocimiento, envío y verificación de órdenes. |
| [Seguridad](capturas/seguridad.png) | Verificá la integridad del archivo y revisá el estado del servicio y el espacio en disco. |
| [Historial](capturas/historial.png) | Elegí uno de los ocho canales en **Parámetro**. En **Intervalo**, seleccioná los últimos 5 minutos, una hora, 24 horas o hasta 20.000 tramas. Contrastá la curva con la tabla de muestras por hora UTC y secuencia. |

En el mapa, la línea continua muestra los 50 minutos anteriores y la discontinua los 50 previstos. El modelo calcula ambos tramos. El contorno azul es una huella aproximada para una elevación mínima de 10° sobre una Tierra esférica. Se omite cuando abarca un polo. Para confirmar la visibilidad de una estación, usá **Estaciones**.

**Fuera de contacto**, la posición sigue cambiando mientras la última TM conserva su secuencia y aumenta su antigüedad. Para distinguir predicción de recepción, consultá **Enlace** y compará la hora de esa trama con la UTC de misión.

**Open MCT** abre en otra pestaña desde la barra del reloj o desde **Historial**. Consultá [ENG-01](procedimientos.md#eng-01--revisión-en-open-mct) para revisar una maniobra en el cliente de ingeniería. El reloj y los mandos se operan desde Meridiano.

## Reproducir la instalación en G

Para la candidata actual en Windows x64 seguí la [instalación con herramientas verificadas](publicacion/instalacion.md). Las versiones observadas en la [auditoría inicial](auditoria.md) son históricas. El archivo de hashes de Python es específico para CPython 3.12 y Windows x64. Usá una carpeta real, sin enlaces de directorios.

```powershell
# Abrí PowerShell en la raíz del proyecto.
.\Instalar.cmd
.\Probar.cmd
.\Iniciar.cmd
```

- **Instalar** prepara `.venv` sin pip propio y utiliza el pip existente con `--python` para instalar ruedas binarias verificadas por SHA-256. Ejecuta `pip check` y `npm ci` desde el bloqueo de versiones, sin scripts de paquetes. `npm ci` reconstruye `node_modules`. Detené la consola antes de reinstalar. Evitá guardar archivos propios dentro de ese directorio.
- **Iniciar** verifica que estén los componentes locales y se detiene si faltan. La instalación se realiza por separado. Con el entorno preparado, la operación funciona sin conexión a Internet. No utiliza Docker, WSL, servicios de Windows, cambios de firewall ni claves de servicios externos.
- **Probar** usa misiones descartables. `.\Probar.cmd navegador` agrega Chromium Headless Shell, recorre la interfaz y genera capturas. En una computadora nueva, la instalación necesita acceso a PyPI, al registro de npm y, para el navegador de prueba, al CDN de Playwright. La ejecución de la misión no consulta estos servicios.
- `scripts\entorno.cmd` define temporales, cachés, perfil de procesos auxiliares y directorios de dependencias dentro del proyecto. Los ajustes duran lo que dura el lanzador. No cambia las variables globales de Windows.

Si se trabaja con una copia del código, instalá sus dependencias desde los archivos de bloqueo. No traslades un entorno virtual entre ubicaciones. El proyecto reutiliza intérpretes existentes. No incluye un instalador del sistema operativo ni actualiza paquetes globales.

## Cuentas y escenarios

Para el uso cotidiano elegí **Ingresar con Keycloak**. Con una invitación pendiente ejecutá `.\Centro.cmd activar identidad` en una terminal privada. Para altas, cambios de permisos, suspensión y revocación usá `.\Centro.cmd usuarios identidad`. La [guía de identidad](identidad/README.md) explica los permisos por producto y el cierre durante una contingencia.

Administrá las **cuentas locales de emergencia** con ese escenario detenido. El identificador empieza con una letra minúscula y tiene de 3 a 32 caracteres. Admite letras ASCII minúsculas, dígitos, punto, guion y guion bajo. La primera cuenta debe tener rol `operador`. `observador` permite inspección de datos, eventos y Open MCT.

```powershell
.\Iniciar.cmd --cuenta visita observador
.\Iniciar.cmd --cuenta turno01 operador
.\Iniciar.cmd --escenario presentacion-01
```

La orden `--cuenta` pide confirmación para reemplazar una contraseña y asignar el rol indicado si la cuenta ya existe. La administración es local, por lo que conviene limitar el acceso de Windows al proyecto. No se puede degradar al único operador. Tras cinco accesos fallidos en 60 s, esperá un minuto. La sesión vence al cabo de una hora real. La sesión web y el estado del vehículo tienen ciclos independientes.

`--escenario presentacion-01` crea una práctica nueva con cuentas de emergencia, clave y archivo propios. Usar de nuevo el mismo nombre recupera esa práctica. Para abrir la principal, omití `--escenario`. Sólo una ejecución puede escuchar en el puerto 8765. Los identificadores de escenario y respaldo admiten de 1 a 32 caracteres ASCII, comienzan con letra o número y pueden incluir guion y guion bajo. Evitá nombres reservados de Windows. `principal` está reservado para el escenario por defecto.

## Respaldar y recuperar

Con la instancia detenida, este ejemplo verifica la misión principal, crea un respaldo y lo recupera en un escenario independiente.

```powershell
.\Iniciar.cmd --verificar
.\Iniciar.cmd --respaldo turno-01
.\Iniciar.cmd --recuperar turno-01 --escenario recuperado-01
.\Iniciar.cmd --escenario recuperado-01 --verificar
.\Iniciar.cmd --escenario recuperado-01
```

Para respaldar una práctica específica, usá `.\Iniciar.cmd --escenario presentacion-01 --respaldo presentacion-base`. Los nombres de destino deben ser nuevos. La herramienta comprueba la estructura de SQLite, las cadenas de integridad, el padrón y la coincidencia del estado de origen y destino antes de publicar la copia. Las órdenes de copia y verificación terminan sin iniciar el servicio web.

**El respaldo incluye la clave y las cuentas del momento de la copia.** Después de restaurar, revisá los permisos y las credenciales vigentes en ese punto. Conservá el original para análisis. El respaldo en G permite recuperar el ejercicio ante una falla lógica, pero comparte el riesgo físico de la unidad. Una copia antigua válida del conjunto completo puede pasar la verificación HMAC. Para demostrar actualidad frente a ese caso hace falta una referencia externa de confianza.

| Ruta del proyecto | Uso |
|---|---|
| `.local\mission` | Misión principal. Contiene `mission.sqlite`, `integrity.key` y `instance.lock`. |
| `.local\escenarios\<nombre>` | Otras misiones independientes o restauradas. |
| `.local\respaldos\<nombre>` | Copias verificadas. |
| `.venv` y `node_modules` | Dependencias instaladas. |
| `.local\capturas` | Evidencia de las pruebas de navegador. |
| `.local\browsers`, `.local\tmp`, `.local\pip` y `.local\npm` | Herramientas de prueba, temporales y cachés. |

**No borres `.local` al limpiar dependencias.** La base y su clave forman un conjunto. El contenido de estas carpetas queda fuera de Git. Un clon del repositorio no es una copia de seguridad de la misión.

## Controles y diagnóstico

| Situación | Comprobación y respuesta |
|---|---|
| La vista parece fija | Revisá pausa, edad de TM y estación. Al avanzar fuera de pase cambia la geometría y se conserva la última muestra. |
| Servicio local en ejecución, sin acceso | Confirmá la URL exacta, las cookies de sesión y la terminal. Si se inició otra copia, cerrá la instancia anterior. No abras puertos a la red. |
| La acción fue rechazada | Revisá rol, enlace, reconocimiento, temperatura y batería. Si otra pestaña cambió el control, actualizá la vista. Consultá la bitácora antes de repetir. |
| El visor de ingeniería está vacío | Revisá la antigüedad de TM. Elegí **Fixed** en Open MCT y un rango UTC que incluya un pase recibido. Volvé a entrar si venció la sesión. |
| Fallo de integridad o HTTP 503 | Detené el servidor, preservá los archivos y seguí el [procedimiento de recuperación](procedimientos.md#rec-01--interrupción-y-recuperación). Nunca regeneres la clave de una misión existente. |
| Poca capacidad en G | La interfaz avisa por debajo de 1 GiB libre. Pausá y evaluá el espacio antes de generar otra copia. |
| Fin del escenario | El avance termina a los 30 días simulados. Usá un nuevo `--escenario` para otra práctica. |

La cabecera presenta la hora de simulación. En **Seguridad**, el tiempo de actividad del servicio y la hora de verificación corresponden a tiempo real. El indicador de hilo activo puede coexistir con un reloj pausado.

## Comparación histórica opcional

Para ver las tres propuestas originales sin iniciar una misión, abrí [el comparador](../austral/revision.html) desde el Explorador. La consola de uso habitual se inicia con `Iniciar.cmd` y ya incluye Meridiano.

Para ensayar las propuestas de diseño, ejecutá `.\Austral.cmd` desde la raíz del proyecto. Abrí la dirección indicada en la terminal, por defecto [127.0.0.1:8787](http://127.0.0.1:8787/). Usá `operador` y la contraseña temporal que imprime esa instancia. Las tres propuestas comparten una práctica descartable. Pulsá `Ctrl+C` en esa terminal para cerrarla y descartar los cambios. Las [pruebas opcionales de diseño](pruebas.md#cómo-ejecutar-la-validación-con-meridiano) se ejecutan por separado.
