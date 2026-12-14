# Observación continua de SOCL con Wazuh y Zabbix

**Alcance comprobado.** El lector local consumió una publicación del observador modular y reprodujo las 39 métricas sin diferencias. La segunda lectura omitió los duplicados y, a los 32 segundos sin renovación, marcó la muestra como vencida. El emisor de SOCL y el cliente oficial Zabbix sender 7.0.32 enviaron datos sintéticos por TCP a un receptor de ensayo en `127.0.0.1`. También se verificaron el JSONL de salida y los predicados de las reglas. **La importación y ejecución en el gestor Wazuh y el servidor Zabbix siguen pendientes.** El entorno carece de Docker y Podman. Se evitó iniciar máquinas virtuales, servicios o agentes en el anfitrión.

## Uso local en Windows

En el repositorio de G con sus dependencias preparadas, iniciá un escenario modular de laboratorio. El ejemplo usa `etapa3`. Si ya está abierto, pasá directamente al lector.

```powershell
.\Iniciar.cmd --modular --escenario etapa3
```

En otra terminal desde la misma raíz, ejecutá el [lector](../../integraciones/conectores.py). De forma predeterminada trabaja sólo con archivos, sin conexiones de red.

```powershell
.\.venv\Scripts\python.exe -B -m integraciones.conectores --escenario etapa3
```

El lector revisa el directorio cada cinco segundos, informa cambios de estado en la terminal y termina con Ctrl+C. Sólo puede haber un lector por escenario. Para comprobar un corte y salir, agregá `--una-vez`. El código de salida 0 indica que pudo procesar ambos destinos según la modalidad elegida. El código 1 indica ausencia, datos vencidos, formato incompatible o fallo de entrega. En modo continuo el lector vuelve a intentarlo.

| Archivo relativo a `.local`                            | Función                                                                                                                              |
| ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------ |
| `observacion\etapa3\eventos.1.jsonl` y `eventos.jsonl` | Lectura, del bloque anterior al actual, de los eventos `socl.audit.v1`.                                                              |
| `observacion\etapa3\metricas.json`                     | Lectura de la última publicación `socl.metrics.v1` con identidad de ejecución y secuencia.                                           |
| `conectores\etapa3\wazuh.jsonl`                        | JSONL normalizado para recolección. Rota al superar 4 MiB y conserva un archivo anterior `wazuh.1.jsonl`.                            |
| `conectores\etapa3\ultimo-zabbix.json`                 | Última muestra válida preparada para entrega. El archivo permanece cuando el productor se detiene. Revisá siempre `observed_at`.     |
| `conectores\etapa3\estado.json` y `lector.lock`        | Cursor, tramos omitidos, ventanas de correlación, última muestra, acuse y bloqueo local del lector. Mantenelos fuera del recolector. |

El consumidor sólo admite proyecciones del [contrato de exportación](../etapa2/exportacion.md) ampliado por el [observador](../../socl/observacion.py). No consulta SQLite ni importa la consola. La identidad del archivo queda fijada al primer origen aceptado. Usá otro nombre de escenario para una rama restaurada. Los archivos de observación y cursor contienen seudónimos correlacionables. Protegé sus permisos y limitá el acceso del recolector a su copia de salida. Los filtros de esquema, las marcas temporales y el cursor no autentican a quien escriba esos archivos.

## Wazuh

La [proyección](../../integraciones/wazuh/proyeccion.py) emite un objeto plano por línea con `socl_stream=socl.wazuh.v1`, `event_id`, tiempos, actor seudónimo, tipo y `socl_signal`. Filtra datos libres, conserva el motivo de rechazo y añade los identificadores válidos de ejecución y orden cuando están disponibles. El [decodificador JSON integrado](https://documentation.wazuh.com/current/user-manual/ruleset/decoders/json-decoder.html) extrae directamente estos campos. Las [reglas XML](../../integraciones/wazuh/reglas.xml) incluyen una regla base silenciosa de nivel 0 y cuatro casos accionables.

| Regla            | Criterio y acción sugerida                                                                                                  |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------- |
| 110711 · nivel 6 | Cinco accesos fallidos del mismo actor en 120 s. Contrastar la actividad con el ejercicio y revisar el estado de la cuenta. |
| 110712 · nivel 6 | Tres rechazos por rol del mismo actor en 60 s. Verificar el rol esperado antes de modificar permisos.                       |
| 110713 · nivel 7 | Fallo explícito de comunicación entre procesos. Verificar el estado del segmento y la bitácora técnica.                     |
| 110714 · nivel 5 | Orden simulada sin verificación satisfactoria. Contrastar el identificador de la orden con el historial y la última TM.     |

Se descartaron umbrales sobre el total histórico. La correlación usa la UTC real de cada evento para que una reproducción rápida o un salto del reloj simulado no multiplique avisos. Los eventos anteriores a 120 s se registran sin abrir avisos nuevos. Un disparo inhibe repeticiones durante 300 s por tipo y, en los dos primeros casos, por actor. Una pérdida de señal prevista, una alarma térmica, el rechazo por falta de enlace y una credencial incorrecta aislada no abren incidentes. Estos umbrales son decisiones del laboratorio y requieren ajuste tras observar ejercicios reales.

Los eventos se deduplican por origen y secuencia, equivalentes a `event_id`. Al reiniciar se comprueba la última línea completa para evitar repetir una escritura interrumpida. `eventos_omitidos` registra secuencias ausentes, incluidas las anteriores a la primera ventana disponible. Para investigar un hueco, conservá el contexto y revisá el lote de exportación por separado. Una rotación o interrupción del agente todavía puede dejar huecos entre el JSONL y el gestor.

**Validación nativa pendiente.** En un laboratorio aislado, revisar que los identificadores estén libres e incorporar las reglas al gestor siguiendo la [guía de reglas locales](https://documentation.wazuh.com/current/user-manual/ruleset/rules/custom.html). Probar línea por línea [logtest.jsonl](../../integraciones/wazuh/logtest.jsonl) en [wazuh-logtest](https://documentation.wazuh.com/current/user-manual/ruleset/testing.html). Para recolección continua, adaptar la ubicación de [agente.xml](../../integraciones/wazuh/agente.xml) a la copia de solo lectura disponible dentro del laboratorio, iniciar el lector del agente antes de aportar eventos nuevos y comprobar la rotación. El fragmento usa [localfile con only-future-events](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/localfile.html) para evitar reproducir el historial al arrancar.

## Zabbix 7.0

La [plantilla de importación JSON](../../integraciones/zabbix/plantilla.json) contiene el maestro de texto `socl.snapshot`, 43 ítems dependientes y seis condiciones. Cuatro ítems identifican el archivo, la ejecución, la secuencia y la UTC de misión. Los otros 39 extraen los valores permitidos de `$.values`. La [definición reproducible](../../integraciones/zabbix/plantilla.py) usa el [formato de plantillas 7.0](https://www.zabbix.com/documentation/7.0/en/manual/xml_export_import/templates) y [preprocesamiento de ítems dependientes](https://www.zabbix.com/documentation/7.0/en/manual/config/items/itemtypes/dependent_items).

| Condición      | Cuándo intervenir                                                                                                                                                                                                                           |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Ausencia       | `nodata` durante 60 s. Revisar productor, lector y receptor. Las demás condiciones se inhiben mientras falten datos. La [evaluación de nodata](https://www.zabbix.com/documentation/7.0/en/manual/appendix/functions/history) es periódica. |
| Integridad     | Una comprobación conocida y fallida. Preservar el archivo y revisar el último resultado. El estado desconocido carece de evidencia para afirmar corrupción.                                                                                 |
| Servicio       | Tres muestras con el mismo proceso o reloj detenido, o con fallo persistente del motor.                                                                                                                                                     |
| Instantánea    | Tres cortes inválidos con procesos sanos, sin duplicar un fallo de integridad confirmado. No interpretar valores retenidos como lecturas actuales.                                                                                          |
| Almacenamiento | Menos de 1 GiB libre en tres cortes válidos. Revisar el volumen antes de continuar el ejercicio.                                                                                                                                            |
| Enlace         | Tres cortes válidos con contacto previsto, sin enlace y con pérdida inesperada marcada por el productor. La edad de TM por sí sola nunca dispara la regla.                                                                                  |

Las condiciones de tres muestras exigen la misma ejecución. Los contadores por tipo son parciales mientras `counters_complete=0`. Las tasas real y simulada se interpretan junto con sus intervalos. Cuando la misión está en pausa, una tasa nula puede ser normal. Programá mantenimiento para una parada deliberada del laboratorio.

**Validación nativa pendiente.** En una instancia aislada de Zabbix 7.0 con base, servidor e interfaz disponibles, importar la plantilla, asociarla al nombre técnico `SOCL-etapa3` y verificar el [ítem trapper](https://www.zabbix.com/documentation/7.0/en/manual/config/items/itemtypes/trapper). El receptor debe ver el emisor como `127.0.0.1`. Prever ese límite al diseñar el aislamiento. El puerto TCP debe estar disponible en el mismo entorno de loopback. Este perfil local usa TCP sin TLS y no permite destinos remotos. Para habilitar el envío, sustituí el comando del lector por el siguiente.

```powershell
.\.venv\Scripts\python.exe -B -m integraciones.conectores --escenario etapa3 --zabbix-port 10051
```

El [emisor](../../integraciones/zabbix/sender.py) utiliza la [cabecera binaria](https://www.zabbix.com/documentation/7.0/en/manual/appendix/protocols/header_datalen) y el [protocolo sender](https://www.zabbix.com/documentation/7.0/en/manual/appendix/protocols/zabbix_sender). Sólo confirma una muestra si el receptor declara una procesada y cero fallidas. La marca local combina `run_id` y `sample_seq`. Si se pierde la respuesta después de aceptar un envío puede haber un reintento duplicado. Se prioriza el corte más reciente, sin cola histórica. El lector descarta muestras con más de 30 s o adelantadas más de 5 s y evita reenviar la última para encubrir una ausencia. Verificar en el servidor los valores dependientes, la apertura y recuperación de cada condición y el silencio durante una pérdida de señal prevista.

## Evidencia reproducible

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_conectores.py -v
```

Las [12 pruebas](../../tests/test_conectores.py) usaron carpetas descartables en G. Los [14 eventos fechados](../../integraciones/wazuh/eventos-prueba.jsonl) produjeron señales en las secuencias 6, 11, 12 y 14. Las otras diez quedaron silenciosas. La [muestra de métricas](../../integraciones/zabbix/metricas-prueba.json) representa una pérdida de señal prevista. El receptor TCP sintético comprobó cabecera, host, clave, contenido, acuse, respuestas truncadas y reintento. Las pruebas contrastan los campos XML y el subconjunto de expresiones usado en la plantilla. Ninguna ejecuta los motores nativos de ambos productos.

### Contraste independiente con el cliente oficial

Desde la raíz del proyecto, ejecutá el [contraste de clientes](../../integraciones/zabbix/contraste.py) sin instalar paquetes ni registrar servicios.

```powershell
.\.venv\Scripts\python.exe -B -m integraciones.zabbix.contraste
```

El contraste requiere dos archivos ya preparados en `.local\etapa3\zabbix` de G, fuera del repositorio versionado. Se contrastó la huella del [ZIP de distribución 7.0.32 Windows AMD64](https://cdn.zabbix.com/zabbix/binaries/stable/7.0/7.0.32/zabbix_agent-7.0.32-windows-amd64.zip) con el campo `sha256` del [catálogo oficial](https://www.zabbix.com/download_agents?version=7.0+LTS) para Windows, AMD64, sin cifrado y formato Archive. Tras verificarlo, se extrajo únicamente `bin/zabbix_sender.exe`. La segunda huella corresponde al archivo extraído localmente. La versión comunicada por el cliente fue 7.0.32, revisión `0d6fa36d0a0`.

| Recurso en G                            | SHA-256                                                            |
| --------------------------------------- | ------------------------------------------------------------------ |
| `zabbix_agent-7.0.32-windows-amd64.zip` | `ad12c94cd2498ab17d704e22408f42513c25dbcb2813b6f8124c1c921dc448d3` |
| `zabbix_sender.exe`                     | `61fbbe42ef9f25fa4b1f42d4dbd7cd715f0deca36512c295d217e7dfb932d756` |

La prueba verifica ambas huellas y compara el ejecutable con su miembro en el ZIP antes de usarlo. Se comprobó que la falta de cada recurso o una huella distinta bloquean el arranque. La prueba no descarga nada. En otro equipo se necesitan copias verificadas de ambos archivos en la misma ruta relativa.

Se invocó [zabbix_sender](https://www.zabbix.com/documentation/7.0/en/manpages/zabbix_sender) con `-z 127.0.0.1 -p PUERTO -T -i -`. El receptor reservó un puerto efímero por caso y recibió, por separado, la trama de cada emisor. Se compararon la cabecera `ZBXD` con indicador 1 y reserva 0, el tipo `sender data`, el host `SOCL-etapa3`, la clave `socl.snapshot`, el instante del dato `1797098520` y los **1.004 bytes coincidentes** de su valor JSON compacto. Para los campos `clock` y `ns` del envío se verificó el formato, pues cada cliente genera su propia hora.

| Acuse del receptor de prueba                                | Salida del cliente oficial | Resultado del emisor SOCL |
| ----------------------------------------------------------- | -------------------------- | ------------------------- |
| 1 procesada, 0 fallidas, 1 total                            | 0                          | Confirma                  |
| 0 procesadas, 1 fallida, 1 total, respuesta global de éxito | 2                          | Rechaza el acuse          |

Ambos casos pasaron. Los acuses proceden del receptor sintético. El resultado verifica el comportamiento de los clientes y deja pendiente la persistencia y evaluación del dato en un servidor Zabbix real.
