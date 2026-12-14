# SOCL · Identidad del centro

## Primer ingreso

En la estación del laboratorio usá una terminal privada, sin elevar privilegios. Para una invitación ya preparada, mantené la misión principal detenida. El escenario `etapa4` puede seguir abierto.

```powershell
# Abrí PowerShell en la raíz del proyecto.
.\Centro.cmd estado identidad
.\Centro.cmd activar identidad
```

1. Ingresá tu usuario y la contraseña de la misión principal. La terminal la comprueba localmente contra Argon2id. Elegí una contraseña **nueva y exclusiva** para Keycloak de 14 a 256 caracteres. La terminal oculta la escritura.
2. Si sos el último operador local, la terminal muestra una cuenta de rescate generada una sola vez para la misión principal. Guardala en un gestor seguro antes de confirmar. La cancelación previa conserva la invitación.
3. Abrí [Meridiano](http://127.0.0.1:8765/) y seleccioná **Ingresar con Keycloak**. Usá la contraseña nueva y registrá tu propio autenticador TOTP. Escaneá el QR únicamente con ese autenticador. Completá el alta en ese momento y mantené la hora del dispositivo sincronizada.
4. Desde **Seguridad** abrí las demás aplicaciones en el mismo perfil. Wazuh ofrece **Ingresar con Keycloak**. El certificado HTTPS del Dashboard es local. Verificá su identidad antes de aceptarlo. [Zabbix por SAML](http://127.0.0.3:18081/index_sso.php) y [Yamcs por OIDC](http://127.0.0.2:18090/) admiten la sesión del proveedor.

La invitación carece de contraseña y permanece deshabilitada hasta la activación. En ese momento se reserva el nombre para la vía federada en todos los escenarios de esta instalación. Los archivos históricos conservan sus filas firmadas. SOCL rechaza un acceso local con un nombre reservado, incluso desde una restauración anterior. Conservar juntos el registro privado de reservas y la base de Keycloak es indispensable para sostener esa garantía. Un clon sin el registro o una versión anterior del software podrían aceptar una credencial histórica. Tratá los respaldos como material sensible.

[Acceso en escritorio](acceso.png) · [Contingencia en móvil](acceso-movil.png)

## Icono del portal de autenticación

El ámbito `socl` usa el [tema de acceso Austral](../../integraciones/identidad/login/theme.properties). Hereda los formularios de `keycloak.v2` para el ingreso, el segundo factor y el cierre de sesión. El símbolo de la cabecera y los iconos de pestaña proceden del [sistema de diseño](../../socl/ui/brand/). El [publicador](../../integraciones/identidad/tema.py) copia estos archivos al directorio privado de temas de Keycloak. Una huella del contenido identifica cada versión en la URL y evita reutilizar iconos en caché.

[Portal en escritorio](portal-austral.png) · [Portal en móvil](portal-austral-movil.png)

El tema se activa al configurar la identidad y se actualiza al iniciar el proveedor. Para aplicarlo con Keycloak ya en marcha, ejecutá esta orden desde la raíz del proyecto en G y recargá la pantalla de ingreso.

```powershell
.\.venv\Scripts\python.exe -B -m integraciones.identidad.tema
```

La orden utiliza el cliente de gestión del ámbito y sólo cambia `loginTheme`. En la pestaña Red del navegador, comprobá que el SVG de la cabecera apunte a `/login/socl-austral-<huella>/austral.svg` dentro de los recursos del proveedor. [Documentación de temas de Keycloak](https://www.keycloak.org/ui-customization/themes).

## Administración y permisos

`.\Centro.cmd usuarios identidad` administra el ámbito `socl` mediante la API oficial en una terminal privada. Está disponible para quien controla la cuenta de Windows que custodia el laboratorio. El menú ofrece `ver`, `invitar`, `alta`, `permisos`, `revocar`, `suspender` y `habilitar`. Para el alta de una persona sin cuenta anterior se genera una contraseña temporal de uso individual. Debe cambiarla en el primer ingreso y registrar TOTP. Para una persona ya registrada en la misión principal elegí `invitar`. La invitación conserva su rol de misión y admite grupos de lectura adicionales. Los nombres de emergencia, servicio y ensayo están reservados. Evitá homónimos con cuentas de otros escenarios.

| Destino | Protocolo y decisión de acceso | Límite verificado |
| --- | --- | --- |
| SOCL, cualquier escenario | OIDC, exactamente un grupo `socl-operador` o `socl-observador` | El operador puede actuar en el simulador. Un observador recibe HTTP 403 ante una acción. Sin rol o con ambos se deniega. |
| Open MCT | Misma sesión y rutas protegidas de SOCL | No tiene cliente ni cuenta independiente. Puede leer telemetría. |
| [Yamcs](yamcs.md) | OIDC y `yamcs-lectura` | Rol `Consulta`, sin privilegios de mando. El cliente nativo de esta versión no usa PKCE. |
| [Zabbix](zabbix.md) | SAML, `zabbix-lectura` y alta al primer acceso | Lectura del grupo de equipos del laboratorio sin API ni administración. |
| [Wazuh](wazuh.md) | SAML y rol de cliente asignado a `wazuh-lectura` | Rol `socl_lector`. El panel y su API conservan autorizaciones propias. |

Los grupos de consulta son independientes y de primer nivel. No repitas esos nombres en subgrupos. `permisos` reemplaza la selección completa, interrumpe las sesiones y mantiene la cuenta deshabilitada si falla la modificación. El estado operativo de cada escenario, la clave HMAC y las cuentas de emergencia siguen separados. Los simuladores y el enlace no reciben tokens.

## Revocación y contingencias

- Para una baja usá `suspender`. Para invalidar sesiones conservando el derecho a entrar, elegí `revocar`. Comprobá con `ver` que Keycloak informa cero sesiones. La primera opción impide una nueva autenticación. El cierre de SOCL solicita también la salida central y avisa si no pudo confirmarla.
- SOCL consulta el estado del token en cada solicitud protegida y rechaza la sesión ante una revocación, expiración o pérdida del proveedor. Open MCT pasa por la misma autorización. Yamcs procesa una notificación firmada de cierre. Las acciones que ya se aceptaron y los datos ya descargados no se pueden retirar mediante el cierre.
- **Las sesiones SAML locales requieren atención adicional.** Comprobá y cerrá las sesiones de Zabbix y Wazuh en cada producto. En Wazuh se verificó que el navegador ya autenticado seguía autorizado tras revocar en Keycloak. Usá la [salida local de Wazuh](https://localhost:18443/auth/saml/logout) desde ese perfil y verificá que vuelva a requerir ingreso. La sesión SAML medida fue de hasta una hora. En Zabbix la eliminación del grupo deniega el próximo inicio. Consultá las guías por producto para el cierre urgente.
- Si Keycloak no está disponible, elegí **Acceso local de emergencia** en Meridiano. `.\Centro.cmd credenciales socl` muestra sólo las claves iniciales del ensayo `etapa4` en una terminal. Una rotación las invalida. Para principal usá el rescate que guardaste. En nuevos escenarios, configurá un operador de emergencia diferente del nombre de usuario federado. `.\Iniciar.cmd --escenario NOMBRE --cuenta USUARIO operador` permite rotar una cuenta de ese escenario detenido.
- Las guías de cada producto detallan el acceso local de contingencia. Esas cuentas no dependen del segundo factor de Keycloak y deben mantenerse restringidas, auditadas y rotadas. Si perdés el autenticador, suspendé la cuenta y verificá la identidad de la persona antes de gestionar un nuevo factor. No se habilitó recuperación pública ni correo de autoservicio.

## Arquitectura y custodia

El [lanzador](../../integraciones/identidad/__init__.py) ejecuta Keycloak 26.8.2 y Temurin 21.0.13.1+2 portátiles como proceso local en G. Se verifican SHA-256 de ambas distribuciones y del compilador. La URL del emisor es `http://127.0.0.4:18082/realms/socl` y la de [salud](https://www.keycloak.org/server/health) es `http://127.0.0.4:19082/health/ready`. Se verificaron ambas escuchas en loopback. No se instala un servicio del sistema operativo. La caché es local y H2 persiste en disco. Es un nodo de laboratorio sin alta disponibilidad. HTTP en loopback asume una estación de confianza. No protege frente a un proceso malicioso con control local ni debe exponerse a la red.

El [cliente de SOCL](../../socl/oidc.py) usa código de autorización, PKCE S256, `state` de un uso ligado a una cookie de cinco minutos y `nonce`. Valida RS256 con las claves del emisor, audiencia, emisor, cliente autorizado y vigencia. Los tokens sólo viven en el proceso. La cookie de misión es HttpOnly y SameSite Strict. Las acciones siguen exigiendo rol, origen, CSRF y revisión. Se fijaron 300 s para tokens de acceso de SOCL, renovación durante los últimos 30 s de actividad, 900 s de inactividad SSO y una hora de sesión máxima. Un token ya vencido por inactividad exige iniciar otra sesión de SOCL. El flujo `socl-mfa` exige la contraseña y el segundo factor al crear la sesión de navegador. La cookie SSO permite reutilizarla sin repetir el desafío en cada producto. Referencias en [OIDC Core](https://openid.net/specs/openid-connect-core-1_0.html) y [endpoints de Keycloak](https://www.keycloak.org/securing-apps/oidc-layers).

La [administración](../../integraciones/identidad/admin.py) retira el [servicio de arranque temporal](https://www.keycloak.org/server/bootstrap-admin-recovery) de `master` después de comprobar la capacidad de gestión de `socl`. Un cliente técnico confidencial sin inicio de sesión humano tiene el rol `realm-admin` únicamente en `socl`. Es un secreto de alto privilegio. SOCL usa otro cliente sin permisos administrativos. El uso del cliente de gestión queda registrado en Keycloak, pero las operaciones de varias personas bajo la misma identidad de Windows no son atribuibles individualmente.

La carpeta `.local\identidad` restringe herencia a la cuenta que prepara la instalación, SYSTEM y administradores. Contiene H2, credenciales de cliente, invitaciones, reservas y registros sensibles. Los procesos de Windows bajo esa misma cuenta carecen de aislamiento fuerte entre sí. No subas esa carpeta ni los respaldos al repositorio. Para preservar la identidad, detené el proveedor y protegé una copia íntegra y coherente de esa carpeta junto con las configuraciones privadas de sus clientes. Una restauración antigua puede reactivar permisos. Comprobá las bajas y renová claves si hay dudas sobre su integridad. No se comprobó una restauración de H2 en otra máquina.

## Instalación y operación

En una instalación completa de [etapa 4](../etapa4/README.md) en G, con SOCL-Lab y sus productos ya preparados, actualizá las dependencias bloqueadas con `.\Instalar.cmd`. La preparación inicial requiere acceso a los repositorios oficiales de software. Para aplicar la federación durante una ventana de mantenimiento, mantené disponibles Wazuh y Zabbix y detené primero SOCL y Yamcs.

```powershell
.\Centro.cmd detener socl
.\Centro.cmd detener yamcs
.\Centro.cmd instalar identidad
.\Centro.cmd configurar identidad
.\Centro.cmd iniciar
.\Centro.cmd diagnostico
```

El aprovisionamiento de identidad instala los binarios y configura los clientes. Para actualizar una copia anterior seguí primero el [procedimiento del canal de observación](observacion.md#despliegue). Las configuraciones SAML fijan el certificado de firma. Repetí su aprovisionamiento al rotarlo. Para una instalación ya operativa basta con `.\Centro.cmd iniciar`. También se admite `iniciar`, `estado`, `detener` y `recuperar` con el componente `identidad`. `.\Iniciar.cmd` usa el cliente ya preparado y requiere que Keycloak esté en ejecución para el acceso federado.

[Validación y límites de las pruebas](pruebas.md) · [Correspondencia con ISO/IEC 27001:2022](controles.md)
