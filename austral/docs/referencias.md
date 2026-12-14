# SOCL Austral · Referencias visuales y criterios de diseño

**ÑANDÚ-1 · Exploración de interfaz · 12 de diciembre de 2026**

La elección entre las tres propuestas depende de la tarea que más convenga facilitar. **Meridiano** prioriza el pase en curso. **Folio** ordena el relevo de turno. **Vector** ayuda a localizar una anomalía y comprobar el efecto de una orden. Las tres deben distinguir la posición calculada de la última telemetría recibida.

Este documento relaciona imágenes, figuras y guías públicas con decisiones de diseño. Las aplicaciones a Austral son hipótesis para contrastar con la [auditoría de SOCL](auditoria.md). Las imágenes de referencia permanecen en sus fuentes. Ningún organismo citado avala el laboratorio.

## A · Meridiano

**Pregunta de turno** · ¿Cuánto contacto queda y qué información acaba de recibir tierra?

### Sala común y puesto individual

En la [panorámica de ESOC de J. Mai, publicada por ESA el 14 de septiembre de 2026](https://www.esa.int/media/main-control-room-at-esa-s-esoc), los monitores rodean a cada operador y las pantallas murales reúnen mapas, estado y telemetría. El par de fotos de Houston en la [diapositiva 13 de *Engineering with an Operations Mindset*, NASA](https://ntrs.nasa.gov/api/citations/20180007945/downloads/20180007945.pdf?attachment=true#page=13) permite comparar la vista general con el campo visual desde el puesto identificado como *Flight*.

**Aplicación** · Mantener nave, escenario, simulación, UTC de misión, velocidad del reloj y enlace en posiciones predecibles. En Meridiano, el mapa rectangular y la cuenta regresiva ocupan el campo principal. La columna lateral sostiene parámetros, unidades y hora de recepción. Al abrir una anomalía, el tiempo restante y el estado del enlace conservan su lugar.

### El mapa como herramienta de coordinación

La tercera foto de [*El SAOCOM 1B alcanzó su órbita definitiva*, CONAE, 2 de diciembre de 2020](https://www.argentina.gob.ar/noticias/el-saocom-1b-alcanzo-su-orbita-definitiva) muestra a Florencia Bene y Mauricio Bazan señalando la ubicación de los dos satélites en un visualizador de órbitas en Córdoba. El valor del ejemplo es la posibilidad de señalar una posición inequívoca y discutirla en común.

**Aplicación** · Rotular directamente la nave y las estaciones simuladas. Diferenciar el tramo calculado anterior del próximo mediante patrón de línea y leyenda. Una estación puede estar a la vista aunque otra tenga el enlace. Dar a la seleccionada una marca y un nombre legibles sobre el grafito.

**Límite cartográfico** · En la [proyección cilíndrica equidistante, USGS, capítulo 12, p. 90](https://pubs.usgs.gov/pp/1395/report.pdf#page=102), la retícula regular facilita ubicar latitud y longitud, pero distorsiona áreas y formas. Si se usa [`geoEquirectangular`](https://d3js.org/d3-geo/cylindrical#geoEquirectangular), cortar la traza en el antimeridiano. La distancia de enlace y los tiempos de adquisición y pérdida deben proceder del cálculo orbital.

## B · Folio

**Pregunta de turno** · ¿Qué estado recibe el equipo entrante y qué ocurrió durante la última ventana?

### Retícula, escala tipográfica y espacio en blanco

En [*Swiss Style forever*, Confederación Suiza, sección *A new profession*](https://www.aboutswitzerland.eda.admin.ch/en/swiss-style-forever-the-story-of-a-graphic-design-tradition) aparecen juntos el cartel de Armin Hofmann para *4 Bildhauer* de 1959 y la cubierta de *Grid systems* de Josef Müller-Brockmann de 1981. El afiche concentra el mensaje en tipografía negra sobre rojo. La cubierta combina título, campo naranja y una trama blanca que explicita las divisiones de la página. La [ficha de la editorial Niggli](https://niggli.ch/en/products/rastersysteme-fur-die-visuelle-gestaltung) describe retículas con distintas cantidades de módulos.

**Aplicación** · En Folio, alinear el título del parte, UTC, identificación de trama, tabla de pases y bitácora con pocos ejes comunes. Reservar la escala mayor a la información de turno. Usar tinta sobre marfil, con azul para la geografía. La retícula debe ser perceptible por las alineaciones aunque desaparezcan las líneas divisorias.

El sistema digital de los Ferrocarriles Federales Suizos publica una [escala tipográfica](https://digital.sbb.ch/en/design-system/lyne/design-tokens/typography/) y distingue [espacios fijos y adaptables](https://digital.sbb.ch/en/design-system/lyne/design-tokens/spacing/). Para Austral conviene conservar el ritmo interno de cada fila y adaptar los márgenes exteriores. Los valores numéricos se alinean por la derecha. UTC y secuencia ocupan columnas independientes para distinguir tramas con la misma hora.

### Qué queda fuera del hemisferio

La [figura 29 de *Map Projections — A Working Manual*, USGS, p. 147](https://pubs.usgs.gov/pp/1395/report.pdf#page=159) presenta tres vistas ortográficas del planeta. El ejemplo C muestra cómo el centro elegido curva meridianos y paralelos y comprime el borde del disco.

**Aplicación** · En el [mapa de Folio](../../socl/ui/drawing.js), el globo de acceso destaca el sur y la vista operacional sigue a la nave. Con [`geoOrthographic`](https://d3js.org/d3-geo/azimuthal#geoOrthographic), recortar el arco oculto y omitir los marcadores de la cara opuesta. Las estaciones que queden fuera del hemisferio conservan sus próximos pases en la tabla. La ocultación cartográfica y la pérdida de señal son fenómenos distintos.

## C · Vector

**Pregunta de turno** · ¿Qué subsistema explica la alarma y cómo compruebo que la intervención funcionó?

### Del equipo a la señal

En la [página 18 del dossier *Dawn at Ceres*, NASA/JPL](https://science.nasa.gov/wp-content/uploads/2023/09/dawn-ceres.pdf#page=18), la figura *Dawn spacecraft structure* usa un dibujo frontal, dos conjuntos solares y llamadas que identifican instrumentos y antenas. La misma lámina incluye una ilustración artística y una trayectoria. Cada representación responde a una pregunta diferente.

**Aplicación** · Un esquema original de ÑANDÚ-1 puede vincular paneles con generación, cuerpo con el nodo térmico y antena con el enlace. Identificarlo como esquema funcional. Asociar cada valor a una trama y evitar sugerir sensores por panel, actitud medida o una configuración mecánica que el simulador desconoce. El teclado inferior mantiene navegación y comandos en grupos distintos, con etiquetas y posiciones estables.

### Escalas y alarmas industriales

La [captura *Zoom user interface*, Tektronix 2 Series MSO, p. 49](https://download.tek.com/manual/2SeriesMSO_Help_077171603.pdf#page=49) marca el registro completo arriba, una selección dentro de ese registro y el detalle ampliado debajo. En [PlantPAx, ejemplo de nivel 1, p. 8](https://literature.rockwellautomation.com/idc/groups/literature/documents/wp/proces-wp023_-en-p.pdf#page=8), cada grupo reúne indicadores y tendencias. La [pestaña *Alarms*, p. 33 del manual de Rockwell Automation](https://literature.rockwellautomation.com/idc/groups/literature/documents/rm/proces-rm200_-en-p.pdf#page=33) destaca una fila mediante contorno, texto y triángulo.

**Aplicación** · Dar a cada señal una unidad, escala y referencia temporal. En Vector, reunir temperatura, consumo, estado del calefactor y límite de retorno. En Meridiano, comparar generación y demanda por los valores en vatios. Los minigráficos tienen escalas independientes y muestran la evolución de cada canal. Las advertencias deben seguir siendo identificables en escala de grises. Reconocer una alarma conserva su causa y agrega quién la reconoció.

## Criterios comunes de operación

| Referencia verificable | Decisión de interfaz |
|---|---|
| [NASA-STD-3001, vol. 2, §§ 10.2.1, 10.4.1.1, 10.4.2.2 y 10.4.2.3](https://www.nasa.gov/reference/10-0-crew-interfaces-vol-2/) | Identificar datos vencidos, agrupar mandos por tarea, acompañar el color con texto o forma y explicitar unidades. Distinguir una pausa del reloj, una ventana cerrada y una interrupción del servicio local. Es una referencia de factores humanos para tripulaciones. Aplicarla por analogía en tierra no acredita conformidad. |
| [NASA Open MCT, guía de usuario v1.0, capturas de intervalo fijo y tiempo real, pp. 23–24](https://nasa.github.io/openmct/static/files/Open_MCT_Users_Guide.pdf#page=23) | Mostrar el período consultado y si la vista sigue el reloj. Identificar UTC de misión y la fecha real de auditoría por separado. La guía ilustra el concepto temporal y pertenece a una versión anterior a la integrada en SOCL. |
| [Government Analysis Function, *Line charts*, figura 18](https://analysisfunction.civilservice.gov.uk/support/communicating-analysis/introduction-to-data-visualisation-e-learning/module-8-line-charts/) | La figura contrasta un hueco explícito con una línea que une los extremos. Cortar la curva donde faltan tramas. La órbita puede seguir calculándose durante el silencio de radio simulado. |
| [WCAG 2.2, contraste de texto](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), [elementos gráficos](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html), [foco visible](https://www.w3.org/WAI/WCAG22/Understanding/focus-visible.html) y [foco sin ocultar](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html) | Medir 4,5 a 1 para texto corriente y 3 a 1 para los componentes gráficos necesarios, considerando las excepciones aplicables. Recorrer las acciones con teclado y comprobar que el foco sigue visible ante la franja de alarmas y la navegación inferior. Son objetivos de revisión. |

## Identidad de Austral y contraste entre propuestas

El [signo de SOCL](../../socl/ui/brand/austral.svg) combina una abertura en V con una estrella de cuatro puntas. Sus trazos angulares tienen continuidad en los [símbolos de la consola](../../socl/ui/symbols.js). La familia [IBM Plex](https://github.com/IBM/plex) permite reservar Sans para la lectura y Mono para secuencias, datos y tiempos. Estos elementos dan continuidad a los tres diseños. El emblema identifica al laboratorio y queda fuera de la codificación de severidad.

### Contraste de la paleta inicial

Se calculó la [luminancia relativa sRGB de WCAG 2.2](https://www.w3.org/TR/WCAG22/#dfn-relative-luminance) y se dividió la luminancia mayor más 0,05 por la menor más 0,05. Los resultados corresponden a colores planos opacos de referencia, redondeados a dos decimales. El contraste local de líneas finas, capas translúcidas y fondos cartográficos requiere comprobación en pantalla.

| Frente | Fondo | Relación | Uso propuesto |
|---|---|---:|---|
| Marfil `#E5E6DF` | Grafito `#171B20` | 13,77 a 1 | Lecturas principales |
| Ámbar `#E99640` | Grafito `#171B20` | 7,33 a 1 | Acento puntual con rótulo |
| Azul `#648DB5` | Grafito `#171B20` | 4,96 a 1 | Texto de apoyo y trazas |
| Azul `#648DB5` | Marfil `#E5E6DF` | 2,78 a 1 | Rellenos secundarios. Usar tinta en los rótulos y en límites esenciales. |

### Ejercicio comparativo

Para comparar las propuestas conviene repetir el [mismo ejercicio térmico](../../README.md#primer-contacto) en una copia de prueba, mantener el tamaño de pantalla y registrar el tiempo de respuesta, cambios de vista y errores de interpretación.

| Momento | Pregunta al evaluador | Evidencia esperada |
|---|---|---|
| Inicio en pausa | ¿Qué estación recibe y cuánto queda del pase? | Córdoba, 4 min 51 s hasta la pérdida de señal. El reloj está detenido. |
| THM-01 tras avanzar 60 s | ¿Qué cambió en el balance? | 46 W generados frente a 54 W de demanda. El déficit es de 8 W. |
| Aislamiento inmediato | ¿Por qué sigue inhibido el retorno? | El consumo cae a 16 W. La lectura térmica aún supera 38 °C. |
| Recuperación | ¿Qué confirma el cambio de modo? | La trama 94 muestra el modo nominal. La secuencia la distingue de la trama anterior con igual UTC. |
| Fin de enlace | ¿Qué dato sigue vigente? | La geometría calculada avanza. Se conserva la última muestra recibida con su antigüedad. |

Estos son criterios propuestos para evaluar las interfaces. La comparación visual no sustituye una prueba con operadores ni permite inferir el desempeño de una sala real.
