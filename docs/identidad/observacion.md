# Observar la identidad del laboratorio

El puente envía a Wazuh una selección de eventos reales del dominio `socl` y a Zabbix una medida de la disponibilidad de Keycloak. Funciona aunque la misión esté pausada o falten muestras de telemetría. Usa la hora civil de los equipos y registra los tiempos en UTC. Ninguna de estas observaciones usa el reloj de simulación.

## Despliegue

La preparación de una instalación nueva mediante `.\Centro.cmd instalar` ya incluye el receptor del huésped, la configuración de Filebeat, las reglas y la sonda. El aprovisionamiento de los clientes OIDC y SAML se realiza después, desde [la guía del centro](README.md#instalación-y-operación).

Si venís de la etapa 4 anterior, planificá una ventana para reaplicar la instalación de servicios de laboratorio con el código nuevo. Respaldá previamente los datos y las configuraciones privadas. El procedimiento general puede reiniciar consumidores y volver a generar sus configuraciones. Ejecutá `.\Centro.cmd detener`, luego `.\Centro.cmd instalar servicios` y `.\Centro.cmd iniciar servicios` antes de configurar la identidad. En la instalación preparada se actualizaron sólo el receptor y los componentes de observación afectados, y se validó la recuperación del puente. El procedimiento completo desde una segunda máquina no se ensayó.

## Consulta diaria

1. En [Wazuh Dashboard](https://localhost:18443/app/login) entrá a **Discover**, elegí `wazuh-alerts-*` y filtrá `rule.groups:socl_idp`. Mostrá `data.observed_at`, `data.idp_action`, `rule.id`, `rule.level` y `data.event_id`. Usá `rule.id:110722` para revisar rechazos. Ajustá la ventana al momento de **ingesta** y compará con `data.observed_at` para identificar atrasos.
2. En [Zabbix](http://127.0.0.3:18081/zabbix.php?action=latest.view) seleccioná el equipo `SOCL-infra` y el ítem **Keycloak · disponibilidad**, clave `socl.keycloak`. Consultá **Historial** y **Problemas**. Si falla el proveedor, usá el acceso de consulta local de [Zabbix](zabbix.md) o [Wazuh](wazuh.md).
3. Para verificar el transporte, revisá sólo `identity` e `identity_error` en `.local/etapa4/estado.json`. `accepted` cuenta filas nuevas recibidas en Linux durante el ciclo. Cero es normal si nadie se autentica. `events_error` indica que no se confirmó la lectura del registro e `invalid` cuenta líneas descartadas por tamaño o formato. Un acuse del receptor no garantiza la indexación. Ante diferencias, comprobá los cuatro servicios con `Centro.cmd estado wazuh` y verificá los identificadores únicos en Discover.

## Qué se registra

Keycloak usa `jboss-logging` con la categoría `org.keycloak.events` en DEBUG y salida JSON por línea. El puente comprueba la categoría y la cabecera de los eventos de `socl`. Ignora otros dominios, eventos administrativos ajenos al formato, renovaciones exitosas y toda acción fuera de la lista. Las [reglas de identidad](../../integraciones/wazuh/reglas_identidad.xml) se aplican mediante el decodificador JSON y la regla padre `110720` de nivel 0.

| Regla  | Nivel | Eventos                                                                                                             | Lectura operativa                                                                      |
| ------ | ----- | ------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| 110721 | 3     | `LOGIN`                                                                                                             | Inicio confirmado por Keycloak. No acredita acceso autorizado a la aplicación.         |
| 110722 | 5     | `LOGIN_ERROR`                                                                                                       | Autenticación denegada. Revisá recurrencia y contexto antes de escalar.                |
| 110723 | 3     | `LOGOUT`                                                                                                            | Salida registrada por el proveedor. Las sesiones de las aplicaciones pueden continuar. |
| 110724 | 5     | `LOGOUT_ERROR`, `CODE_TO_TOKEN_ERROR`, `REFRESH_TOKEN_ERROR`, `CLIENT_LOGIN_ERROR`, `IDENTITY_PROVIDER_LOGIN_ERROR` | Revisá el flujo de autenticación.                                                      |
| 110725 | 4     | `UPDATE_PASSWORD`, `UPDATE_TOTP`, `UPDATE_CREDENTIAL`, `REMOVE_CREDENTIAL`, `REMOVE_TOTP`                           | Cambio de credencial. El alta de TOTP puede generar dos eventos diferentes.            |

El nivel 3 permite persistir inicios y salidas ordinarios. Una alerta de este grupo no ejecuta respuestas automáticas. Tampoco representa por sí sola un incidente. Una denegación de permisos en una aplicación después de iniciar sesión puede aparecer únicamente en los registros de esa aplicación.

El esquema `socl.keycloak.v1` contiene `socl_stream`, `idp_realm`, `idp_action`, `observed_at` y `event_id`. Incluye `actor_ref` sólo si el evento trae un UUID de usuario válido. Ambos identificadores usan HMAC-SHA256 truncado a 128 bits con prefijos distintos. El primero identifica una línea en su generación y posición. El segundo permite correlacionar un sujeto dentro del laboratorio mientras se conserve la clave. Se omiten nombre, UUID directo, IP, cliente, mensaje libre, códigos y tokens. Esto limita la atribución por aplicación. La seudonimización conserva datos vinculables. Protegé el registro original en `.local/identidad`, las claves y los cursores del equipo. No los adjuntes a incidencias ni los incluyas en Git.

## Transporte y límites de entrega

- [El lector](../../integraciones/laboratorio/identidad.py) revisa primero `keycloak.log.1` y luego `keycloak.log` cada ciclo del puente, normalmente cada cinco segundos. Lee aproximadamente 1 MiB y hasta 64 eventos por ciclo. Espera líneas completas y descarta las que superen 64 KiB. El cursor de Windows sólo avanza tras validar el acuse.
- [El receptor](../../integraciones/laboratorio/recibir.py) se ejecuta en `SOCL-Lab` como `socl-export` por entrada estándar. Comparte el transporte del laboratorio y separa las etiquetas HMAC de solicitud y acuse. No abre puertos. Valida el esquema `socl.keycloak.delivery.v1`, secuencia creciente, hora de envío dentro de 30 s y hora de sonda de hasta 30 s de antigüedad o 5 s en el futuro. Cada dirección usa su propia etiqueta con la clave común del canal. El HMAC autentica el sobre local y no prueba la integridad del registro original.
- Linux retiene los últimos 256 identificadores para rechazar entregas repetidas. El archivo `/var/lib/socl/entrada/wazuh.jsonl` también recibe eventos de misión. Los de identidad no llevan `seq` ni afectan su cursor. Wazuh Manager, Filebeat e Indexer procesan las filas. En el índice, contá valores únicos de `data.event_id` para medir eventos, especialmente tras reintentos de Filebeat.
- Pueden perderse filas si la rotación supera al lector o cambia el formato de Keycloak. Puede haber duplicados si el proceso se interrumpe entre la escritura y la actualización del cursor o si Filebeat reintenta una entrega. La política de índices de alertas contempla su retiro a partir de siete días de edad del índice. No es un archivo inmutable ni una retención mínima por registro. El historial de Zabbix se configura para siete días con tendencias de 30 días.

## Disponibilidad en Zabbix

El puente consulta `http://127.0.0.4:19082/health/ready` sin proxy, credenciales ni redirecciones, con un segundo de espera por operación. Acepta HTTP 200 con JSON de hasta 32 KiB y `status=UP`. Mide si Keycloak indica que está listo en el equipo donde corre. Un valor correcto no prueba el acceso MFA, un flujo SAML u OIDC completo ni los permisos de los clientes.

Linux guarda `socl.keycloak.health.v1`, `checked_at` en milisegundos Unix y `ready` en `/var/lib/socl/entrada/keycloak.json`. El monitor `socl-zabbix` publica sólo un entero aproximadamente cada dos segundos. El agente comprueba además la antigüedad de esa publicación y consulta el ítem cada diez segundos.

| Valor | Interpretación                                                                                         | Tratamiento                                                                                                             |
| ----- | ------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------- |
| 1     | Sonda válida con proveedor listo                                                                       | Recuperación si había un problema.                                                                                      |
| 0     | Sonda reciente con error HTTP, espera agotada, respuesta incompatible o estado distinto de UP          | Tres ceros consecutivos y agente reciente activan **Keycloak no está listo**, gravedad media.                           |
| 2     | Pulso ausente, inválido o de más de 45 s, o publicación del monitor ausente, inválida o de más de 15 s | Con agente reciente, **falta la sonda de Keycloak**, advertencia. También se aplica si el ítem no recibe datos en 60 s. |

Los disparadores comprueban `agent.ping` en la ventana de 60 s. La pérdida del agente tiene su propio aviso. Ante un 2, revisá el puente, el reloj de Windows y de Linux, `socl-zabbix` y el agente antes de intervenir Keycloak. Ante un 0 sostenido, consultá `Centro.cmd estado identidad` y verificá otra vez el endpoint de disponibilidad.

## Evidencia verificada en SOCL-Lab

Pruebas del 13 de diciembre de 2026, en UTC. Los tiempos corresponden a las muestras guardadas. Pueden variar con el instante de muestreo y la duración del arranque.

| Hora                | Comprobación                                                                                                                                                                                                          |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 04:17:12 a 04:18:32 | Sin sonda, valor 2 y advertencia. Durante el primer arranque apareció un único 0, seguido de 1 a las 04:18:42. No se activó una caída sostenida.                                                                      |
| 04:22               | `wazuh-logtest` distinguió `110721` y `110722`. En el flujo real se observaron siete inicios, una denegación controlada, cuatro cambios TOTP y cuatro actualizaciones de credencial en la entrada y el índice.        |
| 04:31:12            | Durante la parada real de Keycloak, primer 0. El formulario local del Dashboard permitió abrir el visor con permisos de lectura.                                                                                      |
| 04:31:32            | Tercer 0 y apertura del problema de disponibilidad. La advertencia de ausencia de sonda permaneció inactiva.                                                                                                          |
| 04:32:12            | Primer 1 y resolución del problema de disponibilidad. Se comprobaron ambos cambios por `history.get` y `event.get` con la cuenta de consulta.                                                                         |
| 04:35               | Tras recuperar Filebeat se cotejaron 89 identificadores únicos de entrada, 89 en las alertas del gestor y los mismos 89 en el índice. Los 96 documentos del índice incluían siete repeticiones. Se conservaron todos. |

Durante los ensayos, Filebeat 7.10.2 dejó de reenviar al crear hilos en Ubuntu 24.04. Los registros mostraron `pthread_create` con `EPERM` y luego un reinicio por `rseq`. El [instalador](../../integraciones/wazuh/configurar.py) configura sólo `filebeat.service` dentro de la distribución del laboratorio. El filtro `SystemCallFilter=~clone3:ENOSYS` hace que glibc use `clone` desde el primer hilo. `GLIBC_TUNABLES=glibc.pthread.rseq=0` evita que esa unidad solicite el registro opcional de secuencias reiniciables. Se comprobó el proceso activo con `NoNewPrivs=1` y `Seccomp=2`. La política de Filebeat permanece activa. Consultá los informes de Elastic sobre [creación de hilos](https://github.com/elastic/beats/issues/29449) y [registro rseq](https://github.com/elastic/beats/issues/30576), [el comportamiento de glibc 2.39](https://github.com/bminor/glibc/blob/release/2.39/master/sysdeps/unix/sysv/linux/clone-internal.c#L62-L100) y [el filtro por unidad de systemd](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html#SystemCallFilter=).

## Controles ISO/IEC 27001:2022 y referencias

| Anexo A     | Aporte del laboratorio                                                                                     | Límite                                                                                               |
| ----------- | ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| 8.15 y 8.16 | Registro selectivo, consulta de actividad, supervisión de disponibilidad y alerta por pérdida de la sonda. | Requiere revisión humana, pruebas periódicas y definición del escalamiento.                          |
| 8.17        | UTC y validación del desfase de las entregas.                                                              | No configura ni certifica una fuente horaria fiable.                                                 |
| 8.11 y 5.34 | Seudónimos y minimización en el transporte.                                                                | El archivo original sigue siendo sensible. La retención y el acceso deben justificarse según el uso. |
| 5.33        | Canal autenticado, permisos del laboratorio y políticas de retención.                                      | No hay almacenamiento inmutable ni garantía de entrega exactamente una vez.                          |

Esta correspondencia técnica requiere evaluación de riesgos y declaración de aplicabilidad antes de usarse en un sistema de gestión. Véanse [ISO/IEC 27001:2022](https://www.iso.org/standard/27001), [ISO/IEC 27002:2022](https://www.iso.org/standard/75652.html) y la [nota de auditoría de ISO/IEC JTC 1/SC 27 sobre el Anexo A](https://committee.iso.org/files/live/sites/jtc1sc27/files/resources/ISO-IECJTC1-SC27-WG1_N3297_Auditing%20Practices%20Note%20-%20Annex%20A.pdf). No constituye certificación.

Los contratos locales se apoyan en la documentación de [disponibilidad de Keycloak](https://www.keycloak.org/observability/health), [formato y filtros del registro](https://www.keycloak.org/server/logging), [Logging Event Listener de Keycloak](https://www.keycloak.org/docs/latest/server_admin/index.html), [reglas XML de Wazuh](https://documentation.wazuh.com/current/user-manual/ruleset/ruleset-xml-syntax/rules.html), [UserParameter de Zabbix 7.0](https://www.zabbix.com/documentation/7.0/en/manual/config/items/userparameters) y [funciones de historial de Zabbix](https://www.zabbix.com/documentation/7.0/en/manual/appendix/functions/history).
