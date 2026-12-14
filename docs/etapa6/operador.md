# Turno avanzado · Manual del operador

**Puesto local** · [http://127.0.0.7:8766](http://127.0.0.7:8766) · ÑANDÚ-1 · Observación terrestre simulada

La primera práctica consiste en adquirir una escena, comprobar que quedó almacenada y entregarla íntegra durante un contacto. Para completarla necesitás **dos órdenes verificadas, un producto entregado y un relevo**. Todas las operaciones de nave, estaciones y radioenlace transcurren en la simulación.

Si recibís un turno en marcha, empezá por [aceptar el relevo](#recibir-el-turno). Los horarios del [recorrido nominal](#primera-escena-en-el-pase-de-córdoba) corresponden a una práctica nueva.

## Tomar el puesto

### Si el centro ya está abierto

1. Entrá al [turno avanzado](http://127.0.0.7:8766) y elegí **Ingresar con Keycloak**. Usá tu cuenta individual y completá el segundo factor cuando corresponda. Si la sesión ya estaba abierta, verificá igualmente tu nombre y funciones arriba a la derecha.
2. Confirmá el **Objetivo de turno** en **Misión**. Abajo figuran modalidad, identificador del ciclo y revisión `R`. Si aparece **VALIDACIÓN AISLADA**, estás viendo una corrida de pruebas. Comprobá con quien coordina la sala cuál corresponde a tu práctica.
3. Leé la barra de tiempo y coordiná quién maneja el reloj. Es compartido por todos los puestos. Antes de planificar, solicitar una orden o pedir una firma, seleccioná **Pausa** y esperá que se vea ese estado.
4. Si faltan permisos, consultá al responsable de la estación. Usá perfiles de navegador separados para identidades distintas. Abrir otra pestaña en el mismo perfil conserva la sesión.

### Si tenés a cargo la apertura

En una terminal de PowerShell desde el laboratorio ya instalado en G, verificá la disponibilidad de identidad.

```powershell
# Abrí PowerShell en la raíz del proyecto.
.\Centro.cmd estado identidad
```

Si el proveedor está detenido, el responsable lo inicia con `.\Centro.cmd iniciar identidad`. Para la primera preparación del turno, registra el cliente con `.\scripts\Turno.cmd configurar`. Consultá la [guía de identidad](../identidad/README.md) si hace falta activar una cuenta.

La asignación se hace fuera de la web, desde el usuario de Windows que custodia el laboratorio. El siguiente ejemplo habilita la práctica nominal para una persona ya autorizada. Reemplazá `NOMBRE` por su usuario activo del grupo exclusivo `socl-turno` o de `socl-operador`. Cada asignación reemplaza la lista completa de funciones de esa persona.

```powershell
.\scripts\Turno.cmd asignar NOMBRE controller planner
```

Con las funciones confirmadas, iniciá una sola instancia y dejá su terminal abierta.

```powershell
.\scripts\Turno.cmd iniciar
```

La primera apertura empieza en pausa en T+0. Un reinicio recupera el ciclo existente en pausa. Si figura **Cerrado**, la apertura de otra práctica corresponde a Instructor.

### Quién puede hacer qué

| Función                                                                      | Encargo                                                                                                     |
| ---------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| Control de nave · `controller`                                               | Reservar actividades, solicitar, liberar y cancelar órdenes. Controlar el reloj y comprobar los efectos.    |
| Planificación · `planner`                                                    | Reservar adquisiciones y descargas. Cancelar las solicitudes propias y coordinar su liberación con Control. |
| Dirección de misión · `director`                                             | Aprobar órdenes críticas con fundamento, cancelar pendientes y controlar el reloj.                          |
| Ingeniería de nave · `engineer`                                              | Comparar tendencias, documentar hipótesis y establecer criterios de verificación.                           |
| Estaciones · `station`                                                       | Evaluar las ventanas, elegir estación e intervenir sobre su disponibilidad simulada.                        |
| Ingeniería terrestre · `ground`                                              | Operar estaciones e incorporar evidencia de Tierra.                                                         |
| Análisis de seguridad · `analyst` y Administración de seguridad · `security` | Correlacionar hechos e incorporar evidencia de aula. Las consolas externas verifican sus propios permisos.  |
| Observación · `observer`                                                     | Consultar el turno en modo de lectura.                                                                      |
| Instructor · `instructor`                                                    | Coordinar el ejercicio y el reloj, finalizar la práctica y registrar su evaluación.                         |

Los equipos operativos pueden completar procedimientos, anotar decisiones, gestionar expedientes y generar relevos. Observación e Instructor quedan fuera de esas acciones. Dirección, Administración de seguridad, Observación e Instructor se asignan por separado.

Para un alumno nuevo, usá exclusivamente `socl-turno` con [función explícita](seguridad.md). Este grupo no da acceso al escenario anterior. `socl-observador` conserva acceso de lectura. Para `socl-operador`, en ausencia de asignación explícita se habilitan Control, Planificación, Estaciones e Ingeniería de nave. Confirmá siempre las funciones efectivas de la cabecera. El navegador envía las solicitudes a una única autoridad que controla permisos, revisión, tiempos y condiciones de vuelo.

## Orientarse en la consola

| Puesto                     | Qué consultar primero                                                                                                                                                                                        |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Misión**                 | Objetivo, modo, carga, balance, espacio, entregas y condiciones observadas. El mapa, la iluminación y los pases son cálculos de tierra.                                                                      |
| **Nave**                   | Entrá al subsistema y pulsá un identificador en **Canales de ingeniería** para ver unidad, origen, límites, vigencia y dependencias en **Diccionario**. Los canales numéricos admiten consulta de tendencia. |
| **Planificación**          | Cruzá la línea de tiempo, contactos y sombras con la **Proyección de energía**. Aquí se reservan actividades y se consulta el estado de los productos.                                                       |
| **Estaciones**             | Compará selección, seguimiento, disponibilidad, elevación, última recepción y reservas. Revisá **Estado del transporte**.                                                                                    |
| **TM / TC**                | Leé la telemetría (TM) recibida y el catálogo de telecomandos (TC). En **Calendario y cola**, pulsá el identificador de cada orden para ver la traza.                                                        |
| **Procedimientos**         | Elegí la ficha, revisá aplicación, límites, pasos, criterio de interrupción y escalamiento. El acceso a un TC abre su ficha de mando.                                                                        |
| **Tierra** y **Seguridad** | Consultá las consolas autorizadas y la evidencia del entorno de aula. Verificá el origen y la hora del resultado antes de incorporarlo.                                                                      |
| **Bitácora**               | Anotá decisiones y gestioná expedientes con sus referencias.                                                                                                                                                 |
| **Relevo**                 | Compará el estado actual con el último informe y entregá el parte al equipo siguiente.                                                                                                                       |

**Tiempo.** La barra muestra UTC de misión y T+ en horas, minutos y segundos. En los formularios, T+ se ingresa en **segundos absolutos desde el inicio**, en múltiplos de 5. Por ejemplo, T+00:01:15 se carga como `75`. La hora del anfitrión en el pie corresponde al registro civil. La pausa de misión no suspende el vencimiento de las sesiones.

**Avance.** Usá **+5 s** para tomar decisiones y **+60 s** cuando puedas procesar un minuto entero de agenda. Las escalas 1×, 5× y 30× hacen avanzar la simulación automáticamente. Para confirmar acciones desde la consola volvé a **Pausa** y revisá los horarios que quedaron en los formularios. **Próx. AOS** procesa las actividades intermedias hasta la próxima ventana compatible con la selección de estación. Revisá primero la cola.

**Contacto.** AOS indica el comienzo del contacto geométrico y LOS su fin. El umbral de elevación es 10°. Córdoba es `COR`, Ushuaia `USH` y Canarias `CAN`. Con `AUTO`, el seguimiento elige una estación visible y disponible. La reserva de una descarga puede quedar asignada a un sitio específico. Si usás selección fija, verificá que coincida con la orden.

**Vigencia.** La secuencia y la edad corresponden a la última trama recibida. Consultá en **TM / TC → Telemetría recibida** las marcas de generación, recepción simulada y registro civil. Si la trama supera los 15 s de antigüedad simulada, esperá una trama actual para verificar efectos. Revisá también la calidad. `SUSPECT` requiere contraste y `INVALID` impide usar el valor como prueba. Los datos pueden permanecer en pantalla durante una interrupción.

## Primera escena en el pase de Córdoba

Este recorrido usa una práctica nominal nueva, con el reloj detenido en **12 de diciembre de 2026, 15:00:00 UTC**, T+0. Asigná Planificación y Control o reuní ambas funciones en una cuenta autorizada. Si el turno ya avanzó, recalculá los tiempos desde el calendario vigente. No intentes retroceder el reloj.

### 1. Comprobar la oportunidad

En **Misión** confirmá `NOMINAL`, iluminación solar, contacto por COR y recepción actual. La referencia inicial es 76 % de carga y 512 MiB libres. El pase de COR termina a las 15:05:51 UTC, T+351.

En **Nave**, comprobá las condiciones de la toma.

| Pestaña     | Lecturas que sustentan la decisión                                       |
| ----------- | ------------------------------------------------------------------------ |
| **EPS**     | `EPS_PAY_ON` activo y carga suficiente para respetar el 25 % de reserva. |
| **ADCS**    | `ADCS_MODE` en `NADIR` y `ADCS_TRACK` afirmativo.                        |
| **OBC**     | `OBC_PAY_PROC` disponible y al menos 48 MiB en `OBC_FREE`.               |
| **PAYLOAD** | `PAY_STATE` en `IDLE` y `PAY_READY` afirmativo.                          |

En **Planificación** elegí **10 min** para ampliar el primer pase. Verificá 30 s continuos de luz para la toma y 25 s completos de contacto para la descarga. Comprobá la reserva durante el plan. **Mínimo 12 h** abarca un horizonte mayor y supone que se mantiene la carga observada. Si la previsión compromete la reserva más adelante, registrá cuándo se debe revisar el consumo.

Abrí **Procedimientos → FL-01 · Adquisición y entrega**. Leé los tres pasos. En **Evidencia del paso o motivo de interrupción**, anotá escena, ventana y margen observados. Elegí **PASO** y **Registrar evidencia**. Conservá la numeración de la trama. Si no podés continuar, documentá el impedimento y elegí **INTERRUMPIDO**. Un procedimiento interrumpido o cerrado ya no admite pasos en ese ciclo.

### 2. Reservar las dos actividades

En **Planificación → Reserva de carga útil**, completá estos campos mientras el reloj sigue en T+0.

| Campo                          | Valor                            |
| ------------------------------ | -------------------------------- |
| Actividad                      | Secuencia · adquirir y descargar |
| Producto                       | `IMG01`                          |
| Prioridad                      | `2`                              |
| Inicio T+ (s)                  | `5`                              |
| Estación de bajada             | `COR`                            |
| Bajada T+ (s) · para secuencia | `45`                             |

Pulsá **Validar y reservar** una vez. En **Calendario y cola** buscá `PAY_ACQUIRE` a T+5 y `PAY_DOWNLINK` a T+45, ambas con `IMG01`. La tabla muestra las solicitudes más recientes arriba. Abrí cada ID para corroborar argumentos y plazo. Si aparecen como **APROBADO**, todavía falta liberarlas.

El identificador comienza con una letra mayúscula y admite hasta 12 caracteres con letras mayúsculas, dígitos, guion y guion bajo. La prioridad de 1 a 3 sirve para que el equipo ordene sus entregas. El sistema conserva el orden de actividades que reservaste.

### 3. Liberar y comprobar la cola

Desde Control, pulsá **Liberar** primero en la adquisición y después en la descarga, todavía en pausa y con contacto. Esperá la respuesta de cada acción. La toma futura se transmite y queda temporizada a bordo. La descarga futura queda en la cola de tierra para transmitirse por la estación reservada. Revisá ambas trazas y el estado **EN COLA**.

Volvé a **FL-01** y registrá el segundo **PASO** con las dos referencias, horarios, sitio y estado de liberación. Si otra persona hizo la reserva, verificá que ambos puestos estén viendo el mismo ciclo y revisión antes de intervenir.

### 4. Observar la ejecución

Mantené el reloj en pausa y usá **+5 s** hasta cada punto. Las secuencias siguientes son referencias para un ciclo nominal continuo con TM inicial 1.

| Punto de control | Qué buscar                                                                                                                                |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| T+5 · 15:00:05   | La toma se ejecuta. La muestra de ese instante puede preceder a la orden.                                                                 |
| T+10 · TM 3      | Traza de adquisición **VERIFICADO** y `PAY_STATE` en `IMAGING`. La exposición sigue en curso.                                             |
| T+35 · TM 8      | En **Productos de observación**, `IMG01` en `STORED`. Una captura, 464 MiB libres y ninguna entrega. Anotá la muestra antes de continuar. |
| T+45 · 15:00:45  | Despacho de la descarga por COR.                                                                                                          |
| T+50 · TM 11     | Traza de descarga **VERIFICADO** y transferencia `SENDING`.                                                                               |
| T+70 · TM 15     | Se esperan 48 de 48 MiB enviados, `DELIVERED` y `PAY_DELIVERED` en 1. Confirmá de nuevo en T+75.                                          |

La verificación de cada TC demuestra que se observó el efecto definido en su catálogo. Para estas órdenes puede bastar el inicio de la actividad. La entrega exige además comprobar el producto.

### 5. Comprobar el producto y cerrar FL-01

1. Abrí **Planificación** o **Nave → PAYLOAD**. En **Productos de observación**, buscá la fila de `IMG01` y su huella SHA-256.
2. Abrí **PNG** y guardá la imagen original en una carpeta privada de G. Los 48 MiB son el volumen lógico simulado. El archivo que se verifica es una miniatura sintética de 128 × 96 píxeles. Para comprobar su huella desde la raíz del proyecto, si elegiste guardarla en la carpeta privada del turno, usá el siguiente comando y ajustá la ruta al nombre real.

   ```powershell
   Get-FileHash -Algorithm SHA256 -LiteralPath '.\.local\etapa6\IMG01.png'
   ```

3. Compará los 64 dígitos hexadecimales, sin distinguir mayúsculas de minúsculas. Si difieren, conservá la evidencia y dejá la entrega sin confirmar en tu parte. Si coinciden, anotá la huella, la muestra de almacenamiento y la de entrega en el tercer **PASO** de **FL-01**.
4. Tras completar los tres pasos, seleccioná **CERRADO**, registrá el resultado y cualquier limitación con **Registrar evidencia**. La muestra de cierre debe ser posterior a la del primer paso y tener como máximo 15 s de antigüedad. La escena continúa a bordo ocupando 48 MiB. El ejercicio nominal termina sin borrarla.

## Trabajar con la cola y la evidencia

### Solicitar un comando individual

En **TM / TC → Catálogo de telecomandos**, elegí una orden. Leé condiciones previas, criterio de verificación, alternativa y tiempo máximo. Para practicar una consulta de estado con cobertura y la cola libre, usá `SYS_QUERY`. Confirmá la hora de ejecución y el emplazamiento antes de pulsar **Solicitar orden**. Para ejecución inmediata, mantené el reloj en pausa hasta **Liberar**. Avanzá una muestra y revisá la traza y `OBC_QUERIES`.

- El rombo ◆ requiere otra identidad de Dirección. Esa persona revisa la ficha y los argumentos, pulsa **Aprobar** y fundamenta su decisión. La identidad que aprueba debe ser distinta de quien solicitó y de quien libera.
- Antes de despachar la próxima orden, comprobá que la anterior ya salió de **EJECUTADO** o **SIN ACUSE**. El sistema exige una TM posterior, avance del contador, referencia coincidente y la condición específica del TC. La traza indica la muestra que verificó el efecto.
- **Cancelar** se aplica a órdenes pendientes y exige motivo. Para cancelar una adquisición ya cargada a bordo se necesita enlace de subida. Una actividad ya iniciada se gestiona según el procedimiento y el catálogo.
- Ante **RECHAZADO** o **TIEMPO AGOTADO**, consultá el ID, la fase, el motivo, el contador y la marca de la última orden. Conciliá la siguiente trama antes de decidir si corresponde una nueva solicitud. No repitas automáticamente una orden cuyo efecto se desconoce.

### Contrastar mediciones

En **TM / TC** pulsá **Contrastar con Yamcs**. Verificá ciclo, última hora del lote, calidad y cambios de límite. Si el resultado figura como histórico, renová la consulta. Abrí **NASA Open MCT** desde **Nave** para comparar canales por hora de generación. Para una investigación formal, conservá el intervalo y las secuencias de referencia. La [guía de ingeniería](ingenieria.md) explica las vistas y los tiempos.

Durante un LOS previsto, verificá el próximo pase y conservá la edad de la última lectura. Si la barra muestra **Sin estación utilizable** o **Falta TM**, compará visibilidad, selección, disponibilidad y recepción antes de atribuir el problema a la nave. En **Estaciones**, quien tenga permiso puede cambiar la selección con **Operación de estación → Seleccionar**, registrar un motivo y pulsar **Confirmar intervención**. Verificá la nueva recepción en el paso correspondiente y revisá las reservas afectadas.

### Registrar decisiones y expedientes

En **Bitácora → Decisión**, escribí qué observaste, por qué elegiste la acción y qué vas a comprobar después. Usá entre 4 y 420 caracteres, sin secretos ni datos personales. Una pérdida de contacto prevista por sí sola no requiere un expediente.

Si hay una desviación que requiere seguimiento, elegí **Abrir expediente** y el dominio **MISIÓN**, **TÉCNICO** o **SEGURIDAD**. Describí alcance y observación. Podés vincular una orden, alarma, procedimiento ya iniciado o adjunto mediante su identificador exacto. Registrá el caso y seguí las fases en orden.

| Fase         | Evidencia a conservar                                                                                                                 |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------- |
| ABIERTO      | Hora, muestra o evento, impacto y alcance.                                                                                            |
| DIAGNÓSTICO  | Hipótesis, alternativa y dato que permite distinguirlas.                                                                              |
| INTERVENCIÓN | Decisión, autorización, referencia y momento del cambio.                                                                              |
| VERIFICACIÓN | Efecto observado y riesgo residual. En misión se requiere una nueva trama posterior a la intervención y de antigüedad máxima de 15 s. |
| CERRADO      | Qué capacidad se recuperó, qué queda restringido y quién lo seguirá.                                                                  |

En **Tierra** o **Seguridad**, consultá **Último ensayo de aula → Resultados observados**. Comprobá fecha, modalidad y alcance con la persona responsable. Sólo los perfiles habilitados usan **Adjuntar evidencia de aula**. Copiá la referencia desde **Adjuntos del turno** para el expediente. Una validación automatizada y un ejercicio manual se registran por separado. Las intervenciones de aula se reservan al entorno descartable autorizado. El archivo del centro inicial pertenece a otra operación.

## Relevo

### Entregar el turno

1. En **Relevo → Estado a transferir**, verificá ciclo, trama, edad, casos abiertos, actividades por revisar, procedimientos y condiciones observadas. Las órdenes vencidas o rechazadas también pueden requerir conciliación.
2. En **Parte del turno**, indicá la próxima comprobación, su responsable y el límite de tiempo. Registrá las restricciones aunque la condición original se haya despejado. Para una primera escena confirmada, un parte posible es «IMG01 entregada por COR, huella cotejada y 464 MiB libres. Planificación revisará la reserva antes de otra exposición. Control confirmará una trama nueva al próximo contacto».
3. Pulsá **Generar informe de relevo**. En **Último informe** comprobá horario y texto. Con **Descargar informe completo**, guardá el JSON en G con el ciclo y la hora. Incluye los últimos 20 eventos públicos disponibles al generarlo. La pantalla conserva el informe más reciente.

### Recibir el turno

Compará el ciclo del informe con el del pie de la aplicación. Contrastá tiempo y edad de la muestra, modo, carga, espacio, estación seleccionada y restricciones con los valores actuales. Revisá cada actividad pendiente en **Calendario y cola**, los productos y expedientes abiertos. Acordá quién controla el reloj y registrá la recepción en **Bitácora** mientras siga abierto el ejercicio. Si el informe está desactualizado, pedí una actualización antes de asumir una decisión crítica.

### Salir o detener el centro

Pulsá **Salir** y cerrá las pestañas de las consolas externas cuando termines tu sesión. El reloj puede seguir avanzando para los demás puestos. La finalización y evaluación de la práctica quedan a cargo de Instructor.

Sólo si corresponde detener el centro completo, el responsable coordina la pausa y ejecuta `.\scripts\Turno.cmd detener` desde otra terminal. Una vez que termina el proceso, puede usar `.\scripts\Turno.cmd verificar` para revisar el archivo del turno.

### Si la interfaz no confirma la acción

- **Vista desactualizada.** Actualizá la vista y contrastá el número de revisión del pie con el historial. Un formulario en edición puede conservar una vista anterior. Acordá una pausa y verificá si la solicitud ya existe antes de cargarla nuevamente.
- **Sesión no verificable.** Volvé a ingresar con Keycloak y comprobá identidad, funciones y ciclo. Si persiste, avisá a quien administra el laboratorio.
- **Turno bloqueado por integridad o proceso.** Suspendé las acciones. Conservá el mensaje, la hora y la última referencia conocida. Escalá a Ingeniería terrestre sin editar los archivos del turno ni recrear la sesión de operación.
