# Aceptación del centro de operaciones

El **13 de diciembre de 2026** en Buenos Aires se verificó el conjunto instalado en G. La [referencia de etapa 3](../etapa3/pruebas.md) se preservó en el tag anotado `v3.0.0` sobre `e72502e`. Se inició una rama independiente `etapa4/centro-de-operaciones`. La repetición previa de `.\Probar.cmd etapa3` completó las 101 pruebas en 15,336 s y los dos recorridos de navegador.

## Resultado y repetición

Con el [entorno preparado](README.md#reproducir-la-instalación), abrí una terminal en la raíz del repositorio en G.

```powershell
.\Centro.cmd iniciar
.\Centro.cmd diagnostico
.\Probar.cmd etapa4
```

La primera aceptación conjunta completó **125 pruebas Python en 14,975 s**. A las 101 anteriores se sumaron [7 del centro](../../tests/test_centro.py), [9 de Yamcs](../../tests/test_servidor_yamcs.py), [5 de Wazuh](../../tests/test_wazuh.py) y [3 del lector de Zabbix](../../tests/test_zabbix_monitor.py). Ese tiempo excluye aplicaciones externas y navegador. Después se ejecutaron los lectores y el cliente nativo de la etapa 3, el [diagnóstico en vivo](../../integraciones/laboratorio/aceptacion.py), la medición del segmento y los recorridos Chromium clásico y modular. La orden terminó con código 0. Las pruebas de unidad operan con archivos temporales. La aceptación en vivo consulta el centro ya desplegado.

| Criterio | Evidencia observada |
|---|---|
| 1. Telemetría de ÑANDÚ-1 | El [ejercicio](../../scripts/ensayo_centro.py) se ejecutó sobre una misión modular nueva en cuatro cortes de 31, 94, 179 y 180 TM. Las cuatro huellas coincidieron con la regresión de Meridiano. El [gráfico de Zabbix](zabbix-metricas.png) registró la evolución. |
| 2. Ingeniería persistente | [Yamcs 5.14.2](yamcs.md) recibió los 180 paquetes. Se comprobaron 540 valores de secuencia, temperatura y modo por Replay, con tres pares de UTC compartida y dos alarmas. La [evidencia de reinicio](yamcs-persistente.json) conserva la huella del lote. El [lector offline anterior](../etapa3/yamcs.md) contrasta los 19 campos y unidades. |
| 3. NASA Open MCT | Ambos recorridos consultaron el historial y las 30 recepciones posteriores. La [vista de ingeniería](mct.png) se abrió en la misma sesión que Meridiano. Después de recuperar el centro, la consulta confirmó la TM 180. |
| 4. Detección e indexación | El [registro de Wazuh](wazuh.json) incluye `wazuh-logtest` y el flujo Manager, Filebeat, Indexer y Dashboard. La regla 110712 correlacionó tres rechazos de rol y produjo la alerta del evento 25. Otros 17 eventos de ensayo marcados produjeron siete alertas y diez silencios. Las ocho alertas quedaron [visibles en el Dashboard](wazuh-alertas.png). |
| 5. Supervisión | [Zabbix 7.0.32](zabbix.json) recibió la muestra real, los 39 dependientes y los cuatro metadatos con cero discrepancias. Se probaron activación y recuperación de los seis disparadores en un host de ensayo. El caso de LOS previsto quedó en silencio. Se observaron 12 ítems de infraestructura en otro host. |
| 6. Persistencia | El reinicio separado de Zabbix conservó los bytes de la muestra 54 y se recibió la 57. Wazuh recuperó sus ocho alertas sin duplicación en el ensayo. Tras arranque en frío y recuperación conjunta, Yamcs conservó el mismo SHA-256 de TM. La [verificación posterior](diagnostico.json) confirma la regla 110712, el acuse de 32 eventos y 39 métricas. |
| 7. Autoridad | El visor de SOCL obtuvo HTTP 403 en tres solicitudes de verificación. No cambiaron revisión ni TM. Se verificó la separación de cookies en los tres enlaces. Yamcs tiene un solo enlace de entrada, cero mandos y dos identidades de lectura sin privilegios de escritura. Los visores de Wazuh y Zabbix no tienen permisos de edición. |
| 8. Regresión | Pasaron las ocho vistas de Meridiano en escritorio y móvil, ambos roles, THM-01, reconocimiento, aislamiento, vuelta a NOMINAL, LOS, USH, filtros, foco y cierre con verificación. Se preservó el motor de misión y la dinámica orbital. |
| 9. Recursos | El [muestreo conjunto](recursos.json) terminó con 11,818 GiB de RAM disponibles y 403,845 GiB libres en G. La captura corresponde al escenario pausado con servicios activos. |

### Pruebas de reinicio y datos recuperados

- `.\Centro.cmd detener` demoró 9,01 s. Con el escenario detenido se ejecutó `.\Iniciar.cmd --escenario etapa4 --verificar` y se confirmó la integridad. Tanto la distribución personal como `SOCL-Lab` figuraban detenidas antes de volver a arrancar.
- El primer arranque en frío demoró 42,26 s hasta la consola y las unidades activas. El primer corte aún podía mostrar ausencia de métricas de Zabbix. La versión final del iniciador espera además una entrega y el diagnóstico de los consumidores.
- Se repitió `.\Centro.cmd instalar` en 59,11 s sobre el laboratorio existente. Se conservaron el archivo de Yamcs y la alerta 110712. Se verificó otra muestra de Zabbix con los 39 valores.
- `.\Centro.cmd recuperar` completó cierre, arranque, diagnóstico de disponibilidad y acuse en 66,50 s. Tras la recuperación, `.\Centro.cmd diagnostico` comprobó el avance de los cortes 2 a 4 y cero huecos en la entrega. No se reinició Windows. La distribución personal permaneció detenida.
- El [ensayo de navegador](../../scripts/centro.cjs) comprobó los enlaces, la sesión de Open MCT y la [vista móvil](integraciones-movil.png). Para repetirlo exclusivamente en esta demostración, con su cuenta original, usá `node.exe scripts/centro.cjs` desde un entorno con Playwright de G preparado. El argumento opcional `rechazos` genera tres entradas reales de auditoría en la misión de prueba. La inhibición temporal de avisos sigue vigente.

## Recursos

El equipo relevado utiliza Windows 11 Pro x64, Ryzen 5 8400F con 6 núcleos y 12 hilos, 31,59 GiB de memoria visible, WSL 2.7.12 y Ubuntu 24.04.5 amd64. Antes de desplegar se observaron 17,7 GiB de memoria disponibles y 414 GiB libres en G. El hipervisor ya estaba activo. Se usó el JRE 17.0.8.1 existente. El [manual de Yamcs](yamcs.md) explica las restricciones de Java 17.

El [medidor](../../integraciones/laboratorio/medir.py) observó 30,77 s con todos los servicios activos y la simulación en pausa en USH. El observador avanzó del corte 6 al 12. Durante ese intervalo se abrió Meridiano y Open MCT en Chromium. El porcentaje CPU por componente se calcula sobre la capacidad de los 12 hilos. El uso de memoria corresponde al final de la ventana.

| Medición | Resultado |
|---|---:|
| CPU ocupada de todo Windows, incluidos otros programas | 31,72 % |
| SOCL, tres procesos y lanzador | 123,8 MiB de memoria residente |
| Puente y soporte local | 73,1 MiB |
| JVM de Yamcs | 254,7 MiB |
| Máquina WSL compartida, con la distribución personal detenida | 6.325,4 MiB |
| Wazuh Indexer dentro de WSL | 1.401,9 MiB en su grupo de control |
| Wazuh Manager y Dashboard dentro de WSL | 221,9 y 174,1 MiB |
| PostgreSQL y Zabbix Server dentro de WSL | 97,9 y 42,4 MiB |
| Tamaño del VHDX en G | 8,23 GiB |
| Directorio del servidor Yamcs | 0,047 GiB |

Las filas de procesos Linux están incluidas en WSL. No se suman dos veces. El [informe JSON](recursos.json) detalla por separado el tiempo de CPU de cada servicio y el espacio utilizado. El porcentaje global del anfitrión incluye otras actividades. Esta prueba demuestra margen para esta sesión. No mide picos durante varios días, ingestión continua a velocidad máxima ni coexistencia con otra distribución pesada. La retención de siete días se verificó en la configuración, sin esperar una semana. El lanzador completo comprueba un margen de 8 GiB de memoria antes de levantar el soporte desde cero y 5 GiB libres en el volumen para el arranque ordinario. Son guardas locales. El despliegue inicial requiere más espacio que el umbral de arranque.

## Tareas posteriores

Repetir la medición con sesiones largas, aceleración y mantenimiento de históricos. Revisar las políticas al vencer su primer ciclo. Validar restauraciones de los archivos externos en un aislamiento independiente antes de ofrecer recuperación ante pérdida de disco. Revaluar aislamiento de identidades y JVM antes de ampliar el alcance local. El [perfil de TM](../etapa3/perfil.md) conserva su alcance experimental.
