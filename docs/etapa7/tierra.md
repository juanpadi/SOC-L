# Recepción terrestre del centro integrado

Cada entrega de telemetría de la misión avanzada atraviesa una estación Linux del laboratorio. Si el servicio cae, el reloj de la nave puede avanzar mientras la última recepción queda detenida. Para declarar recuperado el flujo hacen falta dos pruebas independientes. Primero, confirmá que están disponibles los procesos y el servicio. Después, comprobá que llegó una trama nueva durante contacto y que la secuencia avanzó en los consumidores.

## Auditoría y decisión de diseño

| Aspecto       | Comprobación en etapa 6                                                                                                                                     | Decisión y límite en etapa 7                                                                                                                                                                                                                       |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Servicio      | [nginx y la terminal](../../integraciones/tierra/linux_aula.py) comprobaban una respuesta fija. El caso D podía pasar sin enviar una trama del simulador.   | [El turno](../../socl/centro/turno.py) codifica el paquete y espera los bytes entregados por la [estación](../../integraciones/tierra/recepcion.py). Ante ausencia de respuesta válida conserva la última recepción.                               |
| Observación   | Zabbix comprobaba TCP y tiempo de respuesta. El gestor Wazuh observaba FIM y un cambio de factor de prueba. El informe podía importarse después del ensayo. | Zabbix recibe métricas de esa misma red, de la misión y de la entrega. Wazuh observa el terminal, las transiciones del receptor y las intervenciones. El centro lee la sesión en memoria. Un resultado de otra ejecución no alimenta la operación. |
| Ciclo de vida | La [copia del ejercicio](../etapa6/tierra.md) se retiraba tras la práctica o al vencer el límite Linux de 3 900 s.                                          | En el centro integrado la copia dura lo que dure el proceso del puesto. El receptor corre continuamente. El historial de la copia es efímero. El libro del turno y el archivo de Yamcs tienen sus propios mecanismos de persistencia.              |
| Identidades   | El aula tenía su propio realm, MFA y administración nominativa.                                                                                             | El modo normal funciona sin acceso administrativo de aula. En entrenamiento se habilita ese realm de duración limitada. Las cuentas operativas, el SSO del centro y el entorno de validación mantienen ámbitos separados.                          |

La separación entre observación, decisión y recuperación sigue el enfoque de [NIST IR 8401 sobre el segmento terrestre](https://csrc.nist.gov/pubs/ir/8401/final). Las estaciones geográficas, los contactos y la nave son simulados. Los procesos Linux, la red local del aula, los paquetes, las respuestas de las APIs y los controles de identidad se ejercitan en instancias reales.

## Inicio y separación de funciones

Desde una terminal privada en la raíz del proyecto en G, elegí **una** modalidad del centro.

```powershell
.\scripts\Centro7.cmd iniciar --copia cierre-01
```

Esta modalidad crea el canal de recepción, el gestor Wazuh, el agente, la API y el servidor Zabbix de la copia. No pide altas de aula, no crea su realm de Keycloak y deniega las acciones administrativas. El ingreso al puesto conserva las exigencias de la identidad habitual.

```powershell
.\scripts\Centro7.cmd aula --copia cierre-01 --ejercicio servicio
```

El instructor puede elegir `libre`, `servicio`, `red`, `identidad` o `integridad`. La falla de ejercicio se prepara después del ingreso de ingeniería. Para comparar con la situación sana, comprobá primero una recepción del turno. Conservá la terminal abierta mientras el centro corre. `Tierra.cmd` mantiene la experiencia independiente anterior.

Se requieren los [prerrequisitos del aula](../etapa6/tierra.md), la cuenta de custodia de la [copia de continuidad](../etapa5/continuidad.md), suficiente espacio privado y la distribución `SOCL-Lab` en G. El lanzador verifica el archivo de respaldo y la coincidencia de las versiones de la copia. El paquete de Wazuh Agent se comprueba mediante SHA-512 y se extrae únicamente dentro de la raíz descartable. No se promueve esa copia a operación ni se restaura encima de servicios activos.

### Ingreso de ingeniería y seguridad

- En el alta de aula, usá identificadores personales distintos para seguridad e ingeniería. Cada responsable introduce una clave nueva con entrada oculta. La cuenta de ejercicio `prueba-estacion` lleva una tercera clave. Las tres deben ser diferentes, de al menos 14 caracteres y exclusivas del aula.
- Cuando lo pida la terminal, abrí [Ingreso de ingeniería](http://127.0.0.6:18087/entrar) dentro de 240 s. El navegador exige MFA. El [receptor OIDC](../../integraciones/tierra/acceso.py) comprueba el retorno, el emisor, el estado, PKCE y el sujeto mediante [UserInfo](https://www.keycloak.org/securing-apps/oidc-layers). La sesión de `terminal-aula` debe estar vigente, con cuenta habilitada y grupo `ingenieria-tierra`.
- La autorización de la terminal vence a los 15 minutos. `reanudar` vuelve a abrir el ingreso. Usá el mismo perfil de ingeniería y evitá sesiones duplicadas. La renovación no reinicia la recepción. La aplicación comprueba los permisos al ingresar la operación y después de solicitar una justificación de cambio.
- Abrí la [consola oficial de seguridad](http://127.0.0.6:18086/admin/aula/console/) y el [portal de la cuenta de ejercicio](http://127.0.0.6:18086/realms/aula/account/) con perfiles independientes. Conservá separados los perfiles del centro permanente. La retirada de una sesión en este realm afecta al usuario y cliente de aula. No implica una baja de todas las aplicaciones federadas del puesto.
- En `Tierra >` usá `ayuda`. Las acciones de cambio requieren un motivo breve. Una entrada vacía cancela. Nunca ingreses contraseñas o códigos MFA en la justificación. `verificar` contrasta resultados y `salir` cierra el recorrido interactivo. Cerrá los perfiles y retirá sólo los factores descartables.

## Diagnóstico del operador y del ingeniero

| Observación                                                     | Investigación y decisión                                                                                                                                                                                               |
| --------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| LOS previsto y servicio disponible                              | Contrastá la planificación y el siguiente AOS. El aumento de la edad de TM fuera de contacto es esperable. El chequeo HTTP continúa aunque la nave esté fuera de alcance.                                              |
| Hay contacto previsto y ninguna estación utilizable             | Revisá mantenimiento, disponibilidad y selección. Replanificá. Evitá reiniciar un servicio sano por esta causa.                                                                                                        |
| Zabbix informa caída y el enlace está activo                    | Compará `estado`, `registros` y `configuracion`. Si faltan nginx y la escucha, justificá `recuperar`. Se repone la configuración conocida, se valida con `nginx -t` y se inicia el servicio detenido como `www-data`.  |
| nginx está activo y escucha, pero la interfaz está abajo        | Revisá la causa del aislamiento y las autorizaciones antes de `reconectar`. En una contención de integridad primero debe quedar confirmada la cuarentena.                                                              |
| Faltan observaciones o el monitor está vencido                  | Revisá `recursos` y la hora de la sonda. Una muestra vencida no acredita caída. Dejá el incidente abierto si no podés corroborarlo.                                                                                    |
| Servicio disponible, pero faltan recepciones nuevas en contacto | Revisá estación activa, errores, pérdidas de transporte y última TM. Contrastá el archivo del turno con la cola de distribución a Yamcs. Un puerto accesible por sí solo no prueba la recuperación de la distribución. |

La [terminal restringida](../../integraciones/tierra/terminal.py) permite inspeccionar estado de red, dirección, PID, escucha, petición HTTP, avisos del servicio, configuración conocida y su huella, memoria proporcional y almacenamiento. Las acciones de red actúan sobre `aula-ep`. No hay consola web arbitraria. Las operaciones admitidas utilizan herramientas Linux nativas dentro de la copia. Una inconsistencia fuera del alcance de esas operaciones se escala al custodio para cerrar la instancia, preservar evidencia y abrir otra desde una copia comprobada.

### C · Corte del transporte

1. Con la misión en contacto, anotá estación, hora de misión, última secuencia recibida y estado de Yamcs y de Open MCT. Usá el ejercicio `servicio`.
2. Consultá `zabbix` hasta comprobar problema activo y valor cero. Antes de intervenir consultá `estado` y `registros`. Conservá evidencia del último paquete y de que los consumidores dejan de avanzar.
3. Si el diagnóstico lo justifica, ejecutá `recuperar`. Repetí `estado` y `zabbix` hasta obtener proceso, escucha, respuesta, valor uno y problema despejado. Ejecutá `verificar`.
4. En contacto, esperá una TM posterior y verificá recepción en el libro de misión, Yamcs y Open MCT. La comprobación manual de la terminal cubre el componente local. Para cerrar el incidente completo también se exige la evidencia de los consumidores.

### D · Identidad y autorización

Con `identidad`, el instructor comunica que un cambio de factor de `prueba-estacion` requiere investigación. Completá el alta de TOTP en el perfil de esa cuenta. Consultá `wazuh` e `identidad` antes de intervenir. Contrastá `110725`, hora, cuenta y sesiones. Revisá en la [consola de Keycloak](https://www.keycloak.org/docs/latest/server_admin/index.html) los eventos y **Users → prueba-estacion → Sessions**. El perfil de operación debe carecer de acceso administrativo. En el perfil de seguridad revocá las sesiones de esa cuenta y deshabilitala. Comprobá cero sesiones, bloqueo, eventos administrativos y solicitud de un nuevo ingreso al recargar el portal. Repetí `identidad` y `verificar`. Un cambio legítimo de segundo factor puede producir la misma señal inicial.

### Integridad del receptor

Con `integridad`, investigá el aviso FIM `554` del texto de ejercicio. Justificá `aislar`, comprobá el corte HTTP con proceso aún activo y documentá el impacto sobre la recepción. `cuarentena` sólo acepta el archivo inocuo esperado cuando la interfaz está abajo. Se controla su contenido, destino, permisos y ausencia del original. Tras la autorización ejecutá `reconectar`, buscá `553` y verificá agente, servicio y recepción de una trama nueva. El caso se denomina `FIM`. La inconsistencia de telemetría del escenario F tiene otra prueba.

## Arquitectura de recepción

```mermaid
flowchart LR
    S[Turno y perfil TM de 138 parámetros] -->|Paquete codificado| P[Canal privado del proceso]
    subgraph L["Copia de SOCL-Lab"]
      P -->|POST por enlace virtual| N[nginx 192.0.2.2:18120]
      N -->|Proxy interno| R[Receptor 127.0.0.1:18121]
      R -->|Bytes y SHA-256| N
      N -->|Respuesta| P
      Z[Zabbix y panel Ground Segment Operations] -->|Chequeo TCP| N
      G[Agente FIM en la estación] --> W[Wazuh Manager de la copia]
    end
    P -->|Respuesta exacta| C[Decodificación y libro de recepción]
    C --> Y[Yamcs]
    C --> M[Open MCT]
```

[El lanzador Linux](../../integraciones/tierra/entorno.py) selecciona explícitamente `SOCL-Lab`. La raíz, PID, montajes y red son privados. La estación usa otra raíz y otra red con un único enlace virtual de laboratorio, sin ruta predeterminada. Los puertos 18120, 18121 y 1514 de la copia no se publican al anfitrión. El proceso supervisor opera como root en el entorno de restauración. El servicio de recepción y nginx operan como `www-data`. El núcleo se comparte con WSL2. Sólo se admiten ejercicios benignos y fuentes de confianza.

El [transporte](../../integraciones/tierra/linux_recepcion.py) admite entre 1 y 2 048 bytes. La TM actual ocupa 954. Para cada entrega, la aplicación de tierra dirige una petición a `/tm` por la interfaz de la estación. [nginx reenvía el cuerpo](https://nginx.org/en/docs/http/ngx_http_proxy_module.html) al proceso de recepción en la red privada del terminal. El receptor devuelve los bytes y su SHA-256. El componente Linux verifica el código HTTP, la huella y la igualdad del cuerpo. Windows decodifica la respuesta por el canal anónimo y vuelve a contrastar los bytes. Sin respuesta válida entrega `None`. La interpretación del perfil y la integridad del paquete se comprueban en el control de misión. La huella permite contrastar contenido y no autentica a un tercero.

La prueba corta del enlace de mando comparte la ruta. Cuenta en `recibidos` o `perdidos`, pero no en `paquetes_tm`, `fallos_tm` ni en la hora `ultimo`. El receptor no ejecuta comandos. La autoridad permanece en el simulador. La sonda `/ready` recorre nginx y el proceso receptor sin añadir una TM. La instantánea se obtiene en segundo plano. Con más de 8,5 s sin renovarse se invalida la disponibilidad en el puesto. El reloj del anfitrión determina la vigencia de la sonda y la última entrega civil. El [adaptador de misión](../../socl/centro/red.py) comunica aparte la edad de la TM en segundos simulados.

## Zabbix y Wazuh durante la guardia

El host `SOCL-Aula` de la base copiada recibe el panel **Ground Segment Operations · SOCL**. Se crea por [dashboard.create](https://www.zabbix.com/documentation/7.0/en/manual/api/reference/dashboard/create) y se verifica con un visor por [dashboard.get](https://www.zabbix.com/documentation/7.0/en/manual/api/reference/dashboard/get). Hay 19 indicadores. Dos son [sondas TCP](https://www.zabbix.com/documentation/7.0/en/manual/config/items/itemtypes/simple_checks) de disponibilidad y latencia. Los otros 17 llegan mediante [Zabbix sender](https://www.zabbix.com/documentation/7.0/en/manual/appendix/protocols/zabbix_sender) a [ítems trapper](https://www.zabbix.com/documentation/7.0/en/manual/config/items/itemtypes/trapper) restringidos al loopback Linux.

- **Infraestructura** incluye enlace, nginx, receptor, agente, integridad de configuración, PSS en KiB y espacio libre en MiB del volumen Linux.
- **Misión y entrega** incluye contacto, disponibilidad de selección, edad y su validez, errores, recibidos, perdidos y disponibilidad de Córdoba, Ushuaia y Canarias.
- **Dependencias** separan la falta de observaciones de la interrupción de enlace y de la caída de servicio. El receptor requiere tres fallos TCP consecutivos a intervalos de 2 s. El disparador por edad de TM superior a 30 s durante tres muestras exige contacto y edad válida, y depende de servicio y estación. Hay [dependencias nativas](https://www.zabbix.com/documentation/7.0/en/manual/config/triggers/dependencies) para retirar problemas redundantes. El criterio de ausencia es de 60 s. Las lecturas de panel mayores de 10 s se invalidan o se omiten.

El gestor Wazuh de la copia consume únicamente la entrada de aula y el agente de la estación. El [decodificador JSON](https://documentation.wazuh.com/current/user-manual/ruleset/decoders/json-decoder.html) alimenta [reglas específicas](https://documentation.wazuh.com/current/user-manual/ruleset/rules/custom.html). La [vigilancia de integridad](https://documentation.wazuh.com/current/user-manual/capabilities/file-integrity/index.html) se limita al directorio del ejercicio. La administración utiliza la [auditoría de Keycloak](https://www.keycloak.org/docs/latest/server_admin/index.html) del realm temporal. Las entradas de disponibilidad se producen al cambiar el estado y el alta de TOTP se deduplica por identificador. El ejercicio deja Active Response desactivado.

| Reglas                  | Tratamiento                                                                                                                              |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| 110741 y 110742         | Transición a indisponibilidad y recuperación. Contrastá el momento con Zabbix.                                                           |
| 110743 a 110746         | Aislamiento, cuarentena, reconexión y recuperación realizadas por ingeniería. Revisá la justificación y el actor en el registro privado. |
| 110725, 110747 y 110748 | Alta de TOTP, cierre auditado y actualización administrativa de la cuenta de ejercicio. Contrastá la habilitación real.                  |
| 110749 y 110751         | Revisión de cambios de pertenencia o roles y de errores de autenticación. El origen es el registro del proveedor.                        |
| 110750                  | Diferencia detectada entre la configuración de nginx y la prevista localmente.                                                           |
| 554 y 553               | Creación y desaparición del archivo inocuo en la ruta supervisada de la estación.                                                        |

La terminal y la vista de tierra utilizan lecturas reales de la API de la copia y alertas filtradas del gestor. El panel de la copia se verifica a través de la API. Su interfaz PHP sólo escucha dentro de la red privada. Los enlaces a [Zabbix permanente](http://127.0.0.3:18081/zabbix.php?action=latest.view) y [Wazuh Dashboard permanente](https://localhost:18443/app/login) corresponden a la infraestructura del centro previo. Esas instancias no reciben los datos de estas copias. El aula no ejecuta un segundo Indexer ni Filebeat. Sus vistas son un resumen acotado y no sustituyen un índice histórico.

## Evidencias y límites

Los recorridos que completan la terminal o la aceptación guardan `.local\etapa7\tierra\<run_id>\resultado.json` bajo custodia privada. `validation` diferencia validación automática de ejercicio atendido. Los archivos `bitacora.jsonl` y `decisiones.jsonl` del modo manual son privados. No se incluyen claves ni tokens en el informe. Cerrá el aula de manera normal para que se retiren el proveedor temporal y la copia Linux. Una terminación abrupta requiere verificar restos temporales protegidos y disponibilidad de puertos antes de volver a abrir.

Las [pruebas de componente](tierra-pruebas.md) cuantifican el recorrido terrestre y sus límites. Para acreditar un escenario integral se necesitan además observaciones del turno en ejecución y de sus consumidores durante la misma interrupción.
