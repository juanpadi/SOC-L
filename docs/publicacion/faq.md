# Preguntas frecuentes

## ¿Puedo empezar sin Git, Linux ni cuenta?

Sí. Extraé el paquete verificado en una carpeta local con escritura. Abrí **Asistente.cmd**, elegí **Academia** o **Essential** y pulsá **Continuar**. Consultá la [guía de inicio](../../README.es.md).

Como alternativa podés usar los lanzadores clásicos. Hacé doble clic en **Preparar.cmd**, elegí **1** y abrí **Comprobar.cmd**. Cuando Academia figure lista, abrí **SOC-L.cmd → Academia**. Para hacer la primera misión, elegí **2** en **Preparar.cmd**, comprobá los requisitos, ejecutá **Instalar.cmd** y volvé a comprobar Essential antes de abrir **SOC-L.cmd**.

## ¿Tengo que cambiar el Python de Windows o instalar Node.js para estudiar?

No. **Preparar.cmd** verifica las descargas por SHA-256 y deja las herramientas dentro de `.local\herramientas`. SOC-L les da prioridad sobre las de `PATH`. Academia funciona sin Node.js. Essential lo usa para la instalación, las pruebas y algunas tareas técnicas. Para practicar después de instalar alcanza con los recursos locales. Consultá las [versiones compatibles](instalacion.md) si ya tenés las herramientas.

## ¿Qué hago si se rechaza una instalación anterior?

Conservá la carpeta original con los libros y las copias. Una `.venv` incompatible se rechaza sin borrarla. Extraé el paquete en otra carpeta vacía y repetí la [preparación](instalacion.md).

## ¿El proyecto necesita Internet?

El material de estudio se sirve localmente. Las lecturas externas y la descarga inicial de dependencias requieren conexión o preparación previa. Durante los ejercicios mantené aislado el entorno. No introduzcas cuentas de trabajo ni destinos externos.

## ¿Por qué no avanza la misión?

En Primera observación el reloj empieza en pausa. El paso de 40 segundos adelanta tiempo simulado. Confirmá que liberaste ambas órdenes y que la ventana permite la bajada. El reloj del equipo sigue corriendo cuando la misión está en pausa.

## ¿Por qué la imagen pesa menos que el volumen indicado?

El modelo reserva 48 MiB a bordo. El PNG es una representación sintética. Compará su SHA-256 con la referencia del producto, sin exigir que ocupe los 48 MiB modelados.

## ¿Por qué me pide acceso de nuevo?

El permiso de entrada de Essential se consume al abrir el puesto. Volvé desde la portada. En los perfiles federados revisá la sesión y tu segundo factor con el responsable. No compartas códigos ni enlaces de inicio.

## ¿Cómo cierro y dónde pido ayuda?

Guardá las evidencias, completá la entrega, salí del Hub y detené la práctica desde la portada. Antes de reinstalar consultá el [diagnóstico](instalacion.md). Para un error ordinario seguí [Contribuir](../../CONTRIBUTING.md). Para datos expuestos usá el [canal privado](../../SECURITY.md).
