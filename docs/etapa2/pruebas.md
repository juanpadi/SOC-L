# Validación de la etapa 2

**Resultado del 12 de diciembre de 2026, Buenos Aires** · 63 pruebas de Python aprobadas y dos aceptaciones completas en Chromium. Se preservó la [referencia de 31 pruebas y cuatro puntos de comparación](base.md) obtenida en `47eb61c`.

## Reproducir sin descargas

Con las dependencias y el Chromium local ya preparados en G, ejecutá en PowerShell lo siguiente.

```powershell
# Abrí PowerShell en la raíz del proyecto.
.\Probar.cmd etapa2
```

El [lanzador](../../Probar.cmd) ejecuta las pruebas, la medición y los recorridos clásico y modular. Si falta un componente, se interrumpe. `.\Probar.cmd` ejecuta sólo la suite de Python. La opción histórica `navegador` puede preparar Chromium desde la red y se excluyó de esta validación.

Se usaron archivos temporales en `.local\tmp`, cuentas efímeras y servidores Waitress en puertos de loopback asignados por el sistema. El cliente de navegador intercepta las solicitudes fuera del origen de prueba, las bloquea y las trata como fallos. Ningún paso requiere abrir la misión principal, aprovisionar cuentas personales o ejecutar servicios externos.

## Evidencia automatizada

| Conjunto | Casos | Comprobación |
|---|---:|---|
| [Núcleo](../../tests/test_core.py) | 19 | Interbloqueos, geometría de recepción, recuperación térmica, roles, orígenes, caducidad, revisiones, integridad, reversión y fin de simulación. |
| [Vuelo](../../tests/test_flight.py) | 6 | Posición, trayectoria, iluminación, bordes, estaciones simultáneas y actualización de la agenda. |
| [CLI](../../tests/test_cli.py) | 8 | Respaldo, escenario, cuentas, rutas inválidas, bloqueo de misión en uso, escenario obligatorio para modo modular y exportación sin cambios en los archivos fuente. |
| [Referencia clásica](../../tests/test_referencia.py) | 1 | Cuatro huellas SHA-256 acumuladas de la telemetría de Meridiano. |
| [Procesos y canales](../../tests/test_segmento.py) | 8 | Tres PID diferentes, comunicación real, huellas, trazabilidad TC/TM, terminación, errores y recuperación. |
| [Paquete de telemetría](../../tests/test_paquete.py) | 9 | Vector literal de TM 31, CRC independiente, 608 alteraciones individuales de bit, límites, contadores y rechazos de formato. |
| [Exportador](../../tests/test_exportar.py) | 12 | 2.001 eventos, exclusión de campos, enlace perdido, causas explícitas, correlación, manifiesto, fallo de escritura, publicación concurrente y corrupción. |

La ejecución completa de Python duró 10,543 s en esta PC. La duración excluye el ensayo de rendimiento y el navegador. Se comprobaron además sintaxis y formato con las copias locales de Ruff y Prettier, y diferencias de Git sin errores de espacios.

### Escenarios de fallo

| Condición ensayada | Resultado exigido y observado |
|---|---|
| Mensaje con otra clave, ejecución, dirección o paso, forma JSON ambigua o exceso de tamaño | Rechazo del mensaje. No hay negociación ni reintento con un formato permisivo. |
| En el paso 38 vuelve un paquete previo con CRC correcto durante un avance | Reversión del avance completo, incluido el evento del ejercicio. Se conserva la revisión anterior, se pausa y sólo queda el evento de fallo adicional. Al reiniciar cambia la ejecución y se puede continuar. |
| Salida del proceso de enlace antes de una orden | HTTP 503, estado nominal intacto y TM 31 disponible en el historial. |
| Salida del simulador con el reloj pausado | El hilo detecta la terminación y deja constancia de la falla. |
| Agotamiento de espera simulado al pedir la anomalía | No se confirma la alarma. Control bloqueado. |
| Cambio del calefactor sin orden durante el intervalo sin contacto | El salto al próximo pase se revierte. La ausencia de TM no permite confirmar un cambio discreto imposible. |
| Fallo simulado al validar el saludo | Ambos hijos se cierran. No hay telemetría parcial. El escenario admite un nuevo inicio. |
| Archivo dañado, fallo de sincronización de escritura o lote creado por otro publicador | Se rechaza la publicación y se conserva el destino preexistente. |

Las pruebas combinan terminación de procesos hijos reales de prueba con sustituciones controladas del retorno, la espera o el almacenamiento, según el caso. No se interrumpieron procesos ajenos al ensayo.

## Meridiano y Open MCT

El [servidor de prueba](../../scripts/browser_test.py) y el [cliente de aceptación](../../scripts/acceptance.cjs) completaron las ocho vistas, navegación por foco, filtros, histórico, operador, observador y cierre. Se comprobaron 1600 × 1000 y 390 × 844. Se generan 12 capturas por modo en `.local\capturas` y `.local\capturas-modular`. Cada nueva ejecución sustituye las capturas de ensayo.

En los dos recorridos se observaron TM 31 en COR, TM 62 a 41,133 °C y 54 W, aislamiento a 16 W y retorno nominal con TM 94 tras el enfriamiento. Open MCT consultó el histórico y recuperó las 30 muestras siguientes. Se verificaron pérdida de señal, adquisición en USH y ausencia de mando con rol observador. Al cerrar cada servidor se verificó el archivo. Chromium notificó avisos de rendimiento de lectura de Canvas y WebGL sin abortar la aceptación.

En modo modular se contrastaron la [pantalla de Seguridad](seguridad-modular.png), los dos hijos activos, el paso de arranque, la coincidencia de ejecución con la TM y la huella completa del [vector binario de la TM 31](ccsds-yamcs.md#uso-y-comprobación). Por separado se ensayó [Vector en Salud](vector.md) en el laboratorio de diseño.

## Coste de ejecución observado

El [ensayo local](../../scripts/medir_segmento.py) alterna tres misiones nuevas por modo, sin cuentas ni navegador, con los archivos en el mismo volumen. Mide desde la apertura de un archivo nuevo hasta la TM 31, el primer avance de 60 s y la adquisición desde T+360 s. Los cuatro avances intermedios quedan fuera de la medición. Al omitir los tres cambios de estado del ejercicio térmico, se llega a T+5228 s con la TM **177**. Antes de cerrar se verifica el archivo.

| Mediana de tres ejecuciones | Inicio | Avance de 60 s | Salto a USH | SQLite al cerrar |
|---|---:|---:|---:|---:|
| Clásico | 64,0 ms | 27,8 ms | 20,3 ms | 102.400 bytes |
| Modular | 581,4 ms | 39,8 ms | 98,5 ms | 135.168 bytes |

El inicio incluye el arranque de los dos hijos en el ensayo. La ruta modular intercambia mensajes incluso durante el hueco y archiva trazas por muestra. Los valores ayudan a dimensionar esta demostración en el [equipo medido](../auditoria.md). Tres observaciones cortas no estiman percentiles de latencia, capacidad de una misión de 30 días ni garantías de tiempo real.

## Alcance pendiente

No se ejecutaron Yamcs, Wazuh ni Zabbix. La verificación del perfil de paquetes se limita al lector, escritor y vectores locales. El plan de comparación con lectores independientes figura en [CCSDS y Yamcs](ccsds-yamcs.md) y los contratos de observabilidad en [Exportación](exportacion.md). El entorno excluye satélites reales y radiofrecuencia.
