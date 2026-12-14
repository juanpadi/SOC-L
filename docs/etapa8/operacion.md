# Operación de misión

## Abrir una guardia

Identificá el ciclo, el rol y la hora de generación. Contrastá la estación, el último número de secuencia y la antigüedad. Si la estación no está en contacto, verificá el calendario antes de abrir un incidente. La hora del equipo sigue avanzando con la misión en pausa. El descenso de batería en eclipse no basta para diagnosticar una anomalía. Compará el presupuesto de varias órbitas y los consumos antes de intervenir.

## Primer producto

En la práctica inicial, comprobá que el tiempo simulado sea T+0, la estación sea COR y el reloj esté detenido. Abrí **Meridiano → Planificación**. Revisá el margen de energía y espacio, la iluminación y el contacto restante. Elegí **Secuencia · adquirir y descargar** y dejá IMG01 con inicio en 5 s y bajada en 45 s. Validá las dos reservas. Si se rechazan, registrá la razón y revisá las restricciones. Liberá cada actividad solamente después de revisar su código y destino.

Avanzá 40 s. El producto debe estar almacenado y consumir 48 MiB. Comprobá la carga antes de seguir. Avanzá otros 40 s y revisá el resultado y la huella de la imagen en la consola. Si el producto sigue a bordo, distinguí ejecución de adquisición, disponibilidad de estación y descarga pendiente. Para repetir desde cero elegí un libro nuevo.

## Plan y mando profesional

- Planificación prepara ventanas y recursos. Control revisa y libera. Una operación crítica requiere una persona distinta de Dirección. Si faltan funciones, registrá el pendiente con el responsable correspondiente. El entrenamiento individual no sustituye esa aprobación.
- En Yamcs revisá identidad, ejercicio, procesador y cola antes de enviar una solicitud. Compará su identificador y estado con Meridiano. Un mensaje de recepción no acredita que el vehículo cambió de estado. Usá [el catálogo y su verificación](yamcs.md).
- Compará el mismo intervalo en Open MCT y Meridiano. El turno integrado también permite contrastar el archivo de Yamcs. Revisá calidad y hora de generación, no sólo el valor. Usá [el modelo de referencia](modelo.md) para distinguir estimación de observación.
- Para una anomalía, conservá la primera recepción y la última confiable. En **Expediente** separá hipótesis de evidencias, sus consecuencias y la acción que autorizó cada función. Usá **Pendiente** o **Escalamiento** con responsable y vinculá el cierre a esa fila. Una anotación asigna trabajo, no concede un permiso.
- En **Evaluación**, entregá el informe individual una sola vez. Con supervisión, prepará el relevo en Meridiano y dejá el cierre al instructor. El documento final conserva las órdenes sin confirmar. La evaluación humana utiliza doce dimensiones y exige fundamentos. Un resultado técnico correcto no concede aprobación automática.

[Guía detallada del puesto integrado](../etapa7/operador.md) · [Acceso al Hub](README.md)
