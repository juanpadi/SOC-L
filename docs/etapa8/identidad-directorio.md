# Directorio empresarial de práctica

El módulo opcional despliega un controlador de dominio **Samba AD DC**, un DNS interno y una copia privada de **Keycloak** en un único entorno descartable. Los participantes administran identidades sintéticas con operaciones limitadas de `samba-tool` y de la API de Keycloak. Los datos, usuarios y sesiones del puesto habitual, de las instancias de práctica y de la copia del directorio permanecen separados. La prueba técnica de indisponibilidad sirve como base para IAM-03. La evaluación interactiva del alumno queda fuera de esta prueba.

## Antes de entrar

Se requiere el entorno SOCL-Lab de WSL2 preparado en G, la imagen original Ubuntu 24.04.5, el ZIP de Keycloak 26.8.2 y la instalación Python del proyecto. El lanzador requiere que SOCL-Lab esté activo. Se comprueban 6 GiB libres en G, más de 5 GiB dentro del volumen Linux, 3 GiB de RAM libre en Windows y al menos 2 000 000 KiB disponibles en Linux. Son umbrales de inicio elegidos para la práctica. La JVM de Keycloak usa un máximo de 384 MiB de heap y ve dos procesadores. El proceso de preparación se inicia con prioridad reducida.

Ejecutá en PowerShell desde la raíz del proyecto.

```powershell
$env:TEMP = $env:TMP = $env:TMPDIR = "$PWD\.local\tmp"
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -B -m integraciones.directorio verificar
```

| Operación     | Efecto                                                                                                                                                       |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `verificar`   | Comprueba el entorno, la imagen, el ZIP, los paquetes fijados y los recursos del anfitrión.                                                                  |
| `procedencia` | Repite la resolución sobre los índices Ubuntu locales. Contrasta las firmas y el lote del repositorio. Si cambian versiones o faltan índices exige revisión. |
| `preparar`    | Descarga únicamente los paquetes públicos de Ubuntu que falten en la carpeta de G. Un paquete ya presente con hash distinto interrumpe la operación.         |
| `administrar` | Inicia la consola local y mantiene el dominio disponible hasta salir o alcanzar el límite de 40 minutos.                                                     |
| `ensayar`     | Ejecuta las comprobaciones reproducibles sin intervención del alumno y cierra el entorno.                                                                    |

## Práctica manual

```powershell
.\.venv\Scripts\python.exe -B -m integraciones.directorio administrar
```

La [consola](../../integraciones/directorio/__main__.py) crea desde cero la raíz, el dominio, las unidades, el usuario de entrenamiento, la cuenta de lectura, el grupo y el realm. Esperá a que muestre el menú. Cada palabra ejecuta una operación fija de [administración y observación](../../integraciones/directorio/dominio.py) sobre el entorno actual. Los comandos administrativos de Samba entran por la función oficial de `samba-tool` dentro de la copia, con los argumentos por un conducto privado. La consola no interpreta comandos arbitrarios.

1. Usá `estado`, `usuarios`, `grupos` y `politica`. Anotá la pertenencia, el estado de la identidad y la política de bloqueo. Los listados se filtran a las cuentas del ejercicio.
2. Ejecutá `ingresar` y `sesion`. Contrastá autorización, estado del token y pertenencia al grupo. `retirar` y `asignar` actúan sobre el grupo de consulta. Después de cada cambio, volvé a comprobar la sesión y el grupo.
3. Usá `deshabilitar`. Comprobá `sesion` y luego `ingresar` para distinguir la sesión anterior de una autenticación nueva. Ante una denegación, el formulario puede volver a responder HTTP 200. El resultado relevante es si se obtuvo autorización. Aplicá `revocar` y revisá la sesión. Volvé a usar `habilitar` y `ingresar`.
4. Con un ingreso confirmado, usá `interrumpir` para detener sólo el controlador de la práctica. Observá la sesión previa y probá un nuevo ingreso. `recuperar` arranca otra vez el servicio con los datos actuales. Comprobá el acceso.
5. Deshabilitá la identidad sintética y verificá su estado antes de usar `restaurar`. Esta operación detiene el servicio, comprueba la huella del respaldo inicial, conserva los directorios retirados hasta el cierre y extrae una copia en frío con permisos y atributos. Volvé a verificar grupo, identidad y acceso. El respaldo se restringe a un controlador aislado sin réplicas. No es un procedimiento de recuperación de un bosque.
6. Usá `auditoria` y `salir`. Conservá el nombre del registro de la ejecución. El resumen contiene resultados agregados. El cierre descarta la base y los registros crudos del ejercicio.

La práctica se ejecuta con un Keycloak de desarrollo independiente, HTTPS interno, almacenamiento H2 local y una cuenta sintética con contraseña generada de un solo ejercicio. No configura un segundo factor en ese realm. La comprobación con MFA del proveedor de misión figura en el [ensayo de identidades del puesto](identidad.md).

## Fichas de investigación

Podés consultar cada consigna desde la consola con `iam-01`, `iam-02` o `iam-03`. Leer una ficha no altera el dominio. Las decisiones quedan a cargo del participante. Usá una sesión nueva o recuperá la situación inicial antes de pasar al siguiente caso. Las acciones se registran en orden, con segundos transcurridos. El instructor evalúa la evidencia y la justificación. Las fichas no asignan una puntuación automática.

### IAM-01 — Privilegios inesperados

**Objetivo.** Determinar por qué una identidad autenticada puede haber perdido el derecho a consultar el parte de la práctica. El parte contiene sólo una confirmación sintética. Su autorización exige un token activo y pertenencia vigente a `Aula-Consulta`.

1. Contrastá `estado`, `grupos` y `auditoria`. Usá `ingresar` y `acceso`. Registrá las dos condiciones de acceso antes del incidente.
2. Para introducir el cambio controlado, usá `retirar`. Compará `grupos`, la respuesta de Keycloak, `sesion` y `acceso` sin obtener otra credencial. Determiná si cambió la identidad, la pertenencia o la vigencia.
3. Reponé la pertenencia autorizada con `asignar`. Comprobá el parte y la auditoría. Si la sesión venció, consigná el vencimiento antes de autenticarte otra vez.

**Criterio de cierre.** Las dos fuentes concuerdan sobre la pertenencia, el parte se niega durante el retiro y se recupera con autorización válida. Un token activo no conserva por sí solo el privilegio. No se debe extrapolar este resultado a aplicaciones que usen exclusivamente grupos incorporados al token.

### IAM-02 — Sesión persistente

**Objetivo.** Averiguar si la deshabilitación de una identidad de AD impide simultáneamente autenticarse y seguir usando una sesión anterior.

1. Obtené una sesión con `ingresar`. Registrá `sesion` y `acceso`. Introducí la baja temporal con `deshabilitar` y contrastá `estado` con el resultado de `sesion`.
2. Probá `ingresar` una vez y consultá `acceso`. Un ingreso fallido conserva la referencia al token anterior para la investigación. Distinguí el código HTTP del formulario, la emisión de una credencial y la decisión del parte.
3. Aplicá `revocar` antes de `habilitar`. La función solicita el cierre a Keycloak, comprueba que no queden sesiones para el sujeto y exige que la introspección no acepte el token anterior. Verificá un nuevo ingreso autorizado y compará los eventos de `auditoria`.

**Criterio de cierre.** Presentá el estado de la cuenta, de la sesión y de la aplicación antes y después de cada intervención. La sesión puede quedar inactiva por el control de cuenta de AD incluso antes de revocarla. No se exige que persista. La caducidad configurada del token es de 120 s. Los recursos ya cargados y otras sesiones de otras aplicaciones requieren comprobaciones propias.

### IAM-03 — Indisponibilidad del directorio

**Objetivo.** Distinguir una falla del proveedor LDAP de una baja individual y verificar el retorno sin conceder privilegios adicionales.

1. Partí de un ingreso autorizado. Usá `interrumpir` y observá `estado`, `sesion`, `ingresar` y `acceso`. El estado administrativo local puede seguir leyendo la base aunque el servicio esté detenido. Anotá si hubo respuesta HTTP y si se concedió acceso efectivo.
2. Usá `rescate` para probar la cuenta independiente de Keycloak. No modifica la cuenta de la persona ni autoriza la lectura del parte. Correlacioná su éxito con el estado del DC y los errores de acceso federado.
3. Ejecutá `recuperar`. Contrastá la nueva comprobación del nombre, la cadena TLS y el registro SRV con `estado`, `ingresar` y `acceso`. Revisá `auditoria`. Usá `restaurar` únicamente como prueba separada de recuperación desde el estado inicial.

**Criterio de cierre.** El informe diferencia el DC detenido, el proveedor local disponible y el efecto en el usuario. Debe mostrar tanto una denegación durante la interrupción como un acceso autorizado posterior. No hay conmutación a una réplica. Una respuesta de introspección inactiva durante la caída no demuestra que se haya eliminado físicamente la sesión.

## Evidencia técnica

La ejecución automática `registro-b313ff3d8ba7a866.json` terminó con salida 0 en 121,8 s. El servidor identificó Samba 4.19.5-Ubuntu. Respondió el registro SRV de LDAP y se negoció TLS 1.3. El cliente independiente rechazó una raíz no confiable y el nombre incorrecto. Keycloak 26.8.2 verificó la identidad de Personas, el grupo y el mapeo de estado de cuenta de AD. La cuenta de lectura quedó fuera de la búsqueda de identidades del realm.

| Observación     | Resultado de la copia                                                                                                                                                                           |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Retiro de grupo | Samba y Keycloak reflejaron el retiro. La introspección seguía indicando token activo. Ambos reflejaron la reasignación.                                                                        |
| Baja temporal   | El formulario respondió 200 sin autorizar y la introspección del token previo devolvió inactivo. La revocación comprobó cero sesiones y token inactivo.                                         |
| Interrupción    | Se comprobó el cierre del puerto LDAPS en la red privada. El nuevo ingreso respondió 400 sin autorización y la sesión previa dio inactiva por introspección. Funcionó el rescate independiente. |
| Recuperación    | Se volvió a validar DNS y LDAPS al reanudar. Tras deshabilitar otra vez, restaurar el respaldo inicial recuperó la cuenta habilitada, el grupo y la autenticación. Se cerró la sesión final.    |
| Auditoría       | Se observaron cuatro inicios, dos fallos y seis eventos administrativos de Keycloak. El registro de Samba contenía 50 líneas de autenticación. Los accesos técnicos también generan eventos.    |

El contador de marcadores `DSDB Change` del registro del servicio fue cero. Las modificaciones se hicieron localmente con `samba-tool`. La consola registra por separado las operaciones administrativas completadas y las lecturas de comprobación. Estos registros del ejercicio no son un sistema de auditoría inmutable ni una prueba de entrega a Wazuh.

### Repetición por el menú

Se ejercitó `administrar` con las tres fichas y una secuencia de entradas por consola sobre otra raíz privada. El registro `registro-2bbb979581b5e13a.json` contiene **38 operaciones** en 112,06 s. Los tiempos siguientes son segundos transcurridos desde el inicio de esa ejecución, no plazos garantizados.

| Caso   | Primera comprobación del parte             | Tras el incidente                                                                                                  | Tras recuperar                                                                                                  |
| ------ | ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------- |
| IAM-01 | Lectura autorizada a los 91,61 s.          | A los 94,08 s el token seguía activo, el grupo faltaba y la aplicación negó la lectura.                            | Al reponer el grupo habilitó la lectura a los 95,72 s.                                                          |
| IAM-02 | El grupo y la sesión se habían recuperado. | A los 98,33 s el grupo estaba presente, el token estaba inactivo y se denegó la lectura.                           | Tras revocar, habilitar e ingresar de nuevo se autorizó a los 100,53 s.                                         |
| IAM-03 | Se partió del ingreso anterior.            | A los 101,75 s no se pudo consultar el grupo, el token estaba inactivo y se denegó la lectura. Funcionó `rescate`. | Se autorizó a los 104,33 s tras reiniciar y a los 108,73 s tras el ejercicio adicional de restauración en frío. |

Se observaron cuatro ingresos, dos fallos, seis eventos administrativos del realm, 79 líneas de autenticación de Samba y nueve operaciones locales de alta o modificación. Se confirmó el cierre del entorno y la ausencia de raíces temporales de directorio. Las comprobaciones de `procedencia` y de los [seis contratos locales](../../tests/test_directorio8.py) también concluyeron correctamente.

| Registro privado                 | SHA-256                                                            |
| -------------------------------- | ------------------------------------------------------------------ |
| `registro-b313ff3d8ba7a866.json` | `3c0fdddafe2c0698e9f8a4d493551c82c4ab15224d4640d4a629330f78a9f7af` |
| `registro-2bbb979581b5e13a.json` | `85244952d8e116f5a6c531e824901cda0a1c8065dd73dc0bd4f2fd1cdcb2a7a1` |

## Qué significa cada identidad

| Origen                     | Responsabilidad y límites                                                                                                                                                                                                                                                                                                                                                                                           |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Samba AD                   | Dominio `id.socl.test` con `dc1`, OU Personas, Grupos y Servicios. `ensayo-persona` pertenece inicialmente a `Aula-Consulta`. El lector de federación reside fuera de Personas y carece de privilegios de administrador. Se usa una política de complejidad, mínimo de 14 caracteres en la política y 52 en las claves generadas, historial de 12, vencimiento a 90 días y bloqueo de 15 minutos tras cinco fallos. |
| Keycloak de la práctica    | El realm `directorio` consulta Personas por LDAPS. El proveedor AD es de lectura, identifica por `objectGUID` y busca por `sAMAccountName`. El mapeo de grupos usa `member` y DN. La cuenta de rescate del realm de administración se genera para esta sesión, independiente del dominio.                                                                                                                           |
| Aplicación de comprobación | Usa autorización por código, estado de un uso y PKCE S256. Comprueba la sesión por introspección y la pertenencia por separado. El cliente de práctica no recibe funciones operativas, no permite contraseña directa y no se registra en el proveedor de misión.                                                                                                                                                    |
| Puesto operativo           | Las [asignaciones de Meridiano](identidad.md) y los [permisos de Yamcs](yamcs.md) siguen siendo independientes. Ninguna identidad creada por este módulo tiene acceso a esas herramientas.                                                                                                                                                                                                                          |

## Procedencia y aislamiento

El [preparador](../../integraciones/directorio/__init__.py) fija los SHA-256 de la imagen y de Keycloak mediante los manifiestos ya verificados del [entorno Linux](../../integraciones/laboratorio/linux.py) y del [proveedor local](../../integraciones/identidad/__init__.py). Se usan los archivos de distribución originales. No se copia una base con cuentas del usuario. El [verificador de paquetes](../../integraciones/directorio/indice.py) obtiene el estado de paquetes y el llavero de la imagen de Ubuntu, usa APT en memoria y comprueba la firma `InRelease` con `gpgv`. Después verifica longitud y SHA-256 de los índices `Packages` de `main` y `universe` y contrasta los registros seleccionados. El procedimiento sigue la [cadena de integridad del archivo Ubuntu](https://documentation.ubuntu.com/security/software-integrity/archive-verification/).

El [lote fijado](../../integraciones/directorio/paquetes.json) incluye 54 paquetes con un total de 68 899 444 bytes. Se verificó la firma de Ubuntu con huella `F6ECB3762474EDA9D21B7022871920D1991BC93C`. El lote refleja los índices consultados en diciembre de 2026. Por reproducibilidad no se actualiza de modo automático. Una revisión nueva debe volver a autenticar el archivo y los índices, comprobar vigencia y disponibilidad de los paquetes y repetir el ensayo completo antes de sustituir la huella.

La [raíz Linux](../../integraciones/directorio/aislar.py) se crea con espacio de nombres propio de red, montajes, PID, IPC y nombre de equipo. Sólo existe la interfaz `lo`, con una dirección adicional de documentación `192.0.2.12/32` y sin ruta predeterminada. Los paquetes se vuelven a verificar antes de extraerse en esa raíz, sin ejecutar sus scripts de instalación. El sistema no monta unidades de Windows ni la raíz normal del aula. Keycloak se ejecuta sin privilegios con su propio almacenamiento H2 y escucha dentro de ese espacio. El DC necesita privilegios en la raíz Linux de la práctica. Los espacios de nombres comparten el núcleo WSL. El participante dispone de operaciones predeterminadas y no recibe un intérprete privilegiado ni los secretos del administrador.

El canal de administración usa entrada y salida del proceso. Los resúmenes privados quedan en `.local/etapa8/directorio/registro-*.json`. Las contraseñas de personas, del lector, de la cuenta de rescate y del cliente se generan de nuevo para cada ejecución. Las claves TLS, la base del dominio y el respaldo en frío existen durante la sesión dentro del entorno privado. Al cerrarlo se retira la raíz temporal. La eliminación normal de archivos no acredita borrado físico seguro.

## Compatibilidad y límites del modelo

La [guía de Ubuntu para Samba AD DC](https://documentation.ubuntu.com/server/how-to/samba/provision-samba-ad-controller/) y la [referencia de samba-tool](https://www.samba.org/samba/docs/current/man-html/samba-tool.8.html) fundamentan el uso de un dominio propio, DNS interno y operaciones de administración. El [control de autenticación LDAP de Samba](https://www.samba.org/samba/docs/current/man-html/smb.conf.5.html) se mantiene activo. La CA privada emite un certificado para `dc1.id.socl.test` y Keycloak se conecta a ese nombre por LDAPS en el puerto 636. La [configuración de confianza de Keycloak](https://www.keycloak.org/server/keycloak-truststore) requiere comprobar el nombre en conexiones LDAP seguras. La prueba incluye dos comprobaciones negativas con un cliente TLS independiente.

El [proveedor LDAP de Keycloak](https://www.keycloak.org/docs/latest/server_admin/#_ldap) ofrece el perfil Active Directory. El esquema de identificadores, grupos y pertenencias usado en la práctica permite estudiar esa integración. La equivalencia con un bosque Microsoft específico requiere verificar certificados, esquema, aplicaciones, políticas de [firma LDAP y vinculación del canal](https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/ldap-signing), replicación, grupos anidados y versiones. No se conectó un dominio Microsoft ni se ensayaron GPO, relaciones de confianza o unión de un equipo.

Las [herramientas RSAT de Microsoft](https://learn.microsoft.com/en-us/windows-server/administration/install-remote-server-administration-tools) son opcionales en sistemas Windows compatibles. Instalarlas puede requerir privilegios y la comunicación con el DC exige conectividad que esta red no publica. La práctica funciona sin RSAT, sin unir Windows y sin introducir software comercial adicional. Una prueba futura de RSAT debería usar un cliente específico aislado y con licencia propia.
