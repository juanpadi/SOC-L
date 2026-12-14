# Asistente de instalación del aula

**Estado experimental.** La [aceptación en Windows independiente](aceptacion.md) sigue pendiente. El primer ensayo en una VM requirió asistencia manual en la preparación de Wazuh. La configuración de clase afecta al sistema local y requiere un responsable autorizado. No hace falta una terminal para seguir esta guía.

## Antes de comenzar

- Usá un Windows x64 nuevo en un equipo dedicado o VM descartable. En una VM activá la [virtualización anidada](https://learn.microsoft.com/es-es/windows-server/virtualization/hyper-v/enable-nested-virtualization) en el anfitrión antes de iniciarla. La posibilidad de virtualizar en el equipo físico no demuestra que pueda hacerlo el invitado.
- Prepará un navegador y un autenticador personal. La instalación descarga herramientas y paquetes de sus orígenes oficiales. Reservá al menos 8 GiB de RAM **disponibles** al comenzar. Se recomiendan 16 GiB asignados o más, seis procesadores lógicos y 40 GiB de espacio libre inicial. La copia requiere 12 GiB libres después del despliegue. Son referencias de planificación pendientes de medir en una instalación independiente.
- Usá una carpeta local corta, vacía y escribible en disco fijo. Verificá la [suma del archivo](instalacion.md) y extraé todo. No importes perfiles, identidades, cachés, distribuciones ni configuraciones anteriores. No habilites accesos públicos, directorios corporativos ni carpetas compartidas con equipos de uso cotidiano.

## Preparar el aula

1. Abrí **Asistente.cmd**. Si hace falta se descarga el Python portátil antes de abrir la ventana. Se comprueban arquitectura, escritura, recursos, software y estado de la instalación. También podés elegir la opción 3 de **Preparar.cmd**.
2. Seleccioná **Cyber Range** y pulsá **Continuar**. Operations utiliza la misma base profesional. Ambos instalan primero Essential, que incluye NASA Open MCT. Dejá desmarcado **Samba AD** para el primer recorrido. Es opcional y prepara paquetes de prácticas de directorio. El dominio de ejercicio se crea por separado desde la interfaz de la práctica.
3. En **Centro de operaciones**, elegí **Instalar o continuar**. Autorizá la preparación, las descargas y la interrupción acotada para la copia del aula. Si falta WSL, se solicita consentimiento y luego el permiso del administrador de Windows para instalarlo sin una distribución predeterminada. Si aparece la indicación de reinicio, guardá tu trabajo, reiniciá y abrí el mismo asistente con el mismo usuario. La documentación de [Microsoft](https://learn.microsoft.com/es-es/windows/wsl/basic-commands) describe la instalación de WSL y sus opciones. SOC-L no reinicia Windows ni cambia la configuración de firmware.
4. Esperá los pasos de Java, Yamcs, Ubuntu WSL 2 exclusivo `SOCL-Lab`, Zabbix, Wazuh, Keycloak e integraciones. El agente de los ejercicios se descarga en este paso y se verifica mediante SHA-512. Los lectores de ingeniería toman las bibliotecas del aula con sus huellas fijadas. No hace falta una instalación de etapas anteriores. No elijas otra distribución. El centro configura certificados privados, servicios y agentes, telemetría, índices y clientes de identidad mediante los instaladores de cada componente. No instala una autoridad de confianza en Windows. Antes de usar un panel con certificado local verificá el origen según la [guía de Wazuh](../etapa4/wazuh.md). Ante una identidad inesperada detené el acceso.
5. Definí una clave de emergencia exclusiva de 12 a 256 caracteres para la cuenta local **operador**. Guardala en tu gestor. El asistente inicializa una misión sintética, verifica la recepción y prepara la copia cifrada `cierre-01`. Para comprobarla se detienen y reanudan servicios en esta aula. Al terminar queda activo el proveedor de identidad para las altas.
6. Configurá una identidad con alias de práctica, puesto y clave **distinta** de 14 a 256 caracteres. Para la comprobación individual de CYB-07 elegí **Control y Análisis**. Si se trata de un aula con administración de seguridad, asigná ese puesto a una persona independiente durante el alta inicial. Dirección e Instrucción también deben conservar cuentas propias. No compartas una cuenta administrativa.
7. Pulsá **Registrar y activar MFA → Abrir Keycloak**. En el navegador iniciá sesión con el alias nuevo, registrá tu autenticador y confirmá el código allí. No guardes ni compartas capturas de la clave o el QR. Volvé al asistente y pulsá **Verificar MFA**. El alta comprueba el factor, cierra la sesión de registro y vincula el puesto al identificador de la cuenta. Terminá las altas iniciales cuando las personas necesarias hayan completado su registro. El instalador no sirve para reabrir una asignación cerrada o cambiar permisos.
8. Abrí **SOC-L** desde el botón o **SOC-L.cmd** y completá la [prueba con las consolas](aceptacion.md). El acceso a los paneles se realiza desde **Mis accesos**. Conservá sólo la evidencia de práctica permitida.

## Si algo se interrumpe

Conservá la carpeta. Cerrá la ventana cuando esté en pausa y volvé a abrir **Asistente.cmd** con el mismo perfil y usuario. Se revisan las herramientas y el entorno antes de continuar. Los hitos del centro están protegidos mediante DPAPI y se comprueban la ubicación y la identidad del volumen. El último paso incompleto puede repetirse. Algunos productos no admiten reanudación de una transacción interna.

| Mensaje o síntoma | Cómo continuar |
| --- | --- |
| Memoria o disco insuficientes | Liberá recursos del equipo de práctica y comprobá de nuevo. No borres el directorio de instalación. |
| Puerto ocupado | Revisá si otra sesión tuya sigue activa. Cerrá esa sesión desde el producto correspondiente. No detengas servicios ajenos. |
| WSL sigue sin arrancar | Comprobá que Windows terminó el reinicio y que la VM tiene virtualización anidada. Si hay una directiva institucional, no la eludas. |
| Descarga interrumpida | Restablecé la conexión y reintentá. Ante un error de huella no uses el archivo. |
| Wazuh, paso 5 de 10 | El agente usa `curl.exe` de Windows, HTTPS y SHA-512. Revisá la fecha del equipo, la conectividad con `packages.wazuh.com` y los permisos del mismo usuario. No desactives TLS. La primera plantilla admite seis reintentos ante HTTP 503, separados por diez segundos. Esperá el resultado del asistente antes de reintentar. |
| Alta MFA incompleta | Reanudá con la misma cuenta y verificá el factor en Keycloak. No crees una segunda identidad para el mismo puesto. |
| Volumen ajeno, importación incompleta, respaldo inválido o hito alterado | Se bloquea el avance. No reasignes distribuciones ni reemplaces claves. Conservá los datos y volvé al punto de restauración vacío sólo si sos su custodio y está autorizado. |

La [continuidad](../etapa5/continuidad.md) y la [gestión de identidades](../etapa9/identidad.md) tienen procedimientos adicionales para responsables. La comprobación de escritorio puede repetirse con **Comprobar.cmd**. Para auditar el plan sin preparar el centro, la comprobación automatizada usa `scripts\Aprovisionar.cmd --plan`.
