# SOC-L · Austral y Meridiano

## Sistema visual de la etapa 9

El símbolo Austral y el nombre SOC-L identifican el laboratorio. Meridiano organiza el turno. ÑANDÚ-1 es el activo simulado. Se conserva la nomenclatura interna de paquetes, permisos, clientes y formatos de intercambio.

[Bienvenida](docs/etapa9/capturas/inicio.png) · [Academia](docs/etapa9/capturas/academia.png) · [Puesto](docs/etapa9/capturas/hub.png) · [Meridiano](docs/etapa9/capturas/meridiano.png) · [Estudio de referencias y comparativa](docs/etapa9/visual.md).

La fuente de valores es [austral.css](socl/ui/austral.css). Los componentes específicos viven en [inicio.css](socl/campus/web/inicio.css), [hub.css](socl/campus/web/hub.css) y [vector.css](socl/avanzado/vector.css). El selector **Aa** usa [austral.js](socl/ui/austral.js).

| Uso | Oscuro | Guardia | Claro |
| --- | --- | --- | --- |
| Fondo y placa | #11181C / #182226 | #161716 / #20201E | #E0E5E4 / #F6F7F2 |
| Texto principal y secundario | #E5E7DF / #B0C2C8 | #DEDACF / #BAB7AC | #18272B / #354E53 |
| Acción y referencia técnica | #F2AB4C / #90D6DC | #EFB373 / #ACCFCD | #894000 / #075865 |
| Apto y condición crítica | #9BD9BB / #FF9A82 | #9BD9BB / #FF9A82 | #0E594A / #A52416 |

- En IBM Plex Sans se leen objetivos, acciones y explicaciones. IBM Plex Mono conserva la alineación de cifras, secuencias, tiempos, códigos de canal y etiquetas del instrumento. Escalas de lectura de 100, 112, 125, 150 y 200 por ciento. La tipografía ampliada puede extender la página verticalmente.
- Componer en múltiplos de 4 px, con separaciones de 8, 12, 16 y 24 px. Divisores de 1 px y corte de placa de 13 px. Las áreas de consulta admiten desplazamiento explícito en tablas o barras densas. Mantener visibles los nombres de las acciones y el foco al navegar por teclado.
- Inicio organiza seis destinos en dos niveles. Sus imágenes son editoriales. El estado del supervisor se informa en texto aparte. La Academia ofrece índice, clase, objetivos, glosario, práctica y evaluación. El Hub concentra los puestos, permisos, ayudas y entregas de un ejercicio.
- El resumen de vuelo ubica el mapa y la nave en el centro de lectura, el contacto y las alarmas al costado y el historial bajo los indicadores. En la vista estrecha las placas pasan a una columna. El mapa distingue pasado y previsión con trazo continuo y discontinuo. El esquema SVG identifica los subsistemas mediante sigla, figura y estado. Activar una etiqueta abre Nave.
- Conservar unidad, calidad y secuencia. Si faltan lecturas se identifica la ausencia y se conserva la fecha de la última recepción. Las alertas llevan texto además de color. El reloj que interpola se distingue con ≈. Una anomalía de presentación puede discrepar del archivo y debe investigarse.
- Las herramientas externas conservan sus interfaces nativas. El complemento del proveedor de Open MCT explica los canales y relojes sin cambiar sus datos. Ninguna imagen editorial se interpreta como telemetría.

## Archivo de diseño de la escuela clásica

**Diseño aprobado e integrado.** [Iniciar.cmd](Iniciar.cmd) abre la propuesta A en el entorno de trabajo habitual. [Manual de las ocho vistas](docs/manual.md#recorrido-por-meridiano) · [Pruebas y capturas](docs/pruebas.md) · [Auditoría de v1](austral/docs/auditoria.md) · [Referencias](austral/docs/referencias.md)

![Meridiano en la primera pasada de Córdoba](docs/capturas/mision.png)

La versión aprobada se desarrolla en `design/meridiano`. La consola original se conserva en `19a91b4` y la presentación de las propuestas en `ea32a49`. Folio y Vector quedan como alternativas históricas, accesibles sólo desde el [comparador](austral/revision.html).

La firma de Austral reúne una estrella austral en una abertura angular, coordenadas de lectura estable y una distinción visible entre lo **calculado** en tierra y lo **recibido** de ÑANDÚ-1. Al perder el enlace, la geometría sigue avanzando. La última trama conserva número, valor, unidad y antigüedad.

### Cómo repetir la comparación histórica

1. Abrí [revision.html](austral/revision.html) directamente desde el disco. Elegí Misión, Historial o Acceso. Ampliá cualquier imagen con clic o Intro. Las flechas izquierda y derecha cambian de propuesta, **Ver al 100 %** permite inspeccionar el detalle y Escape vuelve a la comparación. Las capturas se pueden recorrer sin conexión.
2. Para operar, ejecutá [Austral.cmd](Austral.cmd) desde la carpeta del proyecto. Abrí [la revisión local](http://127.0.0.1:8787/) y elegí A, B o C. La terminal muestra la contraseña temporal de `operador`. Si el puerto ya está ocupado, `.\Austral.cmd --port 0` elige otro libre. En ese caso usá la dirección de la terminal.
3. Las tres rutas comparten la sesión de ese navegador y una misión temporal. Usá el enlace **Austral** para cambiar de composición manteniendo el ejercicio. Para volver a ver el acceso, cerrá la sesión. Para descartar la misión completa, presioná Ctrl+C en la terminal. Al reiniciar se genera otra clave.
4. El inicio interactivo corresponde a la **trama 31**, 15:01:00 UTC. Las capturas muestran el estado posterior al ejercicio de recuperación, **trama 94**, 15:03:00 UTC. El procedimiento reproducible figura al final.

[Austral.cmd](Austral.cmd) usa otra instancia local, un archivo temporal en `.local\tmp` y una sesión separada por puerto. El entorno reutiliza las dependencias del laboratorio. Ningún lanzador de Austral apunta a la misión de trabajo.

## 1 · Decisión de diseño

| Propuesta | Tarea prioritaria | Organización de la información | Coste de esa decisión |
|---|---|---|---|
| **A · Meridiano** | Vigilar un pase y anticipar su fin | Pestañas horizontales, planisferio, estación y cuenta regresiva contiguas a cuatro canales. Horarios y eventos debajo. El historial maximiza el eje temporal. | La traza ocupa el mayor espacio. Para profundizar en la nave se abre Salud. |
| **B · Folio** | Entregar el turno | Índice de ocho destinos, parte en marfil, identificación grande de misión, globo y lecturas con mínimos y máximos destacados en el historial. | El globo muestra un hemisferio. Para comprobar las demás estaciones se consulta la tabla. La bitácora resumida muestra tres entradas. |
| **C · Vector** | Diagnosticar un cambio de estado | Botonera inferior, diagrama de enlace, esquema anotado de la nave y columna de señales. El historial permite pasar de un canal a otro con el índice visible. | El mapa es de contexto. Órbita ofrece la lectura geográfica amplia. En equipos bajos se desplaza el contenido para ver toda la bitácora. |

**Criterio adoptado.** Meridiano prioriza el seguimiento del pase. La traza geográfica, la cuenta regresiva y la telemetría permanecen visibles simultáneamente. El color ámbar fija la atención sobre el tiempo disponible y la pestaña activa. En las vistas de detalle, cada grupo conserva esos mismos ejes y escalas. Las capturas que siguen documentan las propuestas originales en la trama 94.

| Pantalla | Meridiano | Folio | Vector |
|---|---|---|---|
| Misión | [A · Misión](austral/capturas/a-mision.png) | [B · Misión](austral/capturas/b-mision.png) | [C · Misión](austral/capturas/c-mision.png) |
| Telemetría | [A · Historial](austral/capturas/a-historial.png) | [B · Historial](austral/capturas/b-historial.png) | [C · Historial](austral/capturas/c-historial.png) |
| Autenticación | [A · Acceso](austral/capturas/a-acceso.png) | [B · Acceso](austral/capturas/b-acceso.png) | [C · Acceso](austral/capturas/c-acceso.png) |

## 2 · Marca y dibujo técnico

### Icono oficial de SOCL Austral

<img src="socl/ui/brand/austral.svg" alt="Estrella austral y abertura angular en ámbar" width="78" height="72" />

El [SVG original del comparador](socl/ui/brand/austral.svg) identifica el acceso local y federado, las vistas de la consola, Open MCT y las tres propuestas de Austral. El [portal de Keycloak](docs/identidad/README.md#icono-del-portal-de-autenticación) lo usa también en la cabecera. Conservá juntos la abertura y la estrella de cuatro puntas, el ámbar `#E99640`, la proporción 52 × 48 y el fondo transparente. No lo gires, le agregues efectos ni lo uses para indicar estado.

| Recurso en [socl/ui/brand](socl/ui/brand/) | Uso |
|---|---|
| [austral.svg](socl/ui/brand/austral.svg) | Original vectorial. Primera opción para pestañas y espacios reducidos. |
| [austral-32.png](socl/ui/brand/austral-32.png) | Alternativa de 32 × 32 px para navegadores sin favicon SVG. |
| [austral-180.png](socl/ui/brand/austral-180.png) | Acceso en la pantalla de inicio mediante `apple-touch-icon`. |
| [austral.ico](socl/ui/brand/austral.ico) | Reúne 16, 32 y 48 px. SOCL lo sirve en `/favicon.ico` para clientes que buscan esa ruta. |
| [Firma sobre grafito](socl/ui/brand/socl.svg) y [firma en tinta sobre marfil](socl/ui/brand/socl-tinta.svg) | Marca completa de 194 × 48 unidades para las cabeceras y el acceso. |

SOCL anuncia primero el PNG de 32 px y después el SVG con `sizes="any"`. El ICO queda disponible en su ruta convencional porque, al anunciar los tres formatos, Chrome eligió el ICO en las pruebas.

**Firma.** Las letras se dibujan mediante cortes rectos y chaflanes. Mantené la relación de aspecto y dejá al menos un cuarto de la altura de la firma libre alrededor. Usala en consola a partir de 105 px de ancho.

### Dibujo técnico

- **Iconografía.** [Trazos originales](socl/ui/symbols.js) sobre caja de 24 × 24, trazo de 1,65 unidades, extremos cuadrados y uniones en ángulo. Usar 18 px en la interfaz y 14–15 px como apoyo de un enlace. El retículo abre Misión, el pulso indica Salud, la antena identifica las estaciones y la curva abre el historial. Un icono con etiqueta visible queda oculto al lector de pantalla. Un mando sin texto necesita nombre accesible.
- **Plano funcional.** El [esquema vectorial de ÑANDÚ-1](austral/ui/nandu.svg) ocupa una caja 800 × 410. Las llamadas se alinean al mismo sistema de coordenadas. El marcador cuadrado termina en el subsistema asociado. Las señales eléctricas y térmicas provienen de la última TM. El enlace proviene de la geometría actual. El dibujo es ilustrativo, sin escala, orientación medida ni sensores individuales por panel.

## 3 · Color

La fuente de las variables es [style.css](socl/ui/style.css). Las tres hojas de propuesta asignan roles según el fondo. Los lienzos usan la misma paleta en [drawing.js](socl/ui/drawing.js). Todo fondo de interfaz es plano, con esquinas rectas y sin sombras. Los acentos funcionan con rótulos, patrones y cambios de forma.

| Variable | Valor | Función |
|---|---|---|
| `--graphite` | `#171B20` | Plano general de Meridiano, fondo de instrumento en Vector, tinta de Folio |
| `--steel` | `#252B32` | Estructura y franjas de mandos, plano general de Vector |
| `--ivory` | `#E5E6DF` | Texto y símbolos en oscuro, soporte de Folio |
| `--amber` | `#E99640` | Firma, mando activo, foco y punto de interés. El texto sobre ámbar usa grafito |
| `--orbital` | `#648DB5` | Tierra, referencias orbitales y divisiones de instrumento |

| Rol CSS | Meridiano | Folio | Vector |
|---|---|---|---|
| `--bg` / `--inset` | Grafito / acero | Marfil / `#D5D9D5` | Acero / grafito |
| `--fg` / `--muted` | Marfil / `#B5BFC7` | Grafito / `#47515B` | Marfil / `#B5BFC7` |
| `--rule` / `--edge` | `#46515A` / `#7E8A94` | `#A2AAA8` / `#616A6C` | `#51606B` / `#7E8A94` |
| `--accent` / `--blue` | Ámbar / `#96BADB` | `#244D74` / `#314F6C` | Ámbar / `#96BADB` |
| `--critical` / `--signal` | `#FF8880` / `#401F20` | `#961E20` / `#F2D8D2` | `#FF8880` / `#401F20` |

**Severidad.** El rojo se reserva para una condición crítica, su alarma y el registro de esa condición. El modo nominal se lee en color de texto. Las advertencias y los errores de formulario usan el acento y una explicación. El azul orbital sobre marfil alcanza 2,78 a 1. Para texto, foco y líneas esenciales sobre marfil se usan tinta o azul oscuro.

## 4 · Tipografía, escala y retícula

| Uso | Familia, peso y tamaño | Composición |
|---|---|---|
| Interfaz y mensajes | IBM Plex Sans, 400–500, 14–16 px | Interlínea de base 1,35. Verbos en voseo para las instrucciones y en infinitivo para botones |
| Rótulos de instrumento | Sans 600 o Mono 500, 11–13 px | Mayúsculas breves, espaciado 0,05–0,09 em. Sólo para contexto, unidad o identificación |
| UTC, AOS, LOS, secuencias, magnitudes | IBM Plex Mono 500, 13–32 px | Cifras tabulares. Hora de 24 horas con segundos. Secuencia separada de la hora |
| Datos en tablas | Mono 500, 13 px | Alinear las magnitudes a la derecha en el archivo. Mantener la precisión del canal. Signo y unidad junto al valor o en la cabecera |
| Encabezados | Sans 500–600, 17–43 px | Interlínea 1,1. Folio amplía la identificación de la misión hasta 98 px y la variable hasta 80 px |

Usar `--sans` para lectura y `--mono` para magnitudes. La coma separa decimales. La temperatura muestra dos decimales, el bus tres, generación y consumo uno. Los datos técnicos conservan sus unidades. Evitar saltos entre cifra y unidad. El conjunto latino incluye tildes, ñ, grado y signos españoles.

El ritmo base es de 4 px. Usar 4–8 px entre elementos del mismo mando, 10–16 px entre grupos y 20–24 px para cambiar de jerarquía. Los filetes interiores miden 1 px, los ejes de Folio 2 px. Los bordes funcionales usan `--edge` y las divisiones de apoyo `--rule`. Las excepciones de 1–3 px corrigen alineaciones ópticas y espacios entre trazos.

| Regla | [A · Meridiano](socl/ui/meridiano.css) | [B · Folio](austral/ui/folio.css) | [C · Vector](austral/ui/vector.css) |
|---|---|---|---|
| Columnas de escritorio | 1,95 / 1 | 1,08 / 1,55 / 1 | 0,86 / 2,06 / 1,01 |
| Margen lateral `--side` | 18–44 px | 16–84 px | 12–32 px |
| Calle entre columnas | 16 px | 2,6 % del ancho de ventana | 10 px |
| Interior `--pad` | 20 px | 20 px o al ras del eje | 15 px |
| Altura `--row` | 35–52 px | 37–52 px | 35–48 px |

El ancho de consola se limita a 2100 px. Entre 940 y 1120 px cada variante redistribuye paneles según sus mínimos de lectura. Hasta 760 px se apila la operación. Meridiano permite desplazar las pestañas, Folio reduce el índice a dos líneas y Vector muestra dos filas de cuatro destinos. En Vector, la botonera pierde la posición fija en ventanas de hasta 520 px de alto. Las tablas se desplazan dentro de su propio límite. En móvil el gráfico técnico deja sus valores a la columna de telemetría para evitar superposiciones.

## 5 · Instrumentos y componentes

| Componente | Contrato de lectura e interacción |
|---|---|
| Acceso | Identificar el laboratorio y la misión simulada antes de pedir credenciales. Etiquetas visibles, foco en contraseña y error junto a los campos. La operación habitual usa las cuentas del escenario activo. Sólo el formulario de revisión menciona una clave temporal. |
| Cabecera | Mantener simulación, nave, usuario y rol, reloj de misión, modo, enlace, secuencia y edad. La velocidad seleccionada queda marcada. El reloj en pausa y la antigüedad de la trama son indicadores distintos. |
| Navegación | Ocho destinos en orden estable. Selección marcada con `aria-current` y tratamiento de superficie. La firma vuelve a Misión. Cada canal abre su historial. La flecha junto al título lleva al detalle. |
| Ventana de contacto | Con enlace, mostrar estación activa, tiempo hasta LOS, azimut, elevación y alcance. Sin enlace, rotular la siguiente estación y cuánto falta para AOS. La escala de 20 intervalos indica la fracción de la ventana transcurrida. Las marcas extensas señalan cuartos. |
| Planisferio y globo | Traza pasada continua y prevista discontinua, 50 minutos a cada lado. Los puntos marcan intervalos de diez minutos. Retícula cada 15°. Cuadrado para estación, centro lleno para la seleccionada y anillo para la nave. Mapa plano con corte en el antimeridiano. El contorno azul delimita una huella aproximada con máscara de 10° y se omite cuando abarca un polo. El globo recorta la cara oculta. Las distancias se leen en los datos del simulador. |
| Diagrama de enlace | Norte arriba, este a la derecha. El borde representa 0° de elevación y el centro 90°. Los anillos intermedios marcan 30° y 60°. El vector representa la estación elegida. En ausencia de enlace desaparece la dirección y queda el rótulo de estado. |
| Telemetría | Nombre, valor, unidad y tendencia. Cada minigráfico se ajusta al rango de su canal. Comparar magnitudes por sus valores. Las curvas se interrumpen ante huecos de más de dos segundos. Conservar la secuencia cuando varias muestras tengan la misma hora. |
| Historial | Parámetro e intervalo visibles, consulta de hasta 20.000 tramas, fecha inicial y fecha final si cambia el día. Última, mínima y máxima se calculan sobre las filas recibidas del intervalo. La tabla ordena las más recientes primero y pagina de 50 en 50. Identificar una consulta vacía o recortada. |
| Referencia térmica | Si la curva cruza los 38 °C, marcar el umbral de retorno con guiones y texto. El permiso de retorno también depende de la batería, el reconocimiento, la condición del calefactor y el enlace. Prevalece la validación del simulador. |
| Bitácora | Hora, tipo de evento y detalle con acceso al registro. Mantener separadas la UTC de misión y la UTC real de auditoría en el detalle. El resumen de mando se limita a los eventos recientes disponibles. |
| Mandos | Separar navegación, reloj, ejercicio y telecomandos. Conservar confirmación con explicación de la consecuencia, foco inicial en Cancelar y órdenes inhibidas cuando corresponde. La verificación de un mando se consulta en la bitácora y en la trama. |

## 6 · Estados y accesibilidad

| Condición | Respuesta esperada |
|---|---|
| Nominal o en pausa | Etiquetas explícitas y velocidad seleccionada con `aria-pressed`. El reloj de la simulación puede detenerse mientras el servicio local continúa activo. |
| Sin contacto | Indicar última estación receptora, edad y motivo del bloqueo. Distinguir la TM retenida de las posiciones calculadas. Mantener la cuenta hasta el siguiente pase. |
| Alarma crítica | Mostrar causa, estado seguro, valores relevantes y siguiente acción. Tras el reconocimiento, conservar causa y responsable hasta la recuperación confirmada. La región de alerta evita repetir la edad en cada sondeo. |
| Sin actualización | Mostrar el aviso de desconexión e inhibir los mandos. Conservar el último estado recibido hasta que se recupere la comunicación. |
| Consulta vacía o incompleta | Mensaje textual para ampliar o acotar el periodo. El archivo y Open MCT siguen disponibles para inspección. |
| Sesión de lectura o vencida | El rol controla los permisos. Al vencer la sesión se requiere autenticación. La consola de revisión inicia con un operador temporal. |
| Foco, selección o inhibición | Contorno de foco de 3 px separado 2 px. Conservar el foco al repintar controles. El estado deshabilitado usa el atributo nativo. La selección tiene línea, relleno o inversión y semántica accesible. |

Se toman como objetivos los [criterios WCAG 2.2](https://www.w3.org/TR/WCAG22/) de 4,5 a 1 para texto normal, 3 a 1 para texto grande y componentes gráficos esenciales, navegación por teclado, foco visible y destino mínimo de 24 × 24 px con las excepciones del criterio. Los mandos habituales tienen al menos 34 px de alto. El envío del acceso tiene 48 px. Un enlace de salto lleva al contenido. Los gráficos tienen nombre y valores equivalentes en los paneles o tablas.

**Contraste calculado con colores opacos.** Marfil sobre grafito alcanza 13,77 a 1 y sobre acero 11,37 a 1. Ámbar sobre grafito alcanza 7,33 a 1 y sobre acero 6,05 a 1. El acento de Folio sobre marfil alcanza 7,00 a 1. El texto crítico sobre su fondo alcanza 6,33 a 1 en oscuro y 6,20 a 1 en claro. La [investigación](austral/docs/referencias.md) describe el cálculo y las referencias de ergonomía.

**Límites de la validación.** Las mediciones de color y el ensayo de Chromium cubren una parte de la accesibilidad. Falta evaluar el conjunto con lector de pantalla, ampliación, alto contraste del sistema y operadores reales. Los trazos finos sobre cartografía y la visibilidad del foco en tablas desplazables requieren revisión específica. El ensayo automatizado de la consola prueba ambos roles. Los prototipos comparativos se ensayan con operador.

## 7 · Implementación, procedencia y prueba

La [estructura de acceso y navegación](socl/ui/index.html), el [cliente de la consola](socl/ui/app.js), las [vistas compartidas](socl/ui/surfaces.js) y los [instrumentos](socl/ui/drawing.js) componen Meridiano. El cliente conserva la sesión, las consultas, los diálogos y las acciones existentes. El [comparador](austral/preview.py) utiliza la misma base y configura sus variantes desde [mount.js](austral/ui/mount.js). La consola de operación no carga ese archivo.

| Vista | Aplicación de Meridiano |
|---|---|
| [Acceso](docs/capturas/acceso.png) | Firma y red en el planisferio. Datos de la cuenta a la derecha. |
| [Misión](docs/capturas/mision.png) | Trazas, margen de contacto, lecturas, ventanas y bitácora. [La alarma](docs/capturas/alarma.png) se presenta debajo del reloj. |
| [Salud](docs/capturas/salud.png) | Cinco tendencias con unidades y última recepción. Requisitos de entrada y salida del modo seguro junto a la acción. |
| [Estaciones](docs/capturas/terreno.png) | Geometría de la red y ocho ventanas previstas, incluida la duración y el cambio de fecha. |
| [Órbita](docs/capturas/orbita.png) | Mapa amplio junto al modelo orbital. La predicción de pases se consulta debajo. |
| [Enlace](docs/capturas/enlace.png) | Geometría y recepción en columnas separadas. Mandos y evidencia reciente alineados debajo. |
| [Eventos](docs/capturas/eventos.png) | Número, UTC de misión y UTC real en columnas estables. Prioridad para la causa y el actor. |
| [Seguridad](docs/capturas/seguridad.png) | Integridad, permisos, comprobación y recursos locales. Separación del servicio de reloj y la velocidad simulada. |
| [Historial](docs/capturas/historial.png) | Filtros, tendencia y extremos, seguidos por la tabla paginada. |
| [Open MCT](docs/capturas/ingenieria.png) | [Cabecera y tema Meridiano](socl/ui/mct.css) sobre el cliente de ingeniería. Conserva las herramientas nativas y el adaptador de lectura. En el primer acceso con poco ancho, el inspector y el árbol se pliegan según el espacio disponible. |

### Construcción local

Editá los archivos fuente en [socl/ui](socl/ui). [El empaquetador](socl/frontend.py) incorpora Sans, reúne los scripts y combina los estilos al iniciar la aplicación. En `socl/static` se conserva el adaptador de Open MCT y se excluyen de Git los cuatro archivos generados. La consola y el comparador sirven la misma colección de [recursos de marca](socl/ui/brand/). Las rutas relativas de la galería permiten abrirla también desde disco.

### Generación y caché de los iconos

Mantené el SVG como única fuente para [generar las variantes](scripts/iconos.cjs). Con las dependencias de prueba y Chromium disponibles, ejecutá desde la raíz del proyecto.

```powershell
node scripts/iconos.cjs
node scripts/iconos.cjs --check
.\.venv\Scripts\python.exe -B -m socl.frontend
```

La primera orden centra el signo en cada cuadrado transparente sin deformarlo y actualiza `?v=` en las cuatro páginas con los primeros 12 caracteres del SHA-256 del SVG. La segunda comprueba los archivos sin modificarlos. La tercera publica los HTML de la consola. Guardá las variantes junto al original para que el arranque habitual funcione sin Node ni conexión.

Keycloak usa una huella de los recursos del tema en la ruta de acceso. Si el proveedor ya está en marcha, [actualizá el tema](docs/identidad/README.md#icono-del-portal-de-autenticación). Para verificar la caché, volvé a abrir la consola y el portal en el mismo perfil del navegador con la caché habilitada. En la pestaña Red, verificá la URL de `austral.svg` y cotejá la respuesta con el original. Una recarga normal debe conservar la estrella en ambas pestañas.

**Verificación del 13/12/2026.** Con la caché habilitada, Chrome actualizó las entradas de la consola y del portal que ya había visitado antes del cambio. Chrome y Edge guardaron los mismos mapas de 16 y 32 px para el SVG de ambos sitios. Se comprobó también la cabecera de Keycloak en [escritorio](docs/identidad/portal-austral.png) y [móvil](docs/identidad/portal-austral-movil.png).

### Recursos y licencias

| Recursos locales | Distribución y licencia |
|---|---|
| IBM Plex Sans variable, latino, 100–700 | Fontsource Variable 5.3.1 · [SIL OFL 1.1](socl/ui/OFL-Sans.txt) |
| IBM Plex Mono latino, 500 | Fontsource 5.3.2 · [SIL OFL 1.1](austral/ui/fonts/OFL-Mono.txt) |
| Proyección y trazado | [D3 Geo 3.1.1](socl/ui/vendor/d3-geo.LICENSE), [D3 Array 3.2.4](socl/ui/vendor/d3-array.LICENSE) e [InternMap 2.0.3](socl/ui/vendor/internmap.LICENSE) |
| Geografía | World Atlas y TopoJSON del [entorno existente](package-lock.json). Los mapas usan los recursos locales del laboratorio. |

### Reproducir la comparación

Ejecutar desde PowerShell desde la raíz del proyecto con el entorno local del proyecto y Chromium de Playwright disponibles.

```powershell
.\Probar.cmd
.\ProbarAustral.cmd
```

La primera orden ejecuta las 31 pruebas originales. La segunda ejecuta [tres misiones descartables](austral/probar.py) y el [recorrido de navegador](austral/probar.cjs). Para conservar las capturas de referencia durante otra prueba, usar `.\ProbarAustral.cmd --salida .local/austral-prueba`.

1. A 1600 × 1000 px, escala 1, registrar el acceso con la contraseña vacía. Ingresar, comprobar la trama 31 y cancelar una confirmación sin cambiar la revisión.
2. Simular la falla térmica, avanzar 60 s y verificar THM-01. Reconocer, aislar, avanzar 60 s y confirmar el retorno. Capturar la misión en pausa a las 15:03:00 UTC del 12/12/2026. Abrir Temperatura y registrar las mismas 94 tramas.
3. Comprobar filtros, paginación, carga de ambas fuentes, ocho vistas, Open MCT, pérdida y recuperación de señal, cruce de medianoche, cierre de sesión y verificación del archivo. Bloquear solicitudes fuera del origen de prueba.
4. Comprobar el ancho del documento en las tres vistas prioritarias a 360, 390, 820, 1024, 1180, 1366 y 1600 px. En las demás vistas se comprueba el ancho de escritorio y de 390 px. Los nueve PNG se guardan en [capturas](austral/capturas) al completar los recorridos.

La [lámina de comparación](austral/comparacion.png) corresponde a la galería de Misión a 1800 px de ancho. Para revisarla, comparar el tiempo hasta LOS de Córdoba, la última temperatura y la trama de verificación. En la captura de referencia son **00:02:51**, **35,52 °C** y **94**.

### Registro de verificación · 12/12/2026

- Pasaron las 31 pruebas originales y los tres recorridos de Chromium descritos arriba. Open MCT mostró una advertencia de rendimiento WebGL durante la lectura de píxeles. La comprobación de la trama 94 y la representación del canal terminaron correctamente.
- En ensayos adicionales con archivos temporales se probó un observador en las tres propuestas. Los mandos permanecieron inhibidos en Misión, Salud, Seguridad, Enlace e Historial. Con operador se interrumpió la recepción de estado en el navegador, se comprobó el bloqueo visual y se recuperó la conexión. Se verificó que el foco siguiera en Pausa al avanzar el reloj.
- Se probó el comparador desde disco y desde el servidor local. Se verificaron las nueve imágenes, los cambios de pantalla y propuesta, la ampliación, Escape y la vuelta desde el acceso. Estos ensayos adicionales son independientes de los dos comandos anteriores.

### Verificación de la versión integrada

El [registro de aceptación](docs/pruebas.md) conserva el recorrido operativo y las evidencias de Meridiano. Para repetirlo, usá `.\Probar.cmd navegador`. La comparación histórica de los tres diseños sigue separada.
