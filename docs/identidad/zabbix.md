# Zabbix con identidad de laboratorio

Abrí [Zabbix con Keycloak](http://127.0.0.3:18081/index_sso.php) en el mismo perfil de navegador donde iniciaste sesión en SOCL. Si caducó la sesión, Keycloak vuelve a pedir identificación y segundo factor. Con el grupo `zabbix-lectura` podés consultar [Últimos datos](http://127.0.0.3:18081/zabbix.php?action=latest.view), equipos y problemas del laboratorio. Al salir desde Zabbix, el cierre federado también alcanza a Keycloak. Si querés mantener la sesión del proveedor, tené esto en cuenta antes de salir.

El [formulario local](http://127.0.0.3:18081/index.php) sigue disponible para contingencias si el proveedor está fuera de servicio. La cuenta local de consulta y la de mantenimiento son independientes. No se sincronizan contraseñas, no se entrega la cuenta de mantenimiento a usuarios federados y no hay un grupo que otorgue administración por SAML.

## Alcance y permisos

| Elemento                      | Configuración comprobada                                                                                                                                                                                        |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Proveedor de identidad        | `http://127.0.0.4:18082/realms/socl`                                                                                                                                                                            |
| Aplicación y Entity ID        | `http://127.0.0.3:18081/index_sso.php`                                                                                                                                                                          |
| Metadatos, recepción y salida | Sobre esa URL, `?metadata`, `?acs` por POST y `?sls` respectivamente                                                                                                                                            |
| Persona                       | Propiedad interna `id` de Keycloak en `kc_id`. Zabbix usa ese identificador estable como nombre técnico.                                                                                                        |
| Autorización                  | Sólo la coincidencia exacta de `zabbix-lectura` en `groups` concede el rol `SOCL / Lectura SAML`. El realm usa grupos de primer nivel y el mapeo omite la barra inicial. No reutilices ese nombre en subgrupos. |
| Recursos                      | Grupo `SOCL / Consulta SAML`, permiso 2 de lectura sobre `SOCL / Laboratorio` y ningún permiso sobre plantillas. API, acciones, módulos y edición deshabilitados.                                               |

Zabbix crea el usuario durante el primer inicio autorizado. Usa el identificador interno para evitar que una coincidencia de alias o correo con una cuenta local le permita asumir esa cuenta. Cada inicio SAML vuelve a evaluar la pertenencia al grupo. Cuando se retira el grupo, el siguiente intento de ingreso mueve la cuenta al grupo `Disabled` y deniega el acceso. **Quitar el grupo no cierra por sí solo una sesión ya abierta.** Ante una baja urgente, invalidá las sesiones activas tanto en Keycloak como en Zabbix. No hay sincronización SCIM. [Aprovisionamiento SAML de Zabbix 7.0](https://www.zabbix.com/documentation/7.0/en/manual/web_interface/frontend_sections/users/authentication/saml).

El instalador enumera y restringe también las acciones y vistas que ya existían al crear el rol. En esta versión los valores predeterminados sólo determinan los permisos de las funciones nuevas. La comprobación posterior lee los permisos efectivos por API. [Reglas de roles de Zabbix](https://www.zabbix.com/documentation/7.0/en/manual/api/reference/role/object).

## Instalación y renovación

Con Keycloak, el realm y el laboratorio de Zabbix ya en marcha, ejecutá el instalador en la raíz del proyecto en G.

```powershell
.\.venv\Scripts\python.exe -B -m integraciones.zabbix.cliente_saml
```

El procedimiento registra o actualiza un único cliente de Keycloak y un directorio SAML. Verifica la marca de `SOCL-Lab` y se detiene ante un directorio SAML ajeno. La configuración PHP incluye el archivo de federación sólo si existe. La reinstalación ordinaria reutiliza la clave y el certificado del proveedor de servicio. El certificado RSA de 3072 bits es válido por 730 días. La clave privada permanece en el sistema de archivos de la distribución dedicada, en `/etc/zabbix/saml/sp.key`, con propietario root, grupo www-data y modo 0640.

Después de rotar la clave de firma del realm, repetí la instalación para fijar el certificado público RS256 activo. Si renovás el par del servicio, reemplazá juntos `sp.key` y `sp.crt` en una ventana de mantenimiento, conservá sus permisos y repetí el procedimiento. Si los archivos son incompletos, el par no coincide o falta menos de un día para vencer, la instalación se detiene.

Las solicitudes, respuestas y aserciones requieren firma. El cliente usa RSA-SHA256, y cifra la aserción con AES-256-GCM. Para envolver la clave de sesión usa RSA-OAEP con el perfil clásico MGF1 y SHA-1 admitido por xmlseclibs en PHP 8.3. Las firmas siguen usando SHA-256. Se verifican el esquema XML y el destino con el modo estricto de la biblioteca nativa. Los retornos del cliente se limitan a las dos rutas registradas. [Clientes SAML de Keycloak](https://www.keycloak.org/docs/latest/server_admin/) y [campos del directorio en Zabbix](https://www.zabbix.com/documentation/7.0/en/manual/api/reference/userdirectory/object).

El transporte HTTP se limita al loopback de esta estación. La firma y el cifrado de la aserción no protegen el resto del tráfico HTTP. Esta instalación requiere un anfitrión de confianza. Para operar por red se necesitarían HTTPS, nuevos orígenes y una revisión de certificados, cookies y controles de acceso.

## Prueba repetible

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_zabbix_saml.py
.\.venv\Scripts\python.exe -B -m integraciones.zabbix.probar_saml
```

La primera orden ejecuta seis pruebas de contrato sin servicios. La segunda requiere el laboratorio activo y Chromium de Playwright ya instalado en G. Usa una identidad temporal, un perfil descartable y un segundo factor exclusivo del ensayo. Devuelve indicadores JSON sin contraseñas, identificadores de personas, cookies ni aserciones. Puede esperar hasta el siguiente intervalo TOTP.

En la prueba con Keycloak 26.8.2 y Zabbix 7.0.32 se verificaron dos instalaciones consecutivas, coincidencia de metadatos locales, alta por MFA, recepción del POST firmado y cifrado, rol de consulta, acceso a Últimos datos, cierre federado y nuevo pedido de identificación. Se retiró el grupo de la identidad sintética y se comprobó tanto el rechazo web como la inhabilitación por API. Después se retiraron ambas cuentas del ensayo. También se comprobó el ingreso y la salida del visor local en un perfil separado.

Para una prueba conjunta con otra identidad descartable, ejecutá `integraciones.zabbix.probar_saml.limpiar(nombre)` antes de `admin.remove_test(nombre)`, con los servicios aún activos. La limpieza exige que el identificador coincida con el alta de prueba guardada en G, el usuario de Keycloak y el directorio SAML del laboratorio.
