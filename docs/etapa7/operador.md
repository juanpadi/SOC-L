# ÑANDÚ-1 · Manual de guardia del centro integrado

**Ingresá por [Apertura de turno](http://127.0.0.7:8766/#apertura).** Antes de emitir una orden, confirmá tu función, el ciclo, la cobertura y la edad de la última telemetría (TM). Si recibís una guardia iniciada, pasá primero por **Relevo**. La nave, la radio y los productos de observación son simulados. Los servicios de tierra tienen procesos y archivos propios del laboratorio.

## Preparar el puesto

Si el centro ya está abierto, elegí **Ingresar con Keycloak** y completá la autenticación con tu identidad individual. Para iniciar el laboratorio ya instalado, el responsable consulta su estado en PowerShell desde la raíz del proyecto.

```powershell
# Abrí PowerShell en la raíz del proyecto.
.\scripts\Centro7.cmd estado
```

Si falta preparar los clientes de identidad, corresponde al responsable de instalación ejecutar `.\scripts\Centro7.cmd configurar`. Las [funciones del turno](../etapa6/operador.md#quién-puede-hacer-qué) siguen asignándose mediante `.\scripts\Turno.cmd asignar NOMBRE FUNCIONES`. Cada asignación reemplaza la lista anterior. Usá perfiles de navegador distintos para identidades distintas.

Con el proveedor de identidad disponible y sin otro proceso del turno, elegí una modalidad. Ambas comparten el archivo operacional. **Dejá abierta su terminal.**

| Modalidad                                               | Orden de inicio                                                  |
| ------------------------------------------------------- | ---------------------------------------------------------------- |
| Operación con recepción, Yamcs y supervisión terrestre  | `.\scripts\Centro7.cmd iniciar --copia cierre-01`                |
| Mismos servicios y terminal interactiva para Ingeniería | `.\scripts\Centro7.cmd aula --copia cierre-01 --ejercicio libre` |

La [guía de Tierra](tierra.md) detalla los requisitos de la copia privada y las variantes de ejercicio terrestre. El argumento `--ejercicio` afecta al aula Linux. El escenario de vuelo y la modalidad guiada u operativa los elige Instructor en Meridiano, tras cerrar y calificar el ciclo anterior. Si falta **Apertura**, confirmá con el responsable que se inició `Centro7.cmd`. El iniciador anterior `Turno.cmd iniciar` ocupa la misma dirección y conserva la modalidad de etapa 6.

## Primera lectura de la sala

1. Verificá tu nombre y funciones en la cabecera. Cotejá objetivo, identificador del ciclo y revisión con la persona saliente. **Validación aislada** identifica un ensayo separado.
2. Leé el último parte, el próximo contacto y los casos abiertos. AOS es el inicio de cobertura y LOS, el final. La predicción de un pase tampoco garantiza una estación utilizable.
3. En **Servicios del turno**, compará recepción Linux y Yamcs. Revisá **Tierra** para ver la sonda Zabbix sobre el canal usado y **Seguridad** para las alertas Wazuh de esa sesión. Una edad civil creciente en pausa o durante LOS puede ser normal. El guion significa dato ausente.
4. Coordiná quién lleva el reloj compartido. Para operar sobre una revisión estable, seleccioná **Pausa** y esperá la confirmación. Si aparece **Vista anterior**, conservá tus notas, actualizá la página y revisá los datos antes de reenviar.
5. Elegí **Entrar en Misión**. Confirmá modo, energía, almacenamiento, cobertura y anomalías pendientes. En **Nave**, cada identificador abre su definición, vigencia y límites. Un dato `INVALID`, vencido o sin confirmar no sirve para dar por verificada una acción.

### Qué abre cada enlace

| Acceso                     | Uso durante el turno                                                                                                                                                                                                                                                      |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Yamcs**                  | [Listas de parámetros de austral](http://127.0.0.8:18090/telemetry/parameter-lists?c=austral__realtime), procesador `realtime`. En **TM / TC** también tenés el historial de mando y, con Control, el envío nativo. Usá la misma identidad con Meridiano abierto.         |
| **NASA Open MCT**          | [Estado de misión](http://127.0.0.7:8766/mct6?grupo=GENERAL), series, tablas, calendario e intervalos del ciclo actual. Acceso de consulta.                                                                                                                               |
| **Zabbix** y **Wazuh**     | Abren las consolas del centro permanente con permisos propios. Los indicadores del entorno aislado de recepción se consultan en **Tierra** y **Seguridad**. Diferenciá ámbito, hora y sesión antes de relacionar dos sucesos.                                             |
| **Keycloak**               | Cuenta personal y segundo factor. La consola administrativa del aula está en **Seguridad** durante una sesión interactiva. Usá exclusivamente cuentas de ejercicio para intervenir allí.                                                                                  |
| **Terminal de ingeniería** | Autentica la terminal Linux privada ya iniciada. Abrí el enlace sólo cuando se solicite en esa terminal. En un turno normal, coordiná el acceso con Ingeniería terrestre.                                                                                                 |
| **Escuela SOCL**           | [Consola clásica](http://127.0.0.1:8765/), si se inició por separado. Conserva su archivo histórico y sus órdenes. Para practicar sobre el ciclo integrado, pedí a Instructor el programa **Escuela · pase inicial**. Mantené las secuencias de ambas misiones separadas. |

## Primera escena en vuelo nominal

Usá este recorrido en una práctica libre nueva, en pausa en T+0 y con Córdoba disponible. En un ciclo posterior, calculá otros horarios y elegí un identificador de producto libre.

1. En **Procedimientos → FL-01** leé la aplicación, límites y condiciones de interrupción. Comprobá `OBC_MODE = NOMINAL`, `ADCS_MODE = NADIR`, `ADCS_TRACK`, `EPS_PAY_ON`, `OBC_PAY_PROC` y `PAY_READY` afirmativos, `PAY_STATE = IDLE` y al menos 48 MiB en `OBC_FREE`.
2. En **Planificación → 10 min** contrastá 30 s continuos de luz para la toma, 25 s reservados en contacto para la descarga y una reserva energética mínima del 25 % hasta completar el plan. Contrastá la proyección de tierra con las últimas lecturas. En **Estaciones** verificá selección y seguimiento. AOS está incluido y LOS queda excluido. Registrá el primer paso de FL-01 con márgenes, sitio y TM.
3. En **Reserva de carga útil** elegí **Secuencia · adquirir y descargar**, producto `IMG01`, prioridad `2`, inicio `5`, estación `COR` y bajada `45`. Pulsá **Validar y reservar**. En **Calendario y cola**, abrí ambos ID y verificá código, argumentos, tiempos y plazos.
4. Con Control, pulsá **Liberar** en la toma y después en la descarga. Comprobá **EN COLA** en ambas trazas. La adquisición futura queda temporizada a bordo. La bajada necesita enlace al momento de despacho. Documentá la liberación en FL-01.
5. Avanzá con **+5 s**. Buscá inicio de captura y una TM posterior que verifique la orden. Hacia T+35 corroborá `STORED` y el consumo de espacio. Hacia T+50 verificá el inicio de transferencia. En T+70 y T+75 buscá `DELIVERED`, 48 de 48 MiB y un incremento de `PAY_DELIVERED`. Si faltan datos, interrumpí la verificación y revisá el enlace.
6. En **Productos de observación**, guardá el PNG original en una carpeta privada de G. Compará la huella completa, por ejemplo con `Get-FileHash -Algorithm SHA256 -LiteralPath '.\.local\etapa7\IMG01.png'` si lo guardaste ahí. Los MiB describen el producto lógico y la huella identifica la miniatura descargada. Registrá secuencias, huella y resultado en el tercer paso y cerrá FL-01 sólo con evidencia suficiente.

**Una orden verificada puede confirmar únicamente que comenzó la actividad.** Exigí almacenamiento, entrega e integridad como comprobaciones separadas. Si perdés una ventana, revisá el estado del producto, la disponibilidad y la cola antes de reservar otra bajada. Conservá las referencias al intento anterior.

## Mando desde dos interfaces

- **Meridiano**. En **TM / TC** elegí el código, leé precondiciones, plazo y forma de verificación. Control solicita y libera. Las órdenes con ◆ requieren aprobación previa de otra persona de Dirección y fundamento. Abrí el ID en la cola para leer cada fase y el origen.
- **Yamcs**. Con sesión vigente de Control en Meridiano, usá **Mando en Yamcs** para una solicitud inmediata autorizada. Para practicar una consulta elegí `SYS_QUERY` sin argumentos. Confirmá una sola vez. Una orden nominal aceptada desde Yamcs se libera por la misma autoridad de turno. La crítica queda pendiente de aprobación y liberación en Meridiano.
- **Correlación**. Abrí **Historial de TC** y contrastá el código, el origen y la traza del ID en Meridiano. Verificá `OBC_TC_COUNT` y `OBC_TC_TAG` en una TM posterior y el efecto definido en el catálogo. Si falta un acuse o el ciclo cambió, frená y revisá ambas colas antes de decidir un nuevo envío.

## Comparar el mismo período

Todas las horas indicadas son UTC. La hora civil sigue corriendo mientras el simulador está en pausa. En **TM / TC** la antigüedad usa segundos de misión transcurridos desde la generación de la última muestra vigente.

| Referencia     | Lectura                                                                              |
| -------------- | ------------------------------------------------------------------------------------ |
| Anfitrión      | Hora civil de consulta del estado.                                                   |
| Simulación     | Reloj de misión y segundos desde la época T+0.                                       |
| Generación     | Instante SIM de creación de la muestra. Es el eje de comparación.                    |
| Recepción SIM  | Entrega del enlace simulado. Una demora separa esta hora de la generación.           |
| Registro civil | Hora del anfitrión al registrar esa entrega. Sirve para cruzar evidencias de tierra. |

1. En **TM / TC → Intervalo de generación** ingresá ambos extremos en UTC con fecha. Pulsá **Examinar recepciones**. Guardá ciclo, primera y última entrega, recuento de recepciones, secuencias distintas y ausencias entre extremos. Un intervalo vacío tampoco demuestra por sí solo cuándo comenzó la interrupción.
2. Abrí **Open MCT · estado** o **Recepciones**. El conductor queda en modo fijo. En las tablas cotejá generación, TM, recepción y calidad. Las curvas usan puntos sin unir a través de huecos. Una secuencia repetida se representa una sola vez en las curvas. Se excluyen valores inválidos y secuencias en conflicto. Las tablas conservan las entregas. Una reentrega puede aumentar el total sin cambiar el número de TM vigente.
3. Abrí **Yamcs · paquetes** para revisar el mismo rango. Refrescá la lista de paquetes con la flecha circular y abrí una fila para inspeccionar sus parámetros. **Yamcs · sonda A** abre la curva térmica. SOCL incluye ambos extremos. Los enlaces a Yamcs agregan 1 ms al límite superior para conservar la muestra final. Contrastá generación y secuencia. El reloj que muestra un procesador y el registro civil del anfitrión son referencias distintas. Consultá [tiempos en Yamcs](https://docs.yamcs.org/yamcs-server-manual/general/time/) y [consulta de paquetes y parámetros](https://docs.yamcs.org/yamcs-server-manual/web-interface/telemetry/).
4. Desde Open MCT, ajustá los límites en el conductor inferior. **Contrastar intervalo en SOCL** completa los campos con esos extremos y el ciclo. El botón **Yamcs** abre el archivo de paquetes en ese rango. Si cambió la misión, volvé a seleccionar el intervalo. Yamcs consulta la instancia abierta en ese momento.

La vista en vivo de ingeniería conserva hasta 2.048 entregas en memoria. Los intervalos anteriores se recuperan del archivo del ciclo, hasta 12.000 recepciones por consulta. Si aparece **Rango recortado**, dividí el período. **Verificar lote local** es una comprobación adicional del perfil de ingeniería. Para comprobar la distribución continua, usá la secuencia, los paquetes y los pendientes de **Yamcs persistente**.

### Espacios de trabajo de Open MCT

| Vista del árbol ÑANDÚ-1                     | Decisión que permite preparar                                                                                                                                                                                                                             |
| ------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GENERAL` y `FDIR`                          | Cruzar carga, temperatura, error de apuntamiento y alarmas.                                                                                                                                                                                               |
| `EPS`, `TCS` y `ACT`                        | Contrastar generación, carga, potencia neta, sondas, orden y consumo de calefacción.                                                                                                                                                                      |
| `ADCS` y `OBC`                              | Confirmar orientación, procesamiento y memoria.                                                                                                                                                                                                           |
| `COMMS` y `PAYLOAD`                         | Comparar calidad, pérdidas, productos capturados, pendientes y entregados.                                                                                                                                                                                |
| `DINAMICA`                                  | Revisar latitud, longitud, elevación e iluminación calculadas en tierra para generaciones recibidas. Al faltar geometría histórica quedan huecos. Estos cuatro canales auxiliares no alteran los 138 parámetros de vuelo.                                 |
| **Planificación · ventanas y reservas**     | Contrastar los contactos geométricos de COR, USH y CAN, sombras y órdenes del ciclo. Acercá el rango para ver actividades cortas. Verificá disponibilidad real en **Estaciones** y las órdenes canceladas, rechazadas o vencidas en la cola de Meridiano. |
| `RECURSOS`, **Ejecución** y **Recepciones** | Verificar energía y capacidad observadas, secuencias, efectos del mando y entregas individuales.                                                                                                                                                          |

El indicador superior y la franja UTC muestran la última lectura de la fuente, incluso al examinar un rango histórico. Para fechar un punto previo, usá su fila o cursor. Pasá el puntero sobre una hora de la franja para ver la fecha completa. El proveedor utiliza la [API de telemetría y tiempo de NASA Open MCT](https://github.com/nasa/openmct/blob/master/API.md) y la [vista nativa de planificación](https://github.com/nasa/openmct/blob/v4.3.1/src/plugins/plan/README.md).

## Resolver una degradación

| Señal                                    | Acción y comprobación                                                                                                                                                                                                                                                |
| ---------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| LOS previsto                             | Confirmá siguiente AOS y cobertura. Una TM de más de 15 s aparece como antigua. El aumento de edad fuera de pase es esperable.                                                                                                                                       |
| Sin estación utilizable                  | Verificá en **Estaciones** disponibilidad, selección y mantenimiento. Revisá FL-05. Coordiná un sitio alternativo y validá de nuevo los tiempos de la actividad.                                                                                                     |
| Falta TM durante contacto                | Anotá la última secuencia y las horas. Contrastá **Tierra**, la sonda Zabbix y el enlace. Coordiná con Ingeniería. Tras la intervención exigí una muestra nueva en contacto, avance de Yamcs y una lectura reciente en Open MCT. Conservá los huecos como evidencia. |
| Meridiano recibe y Yamcs queda desfasado | Compará **Paquetes en Yamcs / por distribuir** con las entregas de Meridiano. Revisá el servicio de archivo y esperá que se vacíe la cola. Una TM repetida puede mantener la misma secuencia.                                                                        |
| Valor incompatible o demora              | Compará ambas sondas y canales independientes en el mismo intervalo. Revisá calidad, edad y entregas repetidas antes de intervenir. En el procedimiento dejá una hipótesis y una medida que permita refutarla.                                                       |
| Alerta de seguridad                      | En **Seguridad**, registrá regla, nivel, hora y ámbito. Compará con la acción autorizada y el impacto. Derivá a Seguridad la intervención en la cuenta o terminal de ejercicio. Verificá el efecto sobre el acceso y el servicio antes de cerrar.                    |
| Sin actualización del centro             | Tratá la pantalla como una lectura retenida. Recuperá la sesión o el servicio y cotejá la revisión antes de confirmar otra acción.                                                                                                                                   |

## Relevo y cierre

En **Bitácora**, registrá la decisión y abrí un expediente de misión, técnico o de seguridad cuando corresponda. Usá referencias a la orden, procedimiento o alarma, horas y secuencias. Excluí claves, códigos de segundo factor y datos personales.

1. En **Relevo**, verificá restricciones, órdenes pendientes, procedimientos, casos y productos. Consigná también la situación terrestre, último paquete observado en Yamcs, intervalo revisado, responsable y condición para reanudar. Generá el informe y conservá una copia privada en G si corresponde.
2. El equipo entrante contrasta ciclo, última TM, revisión, estado de servicios y próximas ventanas. Si algo cambió desde el parte, incorporá la diferencia en Bitácora.
3. Cerrá tu sesión con **Salir** y verificá la salida de las otras herramientas. Entregar el turno conserva la práctica. Sólo Instructor finaliza y califica.
4. Si se decidió apagar el centro normal, el responsable usa `.\scripts\Centro7.cmd detener` y espera la salida. Para el aula interactiva, Ingeniería cierra con `salir` desde su propia terminal. Registrá primero la evidencia del entorno efímero.

## Comprobación aislada de la interfaz

En el entorno de desarrollo preparado, ejecutá desde la raíz de G con el navegador local de pruebas disponible.

```powershell
$env:TEMP = $env:TMP = "$PWD\.local\tmp"
$env:OPENBLAS_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_puesto7.py
.\.venv\Scripts\python.exe -B -c "import sys;sys.path.insert(0,'tests');import test_puesto7 as p;p.navegador()"
```

El [recorrido de navegador](../../tests/test_puesto7.py) abre un puerto efímero local y un ciclo privado. Usa el simulador, el lector de archivo y Open MCT del proyecto. Sustituye identidad y sondas externas por dobles de prueba, limita el anillo a 20 entregas para exigir consulta histórica y bloquea peticiones hacia otros orígenes. Guarda capturas en `.local\etapa7\puesto`. Este ensayo sirve para reproducir la interfaz. La aceptación operacional requiere las aplicaciones reales participando en el mismo turno.
