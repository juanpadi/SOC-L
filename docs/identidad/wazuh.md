# Wazuh Dashboard con Keycloak

Abrí [el acceso al Dashboard](https://localhost:18443/app/login) y elegí **Ingresar con Keycloak**. Usá el mismo perfil de navegador en el que iniciaste sesión en SOCL. Si la sesión del proveedor ya no está vigente, Keycloak vuelve a pedir identificación y segundo factor. El grupo `wazuh-lectura` habilita el visor. En **Discover** podés revisar [los eventos de identidad](observacion.md) junto con las alertas de la misión. Para cerrar tu sesión consultá también las [limitaciones de revocación](#salida-y-revocación).

**Contingencia.** Si el proveedor no está disponible, la misma página ofrece el formulario de usuario y contraseña local. La cuenta de lectura `socl_lector` conserva una clave independiente. `Centro.cmd credenciales wazuh` permite consultarla en una terminal interactiva privada. Reservá esta vía para contingencias, protegé el acceso a la distribución y no compartas la clave. El segundo factor de Keycloak no se aplica a ese formulario.

## Autenticación y alcance

Se usa SAML nativo de Wazuh 4.14.11 con OpenSearch Security 2.19.7.0. Wazuh Indexer conserva primero el dominio interno y luego el dominio SAML. El Dashboard permite elegir entre `basicauth` y `saml`. Seguí usando `localhost` como nombre del Dashboard. Cualquier otro origen deja de coincidir con los destinos registrados en el proveedor.

| Elemento                                      | Configuración del laboratorio                                                                                                                                                                                  |
| --------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Proveedor de identidad                        | `http://127.0.0.4:18082/realms/socl`                                                                                                                                                                           |
| Cliente y Entity ID del proveedor de servicio | `socl-wazuh`                                                                                                                                                                                                   |
| Recepción de la respuesta por POST            | `https://localhost:18443/_opendistro/_security/saml/acs`                                                                                                                                                       |
| Destino de salida SAML                        | `https://localhost:18443/_opendistro/_security/saml/logout`                                                                                                                                                    |
| Identidad                                     | `NameID` persistente, generado por el proveedor. Evita reutilizar como nombre técnico un alias o correo coincidente con una cuenta local.                                                                      |
| Autorización del cliente                      | Grupo raíz `wazuh-lectura` asociado al único rol simple del mismo nombre. El cliente emite `Roles` sin ámbitos adicionales ni acceso general a roles del dominio.                                              |
| Indexer                                       | El rol de origen `wazuh-lectura` se asigna a `socl_lector`. Permite lectura de las alertas, estadísticas, índices de monitorización y objetos compartidos, además de consultas básicas del estado del clúster. |
| API del Manager                               | La regla `socl_saml_consulta` comprueba `backend_roles` y asigna `readonly`. La regla de acceso local se conserva por separado.                                                                                |

La sesión del proveedor no concede por sí sola un permiso en Wazuh. Administrá las altas a través de la pertenencia al grupo. Una persona con privilegios administrativos en Keycloak podría otorgar el rol de cliente directamente o modificar su configuración. Reservá ese acceso y auditá los cambios. El perfil habilita la consulta conjunta de los registros del laboratorio. No hay segregación por escenario ni por persona.

Las solicitudes del servicio y las respuestas y aserciones del proveedor se firman con RSA y SHA-256. El navegador devuelve la respuesta a una URL HTTPS del Dashboard con certificado de la autoridad local. No se cambia la confianza global del sistema. El proveedor usa HTTP sobre la interfaz local y el contenido de la aserción no lleva cifrado XML. Este diseño depende del aislamiento del anfitrión y no está preparado para exponer el proveedor a una red. La cookie segura admite `SameSite=None` para el POST entre orígenes. Se exceptúan del filtro XSRF del Dashboard las dos rutas SAML indicadas en la tabla.

## Salida y revocación

**La revocación en Keycloak no corta de inmediato el acceso a un Dashboard ya abierto.** Para una baja, retirale el grupo a la persona, revocá sus sesiones en el proveedor y cerrá las sesiones del Dashboard en cada perfil utilizado. La [salida SAML del Dashboard](https://localhost:18443/auth/saml/logout) elimina la cookie de la aplicación y solicita la salida del proveedor. Puede afectar la sesión compartida en otras aplicaciones. Si el proveedor ya invalidó la sesión, la vuelta puede mostrar HTTP 401. Volvé al formulario local y comprobá que ya no se pueda leer la vista anterior sin autenticar. Si no tenés acceso al navegador, tratá la sesión existente como potencialmente válida hasta su vencimiento.

El cliente establece 120 segundos para presentar la aserción. En la prueba el límite `SessionNotOnOrAfter` fue de **una hora desde la emisión**. Con la configuración predeterminada, el [código de OpenSearch Security 2.19.7.0](https://github.com/opensearch-project/security/blob/2.19.7.0/src/main/java/com/amazon/dlic/auth/http/saml/AuthTokenProcessorHandler.java#L281-L302) usa ese límite para el token intercambiado. El Dashboard toma la expiración del token. La configuración general de 900 segundos con renovación por actividad no impone un corte absoluto de 15 minutos a este flujo. La hora es el límite derivado de la emisión observada. No se esperó una hora para verificar el vencimiento ni se probó una revocación global instantánea. Al modificar la política de sesiones del proveedor, volvé a verificar este plazo.

## Configuración y recuperación

Usá `Centro.cmd configurar identidad` con los servicios de Wazuh y Zabbix activos y Yamcs detenido. El procedimiento conjunto registra los clientes del laboratorio. Si sólo necesitás actualizar Wazuh, con el dominio `socl` ya configurado y ambos extremos activos, ejecutá desde la raíz del proyecto en G lo siguiente en una ventana de mantenimiento.

```powershell
.\.venv\Scripts\python.exe -B -m integraciones.wazuh.cliente_saml
```

El [cliente](../../integraciones/wazuh/cliente_saml.py) y la [configuración Linux](../../integraciones/wazuh/saml.py) comprueban la marca de `SOCL-Lab`. El instalador intercambia certificados públicos, conserva en Linux la clave privada del servicio y copia el certificado de firma RS256 activo del proveedor en metadatos locales. El par RSA de 3072 bits del servicio se genera por 825 días y se reutiliza. Las claves privadas y la clave de intercambio se protegen en la distribución dedicada. No las incluyas al distribuir los fuentes.

Al rotar la clave de firma del dominio, repetí la configuración antes de volver a habilitar usuarios. El certificado de confianza no se actualiza dinámicamente. Para renovar el par del servicio, planificá la sustitución conjunta de ambos extremos con una copia íntegra y probá el acceso local primero. El procedimiento detiene brevemente el Manager para actualizar la regla de lectura, vuelve a iniciarlo, aplica sólo `rolesmapping` y `config` al Indexer y reinicia el Dashboard. Valida la disponibilidad y el acceso de consulta local. Para confirmar la federación verificá también un inicio real autorizado y otro sin grupo.

Si falla la aplicación, el instalador intenta reponer los archivos anteriores y volver a aplicar las dos secciones. El alta del cliente en Keycloak y la regla de lectura del Manager son cambios independientes. Revisalos tras un fallo. Si necesitás retirar la federación del visor y existe la copia previa en `/etc/socl/wazuh/antes-de-saml`, la siguiente orden restaura las configuraciones de autenticación, asignación de roles y Dashboard de esa copia, con reinicio del visor.

```powershell
wsl.exe -d SOCL-Lab -u root --cd / --exec python3 -B /opt/socl/wazuh/saml.py local
```

La restauración puede reemplazar cambios posteriores de esos tres archivos. Conservá una copia actual antes de usarla. No desactiva el cliente en Keycloak ni elimina la regla del gestor o los datos del laboratorio.

## Comprobaciones realizadas

Se usaron dos cuentas temporales del dominio y la cuenta local de consulta. Las dos cuentas temporales se eliminaron y se verificó su ausencia tras las pruebas del 13 de diciembre de 2026.

| Caso                            | Resultado observado                                                                                                                                                                                                                         |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| SAML con MFA y grupo de lectura | Overview y Discover disponibles. `/api/v1/auth/authinfo` devolvió HTTP 200, usuario técnico distinto de los locales, sólo `socl_lector` y rol de origen `wazuh-lectura`.                                                                    |
| SAML sin grupo                  | Sin roles autorizados. El Dashboard mostró `missing-role` también al intentar acceder directamente a Discover.                                                                                                                              |
| Permisos efectivos              | La política de la API incluía `agent:read` y `manager:read`, sin `manager:restart`. El intento de crear un patrón compartido devolvió HTTP 403 con ambos perfiles de consulta. No se creó el objeto.                                        |
| Revocación en el proveedor      | Se confirmó que la cuenta de ensayo tenía cero sesiones en Keycloak y la sesión ya abierta del Dashboard seguía habilitada. Después de salir del Dashboard no quedaba cookie de autenticación y la consulta de identidad devolvió HTTP 401. |
| Proveedor detenido              | Un navegador con perfil limpio inició sesión con la cuenta local de consulta y obtuvo el rol de lectura. Zabbix detectó la parada y la recuperación.                                                                                        |

## Correspondencia con ISO/IEC 27001:2022

Los controles 5.15, 5.16 y 5.18 del Anexo A se relacionan con el identificador estable, los grupos y las pruebas de denegación. Los controles 5.17 y 8.5 se reflejan en el segundo factor federado, las firmas y la custodia local de claves. Los controles 8.2 y 8.3 se apoyan en la separación entre lectura y administración de ambas capas. La duración de las sesiones, las cuentas locales, la revisión periódica de privilegios y la rotación de certificados requieren gestión operativa. Estas medidas aportan evidencia técnica parcial para una evaluación de riesgos. No acreditan cumplimiento ni certificación. [ISO/IEC 27001:2022](https://www.iso.org/standard/27001) e [ISO/IEC 27002:2022](https://www.iso.org/standard/75652.html).

La configuración sigue la documentación de [Wazuh con Keycloak](https://documentation.wazuh.com/current/user-manual/user-administration/single-sign-on/keycloak.html), [RBAC de Wazuh](https://documentation.wazuh.com/current/user-manual/user-administration/rbac.html), [autenticación múltiple de OpenSearch](https://docs.opensearch.org/2.19/security/configuration/multi-auth/) y [SAML en OpenSearch 2.19](https://docs.opensearch.org/2.19/security/authentication-backends/saml/).
