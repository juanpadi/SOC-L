# Arquitectura, decisiones y modelo de amenazas

## Fronteras del ejercicio

| Plano | Autoridad y flujo | Fidelidad y límites |
| --- | --- | --- |
| Espacial | ÑANDÚ-1 y proceso de enlace a pasos de misión, lectura privada del instructor | Simulación por software. [Modelo, potencia y verificación](modelo.md). No hay radio ni conexiones espaciales. |
| Telemetría | Nave → enlace → recepción → libro → consumidores | En Essential no se necesita receptor Linux. En el centro se valida el eco y el paquete binario. La secuencia de generación, secuencia de archivo, UTC de generación, UTC de recepción, tiempo del host y calidad tienen significados distintos. |
| Telecomando | Meridiano y solicitudes nativas de Yamcs → Control → enlace → simulador | Una autoridad por libro. La petición no equivale a aceptación, ejecución o verificación. Se exigen funciones vigentes y separación de firma. Una pérdida de servicio no borra actividad ya programada a bordo. |
| Ingeniería | Open MCT consulta el mismo origen y Yamcs recibe el archivo del turno por lote ordenado | Son consumidores distintos de la misma medición. Permiten detectar cambios de presentación o procesamiento. Los errores comunes de origen no se resuelven por mayoría de consolas. |
| Identidad | Essential usa al titular local de DPAPI con alcance de práctica. Operations y Cyber usan Keycloak, cliente específico, PKCE, MFA y asignaciones nominativas | El administrador del entorno de Linux tiene un ámbito descartable propio. El [directorio de ensayo](identidad-directorio.md) ensaya la federación en privado. No establece confianza con la misión. |
| Observación | Sonda de estación, Zabbix, agente y gestor de Wazuh de la copia | No tienen salida de mando. El estado del receptor, el estado de la sonda y el de un panel son señales independientes. Una ausencia prolongada de datos invalida la lectura. |
| Administración | Lanzador Tk → acciones fijas del supervisor local. Terminal → herramientas nativas acotadas del receptor | El navegador no lanza procesos de Windows. El directorio y las funciones de mantenimiento se operan con la práctica cerrada. La reserva de puerto y de instancia previene superposición accidental. |
| Escenarios | Especificación, versión de libro, plan de inyección, reloj, efectos de copia, hitos privados | Una práctica activa por instalación. Restablecer crea otro libro. La clave de un ejercicio no autoriza otro. La intervención sobre un servicio externo al libro no es una transacción SQLite. Si se pierde confirmación, se debe revisar y retirar la copia. |
| Formación | Academia, consignas, roles, expediente, referencia docente y revisión humana | El alumno obtiene los registros públicos. Se controla en servidor el acceso docente. La evaluación del turno se conserva aparte del ejercicio de autoestudio. |

El libro valida su cadena al abrir y antes de operar. Se guardan los números de secuencia y la calidad original, los huecos y el orden de llegada. Los consumidores no deben sustituir el valor original con el último observado en pantalla. El control de integridad protege frente a cambios detectables del archivo, dentro del supuesto de custodia local. No autentica un transmisor físico. El custodio que controla tanto la clave como la base forma parte de la confianza. El perfil experimental no implementa una pila espacial certificada.

## Acceso y recuperación

| Puesto | Origen local | Custodia |
| --- | --- | --- |
| Essential | 127.0.0.11, puerto 8768 | Enlace de un uso. Cookie local, origen y CSRF. No comparte sesión con el puesto federado. |
| Hub profesional y Open MCT | 127.0.0.15, puerto 8768 | Cliente socl-campus ante el proveedor de SOCL. |
| Yamcs de práctica | 127.0.0.16, puerto 18090 | Cliente yamcs-campus y permisos publicados para el sujeto vigente. |
| Terminal y proveedor de aula | 127.0.0.12, puertos 18087 y 18086 | Retorno de autenticación temporal y realm aula. |
| Vistas oficiales de la copia | 127.0.0.13, puerto 18083 y 127.0.0.14, puerto 18444 | Puentes de lectura con autorización de sesión renovada en cada petición. |
| Ensayo automático | 127.0.0.5, .9 y .10 más estación .12–.14 en ventana exclusiva | Emisor restaurado y cuentas efímeras. Las evidencias se guardan fuera del libro operativo. |

**ADR 01.** Se retienen los orígenes directos de los clientes OIDC, sus cookies y conexiones de ingeniería. Los nombres visibles en el Hub resuelven el acceso sin editar DNS, certificados ni el archivo de hosts de Windows. Un proxy genérico agregaría reescrituras del emisor, del retorno de autenticación y de WebSocket sin una ventaja comprobada en loopback. Sólo los servicios encerrados en la copia tienen puentes específicos. No exponer estos puertos por LAN ni túnel.

**ADR 02.** Se reutiliza el mismo motor avanzado, su planificador, enlace e historial. Los scripts previos siguen disponibles para continuidad. La escuela conserva su base, referencia histórica, escenarios y una interfaz específica. No se migran identidades, libros ni telemetría entre modelos. No se inicializa la misión permanente para enseñar.

**ADR 03.** Cada ejercicio tiene una especificación y un directorio privado nuevo. El operador del puesto puede administrar el ciclo desde el lanzador con una señal de cierre acotada al identificador protegido. La aplicación web no acepta comandos ni rutas de archivo. Se conserva la CLI de recuperación. Los secretos del usuario quedan cifrados con DPAPI y no se exportan. No hay actualización automática, ejecución remota ni servicios de Windows añadidos.

**ADR 04.** Un gesto de asistencia no debe anular una restricción. La asistencia explica la secuencia nominal. Las intervenciones de administración se descomponen en diagnóstico, decisión, cambio, arranque y verificación. En modos supervisados el docente puede pausar el mismo ciclo aun si ocurrió otro paso del reloj. Las demás acciones requieren revisión actual. No existe un límite artificial de aprobación.

## Roles

| Función del libro | Ver y registrar | Cambiar, aprobar o ejecutar |
| --- | --- | --- |
| Observación | Consulta de misión | Sin escritura ni alta de accesos técnicos |
| Control de nave | Misión, procedimientos y expediente | Solicitud y liberación de TC. Sin segunda firma propia |
| Ingeniería de nave | Tendencias y evidencia técnica | Procedimientos y coordinación. No habilita mando por sí sola |
| Estaciones | Cobertura y disponibilidad | Selección y estado de estaciones simuladas |
| Planificación | Proyección, contactos y órdenes | Reservar y cancelar. No libera automáticamente |
| Ingeniería terrestre | Sonda y diagnóstico | Administración en la copia con MFA independiente. Restitución de presentación con evidencia |
| Análisis de seguridad | Paneles autorizados, expediente y correlación | Inspección, restitución acotada y verificación. Sin administración general de Windows |
| Administración de seguridad | Evidencia de acceso y paneles | Para administrar identidades se necesita además una cuenta con permisos en el realm correspondiente |
| Dirección | Riesgos y restricciones | Aprobar, cancelar y cerrar pendientes. No emitir como Control con la misma asignación |
| Instrucción | Referencia y agenda protegida | Supervisar, pausar, inyectar eventos de catálogo, cerrar y revisar. Sin telecomando ni remediación por ese rol |

La asignación local y el grupo de Keycloak no se suman sin control. Los roles de la copia y los del directorio opcional no son sinónimos de estas funciones. [Límites de revocación e identidad](identidad.md).

## Riesgos residuales y evidencia

| Amenaza o fallo | Prevención y comprobación | Riesgo residual y tratamiento |
| --- | --- | --- |
| Reutilización de acceso o de orden | Ticket ligado a instancia y vencimiento, validación de origen, cookie y CSRF. Identificador nativo deduplicado. Pruebas de reuso y [catálogo](yamcs.md). | La cuenta de Windows puede emitir accesos Essential. Reservar el equipo del instructor y usar identidades separadas para evaluación. |
| Datos obsoletos o discrepancia | Calidad, antigüedad y control de envío. Archivo contrastado por paquete. Evidencia independiente del agente sobre un archivo de copia. | Si fallan conjuntamente sensor y referencia, la coincidencia de consolas no despeja la duda. Escalar y mantener restricciones. |
| Revocación incompleta | Consulta del proveedor, vigencia de sesión, actualización de permisos y comprobación por aplicación. | Sesiones nativas o SAML anteriores pueden sobrevivir a cambios. Cerrar explícitamente, revalidar y comprobar rechazo. |
| Caída de una consola, proveedor o sonda | Visores alternativos, reloj y libro en el servidor. Los permisos no verificables se deniegan. La ausencia de sondeo invalida estado. | El Hub y Open MCT comparten proceso. Una caída de identidad puede bloquear operadores. No habilitar mando de emergencia por web. Usar preservación y recuperación local. |
| Contaminación de ejercicios | Orígenes y raíces separados, cuenta sin capacidades, argumentos permitidos y almacenamiento de copia. | Comparten núcleo y recursos WSL. No es una frontera contra un administrador del anfitrión ni una prueba de aislamiento de hipervisor independiente. |
| Pérdida de G o del perfil Windows | Copias cifradas y verificación de cadena antes de reabrir. | Disco y DPAPI del usuario son puntos únicos de fallo. El corte de práctica no sustituye recuperación de sitio. Ver [continuidad](../etapa5/continuidad.md). |
| Saturación o preparación parcial | Lanzamiento modular, bucles acotados, sonda, espera antes de abrir y exclusión entre libros. | Arranque de JVM y restauración pueden tardar minutos. Una instalación de componentes interrumpida requiere revisión. No prometer tiempos máximos ni mínimos de infraestructura. |
| Dependencia o paquete de origen incierto | Hash de paquetes, manifiesto permitido, ZIP de Git y extracción aparte. | No hay firma de publicación del propietario. Comparar por canal confiable, revisar licencias y mantener publicación deshabilitada. |

[Política de seguridad y registro de un incidente](seguridad.md) · [Evidencias de pruebas](pruebas.md).
