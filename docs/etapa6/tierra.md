# Administración del segmento terrestre · aula aislada

En **aula** el instructor introduce una condición de entrenamiento y el operador decide qué investigar, cuándo intervenir y qué evidencia exige para cerrar. **Validar** repite tres recorridos predefinidos para comprobar la instalación. Los registros distinguen ambos modos. Consultá también las [mediciones y pruebas de cierre](tierra-pruebas.md).

## Preparación del instructor

Usá una terminal privada desde la raíz del repositorio en G, bajo la cuenta Windows que custodia la [copia autenticada de continuidad](../etapa5/continuidad.md). Los ejemplos usan `cierre-01`. Podés indicar otro nombre de copia íntegra y compatible. El traslado a otra cuenta o máquina requiere resolver primero la custodia de las claves. El código fuente por sí solo carece de esos datos.

- Necesitás la instalación local de SOCL, el entorno Python, el Java y Keycloak optimizado del laboratorio con `Proveedor.class`, WSL2 y la distribución `SOCL-Lab` en G con el mismo software de la copia. Para validar también necesitás Node, Playwright y su Chromium local. El ensayo interactivo usa el navegador del operador.
- Dejá libres `127.0.0.6` en los puertos 18086, 19086 y 18087. Abrí una sola aula a la vez. El proveedor, el realm y las sesiones de esta aula tienen vida propia. No detengas el centro operativo.
- La primera ejecución necesita HTTPS para obtener el [paquete oficial de Wazuh Agent 4.14.11 para amd64](https://documentation.wazuh.com/current/installation-guide/packages-list.html). Para trabajar sin conexión, conservá `wazuh-agent_4.14.11-1_amd64.deb` en `.local\etapa6\tierra\paquetes`. El [lanzador](../../integraciones/tierra/entorno.py) verifica la [suma SHA-512 publicada](https://packages.wazuh.com/4.x/checksums/wazuh/4.14.11/wazuh-agent_4.14.11-1_amd64.deb.sha512) en Windows y en Linux. El paquete se extrae en la raíz descartable con `dpkg-deb -x`, sin registrarlo en el sistema.
- Reservá espacio para descomprimir la copia protegida, una raíz de ensayo adicional en el disco virtual y el proveedor efímero. Si falla una validación de ruta, credencial, versión o integridad, interrumpí el ejercicio. El alta de ejercicios está reservada al custodio. La persona que administra Windows o WSL forma parte de la base de confianza.

Cada línea abre una sesión independiente. Elegí una y esperá el mensaje de inicio de ingeniería.

```bat
scripts\Tierra.cmd aula --copia cierre-01 --ejercicio libre
scripts\Tierra.cmd aula --copia cierre-01 --ejercicio servicio
scripts\Tierra.cmd aula --copia cierre-01 --ejercicio red
scripts\Tierra.cmd aula --copia cierre-01 --ejercicio identidad
scripts\Tierra.cmd aula --copia cierre-01 --ejercicio integridad
```

En `libre` todos los componentes arrancan sanos. Elegí `red` para comparar el síntoma de conectividad con el de `servicio`. Para evitar anticipar la causa, el instructor elige el ejercicio antes de entregar la terminal y conserva esta guía de corrección. En esta edición el instructor y el operador comparten la terminal local de confianza. La posición del operador carece de una interfaz para indicar hosts, archivos o comandos arbitrarios.

## Inicio nominativo y separación de funciones

1. Ingresá dos identificadores personales distintos, uno para seguridad y otro para ingeniería. Usá de 3 a 31 caracteres, con letra inicial, minúsculas ASCII, números, punto o guion. Se reservan `admin`, `root` y `prueba-estacion`. Cada responsable ingresa una contraseña de aula diferente, de al menos 14 caracteres. El tercer secreto pertenece a `prueba-estacion`, una cuenta sintética para investigar. Evitá reutilizar nombres de acceso compartidos, secretos de operación o guardar credenciales en el navegador.
2. Cuando la terminal lo solicite, abrí [Ingreso de ingeniería](http://127.0.0.6:18087/entrar) en los siguientes 240 segundos. Usá el segundo identificador, registrá TOTP con un autenticador privado y volvé a la terminal al recibir la confirmación. El receptor de este enlace se cierra después del ingreso. Conservá abierta la sesión durante el ejercicio.
3. Usá **perfiles independientes de navegador** para la [consola administrativa oficial del aula](http://127.0.0.6:18086/admin/aula/console/) con el primer identificador y para la [cuenta investigada](http://127.0.0.6:18086/realms/aula/account/) con el tercero. Dos ventanas privadas pueden compartir cookies. Ambos ingresos requieren TOTP. Reservá el primer acceso de `prueba-estacion` para el momento indicado en E.
4. En `Tierra >` escribí `ayuda` para revisar las operaciones. Las modificaciones requieren una justificación. Una línea vacía cancela la solicitud. Usá hasta 240 caracteres, sin claves ni datos personales. Revisá el resultado de cada intervención y consultá de nuevo las fuentes.
5. Ejecutá `verificar` antes de `salir`. Cerrá los perfiles y retirá del autenticador sólo las entradas descartables. La salida normal destruye la copia temporal, las identidades y la conexión privada. El siguiente arranque parte de una copia limpia. Si se interrumpe el proceso, verificá que el aula ya no responda y revisá el espacio temporal privado antes de repetir.

La [autorización de ingeniería](../../integraciones/tierra/acceso.py) usa [código OIDC](https://www.keycloak.org/securing-apps/oidc-layers) con PKCE S256, emisor fijo, estado aleatorio y retorno local de un uso. La cuenta debe coincidir con el sujeto de ingeniería, estar habilitada y pertenecer a `/ingenieria-tierra`. Debe existir una sesión inequívoca del cliente `terminal-aula` al ingresar. Se comprueba que esa sesión persista antes de actuar y otra vez después de pedir una justificación. La autorización de la terminal dura hasta **15 minutos**. Si se revoca, la próxima acción se deniega. Para renovar, cerrá el aula y empezá otra sesión.

La [configuración de identidad](../../integraciones/tierra/identidad.py) crea el realm `aula` desde cero, exige OTP en el flujo de navegador y retira el cliente privilegiado de aprovisionamiento. El lector técnico `consulta-aula` dispone de `view-users`, `query-users` y `view-events`. La persona de seguridad tiene `manage-users`, `query-groups`, `query-users`, `view-events`, `view-realm` y `view-clients`. Es un permiso amplio sobre los usuarios **de esa copia**, sin asignar `realm-admin` ni `manage-realm`. Pertenecer a seguridad por sí solo no permite operar la terminal. El SSO del centro preserva su realm y sus sesiones.

## Guía de investigación y corrección

### D · Servicio terrestre

1. Consultá `zabbix`. Esperá a ver `value=0` y `problem=true` con `valid=true` y una muestra reciente. El criterio exige tres resultados fallidos consecutivos. Un valor viejo o una observación aislada no acredita una caída.
2. Usá `estado` y `registros` antes de intervenir. Compará proceso, socket, interfaz y respuesta HTTP. Con enlace disponible, proceso y escucha ausentes y el registro de salida de nginx, la hipótesis de un proceso detenido explica la indisponibilidad. Si el proceso sigue escuchando, investigá el enlace.
3. Si corresponde, ejecutá `recuperar`. La herramienta repone la configuración fija de la estación, ejecuta `nginx -t` y arranca el proceso detenido como `www-data`. El control comprueba la respuesta exacta de `/ready`. Un fallo en la validación impide el arranque.
4. Repetí `estado` y `zabbix`. Exigí proceso y socket activos, respuesta válida, `value=1`, `problem=false` y una transición posterior a la caída. Ejecutá `verificar`. Si falta evidencia de la condición inicial, no des por cerrado el ejercicio.

**Variante de red.** En `red` el servicio está activo y escucha, con `link=false` y HTTP interrumpido. Compará la observación con la de D, justificá `reconectar` y repetí las comprobaciones. Sólo cambia el estado administrativo de la interfaz de entrenamiento. En `libre` podés ensayar el ciclo `aislar` y `reconectar`. Ambos recorridos entregan diagnóstico y bitácora sin atribuirse una prueba D, E o F.

### E · Cambio de factor no reconocido

1. En el perfil de `prueba-estacion` accedé a la cuenta y completá el primer alta de OTP. El instructor indica que el titular desconoce el cambio. En una situación real ese contexto debe confirmarse por un canal independiente. Un alta de factor, por sí misma, es un evento.
2. Consultá `wazuh` e `identidad` **antes** de actuar. Esperá la regla `110725` y una sesión activa. Esta consulta proyecta desde el registro JSON real de Keycloak únicamente `UPDATE_TOTP` de la cuenta reservada. El gestor recibe una referencia seudónima del actor y del evento, sin nombre, dirección ni secreto. La comparación usa el identificador del evento.
3. Con la cuenta de seguridad abrí **Events** y **Users → prueba-estacion → Sessions** en la consola oficial. Contrastá hora, alta, sesiones y cambios administrativos. En caso de duda sobre usuario o alcance, interrumpí y escalá. Usá **Log out all sessions**, confirmá y después cambiá **Enabled** a **Disabled**. Revisá los eventos administrativos.
4. Volvé a la terminal. `identidad` debe informar cero sesiones, usuario deshabilitado y auditoría de las dos acciones del administrador sobre ese usuario. Recargá la página de la cuenta investigada en el perfil original y verificá que requiera autenticación. Ejecutá `verificar`. Conservá el bloqueo hasta el cierre del ejercicio.
5. En un recorrido separado en `libre` podés practicar alta y edición de usuarios, pertenencias en **Groups**, asignaciones permitidas en **Role mapping**, restablecimiento de contraseña y retiro de un factor en **Credentials**, y nueva inscripción mediante **Configure OTP** en las acciones requeridas. Revisá siempre **Events**. Los permisos de administración del realm limitan las asignaciones disponibles. Consultá la [guía de administración de Keycloak](https://www.keycloak.org/docs/latest/server_admin/index.html). La prueba automatizada cubre las operaciones enumeradas en la [tabla de evidencias](tierra-pruebas.md).

La baja de esta sesión se verifica en el proveedor de aula. Los tokens ya emitidos y las cookies locales de aplicaciones federadas tienen su propio ciclo de vida. Para esas aplicaciones rigen las [limitaciones documentadas de revocación](../etapa5/monitoreo.md).

### F · Integridad y contención del terminal

1. Consultá `wazuh` hasta obtener la regla `554`. La búsqueda se limita al agente `terminal-aula` y a `/srv/estacion/novedad-aula.txt`. Revisá `estado`. El archivo contiene un aviso de texto inocuo. Evaluá con el instructor la necesidad y el costo de interrumpir la conectividad antes de actuar.
2. Ejecutá `aislar` con justificación. Verificá mediante `estado` que la interfaz esté abajo y HTTP interrumpido, mientras proceso y escucha continúan activos. El enlace de administración del ejercicio sigue disponible fuera de esa red.
3. Ejecutá `cuarentena`. La operación requiere aislamiento, ausencia de un archivo previo en destino y coincidencia exacta con el texto autorizado. Rechaza un enlace simbólico. El archivo se traslada a `/srv/custodia` con modo `0400`. Verificá `absent=true` e `intact=true`. Ante diferencias, conservá el aislamiento y escalá.
4. Justificá `reconectar`. Verificá HTTP y el agente. Consultá `wazuh` hasta detectar `553`, que registra la desaparición del original. Revisá `zabbix` y esperá una medición correcta posterior a la reconexión. Ejecutá `verificar`. La copia de custodia desaparece al salir. El informe conserva la huella del texto.

El [monitoreo de integridad de Wazuh](https://documentation.wazuh.com/current/user-manual/capabilities/file-integrity/index.html) se limita a `/srv/estacion` con [vigilancia en tiempo real](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/syscheck.html). Se verifican el enlace del agente con [agent_control](https://documentation.wazuh.com/current/user-manual/reference/tools/agent-control.html) y el fin del primer barrido. [Active Response](https://documentation.wazuh.com/current/user-manual/capabilities/active-response/index.html) permanece deshabilitado en la copia y el agente. La señal de integridad requiere interpretación y el aislamiento interrumpe un servicio útil. El responsable de ingeniería conserva la decisión y su reversión.

## Ingeniería y vistas de observación

```mermaid
flowchart LR
    KC[Keycloak de aula] -->|OIDC y auditoría| T[Terminal en G]
    T -->|Canal privado de operaciones permitidas| GS
    subgraph GS["Raíz Linux descartable en SOCL-Lab"]
      W[Wazuh Manager]
      Z[Zabbix Server y API]
      A[Administración nativa]
    end
    subgraph EP["Terminal de estación · raíz y red propias"]
      F[Agente Wazuh FIM]
      H[nginx sin privilegios]
    end
    F -->|TCP 1514| W
    Z -->|HTTP 18120| H
    A -->|ip · ps · ss · nginx| EP
```

La [copia de continuidad](../../integraciones/continuidad/linux_prueba.py) aporta la raíz y los servicios. [El entorno del aula](../../integraciones/tierra/entorno.py) autentica el respaldo, coteja la suma del archivo Linux y comprueba explícitamente la distribución y su marca antes de entrar en espacios de nombres privados de montaje, red, PID, IPC y UTS. El primer proceso opera dentro de la copia. Se reutilizan los binarios de `/usr` en lectura. La copia puede contener datos y material de servicio privados del respaldo. Tratalos con los mismos controles que el original.

[La estación](../../integraciones/tierra/linux_aula.py) usa una segunda raíz Linux y un segundo [espacio de nombres de red](https://man7.org/linux/man-pages/man7/network_namespaces.7.html). Un par virtual une únicamente `aula-gs` en `192.0.2.1/30` y `aula-ep` en `192.0.2.2/30`. Se comprueba la ausencia de rutas predeterminadas. El control no abre puertos de administración de Linux al anfitrión, no invoca systemd en servicio ni cambia el firewall. El sistema comparte núcleo con el laboratorio. El aislamiento está previsto para ejercicios benignos y software de confianza. Se excluyen muestras maliciosas, código arbitrario, antenas y enlaces externos de misión.

| Vista                                                                      | Alcance y criterio de uso                                                                                                                                                                                                                           |
| -------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Aula · `wazuh`                                                             | Consulta la cola local de alertas del gestor de la copia. Filtra por regla y por ruta y agente, o por evento de identidad. Se examinan los últimos 512 KiB. No se arranca un segundo Indexer, Filebeat ni Dashboard.                                |
| Aula · `zabbix`                                                            | El host `SOCL-Aula` y sus reglas viven en la base copiada. La consulta usa una cuenta de lectura y la API real. `age_s` mide antigüedad en segundos. `duration_ms` muestra el tiempo de la sonda TCP si es reciente y positivo.                     |
| Operación · [Wazuh Dashboard](https://localhost:18443/app/login)           | En **Discover** elegí `wazuh-alerts-*` y filtrá `data.socl_triage:investigar` para revisar las señales clasificadas. Para contrastar ensayos históricos buscá `data.test_id:*` por separado. Las entradas antiguas pueden carecer de clasificación. |
| Operación · [Zabbix](http://127.0.0.3:18081/zabbix.php?action=latest.view) | En **Latest data** usá `SOCL-infra` para la cadena de observación y `SOCL-etapa4` para la misión persistente. Revisá [dependencias, demoras y falta de datos](../etapa5/monitoreo.md) antes de asociar una falla con la nave.                       |

La copia ejecuta [sondas de disponibilidad y rendimiento](https://www.zabbix.com/documentation/7.0/en/manual/config/items/itemtypes/simple_checks) cada 2 s. La condición de tres fallos [depende](https://www.zabbix.com/documentation/7.0/en/manual/config/triggers/dependencies) de otra regla que detecta [60 s sin muestras](https://www.zabbix.com/documentation/7.0/en/manual/appendix/functions/history). El cierre exige un dato válido de antigüedad máxima de 10 s, con tolerancia de hasta 2 s de adelanto. La [API de disparadores](https://www.zabbix.com/documentation/7.0/en/manual/api/reference/trigger/get) se contrasta con procesos, interfaz y petición HTTP real. La sonda TCP por sí sola no certifica el contenido ni determina la causa. La estación representa un servicio de soporte de tierra. Su indisponibilidad permite practicar el impacto potencial sobre el servicio, sin cambiar el satélite ni generar telecomandos. Una pérdida de contacto prevista tampoco alimenta estas reglas.

## Cierre y evidencia

El [lanzador](../../integraciones/tierra/__main__.py) conserva una copia por ejecución en `.local\etapa6\tierra\<run_id>\resultado.json`. Al finalizar normalmente, en `.local\etapa6\tierra` actualiza `aula.json` para las intervenciones interactivas (`validation=false`) o `validacion.json` para el ensayo automático (`validation=true`). Cada modo conserva su propio último resultado. El archivo común `resultado.json` permite consultar la última sesión de cualquier tipo.

Cada sustitución es atómica por archivo. Una interrupción puede dejar como último resultado el de la sesión anterior. Comprobá `run_id`, `measured_at`, `validation`, la coincidencia con el archivo por ejecución y el caso. Un caso faltante queda sin demostrar. Los tiempos son del anfitrión en UTC, independientes del reloj simulado.

En modo interactivo, `bitacora.jsonl` registra las operaciones, su actor y su ejecución. `decisiones.jsonl` conserva justificaciones privadas. El éxito de la consulta `verificar` significa que la comprobación pudo ejecutarse. El criterio de cierre es `cases.<letra>.ok=true` junto con la revisión del responsable. Para el relevo consigná en el incidente hora, hipótesis, impacto, acción, responsable, referencia de ejecución, comprobación y pendientes. Si no hay evidencia reciente, dejá el caso abierto.

La [separación entre detección, respuesta y recuperación](https://csrc.nist.gov/pubs/ir/8401/final) orienta el diseño del laboratorio. El registro privado hereda la protección local del custodio. El JSON exportado carece de firma de tercero y no sustituye una cadena formal de custodia ni acredita conformidad normativa.
