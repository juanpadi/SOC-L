# SGSI experimental de SOCL

**Revisión 1 · Evaluación inicial sobre `68e6b9c1db25` · Pendiente de aprobación.** El objetivo del sistema de gestión de seguridad de la información es que una persona autorizada pueda operar la misión ficticia ÑANDÚ-1, distinguir una interrupción de una pérdida de cobertura y reconstruir lo ocurrido sin divulgar credenciales ni alterar la historia. El bien crítico es la confianza en el ejercicio y en sus registros.

| Necesidad                              | Documento de trabajo                                                   |
| -------------------------------------- | ---------------------------------------------------------------------- |
| Decidir qué proteger y quién responde  | Alcance, responsabilidades e inventario en esta página                 |
| Priorizar inversiones y límites de uso | [Escenarios de pérdida, matriz y tratamiento](riesgos.md)              |
| Revisar cada decisión del Anexo A      | [Declaración de aplicabilidad y matriz de controles](aplicabilidad.md) |
| Distinguir evidencia de brechas        | [Registro de evidencias y fuentes primarias](evidencias.md)            |
| Atender una señal durante el turno     | [Clasificación, respuesta y registro de incidentes](incidentes.md)     |

Esta revisión usa código, pruebas y resultados conservados en el repositorio. Las mediciones anteriores corresponden a sus fechas y configuraciones originales. La revisión documental no consultó servicios en vivo ni archivos privados. Un ensayo superado demuestra el caso que ejecutó. No establece eficacia sostenida, conformidad con ISO ni certificación. Todas las responsabilidades, prioridades y frecuencias que siguen son propuestas para el laboratorio. No hay aceptación de riesgo firmada.

**Resultados posteriores.** La [adenda de etapa 5](evidencias.md#adenda-de-etapa-5) reúne las medidas de acceso y custodia, la restauración en destino descartable y los ensayos de observación. El registro inicial de riesgos se conserva como referencia para reevaluar esas medidas.

## Alcance y fronteras

La unidad de análisis es **un laboratorio en una estación Windows**, con datos y dependencias locales en G. Abarca desarrollo y distribución de SOCL, preparación de ejercicios, autenticación, control simulado, observación, gestión de eventos, continuidad y retiro de copias. Incluye las operaciones administrativas que pueden cambiar esos procesos. Los escenarios separados comparten el anfitrión y el proveedor de identidad. La integración persistente de etapa 4 fija su historial a un único origen.

| Frontera                              | Flujo permitido                                                                                                            | Supuesto que hay que revisar                                                                                                                            |
| ------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Navegador → Meridiano y NASA Open MCT | Meridiano autoriza acciones simuladas. Open MCT consulta el historial y las lecturas de la sesión.                         | Una sesión abierta o un perfil de navegador reutilizado pueden revelar datos.                                                                           |
| Control → enlace → simulador          | El control es la única autoridad. Los tres procesos comparten usuario de Windows.                                          | La separación por procesos ayuda a atribuir fallos. Un administrador del anfitrión queda dentro de la base de confianza.                                |
| Archivo → puente → consumidores       | Copias de TM a Yamcs, métricas a Zabbix y eventos seleccionados a Wazuh. Los consumidores no obtienen autoridad de misión. | El acuse del transporte y la indexación son hechos diferentes. Se debe comprobar la recepción en destino.                                               |
| Windows ↔ `SOCL-Lab`                  | Distribución WSL 2 dedicada para Wazuh, Zabbix y sus componentes auxiliares. Servicios web publicados en loopback.         | El equipo comparte almacenamiento, carga y recursos de virtualización. Un fallo físico puede afectar a todas las capas.                                 |
| Keycloak → clientes                   | OIDC en SOCL y Yamcs, SAML en Zabbix y Wazuh. La autorización se evalúa en cada aplicación.                                | Las sesiones existentes de clientes SAML necesitan comprobación propia después de una baja. Las cuentas locales de emergencia tienen custodia separada. |
| Instalación y distribución            | Obtención de dependencias públicas e intercambio de un ZIP de fuentes depurado.                                            | El repositorio y la cadena de suministro requieren revisión independiente del contenido generado en `.local`.                                           |

Quedan fuera las redes corporativas, instalaciones espaciales reales, radiofrecuencia, enlaces externos de mando, terminales ajenos y el contenido del WSL personal. Se considera el efecto que el uso compartido de recursos puede tener en el laboratorio. Una ampliación a otra estación, red, nube, operador externo o datos reales exige revisar alcance, riesgos y exclusiones antes de adoptarla. El calor extremo, una inundación o un corte eléctrico pueden afectar al equipo único. Se incluyen en R09 sin afirmar condiciones ambientales locales ni requisitos climáticos de terceros.

## Personas y decisiones

| Rol | Función propuesta         | Decisión y rendición de cuentas                                                                                                                         |
| --- | ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| DIR | Titular del laboratorio   | Delimita usos, aprueba excepciones con vencimiento y decide sobre riesgos residuales junto con su responsable. Autoriza cualquier comunicación externa. |
| OPS | Responsable del turno     | Custodia estado, cronología y operación. Decide pausar el ejercicio y comprueba la vuelta al servicio.                                                  |
| IAM | Responsable de identidad  | Ejecuta altas, bajas, revisión de grupos, cierre de sesiones y recuperación de factores.                                                                |
| PLA | Responsable de plataforma | Mantiene Windows, almacenamiento, WSL, procesos, copias y recuperación técnica.                                                                         |
| SOC | Responsable de vigilancia | Correlaciona señales, clasifica incidentes, custodia evidencias y registra los resultados.                                                              |
| DEV | Responsable de software   | Mantiene código, dependencias, integración, pruebas, cambios y distribución.                                                                            |
| REV | Revisor independiente     | Contrasta evidencias y aprueba o devuelve el resultado de la verificación. No revisa los cambios que ejecutó.                                           |

Son funciones de gestión, distintas de los roles técnicos de la consola. El operador necesita autoridad inequívoca y TM confiable. El observador necesita acceso de lectura y trazabilidad. El titular de una identidad necesita reserva de sus datos y baja efectiva. Quien recibe un ZIP necesita fuentes reproducibles sin datos operativos. Si una persona acumula funciones, documentará esa concentración y la medida compensatoria. Una revisión propia queda rotulada como tal hasta conseguir un revisor independiente.

## Clasificación y manejo

Se aplica la clase más restrictiva de los elementos de un conjunto. La clase indica el tratamiento de la información. La criticidad del servicio se valora por separado. Las marcas son criterios propuestos, sin etiquetado automático generalizado.

| Clase | Ejemplo                                                                                               | Manejo propuesto y salida                                                                                                                                                                                  |
| ----- | ----------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| PUB   | Guía o captura de demostración aprobada                                                               | Difundir sólo tras revisión de contenido, atribución y licencia. Mantener la revisión de origen.                                                                                                           |
| INT   | Código sin publicar, TM ficticia, diagramas internos                                                  | Acceso de trabajo según función. Exportar sólo las columnas necesarias. Promover a PUB mediante revisión registrada.                                                                                       |
| RES   | Eventos, identificadores, grupos, inventarios detallados y capturas de operación                      | Acceso por función, copia mínima, seudonimización antes de compartir, vencimiento definido por su custodio. Retener bajo custodia si hay incidente abierto.                                                |
| SEC   | Contraseñas, semillas TOTP, cookies, tokens, claves, configuración privada y copias que los contienen | Custodia individual o de servicio en almacenamiento privado. Excluir de Git, tickets, capturas y ZIP. Separar la clave de recuperación del respaldo. Ante exposición, revocar y sustituir antes de cerrar. |

Los datos orbitales son sintéticos. Los identificadores personales, horarios de acceso y registros de seguridad pueden identificar a una persona. Un seudónimo enlazable conserva su clasificación. Borrar una cuenta en el proveedor puede dejar registros históricos en los consumidores.

## Inventario de activos de información y soporte

**C, I y D** expresan el impacto de perder confidencialidad, integridad o disponibilidad, respectivamente, en la escala 1–5 de [riesgos](riesgos.md). La clase de un componente representa la información más sensible que maneja. `E` identifica la fuente de comprobación en el [registro](evidencias.md). Este inventario funcional complementa la auditoría técnica y el catálogo de versiones de la etapa 5.

| Activo | Objeto, ubicación y dependencia clave                                                                                                                      | Clase | C/I/D | Custodio | Fuente      |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- | ----- | -------- | ----------- |
| AC01   | Estación Windows, cuenta del anfitrión, volumen G y energía. Base común de ejecución y administración.                                                     | SEC   | 5/5/5 | PLA      | E01 E08     |
| AC02   | `SOCL-Lab`, disco virtual, cuentas técnicas y servicios Linux bajo WSL 2. Depende de AC01.                                                                 | SEC   | 5/5/4 | PLA      | E01         |
| AC03   | Control de misión, Meridiano, Open MCT y sesión del navegador. Depende de AC05 y AC06 en modo federado.                                                    | SEC   | 5/5/4 | OPS      | E02 E04     |
| AC04   | Simulador, enlace, intercambio entre procesos, modelo orbital y estaciones ficticias.                                                                      | INT   | 2/5/4 | OPS      | E02 E20     |
| AC05   | SQLite de cada escenario, padrón local, TM, bitácora, estado y punto de control autenticado. Depende de AC07.                                              | RES   | 4/5/5 | OPS      | E03 E16     |
| AC06   | Realm `socl`, identidades, grupos, clientes y sesiones de Keycloak. Depende de AC01 y AC07.                                                                | SEC   | 5/5/4 | IAM      | E05 E06     |
| AC07   | Material de autenticación y recuperación de misión, servicios y operadores. Incluye claves de HMAC, SAML, contraseñas de emergencia y factores personales. | SEC   | 5/5/5 | IAM      | E03 E05 E06 |
| AC08   | Puente, cursores, archivos de entrega y acuses entre productores y lectores. Sus claves se gestionan en AC07.                                              | RES   | 3/4/4 | PLA      | E12 E13     |
| AC09   | Yamcs, XTCE, archivo RocksDB y reproducción de TM. Recibe copias de AC08.                                                                                  | RES   | 3/4/3 | OPS      | E06 E09     |
| AC10   | Wazuh Manager, Filebeat, Indexer, Dashboard y selección de eventos del proveedor. Depende de AC02 y AC08.                                                  | RES   | 4/4/4 | SOC      | E07 E10     |
| AC11   | Zabbix, PostgreSQL, plantilla, estados y mediciones de infraestructura. Depende de AC02 y AC08.                                                            | RES   | 3/4/3 | PLA      | E07 E11     |
| AC12   | Fuentes, dependencias, instaladores, licencias, utilidades de compilación y artefactos de distribución previos a la revisión.                              | INT   | 2/5/4 | DEV      | E14 E15     |
| AC13   | Copias de escenario y conjuntos de recuperación del laboratorio. La ruta prevista de etapa 5 permanece en G, como AC01.                                    | SEC   | 5/5/5 | PLA      | E16         |
| AC14   | Partes de turno, conocimiento de recuperación, decisiones, evidencias y resultados de pruebas.                                                             | RES   | 4/4/4 | SOC      | E17 E19     |

## Brechas y seguimiento de gestión

La comparación por cláusulas identifica la falta de evidencia en el alcance revisado. **Pendiente** significa que resta una decisión, una prueba o una revisión. No se ha evaluado el conjunto de requisitos de una organización.

| Brecha | Área de ISO/IEC 27001     | Situación y condición para cerrar                                                                                                                                  | Responsable | Acción      |
| ------ | ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------- | ----------- |
| B01    | 4 · Contexto              | Este alcance delimita el laboratorio. Falta validar las necesidades de los titulares y documentar obligaciones aplicables, entorno físico y cambios de uso.        | DIR         | T09 T13     |
| B02    | 5 · Dirección             | La autoridad de misión está separada de la consulta. Falta aprobar política, asignar personas y suplentes y registrar conflictos de funciones.                     | DIR         | T01 T16     |
| B03    | 6 · Planificación         | Hay criterios y prioridades iniciales. Falta acuerdo del titular sobre objetivos, recursos, riesgo restante y plazos de tratamiento.                               | DIR         | T15 T16     |
| B04    | 7 · Soporte               | Los manuales y repositorios existen. Falta practicar con suplente, registrar competencia y comprobar que sólo circule la versión aprobada.                         | OPS         | T15 T16     |
| B05    | 8 · Operación de accesos  | Hay alta, baja y pruebas de acceso. Falta evidencia periódica de revisión de permisos, custodia de emergencia y bajas completas en todos los clientes.             | IAM         | T02 T03 T04 |
| B06    | 8 · Continuidad y cambios | El reinicio y la restauración de una misión tienen antecedentes. Falta demostrar recuperación repetible del conjunto y tolerancia a la pérdida física del volumen. | PLA         | T09 T10 T11 |
| B07    | 9 · Evaluación            | Se observaron señales técnicas. Falta una serie de indicadores de gestión, auditoría independiente y acta de revisión del titular.                                 | REV         | T08 T14 T15 |
| B08    | 10 · Mejora               | Hay procedimientos de contingencia. Falta registrar causas, correcciones, responsable de cierre y comprobación de eficacia en otro ejercicio.                      | SOC         | T16         |

### Revisión propuesta

| Indicador                        | Método, meta y frecuencia                                                                                                                                         | Responsable y respuesta                                             |
| -------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| Bajas completas                  | Bajas con cierre confirmado en todos los clientes usados dividido por bajas del período. Objetivo 100 %, en cada baja y al cierre mensual.                        | IAM escala toda sesión no comprobada a SOC.                         |
| Acciones de observador aceptadas | Contar cambios de revisión o de TM atribuibles a solicitudes de observador en una prueba controlada. Objetivo cero por versión.                                   | OPS pausa la promoción si el resultado es positivo.                 |
| Eventos sin conciliar            | Diferencia de conjuntos de identificadores únicos de origen y destino tras el plazo del ejercicio. Objetivo cero por ejercicio. Informar duplicados por separado. | SOC revisa el canal y el índice.                                    |
| Recuperación                     | Registrar antigüedad de la copia y tiempo real hasta validar servicio y datos. Contrastar con T10 en cada simulacro trimestral y después de cambios de formato.   | PLA abre corrección por valores excedidos o servicios sin probar.   |
| Tratamientos vencidos            | Contar acciones cuyo plazo aprobado venció sin evidencia de aceptación. Objetivo cero en cada revisión mensual.                                                   | DIR asigna recursos o registra una excepción con fecha de revisión. |

Cuando no hay casos se registra **sin muestra**. Si faltan mediciones se registra **sin datos**. Ninguno equivale a éxito. Se propone revisar el registro mensualmente, ante cambios de frontera y tras cada incidente significativo. Las decisiones de seguimiento incluyen fecha UTC, revisión de código, rol y titular, evidencia, resultado, acción y fecha del próximo control. Cada trimestre, REV selecciona una baja y una restauración para volver a verificar y DIR registra decisiones, recursos y riesgos en acta restringida.
