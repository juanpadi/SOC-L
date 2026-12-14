# Yamcs con Keycloak

Abrí [Yamcs](http://127.0.0.2:18090/) en el mismo perfil de navegador que usaste para entrar en SOCL con Keycloak. Elegí la instancia `socl` y el procesador `realtime`. Si el proveedor necesita comprobar tu identidad, te pedirá que ingreses y completes el segundo factor. Para ver la telemetría necesitás el grupo **`yamcs-lectura`** del ámbito `socl`. Los roles de SOCL por sí solos no conceden acceso a Yamcs.

Para contingencias, abrí el [formulario local de Yamcs](http://127.0.0.2:18090/auth/authorize?client_id=yamcs-web&state=Lw&response_mode=query&response_type=code&scope=openid&redirect_uri=http%3A%2F%2F127.0.0.2%3A18090%2Fcb) en una ventana privada. La orden `.\Centro.cmd credenciales yamcs` muestra la clave de `consulta` en una terminal interactiva. El formulario utiliza la cuenta local que ya existía en [la etapa 4](../etapa4/yamcs.md). Su ingreso es independiente de Keycloak y no requiere su segundo factor. La cuenta técnica `estado_socl` sigue limitada a enlaces y copias de paquetes.

## Alcance y permisos

| Elemento                 | Configuración                                                              |
| ------------------------ | -------------------------------------------------------------------------- |
| Proveedor                | `http://127.0.0.4:18082/realms/socl`                                       |
| Cliente                  | `yamcs`, confidencial, flujo de código de autorización                     |
| Retorno registrado       | `http://127.0.0.2:18090/oidc-browser-callback`                             |
| Retorno después de salir | `http://127.0.0.2:18090/`                                                  |
| Notificación de cierre   | `http://127.0.0.2:18090/openid/backchannel-logout`                         |
| Identidad técnica        | `sub` de Keycloak en formato UUID, con emisor fijo                         |
| Permiso                  | La ruta completa `/yamcs-lectura` en `socl_groups` concede sólo `Consulta` |

El [módulo oficial OpenID Connect](https://docs.yamcs.org/yamcs-server-manual/security/authmodules/openid/) realiza el intercambio de código y la comprobación del ID token. Su [implementación 5.14.2](https://github.com/yamcs/yamcs/blob/yamcs-5.14.2/yamcs-core/src/main/java/org/yamcs/security/OpenIDAuthModule.java) verifica la firma contra las claves del proveedor, el emisor, la audiencia y las marcas temporales. El [mapeo de grupos de Keycloak](https://www.keycloak.org/docs-api/latest/javadocs/org/keycloak/protocol/oidc/mappers/GroupMembershipMapper.html) incluye las rutas completas en el ID token de este cliente.

La [extensión ConsultaOIDC](../../integraciones/yamcs/servidor/ConsultaOIDC.java) lee el grupo del ID token después de la verificación oficial. Rechaza la identidad sin grupo antes del alta local y repite la comprobación al renovar. Usar `sub` evita que la coincidencia de un alias con `consulta` o `estado_socl` permita asumir esa cuenta. El [módulo YAML](https://docs.yamcs.org/yamcs-server-manual/security/authmodules/yaml/) conserva las dos identidades de contingencia y servicio. La extensión rechaza otras fuentes de autenticación.

`Consulta` permite leer los parámetros de `/SOCL`, el paquete `/SOCL/TM`, los enlaces, las alarmas, los eventos y el diccionario. La instancia carece de mandos. Ninguna cuenta federada recibe superusuario, configuración o permisos de operación. SOCL conserva la autoridad sobre la misión.

La política de Java 17 agrega al servidor únicamente la conexión saliente a `127.0.0.4:18082`. Las rutas del proveedor quedan fijas. El cliente desactiva flujos implícito, de contraseña directa y de cuenta de servicio, y restringe el retorno a una sola URL. Usa el flujo nativo de Yamcs 5.14.2, sin PKCE. El transporte HTTP se limita al loopback de una estación de confianza. Las firmas de los tokens no cifran el tráfico. No publiques estas rutas en la red.

## Sesiones y bajas

Salir desde Yamcs con una identidad federada solicita también el cierre en Keycloak, lo que puede afectar a otras aplicaciones del laboratorio. Quitar un grupo no extingue de inmediato una sesión abierta. Para una baja urgente, cerrá las sesiones del usuario en Keycloak y comprobá que la aplicación rechace nuevas consultas. Yamcs procesa la notificación firmada de cierre por el canal posterior. Los tokens de acceso de Yamcs se configuraron con 60 segundos de vigencia y los del cliente de Keycloak con 120 segundos. Esas vigencias no garantizan un plazo exacto de propagación.

Al primer ingreso autorizado Yamcs crea un [registro de identidad externa](https://docs.yamcs.org/yamcs-server-manual/web-interface/admin/access-control/users/). Al retirar la cuenta de ensayo en Keycloak se conserva en Yamcs la referencia histórica al usuario, sin contraseña local. Para invalidar el acceso basta con retirar la identidad y revocar las sesiones. El verificador preserva la referencia para auditoría y nunca crea un administrador en Yamcs.

## Reaprovisionamiento

Con Keycloak y el ámbito `socl` ya preparados, se puede renovar sólo la integración de Yamcs desde la raíz en G. Estas órdenes detienen brevemente el consumidor y conservan el archivo de telemetría.

```powershell
.\Centro.cmd detener yamcs
.\.venv\Scripts\python.exe -B -m integraciones.yamcs.servidor.identidad
.\Centro.cmd iniciar yamcs
.\.venv\Scripts\python.exe -B -m integraciones.yamcs.servidor probar
```

El [aprovisionador](../../integraciones/yamcs/servidor/identidad.py) crea o actualiza el cliente y verifica el secreto antes de regenerar la configuración. Las credenciales administrativas de Keycloak nunca se entregan a la JVM de Yamcs. El secreto específico del cliente se conserva bajo `.local\etapa4\yamcs` en `oidc.key` y `etc\security.yaml`, fuera de Git. Al reinstalar el servidor, `oidc.key` permite reconstruir esa configuración sin llamar a la API administrativa.

## Comprobaciones

Las pruebas unitarias funcionan sin servicios. La validación de navegador requiere Keycloak, la instancia persistente de Yamcs y Chromium de pruebas disponibles.

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_identidad_yamcs tests.test_servidor_yamcs
.\.venv\Scripts\python.exe -B -m integraciones.yamcs.servidor.validar_identidad
```

El [ensayo de integración](../../integraciones/yamcs/servidor/validar_identidad.py) prepara dos identidades sintéticas, utiliza [Chromium en perfiles separados](../../integraciones/yamcs/servidor/validar_identidad.cjs) y retira las cuentas de Keycloak al terminar. Usa el segundo factor real de esas cuentas y no imprime claves, semillas ni tokens.

| Comprobación ejecutada                             | Resultado observado                                                                                               |
| -------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| Ingreso con `yamcs-lectura` y segundo factor       | HTTP 200 en usuario y archivo de paquetes, sólo `Consulta`, cero mandos                                           |
| Identidad con sólo `socl-observador`               | HTTP 401 en intercambio de código y consulta del usuario                                                          |
| Revocación desde Keycloak con el navegador abierto | `GET /api/user` pasó de 200 a 401 en la sesión que estaba autorizada                                              |
| Formulario local con `consulta`                    | Acceso de lectura conservado                                                                                      |
| Reinicio tras aplicar OIDC                         | 180 tramas, dos alarmas y la misma huella SHA-256 del [ejercicio de referencia](../etapa4/yamcs-persistente.json) |

Se probó primero un servidor aislado en el puerto 18091 y se verificó el reaprovisionamiento del mismo cliente de ensayo. El piloto y su cliente se eliminaron. Las comprobaciones posteriores se ejecutaron en la instancia persistente del puerto 18090.
