# Wazuh en SOCL-Lab

El visor oficial mostró la alerta **110712** de la secuencia **25** del ejercicio de ÑANDÚ-1. La cuenta de observación de SOCL intentó una acción reservada al operador y recibió HTTP 403. El tercer rechazo por rol en la ventana activó la correlación. El evento se observó a las 03:39:50 UTC del 13 de diciembre de 2026. El Manager lo fechó a las 03:39:56.964 UTC. Esos 6,964 s incluyen el traslado y procesamiento hasta el Manager. La consulta del índice fue posterior.

La [evidencia del índice y de las reglas](wazuh.json) permite comparar el identificador de archivo y la secuencia con la última fila de la captura. Las otras siete filas corresponden a un ensayo marcado con `test_id`. El conjunto contiene datos sintéticos.

![Wazuh Dashboard, vista Discover con las siete alertas de ensayo y el rechazo por rol de la secuencia 25 de SOCL](wazuh-alertas.png)

## Consulta del operador

Con la distribución de laboratorio preparada en G, iniciá el centro y solicitá el usuario de consulta en una consola privada.

```powershell
.\Centro.cmd iniciar
.\Centro.cmd estado wazuh
.\Centro.cmd credenciales wazuh
```

1. Abrí el [Dashboard oficial](https://localhost:18443/) en el navegador. Usa una CA local del laboratorio, sin añadirla al almacén de Windows. Ante una advertencia de confianza, compará la huella SHA-256 del certificado presentado con el resultado del comando siguiente. Si difiere, detené el acceso.
2. Ingresá con `socl_lector`. Elegí **Discover** en el menú y seleccioná `wazuh-alerts-*`. Usá la consulta DQL `rule.groups:socl` y ajustá el intervalo al reloj real del ejercicio. Probá `rule.groups:socl AND NOT data.test_id:*` para excluir los ensayos marcados.
3. Agregá las columnas `data.kind`, `rule.id`, `rule.level`, `data.seq`, `data.socl_signal` y `rule.description`. Para investigar la autorización, expandí la fila y comprobá `data.reason`, `data.archive_id` y `data.event_id`. El gráfico agrupa por hora del Manager. Para analizar la misión usá `data.mission_ms` cuando exista.

```powershell
wsl.exe -d SOCL-Lab -u root --cd / --exec openssl x509 -in /etc/wazuh-dashboard/certs/dashboard.pem -noout -fingerprint -sha256
```

La instalación y el arranque selectivos se hacen mediante `Centro.cmd instalar wazuh` y `Centro.cmd iniciar wazuh`. El inicio selectivo de Wazuh requiere que el productor y el puente estén activos para incorporar datos nuevos. `Centro.cmd detener wazuh` detiene estas cuatro unidades. `Centro.cmd recuperar wazuh` las vuelve a iniciar en orden conservando los datos locales. Se probó la consulta por navegador con credenciales de lectura y el servidor denegó con HTTP 403 la creación de un patrón de índice desde esa cuenta.

## Qué recorre cada dato

| Paso | Componente verificado y límite de confianza |
| --- | --- |
| Proyección | El [conector de la etapa 3](../../integraciones/wazuh/proyeccion.py) recibe `socl.audit.v1` y proyecta `socl.wazuh.v1`. Valida el esquema, el ejercicio y los identificadores. Conserva la referencia seudónima del actor. |
| Entrega | El [puente](../../integraciones/laboratorio/puente.py) envía copias autenticadas por entrada estándar a `SOCL-Lab`. El [receptor](../../integraciones/laboratorio/recibir.py) comprueba firma HMAC, archivo de origen, reloj y secuencia. Escribe `/var/lib/socl/entrada/wazuh.jsonl` como `socl-export:socl-read` con modo `0640`. |
| Recepción local | Wazuh Manager **4.14.11-1** usa su propio `wazuh-logcollector`, identificado como agente local `000` en las alertas. El [archivo de configuración](../../integraciones/wazuh/ossec.xml) selecciona un único flujo [JSON por línea](https://documentation.wazuh.com/current/user-manual/ruleset/decoders/json-decoder.html). El resumen del Dashboard puede indicar cero agentes registrados porque cuenta agentes remotos. No se instala ningún agente en Windows, WSL personal ni en otro equipo. |
| Análisis | `wazuh-analysisd` carga las categorías del producto y las [reglas de eventos](../../integraciones/wazuh/reglas.xml) y [reglas de salud](../../integraciones/wazuh/reglas_salud.xml) del laboratorio. Umbral de escritura 3. Desactivadas las respuestas activas, el alta remota y la recopilación de inventario, vulnerabilidades, registros personales y archivos del anfitrión. |
| Indexación | Filebeat **7.10.2-2** lee `/var/ossec/logs/alerts/alerts.json`. Envía por HTTPS a Wazuh Indexer **4.14.11-1** con una cuenta propia y la cadena de procesamiento oficial del módulo Wazuh **0.5** instalada como `socl-wazuh-alerts`. Se verificó la conexión con TLS 1.3. La plantilla del producto crea índices diarios `wazuh-alerts-4.x-AAAA.MM.DD` con un fragmento primario. |
| Consulta | Wazuh Dashboard **4.14.11-1** se autentica en Indexer y en la API con cuentas de servicio distintas. El usuario `socl_lector` tiene permisos de lectura sobre los índices previstos y objetos del visor. En la API del Manager se aplica el rol `readonly` mediante `run_as`. Sigue el [modelo RBAC de Wazuh](https://documentation.wazuh.com/current/user-manual/user-administration/rbac.html). |

**Alcance del aislamiento.** Dentro de Linux hay procesos privilegiados de instalación y recolección. La separación de la misión depende también de la distribución dedicada, del montaje automático deshabilitado y del canal autenticado. La misión SQLite y su clave permanecen fuera de Linux. El gestor carece de ruta de telecomando en esta integración. El producto activa su [módulo Inventory Harvester](https://github.com/wazuh/wazuh/blob/v4.14.11/docs/ref/modules/inventory-harvester/configuration.md) aunque `syscollector` esté deshabilitado. Se le asignó una identidad de servicio separada para sus plantillas e índices de inventario. En la comprobación de instalación sus trece índices tenían cero documentos.

## Cuándo investigar

La regla 110710 de nivel 0 identifica las entradas ordinarias. Las correlaciones se calculan antes de Wazuh con marcas UTC del productor. Los eventos con más de 120 s de antigüedad no activan alertas retrospectivas. Las cuatro señales de eventos tienen un período de silencio de 300 s tras su activación. Las de salud se emiten al alcanzarse el umbral en muestras consecutivas y distintas de la misma ejecución. Un cambio de ejecución, una discontinuidad o la desaparición de la condición reinicia el recuento.

| Regla | Nivel | Señal | Condición y primera comprobación |
| --- | --- | --- | --- |
| 110711 | 6 | `AUTH_BURST` | Cinco accesos fallidos del mismo actor en 120 s. Comprobar el actor y el horario del ejercicio. |
| 110712 | 6 | `ROLE_BURST` | Tres rechazos por rol del mismo actor en 60 s. Confirmar el rol y el resultado. La denegación no implica que la orden se haya ejecutado. |
| 110713 | 7 | `IPC_FAILED` | Falló la comunicación interna del segmento. Revisar estado de control, enlace y procesos de vuelo. |
| 110714 | 5 | `COMMAND_FAILED` | Falló la verificación de una orden sintética. Contrastar el identificador de orden con los eventos de SOCL. |
| 110715 | 9 | `INTEGRITY_FAILED` | Una validación de integridad conocida falló. Preservar evidencias y aplicar el procedimiento de recuperación del archivo de misión. |
| 110716 | 7 | `PROCESS_DOWN` | Tres muestras consecutivas con control, ÑANDÚ, enlace o reloj sin actividad. Comprobar el proceso y sus dependencias en Zabbix. |
| 110717 | 5 | `LINK_UNEXPECTED` | Tres muestras válidas con contacto previsto, pérdida inesperada, enlace caído y proceso de enlace vivo. Comparar con la ventana orbital. |

En `SOCL HEALTH`, `data.seq` identifica la muestra del observador. En las demás filas identifica el evento del archivo. Una pérdida de contacto prevista, un rechazo por falta de contacto, una alarma térmica de operación o el primer intento fallido permanecen sin alerta de seguridad. El diagnóstico de un fallo requiere contexto del ejercicio.

## Repetir la prueba

La [prueba reproducible](../../integraciones/wazuh/ensayo.py) utiliza el [lote sintético](../../integraciones/wazuh/eventos-prueba.jsonl) de la etapa 3 y compara su proyección con la referencia. Añade tres entradas de salud construidas para el ensayo. Esta parte verifica la recepción de señales de salud ya calculadas. La señal de rol de la secuencia 25 se obtuvo por separado desde SOCL en marcha.

```powershell
.\Centro.cmd iniciar wazuh
wsl.exe -d SOCL-Lab -u root --cd / --exec /opt/socl/wazuh/lab.sh logtest
wsl.exe -d SOCL-Lab -u root --cd / --exec /opt/socl/wazuh/lab.sh ensayo
```

`logtest` ejecuta el [analizador oficial](https://documentation.wazuh.com/current/user-manual/ruleset/testing.html) sin escribir en el canal. `ensayo` repite ese paso y añade 17 líneas marcadas en una sola escritura. Deja alertas visibles hasta que venza la retención. Busca en el índice por el nuevo `test_id` y falla si faltan, sobran o se duplican alertas. Se obtuvieron siete coincidencias y diez silencios. Repetir la consulta tras reiniciar comprueba persistencia sin volver a publicar. Sustituí el identificador de ejemplo por el de tu ensayo.

```powershell
.\Centro.cmd recuperar wazuh
wsl.exe -d SOCL-Lab -u root --cd / --exec /opt/socl/wazuh/lab.sh persistencia 800460eac4674ee28eacbbd40bb9e189
```

Se comprobó la parada completa, la reinstalación sobre el laboratorio preparado y el arranque en frío del centro. La consulta posterior encontró las siete alertas de ensayo y la de rol, sin duplicados. Para validar contratos de forma aislada se ejecutaron también las cinco pruebas de [test_wazuh.py](../../tests/test_wazuh.py). Estas últimas usan dobles de las llamadas de sistema y de red.

## Diagnóstico y conservación

- `available` exige las cuatro unidades activas y una respuesta HTTPS de la pantalla de acceso. `connected` requiere además que la API responda al control de autenticación, que el archivo de entrada sea legible y que el índice admita consultas con el usuario lector. La recepción efectiva se verifica con la alerta y su identificador.
- `input_seq` es el último evento completo reconocido en los 64 KiB finales. `input_at` indica cuándo lo observó SOCL. `last_seq` indica el último evento que produjo una alerta indexada. `received_at` corresponde al tiempo real del Manager en la alerta más reciente. Si esta última es de salud, `sample_seq` identifica su muestra. El estado excluye las pruebas marcadas. Las diferencias de secuencia son normales cuando se descartan eventos por nivel.
- Si falla una entrega, compará el acuse del puente, la entrada del Manager y la búsqueda en el visor. Consultá `Centro.cmd diagnostico wazuh`, `/var/ossec/logs/ossec.log` o el diario local de la unidad afectada. Un agente que desaparece completamente deja de emitir muestras. El control independiente de ausencia corresponde a Zabbix.
- El receptor rota el archivo de entrada al superar 8 MiB y conserva una generación anterior. El recolector intenta recuperar hasta 2 MiB pendientes mediante [only-future-events](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/localfile.html). Un corte prolongado que atraviese la rotación puede dejar huecos. En caso de caída entre escritura y acuse puede haber repeticiones. Verificá origen, secuencia y señal.
- El Manager conserva registros rotados con `monitord.keep_log_days=7`. La política [ISM](https://documentation.wazuh.com/current/user-manual/wazuh-indexer-cluster/index-lifecycle-management.html) `socl-semana` retira índices de alertas y auditoría al cumplir siete días desde su creación, según la ejecución del planificador. Se verificó su asociación, sin esperar el ciclo de siete días. El nodo único carece de redundancia. Conservá una copia protegida y coherente del entorno detenido para recuperación ante pérdida de disco.
- Si se dañan los datos, detené el centro y preservá la distribución antes de intervenir. Recuperá de la misma copia `/etc/socl/wazuh`, las configuraciones y claves de los cuatro productos, `/var/ossec`, `/var/lib/wazuh-indexer`, `/var/lib/filebeat`, los datos de Dashboard y el estado del canal. Una reinstalación repone configuración y reglas. Los documentos eliminados requieren respaldo.

## Instalación y red

[paquetes.sh](../../integraciones/wazuh/paquetes.sh) verifica seis sumas SHA-256, usa paquetes oficiales para amd64 e impide que el instalador del índice reinicie `systemd-sysctl`. La configuración del paquete para `vm.max_map_count` queda enmascarada en el huésped. Se observó el mismo valor 1048576 antes y después. Las unidades no se habilitan en el arranque general. El laboratorio las activa a pedido. Las descargas HTTPS pertenecen a la instalación. Las comprobaciones de actualizaciones de [Manager](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/global.html) y [Dashboard](https://documentation.wazuh.com/current/user-manual/wazuh-dashboard/settings.html) están deshabilitadas.

Los [scripts de configuración](../../integraciones/wazuh/configurar.py) crean credenciales aleatorias bajo `/etc/socl/wazuh` con directorio `0700` y archivo de claves `0600`. Se rotan las cuentas iniciales del Manager antes de abrir su API. Los certificados de servicios locales tienen vigencia de 825 días. La CA privada, credenciales, cachés y bases instaladas quedan fuera de la distribución del código. Los parámetros se basan en las guías oficiales de [Indexer](https://documentation.wazuh.com/current/installation-guide/wazuh-indexer/step-by-step.html), [Manager y Filebeat](https://documentation.wazuh.com/current/installation-guide/wazuh-server/step-by-step.html) y [Dashboard](https://documentation.wazuh.com/current/installation-guide/wazuh-dashboard/step-by-step.html).

Todas las escuchas comprobadas del producto se limitaron a `127.0.0.1` en SOCL-Lab. Dashboard usa 18443, la API del Manager 55000 e Indexer 9200 y 9300. `wazuh-remoted` exige una [conexión configurada](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/remote.html) y escucha en TCP 1514 sobre loopback, sin agentes externos registrados. El alta por 1515 está deshabilitada. Filebeat inicia conexiones locales al índice sin abrir un servidor.
