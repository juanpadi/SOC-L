# SOCL Austral · Auditoría de la interfaz de ÑANDÚ-1

**Archivo histórico · SOCL v1 · 19a91b4**

Esta auditoría describe el estado anterior a la selección de Meridiano. Las rutas y líneas de código corresponden a ese commit. Para consultar un archivo original sin cambiar de rama, usá por ejemplo `git show 19a91b4:socl/static/app.js`. La [guía vigente](../../DESIGN_SYSTEM.md) documenta la consola integrada.

**Alcance · Acceso, ocho vistas de operación e ingeniería, diálogo de confirmación y cliente Open MCT**

## Dictamen de diseño

La consola ya permite reconstruir una contingencia a partir de las muestras, las órdenes y la bitácora. La prioridad de Austral es que el operador responda tres preguntas sin cambiar de vista. **¿Qué recibió tierra? ¿Cuánto tiempo queda de contacto? ¿Qué acción está habilitada y por qué?**

Hoy esas respuestas están repartidas entre la cabecera, la tabla de pases, el pie, Comunicaciones y la alarma. En el pase inicial, para saber que quedan 4 min 51 s en Córdoba hay que restar dos horas UTC o abrir Comunicaciones. En la captura de alarma, el bloque de incidente desplaza las ventanas de contacto 117 px hacia abajo. Al reducir la pantalla desaparece la etiqueta de simulación.

| Prioridad | Decisión que conviene probar en las tres composiciones | Criterio de revisión |
|---|---|---|
| 1 · Contexto | Reunir simulación, escenario, nave, rol, UTC de misión, velocidad, estación y tiempo hasta pérdida o adquisición. Junto al modo, indicar número y edad de la última TM. | El operador distingue pausa, falta de enlace y pérdida de conexión con la aplicación antes de leer una curva. |
| 1 · Contingencia | Reservar una posición estable para causa, responsable, condiciones pendientes y siguiente acción. Mantener separados los controles del ejercicio y los de la nave. | Al aparecer THM-01 siguen visibles margen del pase, consumo, batería y temperatura. Reconocer conserva la alarma. |
| 2 · Lectura | Alinear unidades, decimales y tiempos en una retícula común. Dar a los límites operacionales más peso que a los adornos del gráfico. | Con el calefactor aislado y 41,13 °C queda claro por qué todavía se debe esperar. |
| 2 · Continuidad | Mantener las rutas de consulta, las confirmaciones, los estados inhibidos, el historial y el cliente de ingeniería. | Las tres alternativas se pueden contrastar con las mismas muestras y secuencia de acciones. |

Esta revisión documenta el producto existente y los criterios para elegir una composición. En esta etapa todavía se estaba evaluando la composición. Se inspeccionaron fuentes y siete capturas conservadas en el repositorio. El [registro de pruebas de v1](../../docs/pruebas.md) y el [recorrido de navegador](../../scripts/acceptance.cjs#L58-L147) son evidencia previa. La auditoría no ejecutó el simulador, escribió en el archivo de misión ni realizó una nueva prueba con usuarios.

## Evidencia visual

El recorrido guardó páginas completas. Los tamaños siguientes se leyeron de cada PNG. La ventana del navegador medía 1440 × 960 px en escritorio y 390 × 844 px en móvil. El tamaño de una captura completa puede exceder el área visible del monitor.

| Captura original | Píxeles | Observación y consecuencia |
|---|---:|---|
| [Acceso](../../docs/capturas/v1/acceso.png) | 1440 × 960 | Ilustración de esfera y órbitas en una mitad, formulario en la otra. La contraseña muestra foco. La identidad industrial puede apoyarse en el nombre, el identificador de misión y la condición de laboratorio local. |
| [Misión nominal](../../docs/capturas/v1/mision.png) | 1440 × 984 | El mapa ocupa la mayor superficie. El pie con escenario y edad de TM queda al límite inferior. La ventana activa ya empezó antes de la primera muestra. |
| [Alarma térmica](../../docs/capturas/v1/alarma.png) | 1440 × 1101 | El mapa y los parámetros bajan de la coordenada vertical aproximada 171 a 288 px. La instrucción y los valores son claros. La tabla de pases y los eventos quedan parcialmente fuera de la ventana. |
| [Historial](../../docs/capturas/v1/historial.png) | 1440 × 1140 | La curva muestra el cambio de pendiente. En la tabla, TM 93 y 94 comparten hora y temperatura, con modos y consumos distintos. La secuencia es indispensable. |
| [Ciberseguridad](../../docs/capturas/v1/seguridad.png) | 1440 × 964 | El aviso de verificación cubre parte del pie y la tabla. «Reloj activo» convive con pausa porque describe la salud del hilo del servidor. |
| [Open MCT](../../docs/capturas/v1/ingenieria.png) | 1440 × 960 | Cliente independiente con árbol de canales, gráfica puntual, inspector y reloj. El retorno a SOCL y el indicador de antigüedad enlazan las dos experiencias. |
| [Misión móvil](../../docs/capturas/v1/movil.png) | 390 × 1616 | La tabla de pases comienza después de la primera pantalla y requiere desplazamiento horizontal. La hora conserva UTC, pero pierde la fecha. El modo de simulación sólo se deduce del contexto. |

Para Salud, Segmento terreno, Dinámica orbital, Comunicaciones y Eventos se revisaron los generadores de interfaz y las aserciones de navegación. No hay capturas individuales de esas páginas en la colección de v1. La prueba móvil guardada corresponde sólo a Misión.

## Inventario funcional y visual

La [estructura HTML](../../socl/static/index.html#L15-L111) diferencia acceso, navegación, zona de operación, avisos y confirmación. El [registro de páginas](../../socl/static/app.js#L26-L67) define siete destinos de operaciones y un historial. Open MCT se abre en otra pestaña con sesión compartida.

| Superficie y fuente | Funciones que deben conservarse | Problema a resolver en Austral |
|---|---|---|
| [Acceso](../../socl/static/index.html#L15-L45) | Usuario local editable, contraseña oculta, autocompletado, mensaje de error y retorno tras cerrar sesión. | Durante el primer sondeo las dos áreas están ocultas. Mostrar un estado de conexión. Identificar SOCL, ÑANDÚ-1 y simulación antes del ingreso. Evitar que la ilustración compita con el formulario. |
| [Misión](../../socl/static/app.js#L319-L371) · `#mision` | Traza orbital, cuatro parámetros con acceso directo a su historial, cuatro ventanas y tres eventos recientes. | La relación entre 46 W generados y 54 W consumidos exige buscar dos cifras. Agrupar el balance con la tendencia de batería y el tiempo hasta LOS. |
| [Salud de la nave](../../socl/static/app.js#L375-L397) · `#salud` | Batería, tensión, generación, demanda, temperatura, modo, carga útil, calefactor, balance, capacidad, iluminación recibida, edad y TC preventivo. | El enlace «Detalle» apunta a la propia vista. Los límites viven en un párrafo distante de las mediciones. Alinear medición, unidad, límite de disparo y margen de retorno. |
| [Segmento terreno](../../socl/static/app.js#L398-L408) · `#terreno` | COR, USH y CAN con posición, elevación, azimut, distancia y estado. Hasta ocho ventanas con AOS, LOS, máxima elevación y duración. | Una estación visible puede no ser la seleccionada. Distinguir «Enlace», «Visible» y «Bajo máscara» por texto. La tabla extensa sólo diferencia el pase activo con el fondo. |
| [Dinámica orbital](../../socl/static/app.js#L409-L425) · `#orbita` | Posición calculada, órbita e iluminación, tiempo transcurrido, modelo y ventanas. | La leyenda «Pasada» puede confundirse con datos adquiridos. Identificar ambos tramos como geometría calculada. Mantener los datos aun fuera de cobertura. |
| [Comunicaciones](../../socl/static/app.js#L426-L455) · `#enlace` | Enlace seleccionado, cuenta regresiva, geometría, recepción, antigüedad, destino simulado, tres TC y actividad reciente. | Los TC inhibidos tienen baja opacidad y el motivo queda lejos. Presentar junto a cada control la precondición pendiente. La lista filtra TC y rechazos de los 60 eventos recientes, incluidos rechazos de otras acciones. |
| [Eventos y alarmas](../../socl/static/app.js#L456-L471) · `#eventos` | Alarma global, bitácora de hasta 2.000 eventos, secuencia, UTC simulada y real, evento, actor y detalle. | La severidad del registro depende del color. Identificarla por texto o símbolo y conservar el identificador de orden legible al seguir aceptación, verificación y cierre. |
| [Ciberseguridad](../../socl/static/app.js#L472-L504) · `#seguridad` | Última verificación, HMAC, sesión y rol, rechazos, estado del proceso, tiempo activo, SQLite, espacio en G, eventos filtrados y verificación manual. | Rotular «Motor activo» y «Reloj en pausa» por separado. Diferenciar la UTC real de la simulada. Los rechazos son advertencias dentro del lote consultado. Wazuh y Zabbix figuran sin integrar. |
| [Historial de TM](../../socl/static/app.js#L505-L582) · `#historial/<campo>` | Ocho parámetros, intervalos de 5 min, 1 h, 24 h y hasta 20.000 tramas. Tabla de 12 columnas con 50 filas por página, encabezado fijo, aviso de truncamiento y salto a Open MCT. | Agrupar filtros con el período UTC efectivo. Mantener visibles la secuencia, la hora y la unidad al desplazar la tabla. Diferenciar «sin muestras» de un error de consulta. |

## Estados y controles que determinan el diseño

En la aplicación, la telemetría (TM) describe la última recepción. La geometría proviene del propagador y avanza durante la pérdida de contacto. Los telecomandos (TC) se dirigen exclusivamente al simulador. El [motor](../../socl/mission.py#L69-L229) y la [capa HTTP](../../socl/web.py#L48-L101) conservan la autoridad sobre cada transición.

| Estado o combinación | Comportamiento de v1 y requisito de continuidad |
|---|---|
| Ingreso, credenciales rechazadas, espera y expiración | Cinco fallos globales en 60 s limitan el acceso. La sesión vence en una hora real. Diferenciar credenciales inválidas, espera de reintento, sesión vencida y servicio indisponible. Cerrar sesión conserva el reloj del servidor. |
| Observador y operador | El observador consulta las vistas y Open MCT. Las acciones de cambio y `VERIFY` quedan reservadas al operador. Mostrar «Sólo lectura» sin ocultar la condición física ni la alarma. |
| Pausa, marcha y fin del escenario | `PAUSE`, `RUN`, `X10` y `X60` ajustan la velocidad. `STEP60` avanza un minuto y pausa. `NEXT_PASS` requiere confirmación, integra hasta la próxima adquisición y pausa. Señalar el horizonte de 30 días cuando no sea posible avanzar. |
| Enlace inicial, adquisición, cambio de estación y pérdida | La máscara es 10°. Puede haber dos estaciones visibles y sólo una seleccionada. Fuera de pase se conserva la última TM, aumenta su edad y se inhiben los TC y la inyección. La posición, la iluminación calculada y la próxima adquisición siguen disponibles. |
| Sol o eclipse | Separar iluminación geométrica actual de iluminación registrada en la TM. La falta de generación en sombra forma parte del modelo. Evitar alarmar sólo por 0 W solares. |
| `NOMINAL` y protección `SAFE` | Entrada automática al alcanzar 45 °C o bajar al 25 % de batería, o inmediata al inyectar el fallo de calefactor. El TC preventivo `SAFE` requiere contacto. Disponer de una etiqueta de modo textual. |
| Alarma pendiente | Sólo una activa. `THM-01` indica calefactor trabado, `EPS-01` reserva baja y `OPS-01` otra entrada en seguro. Conservar causa inicial, instante, valores de TM y acción `ACK`. El reconocimiento en tierra es posible sin contacto. |
| Reconocida, pendiente de intervención | Mostrar quién reconoció. Ante LOS la guía indica esperar el próximo pase. Con enlace y calefactor activo propone `ISOLATE`. Esta orden requiere reconocimiento y confirmación. |
| Calefactor aislado y enfriamiento | Continúa `SAFE`. Esperar hasta 38 °C o menos y batería de al menos 35 %. El control de tierra sugiere avanzar. El servidor usa valores sin redondear y decide si acepta `NOMINAL`. |
| Confirmación, ejecución, rechazo o resultado incierto | El [diálogo](../../socl/static/index.html#L99-L109) se usa para los tres TC, `HEATER_FAULT` y `NEXT_PASS`. Mantener «Cancelar» con foco inicial. Identificar destino y efecto. Un cambio de revisión exige actualizar. Ante una respuesta perdida, consultar la bitácora antes de repetir. |
| Cierre y trazabilidad | Sólo una TM nominal cierra la alarma. Conservar `TC ACEPTADO`, `TC VERIFICADO` o `TC FALLIDO`, identificador y secuencia de retorno. El aviso transitorio de cuatro segundos complementa la evidencia persistente. |
| Aplicación sin actualización o motor detenido | El cliente bloquea el envío al perder conexión. La apariencia de algunos botones puede conservar el último estado habilitado. Indicar bloqueo, última actualización y dato retenido de modo persistente. Evitar confundirlo con LOS previsto. |
| Espacio bajo, integridad inválida o reinicio | Menos de 1 GiB libre en G genera un aviso de pausa. Un fallo de integridad invalida sesiones y bloquea API y visor con HTTP 503. El reinicio válido vuelve en pausa y recupera alarmas. Separar la instrucción de recuperación del aviso de espacio. |
| Archivo vacío, parcial o cartografía ausente | Conservar mensajes de falta de muestras y de consulta parcial. Mantener coordenadas y estaciones textuales cuando falte la cartografía. Mostrar el problema mientras persista. |

La prioridad de acciones está codificada en [`showHeader`](../../socl/static/app.js#L227-L306). El [procedimiento de turno](../../docs/procedimientos.md) documenta las contingencias y el [manual](../../docs/manual.md) distingue los roles, el fin del escenario y la recuperación del servicio.

### Secuencia común para evaluar las tres composiciones

Usar la misma práctica térmica en pausa con el escenario recién iniciado. Los valores se tomaron del [caso numérico de v1](../../docs/arquitectura.md#caso-numérico-reproducible). Durante esta secuencia COR está en contacto y se generan 46 W. El primer LOS es a las 15:05:51 UTC.

| UTC de misión | TM | Modo | Temperatura | Consumo | Decisión que debe quedar a la vista |
|---|---:|---|---:|---:|---|
| 15:01:00 | 31 | NOMINAL | 27,454 °C | 24 W | Quedan 04:51 de pase y el saldo es +22 W. |
| 15:01:00 | 32 | SAFE | 27,454 °C | 54 W | Se disparó la protección por el calefactor. La temperatura aún no alcanzó 45 °C. |
| 15:02:00 | 62 | SAFE | 41,133 °C | 54 W | Quedan 03:51 y faltan 8 W. Reconocer e identificar el circuito a aislar. |
| 15:02:00 | 63 | SAFE | 41,133 °C | 16 W | Aislamiento comprobado. El retorno sigue inhibido por temperatura. |
| 15:03:00 | 93 | SAFE | 35,525 °C | 16 W | Batería al 76,7245 %. Se puede solicitar retorno. |
| 15:03:00 | 94 | NOMINAL | 35,525 °C | 24 W | Confirmar cierre, revisar la secuencia y reconstruir el cambio. |

Como contraste, observar el hueco posterior a la pérdida de COR y la adquisición de USH a las 16:27:08 UTC. El cambio de estación debe ser inequívoco aun cuando el último valor de batería permanezca visible.

## Cartografía, gráficas y tablas

| Componente | Evidencia técnica | Criterio de rediseño |
|---|---|---|
| [Mapa y huella](../../socl/static/app.js#L683-L855) | Canvas con atlas local, proyección lineal longitud–latitud, grilla, tres sitios, huella esférica aproximada de 10° y traza de ±50 min. La traza se corta en el antimeridiano. La huella se omite cerca del polo. | Conservar posición, unidades y distinción por trazo continuo o discontinuo. Aclarar que la huella es aproximada. Evitar estirar el mapa al cambiar el ancho. Probar cruce de fecha, paso polar y solapamiento entre COR y el rótulo de la nave. |
| [Tendencias y gráfico histórico](../../socl/static/app.js#L606-L682) | Hasta 90 muestras recientes en minigráficos. El eje temporal usa marcas de misión. Cada serie ajusta su propia escala al mínimo y máximo y corta la línea si el intervalo supera 2 s. | Rotular unidad, intervalo y escala. Preservar huecos. Una pendiente grande en una escala estrecha puede representar una variación pequeña. Distinguir el límite de retorno de 38 °C del disparo a 45 °C. |
| [Listados y eventos](../../socl/static/app.js#L456-L504) | Las filas más recientes van primero. El gráfico usa orden temporal ascendente. Dos filas pueden compartir UTC. Los eventos incluyen hora real y simulada. | Conservar número de secuencia, precisión y signo. Alinear números a la derecha, separar el espacio de actor y detalle y evitar que una actualización cambie el registro que se está leyendo. |

## Ergonomía, identidad y accesibilidad

La marca de v1 emplea una órbita inclinada y dos puntos. La portada repite la imagen con luces y gradientes. En la consola, el mismo menta identifica selección, estado favorable, foco, enlaces y botones principales. El ámbar aparece en entrenamiento, iluminación y advertencias. Para Austral conviene reservar los colores de incidente para condiciones accionables. Dar jerarquía con alineación, peso, distancia y separadores. La retícula suiza se evalúa por la rapidez para seguir columnas y comparar valores.

### Tipografía y contraste

El [CSS](../../socl/static/style.css#L1-L44) combina Inter para lectura y Plex para cifras. El [registro de recursos](../../socl/web.py#L18-L26) sirve únicamente IBM Plex Mono latino de peso 500, aunque la regla CSS declara 100–900. IBM Plex Sans no forma parte de v1. En una integración posterior se deben servir localmente los pesos reales y comprobar Ñ, tildes, °, ×, ≤, ≥ y el signo menos. Usar Sans para etiquetas y Mono para tiempos, secuencias y magnitudes. Conservar coma decimal, unidades SI y cifras tabulares.

Se estimó el contraste a partir de los colores sRGB declarados, con la fórmula de [luminancia relativa de WCAG 2.2](https://www.w3.org/TR/WCAG22/#dfn-relative-luminance). Los resultados están redondeados a dos decimales y excluyen suavizado y superposiciones. Son comparaciones de pares declarados, sin certificación de accesibilidad.

| Par de colores de v1 | Relación | Lectura |
|---|---:|---|
| Texto principal `#F0F5FC` sobre panel `#111B28` | 15,83 a 1 | Buen margen para lectura sostenida. |
| Encabezado de tabla `#8398B1` sobre `#0F1824` | 6,03 a 1 | El tamaño de 10 px limita la lectura a distancia. |
| Texto de acción `#072B2A` sobre menta `#62E8CE` | 10,05 a 1 | Conservar contraste de la acción principal. |
| Título crítico `#FF878D` sobre `#261C28` | 7,12 a 1 | Conservar el código y el icono además del color. |
| Borde de control `#324359` sobre panel `#111B28` | 1,72 a 1 | Reforzar el contorno cuando sirva para reconocer un control. |
| Coordenada del mapa `#7893A9` sobre tierra `#23445B` | 3,19 a 1 | El rótulo de 9 px necesita fondo o mayor contraste. |

Tomar como referencias [4,5 a 1 en texto normal](https://www.w3.org/TR/WCAG22/#contrast-minimum), [3 a 1 para las señales visuales esenciales de controles y gráficos](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html) y [24 × 24 px CSS para objetivos de puntero, con las excepciones del criterio](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html). Los botones de velocidad miden 30 px de alto. Para interacción táctil frecuente conviene ampliar el área útil y conservar separación entre acciones.

### Teclado y asistencia

- **Conservar** formularios con etiquetas, controles nativos, foco visible, `role="alert"` para avisos y `role="status"` para mensajes breves. El diálogo nativo permite cancelar antes de confirmar.
- **Corregir en la futura interfaz** el foco de controles recreados durante el sondeo. [El renderizado](../../socl/static/app.js#L583-L605) intenta restaurarlo por ID, pero muchos botones dinámicos sólo tienen `data-command`. Mantener identidad estable incluso cuando una misma acción aparece en dos zonas.
- **Navegación** con `aria-current` para la ruta activa, `aria-pressed` para la velocidad y `aria-expanded` para el menú. Definir foco al abrir, cierre con Escape y retorno al activador. Asociar el título y la explicación al diálogo.
- **Alarmas** con anuncio de cambios de fase. Evitar que cada actualización de segundos o valores repita la alerta. Acompañar los bloqueos con su motivo textual.
- **Datos** con alternativa textual a las tendencias, nombre accesible para el gráfico principal, cabeceras asociadas y regiones desplazables identificadas. Probar lectura por teclado del historial y retorno al parámetro elegido.

### Adaptación por ancho

Los [puntos de corte](../../socl/static/style.css#L870-L1067) priorizan la pantalla de escritorio. Cada ancho exige revisar el acceso a la decisión operacional.

| Ancho CSS | Comportamiento actual | Control para Austral |
|---|---|---|
| ≥1650 px | Lateral de 246 px, mapa de hasta 500 px de alto y texto de tablas mayor. El cuerpo principal tiene máximo de 1710 px. | Evitar ampliar el mapa a costa de las excepciones. Mantener longitudes de lectura acotadas. |
| 1231–1649 px | Lateral de 218 px, dos columnas principales en relación aproximada 1,94 a 1. | Comparar a 1440 × 960 y 1366 × 768 con alarma activa. La cabecera debe mantener contexto al recorrer tablas largas. |
| 1021–1230 px | Lateral de 196 px, fecha oculta, menor espacio entre paneles. | Preservar fecha UTC en pases que crucen medianoche. Verificar textos largos. |
| 796–1020 px | Menú lateral desplegable y dos columnas. | Mantener rol y contexto sin abrir el menú. Comprobar foco y cierre. |
| 561–795 px | Columna única, parámetros en dos columnas y etiqueta de simulación oculta. | Priorizar simulación, estación, margen y acción pendiente antes del mapa. |
| ≤560 px | Controles en otra línea, lecturas apiladas y tablas con desplazamiento interno. | En 390 × 844 mostrar los datos de decisión en el primer tramo. Indicar que hay más columnas y conservar la referencia de la fila. |

## Límites de reutilización y verificación posterior

| Área | Conservar al integrar una propuesta aprobada |
|---|---|
| CSS (`socl/static/style.css`) y [JavaScript](../../socl/static/app.js#L18-L35) | Los colores y tipos aparecen en variables, estilos literales y Canvas. Sustituir únicamente la hoja de estilos dejaría la cartografía y los gráficos con la identidad previa. Unificar medidas y colores compartidos, conservando los colores semánticos de cada estado. |
| [Actualización de la consola](../../socl/static/app.js#L123-L226) | Sondeo cada 1,1 s con página visible y sin acción en curso. Las recargas forzadas se encolan. Mantener el estado de filtros, desplazamiento y foco, y distinguir petición pendiente, denegación y ausencia de respuesta. |
| [Interfaz de datos](../../socl/web.py#L172-L222) | Conservar `/api/state`, `/api/latest`, `/api/history`, `/api/events` y la acción con `code` y `rev`. Mantener origen local, sesión, protección CSRF, rol y catálogo. El servidor revalida contacto y condiciones aunque el operador haya abierto el diálogo antes de LOS. |
| [Recursos locales](../../socl/web.py#L87-L126) | Flask permite una lista concreta de archivos y una política de contenido de mismo origen. La consola carece de permiso para evaluar scripts dinámicamente. Las propuestas deben mantenerse separadas de las rutas operativas. Antes de integrar, verificar fuentes, iconos y activos contra el [inventario de paquetes y licencias](../../package-lock.json). |
| Open MCT (`socl/static/mct.html`) y adaptador (`socl/static/mct.js`) | Cliente 4.3.1 con tema propio, nueve canales, modos Realtime y Fixed, puntos sin interpolación, reloj UTC simulado y recuperación de muestras intermedias por secuencia. Comparte sesión, consulta cada segundo y vuelve a la portada ante 401 o 503. El adaptador carece de mandos. Aislar la excepción de scripts de `/mct`. El botón de retorno depende de una clase interna de esa versión. |
| [Prueba de aceptación](../../scripts/acceptance.cjs#L33-L146) | El ensayo usa `aside a.nav`, `data-command`, `#confirm .primary`, `#parameter`, `.archive`, `#map`, `#logout` y variables de la página. Conservar los contratos funcionales y revisar selectores si cambia la estructura. Mantener las aserciones de secuencia, contacto, rol y origen local. |

**Antes de aprobar una composición**, comparar el mismo instante, los mismos valores y el mismo tamaño de ventana en las tres opciones. Pedir al evaluador que ubique la última TM, indique el margen hasta LOS, identifique qué impide el retorno y encuentre la confirmación de la orden. Registrar errores y pasos de navegación. Tras la aprobación, verificar las ocho vistas con teclado, zoom, ambos roles, enlace perdido y una alarma reconocida. Las pruebas heredadas de v1 cubren el recorrido del escenario y dejan pendientes esas comprobaciones visuales y de accesibilidad.
