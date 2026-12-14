# Investigación con las interfaces oficiales de Tierra

## Cómo comprobar una alerta en el turno

**El inventario de hardware y sistema, el escáner de vulnerabilidades y la evaluación de configuración SCA no están habilitados en este ejercicio.** Los avisos de datos insuficientes, los ceros del panel de vulnerabilidades y la restricción de SCA de la ficha del agente deben interpretarse dentro de ese límite. No permiten afirmar que el equipo carezca de problemas. Usá el estado de conexión y la última comunicación para la disponibilidad del agente. Para investigar cambios usá las alertas y sus huellas.

1. En Cyber Range, abrí Wazuh desde el Hub. La copia crea bajo demanda el Indexer y Wazuh Dashboard. Esperá la comprobación del índice y del acceso. La supervisión del segmento continúa durante ese proceso.
2. En **Discover**, ajustá el intervalo para cubrir el incidente. Consultá `rule.id: 550 AND agent.name: "terminal-aula"`. Expandí la fila para contrastar `timestamp`, `syscheck.path`, `syscheck.sha256_before` y `syscheck.sha256_after`. Conservá el identificador del evento. Para ver los eventos de directorio, quitá el filtro de agente y buscá `rule.id: 110752`.
3. En **Threat Hunting**, revisá la evolución y el reparto por agente. Abrí **Events**. En **File Integrity Monitoring** el filtro de grupo `syscheck` muestra altas y cambios. Comprobá si hubo una segunda alerta de cambio con el hash de referencia. Una alerta de modificación por sí sola no prueba la recuperación.
4. En **Endpoints** buscá `terminal-aula` con ID `001`. Comprobá estado, versión, dirección y última comunicación. La ausencia de clúster en el gestor único puede aparecer como `undefined` en la columna propia del producto.
5. En Zabbix, el tablero **Ground Segment Operations · SOCL** ofrece el estado de la estación. En **Monitorización → Problemas** revisá el intervalo. En **Equipos** abrí el enlace de **Datos más recientes** de la fila `SOCL-Aula` para aplicar el filtro. En **Paquetes transportados → Gráficas** comprobá la serie. Elegí **Mostrar como → Valores** para inspeccionar las muestras con hora y valor. Los gráficos y FIM tienen reloj del entorno Linux. La edad de TM se calcula sobre el tiempo de misión.

Una cuenta de consulta puede usar estas vistas dentro de su ejercicio. Los botones de administración, edición, exportación o generación de informes que los productos muestran por defecto no implican autorización. El visor de Operaciones sólo crea Zabbix. Para obtener Wazuh hace falta el segmento Cyber Range.

## Hallazgos y cambios

Antes de modificar el código, el proxy sólo permitía entrar a Discover. Faltaban las rutas de Threat Hunting y FIM, la lectura de `/hosts/apis`, la comprobación del gestor y las consultas de su API. La carga de archivos estáticos o un HTTP 200 del documento HTML no comprobaban la investigación. El navegador del ensayo previo mostró Discover con dos eventos, sin un recorrido funcional de las demás vistas. La copia de referencia tardó 46,6 s en iniciar el segmento y alcanzó los 89,5 s acumulados al tener el visor.

En Zabbix se abrió Datos más recientes con la sesión vigente. Al hacer vencer únicamente el reloj local del puente de prueba, la misma vista devolvió un 403 sin cuerpo. Se reprodujo una causa suficiente. No hay una traza de aquella guardia del usuario que permita atribuirle con certeza ese origen. Se observó además una ráfaga de peticiones al cambiar de tablero que podía agotar instantáneamente las doce plazas del puente y dejar recursos JS sin cargar. La admisión espera hasta cinco segundos manteniendo el máximo de E/S.

### Sesiones y límites

- El Hub entrega una autorización de un uso con límite de 45 s en el fragmento de la URL. El puente limpia el fragmento antes de la navegación. Cada origen usa su propia dirección de loopback y una cookie opaca `HttpOnly`, `SameSite=Strict`. Las contraseñas y cookies de acceso de los productos se conservan en la copia. El complemento oficial de Wazuh usa su token de la API con el contexto de lectura asignado.
- El puente comprueba la autorización central en cada solicitud. Sólo la actividad autorizada renueva la vigencia local de quince minutos. Las actualizaciones automáticas de las vistas también son actividad. El máximo desde el canje es de cuatro horas y el Hub puede retirar el acceso antes. La cuenta nativa de Zabbix mantiene su propio cierre automático de quince minutos.
- Si falta la sesión o venció, la respuesta local es 401 y se indica volver al Hub. Una autorización revocada o una operación denegada da 403. Si falla el servicio se responde 503. Abrí de nuevo desde el Hub tras identificarte si corresponde. No se reenvían operaciones al reautenticar. Las peticiones en segundo plano pueden mostrar el aviso nativo del producto. Un cambio de autorización no puede borrar lo que ya fue mostrado, capturado o descargado.
- El transporte HTTP se limita al loopback del equipo de aula. No se creó una entrada para conexiones de red externas. No utilizar esta configuración como acceso remoto multiusuario. El Hub controla el sujeto y los roles de cada turno. El ensayo aislado de los puentes usa dos identidades ficticias y una retirada explícita de autorización.

### Guardia de más de quince minutos

En la ejecución local `dd9b80b47dcbe94384dd77c3913a71ce`, el 14 de diciembre de 2026 de 05:27:36 a 05:43:53 UTC, dos navegaciones activas y dos testigos ociosos compartieron una copia aislada sin sesiones del operador. El ensayo usó el reloj real sin adelantarlo. Antes de las recargas se registró una modificación y una restitución FIM del archivo de ejercicio.

| Comprobación | Zabbix 7.0.32 | Wazuh Dashboard 4.14.11 |
|---|---|---|
| Navegación a los 0, 237, 472, 707 y 927 segundos | Datos más recientes accesible | Discover con regla 550 visible |
| Testigo sin uso desde el canje, tras 927 segundos | 401 con mensaje de vencimiento | 401 con mensaje de vencimiento |
| Retirada del permiso del lector activo | 403 | 403 |
| Nuevo acceso con autorización vigente | Verificado | Verificado |

El ensayo prueba el puente y las interfaces originales. Utiliza la función de vigencia del lanzador con un permiso de ensayo controlado por el proceso. No mide la latencia de propagación de una baja en Keycloak ni reproduce cuatro horas de guardia. El límite absoluto se comprobó de forma determinista en la prueba de unidad. Las modificaciones posteriores de la consulta de inventario y los metadatos del índice no forman parte de esta medición.

### Controles en los productos

| Capa | Controles aplicados en la copia |
|---|---|
| Linux | Cada inicio abre una restauración descartable de la copia autenticada. Directorio temporal distinto, red, procesos, IPC y montajes propios. El gestor y la base Zabbix inician en paralelo. La clave de agente debe corresponder a `001 terminal-aula`. |
| Zabbix | Grupo limitado a lectura de `SOCL-Aula`, tablero privado compartido en lectura. Se verifican los permisos devueltos por la API. Sólo cuatro secciones de monitorización, sin acciones administrativas ni API de usuario. Lista positiva de acciones PHP, consultas RPC y tipos de histórico. Se desactiva la consulta de actualización en la configuración privada del servidor. |
| Wazuh Manager | Política y relación RBAC creadas en la copia. La configuración exige `run_as`. La API identifica al lector por su rol de backend. Sólo consultas de estado, agente, grupo y FIM. El puente verifica también la operación GET interior de `POST /api/request`, recurso y filtros. El servicio de comprobación sólo recibe el identificador `default`. Se descartan direcciones de conexión recibidas del cliente. |
| Wazuh Indexer | Proceso con datos nuevos, índice aleatorio por sesión de escenario, catálogo y plantilla del escenario. El rol de consulta no escribe en el índice. Se comprueba un conteo permitido, otro índice denegado y una actualización denegada sobre un ID imposible, sin creación automática. Sólo el publicador inserta la proyección de eventos admitidos, por hash. El lector puede consultar metadatos de la interfaz y tiene permisos de lectura del espacio global de esta copia. |
| Wazuh Dashboard | El arranque crea las vistas de datos antes de entrar el primer lector. Los campos se derivan de un esquema estricto. Se desactiva el refresco de campos que intentaría editar la vista con la cuenta de consulta. Se mantienen la verificación de plantilla y la validación del gestor. La ficha admite agregaciones de alertas del índice propio y consultas de sus cinco alertas recientes. |

El índice acepta únicamente eventos nuevos del segmento de esta instancia, alertas de identidad del realm de aula y FIM de dos rutas explícitas. No se copia el registro completo ni se inventan alertas para rellenar gráficas. La ficha del agente consulta automáticamente tres esquemas auxiliares de Wazuh. Sólo se preparan sus nombres privados y campos de sistema, hardware y vulnerabilidades, con escritura bloqueada y recuento cero verificado. El rol recibe permisos de metadatos y únicamente las búsquedas necesarias para dibujar las gráficas vacías de esos nombres exactos. La [seguridad a nivel de documento de OpenSearch](https://docs.opensearch.org/2.19/security/access-control/document-level-security/) aplica DLS con `match_none` en cada esquema auxiliar. No se concede GET de documentos ni escritura. Al arrancar se comprueba por separado con el lector que el GET y la actualización de un identificador inexistente, sin inserción automática, devuelvan 403. Un resultado diferente bloquea la disponibilidad del visor. El registro de las tres verificaciones se guarda en `index.controles` dentro de `visor.json`. No se habilita el envío de información del anfitrión, la lectura de documentos de otros ejercicios, la ingesta de muestras ni las estadísticas históricas del clúster. No hay continuidad de documentos entre copias. Cada nueva práctica debe partir de estado verificado.

Las comprobaciones se basan en la [navegación de Wazuh Dashboard](https://documentation.wazuh.com/current/user-manual/wazuh-dashboard/navigating-the-wazuh-dashboard.html), los [ajustes de Dashboard](https://documentation.wazuh.com/current/user-manual/wazuh-dashboard/settings.html) y el [modelo RBAC del gestor](https://documentation.wazuh.com/current/user-manual/api/rbac/how-it-works.html). Para Zabbix se contrastaron el [modelo de roles 7.0](https://www.zabbix.com/documentation/7.0/en/manual/api/reference/role/object), la [sesión del usuario](https://www.zabbix.com/documentation/7.0/en/manual/api/reference/user/object) y la [navegación de Datos más recientes](https://www.zabbix.com/documentation/7.0/en/manual/web_interface/frontend_sections/monitoring/latest_data). Las rutas internas se comprobaron contra las versiones instaladas del laboratorio. Habrá que repetir el recorrido al actualizar cualquiera de los dos productos.

## Reproducción

Desde la raíz en CMD, con el navegador de ensayo y la copia autenticada ya disponibles en la unidad local del proyecto. Esta validación se ejecutó en G.

```cmd
call scripts\entorno.cmd usar
.venv\Scripts\python.exe -B -m unittest tests.test_tierra9_vistas tests.test_tierra8_acceso
.venv\Scripts\python.exe -B -m integraciones.tierra.visor --validar-copia cierre-01 --investigar
.venv\Scripts\python.exe -B -m integraciones.tierra.visor_guardia --validar-copia cierre-01
```

El recorrido estándar usa las direcciones del aula libre. La guardia usa otras direcciones de prueba y un proceso separado. Ambos escriben en una subcarpeta nueva de `.local\etapa8\tierra\`, ubicación existente del entorno profesional. El archivo `visor.json` contiene los resultados y las huellas de las capturas PNG. `guardia.json` contiene los intervalos reales y los estados de las dos sesiones de prueba por producto. Los artefactos identificables de la instalación se conservan fuera de Git.

## Evidencia de navegación y aislamiento

La ejecución `fce71ca09fc759f1213a6960aeed88ab` empleó Playwright con un perfil de ensayo nuevo y el respaldo verificado `cierre-01`. Para no interferir con otras prácticas los puentes de esta ejecución usaron exclusivamente `127.0.0.33` y `127.0.0.34`. El cambio sólo afectó al proceso de ensayo. Se verificaron los seis recorridos de Zabbix y ocho comprobaciones visuales de Wazuh con las aplicaciones originales.

| Aplicación | Evidencia positiva | Acciones rechazadas |
|---|---|---|
| Zabbix | Panel con 3 tramas recibidas, Problemas, Equipos, Datos más recientes, gráfico con imagen decodificada y una fila del histórico con valor 3. | HTTP 403 al intentar modificar usuarios, tablero, equipo o utilizar la API de administración. |
| Wazuh | Discover, búsqueda por agente y regla, Threat Hunting y FIM con sus pestañas Events, agentes y ficha individual con estado activo. | HTTP 403 sobre modificación de regla, usuario, configuración, administración de agentes, edición de patrón, consola administrativa y carga de datos de ejemplo. |
| Indexer | Recuento del índice de la copia y tres esquemas auxiliares con cero documentos. | Otro índice, actualización de alerta y tres pares de GET y UPDATE por documento denegados. |

El recorrido terminó sin errores JavaScript, respuestas HTTP denegadas inesperadas ni peticiones a otros orígenes. Cada apertura verifica la sesión del lector. Cada cierre de autorización de la prueba impide la siguiente solicitud. La modificación de `presentacion.txt` y su restitución generaron dos alertas 550 con hashes distintos. La versión restituida coincidió con la referencia. El ensayo verifica este trayecto de observación de Tierra. El procedimiento manual de restauración y el contraste con la misión corresponden al ensayo integrado del incidente.

## Rendimiento medido

| Medición de la misma ejecución | Resultado |
|---|---:|
| Arranque del segmento desde copia, hasta interfaz de Zabbix y transporte disponibles | 37.031 s |
| Fase Linux en paralelo, incluida en el arranque | 8.711 s |
| Zabbix / gestor Wazuh dentro de esa fase | 3.127 s / 8.708 s |
| Indexer y Dashboard en el primer pedido, tiempo adicional | 42.219 s |
| Memoria PSS de los procesos de Tierra al inicio / final | 461213 / 1819537 KiB |
| CPU acumulada del espacio de procesos al inicio / final | 24.98 / 112.18 s |
| Almacenamiento final PostgreSQL / cola Wazuh / alertas / índice | 180464 / 120540 / 240 / 1208 KiB |

El tiempo frío incluye verificar y reconstruir la copia. Iniciar el gestor junto a Zabbix y preparar las identidades mientras sube el Indexer reduce esperas. La fase inicial quedó por debajo de los 46,6 s vistos antes del cambio en este equipo. La posterior consulta del Dashboard ya disponible marcó 0.0 s con redondeo a cuatro decimales. Esta consulta sólo comprueba el mismo servicio vivo. Una apertura de práctica o una transición entre escenarios incluye operaciones adicionales y no se deduce su duración de esta medición. Al iniciar desde cero se exceden los objetivos de 15 y 20 s.

La CPU es la suma aproximada de tiempo de usuario, sistema y descendientes terminados de los PID del espacio aislado. La PSS reparte la memoria compartida. El disco se midió sobre directorios de datos independientes de la copia. Estas muestras excluyen Windows, el navegador, el respaldo cifrado y otros turnos. No representan máximos ni el tamaño total del disco virtual.
