# Registro de validación de SOCL

**Etapa 4.** El [registro de aceptación del centro](etapa4/pruebas.md) cubre 125 pruebas, las aplicaciones oficiales, los reinicios y los controles en vivo. Usá `.\Probar.cmd etapa4` con el centro iniciado.

**Etapa 3.** El [registro de interoperabilidad](etapa3/pruebas.md) reúne la línea base de 63 pruebas, la aceptación de 101, la comparación con Yamcs y el contraste con Zabbix sender. Se reproduce con `.\Probar.cmd etapa3`.

> La [validación de la etapa 2](etapa2/pruebas.md) cubre los modos clásico y modular con `.\Probar.cmd etapa2`. Abajo se conserva la evidencia histórica de Meridiano.

## Cómo ejecutar la validación con Meridiano

El recorrido habitual opera **SOCL Austral · Meridiano**, la interfaz seleccionada para `Iniciar.cmd`. Ejecutalo desde una terminal de PowerShell.

```powershell
# Abrí PowerShell en la raíz del proyecto.
.\Probar.cmd navegador
```

El comando usa bases temporales en G y un puerto efímero en `127.0.0.1`. Consultá la salida de la terminal y las capturas de `.local\capturas`. Para revisar la presentación, compará las ocho vistas con la [guía de Meridiano](manual.md#recorrido-por-meridiano). Los tamaños de referencia de la ventana son 1600 × 1000 en escritorio y 390 × 844 en móvil. La captura de página completa puede superar la altura de la ventana.

Para repetir las pruebas de las tres propuestas históricas, una vez preparado Chromium con el comando anterior, ejecutá `.\ProbarAustral.cmd --salida .local\austral-prueba`. Esta comprobación opcional usa tres misiones independientes y guarda sus capturas aparte. Sin `--salida` reemplazaría las imágenes de `austral\capturas`.

## Meridiano · Resultado del 12 de diciembre de 2026

Pasaron las 31 pruebas de Python y el ensayo integral de Waitress con Chromium. Se usaron cuentas y archivos temporales. Al terminar se comprobó la integridad de la misión de prueba y se cerró su servidor. También pasaron los tres recorridos de comparación de Austral con salida separada.

| Recorrido | Resultado observado |
|---|---|
| [Acceso](capturas/acceso.png) y [Misión](capturas/mision.png) | Ambas familias IBM Plex cargaron y el planisferio se dibujó. El operador ingresó con la TM 31 en Córdoba. Cancelar el ejercicio conservó la revisión de control. |
| [Salud](capturas/salud.png), [Estaciones](capturas/terreno.png) y [Órbita](capturas/orbita.png) | Navegación con una única pestaña activa, señales enlazadas, tabla de pases y geometría. Se recorrieron los ocho destinos en escritorio y [móvil](capturas/movil.png). La comprobación de ancho de Acceso, Misión e Historial se repitió entre 360 y 1600 px. |
| [Alarma](capturas/alarma.png), [Enlace](capturas/enlace.png) y [Eventos](capturas/eventos.png) | THM-01, reconocimiento, aislamiento, enfriamiento y retorno verificado en la TM 94. Los dos telecomandos figuran en las vistas de actividad y bitácora. |
| [Historial](capturas/historial.png) | Temperatura, selector de tensión, filtros, 50 filas en la primera página y 44 en la siguiente. Tras la pérdida de señal en COR, se mantuvo la última trama. El pase de USH comenzó a las 16:27:08 UTC y la consulta de cinco minutos devolvió una sola muestra. |
| [Ingeniería](capturas/ingenieria.png) | Open MCT obtuvo la trama 94, seguida de las 30 muestras de la 95 a la 124 en orden. |
| [Seguridad](capturas/seguridad.png) y sesión | Verificación del archivo desde la interfaz, cierre y acceso de observador. Se comprobaron los controles inhibidos y el rechazo de un intento de avanzar 60 s desde el rol observador, sin cambios en la trama, hora o revisión. |

Se corrigieron dos incidencias del ensayo. La consulta de eventos de la prueba de límite de accesos fallidos usaba el reloj del equipo después de crear la sesión con un reloj simulado. Ahora conserva el mismo reloj durante toda la comprobación. Para evitar una carrera durante el cierre en Windows, el servidor de pruebas cierra el socket desde su propio hilo. Los avisos de rendimiento de lectura de píxeles de Canvas y WebGL durante las capturas no impidieron el recorrido.

## Corrida de referencia de la interfaz original v1

**Resultado del 12 de diciembre de 2026 en Buenos Aires.** Pasaron **31 pruebas de Python** en 5,250 segundos y, por separado, una prueba integral con Waitress y Chromium Headless Shell. El recorrido concluyó con el archivo verificado. En el repositorio Git, `docs/ejecucion.txt` conserva los nombres y salidas de la corrida. La distribución de fuentes excluye ese registro. Sólo se eliminaron los identificadores hexadecimales transitorios de WebGL.

Las capturas de esta corrida se conservan en `docs\capturas\v1`. La hora del sistema ya correspondía al 13 de diciembre UTC durante parte de la validación, todavía 12 de diciembre en Buenos Aires. El escenario comienza el 12 de diciembre de 2026 a las 15:00:00 UTC.

### Evidencia de aceptación de la interfaz original

| Requisito | Evidencia observada | Resultado |
|---|---|---|
| Instalar e iniciar | Instalación desde archivos de bloqueo en G. Prueba adicional de `Iniciar.cmd --escenario` con cuenta temporal, puerto local 8765, portada HTTP, acceso y estado autenticado. | Correcto |
| Recibir telemetría | T+60 s, estación COR, 31 muestras. El reloj en 1× produjo nuevas tramas. | Correcto |
| Visualizar y consultar | Se abrieron ocho vistas y el [mapa de misión](capturas/v1/mision.png). La [vista de historial](capturas/v1/historial.png) mostró 31 filas antes del ejercicio y una serie de 94 muestras al cierre. | Correcto |
| Observar anomalía | Tras `HEATER_FAULT` y un minuto, modo `SAFE`, 54 W y 41,133 °C. [Alarma THM-01](capturas/v1/alarma.png). | Correcto |
| Impedir una maniobra prematura | El servidor rechazó `NOMINAL` mientras el módulo estaba caliente. El reconocimiento conservó la alarma. | Correcto |
| Recuperar y verificar | `ISOLATE` redujo la demanda a 16 W. A T+180 s se obtuvo 35,525 °C, batería al 76,7245 % y retorno a `NOMINAL` en TM 94. Los eventos registraron identidad, orden y verificación. | Correcto |
| Analizar en Open MCT | [Gráfico del cliente de ingeniería](capturas/v1/ingenieria.png). La consulta inicial llegó a la trama 94. Al avanzar otro minuto, el proveedor recuperó las 30 siguientes, de 95 a 124 en orden. | Correcto |
| Distinguir predicción de recepción | Pérdida de enlace en COR, conservación del último dato, rechazo de mandos fuera de pase y adquisición en USH. Consulta histórica del hueco sin muestras. | Correcto |
| Restringir acceso y verificar el archivo | [Panel de ciberseguridad](capturas/v1/seguridad.png), rechazo por rol y origen, límites de acceso, expiración, detección de cambios y bloqueo. | Correcto |
| Reanudar y restaurar | Reinicio pausado, preservación de alarma, recuperación en otro escenario y rechazo de copia incompleta o destino usado. | Correcto |

### Cobertura de la corrida original

| Conjunto | Cobertura |
|---|---|
| [6 pruebas de vuelo](../tests/test_flight.py) | Posición de referencia, eventos al segundo, máscara de 10°, transición diaria, visibilidad simultánea, traza y eclipse vectorizado frente al cálculo escalar. |
| [19 pruebas del motor, API y archivo](../tests/test_core.py) | Energía, temperatura, histéresis, reloj, autorización, ciclo de alarma, cobertura, rechazo de revisión antigua, atomicidad, HMAC, secuencia, cuentas y reapertura. |
| [6 pruebas de administración](../tests/test_cli.py) | Separación entre escenarios, validación de rutas, bloqueo de instancia, coherencia de copias, rechazo de sobrescritura y de destinos dañados. |
| [Servidor de prueba](../scripts/browser_test.py) y [recorrido Playwright](../scripts/acceptance.cjs) | Puerto efímero en `127.0.0.1`, cuenta aleatoria, operación mediante interfaz, vistas a 1440 × 960 y [390 × 844](capturas/v1/movil.png), sesión, actividad del motor, almacenamiento y cierre. Se interceptan solicitudes de las páginas y la prueba falla si el origen difiere del servidor local. |

La comprobación del puerto fijo se realizó adicionalmente con un proceso del lanzador real. Se detuvo al finalizar y se volvió a validar el archivo temporal. El recorrido reproducible usa un puerto efímero para mantenerlo independiente del servicio principal. El alta por terminal se prueba con entrada de contraseña sustituida en la prueba de CLI. Durante la validación no se definieron credenciales para el propietario.

### Incidencias encontradas y repetición

- NumPy 2.5.5 generaba una advertencia de obsolescencia en la búsqueda de eventos de Skyfield. Se fijó NumPy 2.4.6 y se repitieron las seis pruebas orbitales con advertencias de obsolescencia elevadas a error.
- La primera práctica manual intentó retornar a 41,133 °C. El rechazo fue la conducta esperada. La prueba pasó al incorporar el enfriamiento y el control de margen. El cierre de la conexión de pruebas se aseguró antes de descartar la base.
- Los navegadores instalados no aceptaron el perfil temporal en el primer intento de automatización. Se validó con Chromium Headless Shell instalado en G por Playwright, sin usar el perfil personal.
- Open MCT 4.3.1 necesitó compilación dinámica de plantillas Vue. Se verificó una excepción a la política de scripts, `unsafe-eval`, limitada al documento `/mct`. La portada de control la excluye. El adaptador comparte origen y permisos de sesión con el puesto local.
- La marca de la consola y el botón de Misión apuntaban al mismo destino. Se corrigió el selector ambiguo del ensayo. La prueba posterior recorrió todas las vistas.
- La primera comprobación del lanzador consultó el puerto antes de que terminara el arranque. Se repitió con espera de disponibilidad y se trasladó el anuncio de la URL después de abrir el puerto.
- El registro incluye una advertencia puntual de cola de Waitress y avisos de lectura de píxeles WebGL durante las capturas. Las aserciones y la verificación final pasaron. No se estableció una garantía de latencia.

### Alcance demostrado

Se probó el caso de una nave, un proceso, un catálogo de mandos y un escenario de entrenamiento. Los controles de integridad se ensayaron en copias temporales. La geometría se contrastó por consistencia interna, sin mediciones de una estación real. El ensayo de solicitudes del navegador no equivale a capturar todo el tráfico del sistema operativo. No se ensayaron vuelos, hardware, telemetría real, disponibilidad continua, compatibilidad binaria CCSDS/ECSS ni conexión a Wazuh o Zabbix.

El detalle de las hipótesis, umbrales y límites se encuentra en la [arquitectura](arquitectura.md) y en [dinámica de vuelo](dinamica.md).
