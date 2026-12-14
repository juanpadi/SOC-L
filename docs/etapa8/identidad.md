# Identidad y autorización del puesto

**Corte de referencia `d9125ae3d29b`.** Consultas técnicas del 13 de diciembre de 2026 en Buenos Aires. Se distinguen las comprobaciones históricas, los cambios en los permisos y las pruebas que requieren un entorno propio. La [auditoría general](auditoria.md) identifica la reserva del turno y su vuelta atrás.

## De dónde sale cada permiso

1. Keycloak autentica a la persona, exige el segundo factor del realm y proporciona el identificador de sujeto y las pertenencias a grupos. La autenticación corresponde al realm, no a una misión particular.
2. [Meridiano](../../socl/oidc.py) valida el emisor, la firma del ID token, la audiencia, el cliente autorizado, el estado de un uso, la cookie de retorno y el nonce. El flujo usa código con PKCE S256. Las solicitudes protegidas comprueban la vigencia por introspección y resuelven los [perfiles locales](../../socl/avanzado/acceso.py) del puesto.
3. El grupo `socl-observador` habilita observación. `socl-operador` conserva el perfil combinado de Control, Planificación, Estaciones e Ingeniería de nave cuando no hay asignación individual. `socl-turno` debe aparecer solo y requiere una asignación nominativa. Dirección, Seguridad, Instrucción y Observación se asignan por separado. El [catálogo de funciones y acciones](../../socl/avanzado/reglas.py) rige el servidor. Quitar un botón no revoca un permiso.
4. Open MCT utiliza la sesión del puesto. Los valores del simulador llegan desde el mismo libro que alimenta a Yamcs. Es posible contrastar clientes, decodificación e historiales, pero la coincidencia entre ellos no constituye una segunda medición independiente de la nave.
5. Yamcs vuelve a autenticar mediante [su módulo OIDC](https://docs.yamcs.org/yamcs-server-manual/security/authmodules/openid/) y limita la autorización al sujeto que el puesto reconoce. La [autoridad de mando](../../socl/centro/turno.py) exige nueva comprobación en Meridiano, ejercicio, perfil y ventana vigentes antes de admitir una petición. La segunda firma crítica requiere que Dirección y el solicitante sean personas distintas.

## Evidencia previa y brechas

| Sistema                                      | Evidencia comprobada antes del incremento A                                                                                                                                                                     | Qué queda por distinguir                                                                                                                                                                                   |
| -------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Keycloak 26.8.2 y SOCL clásico               | La [prueba de identidad](../identidad/pruebas.md) observó 401 tras revocación, baja de otra cuenta, 302 s de inactividad y caída del proveedor. El formulario de contingencia permitió acceso local de lectura. | La cuenta de emergencia es independiente de MFA. El puesto integrado exige el proveedor para acceder. La continuidad del clásico no sustituye esa condición.                                               |
| Meridiano integrado y Open MCT               | [Guardia A–H](../etapa7/pruebas.md) con cinco perfiles y 401 en Análisis tras revocar la sesión. El caso D actuó sobre el proveedor privado del aula, distinto del de misión.                                   | Una revocación explícita, una baja y un cambio de grupos pueden tener tiempos distintos. Se deben observar peticiones con la sesión previa y un nuevo ingreso.                                             |
| Yamcs clásico y avanzado 5.14.2              | El [cliente clásico](../identidad/yamcs.md) verificó acceso de consulta, rechazo sin grupo y 401 tras revocar. El [piloto avanzado](../etapa7/yamcs-pruebas.md) contrastó emisión y observación.                | En el corte inicial el avanzado permitía lectura a sujetos de grupo operativo sin comprobar su alta local en el puesto. Un permiso de emisión activo tampoco acreditaba la autorización de otro ejercicio. |
| Zabbix 7.0.32                                | El [cliente SAML](../identidad/zabbix.md) comprobó firma, cifrado, lectura, cierre federado y denegación al volver a ingresar sin el grupo de consulta.                                                         | La actualización de grupos se comprobó al ingresar. Se debe medir aparte una sesión previa de Zabbix.                                                                                                      |
| Wazuh 4.14.11 y OpenSearch Security 2.19.7.0 | El [Dashboard](../identidad/wazuh.md) permitió consulta mediante SAML y denegó usuarios sin rol. La revocación en Keycloak dejó abierta la sesión del Dashboard.                                                | Comprobar el cierre efectivo en la aplicación y la caducidad de credenciales locales. Una respuesta positiva del proveedor no basta.                                                                       |

Los [clientes de Zabbix](https://www.zabbix.com/documentation/7.0/en/manual/web_interface/frontend_sections/users/authentication/saml) aprovisionan grupos al ingresar. El [modelo de Wazuh con Keycloak](https://documentation.wazuh.com/current/user-manual/user-administration/single-sign-on/keycloak.html) usa la [sesión SAML de OpenSearch](https://docs.opensearch.org/2.19/security/authentication-backends/saml/). El perfil de sólo lectura comprobado en el laboratorio clásico no certifica acceso al segmento descartable de un nuevo ejercicio. La verificación de las interfaces del ejercicio debe realizarse sobre los datos y permisos propios de ese segmento.

## Separación de Yamcs en el incremento A

| Ámbito      | Cliente del puesto       | Cliente confidencial de Yamcs       | Proveedor              | Alcance                                                   |
| ----------- | ------------------------ | ----------------------------------- | ---------------------- | --------------------------------------------------------- |
| Operaciones | `socl-turno`             | `yamcs-turno`                       | `127.0.0.4`            | Servidor `127.0.0.8:18090` y archivo `yamcs`.             |
| Práctica    | `socl-campus`            | `yamcs-campus`                      | `127.0.0.4`            | Servidor `127.0.0.16:18090` y archivo `yamcs-campus`.     |
| Validación  | `socl-turno` de la copia | `yamcs-ensayo-…` exclusivo por alta | `127.0.0.5` restaurado | Servidor `127.0.0.9:18090` y archivo separado por prueba. |

Los directorios de Yamcs pertenecen a `.local/etapa7` en la instalación actual. El [preparador](../../integraciones/yamcs/avanzado/instancia.py) comprueba el destino y liga los clientes al retorno de su servidor. El cliente de práctica y el de operación pertenecen al mismo realm. Compartir el inicio de sesión de Keycloak evita un segundo ingreso de credenciales, pero cada puesto mantiene sus propios perfiles, sesiones, concesiones, archivos y secretos.

El [adaptador](../../integraciones/yamcs/avanzado/__init__.py) registra lectores y emisores en archivos HMAC ligados al ciclo. Para cada identidad se emite una concesión de lectura con vigencia máxima de cinco minutos desde la última publicación. El adaptador operativo la renueva al recibir actividad autenticada, como máximo una vez por minuto cuando el perfil sigue igual. Una revocación seguida de una nueva autorización cambia el identificador aleatorio de la concesión. Un cambio entre lectura y mando también lo cambia. El [módulo de identidad](../../integraciones/yamcs/avanzado/Identidad.java) lo coteja en la autenticación, al validar las peticiones protegidas y en la renovación de Yamcs.

Al retirar la última sesión del puesto se retira la concesión. El lanzador revisa aproximadamente cada segundo las sesiones federadas que deben invalidarse en Yamcs. El cliente oficial puede recibir la notificación de cierre. Una pantalla ya cargada, un recurso estático o un valor conservado en memoria no prueban que la siguiente consulta esté autorizada. La cuenta de monitor local conserva sólo lectura para supervisión de máquina y carece de permiso de mando.

La vida máxima de la sesión web de Meridiano es una hora. La vigencia configurada del token emitido por Yamcs es 60 s y la del cliente de Keycloak para Yamcs es 120 s. Son parámetros de configuración. La renovación automática del navegador, la introspección, el retiro local de la concesión y el cierre por el canal posterior pueden cambiar el momento observable del rechazo.

## Resultados de IAM-01 e IAM-02 en la copia del puesto

Estas son pruebas automatizadas de los mecanismos que requieren ambos casos. Quedan fuera el ejercicio interactivo, las decisiones del alumno y su evaluación.

**Ciclo `a24980b85b86`, ejecución `acb891cccd76a6af`.** El [ensayo reproducible de Yamcs](yamcs.md) abrió cinco contextos independientes con Chromium y el segundo factor de Keycloak en una copia de `cierre-01`. La cuenta de Análisis intentó ingresar directamente en Yamcs antes de usar el puesto. Obtuvo 401 al consultar la identidad y el archivo. Las otras cuatro cuentas ingresaron por el puesto y obtuvieron 200 en todas las lecturas. Sólo Control recibió `Emisor` además de `Lector`. Dirección, Instrucción y Observación recibieron 403 al intentar una consulta de nave por la API de mandos.

Para distinguir quién detectó el cambio, se cerró la pestaña de Yamcs conservando las cookies de cada contexto, sin renovaciones automáticas. Se consultaron en orden `/api/user` de Yamcs, su archivo de paquetes, `/api/state` de Meridiano, la página protegida `/mct6` y otra vez `/api/user`. Los valores son respuestas HTTP de esa misma sesión, con redirecciones desactivadas.

| Cambio controlado                                           | Yamcs inicial | Archivo | Puesto | Open MCT | Yamcs final |
| ----------------------------------------------------------- | ------------: | ------: | -----: | -------: | ----------: |
| Control pasa a Ingeniería por asignación local              |           200 |     200 |    200 |      200 |         401 |
| Se retira a Dirección el único grupo de acceso              |           200 |     200 |    401 |      401 |         401 |
| Se deshabilita la cuenta de Instrucción                     |           200 |     200 |    401 |      401 |         401 |
| Cierre explícito en Keycloak, cada uno de esos tres sujetos |           401 |     401 |    401 |      401 |         401 |
| Perfil de Control restaurado, nuevo ingreso con MFA         |           200 |     200 |    200 |      200 |         200 |
| Observación sin renovación de Yamcs durante al menos 63 s   |           401 |     401 |    200 |      200 |         401 |

El acceso de lectura anterior al cambio continuó hasta la comprobación del puesto en las dos bajas. En el cambio a Ingeniería también se intentó enviar `SYS_QUERY` con la sesión de Yamcs previa y se obtuvo 401. Después del cierre explícito se verificó que Keycloak ya no enumerase sesiones para cada sujeto. El acceso restaurado volvió a tener `Lector` y `Emisor`. El ensayo de inactividad de Observación mide la vigencia de un token sin renovación. No establece una duración máxima para una pantalla abierta que renueva credenciales.

Esta secuencia no mide el retraso máximo de una revocación sin tráfico al puesto ni el cierre de canales WebSocket que sigan abiertos. La prueba de Open MCT comprueba el acceso al recurso protegido. Las páginas ya cargadas pueden conservar valores antiguos. Las respuestas de Wazuh, Zabbix y de otras instancias de Keycloak requieren sus propias comprobaciones.

## Procedimiento de contención y retorno

1. Registrá el ciclo, el puesto, el instante civil y la función observada. No copies tokens, cookies, contraseñas, semillas ni identificadores de personas a un informe compartido.
2. En la consola autorizada del proveedor del ejercicio contrastá el grupo y las sesiones con la autorización de ese puesto. Distinguí pertenencia al grupo, asignación local y permisos concedidos por cada aplicación. Ante un cambio inesperado, preservá los eventos previos y suspendé las solicitudes afectadas para conciliarlas con Control.
3. Deshabilitá la identidad de entrenamiento cuando corresponda y ejecutá el cierre explícito de sesiones. Verificá el recuento de sesiones en la [API de administración de Keycloak](https://www.keycloak.org/docs-api/latest/rest-api/index.html). Comprobá por separado que el navegador anterior no pueda leer estado, abrir el visor protegido, consultar el archivo o emitir nuevas solicitudes. En SAML, cerrá además la sesión local de cada producto y comprobá el rechazo real.
4. Revisá las órdenes ya admitidas, en especial las temporizadas a bordo y las que esperan firma. Retirar una identidad no deshace una operación ejecutada. Actuá mediante las funciones de cancelación, aprobación o relevo autorizadas.
5. Restaurá sólo las pertenencias aprobadas, rehabilitá la cuenta y abrí una sesión nueva con MFA. Contrastá una acción permitida y otra denegada. Adjuntá al expediente tiempos, resultados y riesgos que continúen abiertos.

Para desplegar una versión nueva, cerrá el conjunto Python y Java de ese puesto mediante su lanzador y arráncalos juntos. El código anterior de Python no publica el registro de lectores. Una mezcla de versiones puede dejar denegada la lectura. No se deben combinar directorios ni reutilizar concesiones de otro puesto. El [procedimiento de respaldo](../etapa7/respaldo.md) conserva el archivo y el libro del turno. Los clientes y la continuidad del proveedor requieren custodia separada.
