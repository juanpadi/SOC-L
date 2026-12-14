# SOCL Hub · Primera práctica y manual de instalación

Abrí **scripts → SOCL.cmd** con doble clic. En el equipo ya preparado elegí **Essential**, **NOM · Primera observación** y **Guiada**. Pulsá **Iniciar práctica**. Cuando aparezca *Hub preparado*, pulsá **Abrir Hub**. El mapa muestra la posición del simulador. En **Academia** el primer tema explica qué es una sesión. Volvé a **Práctica** y seguí la guía del primer pase.

![Hub Essential en el primer pase simulado](academia/capturas/hub.png)

[Operación](operacion.md) · [Puestos terrestres](ingenieria.md) · [Seguridad](seguridad.md) · [Curso y tutoriales](academia/README.md) · [Arquitectura y riesgos](arquitectura.md) · [Resultados y pendientes](pruebas.md) · [Fuentes técnicas](referencias.md)

## Elegir el entorno

| Perfil | Herramientas | Antes de iniciar |
| --- | --- | --- |
| Essential | Meridiano, Open MCT, nave y enlace, prácticas guiadas e individuales | Python 3.12 x64 con Tk, pip y acceso a Node y npm. No inicia Java ni WSL. El acceso local de este usuario de Windows sólo sirve para prácticas. |
| Operations | Además Yamcs, OIDC, receptor Linux y panel de Zabbix de la copia | Requiere infraestructura local ya preparada, proveedor central de SOCL, Java y la copia de continuidad compatible. La terminal es opcional. |
| Cyber Range | Además gestor y agente Wazuh, supervisión de integridad y roles de análisis | Activá Terminal para ingeniería e identidad. Los casos 02, 03 y 06 la requieren. El panel de Wazuh es opcional y exige recursos adicionales. Su estado figura por separado. |

Al seleccionar **Terminal Linux y MFA** se abre una ventana local para preparar el acceso individual. No compartas esa pantalla ni sus datos. En el Hub, **Puestos → Linux** sirve durante la espera de identificación, también al pedir `reanudar` en la terminal. **Directorio** en el lanzador abre un módulo separado de la misión. Cerrá la práctica antes de iniciarlo. Previamente tiene que estar instalado y validado su conjunto de paquetes. No es el proveedor del centro permanente.

El [módulo de directorio](identidad-directorio.md) tiene su propio menú de investigación y tres fichas IAM. [Vigencia, contraste y relevo](continuidad.md) se practican con Essential o un perfil superior. Los casos de la copia Linux quedan reservados al perfil Cyber Range.

El acceso local de Essential usa el último enlace generado, válido durante 45 s y de un solo uso. La sesión local dura hasta una hora. Si vence, pedí otra apertura en el lanzador. En perfiles profesionales usá **Ingresar con Keycloak** con tu propia identidad y factor. No uses la cuenta de emergencia para prácticas. La asignación de funciones es independiente de la instalación.

## Instalar desde una entrega limpia

1. Obtené una copia de confianza. Compará el SHA-256 con el comunicado por el responsable y verificá el inventario. Rechazá una entrega si cambia la huella. Un listado dentro de la misma carpeta no prueba quién la emitió.
2. Extraé la carpeta de fuentes en un directorio nuevo en G, sin enlaces ni uniones. Usá una ruta corta. Para la candidata actual usá [Preparar.cmd y las versiones corregidas](../publicacion/instalacion.md). No hay mínimos medidos de CPU o memoria.
3. Ejecutá `scripts\SOCL.cmd` y elegí **Instalar**. Usa `Instalar.cmd`, entorno virtual, ruedas con SHA-256 y `npm ci` sin scripts de instalación. Requiere los paquetes de las fuentes públicas o cachés aprobadas. La etapa de adquisición de software es independiente de las operaciones sin red. No aceptes descargas desde el laboratorio durante una práctica. El lanzador no instala Python, WSL, Docker, Java, servicios ni controladores en Windows.
4. Volvé a abrir el lanzador y usá **Diagnosticar**. Una dependencia presente en disco todavía debe pasar el inicio real. Si se interrumpe una instalación nueva, conservá el registro que señala el lanzador y repetí el instalador en una extracción limpia. Los registros quedan en `.local/tmp`. Tratá los registros como privados.
5. Para Operations y Cyber usá la [preparación del centro](../etapa7/README.md), la [infraestructura del laboratorio](../etapa4/README.md) y [continuidad](../etapa7/respaldo.md). Se necesita una copia fría verificada, identificada por defecto como `cierre-01`, creada en el propio laboratorio. El ZIP no incluye copias. **Configurar SSO** registra los clientes nuevos `socl-campus` y `yamcs-campus` en el proveedor local en marcha. No modifica un cliente incompatible ni crea operadores. Los secretos quedan bajo DPAPI. Realizá altas con el [procedimiento de identidad](identidad.md), sin duplicar contraseñas.

Para abrir desde una ubicación accesible de G, se puede crear un acceso directo de Windows cuyo destino sea el archivo `scripts\SOCL.cmd` de esta instalación. No se creó un acceso en el escritorio del perfil personal de Windows.

## Detener, respaldar y recuperar

- **Salir** en el Hub cierra la sesión del puesto. **Detener** en el lanzador pide cerrar la práctica. Si abriste una terminal, escribí `salir` en ella y dejá que el supervisor retire la copia. No mates procesos de Windows. Cerrar sólo la ventana gráfica deja al supervisor local disponible para reconectar desde el mismo lanzador.
- **Reanudar** abre el último libro Essential. **Iniciar práctica** siempre crea otro libro. Conservá el identificador de 16 caracteres de cada sesión. No se reconstruyen servicios efímeros con identidades de una práctica anterior. Sus libros pueden preservarse para custodia y revisión.
- Con la práctica cerrada pulsá **Respaldar libro**. Guardá su identificador. Se conserva un corte inmutable por identificador, cifrado para el usuario de Windows. **Recuperar copia** crea una carpeta nueva, compara revisión, cadena y recepciones y actualiza el puntero al último libro. El original sigue existiendo. Sólo Essential es reanudable. Para la infraestructura completa rige el [manual de continuidad del centro](../etapa7/respaldo.md).
- Sin respuesta del portal usá el lanzador o la CLI local. Si un puerto está ocupado, verificá la instancia y la fase. Nunca finalices un proceso desconocido ni borres un bloqueo manualmente. La preparación pesada, el cierre y la cancelación esperan a que termine la operación local en curso. Si se pierde la sonda, no supongas que el servicio se detuvo.
- **Actualizar** prepara otra carpeta hermana con un ZIP validado por huella y estructura. No ejecuta su contenido ni copia datos o claves. Instalá la nueva edición allí, ensayá Essential y prepará por separado las dependencias profesionales. Para volver, cerrá la nueva edición y abrí la anterior. No apuntes dos versiones al mismo libro o almacén. Para retirar una edición detené primero sus procesos, verificá copias, conservá credenciales externas bajo custodia y retirale sólo su carpeta confirmada. La eliminación de WSL, clientes de identidad, datos compartidos o herramientas de Windows requiere una decisión separada.

## Administración por consola

En una ventana de comandos situada en la raíz de la instalación, ejecutá `call scripts\entorno.cmd local` para preparar variables del proceso en G. Usá `.venv\Scripts\python.exe -B -m socl.campus` seguido de una acción.

| Acción | Alcance |
| --- | --- |
| `estado`, `abrir`, `detener` | Consultar fase, abrir el portal y pedir la retirada del ámbito activo. |
| `iniciar --perfil Essential --escenario NOM --modalidad Guiada` | Libro local nuevo. |
| `iniciar --perfil "Cyber Range" --escenario Sorteo --modalidad "Con instructor" --terminal` | Ejercicio con identidad y terminal. `--panel` solicita también Dashboard. `--demora` admite 0 a 3600 segundos de misión en pasos de cinco y `--variante` admite 0, 1 o 2. |
| `configurar` | Alta de clientes ante la instancia local. |
| `respaldar`, `recuperar --libro ID`, `reanudar` | Operaciones locales de custodia con otra instancia detenida. |

Para comprobar el código usá `Probar.cmd`. Las pruebas integradas requieren prerrequisitos y ventanas propias. Consultá [el registro de pruebas](pruebas.md) antes de iniciarlas. No des por terminada una instalación porque cargó su portada.
