# Continuidad de la decisión · CYB-04, CYB-09 y CYB-10

## Ficha para el participante

Elegí una práctica nueva en **SOCL → Essential → Guiada**. Cada ejercicio usa su propio libro, la simulación de vuelo y enlace y el archivo que alimenta Open MCT. Para prácticas con identidades separadas se admite un perfil integrado. Toda intervención de estos tres ejercicios está acotada al libro actual. No necesitás administrar servicios del anfitrión.

Antes de avanzar, ubicá el objetivo, la estación, el tiempo de misión y la última secuencia. Conservá en **Expediente** los hechos, las hipótesis, la decisión y la referencia temporal. Usá **Puestos** para las verificaciones técnicas. En modalidad supervisada el instructor administra el reloj. El tiempo civil sigue corriendo en pausa.

| Ejercicio                         | Actividad y tiempo orientativo                                                                                                                                                                                                                                           | Evidencia a entregar                                                                                                                                                                |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CYB-04 · Vigencia de telemetría   | 10 min. Revisá la ventana en Estaciones y avanzá de a 5 s. Compará la edad y calidad de la temperatura de cámara en Nave con las recepciones del mismo intervalo en Open MCT.                                                                                            | Una anotación de **Evidencia** con hora de generación, recepción, secuencia y calidad. Distinguí qué se conoce de la nave, qué dato se retuvo y qué medida no usarías para decidir. |
| CYB-09 · Contraste de ingeniería  | 15 min. En el mismo instante contrastá el porcentaje de batería de Meridiano con **Open MCT → Estado de misión**. Calculá 100 × EPS_WH / EPS_CAPACITY. Revisá la calibración desde Puestos y registrá **Evidencia** y **Decisión** antes de encomendar una intervención. | Las tres lecturas, misma secuencia e instante, unidades, límites de la fuente compartida y justificación de la medida adoptada. Comprobá el resultado con una recepción nueva.      |
| CYB-10 · Transferencia de guardia | 15 min. En **Meridiano → Relevo** generá un primer parte. Coordiná quién conserva el mando mientras se revisa el pase. Ante una novedad registrá **Pendiente** o **Escalamiento**, con responsable.                                                                      | El responsable o Dirección vincula un **Cierre** con el pendiente tras comprobar la recepción. Emití un nuevo parte en Relevo y contrastá las dos decisiones con la bitácora.       |

No dupliques una orden para compensar una falta de confirmación. Durante la conciliación se limitan nuevos despachos. Se conservan la consulta, selección de cadena, interrupción de actividad y aislamiento térmico según permisos y condiciones habituales. Una secuencia previamente cargada a bordo puede ejecutarse sin cobertura. Comunicá esa posibilidad.

En **Puestos → Verificar capacidad** comprobá el resultado técnico. Prepará el relevo con riesgos residuales y responsable de la próxima comprobación. En modalidad individual **Evaluación → Entregar y cerrar** termina la práctica. En una guardia supervisada coordiná el cierre con Instructor. Para repetir iniciá un libro nuevo y conservá el anterior para revisión.

## Indicaciones para quien coordina

Prepará el primer contacto con el reloj en pausa, variante cero y sin diferimiento para el primer intento. Hacé que cada participante explique la evidencia antes de emitir conclusiones. En Essential una persona puede practicar la coordinación representando las dos funciones por escrito. Para evaluar separación real de responsabilidades usá identidades distintas. La práctica individual no acredita ese objetivo.

- **CYB-04.** Pedí un cuadro con tres momentos y una decisión por momento. Evaluá si se distingue cobertura, vigencia y calidad, incluso cuando un canal muestra un número plausible. Preguntá qué evidencia faltaría para conocer el estado actual durante una interrupción.
- **CYB-09.** Pedí que se identifiquen las transformaciones de la medida, la procedencia de cada cliente y la relación entre energía almacenada y capacidad. Evaluá si la recomendación distingue un problema del puesto de un cambio físico en la nave. La restitución corresponde a Ingeniería de nave, Ingeniería terrestre o Dirección.
- **CYB-10.** Asigná quién entrega, quién recibe y quién conserva autoridad hasta la confirmación. Contrastá el último parte con pendientes y decisiones del expediente. Revisá si se previno una segunda intervención incompatible. La entrega final individual no reemplaza al primer parte de guardia.

Usá la referencia reservada del puesto docente cuando esté disponible. Las marcas de ejercicio y la agenda se mantienen fuera de la vista del participante durante el turno. La comprobación automática confirma condiciones observables. El criterio, la calidad del razonamiento, la comunicación y las alternativas requieren valoración humana. Se admite una conclusión de evidencia insuficiente si está justificada.

## Comprobación técnica

Desde la raíz del proyecto instalado, en una carpeta privada de G:

```powershell
$env:TEMP = $env:TMP = "$PWD\.local\tmp"
$env:OPENBLAS_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_continuidad8.py -v
```

Las pruebas usan libros temporales con los procesos de vuelo y enlace. Comprueban la conservación de excepciones de calidad desde la emisión, las restricciones de despacho, la recuperación, la separación de funciones y el cierre vinculado. La comparación de ingeniería consulta las dos rutas autenticadas que alimentan Meridiano y Open MCT con el mismo registro. Es una comprobación de los datos que reciben los clientes. La evaluación visual de una persona en ese escenario sigue siendo una tarea aparte. Las muestras originales permanecen en el archivo durante toda la práctica.
