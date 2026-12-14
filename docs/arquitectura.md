# Arquitectura de SOCL y modelo de ÑANDÚ-1

**Centro de operaciones de etapa 4.** La [arquitectura desplegada](etapa4/README.md#arquitectura-y-límites) conserva los tres procesos de la misión. El puente entrega copias al archivo de Yamcs y mensajes autenticados a los sistemas de observación y defensa en SOCL-Lab. Los [resultados de aceptación](etapa4/pruebas.md) incluyen la recuperación y la capacidad medida.

**Arquitectura de referencia.** La [etapa 3](etapa3/README.md#arquitectura-en-ejecución) separa segmentos espacial, de enlace y de control, ingeniería, observabilidad y ciberseguridad. El motor confirma cada operación. El observador interno publica cortes para un lector independiente y el exportador de TM alimenta lectores offline. Consultá las [decisiones y límites](etapa3/README.md#decisiones-técnicas-y-límites) y la [revisión de confianza](etapa3/README.md#confianza-identidades-y-custodia).

> La descripción siguiente conserva la arquitectura de referencia de un proceso. La [etapa 2](etapa2/README.md) separa la nave y el enlace en dos procesos adicionales bajo el mismo control de misión.

**Versión 1 · Laboratorio local de operaciones de misión**

El laboratorio permite observar una pasada, detectar una anomalía, intervenir y comprobar el resultado con telemetría. La nave, las estaciones y el enlace existen en el simulador. El operador trabaja contra una única instancia local, con un único reloj de misión y un único archivo de referencia.

## Distribución de responsabilidades

```mermaid
flowchart TB
  subgraph browser["Navegador local"]
    console["SOCL Austral · Meridiano<br/>Operaciones y control"]
    mct["NASA Open MCT<br/>Análisis de telemetría"]
  end
  subgraph server["Un proceso Python en Windows · 127.0.0.1"]
    web["Waitress y Flask<br/>Sesión, origen y validación"]
    control["Control de misión<br/>Permisos, revisión y catálogo"]
    clock["Reloj de simulación"]
    flight["Skyfield y SGP4<br/>Posición, pases y eclipse"]
    vehicle["Simulador ÑANDÚ-1<br/>Potencia, temperatura y modo"]
    rx["Recepción en contacto<br/>Alarmas y verificación"]
    store["Archivo transaccional<br/>Secuencias y HMAC"]
  end
  subgraph disk["Datos locales en G"]
    eph["Efeméride DE421"]
    db[("SQLite<br/>Estado, TM, eventos y cuentas")]
    key["Clave de integridad"]
  end
  console <-->|"Estado, historial y acciones"| web
  web -->|"Última TM e historial"| mct
  web -->|"Solicitud autenticada"| control
  control -->|"Controles de ejercicio"| clock
  clock -->|"Tiempo simulado"| flight
  eph --> flight
  flight -->|"Luz y cobertura"| vehicle
  flight -->|"Estación visible"| rx
  control -->|"TC local o fallo de prueba"| vehicle
  vehicle -->|"Estado simulado"| rx
  rx -->|"Muestras y eventos"| store
  control -->|"Acciones y rechazos"| store
  store -->|"Estado e historial"| web
  store <--> db
  key --> store
```

Las flechas representan dependencias y flujos de información. El simulador se invoca dentro del proceso. No hay transmisor, destino de red seleccionable, puerto serie ni conexión a estaciones reales. La separación en módulos deja un lugar preciso donde ensayar otro propagador, una fuente de telemetría sintética o un procesador de misión distinto.

| Componente | Responsabilidad y límite |
|---|---|
| [Entrada del programa](../socl/__main__.py) | Valida que la raíz esté en G, bloquea una segunda instancia sobre el mismo directorio y administra cuentas desde la terminal. Waitress atiende en `127.0.0.1:8765` con cuatro hilos. |
| [Aplicación HTTP](../socl/web.py) | Autentica, filtra solicitudes y entrega archivos estáticos y JSON. Sirve Open MCT y recursos instalados localmente. Node.js se usa para preparar dependencias y para pruebas. |
| [Consola Meridiano](../socl/ui/index.html) | Presenta la última TM, las predicciones y la bitácora en [ocho vistas](manual.md#recorrido-por-meridiano). Envía las solicitudes del operador a la API local y muestra el resultado del servidor. |
| [Dinámica de vuelo](../socl/flight.py) | Calcula posición, visibilidad de cada estación, ventanas y luz solar desde el instante simulado. Los cálculos se pueden consultar fuera de cobertura. |
| [Motor de misión](../socl/mission.py) | Integra subsistemas, ejecuta protecciones locales, decide cuándo se recibe TM y aplica las reglas de operación. Es la única autoridad sobre la nave. |
| [Archivo](../socl/archive.py) | Guarda estado, telemetría, eventos y cuentas. Serializa accesos a una conexión SQLite y verifica la integridad de los registros. |
| [Adaptador Open MCT](../socl/static/mct.js) | Expone canales históricos y en vivo a partir de la API de lectura. No tiene una ruta propia de mando ni una copia independiente del archivo. |

Al crear la aplicación, [el empaquetador local](../socl/frontend.py) combina JS, CSS, la firma y la tipografía Sans desde `socl/ui`. Publica en `socl/static` únicamente las salidas que cambian. Los archivos generados son `index.html`, `style.css`, `app.js` y `mct.html`. El adaptador y el icono siguen en `socl/static`. Este paso conserva las rutas originales y funciona sin acceso a internet.

Meridiano usa [Canvas 2D y D3](../socl/ui/drawing.js) para dibujar el planisferio y las trazas. Antes de iniciar sesión, el mapa sólo sitúa las tres estaciones ficticias. Tras el acceso, la órbita y las ventanas de contacto proceden del cálculo de vuelo en el servidor. La serie histórica procede de las tramas archivadas. Así puede avanzar la traza durante un intervalo sin recepción mientras la cabecera conserva la secuencia y el modo de la última TM.

La [selección tecnológica](seleccion-tecnologica.md) explica por qué se integraron estas herramientas. El [sistema de diseño](../DESIGN_SYSTEM.md) describe la presentación de la información. Las [referencias operacionales](referencias-operacionales.md) distinguen las funciones de misión, los formatos de intercambio y las prácticas de NASA, ESA, ECSS y CCSDS que orientan el diseño.

## Reloj, órbita y adquisición

La época es el **12 de diciembre de 2026 a las 15:00:00 UTC**. El estado inicial de la nave es nominal, con 73 Wh almacenados, 23 °C y calefactor apagado. Una misión nueva registra la primera muestra en T+0 y precalcula 60 segundos para ofrecer una tendencia con el reloj en pausa. Una misión existente recupera su estado y vuelve a pausa. El tiempo que la aplicación pasa cerrada no se agrega a la simulación.

El hilo del reloj espera un segundo real entre ciclos y avanza 1, 10 o 60 segundos de misión, según la velocidad. Son factores nominales. El tiempo de cálculo y de espera por el archivo puede reducir la tasa efectiva. Las acciones de avance manual dejan el reloj pausado. El horizonte se limita a 30 días simulados.

1. **Propagación.** SGP4 usa elementos medios ficticios y constantes WGS-72. Skyfield calcula el punto subsatelital sobre WGS-84 y la geometría topocéntrica de Córdoba, Ushuaia y Canarias. La [ficha de dinámica](dinamica.md) incluye elementos, marcos, coordenadas y casos de contraste.
2. **Cobertura.** Cada estación requiere al menos 10° de elevación. Si coinciden varias, se selecciona la de mayor elevación. La ventana incluye el segundo de adquisición (AOS) y excluye el primer segundo de pérdida (LOS). La adquisición y la pérdida se registran al cambiar el enlace seleccionado.
3. **Iluminación.** La función `is_sunlit` usa la efeméride local DE421. Sol y eclipse son dos estados discretos independientes del contacto. El modelo omite penumbra, orientación del panel y variaciones de rendimiento con la edad.
4. **Integración.** Cada avance se divide en tramos de hasta 2 s con cobertura y 10 s sin ella, acortados al alcanzar el objetivo o un límite de pasada. La luz para cada tramo se evalúa en su último segundo entero, antes del extremo final. El instante de transición de sombra puede aproximarse hasta la duración del tramo. También pueden variar levemente los resultados si se cambia la partición temporal.
5. **Recepción.** La TM se archiva sólo si hay enlace en el instante de la muestra. En pausa, una intervención puede generar otra fila con el mismo tiempo y una secuencia distinta. Durante una pérdida de cobertura evolucionan la nave y la predicción orbital. La última TM conserva su valor y su fecha hasta la siguiente adquisición. No existe descarga diferida de las muestras ausentes.

El reloj de seguridad sigue el tiempo real. Cada evento guarda `real` en UTC y `utc` en milisegundos de época Unix simulados. Las ventanas de consulta histórica usan el segundo de estos campos. La revisión de control `rev`, la secuencia de TM y la de eventos son contadores independientes.

## Modelo físico simplificado

Los coeficientes siguientes son supuestos del ejercicio definidos en [`power` e `integrate`](../socl/mission.py). Permiten verificar magnitudes, tendencias y protecciones con cálculos independientes. No representan prestaciones de hardware calificado. Las referencias de [generación y almacenamiento](https://www.nasa.gov/smallsat-institute/sst-soa/power-subsystems/) y [balance térmico](https://www.nasa.gov/smallsat-institute/sst-soa/thermal-control/) de NASA fundamentan los fenómenos a representar.

### Energía y batería

La generación es 46 W al sol y 0 W en eclipse. La tabla indica los aportes aditivos a la demanda.

| Carga | Potencia | Cuándo se incluye |
|---|---:|---|
| Servicios básicos | 11 W | Siempre |
| Carga útil | 8 W | En modo nominal |
| Comunicaciones | 5 W | Durante contacto geométrico |
| Calefactor | 38 W | Mientras permanezca trabado |

Para un tramo de duración `Δt` en segundos se resta la demanda a la generación. Si el saldo es positivo, se almacena el 92 %. Si es negativo, la batería debe entregar más energía por su eficiencia de descarga del 94 %.

```text
Pnet [W] = Psolar − Pdemanda
Pbat [W] = 0,92 × Pnet       si Pnet ≥ 0
Pbat [W] = Pnet / 0,94       si Pnet < 0
E' [Wh]  = limitar(E + Pbat × Δt / 3600, 0, 96)
SOC [%]  = 100 × E' / 96
V [V]    = 12 + 4,8 × (E' / 96) − 0,002 × Pdemanda
```

La tensión es una estimación empírica dependiente de la energía y la demanda instantáneas. La saturación a 0 y 96 Wh limita el estado numérico. Faltan un modelo electroquímico, desconexión por agotamiento, degradación y balance detallado del excedente. En particular, no cabe inferir autonomía real de vuelo de una batería agotada en este ejercicio.

### Temperatura

Un solo nodo térmico aproxima la respuesta de un módulo a la disipación eléctrica y a la iluminación. Su temperatura de equilibrio se calcula con una resistencia efectiva de 0,93 K/W y una base de 12 °C al sol o −6 °C en eclipse. La constante de tiempo es 120 s.

```text
Teq [°C] = Tbase + 0,93 × Pdemanda
T' [°C]  = Teq + (T − Teq) × exp(−Δt / 120)
```

Es la solución de primer orden para un tramo con demanda e iluminación constantes. Al aislar el calefactor, la carga cae instantáneamente y la temperatura permanece continua. La respuesta gradual permite comprobar el criterio de retorno. Se omiten geometría, acoplamiento entre componentes, flujos radiativos detallados y ensayos de correlación.

## Protecciones, alarmas y telecomandos

| Transición | Regla implementada |
|---|---|
| Entrada autónoma en `SAFE` | Al finalizar un tramo con batería ≤25 % (24 Wh) o temperatura ≥45 °C. Se desconecta la carga útil. La salida requiere intervención. |
| Inyección `HEATER_FAULT` | En contacto y modo nominal sin alarma, el ejercicio activa el calefactor y dispara inmediatamente el modo seguro por activación no solicitada. La temperatura puede estar debajo de 45 °C. |
| TC `SAFE` | Permite una transición preventiva desde nominal con enlace. |
| Detección en tierra | La primera TM en `SAFE` abre una alarma crítica. La prioridad es `THM-01` si el calefactor está activo, `EPS-01` si la carga es ≤25 % y `OPS-01` en los demás casos. |
| Reconocimiento `ACK` | Registra el operador sobre una alarma pendiente. Es una acción de tierra que se puede hacer sin contacto. Conserva la condición. |
| TC `ISOLATE` | Requiere contacto, alarma reconocida y calefactor activo. Apaga el calefactor y conserva el modo seguro. |
| TC `NOMINAL` | Requiere contacto, alarma reconocida, calefactor apagado, temperatura ≤38 °C y batería ≥35 % (33,6 Wh). La recepción de TM nominal cierra la alarma. |

Hay una sola alarma activa y se conserva su causa inicial hasta el cierre. La clasificación usa las condiciones observadas en la primera TM disponible. Después de un período sin contacto puede quedar únicamente la indicación general de modo seguro. Los límites de disparo y recuperación son distintos para evitar reingresos inmediatos. El motor toma decisiones con los valores internos sin redondear.

Los TC reciben un identificador derivado de la revisión. Se registra la aceptación, se aplica la acción al objeto simulado y se genera TM inmediata. La verificación contrasta el campo esperado de modo o de calefactor y registra el número de muestra. Este retorno es síncrono y comparte proceso con el modelo. Quedan fuera del ensayo demoras de transporte, pérdidas de paquetes, recepción independiente a bordo y confirmaciones asíncronas.

### Caso numérico reproducible

Se ejecutó esta secuencia con una misión descartable, mediante `Mission.action` y el archivo SQLite en G. El contacto inicial en Córdoba está iluminado durante todo el ejercicio. Los valores reflejan la TM almacenada. Se contrastaron las ecuaciones por separado usando los mismos coeficientes.

| Paso con reloj pausado | T+ (s) | TM | Modo | Demanda (W) | Batería (%) | T (°C) |
|---|---:|---:|---|---:|---:|---:|
| Estado de origen | 0 | 1 | NOMINAL | 24 | 76,0417 | 23,000 |
| Inicio de la práctica | 60 | 31 | NOMINAL | 24 | 76,3931 | 27,454 |
| `HEATER_FAULT` | 60 | 32 | SAFE | 54 | 76,3931 | 27,454 |
| `STEP60` | 120 | 62 | SAFE | 54 | 76,2453 | 41,133 |
| `ACK` y `ISOLATE` | 120 | 63 | SAFE | 16 | 76,2453 | 41,133 |
| Intento de `NOMINAL` rechazado | 120 | 63 | SAFE | 16 | 76,2453 | 41,133 |
| `STEP60` | 180 | 93 | SAFE | 16 | 76,7245 | 35,525 |
| `NOMINAL` aceptado | 180 | 94 | NOMINAL | 24 | 76,7245 | 35,525 |

En la anomalía el saldo es −8 W pese a la iluminación. Durante los primeros 60 s del fallo se pierden aproximadamente 0,142 Wh. Tras el aislamiento vuelve a haber un excedente de 30 W, pero la temperatura sigue por encima del límite de retorno. El rechazo conserva la TM 63 y añade un evento. La verificación de integridad al finalizar la secuencia fue satisfactoria. Este control cubre el motor y el archivo. Las pruebas del navegador y de autenticación se registran por separado.

## Transacciones, integridad y reinicio

Los datos de la misión principal residen en `.local/mission`. Cada escenario adicional tiene su propio archivo en `.local/escenarios/<nombre>`. La [operación de respaldo](manual.md#respaldar-y-recuperar) valida las copias y exige un destino nuevo. El bloqueo de instancia de Windows y un bloqueo reentrante en el proceso evitan escritores concurrentes sobre la misión. SQLite usa diario de reversión `DELETE`, sincronización `FULL` y temporales en memoria.

- **Unidad de trabajo.** Una [transacción de escritura inmediata](https://www.sqlite.org/lang_transaction.html) lee y verifica el punto de control, añade registros y guarda el estado actualizado con las cabeceras de las series. El [gestor de contexto de SQLite en Python](https://docs.python.org/3.12/library/sqlite3.html#how-to-use-the-connection-context-manager) revierte la transacción ante un error no manejado. Un rechazo operacional previsto guarda su evento y comunica el error después de confirmar la transacción.
- **Archivo.** `mission.sqlite` contiene las tablas `checkpoint`, `tm`, `events` y `accounts`. La secuencia de cada serie aumenta por fila archivada. Una ausencia de cobertura produce un salto en tiempo, sin necesidad de romper la numeración.
- **Integridad.** Cada una de las dos series encadena sus registros mediante [HMAC](https://docs.python.org/3.12/library/hmac.html) con SHA-256 sobre el nombre de tabla, la etiqueta previa y el cuerpo serializado. El punto de control y cada cuenta se autentican por separado. El barrido completo contrasta secuencias, tiempos, etiquetas y cabeceras al iniciar o al solicitar verificación. Las lecturas de historial no recalculan toda la cadena.
- **Padrón.** El punto de control contiene además un HMAC de la lista ordenada de nombres y etiquetas de las cuentas. Cada lectura de estado valida el conjunto y las cuentas individuales. Así se detecta la desaparición de una fila o la sustitución de una cuenta por una versión anterior con etiqueta válida.
- **Límite de confianza.** `integrity.key` contiene 32 bytes y reside junto a la base. Una restauración completa de un estado anterior válido o la pérdida del control de la clave requieren evidencias independientes para su detección. El HMAC carece de confidencialidad y la copia en el mismo disco comparte su riesgo físico.
- **Recuperación.** El proceso recupera la última transacción confirmada con el reloj en pausa. Una comprobación fallida al abrir el archivo impide el inicio normal. Una vez detectada una inconsistencia de integridad, el archivo queda bloqueado. La API y `/mct` responden con HTTP 503 y el servidor invalida las sesiones. Corresponde detener la instancia, conservar la evidencia y restaurar una copia confiable de la base y su clave antes de reiniciar.

## Permisos e interfaces

El [proveedor de identidad del centro](identidad/README.md) autentica las cuentas personales y exige TOTP. El [cliente OIDC](../socl/oidc.py) verifica el ID token y consulta la vigencia del acceso antes de cada solicitud protegida. Open MCT usa esa sesión. Yamcs establece una sesión OIDC de consulta y los dos consumidores del huésped validan aserciones SAML. Las cuentas de emergencia se verifican exclusivamente contra el archivo de cada escenario.

La primera cuenta local tiene rol `operador`. El alta o la sustitución de una cuenta requiere la terminal local. Las contraseñas de 12 a 256 caracteres se procesan con [Argon2id](https://argon2-cffi.readthedocs.io/en/stable/api.html), sal aleatoria, coste temporal de 3, memoria de 65.536 KiB y paralelismo de 2. Las sesiones se conservan en memoria y vencen al cabo de una hora real. El servidor limita los intentos tras cinco fallos de autenticación en 60 s, con contador global al proceso.

| Operación | Observador | Operador |
|---|:---:|:---:|
| Estado, historial, bitácora y Open MCT | Sí | Sí |
| Velocidad, pausa y avances de tiempo | No | Sí |
| Inyección de fallo, reconocimiento y verificación de integridad | No | Sí |
| TC al simulador sujetos a contacto y precondiciones | No | Sí |
| Administración de cuentas por web | No | No |

Los cambios por HTTP requieren JSON del mismo origen. Las acciones autenticadas usan una cookie `HttpOnly` y `SameSite=Strict` y el encabezado `X-CSRF`. La solicitud de control incluye la revisión `rev`. Una acción aceptada cambia la revisión y una vista que conserve la anterior debe actualizarse. El reloj puede avanzar sin cambiar la revisión, por lo que se evalúan de nuevo el contacto y las condiciones de la nave dentro de la transacción.

El servicio usa HTTP restringido a la máquina local. El acceso al anfitrión y los permisos de su usuario siguen siendo una frontera de confianza. Open MCT comparte el origen y la sesión del operador. Su adaptador sólo lee datos, pero la autorización efectiva la aplica el servidor según el rol. Para un puesto de consulta se debe iniciar sesión como observador.

| Ruta autenticada | Contrato |
|---|---|
| `GET /api/state` | Ejercicio, geometría, última TM, tendencia, alarma, eventos y contadores. Incluye estado del hilo, tiempo activo, tamaño de SQLite y espacio disponible en G. |
| `GET /api/latest` | Última TM y reloj de misión. La diferencia entre ambos tiempos indica la antigüedad de la lectura. |
| `GET /api/history` | Intervalo inclusivo `start`–`end` en milisegundos UTC de misión. Entrega hasta las últimas 20.000 filas del intervalo en secuencia ascendente y un indicador `truncated`. Acotar el rango cuando se supera el límite. |
| `GET /api/events` | Hasta 2.000 eventos, primero los más recientes. |
| `POST /api/action` | Solicitud con código de catálogo y revisión. Distingue permisos insuficientes y conflictos de estado. |
| `GET /mct` | Open MCT con nueve canales. El adaptador consulta la última TM aproximadamente cada segundo real y usa el historial para completar muestras intermedias dentro del límite de la API. |

## Hoja de ruta

La [hoja de ruta de etapa 3](etapa3/README.md#infraestructura-evaluada-y-hoja-de-ruta) recoge lo pendiente después de probar Yamcs y los conectores. La tabla conserva los objetivos iniciales. La condición para incorporar una dependencia es demostrar qué responsabilidad puede asumir sin crear dos fuentes de verdad ni una segunda ruta de mando.

| Hito | Alcance | Criterio de salida |
|---|---|---|
| 1 · Resiliencia y evidencia | Copias en medios separados, recibos de integridad independientes e identificadores de ejecución. | Restaurar en otra carpeta de G, detectar una versión válida pero anterior y repetir el caso numérico con registro de tiempos y pérdidas. |
| 2 · Segmento terreno | Separar visibilidad de disponibilidad, simular indisponibilidad de estación y conservar datos diferidos. | Reproducir una pasada geométricamente visible sin recepción, recuperar datos históricos con doble marca temporal y evitar falsas alarmas por antigüedad. |
| 3 · Interoperabilidad | Se comprobó la lectura en Packet Viewer y una instancia temporal de Yamcs. La etapa 4 agrega un archivo persistente y reproducción. | Un lector independiente coincide en unidades, cronología, límites y eventos. Documentar las diferencias y mantener una sola autoridad sobre los TC. |
| 4 · Supervisión defensiva | Se probaron la observación continua y los [conectores](etapa3/conectores.md). La etapa 4 valida los servidores del laboratorio. | Distinguir LOS, operador sin permisos e integridad fallida. Demostrar que una caída del observador externo no detiene la misión ni abre una ruta de control. |
| 5 · Mayor fidelidad | Contrastar dinámica y subsistemas con un modelo independiente. Evaluar Basilisk, cFS o NOS3 según el caso de misión. | Fijar tolerancias antes del ensayo, comparar al menos una órbita con eclipse y una contingencia, explicar discrepancias y conservar la regresión de ÑANDÚ-1. |

El desarrollo sigue limitado a equipos propios, simulación y datos locales. Los cambios relevantes del anfitrión requieren autorización previa. Los hitos de integración mantienen el almacenamiento en G y excluyen servicios expuestos a Internet.
