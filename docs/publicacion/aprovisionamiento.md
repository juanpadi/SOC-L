# Preparar Operations y Cyber Range

Usá una instalación nueva de Essential en un Windows autorizado con WSL 2 ya habilitado. Cerrá las prácticas y reservá el equipo para un solo responsable. Completá las comprobaciones del [paso 4 de instalación](instalacion.md). Necesitás acceso a los repositorios oficiales y espacio para las descargas, el disco virtual y las copias.

## Revisar y aplicar

En PowerShell, desde la carpeta principal, ejecutá `.\scripts\Aprovisionar.cmd --plan`. Muestra el recorrido sin consultar WSL ni iniciar servicios. Con Python disponible también podés usar `python -I -B -S -X utf8 scripts/aprovisionar.py --plan`.

Para aplicar, ejecutá `.\scripts\Aprovisionar.cmd` en una consola privada sin grabación. Entrar termina la consulta. Escribí `APLICAR` sólo si autorizás la instalación. El asistente comprueba Essential, 8 GiB de memoria disponible y 12 GiB de disco libre. Son mínimos de control. Rechaza una distribución `SOCL-Lab` registrada o datos previos del centro y de continuidad.

| Etapa | Qué hace el asistente | Qué verificás vos |
|---|---|---|
| Instalación | Ejecuta los módulos de Continuidad y Centro para preparar Java, Yamcs, Linux exclusivo, Zabbix y Wazuh. Comprueba la disponibilidad de sus servicios. | Conservá detenidos Yamcs y la consola clásica durante el registro de clientes. |
| Identidad | Instala el proveedor, registra los clientes e inicia el centro. | Creá una clave exclusiva de emergencia cuando Centro la pida. Nunca la uses para los participantes. |
| Datos | Espera tu autorización antes del diagnóstico y el respaldo. | En otra consola privada usá `.\Centro.cmd estado`. Revisá el pulso, el acuse y la telemetría en Yamcs. Si aún falta telemetría, seguí la [guía del operador](../etapa4/README.md) para obtener muestras durante contacto. |
| Copia | Con `CORTE` ejecuta el diagnóstico, respalda y verifica `cierre-01`, repite el diagnóstico, detiene el centro y vuelve a iniciar sólo identidad. | Autorizá la interrupción únicamente en la ventana acordada, con las misiones en pausa y las demás sesiones cerradas. Luego volvé al paso 4 para configurar SSO, asignar puestos y registrar cada segundo factor. |

## Ante una interrupción

Si cancelás el corte o falla un paso pueden quedar servicios activos. Conservá los datos, el nombre del último paso y el código de salida. No repitas la instalación sobre esa carpeta. Para un centro ya creado y bajo tu custodia usá `.\Centro.cmd estado` y revisá el [procedimiento de continuidad](../etapa5/continuidad.md). Si el corte se interrumpió, verificá la reanudación y la integridad de la copia por separado. No borres bloqueos, distribuciones ni respaldos.

El plan y la secuencia con procesos simulados se pueden comprobar sin servicios. La aceptación completa en un segundo Windows sigue pendiente.
