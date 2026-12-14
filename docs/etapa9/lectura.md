# Lectura, teclado y primera misión

## Cómo operar con texto grande

1. En **Aa** elegí iluminación, tamaño de texto y contraste. El cambio se aplica al instante. Usá **Tab** y **Mayús + Tab** para recorrer el cuadro. **Listo** o **Esc** lo cierran y devuelven el foco al botón. Las preferencias se conservan al pasar del Hub a Meridiano en el mismo origen.
2. En el Hub usá **Saltar al contenido** para evitar el encabezado sin cambiar de sección. Un borrador del expediente permanece en su formulario. Cambiar de sección antes de registrar una anotación sí puede descartarla.
3. En Meridiano ubicá el foco sobre una pestaña. **←** y **→** recorren la barra. **Inicio** y **Fin** van a los extremos. **Entrar** activa la vista. También podés enfocar un subsistema del esquema de Ñandú-1 y pulsar **Entrar** para consultar sus canales.
4. En pantallas angostas, las pestañas, las tablas y la línea temporal admiten desplazamiento propio. Enfocá la región de una tabla con **Tab** y usá las flechas. Para elegir una ventana con precisión podés usar **Planificar** en la fila correspondiente. Evitá estimar un instante por el ancho de una barra.
5. Antes de solicitar un mando leé su identificador, la acción, las condiciones y la comprobación. La selección en el catálogo conserva el foco tras el cambio. La prueba de foco cambia la selección sin enviar órdenes.

## Auditoría con Chromium

El 14 de diciembre de 2026 se usó el perfil Essential de validación, sin WSL. Meridiano recibió datos del simulador a T+60 s. Se revisaron Práctica, Puestos, Expediente, Academia, Manuales y Evaluación en el Hub. En Meridiano se recorrieron Misión, Nave, Planificación, Estaciones, TM/TC, Procedimientos, Bitácora y Relevo. Cada configuración incluye además una medición del diálogo de lectura, para un total de 90 combinaciones.

| Ancho × alto en píxeles CSS | Texto | Iluminación        | Contraste |
| --------------------------- | ----: | ------------------ | --------- |
| 1366 × 768                  | 100 % | Grafito industrial | Estándar  |
| 1366 × 768                  | 200 % | Luz diurna         | Alto      |
| 768 × 800                   | 200 % | Guardia nocturna   | Estándar  |
| 390 × 844                   | 200 % | Grafito industrial | Alto      |
| 320 × 640                   | 100 % | Luz diurna         | Estándar  |
| 1920 × 1080                 | 125 % | Guardia nocturna   | Alto      |

La tabla siguiente cuenta combinaciones con al menos una observación por control. Una pantalla puede aparecer en varias filas.

| Control                                               | Antes | Después |
| ----------------------------------------------------- | ----: | ------: |
| Documento más ancho que la ventana por más de 1 px    |    19 |       0 |
| Indicios de recorte en texto o controles              |    24 |       0 |
| Etiqueta seleccionada que excedía el ancho disponible |     6 |       0 |
| Texto con contraste calculado inferior a 4,5 a 1      |    10 |       0 |
| Controles medidos por debajo de 24 × 24 px            |     6 |       0 |

El peor desborde fue de 157 px en Puestos. La ampliación dejaba parte del calendario y de los títulos fuera del ancho visible. Se redistribuyeron cabecera, controles, celdas y títulos. Ahora el diálogo de 390 × 844 al 200 % muestra el nombre completo del tema y el botón **Listo**. En tema claro se corrigieron la leyenda orbital, las series y las filas seleccionadas. Los campos conservaron un borde identificable. En navegadores con [selectores personalizables](https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/Forms/Customizable_select) las opciones largas pueden ocupar varias líneas. En otros motores siguen disponibles los desplegables del sistema.

El salto al contenido abría Práctica y perdía el borrador. También se perdía el foco al navegar, avanzar el reloj o elegir un mando. El ensayo final comprobó el borrador, las flechas, el esquema interactivo, el salto en ambas interfaces, los cambios de vista, el avance y el catálogo. Incluyó la permanencia del foco en ambos diálogos y el retorno al disparador. Se completaron 25 verificaciones de teclado.

### Alcance de la medición

En la última pasada se midieron 10.851 elementos de texto, con un contraste mínimo de 5,89 a 1. En 174 campos se comprobó además el contraste del borde respecto del relleno, con mínimo de 3,47 a 1. Los recuentos incluyen elementos repetidos al cambiar de configuración. Estas mediciones se hicieron sobre los estilos efectivos de las vistas. La verificación de las 114 combinaciones de variables de la portada es independiente.

Se tomaron como referencia los criterios WCAG 2.2 sobre [aumento de texto](https://www.w3.org/WAI/WCAG22/Understanding/resize-text.html), [redistribución](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html), [contraste de texto](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), [señales visuales](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html), [foco visible sin obstrucción](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html) y [tamaño de controles](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html), junto con el [patrón de diálogo modal](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/).

El 200 % corresponde al tamaño de texto de Austral. El ancho de 320 px se ensayó por separado. El programa inspecciona texto HTML contra fondos opacos, anchos desplazables, la etiqueta actual de los desplegables y dimensiones de controles habilitados. El recuento de tamaño excluye enlaces y barras temporales proporcionales. La lectura automática deja fuera los trazos SVG, imágenes, transparencias, menús del sistema y algunos estados transitorios. Tampoco mide la fatiga visual, la experiencia con lector de pantalla ni la interacción humana en una guardia prolongada. Hace falta evaluación adicional para certificar accesibilidad.

## Una sesión desde Academia hasta la entrega

En [entrada9.cjs](../../scripts/entrada9.cjs), un único contexto de Chromium completó las veinte lecciones de Academia, conservó el progreso al recargar y siguió el enlace **NOM** hacia la práctica guiada. [nominal9.cjs](../../scripts/nominal9.cjs) comparte las comprobaciones de vuelo con la prueba del escritorio.

1. Desde el Hub se abrió Planificación. Se eligió la secuencia de adquisición y descarga de IMG01 con inicio T+5 s y bajada T+45 s. Se validó la reserva y se liberaron C0001 y C0002.
2. A T+40 s el producto figuraba almacenado y ocupaba 48 MiB. A T+80 s estaba entregado en TM 17. Los dos mandos constaban verificados y la huella SHA-256 de los bytes descargados coincidía con el registro.
3. Desde el mismo Hub se abrió el gráfico de Open MCT. Se registró una evidencia en el expediente y se entregó el relevo. El identificador del libro permaneció igual. El resultado conservó la anotación, una imagen entregada y dos mandos verificados. La calificación humana quedó pendiente.
4. Tras salir se pasó a GUARDIA y luego a TERM en nuevos libros del mismo lanzador. El cambio se midió desde **Detener** hasta que **Abrir** estuvo visible para el ejercicio siguiente. La apertura efectiva del Hub se midió aparte.

| Libro   | Desde Iniciar hasta Abrir | Apertura del Hub | Cambio desde Detener anterior |
| ------- | ------------------------: | ---------------: | ----------------------------: |
| NOM     |                   3908 ms |           908 ms |                 Primer inicio |
| GUARDIA |                   3904 ms |           923 ms |                       5789 ms |
| TERM    |                   3928 ms |           889 ms |                       5305 ms |

En otro recorrido, [CYB-04 → CYB-09 → CYB-10](continuidad.md) repitió tres entregas y los cambios midieron 4726 y 4743 ms. En la regresión del escritorio Tk se comprobó además el rechazo del enlace ya usado, el respaldo y la recuperación a otro libro con la misma revisión 9, huella del registro y 17 muestras. Los tiempos son observaciones de una ejecución en este equipo.

## Repetición y evidencias privadas

Desde PowerShell en la instalación de G, con los recursos de prueba preparados, ejecutá de a un comando por vez. La entrada usa un puerto local dinámico en `127.0.0.17` y el puesto de validación requiere `127.0.0.11:8768` libre.

```powershell
$env:TEMP = $env:TMP = "$PWD\.local\tmp"
$env:PLAYWRIGHT_BROWSERS_PATH = "$PWD\.local\browsers"
$env:OPENBLAS_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -B -m scripts.lectura9
.\.venv\Scripts\python.exe -B -m scripts.entrada9 --capturas lecturaserie
.\.venv\Scripts\python.exe -B -m scripts.entrada9 --continuidad --capturas lecturacyb
.\.venv\Scripts\python.exe -B -m scripts.validar_hub
```

El [control de lectura](../../scripts/lectura9.cjs) guarda el informe `.local/etapa9/lectura/lectura.json` y capturas con dimensiones, tema y vista. La opción `--medir` registra diagnóstico en `lecturabase` sin exigir las mejoras. Repetirla sobre el código actual reemplaza la medición previa. Los PNG `nom-cola`, `nom-expediente` y `nom-entrega` quedan en `.local/etapa9/lecturaserie`. Las capturas y los registros locales pueden mostrar identificadores sintéticos. Revisalos antes de compartirlos.


## Revisión de marcas UTC

Al inspeccionar la captura de la guardia a 1536 px se detectó que el último dígito de una hora podía caer en otra línea junto a eventos largos. Se reservó el ancho de la hora y se agregó una comprobación del número real de líneas de cada marca UTC. Se repitieron las 90 combinaciones y 25 comprobaciones de teclado. La [captura de la corrección](capturas/meridiano.png) corresponde al estado con aviso térmico tras 120 segundos simulados.

## Portada, Academia y configuración

La segunda revisión incluyó las siete vistas de entrada con los mismos seis perfiles. Se usó Chromium en un origen privado, con Python sin paquetes de sitio. La prueba rechaza otras conexiones y comprueba que el lanzador no inició una práctica.

| Defecto encontrado | Ajuste | Repetición |
| --- | --- | --- |
| Saltar al contenido cambiaba el fragmento de la URL en una clase | Enfocar el área principal sin reemplazar la ruta del módulo | En los seis perfiles permanecieron el foco, la ruta y la respuesta seleccionada |
| El nombre de práctica quedaba truncado a 390 px con texto al 200 % | Selector nativo con ajuste en varias líneas en navegadores con soporte | [Tres perfiles de práctica legibles en ese ancho](capturas/selector-ampliado.png) |
| Radios y casilla de Wazuh podían medir menos de 24 px | Reservar también el ancho mínimo al aumentar texto | Ningún control de formulario habilitado por debajo del umbral en 42 vistas |
| Bordes con contraste mínimo de 2,012 a 1 | Usar el mismo token de los campos de Meridiano | Mínimo 4,103 a 1 en 96 campos |
| Marca de la sección fuera del borde | Ubicar el rombo dentro del enlace | Seis tamaños y temas sin desborde |

Las 42 vistas contienen 1550 comprobaciones de texto sobre fondo sólido, con mínimo de 4,912 a 1. A 1366 × 768 y tamaño 100 % se comprobaron además 154 apariciones de controles con nombre accesible mediante consultas de rol. Se probaron 18 transiciones de teclado en la portada y otras 25 en las 90 vistas del Hub y Meridiano. El mínimo en estas últimas se mantuvo en 5,898 a 1 para el texto y 3,471 a 1 en 174 campos. El control de nombres no comprueba su lectura efectiva por un lector de pantalla. Las imágenes y transparencias requieren [inspección visual](observacion.md).

Con el navegador de pruebas disponible, ejecutá `.\.venv\Scripts\python.exe -B -S -m scripts.lectura9 --portada`. Las capturas se escriben en `.local/etapa9/lecturaInicio`. La variante `--medir` conserva el diagnóstico en `lecturabaseInicio`.
