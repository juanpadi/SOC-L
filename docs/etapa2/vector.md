# Vector en Salud · evaluación de la etapa 2

**Decisión.** Mantener Meridiano en la consola, incluida Salud. Reservar Vector para formación en el [laboratorio Austral](../../austral/revision.html). El esquema permite asociar tres medidas a partes de la nave, pero aporta las mismas lecturas y exige el mismo número de acciones para consultar una tendencia o resolver la alarma. La mejora que conviene ensayar en Meridiano es acercar los criterios de retorno a la alarma.

## La misma contingencia en dos vistas

Ambas capturas muestran la misma misión temporal, en pausa durante el pase de Córdoba. A las **15:02:00 UTC**, la trama **62** confirma modo seguro, carga útil desconectada y calefactor trabado. La batería marca 76,25 %. El consumo de 54 W supera en 8 W la generación solar. La temperatura de 41,13 °C está por debajo del umbral térmico de entrada de 45 °C. **La causa de THM-01 es el calefactor**. Aunque se lo aísle, para volver a nominal la temperatura todavía debe bajar a 38 °C o menos.

| [A · Meridiano](salud-meridiano.png)                                                  | [C · Vector en Salud](salud-vector.png)                                                |
| ------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| ![Cinco tendencias, subsistemas y última recepción en Meridiano](salud-meridiano.png) | ![Esquema central, telemetría, subsistemas y protecciones en Vector](salud-vector.png) |

Las imágenes corresponden al área visible de Chromium a 1440 × 900, escala 1 y desplazamiento inicial cero. La comparación usa las rutas A y C del laboratorio. El [prototipo original](../../austral/capturas/c-mision.png) situaba el esquema en Misión. En Salud, C compartía las dos columnas de A. El [ensayo](../../austral/ui/mount.js) reutiliza el [dibujo de ÑANDÚ-1](../../austral/ui/nandu.svg) y compacta las filas mediante [estilos exclusivos de C](../../austral/ui/vector.css).

| Tarea                                  | A · Meridiano                                                                          | C · Vector                                                                                                                    |
| -------------------------------------- | -------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| Identificar causa y siguiente paso     | Alarma y botón «Reconocer alarma» visibles.                                            | Mismo aviso y botón. El dibujo carece de controles de mando.                                                                  |
| Leer la evolución de los cinco canales | Cada curva dispone de 256 px de ancho.                                                 | Cada curva dispone de 149 px. Los valores del bus, los paneles y la temperatura se repiten en el esquema.                     |
| Consultar temperatura                  | Un clic en el canal abre su historial.                                                 | Un clic en el canal o en «Térmico» abre el mismo historial. Con el teclado se recorren los cinco canales sin repetir enlaces. |
| Comprobar las protecciones             | El bloque de condiciones empieza a 933 px del borde superior. Requiere desplazamiento. | El bloque ocupa de 708 a 778 px y se ve completo. Antes de compactar las filas terminaba a 940 px, detrás de la navegación.   |

La ganancia vertical proviene de la composición compacta. En **1366 × 768** ambas vistas requieren desplazamiento para leer las protecciones. A **1120 px de ancho o menos**, C oculta el esquema y mantiene los cinco canales. En **390 × 844** el botón de reconocimiento queda visible en ambas. Se comprobaron también los anchos de 1121, 1120 y 1024 px sin desbordamiento horizontal de página.

## Cómo repetirlo

1. Con las dependencias locales preparadas, ejecutá [Austral.cmd](../../Austral.cmd) e ingresá con el operador temporal de la terminal. Mantené el reloj en pausa. Confirmá **Simular falla** y avanzá **+60 s** una vez.
2. Abrí [A · Salud](http://127.0.0.1:8787/a#salud) y [C · Salud](http://127.0.0.1:8787/c#salud) en la misma sesión. Verificá la trama 62 antes de intervenir. Si elegiste otro puerto, usá el que indica la terminal.
3. Reconocé la alarma y confirmá el aislamiento. En la trama 63 el consumo cae a 16 W y la nave sigue en modo seguro a 41,13 °C. Avanzá 60 s y comprobá 35,52 °C en pantalla (35,525 °C en la trama). Confirmá el retorno a nominal y verificá la trama 94.
4. Avanzá tres veces 60 s. A las 15:06:00 UTC el esquema indica «Sin señal» y conserva la última trama 179 con 10 s de antigüedad. El mando de modo seguro está inhibido. **Próximo pase** recupera el enlace en Ushuaia con la trama 180. Cerrá Austral con Ctrl+C.

El [ensayo automatizado de Austral](../../austral/probar.cjs) comprueba en C las protecciones en escritorio, los canales en móvil, el acceso al historial y la falta de señal. Los valores de referencia se detallan en la [auditoría de partida](base.md).

## Riesgos y alcance

- **Interpretación física.** La ubicación de cada rótulo es ilustrativa. La lectura térmica representa una variable de la simulación. El dibujo no identifica el punto de falla ni confirma la orientación o el despliegue.
- **Vigencia.** «Enlace actual» surge de la geometría. Los valores anotados proceden de la última recepción. Mantener visibles número de trama, edad y aviso de pérdida de contacto evita atribuirles una actualización inexistente.
- **Evidencia limitada.** La prueba de navegador mide espacio, navegación y continuidad de datos. Para justificar un cambio operativo faltaría comparar con operadores el tiempo y los errores al identificar la causa y decidir el retorno, incluyendo ventanas bajas y pérdida de señal.
