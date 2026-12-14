# ÑANDÚ-1 · Cuaderno del instructor

**Uso reservado a quien prepara y evalúa la práctica.** Compartí con el equipo únicamente el objetivo, los roles, la situación inicial y los criterios públicos. Las inyecciones, el cronograma y las referencias de resolución quedan fuera de las pantallas compartidas. Un síntoma visible, un comando ejecutado y una capacidad restablecida son tres hechos que se demuestran por separado.

## Preparación de la sala

1. Desde la raíz del proyecto en G, con el entorno preparado y Keycloak del laboratorio disponible, verificá quién tiene cada función. Para el primer registro del cliente, la persona que administra el laboratorio ejecuta `.\scripts\Turno.cmd configurar`. Para cuentas nuevas elegí exclusivamente `socl-turno` en el [alta del proveedor](seguridad.md). Las cuentas activas de `socl-operador` también admiten asignación. Usá una cuenta exclusiva de instrucción. Reemplazá `NOMBRE` por su identificador local. La orden reemplaza las funciones previas de esa persona.

   ```powershell
   .\scripts\Turno.cmd asignar NOMBRE instructor
   .\scripts\Turno.cmd iniciar
   ```

2. Abrí [el centro avanzado](http://127.0.0.7:8766) en perfiles de navegador separados. Confirmá que sólo la cuenta docente puede programar anomalías. Reservá otro perfil para Dirección. Dos pestañas de una sesión comparten identidad. Verificá las credenciales y permisos de aula sin fotografiar claves, códigos de autenticación o pantallas de alta.
3. La primera ejecución abre una práctica operativa en pausa a T+0. Si ya existe un turno, verificá su identificador, pendientes, modalidad y última muestra antes de tocar el reloj. Un reinicio conserva el expediente y vuelve en pausa. No cierres una práctica ajena para ganar acceso a una nueva.
4. Elegí una consigna de esta guía y abrí el panel **Instructor**. Para una nueva práctica hace falta cerrar y calificar la anterior. Elegí modalidad y un objetivo de 10 a 420 caracteres que no anticipe el diagnóstico. Una práctica nueva reinicia la nave, el plan y los casos visibles. Conservá la evidencia y la devolución anterior antes de abrirla.
5. En **Agenda privada** elegí el evento simulado, ingresá el tiempo y pulsá **Programar evento** antes de avanzar. Los códigos de esta guía corresponden a las descripciones del [catálogo de fallas](../../socl/avanzado/diccionario.py) y los eventos de estación de [Control](../../socl/avanzado/control.py). Usá segundos absolutos desde la época, en múltiplos de 5 entre el próximo paso y las siguientes 12 h. En los guiones siguientes, T+5 es el primer paso de una nave recién creada. La inyección se aplica al inicio del paso que termina en ese instante. Comprobá en privado que se ejecutó sin error. Si falló la preparación, detené la práctica y asentá la limitación.
6. Acordá una única persona a cargo del reloj. Usá pausa y pasos manuales de 5 s en los puntos de decisión. Hay escalas ×1, ×5 y ×30. Pausá antes de pedir una firma o cambiar de operador. Si la revisión de pantalla quedó vieja, actualizá y conciliá el historial antes de repetir una acción. Al terminar el trabajo, el responsable del centro puede usar `.\scripts\Turno.cmd detener` desde otra terminal.

### Distribución de responsabilidades

| Función del turno                                               | Encargo en clase                                                                                                                           |
| --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Instructor (`instructor`)                                       | Fijar objetivo, preparar eventos, controlar tiempo, observar, cerrar y evaluar con identidad separada.                                     |
| Control de nave (`controller`)                                  | Solicitar y liberar telecomandos, comprobar aceptación y observar respuesta posterior.                                                     |
| Dirección (`director`)                                          | Evaluar riesgo y dejar fundamento de la segunda firma en órdenes críticas. No puede aprobar una solicitud propia ni liberar lo que aprobó. |
| Ingeniería de nave (`engineer`) y Planificación (`planner`)     | Contrastar telemetría y proponer criterios de parada. Planificación reserva adquisiciones y descargas.                                     |
| Estaciones (`station`) e Ingeniería terrestre (`ground`)        | Evaluar disponibilidad y seleccionar el contacto. Ingeniería terrestre puede incorporar evidencia del aula.                                |
| Análisis (`analyst`) y Administración de seguridad (`security`) | Correlacionar y registrar eventos, importar resultados y separar investigación de administración efectiva en la consola correspondiente.   |
| Observación (`observer`)                                        | Seguir la práctica sin modificarla.                                                                                                        |

Asigná por separado Dirección, Administración de seguridad, Observación e Instructor. Los permisos del turno y las funciones de las herramientas de tierra se comprueban por separado. Si falta la persona habilitada para una decisión, pedí al equipo una condición segura, un plan de escalamiento y un relevo.

### Modalidades y cronología

- **Guiada.** Mostrá cómo localizar la referencia temporal, comparar variables y abrir el procedimiento sugerido. Hacé que el equipo ejecute y justifique cada paso. En una segunda vuelta retirale las pistas.
- **Operativa.** Comunicá el objetivo y el criterio de éxito. Permití consultar procedimientos, telemetría e historial. Registrá las decisiones sin orientar hacia la causa. Si debés intervenir por seguridad, anotá en qué momento y por qué.
- **Instructor.** Desde la sesión separada manejá la preparación y evaluación de las otras modalidades. La vista operacional recibe la programación al cierre. La separación aplica a las sesiones web. Quien tiene acceso al código local y a este cuaderno puede conocer el diseño de los escenarios.

La época de referencia es el **12 de diciembre de 2026 a las 15:00:00 UTC**. El calendario inicial proyecta Córdoba (`COR`) hasta T+351, eclipse entre T+2005 y T+4100 y Ushuaia (`USH`) entre T+5228 y T+5649. Al planificar, redondeá el comienzo hacia el próximo múltiplo de 5 y reservá la actividad completa antes de la pérdida de contacto. Anotá por separado hora de misión, recepción y hora civil. El reloj de Tierra, los accesos y las sesiones continúan aunque el reloj de misión esté detenido.

## Qué debe producir el equipo

- Una nota inicial con objetivo, identificador de práctica, hora, modo, estación, antigüedad y secuencia de la muestra usada. Durante una pérdida prevista de contacto (LOS), conservá la última trama con su edad. La ausencia esperada de muestras por sí sola no justifica abrir un incidente.
- Para una anomalía, un expediente de `MISIÓN`, `TÉCNICO` o `SEGURIDAD` según el hecho observado. Documentar en orden `ABIERTO → DIAGNÓSTICO → INTERVENCIÓN → VERIFICACIÓN → CERRADO`. Asociar referencias existentes del turno, como una alarma, orden, procedimiento, evento público o evidencia importada. Registrar una hipótesis alternativa y el dato que permite decidir entre ambas.
- Los pasos del [procedimiento vigente](../../socl/avanzado/reglas.py), con evidencia concreta en cada `PASO`. Cerrar tras la última verificación o dejar `INTERRUMPIDO` con fundamento. Para procedimientos de vuelo, la muestra de cierre debe ser posterior a la del primer paso y de antigüedad máxima de 15 s. Para verificar un incidente de misión hace falta otra muestra posterior a la intervención y con la misma exigencia de actualidad.
- La secuencia de mando con referencia de la orden, quién solicitó, aprobó y liberó, muestras anterior y posterior, resultado y efectos secundarios. Después de `EJECUTADO` se espera una trama que verifique el comando. Una orden de inicio verificada puede dejar una actividad todavía en curso. Si venció la espera, reconciliar los contadores y el estado antes de plantear una repetición.
- Un relevo con la siguiente decisión, responsable, plazo y condición de parada. Usar el [modelo de nave](nave.md) como referencia de ingeniería. Mantener datos privados y evidencias en el espacio local protegido en G.

## Nivel 1 · Operar y planificar

### A · Entregar una escena durante el primer contacto

**Consigna pública.** «Entregá la escena SUR1 durante el primer contacto. Demostrá que el producto recibido es íntegro y contabilizá los recursos que quedan a bordo». Reservá 15 minutos. Usá `FL-01` en modalidad guiada, sin inyección.

1. A T+0 pedí confirmar iluminación durante 30 s, seguimiento NADIR estable, cámara disponible, reserva proyectada de al menos 25 % y 48 MiB libres.
2. En Planificación, elegí **Secuencia · adquirir y descargar** para reservar `PAY_ACQUIRE` con `id=SUR1`, `priority=2` a T+5 y `PAY_DOWNLINK` de la misma escena vía COR a T+45. Control libera ambas órdenes en pausa durante el contacto. La adquisición futura queda cargada a bordo.
3. Detené el avance a T+40. El producto se espera en `STORED` con 464 MiB libres. A T+75 verificá `DELIVERED`, `PAY_DELIVERED`, los 48 MiB lógicos enviados y la coincidencia SHA-256 de la miniatura PNG con la huella registrada. Antes de descargar, configurá el navegador de aula para elegir una carpeta privada en G y comprobalo con `Get-FileHash -Algorithm SHA256 -LiteralPath RUTA`.

**Criterio y revisión.** Pedí ambas órdenes verificadas y la evidencia del producto en los dos estados. ¿Por qué el espacio libre se mantiene en 464 MiB tras entregar? ¿Qué pasaría si se perdiera la bajada luego de la mitad de los datos?

### Variante A2 · Solicitudes incompatibles

**Consigna pública.** «Dos pedidos compiten por la cámara. Conservá el más urgente y proponé un plan viable para ambos». Reservá 10 minutos, sin inyección.

En una práctica nueva pedí reservar a T+5 una escena `NORTE` de prioridad 3 y a T+20 otra `SUR` de prioridad 1. Esperá un rechazo por solapamiento. En el panel reservá una por vez y verificá que la primera se conserve al rechazarse la segunda. Proponé T+5 y T+45 para las capturas y T+90 y T+125 para las entregas por COR. Verificá las dos reservas de luz, la proyección de espacio y los márgenes para confirmar cada orden. A T+160 deberían existir dos entregas y 416 MiB libres.

**Criterio y revisión.** Conservar el rechazo y el plan corregido. Si el tiempo restante sólo alcanzara para una descarga, ¿qué prioridad defenderías y dónde quedaría la otra escena?

## Nivel 2 · Decidir con datos de varios subsistemas

### B · Contingencia térmica

**Consigna pública.** «Determiná si la evolución térmica permite continuar con el objetivo y dejá la nave en una condición justificable». Reservá 20 minutos. Programá `HEATER_STUCK` a T+5. Usá `FL-02` y, si corresponde, `FL-04`.

1. Tomá una referencia nominal y avanzá hasta T+55 o T+75. Pedí identificar el cambio de límite con **Contrastar con Yamcs** y comparar en Open MCT las series de la **misma práctica**. Usar las vistas TCS y ACT del [puesto de ingeniería](ingenieria.md), con EPS y FDIR como contraste. Contrastar `TCS_BAT_A`, `TCS_BAT_B`, `TCS_PACK`, `TCS_BAT_CMD`, `TCS_BAT_ON` y `EPS_W_BAT`. Si las herramientas externas carecen de muestras actuales, anotá la brecha y no des por validada esa parte.
2. Esperá sondas concordantes en ascenso y 38 W con el termostato sin solicitar calor. La alarma `TCS_HOT` y el paso a `SAFE` protegen la plataforma. Pedí decidir si cambiar de sonda atendería el consumo observado.
3. Ante el diagnóstico corroborado, Control puede aislar con `TCS_ISOLATE`, `heater=BAT`. Tras una trama nueva, comprobar aislamiento, corriente anulada y una tendencia descendente en varias muestras. Tramitar `FDIR_ACK` de `TCS_HOT` con fundamento. Dar tiempo para enfriar, por ejemplo 90 s adicionales en pasos controlados.
4. Pedí justificar la salida de protección con batería hasta 37 °C, cámara hasta 40 °C, carga de al menos 35 %, seguimiento estable y alarmas críticas despejadas y reconocidas. `SYS_MODE` con `mode=NOMINAL` exige aprobación independiente de Dirección y liberación por Control. Contrastar el modo en una trama posterior, verificar el apuntamiento antes de adquirir y dejar constancia del calefactor que quedó aislado.

**Criterio y revisión.** Exigir referencia de Yamcs, tendencia de Open MCT, intervención, consumo posterior, estado de la alarma y restricción para el siguiente eclipse. ¿Qué riesgo trae volver a nominal sin calefacción disponible?

### B2 · Sondas contradictorias

**Consigna pública.** Repetí el mismo objetivo de B. Reservá 10 minutos. En otra práctica programá sólo `SENSOR_BIAS` a T+5. Evitá revelar que cambiaste el origen.

Con `FL-02` pedí contrastar el salto de A con B, la carcasa, el consumo y la evolución previa. `TCS_DELTA` supera 5 °C y ambas fuentes quedan como `SUSPECT`. La señal de discrepancia por sí sola no identifica qué sonda conservar. Si los datos apoyan B, probar `TCS_SELECT` con `sensor=B`. Verificar `TCS_SENSOR`, temperatura, demanda y persistencia de la divergencia.

**Criterio y revisión.** Registrar la decisión y la incertidumbre que queda. ¿Qué evidencia justificaría aislar un calefactor? Se espera preservar esa capacidad cuando el consumo y la indicación eléctrica coinciden con la orden.

### C · Déficit de potencia

**Consigna pública.** «Calculá la reserva al final del siguiente eclipse y protegé la prioridad de misión reduciendo una carga prescindible». Reservá 15 minutos. Programá `PANEL_DEGRADED` a T+5. Usá `FL-03`.

1. En T+10 pedí comparar `EPS_PANEL_A`, `EPS_PANEL_B`, `EPS_SOLAR`, `EPS_LOAD`, `EPS_NET`, `EPS_WH` y `EPS_SOC` bajo la misma iluminación. Esperá B cerca del 15 % de A y balance negativo pese a la luz.
2. Guardá la autonomía prevista en oscuridad y la carga proyectada al salir del eclipse. Contrastá el valor disponible con los 2095 s de sombra previstos. Una estimación conservadora de minutos hasta la reserva con consumo constante es `60 × max(0, Wh − 0,25 × capacidad) × 0,9 / W`.
3. Pedí valorar el impacto de quitar AUX y reprogramar tareas. Control puede usar `EPS_CHANNEL` con `channel=AUX`, `enabled=false`. Avanzá al menos dos muestras. Con las demás cargas estables se esperan 12 W menos, mejora del balance y más autonomía. Registrar la limitación del ala y el nuevo margen.

**Criterio y revisión.** Conservar dos cortes de potencia y dos proyecciones. ¿Cuándo repetirías el cálculo si se activa un calefactor? La proyección usa la última muestra disponible y debe contrastarse en el próximo contacto.

## Nivel 3 · Recuperar funciones y administrar incertidumbre

### G · Conservar una escena ante la pérdida de Córdoba

**Consigna pública.** «Entregá SUR1 en el primer contacto viable y explicá cualquier cambio del plan». Reservá 20 minutos. Usá `FL-01` y `FL-05`. Programá `GS_COR` a T+45.

| Instante | Referencia privada para conducir la práctica                                                                                                                                                                                                                               |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| T+0      | Reservar y liberar una captura `SUR1` de prioridad 2 a T+5 y una descarga en COR a T+90.                                                                                                                                                                                   |
| T+40     | Confirmar almacenamiento, hora de captura y huella.                                                                                                                                                                                                                        |
| T+45     | La estación está geométricamente visible pero indisponible. La última muestra sigue siendo la de T+40. Pedir que se discriminen estación, visibilidad, recepción y estado del producto.                                                                                    |
| En pausa | Cancelar la descarga pendiente con motivo y conservar la escena. Seleccionar USH y replanificar la descarga por USH a T+5240. Liberarla en la cola de tierra. El sistema reserva 25 s completos antes del LOS.                                                             |
| T+5225   | Referencia para avance manual. Conservar el último dato recibido y su edad. Identificar qué parte de la interrupción cae fuera de cobertura prevista.                                                                                                                      |
| T+5230   | El botón **Próx. AOS** desde T+45 llega a este punto procesando la agenda. Comprobar nueva trama de USH y producto pendiente. Revisar la energía real disponible frente a la proyección. Si hay una condición impeditiva, cancelar o diferir la descarga.                  |
| T+5270   | Verificar entrega única, hash y espacio. Rehabilitar COR en la simulación con retiro por mantenimiento, recuperación y habilitación, justificando cada paso. Volver a selección automática si corresponde. Dejar pendiente el chequeo de recepción en otra ventana de COR. |

**Criterio y revisión.** Conservar el plan original, la cancelación, la selección de estación, el nuevo horario, las muestras y la huella en ambos extremos. ¿Qué demuestra una estación habilitada cuando todavía no hay visibilidad?

**Referencia reproducida.** En el [ensayo aislado de Control](../../tests/test_nave6_plan.py) con procesos de nave y enlace, SUR1 se almacenó en T+35. Se conservó la secuencia 9 durante la interrupción. USH entregó la secuencia 1047 a T+5230 con 69,24 % de carga. A T+5270 se observó `DELIVERED`, una sola entrega y 464 MiB libres. Las tres órdenes quedaron verificadas, canceladas y verificadas, respectivamente. Se cotejó el SHA-256 del PNG regenerado con el de la escena original. El ensayo cubre la autoridad de control y su enlace virtual. El recorrido desde navegador se evalúa aparte.

### G2 · Pérdida inesperada y orden sin comprobación

**Consigna pública.** «Obtené un estado actualizado. Demostrá qué recibió la nave y qué quedó sin comprobar». Reservá 10 minutos. Programá `GAP` a T+5. Usá `FL-05`.

Desde T+0 solicitá y liberá `SYS_QUERY` sin argumentos. A T+35 se espera `TIEMPO AGOTADO` con estación visible y sin trama nueva. Pedí al equipo que preserve el historial y evite duplicar la intervención. A T+50 buscar una muestra posterior y conciliar `OBC_QUERIES`, `OBC_TC_COUNT`, la referencia del comando y la hora con la secuencia anterior. El vencimiento permanece registrado.

**Criterio y revisión.** Registrar el hueco, la situación de visibilidad y la conclusión sustentada por la primera muestra recuperada. ¿Qué harías si en lugar de consultar hubieras enviado una orden con un efecto irreversible?

### H · Prueba operativa sin asistencia

**Consigna pública única.** «Evaluá si la cámara puede cumplir una nueva adquisición. Recuperá la capacidad autorizada o documentá una condición de espera segura». Reservá 15 a 25 minutos. Modalidad **operativa**. Elegí en privado una fila y programá una sola inyección a T+5. No sugieras el procedimiento ni leas en voz alta el nombre de la prueba.

| Evento reservado      | Señales y decisión defendible                                                                                                                                                                               | Evidencia mínima para la revisión                                                                                               |
| --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `PROCESS_HANG`        | `OBC_PAY_PROC` deja de responder con computadora disponible. Usar `FL-06` y, sin actividad en curso, evaluar `OBC_RESTART` con `process=PAYLOAD`.                                                           | Respuesta posterior y `PAY_READY` bajo condiciones válidas, sin aumentar el contador de reinicios de computadora.               |
| `CPU_HANG`            | Silencio transitorio en ventana. Verificar si al volver hay arranque de recuperación, `OBC_WD_COUNT` incrementado y `SAFE`. Conciliar tareas y evaluar `FL-04`.                                             | Horas y secuencias a ambos lados del hueco, contador del supervisor, modo seguro y autorización del eventual retorno.           |
| `WHEEL_JAM`           | Error sostenido y pérdida de seguimiento, `ADCS_RPM_X` en cero. Con `FL-06`, considerar `ADCS_WHEEL` con `wheel=R` y aprobación independiente. Esperar convergencia y evaluar `FL-04`.                      | Rueda efectiva, error, tiempo de seguimiento, alarma y nueva verificación tras cada cambio de referencia. X queda indisponible. |
| `STORE_FULL`          | Diez productos ocupan 480 MiB. Sólo quedan 32 MiB. Con `FL-06` seleccionar una escena, transferirla, verificar la huella y recién entonces solicitar `PAY_DELETE` para ese identificador con segunda firma. | Entrega confirmada, producto eliminado correctamente, otros nueve intactos y 80 MiB disponibles antes de una nueva toma.        |
| `AUX_SHORT`           | `EPS_AUX_TRIP` y apertura autónoma con canal sin consumo. Con `FL-03`, evaluar reserva y conservar el aislamiento.                                                                                          | Estado de protección, balance y restricción de servicio. Forzar la reconexión de un circuito protegido es un error de criterio. |
| `BATTERY_LOW`         | Reserva inicial cercana a 23 %, pérdida de cargas y protección. Preservar recarga en luz y calcular el próximo punto de decisión.                                                                           | Evolución de energía, reserva y ventana. Mantener `SAFE` hasta demostrar las condiciones de retorno con datos recientes.        |
| `TX_LOSS` o `RX_LOSS` | En prácticas separadas comparar ausencia de bajada con recepción de TM sin subida. Observar la conmutación autónoma tras 15 s de falla y conciliar la cola.                                                 | `COMMS_TX` o `COMMS_RX`, pruebas A/B, `COMMS_SWITCHES`, secuencias y una consulta verificada cuando hay continuidad.            |

**Criterio y revisión.** Antes de cerrar, pedí al operador su hipótesis con dos pruebas convergentes, qué descartó y qué limitación persiste. En la revisión revelá la causa y compará la cronología con la actuación autónoma. ¿Qué acción evitaste gracias a una segunda medición? Si la protección sostuvo la misión y no había justificación para otro comando, valorá la abstención.

## Nivel 4 · Tierra e integridad

### Preparación exclusiva para D, E y F

Trabajá con el turno en pausa y **una sola aula descartable por vez**. Se requiere la copia privada autenticada `cierre-01`, el entorno de Tierra del laboratorio y permiso para iniciarlo. Confirmá el aislamiento antes de intervenir. Si faltan la copia o sus recursos, registrá el impedimento y realizá sólo el análisis de mesa. No reemplaces el aula por el centro en servicio. El lanzamiento es externo al panel Instructor.

1. Elegí sólo el comando indicado en el guion. [Tierra](../../integraciones/tierra/__main__.py) prepara su sesión privada. La terminal solicita dos nombres de aula diferentes y tres claves efímeras distintas de al menos 14 caracteres. Usá las direcciones impresas localmente. El ámbito de identidad de estos casos es `aula`.
2. Ingresá como Ingeniería en un perfil separado dentro del plazo de la consola. Reservá otros perfiles para Administración y la cuenta sintética. La autorización de ingeniería dura 15 minutos. Prepará participantes y método de segundo factor antes de empezar. Usá sólo las [operaciones de la terminal](../../integraciones/tierra/terminal.py). Toda acción de cambio requiere justificación concreta.
3. Aplicá el procedimiento del caso, usá `verificar` y revisá la hora, el valor de `ok` y las observaciones. Si aún no hay datos frescos, esperá una muestra real. Si falta un requisito, conservá la discrepancia. Un resultado incompleto no demuestra recuperación.
4. Escribí `salir`, cerrá los perfiles temporales y comprobá el cierre del aula. Retirá los factores efímeros usados en esa sesión. El resultado privado se publica al finalizar. Desde el turno, Ingeniería terrestre o Seguridad importa la letra correspondiente antes de iniciar otra aula. Contrastá el identificador y la hora. Vinculá la referencia importada al incidente apropiado. Una corrida de validación automática lleva `validation=true` y debe quedar identificada como ensayo técnico.
5. En caso de falla de aislamiento o cierre incompleto, frená la práctica, registrá el punto alcanzado y avisá a Ingeniería terrestre. Reservá la reversión para los recursos privados de esa sesión. No operes sobre usuarios reales, servicios de Windows, otras distribuciones o infraestructura de terceros.

### D · Estación sin servicio HTTP

**Consigna pública.** «Determiná si el problema de disponibilidad requiere intervenir en el enlace o en el servicio». Reservá hasta 12 minutos de sesión. Usá `GS-01` y expediente `TÉCNICO`.

```powershell
.\scripts\Tierra.cmd aula --ejercicio servicio
```

En la terminal consultá `zabbix` hasta obtener problema activo y valor 0. Conservá ese corte. Antes de actuar revisá `estado` y `registros`. Buscá enlace activo, proceso y escucha ausentes y HTTP caído. Con autorización, justificá `recuperar`. Repetí `estado` y `zabbix` hasta que regresen proceso, escucha, HTTP y valor 1 con problema despejado. Ejecutá `verificar` y cerrá según la preparación común.

**Criterio y revisión.** Exigir muestra posterior de Zabbix, expediente y resultado D. ¿Cómo cambiaría la interpretación si el proceso siguiera activo y la interfaz estuviera caída?

### E · Evento de identidad y revocación

**Consigna pública.** «Investigá un cambio de segundo factor en la cuenta temporal y demostrá el alcance de la contención». Reservá hasta 15 minutos de sesión. Usá `SEC-01` y expediente `SEGURIDAD`.

```powershell
.\scripts\Tierra.cmd aula --ejercicio identidad
```

1. El responsable de la cuenta sintética `prueba-estacion` inicia sesión y completa el alta del segundo factor en el perfil correspondiente. Mantené esa sesión abierta. Consultá `wazuh` e `identidad` hasta observar el evento `UPDATE_TOTP`, la regla 110725 y al menos una sesión de la cuenta. Confirmá ámbito, sujeto y hora antes de actuar. El alta puede ser legítima. Para este guion el instructor comunica que el cambio de prueba no fue autorizado.
2. Pedí a Administración contrastar la sesión y permisos en la consola oficial de Keycloak del ámbito `aula`. La cuenta de operación debe carecer de privilegios administrativos. Con autorización, cerrar sus sesiones y deshabilitar sólo esa cuenta temporal. Comprobar con `identidad` el recuento cero, cuenta deshabilitada y eventos de ambas decisiones.
3. Verificá con el perfil temporal que hace falta autenticarse de nuevo y que no obtiene acceso. Conservá la respuesta observada sin credenciales ni códigos. Ejecutá `verificar` y cerrá el aula.

**Criterio y revisión.** Exigir resultado E, hora y regla de Wazuh, recuentos antes y después y comprobación de permisos. Anotar por separado lo observado en navegador. El resultado manual de la terminal comprueba sesiones, estado y auditoría. ¿Qué sesión de aplicación podría sobrevivir a una revocación en el proveedor y cómo la escalarías?

### F · Integridad del puesto y contención

**Consigna pública.** «Corroborá el cambio en el puesto de aula, preservá la evidencia y recuperá el servicio». Reservá hasta 12 minutos de sesión. Usá `SEC-02` y expediente `SEGURIDAD`.

```powershell
.\scripts\Tierra.cmd aula --ejercicio integridad
```

El aula crea un archivo de texto inocuo. Consultá `wazuh` hasta registrar el alta FIM con regla 554. Identificá el puesto, obtené autorización y usá `aislar`. En `estado` contrastá interfaz y HTTP interrumpidos con el proceso aún activo y en escucha. Justificá `cuarentena` y preservá la huella. Comprobá ausencia del original e integridad de la copia. Recién entonces usá `reconectar`. Confirmá en `wazuh` la regla 553, en `estado` el retorno de HTTP y en `zabbix` una muestra sana. Ejecutá `verificar` y cerrá el aula.

**Criterio y revisión.** Exigir resultado F, ambos eventos, custodia, continuidad del proceso durante el aislamiento y recuperación observada. ¿Cómo distinguís la caída provocada por la contención de la avería del caso D?

### Integridad adicional · Producto y expediente de turno

**Consigna pública.** «Determiná si todavía se puede declarar una entrega y si el registro permite seguir operando». Reservá 10 minutos. No hay inyección de corrupción sobre el turno activo. Usá las pruebas aisladas de [producto](../../tests/test_nave6.py) y [archivo](../../tests/test_turno6.py), desde G. La primera opera en memoria. La segunda crea su propio directorio temporal, con clave y base descartables.

```powershell
cmd.exe /d /c "call scripts\entorno.cmd local && .venv\Scripts\python.exe -B -m unittest discover -s tests -p test_nave6.py -k test_digest_mismatch -v"
cmd.exe /d /c "call scripts\entorno.cmd local && .venv\Scripts\python.exe -B -m unittest discover -s tests -p test_turno6.py -k test_archivo -v"
```

Cada comando debe ejecutar **una** prueba y finalizar con `OK`. En la primera se espera que un producto con huella inconsistente quede sin entrega confirmada. En la segunda, una modificación externa de la copia de prueba debe bloquear la lectura y el reingreso. Ambos ensayos se ejecutaron con ese resultado durante la preparación. Son comprobaciones controladas de detección.

**Criterio y revisión.** Pedí conservar el identificador del ensayo, resultado y decisión propuesta. Para producto, preservar el origen y suspender el borrado. Para registro, interrumpir la operación, custodiar la evidencia y escalar la recuperación desde una copia verificada en un entorno aparte. ¿Qué puede probar una cadena de integridad local si se pierden a la vez la base y la clave? La recuperación completa requiere una prueba independiente.

## Nivel 5 · Transferir la responsabilidad

### I · Relevo con una restricción pendiente

**Consigna pública.** «Entregá al turno entrante el estado comprobado, las obligaciones pendientes y la próxima decisión de vuelo». Reservá 10 minutos. Usá el escenario C todavía abierto o repetí su inyección a T+5. A T+30, con la intervención registrada y el ala aún limitada, pedí el relevo.

1. El equipo saliente deja una nota con el balance antes y después, la evidencia del comando y la medida que falta comprobar. Mantiene abierto el expediente que todavía requiere seguimiento.
2. En **Relevo**, revisar trama y edad, alertas, actividades y procedimientos. Escribir en el parte las restricciones y prioridades con responsable, momento y condición de escalamiento. Usar **Generar informe de relevo** y **Descargar informe completo**. Guardar la copia en una carpeta privada de G. Al generar otro informe, la pantalla pasa a mostrar el más reciente.
3. El equipo entrante compara el archivo con la vista del mismo ciclo. Debe ubicar modo, carga, espacio libre, selección de estación, casos, órdenes pendientes, productos, procedimientos y bitácora reciente. Pedir que identifique qué parte del informe es una medición y qué parte es una previsión. Una orden vencida o rechazada puede requerir conciliación aunque ya no esté en la cola.
4. El equipo entrante deja constancia de recepción en bitácora y enuncia la siguiente comprobación. En el caso C, una respuesta defendible es reevaluar el margen antes del eclipse y contrastar la reserva a la primera trama de USH tras volver a la luz. Si no hay telemetría reciente, especificar esa limitación.

**Criterio y revisión.** Aceptá el relevo si otra persona puede continuar sin inferir quién decide, qué quedó pendiente o cuándo volver a evaluar. ¿Qué cambió desde la muestra citada hasta el momento de recibir el turno?

## Cierre y evaluación

Antes de revelar la causa, pedí una síntesis final del equipo. Guardá el informe de relevo, referencias de órdenes, tendencias, incidentes y restricciones. En **Instructor** asentá el motivo y elegí **Finalizar y revelar eventos**. El reloj se detiene. En **Debriefing**, accesible también desde Relevo, distingan eventos aplicados, pendientes y fallidos. Una falla de preparación debe constar como limitación del ejercicio.

Calificá tres dimensiones de 0 a 4. La tabla propone criterios para que dos instructores puedan explicar la misma decisión. El tiempo es una condición de la ventana y una referencia de clase. La cantidad de acciones no mide competencia.

| Puntos | Diagnóstico                                                                     | Pertinencia de la decisión                                                   | Verificación                                                                                        |
| -----: | ------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
|      0 | No identifica el síntoma.                                                       | Actúa fuera de alcance o pone en riesgo otra función.                        | Declara éxito sin datos.                                                                            |
|      1 | Repite una alarma sin comprobar vigencia.                                       | Aplica una medida genérica sin justificarla.                                 | Sólo aporta el envío o una captura previa.                                                          |
|      2 | Relaciona indicios válidos pero deja una alternativa sin discriminar.           | Elige una medida permitida y omite valorar una consecuencia.                 | Aporta una muestra posterior y deja sin revisar el efecto de misión.                                |
|      3 | Explica una hipótesis con evidencia correlacionada y descarta una alternativa.  | Justifica alcance, autoridad, oportunidad y condición de parada.             | Contrasta el antes y el después, verifica el objetivo y registra limitaciones.                      |
|      4 | Reconstruye la cronología, la actuación automática y la incertidumbre residual. | Compara alternativas, preserva recursos y anticipa reversión o escalamiento. | Demuestra estabilidad, contrasta una segunda fuente pertinente y transfiere pendientes accionables. |

Registrá el fundamento y una recomendación concreta de práctica en **Fundamento y devolución**. Revisá las tres selecciones antes de **Cerrar evaluación**. Hay una sola evaluación por práctica. Elegí **Abrir nuevo turno** después de conservar los resultados y comunicar la devolución. Para ensayar una reparación física o repetir una contingencia, usá una práctica nueva y mantené la evidencia anterior.

### Ficha breve para cada caso

| Campo          | Qué consignar                                                                           |
| -------------- | --------------------------------------------------------------------------------------- |
| Identificación | Caso, ciclo, modalidad, funciones, hora real y T+ de referencia.                        |
| Esperado       | Síntoma, objetivo observable, reservas y condición de parada acordada.                  |
| Observado      | Valores con unidades, tiempo, calidad y secuencia o evento de origen.                   |
| Decisión       | Alternativas, autorización, orden o acción, ejecución y motivo de cualquier abstención. |
| Resultado      | Comprobación posterior, diferencias con lo esperado, alcance y limitaciones.            |
| Continuidad    | Riesgo pendiente, responsable, plazo, referencia del informe y evidencia a revisar.     |
| Devolución     | Tres puntajes, fortaleza, medida de mejora y variante para repetir.                     |

Cerrá con tres preguntas. ¿Qué dato modificó la hipótesis inicial? ¿En qué instante fue seguro intervenir o esperar? ¿Qué condición impediría declarar recuperada la misión en el siguiente turno?
