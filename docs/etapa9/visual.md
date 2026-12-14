# SOC-L · Evaluación visual del 14 de diciembre

## Referencias y decisiones

El titular aportó dos composiciones de referencia. Se reutilizó el símbolo Austral que ya pertenecía al proyecto. Se redibujó el rótulo con guion, se trazaron los iconos y el esquema vectorial de ÑANDÚ-1 y se produjo una lámina original de ilustraciones de portada con generación de imágenes. Estas escenas son editoriales. La ilustración orbital no representa la posición de la nave. La consola, sus leyendas, límites, diagramas y estados usan lecturas del libro. Ninguna imagen de terceros se distribuye con la aplicación.

- [Territory Studio · The Martian](https://territorystudio.com/project/the-martian/) y [pantalla MAV](https://territorystudio.com/wp-content/uploads/2018/09/Films_Martian_MAV_B_001.jpg). Se estudió la distribución de indicadores alrededor de un cuerpo central y la separación de controles del instrumento. La página de nave enlaza sus grupos de parámetros desde el esquema.
- [Harrison Vincent · The Expanse](https://www.harrisonvincent.com/works/the-expanse). Se observó el uso de capas geográficas con un foco identificado y lecturas marginales. En el mapa la trayectoria pasada es continua y la prevista, discontinua. La posición actual se distingue por forma.
- [Michael Rigley · Cyberpunk 2077](https://www.michaelrigley.com/work/cyberpunk-2077/). Se revisaron las exploraciones de navegación y rotulación. En SOC-L la selección se lee por superficie, nombre y posición. Las guías finas ordenan funciones. Se excluyen brillos, parpadeos y distorsión.
- [Eric Bellefeuille · Deus Ex](https://www.behance.net/gallery/2465641/Deus-Ex-Human-Revolution-User-Interface). [Alex Richer, programador de los menús e indicadores](https://www.alexricher.com/games/deus-ex-human-revolution/), describe en «UI / Visual Identity» la continuidad del dorado sobre negro y de los contornos angulares entre indicadores y menús. En SOC-L se puede comparar la forma de las pestañas de [Misión](capturas/meridiano.png) y [Planificación](capturas/planning.png). La angularidad del puesto y la distribución de la bienvenida proceden de las imágenes del titular.
- [Vladimír Vilimovský · Cyberpunk 2077](https://www.behance.net/gallery/118663901/Cyberpunk-2077User-Interface-%28Part-1%29). En el [apartado 04 de la segunda parte](https://www.behance.net/gallery/133185623/Cyberpunk-2077User-Interface-%28Part-2%29), el autor explica la ambigüedad de usar el rojo como color habitual cuando también se necesita indicar fallas o batería baja. En Meridiano se puede comprobar cómo una [alerta crítica](../../socl/avanzado/turno.css) cambia de color en el borde izquierdo. El [texto de la alerta](../../socl/avanzado/turno.js) distingue por separado si sigue activa y si alguien la reconoció.
- [MIT OCW](https://ocw.mit.edu/), [CS50](https://cs50.harvard.edu/x/) y [Web Security Academy](https://portswigger.net/web-security/learning-paths) orientan la división por temas, secuencia de lecciones y aplicación práctica. Hay un itinerario de lectura con requisitos, una comprobación teórica y un salto explícito a la preparación de un ejercicio. No se ejecuta una práctica al contestar.
- Se toman como guía [WCAG 2.2](https://www.w3.org/TR/WCAG22/) y [contraste de texto](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html). El objetivo de contraste para texto corriente es 4,5 a 1. Se debe comprobar además el contenido sobre fotografía, la navegación por teclado, el orden de lectura y las vistas del software de terceros. No se declara conformidad.

Las dos galerías originales de Behance dieron HTTP 400 en el navegador aislado. Las observaciones sobre esos juegos se apoyan en las descripciones públicas de sus autores y del programador, con los textos de Behance consultados en el índice público. No se pudo comprobar visualmente cada lámina.

## Prototipos funcionales antes de extender la identidad

| Superficie | Antes | Propuesta | Observación y corrección |
| --- | --- | --- | --- |
| Inicio | Tk de preparación y [Hub](capturas/antes-hub.png) | [Bienvenida](capturas/propuesta-inicio.png) | El diagnóstico de Tk se accionó con Computer Use. Los destinos se probaron con Chromium. Se distingue la imagen editorial del estado sin misión. La primera medición de inicio del servidor tardó 5,028 s. Al omitir resolución inversa del nombre local tardó 0,094 s. |
| Meridiano | [Resumen](capturas/antes-meridiano.png) | [Prototipo a T+60](capturas/propuesta-meridiano.png) | El prototipo se aplicó en una sesión privada sobre HTML servido por Control. Mostró 13 muestras y el gráfico de archivo al avanzar desde la pausa. Frente al original permite ver subsistemas y tendencia sin cambiar de pantalla. A 1536 × 900 se corta la parte inferior de la tabla. Se ajustan alturas en la siguiente pasada. |
| Academia | [Integrada](capturas/antes-academia.png) | [Independiente](capturas/propuesta-academia.png) | El itinerario pasa a la izquierda, la clase al cuerpo de lectura. Se detectó corte de identificadores como M03 y un párrafo de instalación anterior. Se corrigen antes del uso general. |

El primer cierre del inicio dejó una actualización tardía contra un elemento retirado. Se corrigió y se extendió la aserción de errores hasta después del cierre. Se recorrieron veinte lecciones, cuatro anchos de pantalla, ajustes de lectura y seis destinos. El recorrido aislado validó persistencia tras recarga. En la segunda corrida se lanzaron NOM y GUARDIA desde la interfaz. Los tiempos desde el clic hasta que se pudo abrir el Hub fueron 2,917 s y 3,928 s. Los accesos al Hub desde ese momento fueron 905 ms y 879 ms en un Chromium ya abierto. Esta comparación no acredita comodidad durante una guardia prolongada.

Si más adelante se organiza una evaluación con participantes, conviene incluir una primera visita sin ayuda, operación con teclado y lector de pantalla, reconocimiento de alarmas con baja percepción cromática, identificación de unidades y antigüedad con zoom y una sesión prolongada con pausas. Anotar errores de interpretación, acciones involuntarias, puntos de abandono y esfuerzo visual percibido. Los recorridos automáticos no se puntúan como respuestas de participantes.

## Verificación de la versión integrada

| Área | Captura obtenida en Chromium | Resultado |
| --- | --- | --- |
| Inicio y preparación | [Portada](capturas/inicio.png) · [Perfiles](capturas/practica.png) · [Administración](capturas/admin.png) | Seis destinos, selección real de ejercicio y salud por separado. Comprobación también con [390 px](capturas/inicio-movil.png). |
| Formación | [Academia](capturas/academia.png) | Se quitó el corte en códigos de módulo. Prueba de respuesta errónea, 20 respuestas correctas, recarga y lectura de las guías sin acceso externo. |
| Operación | [Hub](capturas/hub.png) · [Misión](capturas/meridiano.png) · [Nave](capturas/nave.png) · [Móvil](capturas/misionmovil.png) | La última fila de TM se ve completa a 1536 × 900. La selección TCS abre su detalle. Recorrido de ocho vistas a 390, 768, 1280 y 1920 px sin desborde de página. Las barras y tablas pueden tener desplazamiento propio. |
| Turno | [Plan](capturas/planning.png) · [Mandos](capturas/commands.png) · [Relevo](capturas/shift.png) | Instrumentos del mismo libro. El formulario de relevo se conserva separado de la entrega académica. |
| Ingeniería | [Open MCT](capturas/mct.png) · [Comparación](capturas/correlacion.png) | Corregida una franja oculta en Essential y el corte de la columna de límites. El cuadro tiene desplazamiento propio y sale con Escape. |
| Visores originales | [Threat Hunting](capturas/wazuh-amenazas.png) · [Datos más recientes](capturas/zabbix-ultimos.png) | Las leyendas de productos externos, nombres de grupos y equipos de laboratorio pueden conservar la sigla de versiones anteriores. |
| Lectura | [Contraste y tamaño 200 %](capturas/zoom.png) · [Tema claro](capturas/claro.png) | Enter abre el selector de lectura y Escape lo cierra. El tamaño y el contraste se guardan. |

El [ensayo](../../scripts/entrada9.cjs) calcula la luminancia lineal sRGB y el cociente de contraste para 114 pares de variables de los tres temas, en ambas intensidades. El mínimo fue 5,7607 a 1 en texto de condición crítica sobre base clara. Se corrigió el tratamiento de la notación abreviada del blanco en la propia prueba. El alcance cubre pares sólidos, no todas las combinaciones finales de píxeles, fotos, gráficas o terceros.

Computer Use confirmó que Mantenimiento local abre Participantes del Campus. Se corrigió el relleno ámbar del botón Abrir Hub deshabilitado. No se introdujeron contraseñas reales en esa ventana. El alta, recuperación y la autorización de una segunda identidad se ejercitaron con cuentas sintéticas en la prueba de identidad. La portada se abre desde SOC-L.cmd. Las sesiones de navegador emplearon perfiles descartables.


## Revisión después de la comparación

La [auditoría de lectura](lectura.md) documenta los problemas encontrados en el tema claro, el indicador de foco, la conservación de borradores y las pantallas estrechas. Las mejoras se comprobaron de nuevo en el navegador. El estado de [preparación](preparacion.md) ubica los botones encima de la lista de servicios para que el acceso esté visible sin recorrer todas las métricas.


La [ficha para observar una guardia](observacion.md) separa los resultados de una persona, la ayuda que necesitó y la evidencia automática disponible. Se mantiene como material opcional para otra ocasión. La evaluación con participantes quedó fuera de este cierre.
