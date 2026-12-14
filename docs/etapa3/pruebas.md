# Registro de pruebas de la etapa 3

**Aceptación del 12 de diciembre de 2026 en Buenos Aires.** Las 101 pruebas Python y los recorridos de navegador en ambos modos pasaron. La aceptación adicional ejecutó Packet Viewer, una instancia inicializada de Yamcs y el emisor oficial de Zabbix. Los resultados con servidores de supervisión quedan abiertos.

## Reproducir desde G

Con el [entorno del proyecto](../manual.md#reproducir-la-instalación-en-g), Chromium Headless Shell ya preparado, [Yamcs y Eclipse](yamcs.md#preparación-local) y los [dos archivos de Zabbix](conectores.md#contraste-independiente-con-el-cliente-oficial), ejecutá en PowerShell desde la raíz lo siguiente.

```powershell
.\Probar.cmd etapa3
```

El [lanzador](../../Probar.cmd) corta ante un error. Las pruebas crean misiones y cuentas descartables bajo G. No abren la misión personal. Los lectores de Yamcs se ejecutan en serie sobre copias independientes. `.local\validaciones\etapa3-<fecha-UTC>` conserva `comparacion.json`, `yamcs.jsonl`, `packet-viewer.png` e `instancia.json`. Para considerar aprobada la ejecución completa se requiere código de salida 0, incluidos el contraste de Zabbix y los dos recorridos de navegador. Los avisos de obsolescencia de Security Manager en Java 17 y de rendimiento de lectura de canvas en Chromium aparecieron sin fallos de aceptación.

## Línea base y regresión

Se partió de un árbol limpio en `etapa2/segmento-terrestre`. La referencia anotada `v2.0.0` identifica el commit de cierre `bbd8cca`. Sobre ese contenido, antes de agregar integraciones, `.\Probar.cmd etapa2` pasó las **63 pruebas en 10,046 s** y la aceptación en Chromium clásico y modular. El desarrollo quedó aislado en `etapa3/interoperabilidad-observabilidad`. Para volver a medir exactamente las 63 se necesita aquella referencia. En la rama nueva el descubrimiento de pruebas incluye también las incorporaciones.

En la corrida final de `.\Probar.cmd etapa3`, Python ejecutó **101 pruebas en 13,705 s**. Ese tiempo excluye la ejecución posterior de aplicaciones externas y navegador. Las 38 pruebas adicionales se distribuyen entre [perfil XTCE](../../tests/test_telemetria.py) (7), [observación](../../tests/test_observacion.py) (14), [conectores](../../tests/test_conectores.py) (12), [integración](../../tests/test_interoperabilidad.py) (3) y [distribución](../../tests/test_distribucion.py) (2). La aceptación externa se ejecutó dos veces con éxito.

| Evidencia pedida | Ensayo y resultado |
|---|---|
| Lectura entre herramientas | El [lector Python](perfil.md) interpretó el diccionario sin recurrir al decodificador del emisor. El [visor real](yamcs.md) devolvió 180 filas, 3.420 valores, 14 canales con unidad y los tres pares de igual UTC. Desvío absoluto máximo de 2,27 × 10⁻¹³ frente a una tolerancia de 10⁻⁹. Una omisión o un cambio en hora, unidad, tipo, valor o secuencia se rechazó. |
| Conservación | El [caso de referencia](../../tests/test_referencia.py) mantuvo las cuatro huellas del historial hasta las TM 31, 94, 179 y 180. Las copias del mismo escenario detenido resultaron idénticas. La [aceptación](../../scripts/probar_etapa3.py) cotejó los archivos de misión por SHA-256 antes y después de la exportación y de ambas JVM. |
| Detección de fallos | En un escenario temporal se interrumpió el proceso de enlace y se verificaron su estado y la reversión del paso. Otras pruebas cubren un control ocupado, alteración de un evento, fallos de escritura, huecos de secuencia y recuperación. La pérdida de contacto prevista quedó sin aviso. |
| Exportación y recepción | Con un intervalo acortado a 100 ms para el ensayo, el productor real publicó cortes sucesivos. El conector envió al receptor TCP local las **39 métricas sin diferencias**. Releer el mismo corte no repitió la entrega. A los 32 s de antigüedad se informó falta de muestra reciente. |
| Privilegios | La [instancia](instancia.md) recibió las 180 tuplas en `tm_lote` y cerró en `OFFLINE`. Cero definiciones y flujos de mando, enlaces, procesadores y servicios iniciados. Se exigieron denegaciones de permisos Java. El lector de observación dejó la revisión y el estado de la misión intactos, sin identidad, clave ni sesión de consola en sus salidas. El usuario de Windows sigue siendo común. |
| Meridiano | En clásico y modular se verificaron las ocho vistas en escritorio y móvil, foco, filtros, los dos roles, THM-01, reconocimiento y aislamiento, vuelta a NOMINAL en TM 94, LOS, USH, cierre y verificación del archivo. Open MCT recuperó la historia y las 30 lecturas siguientes. |

El [resultado de Packet Viewer](comparacion.json) y el [resumen de la instancia](instancia.json) son evidencia versionada de este caso sintético. La copia pública omite la captura por privacidad. Se puede regenerar en el entorno de prueba y debe revisarse antes de compartirla. También se repitió el recorrido del visor por separado con `.\Yamcs.cmd meridiano-180` en el equipo preparado. Ese lote local proviene de una misión temporal. La opción manual `--abrir` queda fuera de la aceptación automática.

## Límites de los ensayos defensivos

El [contraste](conectores.md) con Zabbix sender 7.0.32 confirmó los 1.004 octetos del valor enviado y las respuestas ante aceptación y rechazo parcial. Los acuses provinieron del receptor de prueba local. Para Wazuh se cotejaron JSONL y predicados XML con 14 eventos sintéticos. Se produjeron cuatro señales y diez silencios. No se ejecutaron Wazuh Manager, `wazuh-logtest` ni Zabbix Server. Faltan la importación nativa, la persistencia y el ciclo de alertas y recuperación. Los [criterios de aceptación pendientes](README.md#infraestructura-evaluada-y-hoja-de-ruta) identifican la infraestructura necesaria.

## Entrega de fuentes

Después de confirmar los cambios en Git, ejecutá dos veces `.\Distribuir.cmd`. Exigí que ambos recorridos indiquen la misma cantidad de archivos y el mismo SHA-256. La segunda ejecución compara los bytes y conserva la primera salida. El [manual](../manual.md#distribuir-el-código-fuente) especifica las exclusiones y las limitaciones de este control.
