# Declaración de aplicabilidad experimental

[Alcance y funciones](README.md) · [Riesgos y tratamiento](riesgos.md) · [Evidencias y referencias](evidencias.md) · [Incidentes](incidentes.md)

**Decisiones propuestas para la revisión 1, pendientes de aprobación.** Esta matriz cruza los 93 identificadores de referencia de ISO/IEC 27001:2022, Anexo A, con el ensayo de SOCL. Cada fila expresa una decisión propia. La última columna explica para qué hace falta el control, qué se conoce y qué revisar. Una exclusión indica su supuesto y la condición para reabrirla. La numeración se conserva para cotejarla con una copia autorizada de las normas.

Se proponen **85 controles aplicables**. Dos tienen una verificación acotada, 48 muestran una práctica parcial y 35 carecen de constancia suficiente. Se justifican ocho exclusiones. Estos recuentos ayudan a organizar la revisión y no miden un porcentaje de seguridad.

| Estado | Lectura en el alcance del ensayo                                                                                 |
| ------ | ---------------------------------------------------------------------------------------------------------------- |
| V      | Se verificó el comportamiento concreto indicado, en la versión de la evidencia. Repetir tras cambios.            |
| P      | Hay una práctica parcial o un mecanismo documentado. Queda una parte sin demostrar.                              |
| ND     | Necesario y sin constancia suficiente de ejecución. Una propuesta escrita no prueba operación.                   |
| NA     | Se propone excluir por la frontera actual. El riesgo asociado permite revisar la decisión si cambia el contexto. |

**Cómo usarla.** Buscar un riesgo en la tabla, abrir el artefacto identificado por `E` y comparar su alcance con la prueba de salida del plan. Por ejemplo, una baja de Wazuh exige leer A.5.18, contrastar E06 y ejecutar T03. El informe de una sesión SAML todavía abierta impide dar por cerrada esa acción. `E00` identifica una ausencia de constancia. Las funciones responsables corresponden al [inventario](README.md). Los estados describen la línea de base `68e6b9c1db25` y no constituyen un dictamen de conformidad.

## Organización · 37 decisiones

| Control | Aplica | Estado | Resp. | Riesgos     | Evidencia   | Decisión práctica y comprobación pendiente                                                                                                                   |
| ------- | ------ | ------ | ----- | ----------- | ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| A.5.1   | Sí     | ND     | DIR   | R16 R17     | E18         | Formalizar el uso exclusivo de simulación, tratamiento de datos y autoridad de mando. Aprobar versión y distribuirla con acuse.                              |
| A.5.2   | Sí     | P      | DIR   | R01 R16     | E17 E18     | El turno distingue observación y operación. Asignar por nombre las custodias administrativas y sus suplentes.                                                |
| A.5.3   | Sí     | P      | DIR   | R01 R05     | E02 E04 E19 | Los roles técnicos limitan acciones. Registrar si quien administra Windows también concede permisos o revisa su propio trabajo.                              |
| A.5.4   | Sí     | ND     | DIR   | R15 R16     | E18         | Exigir al comienzo de cada práctica un responsable de datos, uno de parada y constancia de que conocen sus límites.                                          |
| A.5.5   | Sí     | ND     | DIR   | R13 R16     | E00         | Una divulgación puede requerir intervención externa. Validar destinatarios y obligaciones antes de fijar la vía de notificación.                             |
| A.5.6   | Sí     | ND     | SOC   | R11 R16     | E00         | Definir quién sigue canales de seguridad de fabricantes y comunidades de segmento terreno, y quién recibe sus avisos en ausencia del titular.                |
| A.5.7   | Sí     | ND     | SOC   | R11 R12     | E00         | Contrastar avisos aplicables con las versiones instaladas y exposición local. Conservar decisión y fecha de revisión.                                        |
| A.5.8   | Sí     | P      | DEV   | R05 R15     | E02 E04 E14 | Hay ensayos por integración. Adjuntar riesgo y prueba de reversión a cada modificación de fronteras o privilegios.                                           |
| A.5.9   | Sí     | P      | PLA   | R09 R11     | E01 E18     | El catálogo identifica activos y dependencias. Conciliarlo con versiones, ubicación y custodio en cada cambio.                                               |
| A.5.10  | Sí     | P      | OPS   | R05 R17     | E17 E20     | El manual acota los ejercicios. Recabar aceptación de límites de uso, captura de pantalla y prohibición de datos operativos reales.                          |
| A.5.11  | Sí     | ND     | IAM   | R02 R03     | E00         | Al cambiar de custodio, registrar devolución o invalidación de factores prestados, copias y permisos.                                                        |
| A.5.12  | Sí     | ND     | SOC   | R13         | E18         | Las cuatro clases distinguen una muestra ficticia de una sesión personal. Validar la clase en una muestra de cada tipo de salida.                            |
| A.5.13  | Sí     | ND     | SOC   | R13         | E18         | Marcar partes y copias según su elemento más sensible y comprobar que la marca se preserve al trasladarlos.                                                  |
| A.5.14  | Sí     | P      | PLA   | R07 R12 R13 | E12 E13 E14 | El puente acota proyecciones y el ZIP limita rutas. Verificar además destinatario, cifrado requerido y registro de entrega manual.                           |
| A.5.15  | Sí     | P      | IAM   | R02 R05     | E04 E06 E19 | La lectura de consumidores está separada del mando. Confirmar el mapa de permisos locales, SSO y de servicio por versión.                                    |
| A.5.16  | Sí     | P      | IAM   | R03         | E05 E06     | La identidad es común, pero quedan objetos propios de cada aplicación. Conciliar altas, bajas y excepciones locales.                                         |
| A.5.17  | Sí     | P      | IAM   | R02 R10     | E04 E05 E19 | Separa la clave local del segundo factor federado. Probar entrega, custodia y recuperación sin exponer factores en el parte.                                 |
| A.5.18  | Sí     | P      | IAM   | R03 R05     | E05 E06     | Ensayar retiro de grupo con pestaña abierta y nueva en cada cliente. La sesión residual observada en Wazuh requiere cierre adicional.                        |
| A.5.19  | Sí     | P      | DEV   | R11         | E01 E15     | El laboratorio depende de proyectos y distribuidores externos. Identificar sustituto o plan de retiro ante abandono de una dependencia.                      |
| A.5.20  | Sí     | ND     | DIR   | R11 R13     | E00         | Registrar condiciones de distribución, soporte disponible y límites de uso de cada suministro, también cuando se obtiene sin contrato de servicio.           |
| A.5.21  | Sí     | P      | DEV   | R11         | E09 E15     | Hay paquetes fijados y huellas. Completar el rastro de origen hasta runtimes y componentes nativos.                                                          |
| A.5.22  | Sí     | ND     | DEV   | R11 R15     | E15         | Una versión fijada envejece. Registrar revisión periódica de cambios del proveedor y prueba de compatibilidad previa a promoverlos.                          |
| A.5.23  | No     | NA     | DIR   | R12 R13     | E01         | La operación y el archivo se alojan en esta estación. Reevaluar al contratar cómputo, identidad o almacenamiento en nube. Las descargas se tratan en A.5.21. |
| A.5.24  | Sí     | ND     | SOC   | R16         | E18         | El procedimiento propuesto necesita suplente, canal, acceso al registro y ejercicio de relevo comprobado.                                                    |
| A.5.25  | Sí     | P      | SOC   | R08 R16     | E07 E10 E11 | Se reconocen denegaciones y pérdida de cobertura prevista. Verificar que un turno pueda justificar la severidad con pruebas de dos fuentes.                  |
| A.5.26  | Sí     | P      | OPS   | R02 R06 R16 | E03 E05 E17 | Hay bloqueo por integridad y acciones de contingencia. Ensayar contención, preservación y autorización para reanudar.                                        |
| A.5.27  | Sí     | ND     | SOC   | R16         | E18         | Convertir cada causa en corrección con dueño y plazo. Exigir un segundo ensayo que demuestre la mejora.                                                      |
| A.5.28  | Sí     | P      | SOC   | R06 R08     | E03 E07 E12 | Los identificadores y la cadena permiten correlación. Falta acreditar custodia humana, huellas de copia y tiempo de observación.                             |
| A.5.29  | Sí     | P      | IAM   | R04 R10     | E04 E05 E16 | Se ensayó una contingencia de autenticación. Practicar ingreso excepcional, cierre y retorno con privilegios vigentes después de recuperar.                  |
| A.5.30  | Sí     | P      | PLA   | R09 R10     | E08 E16     | Existen reinicio y copia de misión. Verificar el conjunto con tiempos, dependencias, vigencia de datos y control de acceso.                                  |
| A.5.31  | Sí     | ND     | DIR   | R11 R13     | E00         | Determinar jurisdicción, condiciones de licencia y obligaciones sobre registros personales antes de publicar o sumar participantes.                          |
| A.5.32  | Sí     | P      | DEV   | R11 R13     | E14 E15     | Mantener atribuciones de librerías, cartografía y fuentes. Revisar licencias y alcance de redistribución del paquete completo.                               |
| A.5.33  | Sí     | P      | OPS   | R06 R08     | E03 E12     | Una cadena autenticada protege el orden. Comparar la última posición contra una referencia de custodia independiente y controlar retención.                  |
| A.5.34  | Sí     | P      | SOC   | R13         | E07 E13 E19 | La proyección reduce identificadores. Fijar finalidad, acceso y vencimiento de originales, seudónimos e índices derivados.                                   |
| A.5.35  | Sí     | ND     | REV   | R01 R15     | E00         | Revisar sin intervenir en la implementación. Conservar independencia declarada, muestra, excepciones y dictamen.                                             |
| A.5.36  | Sí     | ND     | DIR   | R15 R16     | E18         | Comparar ejecución del turno con políticas aprobadas, registrar desvíos y verificar decisiones vencidas.                                                     |
| A.5.37  | Sí     | P      | OPS   | R04 R16 R17 | E16 E17     | Hay instrucciones de operación y recuperación. Probar que un suplente pueda usarlas con la versión distribuida.                                              |

## Personas · 8 decisiones

| Control | Aplica | Estado | Resp. | Riesgos | Evidencia | Decisión práctica y comprobación pendiente                                                                                                                        |
| ------- | ------ | ------ | ----- | ------- | --------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A.6.1   | No     | NA     | DIR   | R01     | E18       | No se incorpora personal a una organización empleadora en este ejercicio. Revisar al delegar custodia en terceros. Las altas actuales se validan en A.5.18.       |
| A.6.2   | No     | NA     | DIR   | R16     | E18       | Quedan fuera los contratos de empleo. Reabrir al incorporar personal contratado. Mantener las reglas de participación de A.5.10.                                  |
| A.6.3   | Sí     | P      | OPS   | R02 R17 | E17 E20   | Practicar con suplente la distinción entre último valor y dato nuevo, señal prevista, alarma y comunicación de una exposición.                                    |
| A.6.4   | No     | NA     | DIR   | R16     | E18       | El laboratorio carece de potestad disciplinaria laboral en el alcance descrito. Revisar al integrarse a una organización. La suspensión de accesos sigue vigente. |
| A.6.5   | Sí     | P      | IAM   | R03 R13 | E05 E06   | Al dejar el turno, confirmar baja y obligación de reserva de copias previas, incluso si el grupo se retiró correctamente.                                         |
| A.6.6   | Sí     | ND     | DIR   | R13     | E00       | Documentar el compromiso de reserva para participantes con acceso a registros, incluidas capturas y datos de pruebas.                                             |
| A.6.7   | No     | NA     | DIR   | R12     | E01       | La práctica se limita a uso presencial en la estación. Revisar antes de permitir escritorio remoto, VPN o dispositivos externos de operación.                     |
| A.6.8   | Sí     | ND     | SOC   | R16     | E18       | Probar recepción y acuse del aviso de un observador aunque esté caído el servicio de identidad.                                                                   |

## Entorno físico · 14 decisiones

| Control | Aplica | Estado | Resp. | Riesgos     | Evidencia | Decisión práctica y comprobación pendiente                                                                                                         |
| ------- | ------ | ------ | ----- | ----------- | --------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| A.7.1   | Sí     | ND     | PLA   | R01 R09     | E00       | Delimitar quién puede llegar a la estación y al soporte G, también cuando el custodio se ausenta.                                                  |
| A.7.2   | Sí     | ND     | PLA   | R01         | E00       | Establecer quién autoriza y acompaña a visitantes o técnicos con acceso físico al equipo.                                                          |
| A.7.3   | Sí     | ND     | PLA   | R01 R09     | E00       | Revisar acceso al recinto, resguardo del equipo y ubicación de medios de recuperación.                                                             |
| A.7.4   | Sí     | ND     | PLA   | R01 R09     | E00       | Definir una comprobación proporcional de accesos físicos inesperados. Registrar anomalías sin captar información personal innecesaria.             |
| A.7.5   | Sí     | ND     | PLA   | R09         | E00       | Revisar temperatura, ventilación, exposición al agua y protección ante incidentes ambientales de la estación única.                                |
| A.7.6   | No     | NA     | DIR   | R01         | E18       | No se ha definido una sala de seguridad especial. Reabrir al designarla o utilizar un centro de datos. El puesto ordinario conserva A.7.1 a A.7.5. |
| A.7.7   | Sí     | ND     | OPS   | R02 R13     | E00       | Verificar pantalla bloqueada y ausencia de códigos, partes impresos o capturas visibles al finalizar el turno.                                     |
| A.7.8   | Sí     | ND     | PLA   | R09 R13     | E00       | Comprobar estabilidad, ventilación y ángulo de pantalla para impedir daño o lectura desde zonas de paso.                                           |
| A.7.9   | No     | NA     | DIR   | R09 R13     | E18       | El diseño mantiene equipo y soportes en el puesto. Reevaluar antes de transportar un disco, sacar una copia física o enviar a reparación.          |
| A.7.10  | Sí     | ND     | PLA   | R09 R10 R13 | E00       | Identificar soporte, titular, cifrado y destino de cada copia. Dos carpetas en G comparten exposición física.                                      |
| A.7.11  | Sí     | ND     | PLA   | R09         | E00       | Verificar autonomía disponible y parada segura ante corte mediante simulacro de mesa, sin desconectar la estación en servicio.                     |
| A.7.12  | Sí     | ND     | PLA   | R09 R12     | E00       | Revisar alimentación, conexión del almacenamiento y puntos de red frente a desconexión accidental o acceso ajeno.                                  |
| A.7.13  | Sí     | ND     | PLA   | R09 R13     | E00       | Planificar mantenimiento con respaldo y custodia de datos durante el trabajo de terceros. Comprobar estado al regreso.                             |
| A.7.14  | Sí     | ND     | PLA   | R02 R13     | E00       | Antes de reutilizar o retirar un soporte, demostrar eliminación autorizada de copias y revocación de credenciales asociadas.                       |

## Tecnología · 34 decisiones

| Control | Aplica | Estado | Resp. | Riesgos         | Evidencia   | Decisión práctica y comprobación pendiente                                                                                                                |
| ------- | ------ | ------ | ----- | --------------- | ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A.8.1   | Sí     | P      | PLA   | R01 R12         | E01 E04     | El navegador accede a servicios de orígenes distintos. Confirmar perfil, bloqueo, actualizaciones y extensiones permitidas del puesto.                    |
| A.8.2   | Sí     | P      | PLA   | R01 R05         | E02 E06 E09 | Los roles de producto limitan privilegios. Identificar quién conserva poder administrativo sobre Windows, WSL y los procesos de servicio.                 |
| A.8.3   | Sí     | V      | OPS   | R05             | E04 E08 E09 | La prueba de observador deniega cambios de estado y Yamcs carece de catálogo de mandos. Repetir al modificar rutas o roles.                               |
| A.8.4   | Sí     | ND     | DEV   | R11 R15         | E00         | Revisar permisos de escritura de las fuentes y quién puede aprobar una revisión destinada a distribución.                                                 |
| A.8.5   | Sí     | P      | IAM   | R02 R03         | E04 E05 E06 | Se probó el segundo factor de acceso federado. Revisar excepciones locales, vigencia de sesiones y recuperación de factores.                              |
| A.8.6   | Sí     | P      | PLA   | R14             | E08 E11     | Hay mediciones puntuales y límites de arranque. Medir tendencia de G, memoria y retraso de eventos en un turno completo.                                  |
| A.8.7   | Sí     | ND     | PLA   | R01 R11         | E00         | Comprobar que la protección del anfitrión y su alcance sobre paquetes descargados están vigentes. Las huellas por sí solas son insuficientes.             |
| A.8.8   | Sí     | ND     | DEV   | R11             | E15         | Confrontar el inventario con avisos oficiales y conservar priorización, excepciones y verificación de las correcciones.                                   |
| A.8.9   | Sí     | P      | PLA   | R12 R15         | E01 E09 E15 | Hay configuraciones de referencia. Comparar cambios efectivos de puertos, roles y recursos con la revisión aprobada.                                      |
| A.8.10  | Sí     | P      | SOC   | R03 R13         | E05 E06 E19 | La baja puede dejar identidades históricas. Establecer plazos para índices, copias, temporales y capturas y verificar su retiro autorizado.               |
| A.8.11  | Sí     | P      | SOC   | R13             | E07 E13     | Se seudonimizan eventos elegidos. Probar con marcadores ficticios la cobertura de texto libre, imágenes y salidas de error.                               |
| A.8.12  | Sí     | P      | DEV   | R13             | E14         | La distribución selecciona archivos permitidos. Revisar el contenido y las vías de extracción manual antes de autorizar la entrega.                       |
| A.8.13  | Sí     | P      | PLA   | R09 R10         | E08 E16     | Existe copia de misión. Demostrar repetibilidad de copias verificadas de todos los productos y capacidad de recuperación con clave disponible.            |
| A.8.14  | Sí     | ND     | PLA   | R09             | E01 E08     | Todos los componentes dependen de la misma estación. Evaluar recuperación independiente y explicitar el riesgo mientras siga el punto único.              |
| A.8.15  | Sí     | P      | SOC   | R06 R08         | E03 E07 E10 | El historial autenticado y las alertas aportan rastros. Conciliar faltantes y duplicados, y comprobar retención y último corte.                           |
| A.8.16  | Sí     | P      | SOC   | R07 R08 R14     | E07 E10 E11 | Hay observación de seguridad e infraestructura. Medir el retraso extremo a extremo y la pérdida del propio canal de monitorización.                       |
| A.8.17  | Sí     | ND     | PLA   | R08             | E07 E13     | Separar hora real y simulada no garantiza sincronía. Medir desvío Windows, WSL y consumidores respecto de una referencia acordada.                        |
| A.8.18  | Sí     | P      | PLA   | R01 R15         | E01 E09     | El perfil Java limita operaciones. Revisar quién puede ejecutar herramientas de administración, restauración e instalación del resto del entorno.         |
| A.8.19  | Sí     | P      | DEV   | R11 R15         | E09 E15     | Existen instaladores y versiones fijadas. Registrar autorización, procedencia, prueba y reversión de cada instalación efectiva.                           |
| A.8.20  | Sí     | P      | PLA   | R12             | E01 E08     | Se diseñó acceso local. Confirmar escuchas y reenvíos Windows y WSL después de cada cambio de red o versión.                                              |
| A.8.21  | Sí     | P      | PLA   | R12 R14         | E01 E11     | Documentar disponibilidad y protección esperadas de cada enlace interno, su responsable y el impacto de una caída.                                        |
| A.8.22  | Sí     | P      | PLA   | R01 R12         | E01 E02 E06 | El aislamiento de orígenes y la distribución dedicada reducen cruces. El mismo administrador controla la frontera. Comprobar separación de sesiones.      |
| A.8.23  | Sí     | ND     | PLA   | R11 R12         | E00         | Acotar destinos de descarga y navegación del perfil operativo. Verificar mecanismos de filtrado antes de confiar en ellos.                                |
| A.8.24  | Sí     | P      | IAM   | R02 R06 R10 R12 | E03 E04 E12 | Hay HMAC y firma de identidad. Revisar custodia, sustitución de claves y cifrado de copias y documentar el riesgo de HTTP local.                          |
| A.8.25  | Sí     | P      | DEV   | R11 R15         | E04 E14 E15 | Las regresiones y la distribución son reproducibles por etapas. Exigir revisión de seguridad documentada antes de cada entrega.                           |
| A.8.26  | Sí     | P      | OPS   | R05 R17         | E02 E17 E20 | Al especificar otra vista, exigir que distinga simulación, última lectura y autoridad permitida. Validar comprensión por un segundo operador.             |
| A.8.27  | Sí     | P      | DEV   | R01 R05 R12     | E02 E03 E12 | Separación de procesos, origen definido y fallo cerrado limitan efectos. Revisar la confianza común en Windows y los efectos de nuevas conexiones.        |
| A.8.28  | Sí     | P      | DEV   | R05 R15         | E03 E04     | Hay validación de entradas y sesión. Extender la revisión a nuevos adaptadores y verificar que los errores no revelen datos privados.                     |
| A.8.29  | Sí     | V      | DEV   | R05 R07         | E04 E08 E09 | Se probaron rechazos de cambios indebidos y reproducción de tramas con UTC repetida. Repetir la batería en cada versión candidata.                        |
| A.8.30  | No     | NA     | DIR   | R11 R15         | E18         | No se delega el desarrollo de componentes a un contratista dentro del alcance. Reabrir al encargar desarrollo externo. Las dependencias siguen en A.5.21. |
| A.8.31  | Sí     | P      | DEV   | R07 R15         | E12 E16     | Hay escenarios, copias y origen fijado. Validar que los ensayos escriban en destinos distintos del historial persistente.                                 |
| A.8.32  | Sí     | P      | DEV   | R11 R15         | E14 E15     | El paquete identifica una revisión. Vincular solicitud, aprobación, impacto, regresión y procedimiento de retorno por cada cambio.                        |
| A.8.33  | Sí     | P      | DEV   | R13 R15         | E05 E13 E20 | La TM y las identidades de prueba pueden ser ficticias. Verificar limpieza de objetos temporales y ausencia de datos personales en los resultados.        |
| A.8.34  | Sí     | P      | REV   | R15             | E04 E16     | Las pruebas aisladas reducen efectos. Acordar destinos, límites y condiciones de parada de cada revisión y verificar que el origen quede intacto.         |

## Condiciones adicionales de misión

Estos tres controles locales se añaden para tratar propiedades concretas del simulador. Quedan fuera del recuento de las 93 filas. El responsable valida primero en una copia de prueba.

| ID  | Responsable | Riesgo  | Criterio de decisión                                                                                                                                          | Evidencia disponible |
| --- | ----------- | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------- |
| M01 | OPS         | R05     | Sólo el control de misión cambia el estado simulado. Rechazar una versión que permita a un consumidor emitir una orden o a un observador cambiar la revisión. | E02 E04 E09          |
| M02 | OPS         | R07     | Conservar origen y secuencia de cada paquete. Dos muestras con la misma UTC y distinto número deben sobrevivir a la reproducción.                             | E09 E12 E13          |
| M03 | SOC         | R08 R17 | Una pérdida de contacto prevista con puente sano no dispara por sí sola una alerta de indisponibilidad. Conservar por separado los tiempos civil y simulado.  | E07 E10 E11 E20      |
