# Continuidad en Essential · CYB-04, CYB-09 y CYB-10

El 14 de diciembre de 2026 se completaron los tres ejercicios desde el lanzador local con Chromium y Playwright. Cada libro arrancó en pausa, con perfil Essential, modalidad Individual, demora cero y variante cero. Las decisiones y el cierre se ejecutaron con los botones y formularios de Meridiano y del Hub. El reloj de misión avanzó en pasos de cinco segundos.

## Repetir el ensayo

Desde PowerShell en la raíz instalada de G, con Chromium local ya preparado y el puesto de validación `127.0.0.11:8768` libre, ejecutá lo siguiente.

```powershell
$env:TEMP = $env:TMP = "$PWD\.local\tmp"
$env:PLAYWRIGHT_BROWSERS_PATH = "$PWD\.local\browsers"
$env:OPENBLAS_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -B -m scripts.entrada9 --continuidad --capturas continuidad
```

El [lanzador de validación](../../scripts/entrada9.py) elige un ámbito temporal aleatorio. El [recorrido general](../../scripts/entrada9.cjs) prueba la entrada y Academia antes de abrir los tres libros. Para cada práctica, [el recorrido de continuidad](../../scripts/continuidad9.cjs) espera la respuesta del servidor a cada acción y contrasta el resultado con el estado que recibe el participante. Después de **Verificar capacidad**, exige la última trama en la comprobación, entrega desde **Evaluación**, verifica que el parte conserve todas las anotaciones y que no queden pendientes. El lanzador cierra la sesión y detiene el libro antes de pasar al siguiente.

## Evidencia de la primera ejecución completa

| Ejercicio          | Qué se observó y cómo se resolvió                                                                                                                                                                                                                                                                                                         | Ciclo real |
| ------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------: |
| CYB-04 · Vigencia  | A T+45 s seguía visible TM 2, con 40 s de antigüedad y aviso de falta de telemetría. A T+55 s se recibió TM 12 con `TCS_CAM` inválido. Control registró la discontinuidad. A T+60 s la comprobación se hizo con TM 13 válida y TM 12 mantuvo su marca en el archivo.                                                                      |    8,628 s |
| CYB-09 · Contraste | En TM 3 a T+10 s, el puesto indicó 64,6255 % con calidad sospechosa y la fuente de ingeniería informó 76,03 %. Energía almacenada y capacidad respaldaban la segunda lectura. Se revisó la ganancia de 0,85, se registraron evidencia y decisión y se confirmó la restitución. TM 4 coincidió con ingeniería y TM 3 se conservó completa. |    7,884 s |
| CYB-10 · Relevo    | Tras el primer parte, a T+40 s seguía visible TM 1. Control asumió R001. A T+50 s recibió TM 11, vinculó el cierre al pendiente y actualizó el parte antes de verificar y entregar.                                                                                                                                                       |    9,542 s |

Los tiempos civiles van desde el clic de inicio de cada ejercicio hasta volver a habilitar el inicio siguiente. Incluyen la captura local de evidencias. No representan el tiempo de resolución de una persona. La sesión de prueba terminó sin errores JavaScript ni solicitudes del navegador fuera de los dos orígenes locales autorizados.

Al repetir la prueba para centrar el expediente y el ajuste de ganancia en las capturas, la comprobación nueva del contraste detuvo el lanzador antes de crear un libro. El cálculo omitía los códigos de color hexadecimales de tres caracteres. Una vez corregido, los 114 pares evaluados superaron 4,5 a 1 y se completaron nuevamente los tres recorridos, con los mismos resultados y ciclos de 8,626 s, 8,905 s y 9,626 s respectivamente.

Buscá los PNG en `.local/etapa9/continuidad`. Los sufijos `-hueco`, `-camara`, `-calibracion`, `-expediente` y `-relevo` documentan observaciones intermedias y cada práctica genera una captura `-verificado`. La repetición en la misma carpeta reemplaza las capturas homónimas. Conservá estos archivos en privado porque muestran identificadores del libro desechable.

## Alcance

El contraste de batería compara la misma secuencia y el mismo UTC en `/api/state` y `/api/ingenieria/datos`, la fuente de Open MCT. Calcula la carga como `100 × EPS_WH / EPS_CAPACITY`. Las dos vistas comparten una recepción. Este ensayo no abre la interfaz de Open MCT ni acredita una segunda estación independiente.

Essential permite asumir las funciones de Control e Ingeniería desde una cuenta sintética. El relevo comprueba la secuencia de anotaciones y la vinculación del cierre. La coordinación entre dos identidades y la calificación humana requieren una práctica aparte. Para valorar decisiones y alternativas usá la [ficha del participante y las indicaciones de evaluación](../etapa8/continuidad.md). Los [ensayos de restricciones](../../tests/test_continuidad8.py) cubren además los rechazos por falta de evidencia, de autoridad o de una recepción nueva.


## Regresión de las transiciones

En la repetición `otraContinuidad` se entregaron CYB-04, CYB-09 y CYB-10 en TM 13, 4 y 11. El tiempo desde Detener hasta poder abrir el siguiente Hub fue de 3,747 y 2,700 s respectivamente. En el ensayo de interrupción con el nuevo ritmo de consulta, dos hijos terminaron tras la caída. El pulso dejó de admitirse en 14,26 s y el libro se reanudó en 1,67 s. La sesión y el permiso de ingreso previos devolvieron 401 y 403. Se conservó T+5 con dos recepciones.

## Orden de los hitos al entregar

La vista de evaluación concatenaba inyecciones programadas, hitos y anotaciones por grupo. En CYB-08 aparecía T+15 después de T+20. El Hub construye ahora una lista de presentación ordenada por segundo de misión. Ante un empate conserva el orden interno de cada fuente y presenta las tres fuentes en ese orden. El segundo por sí solo no permite atribuir causalidad ni inferir un orden físico entre procesos. Esta vista no altera el libro ni el archivo de ingeniería.

El piloto `continuidadI` volvió a entregar CYB-04, CYB-09 y CYB-10 en TM 13, 4 y 11. Se leyó cada fila desde el navegador y se comparó su instante con las tres colecciones del estado autenticado. Coincidieron el orden y la cantidad, incluyendo los tiempos repetidos. Los cambios de escenario llevaron 3,739 y 3,705 s. En el segundo caso se observó una discrepancia de 64,6255 y 76,03 % en TM 3 y una muestra concordante posterior. Los casos de interrupción conservaron el último dato recibido, con 40 s de antigüedad durante la comprobación.

Tras el cambio de inicialización de procesos se volvió a interrumpir un Hub de ensayo con `scripts.interrupcion9`. Los dos hijos terminaron. El pulso se retiró a los 14,45 s y la reanudación llevó 1,84 s. Se rechazaron la sesión y el pase caducados con 401 y 403. La verificación de la cadena confirmó dos recepciones en T+5.
