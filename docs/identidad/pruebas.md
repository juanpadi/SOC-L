# Registro de validación · 13 de diciembre de 2026

Rama `mejora/identidades-socl` sobre `a979db1`. Se usó la instalación local en G, con SOCL modular en el escenario `etapa4` y los servicios de la distribución exclusiva `SOCL-Lab`. Se utilizaron usuarios sintéticos y navegadores descartables. La activación y el registro TOTP de cada persona quedan a cargo de su titular. Ninguna prueba necesitó su contraseña.

## Resultados

| Caso | Resultado observado |
| --- | --- |
| Proveedor | Keycloak 26.8.2 en Java 21 portátil. Escuchas exclusivas en `127.0.0.4`, puertos 18082 y 19082. La base y los clientes sobrevivieron al reinicio. |
| Activación | En una misión descartable, alta deshabilitada, verificación local, contraseña nueva, factor obligatorio y rescate para último operador. Se probaron cambio de grupos, suspensión, rehabilitación y alta temporal con cambio de contraseña obligatorio en Keycloak real. El menú rechaza salidas redirigidas. |
| Inicio único | Un navegador, una autenticación MFA de operador en SOCL y acceso subsiguiente a Open MCT, Yamcs, Zabbix y Wazuh sin volver a entregar una contraseña. Se verificaron los permisos de consulta desde las propias aplicaciones. |
| SOCL | Observador con acción rechazada por HTTP 403 y revisión intacta. Se denegó el ingreso sin grupo SOCL. Al revocar la sesión y al deshabilitar otro usuario, la siguiente consulta protegida devolvió 401. |
| Expiración | Tras 302 s sin peticiones de renovación, el token con vigencia de 300 s ya no autorizó `/api/state`. Se comprobó también la caducidad del plazo absoluto con reloj controlado. No se aguardó una hora en todos los productos. |
| Interrupción y emergencia | Con el proveedor detenido durante unos 58 s, se rechazó la sesión federada existente y un nuevo intento OIDC. Se pudo ingresar como observador con la cuenta de contingencia de SOCL y abrir el visor local de Wazuh. Tras arrancar Keycloak la vieja sesión de misión siguió inválida y se repitió el acceso completo con otra identidad. |
| Yamcs 5.14.2 | Cliente confidencial, sólo `Consulta`. Sin grupo o tras revocación, el servicio respondió 401. Se preservaron 180 paquetes, dos alarmas y cero mandos. |
| Zabbix 7.0.32 | 16 comprobaciones reales de roles, firma, cifrado, alta al ingreso, salida federada y retiro del grupo. El acceso local siguió disponible. El [registro de disponibilidad](observacion.md) verificó tres lecturas consecutivas de caída y la recuperación. |
| Wazuh 4.14.11 | Inicio SAML autorizado y denegación sin rol. Lectura sin escritura y acceso de emergencia. La revocación central por sí sola no cerró la sesión abierta del Dashboard. Se comprobó el cierre desde el navegador. En el corte de control, las 89 identidades de evento coincidieron entre entrada, gestor e índice. Hubo siete documentos repetidos, detallados en [observación](observacion.md). |
| Historial | Se comparó SHA-256 sobre las filas de TM ordenadas por secuencia antes y después. En principal se conservaron 31 muestras y en `etapa4`, 180. Las pruebas y reinicios sí agregan eventos normales de auditoría. |

La ejecución final de `.\Probar.cmd etapa4` pasó 168 pruebas de Python. También pasó la comparación de 180 paquetes, el diagnóstico del centro y los recorridos de las ocho vistas de Meridiano en escritorio y móvil, tanto en modo clásico como modular. Se comprobaron [el acceso con Keycloak](acceso.png) y [el formulario de emergencia](acceso-movil.png).

## Repetición

Con la estación ya preparada y la misión de etapa 4 pausada, desde una terminal en la raíz de G con el entorno de [scripts/entorno.cmd](../../scripts/entorno.cmd) inicializado, ejecutá las órdenes siguientes. Para PowerShell podés usar `cmd.exe /d /c "call scripts\entorno.cmd local && .venv\Scripts\python.exe -B -m integraciones.identidad.prueba centro"`. Se requiere Chromium de Playwright en `.local\browsers`.

```bat
call scripts\entorno.cmd local
call Centro.cmd estado
call Centro.cmd diagnostico
.venv\Scripts\python.exe -B -m integraciones.identidad.prueba centro
.venv\Scripts\python.exe -B -m integraciones.yamcs.servidor.validar_identidad
.venv\Scripts\python.exe -B -m integraciones.zabbix.probar_saml
.venv\Scripts\python.exe -B -m integraciones.identidad.prueba expiracion
Probar.cmd etapa4
```

Ejecutá la siguiente orden **sólo en una ventana de prueba**. Interrumpe el proveedor real del laboratorio, afecta sesiones y provoca un aviso de disponibilidad. Requiere que siga vigente el acceso de ensayo original de observación. Las pruebas no cambian las contraseñas del laboratorio.

```bat
.venv\Scripts\python.exe -B -m integraciones.identidad.prueba caida
```

La prueba de centro retira sus usuarios de Keycloak y la cuenta temporal aprovisionada en Zabbix. Yamcs conserva referencias de auditoría sin contraseña. Los ensayos dejan eventos legítimos de seguridad. En caso de interrupción comprobá la salud de Keycloak, verificá las identidades de ensayo por su UUID antes de retirarlas y confirmá que no queden sesiones.

Los [tests del protocolo](../../tests/test_oidc.py) usan RSA efímero y transporte en memoria. Cubren además audiencia, firma, emisor, vencimiento, grupos ambiguos, renovación, cookie de retorno, estado de un uso, CSRF y reserva de nombre. Los [tests de cuentas](../../tests/test_activacion.py) comprueban cancelación, reutilización de contraseña, identidad reemplazada y protección del último operador. Estos casos complementan el recorrido con los servicios reales.
