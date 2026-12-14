# SOCL Austral · Centro integrado

**[Abrir turno en Meridiano](http://127.0.0.7:8766/#apertura)** · [Estado general en Open MCT](http://127.0.0.7:8766/mct6?grupo=GENERAL) · [Listas de Yamcs](http://127.0.0.8:18090/telemetry/parameter-lists?c=austral__realtime)

Entrá primero a Meridiano con tu identidad individual. El puesto muestra el ciclo, la hora de misión, el último contacto y los servicios que participan de la recepción. Si aparece **TM de archivo**, el dato se conservó de una apertura anterior. Durante un pase, avanzá un paso sólo si sos responsable del reloj y el ejercicio lo permite. Comprobá la nueva secuencia en Meridiano y Yamcs antes de usarla como evidencia.

## Arranque en la estación preparada

Consultá `.\scripts\Centro7.cmd estado` desde la raíz del repositorio en G. Si hay un turno en curso usá su dirección. Para una primera instalación, migración o cambio de modalidad, consultá [Ingeniería](ingenieria.md). Con el puesto detenido, Keycloak disponible y los clientes configurados, elegí una de estas dos aperturas.

| Necesidad                                                         | Orden                                                               |
| ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| Operar, supervisar y planificar con recepción continua            | `.\scripts\Centro7.cmd iniciar --copia cierre-01`                   |
| Practicar una intervención nominativa con la red de entrenamiento | `.\scripts\Centro7.cmd aula --copia cierre-01 --ejercicio servicio` |

El inicio ordinario mantiene el transporte, las sondas y el gestor de seguridad mientras el centro está en ejecución. El aula añade una sesión local de intervención y un proveedor de identidad descartable. Ambos modos utilizan el mismo libro de misión. Una práctica de falla afecta al turno que está abierto. Para ensayar automáticamente en otra misión y con otro proveedor usá la [aceptación aislada](pruebas.md).

## Elegí el recorrido

| Durante la guardia                                                               | Material                                                                                                 |
| -------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| Recibir el puesto, reservar una escena, interpretar alarmas y entregar el relevo | [Manual del operador](operador.md) · [Modelo de nave](../etapa6/nave.md)                                 |
| Preparar formación guiada, operación sin pistas o contingencias combinadas       | [Manual del instructor](instructor.md)                                                                   |
| Consultar parámetros, colas, límites, archivo y acuses nativos                   | [Yamcs del turno](yamcs.md) · [Diccionario de vuelo](../../socl/avanzado/diccionario.py)                 |
| Diagnosticar una interrupción, un cambio de cuenta o una alerta de integridad    | [Ingeniería de Tierra](tierra.md) · [Identidad y privilegios](../etapa6/seguridad.md)                    |
| Iniciar, detener, migrar o recuperar                                             | [Manual de ingeniería](ingenieria.md) · [Copia y extracción de prueba](respaldo.md)                      |
| Revisar decisiones, responsabilidades y límites                                  | [Auditoría y diagrama](arquitectura.md) · [Inventario y seguridad](seguridad.md)                         |
| Repetir la validación                                                            | [Guardia A–H](pruebas.md) · [Piloto de Yamcs](yamcs-pruebas.md) · [Pruebas de Tierra](tierra-pruebas.md) |

## Matriz de alcance

| Capacidad                               | Evidencia                                                                                                                                           | Límite que debe conocer el operador                                                                                                                                                          |
| --------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Un puesto con programas y modalidades   | Apertura, calendario y relevo del mismo ciclo. Selector privado de Instrucción.                                                                     | La escuela clásica conserva otro modelo, archivo y servidor. La migración del puesto avanzado mantiene su libro. La equivalencia completa con los escenarios históricos sigue abierta.       |
| Telemetría de vuelo y calidad de tierra | Enlace Linux, perfil experimental de 954 bytes, 138 parámetros con calidad, 12 indicadores de tierra, archivo de Yamcs por ciclo. Casos B, C, F, G. | La nave, el enlace orbital y sus marcas de tiempo son modelos locales. Se utiliza un perfil propio.                                                                                          |
| Solicitudes de mando                    | 16 definiciones XTCE y dos colas. Emisión real de consulta y cambio de modo con historial, aprobación y muestra posterior en B.                     | Una autoridad en Control. La intervención de Dirección y la liberación crítica se hacen en Meridiano. El resto del catálogo no tiene una prueba integral por cada combinación de argumentos. |
| Observabilidad y recuperación           | Casos C, D y FIM sobre la misma recepción. Panel de Zabbix comprobado por API. Reglas de Wazuh observadas en el gestor del aula.                    | El panel PHP de la copia queda dentro de la red aislada. Las consolas permanentes abren su propio ámbito. No hay indexación histórica común ni mezcla automática de ejercicios.              |
| Formación con efectos verificables      | A y E comprueban producto, almacenamiento, consumo y replanificación. B exige evidencia térmica. H conserva las restricciones.                      | No se califica automáticamente el criterio humano.                                                                                                                                           |
| Continuidad                             | G reinicia Yamcs, concilia el archivo y recibe otra muestra. Se probó asimismo una parada y reapertura del puesto en pausa y un ensayo de respaldo. | El corte no incluye el proveedor central. Quedan pendientes la promoción completa de una copia en otro equipo, la pérdida abrupta de energía y una prueba de carga sostenida.                |
