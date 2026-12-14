# Instalar SOC-L en Windows

SOC-L es un laboratorio educativo experimental. **Empezá por Academia y Essential.** Permiten estudiar y practicar con la nave simulada sin configurar Linux ni cuentas corporativas. Una cuenta de laboratorio, WSL y las herramientas profesionales se incorporan sólo si necesitás esos recorridos.

## 1. Obtener y comprobar las fuentes

1. Desde la página oficial del proyecto en GitHub, cuando esté publicada, abrí **Releases**, elegí una versión y descargá el adjunto `SOC-L-fuentes-<revisión>.zip` y `SHA256SUMS`. Para la candidata usá los archivos entregados por la persona responsable. Verificá quién los distribuye. El ZIP automático de **Code** tiene otra estructura y otra huella.
2. Abrí PowerShell en la carpeta de descarga y ejecutá `Get-FileHash .\SOC-L-fuentes-*.zip -Algorithm SHA256`. Compará los 64 caracteres del archivo elegido con la referencia publicada por un canal de confianza. Si falta la referencia o difiere, no abras los programas. La huella local por sí sola no identifica al autor.
3. Usá **Extraer todo** en una carpeta nueva, corta y con permiso de escritura de tu disco local. Conservá toda la estructura. Evitá carpetas de red, enlaces, uniones y sincronización compartida. No ejecutes el lanzador desde el visor del ZIP. El laboratorio guarda su entorno y sus datos bajo la carpeta elegida. No requiere una letra de unidad específica ni Git para estudiar o practicar.

Una instalación por carpeta permite revisar las fuentes, instalar sin modificar el registro del sistema y conservar la edición anterior. La ventana de mantenimiento ofrece acceso gráfico a Instalar, Diagnosticar y Actualizar. No se ofrece un ejecutable universal ni se redistribuyen las máquinas o los instaladores externos. Mover una carpeta instalada puede invalidar rutas, el entorno de Python y las claves protegidas por Windows.

## 2. Preparar las herramientas y comprobar el equipo

En Windows x64, hacé doble clic en **Preparar.cmd**. Elegí **1** para Academia o **2** para Essential. Desde PowerShell, las órdenes equivalentes son `.\Preparar.cmd academia` y `.\Preparar.cmd esencial`. Elegí una sola. Si más adelante pasás de Academia a Essential, usá la opción 2 antes de instalar.

La preparación requiere Windows PowerShell 5.1, `tar.exe` y acceso autorizado a las descargas. Comprueba las herramientas locales, descarga sólo las que faltan y verifica el SHA-256 de cada archivo antes de extraerlo. Las copias quedan en la carpeta de SOC-L, sin cambiar el `PATH` de Windows. Cuando no hay ninguna directiva definida, el proceso hijo usa `RemoteSigned` sólo para esa ejecución. Si una política del equipo impide la ejecución, consultá al responsable sin desactivar protecciones.

| Opción | Herramientas portátiles | Carpeta |
|---|---|---|
| 1 y 2 | CPython 3.12.16 x64 con pip 26.3.1 y Tcl/Tk 8.6.15 de Astral, `python-build-standalone` 20261211, variante `install_only` | `.local\herramientas\python` |
| Sólo 2 | Node.js 26.15.0 oficial para Windows x64 con npm 11.21.3 | `.local\herramientas\node` |

SOC-L busca primero las copias portátiles. Si no están y ya contás con herramientas compatibles en `PATH`, podés pasar directamente a **Comprobar.cmd**. Se admiten versiones estables de CPython x64 de la serie 3.12 desde 3.12.16 y de Node.js de la serie 26 desde 26.15.0, con el CLI `node_modules/npm/bin/npm-cli.js` en la misma distribución que `node.exe`. Para instalar Essential usá Python con Tcl/Tk y [pip con soporte de entornos externos](https://pip.pypa.io/en/stable/topics/python-option/) desde 22.3. Recomendamos las versiones portátiles de la tabla para reproducir la configuración.

Abrí **Comprobar.cmd**. El comprobador verifica escritura con un archivo vacío temporal que retira, consulta versiones, importa dependencias ya instaladas y busca archivos de los perfiles opcionales. No inicia servicios ni comprueba contraseñas.

| Quiero | Necesito | Señal esperada |
|---|---|---|
| Estudiar | Python y navegador moderno. Academia funciona sin Node.js ni npm | Academia lista. Essential puede aparecer pendiente. |
| Hacer la primera misión | Herramientas de la opción 2 o equivalentes compatibles y paquetes disponibles para instalar | Instalación de Essential preparada y, al finalizar, Essential instalado. |
| Usar Mantenimiento gráfico | Componente Tcl/Tk de Python | La ventana abre desde Administración. |
| Usar Operations | Essential, virtualización, WSL 2 preparado, Linux aislado y servicios locales de identidad, ingeniería y monitoreo | Tras el aprovisionamiento deben comprobarse el proveedor, el receptor, Zabbix y Yamcs. |
| Investigar con Cyber Range | La infraestructura de Operations y los componentes Wazuh. Algunas prácticas necesitan la terminal y el directorio opcional | El arranque debe confirmar el agente y los paneles solicitados. |

**Mediciones anteriores a la preparación portátil.** El equipo de referencia usaba Windows 11 Pro x64, compilación 26300, con 6 núcleos, 12 procesadores lógicos y 31,6 GiB utilizables. La CPU y la RAM describen ese equipo. Un piloto del instalador con cachés vacías ocupó 74,8 MiB de entorno Python, 97,7 MiB de paquetes web y 58 MiB entre ambas cachés. Reservá espacio adicional para las herramientas portátiles, las fuentes, los archivos temporales, los libros y las actualizaciones.

En el laboratorio de referencia, WSL 2.7.12 con Ubuntu 24.04.5 amd64 ya estaba habilitado. Se observaron unos 6,2 GiB residentes en la máquina WSL compartida durante una medición del centro. El arranque conjunto comprueba 8 GiB de RAM disponible cuando el soporte está detenido. El control del espacio libre exige 5 GiB para arrancar los servicios Linux y 12 GiB para el corte de continuidad, después de preparar los componentes. Son barreras de protección. El disco virtual, los paquetes, los historiales y las copias requieren capacidad adicional. Comprobar la presencia de `wsl.exe` o recibir una indicación de virtualización no confirma que WSL 2 pueda arrancar.

## 3. Instalar Essential y dar el primer paso

- Si Academia figura lista, abrí **SOC-L.cmd → Academia**. Las veinte lecciones y el progreso de este perfil de Windows pueden usarse sin Internet ni una práctica activa.
- Para practicar, cerrá los puestos abiertos y hacé doble clic en **Instalar.cmd**. También está en **Administración → Abrir mantenimiento local → Instalar**. La primera instalación normalmente usa Internet. No exige instalar bibliotecas globalmente.
- El asistente prepara `.venv`, verifica las ruedas Python por SHA-256, ejecuta `pip check`, instala el bloqueo npm con los scripts de terceros deshabilitados y comprueba las bibliotecas y recursos de Essential. No cierres la ventana durante la descarga. Una vez instalado, podés practicar en Essential sin Node.js. Conservá Node.js para las pruebas y tareas técnicas.
- Volvé a ejecutar **Comprobar.cmd**. Cerrá la portada si ya estaba abierta. Abrí **SOC-L.cmd → Entrenamiento → Essential → Primera observación → Guiada → Iniciar práctica**. Cuando aparezca **Abrir Hub**, entrá a Meridiano. Confirmá que ves el reloj simulado, la estación y la telemetría. Para terminar, guardá la entrega, elegí **Salir** y en la portada **Detener**. Cerrar una pestaña no detiene la práctica.

Para preparar Essential desde cero en PowerShell, ejecutá cada línea por separado en la carpeta de SOC-L y detenete ante un error.

```powershell
.\Preparar.cmd esencial
.\Comprobar.cmd academia
.\Comprobar.cmd instalar
.\Instalar.cmd interno
.\Comprobar.cmd esencial
.\SOC-L.cmd
```

Los modos de comprobación devuelven cero si se cumple el nivel solicitado. `.\Comprobar.cmd --json` ofrece los indicadores de diagnóstico en una máquina con Python disponible. Una marca de presencia nunca sustituye una sesión y una muestra reales.

## 4. Preparar los perfiles profesionales en un equipo autorizado

**Procedimiento de aceptación pendiente en un segundo Windows.** Este ensayo necesita un responsable del entorno. Se automatizan las descargas, la creación de la distribución exclusiva, los productos, los clientes y la copia. Las decisiones de virtualización, control de cuentas y custodia de claves permanecen en manos del responsable. El participante usa la portada una vez preparado el aula.

1. Elegí una VM de Windows o un equipo autorizado con virtualización disponible. Si se usa una VM, el hipervisor debe permitir virtualización anidada para WSL 2. Aplicá la [guía de Microsoft](https://learn.microsoft.com/es-es/windows/wsl/install) con autorización separada si falta WSL. Verificá `wsl.exe --version` y `wsl.exe --list --verbose`. Si ya existe `SOCL-Lab`, no continúes con una instalación nueva. Usá otro entorno. No reasignes ni elimines distribuciones ajenas.
2. Con Essential instalado y los puestos cerrados, ejecutá `.\scripts\Aprovisionar.cmd --plan` desde la carpeta principal. Para una instalación nueva usá `.\scripts\Aprovisionar.cmd` en una terminal privada y sin grabación. Leé el [procedimiento de aprovisionamiento](aprovisionamiento.md) antes de escribir `APLICAR`. Creá la clave local únicamente cuando Centro la pida. Revisá las muestras y autorizá con `CORTE` la interrupción para la copia `cierre-01` sólo con todas las misiones pausadas y sin otras sesiones. Continuá al paso siguiente únicamente cuando el asistente confirme la copia y el proveedor. Si se interrumpe, conservá la instalación y revisá el último paso.
3. En **Administración → Abrir mantenimiento local** elegí **Configurar SSO**. En la consola privada de custodia ejecutá `.\Centro.cmd usuarios identidad`. Usá `alta` con alias sintéticos distintos y el único grupo `socl-turno`. La clave temporal aparece en esa terminal. No grabes este proceso. Para el primer responsable usá `.\scripts\Turno.cmd asignar ALIAS security` sustituyendo ALIAS por su identificador. Asigná puestos separados a otras personas con la misma orden y los roles `controller`, `director` y `analyst` según corresponda. Cada persona cambia su clave de alta y registra su propio segundo factor. Nunca compartas una cuenta de administración ni un QR.
4. Volvé a la portada y seleccioná **Operations → Preparar infraestructura**. Cuando termine, elegí **Comenzar práctica**. Comprobá la sesión federada, **Mis accesos**, el archivo de Yamcs y datos recientes de Zabbix. Cerrá la práctica. En **Cyber Range** solicitá el panel Wazuh y, donde corresponda, la terminal. Verificá la disponibilidad, los permisos de lectura y la llegada de una alerta del ejercicio controlado. Al finalizar cerrá la sesión, detené la práctica y, si sos su custodio y nadie más lo utiliza, el proveedor mediante `.\Centro.cmd detener identidad`. El directorio empresarial es un módulo separado.

El código de acceso inicial, la contraseña, la configuración del segundo factor y los respaldos nunca forman parte de las capturas de aceptación.

## 5. Diagnosticar, actualizar y retirar

| Síntoma | Qué revisar |
|---|---|
| Preparar se detiene | Comprobá Windows PowerShell 5.1, `tar.exe`, la política del equipo y el acceso autorizado a GitHub y nodejs.org. Si falla una huella, detenete y consultá al responsable. |
| Comprobar no llega al resumen o la carpeta se rechaza | Python 3.12 x64 desde 3.12.16, volumen local fijo, extracción completa, permiso de escritura, ruta corta y ausencia de enlaces. |
| Se rechaza una `.venv` anterior | El instalador conserva el entorno incompatible. Extraé las fuentes en otra carpeta vacía y repetí la preparación e instalación. Conservá intacta la carpeta original. |
| Falla el paso 1 | Cerrá otra ejecución. Si la carpeta estaba incompleta, extraé de nuevo en otro destino vacío. |
| Fallan 2 o 3 | Revisá la versión de Python y pip, los certificados, el proxy aprobado y el acceso a PyPI. No elimines el control de huellas ni mezcles entornos. |
| Falla 4 | Confirmá que Node.js y npm estén en la misma carpeta. Revisá el espacio y el acceso al registro npm. No reemplaces el archivo de bloqueo por dependencias elegidas a mano. |
| Falla 5 | Repetí Comprobar y verificá entorno y recursos web. Conservá la carpeta problemática separada. |
| Falta el Hub o la sonda no responde | En Administración elegí Diagnosticar. Verificá la fase y qué práctica está abierta. No cierres procesos desconocidos ni borres bloqueos. |
| La sesión venció o el puesto no autoriza | Abrí el Hub otra vez desde la portada. Verificá el factor, la hora y Mis accesos. Consultá a Administración de seguridad si falta el rol. |

Para pedir ayuda, comunicá versión, paso, código de retorno y síntoma observado. Revisá el informe antes de compartirlo. No adjuntes registros sin revisar, tokens, datos personales, códigos de acceso, carpetas privadas ni archivos de misión.

**Actualizar.** Cerrá el turno y usá **Respaldar libro** y **Recuperar copia** para verificar una copia de Essential. Conservá el identificador. Para perfiles profesionales acordá un corte de continuidad. En Mantenimiento elegí **Actualizar**, seleccioná el ZIP de fuentes de la nueva versión en el mismo volumen e ingresá el SHA-256 de confianza. Se crea otra carpeta sin ejecutar el paquete ni trasladar claves. Repetí allí la preparación y la instalación de los pasos 2 y 3, y verificá una práctica nueva. Mantené la edición anterior para volver atrás. No compartas libros activos entre versiones. Si hay WSL registrado, planificá la migración de servicios por separado.

**Retirar.** Cerrá sesión, detené la práctica, cancelá reservas y verificá el cierre de procesos. Guardá y probá los respaldos requeridos con el perfil de custodia apropiado. El cifrado de Windows puede impedir su apertura en otro equipo. En una instalación exclusiva de Essential se puede retirar la carpeta confirmada cuando ya no necesites sus datos. Si contiene el disco virtual WSL, **conservá la carpeta completa** hasta que administración verifique la custodia y el retiro de la distribución. No retires Python, Node.js, perfiles, proveedores, WSL ni dependencias compartidas como parte de la limpieza del proyecto.

## 6. Protocolo independiente y desarrollo

Partí de una instantánea limpia de Windows autorizada, sin SOC-L, cachés, cuentas de aula ni servicios previos. Usá un usuario exclusivo sin perfiles del equipo de desarrollo y una unidad local permitida por el titular. Registrá compilación, virtualización, CPU lógica, memoria y disco iniciales, revisión y hash. Comprobá Academia antes de instalar, repetí los pasos 3 y 4 y registrá para cada uno duración, salida y evidencia sanitizada. Medí de nuevo memoria y disco. Reiniciá la sesión y repetí el acceso a cada perfil. Verificá la recuperación antes de evaluar el retiro. Si falta un requisito, consigná **bloqueado** con su motivo. No des por aprobadas las etapas posteriores.

En el equipo de desarrollo se repitió la instalación de dependencias en directorios temporales con espacios y caracteres acentuados, perfil de archivos nuevo y cachés vacías. Uno de los pilotos tardó 19,188 s en el instalador. Se utilizaron los archivos necesarios para ese control y los ejecutables del equipo. No se ensayó un segundo Windows ni se midió aquí el aprovisionamiento profesional de cero.

Para desarrollar, usá un checkout de confianza y los mismos pasos de Essential. `Probar.cmd` ejecuta la regresión. `Distribuir.cmd` requiere Git para producir el ZIP del commit y verificar sus archivos. Las pruebas con servicios reales requieren un entorno de aula preparado. El flujo propuesto en GitHub Actions verifica sintaxis, documentación pública, dependencias, secretos, pruebas ligeras y distribución. En el repositorio público consulta [OSV](https://google.github.io/osv.dev/post-v1-querybatch/) con nombres y versiones de paquetes bloqueados. Ese flujo no se ha ejecutado en GitHub y no inicia perfiles profesionales.
