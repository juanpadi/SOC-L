# SOC-L · Arquitectura del laboratorio local

El laboratorio es educativo y experimental. Una sola instancia de Control decide qué puede cambiar en la misión. La escuela clásica, el turno integrado de la etapa 7 y los libros del Campus son entornos distintos. Para una práctica nueva se usa SOC-L.cmd.

```text
SOC-L.cmd ── portada privada en loopback ── Academia y biblioteca locales
                   │                        progreso personal protegido
                   ├── mantenimiento local ── alta y recuperación autorizadas
                   └── supervisor de práctica ── Hub ── expediente y puestos
                              │                  │
           ÑANDÚ-1 → enlace → Control → archivo ─┴─ Meridiano y Open MCT
                              │     ↕
                              │   Yamcs · paquetes, acuses y solicitudes
                              └── estación de laboratorio
                                  ├── receptor y archivo de presentación
                                  ├── Wazuh y Zabbix · herramientas originales
                                  └── terminal de herramientas Linux autorizadas

Identidad del Campus · Keycloak personal + MFA
Identidad de ejercicio · cuenta efímera sólo donde se requiere
Módulo empresarial opcional · Samba AD ↔ LDAPS ↔ proveedor de la copia
```

## Inicio y vida de una práctica

La [reserva opcional](preparacion.md) distingue instalación, arranque de infraestructura y creación del ejercicio. El supervisor puede preparar el archivo de ingeniería y una raíz desechable en paralelo. El Hub no admite ingresos en esa fase. El identificador del archivo se asocia únicamente a un libro nuevo. La conciliación con la primera trama sigue siendo obligatoria. Cada escenario dispone de procesos privados y una identidad de práctica independiente de la identidad personal. Nave y enlace se inicializan en paralelo. Esperan con claves IPC distintas, sin haber procesado tramas. Se comprueba que los dos estén vivos y su contador siga en cero al validar una reserva. Cancelar o vencer la reserva también retira estos procesos.

La [compilación del adaptador](preparacion.md#verificación-del-código-de-ingeniería) sólo se reutiliza tras comprobar fuentes, bibliotecas y salidas de una compilación local de referencia. Ninguna lectura de credenciales, selección de roles, generación de claves o conciliación de muestras se sustituye por datos en caché.

## Registro de decisiones

| Decisión | Fundamento y efecto | Código y comprobación |
| --- | --- | --- |
| Separar la entrada de la misión | El servidor de bienvenida usa biblioteca estándar en una dirección local y puerto efímero. La autorización de apertura vence a los 60 s y se consume una vez. La sesión en la pestaña dura hasta ocho horas y el servidor se retira después de tres minutos sin comunicaciones. El estado de estudio y las preferencias se protegen con DPAPI del usuario. | [Inicio](../../socl/campus/inicio.py) · [Prueba desde portada](../../scripts/entrada9.cjs) |
| Distinguir perfiles | Essential usa el puesto local y su propio libro. Operations y Cyber Range comprueban los clientes del proveedor y la copia antes de habilitar la operación. El panel de Wazuh puede iniciarse en paralelo con Yamcs o bajo demanda. La preparación y la disponibilidad se indican por servicio. | [Supervisor](../../socl/campus/__main__.py) · [Tierra](tierra.md) |
| Reutilizar identidades y binarios verificados | Cada escenario recibe estado separado. Se mantiene el proveedor personal y se retiran los datos de los servicios de ejercicio. El coste de reconstruir Linux, índices y archivos privados sigue siendo significativo. Copiar las sesiones o reanudar una máquina alterada invalidaría las comprobaciones de aislamiento. | [Identidades](identidad.md) · [Ciclo de sesión](../../socl/campus/sesion.py) |
| Restringir por puesto | La consulta de seguridad no otorga control de misión ni administración. Los lectores autorizados conservan las vistas nativas de investigación. La vigencia se comprueba de nuevo al usar el puente. El alta de personas requiere una aprobación temporal ligada al pedido y a una sesión autorizada. La autenticación ocurre al abrir el puesto federado. | [Permisos](../../socl/campus/permisos.py) · [Alta](../../socl/campus/alta.py) |
| Conservar datos y separar presentación | El archivo de recepción no se modifica en CYB-01. La presentación terrestre interpreta la configuración de la copia. El expediente enlaza observación, responsable, solicitud, acuse y resolución. La recuperación del receptor y la de la nave se verifican por separado. | [Investigación y límites](forense.md) · [Continuidad](continuidad.md) |
| Separar los relojes | La fracción del reloj sólo se comunica al visor y se limita al paso en curso. La pausa puede volver al último paso integrado. El estado, la emisión y la verificación usan el tiempo confirmado. La antigüedad civil es distinta de la de misión. | [Reloj](../../socl/avanzado/__main__.py) · [Open MCT](../../integraciones/ingenieria/mct.js) |
| Distribuir desde un único commit | Se admiten fuentes e ilustraciones revisadas, sin perfiles de navegación, dependencias ni registros de ejecución. Se validan inventario, patrones sensibles, CRC y SHA-256. El hash se comprueba por vía separada antes de preparar una actualización. | [Generador](../../scripts/distribuir.py) · [Instalación en paralelo](../../scripts/validar_distribucion8.py) |

## Infraestructura y límites

La base ensayada usa Windows, disco local fijo, Python 3.12 x64 con Tk y un navegador. Para operar Essential hacen falta las dependencias de Python y Node.js fijadas por el repositorio. Playwright y Chromium son instrumentos de validación. La voz SAPI y FFmpeg sólo se usan para producir los capítulos de formación. Se mantienen [el inventario de dependencias y sus licencias](../etapa8/sbom.md) y las licencias de IBM Plex. La huella de componentes de la prueba se recalcula con scripts.inventario8. No hay una autorización de publicación implícita ni una licencia nueva.

Los perfiles integrados requieren Java privado, Keycloak, clientes registrados, Yamcs y una copia preparada del laboratorio en WSL 2. Se conservan los [requisitos de infraestructura](../etapa8/README.md). El disco, la memoria y el estado de los servicios deben revisarse antes de cada guardia. Con dos proveedores de ensayo simultáneos y un navegador se observaron menos de 700 MiB libres en el anfitrión. Secuenciar los recorridos pesados evita superponer ese consumo. Las copias y la configuración vinculada a Windows requieren preparación específica en cada instalación.

El mismo usuario de Windows sigue siendo una frontera de confianza. Una sesión local de estudio no confiere un puesto federado. Los espacios de procesos y red aíslan el ejercicio, pero comparten el núcleo de WSL. Por ese motivo se ofrece una consola de programas nativos con operaciones acotadas. Para dar root libre o administrar el sistema de inicio haría falta una máquina virtual con núcleo independiente, sin dispositivos ni carpetas compartidas, red privada sin ruta de salida y restauración descartable. Eso requiere otra infraestructura autorizada. No se instaló un hipervisor ni se unió Windows al dominio.

Los mensajes relativos de tiempo en Yamcs siguen el reloj de ese producto. Contrastar el UTC absoluto de generación y la secuencia con el archivo. Los esquemas de inventario de Wazuh no tienen un recolector activo. No inferir que hay cero hallazgos a partir de esa ausencia. No se declara conformidad normativa o de protocolos.

## Recuperación y evolución

Cerrar la práctica desde el supervisor. Para Essential, respaldar en Mantenimiento local y recuperar en un libro separado. Verificar el recuento y el producto antes de reanudar. Tras una pérdida del Hub, esperar que caduque la señal de vida y utilizar Reanudar. Las credenciales de apertura deben renovarse. Una estación federada se reconstruye con una copia limpia. Conservar el registro anterior para la revisión. Para restaurar servicios completos consultar el [manual de continuidad](../etapa5/README.md).

El próximo paso de rendimiento es ensayar bases preparadas e inmutables con identidad, archivo, índice y secretos nuevos por práctica. Se debe demostrar ausencia de datos cruzados y comparar tiempos en el mismo equipo antes de aceptar ese cambio. Quedan abiertas la evaluación humana de guardias, la instalación en un segundo equipo y la decisión sobre el aislamiento de una consola administrativa completa.
