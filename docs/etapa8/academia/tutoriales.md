# Tutoriales de SOCL Academy

Estos son guiones de producción con transcripciones y subtítulos en español. Cada pieza tiene ocho tomas de seis segundos. Los tiempos son del montaje previsto. La instalación, las comprobaciones de servicio y la espera a un contacto pueden durar más. Señalá los saltos y ajustá las pistas a la cadencia real antes de publicar. Las transcripciones reúnen íntegramente la locución propuesta. Las acciones visuales se detallan por separado para que puedan reproducirse sin audio.

La [guía de la Academia](README.md) identifica las capturas comprobadas y los límites de la demostración. Los recorridos de instalación, identidades y servicios integrados se preparan a partir de los controles del lanzador, los manuales y las pruebas de integración del laboratorio. Quedan pendientes su rodaje en una versión estable y la revisión final de cada plano. No se ha producido video definitivo.

## Pautas comunes de captura

- Usá sólo un ciclo desechable de demostración con datos sintéticos. En el Hub verificá perfil, funciones y alcance. En Essential el recorrido reproducible del producto es Primera observación. Para ejercicios con servicios, consultá su disponibilidad con el responsable antes de grabar.
- Encuadrá una única ventana de trabajo, con texto legible y sin escritorio, notificaciones, nombres, rutas personales ni barra de direcciones. Nunca grabes el ingreso, autenticadores, parámetros de sesión, credenciales, identificadores de cuenta ni gestión privada de usuarios. Cortá antes de acceder a esos elementos.
- Cada intervención requiere autorización del ejercicio. Conservá intactos el anfitrión, la misión operacional y los archivos originales. Si el entorno o el permiso no están disponibles, interrumpí la filmación y registrá la toma pendiente. No sustituyas una aplicación real con una pantalla inventada.
- Antes de difundir revisá cuadro por cuadro, verificá sincronía y legibilidad con sonido apagado y pedí una prueba con una persona nueva. No muestres fichas docentes, respuestas de evaluación reservadas ni secuencias internas de incidentes. Mantené el material en almacenamiento local autorizado.

## Índice

- [01 · Instalación de Essential](#01-instalacion)
- [02 · Inicio y autenticación](#02-ingreso)
- [03 · Navegación del Hub](#03-hub)
- [04 · Primer ejercicio guiado](#04-observacion)
- [05 · Apertura de turno](#05-apertura)
- [06 · La misma medida en Yamcs y Open MCT](#06-ingenieria)
- [07 · Investigar en Wazuh y Zabbix](#07-observacion)
- [08 · Administración autorizada de Linux](#08-linux)
- [09 · Gestión de identidades de aula](#09-identidad)
- [10 · Cierre y evaluación del entrenamiento](#10-evaluacion)

<a id="01-instalacion"></a>

## 01 · Instalación de Essential

Módulo F01. [Subtítulos WebVTT](subtitulos/01-instalacion.vtt)

**Preparación.** Equipo autorizado con Python 3.12 x64, Tk y archivos del paquete en una carpeta nueva de G. Usá una instalación limpia disponible para filmación. Si no existe, conservá este guion pendiente y no reinstales sobre la operación.

| Tiempo de montaje | Acción de captura                                                             |
| ----------------- | ----------------------------------------------------------------------------- |
| 00:00–00:06       | Mostrar sólo el nombre del archivo SOCL.cmd dentro de scripts.                |
| 00:06–00:12       | Hacer doble clic y mantener fuera del plano cualquier escritorio personal.    |
| 00:12–00:18       | Encuadrar Perfil y elegir Essential.                                          |
| 00:18–00:24       | Señalar Mantenimiento local y el estado de instalación.                       |
| 00:24–00:30       | En la carpeta nueva, con permiso, pulsar Instalar y revisar el destino.       |
| 00:30–00:36       | Cortar durante la descarga. Insertar una placa que indique el salto temporal. |
| 00:36–00:42       | Abrir Diagnosticar y mostrar sólo los indicadores de componentes.             |
| 00:42–00:48       | Cerrar la vista de diagnóstico. Si hay error, registrar el aviso sin rutas.   |

### Transcripción de 01

Para empezar, abrí la carpeta scripts del paquete autorizado de SOCL. Hacé doble clic en SOCL.cmd. Aparece la estación de entrenamiento. Elegí Essential para una práctica local sin servicios externos de misión. Si este paquete se abre por primera vez, revisá el estado antes de instalar. Usá Instalar sólo en la copia nueva. Confirmá el destino autorizado en G. La preparación puede tardar. Esperá el resultado antes de continuar. En Diagnosticar comprobá Python y los recursos de Open MCT. Si algo falla, anotá el componente y pedí asistencia antes de iniciar.

**Comprobación.** El diagnóstico del perfil local reconoce las dependencias necesarias para iniciar. Las opciones de otros perfiles se verifican aparte.

<a id="02-ingreso"></a>

## 02 · Inicio y autenticación

Módulos F01 y F02. [Subtítulos WebVTT](subtitulos/02-ingreso.vtt)

**Preparación.** Essential preparado. Para el segundo bloque, perfil federado ya configurado por el responsable y una identidad de demostración individual. Rodar cada modalidad en su propia sesión.

| Tiempo de montaje | Acción de captura                                                   |
| ----------------- | ------------------------------------------------------------------- |
| 00:00–00:06       | Mostrar el selector de práctica, evitando rutas de archivos.        |
| 00:06–00:12       | Pulsar Iniciar práctica, esperar confirmación de estado listo.      |
| 00:12–00:18       | Pulsar Abrir Hub y cortar antes de mostrar la barra del navegador.  |
| 00:18–00:24       | Mostrar el encabezado Essential y el objetivo.                      |
| 00:24–00:30       | Pasar a otra sesión previamente autorizada de Operations.           |
| 00:30–00:36       | Mostrar sólo la entrada federada. Cortar la grabación por completo. |
| 00:36–00:42       | Retomar en Puestos con nombres y datos de sesión fuera de plano.    |
| 00:42–00:48       | Señalar una herramienta que requiera otra función.                  |

### Transcripción de 02

Elegí Primera observación en Essential y seleccioná la modalidad Guiada. Pulsá Iniciar práctica. Esperá que el Hub esté preparado. Abrí el Hub desde el lanzador. El acceso local es para esta práctica. Confirmá el perfil y la consigna antes de abrir una herramienta. En Operations el acceso usa la identidad federada del laboratorio. Completá el ingreso en privado, incluido el segundo factor. En Puestos revisá las funciones que te asignaron para este turno. Si te falta un permiso, consultá al responsable de la práctica.

**Comprobación.** Se identifica el perfil y la función vigente. El ingreso y los controles de autorización se evalúan por separado.

<a id="03-hub"></a>

## 03 · Navegación del Hub

Módulos F01 y M01. [Subtítulos WebVTT](subtitulos/03-hub.vtt)

**Preparación.** Sesión Essential nominal antes de emitir órdenes. Usar la ventana del navegador sin barra de direcciones.

| Tiempo de montaje | Acción de captura                                                 |
| ----------------- | ----------------------------------------------------------------- |
| 00:00–00:06       | Encuadrar la cabecera de Práctica y su objetivo.                  |
| 00:06–00:12       | Marcar visualmente la franja de indicadores sin tapar las cifras. |
| 00:12–00:18       | Abrir Puestos y mostrar el texto descriptivo.                     |
| 00:18–00:24       | Contrastar un enlace habilitado con una opción de otro perfil.    |
| 00:24–00:30       | Abrir Expediente sin enviar datos.                                |
| 00:30–00:36       | Abrir Academia y luego F03. Ampliar la figura con el enlace.      |
| 00:36–00:42       | Volver al Hub y abrir Manuales.                                   |
| 00:42–00:48       | Mostrar Evaluación sin accionar el cierre. Volver a Práctica.     |

### Transcripción de 03

La primera pantalla reúne el objetivo y la guía de la sesión. Buscá la hora de misión, la estación y la edad de la última trama. En Puestos podés ver qué herramienta sirve para cada tarea. Leé el perfil requerido antes de asumir que una herramienta está caída. El expediente conserva evidencias, decisiones y responsables. En Academia elegí un módulo. Podés ampliar su captura de referencia. En Manuales buscá las instrucciones que acompañan a cada puesto. Evaluación sirve para revisar el cierre. Volvé a Práctica para empezar.

**Comprobación.** El participante vuelve a Práctica, encuentra la guía y distingue los accesos disponibles de las herramientas que requieren otro perfil.

<a id="04-observacion"></a>

## 04 · Primer ejercicio guiado

Módulos M04 y M05. [Subtítulos WebVTT](subtitulos/04-observacion.vtt)

**Preparación.** Essential, Primera observación Guiada, T+0 en pausa, COR visible y sin órdenes anteriores. Reservar IMG01 con prioridad 2. Los saltos de grabación no cambian el tiempo de misión.

| Tiempo de montaje | Acción de captura                                                           |
| ----------------- | --------------------------------------------------------------------------- |
| 00:00–00:06       | Desde el Hub abrir Meridiano. Mostrar luz, contacto, carga y espacio.       |
| 00:06–00:12       | Elegir la secuencia doble y mostrar el campo de producto.                   |
| 00:12–00:18       | Indicar inicio 5 y bajada 45 en COR. Validar y reservar.                    |
| 00:18–00:24       | Mostrar ambos ID en Calendario y cola. Liberar en ese orden.                |
| 00:24–00:30       | Tomar ocho pasos de 5 s con cortes hasta T+40. Mostrar STORED.              |
| 00:30–00:36       | Repetir ocho pasos hasta T+80. Abrir el producto entregado.                 |
| 00:36–00:42       | Mostrar estado DELIVERED, 48 MiB y huella del PNG en el panel de productos. |
| 00:42–00:48       | Crear una evidencia en el expediente con la hora de misión y producto.      |

### Transcripción de 04

Antes de planificar, confirmá Córdoba, luz y al menos 48 MiB libres. Reservá una toma y una descarga juntas. Ingresá IMG01 con prioridad dos. Fijá la toma en el segundo cinco y la bajada en el cuarenta y cinco. Revisá ambas órdenes y sus ventanas. Liberá primero la toma y luego la bajada. Avanzá hasta cuarenta segundos. Comprobá la escena almacenada. A los ochenta segundos revisá el envío y el estado final del producto. Contrastá la entrega y la huella del PNG. El archivo lógico sigue a bordo. Anotá la trama y el espacio restante. Si falta evidencia, dejala pendiente.

**Comprobación.** En la ejecución nominal se comprueba el almacenamiento, la entrega y la huella del producto. Si falta alguna prueba, mostrar el pendiente y detener el recorrido.

<a id="05-apertura"></a>

## 05 · Apertura de turno

Módulos M01 y M06. [Subtítulos WebVTT](subtitulos/05-apertura.vtt)

**Preparación.** Perfil Operations disponible con el receptor de su práctica en ejecución. Usar una guardia de demostración y distinguir el estado inicial de un relevo anterior si lo hubiera.

| Tiempo de montaje | Acción de captura                                                         |
| ----------------- | ------------------------------------------------------------------------- |
| 00:00–00:06       | Mostrar Práctica y Puestos. Excluir nombres de cuenta.                    |
| 00:06–00:12       | Desde Meridiano integrado elegir Apertura.                                |
| 00:12–00:18       | Localizar los datos del receptor y la actualización de Yamcs.             |
| 00:18–00:24       | Señalar el reloj de misión y el civil.                                    |
| 00:24–00:30       | Abrir Estaciones, ubicar la ventana asignada y su final.                  |
| 00:30–00:36       | Abrir Nave y una fila con calidad y edad.                                 |
| 00:36–00:42       | Revisar Relevo y las órdenes pendientes. Coordinar quién avanza el reloj. |
| 00:42–00:48       | Registrar Estado inicial en el expediente, con responsable.               |

### Transcripción de 05

Al recibir la guardia, confirmá objetivo, función y ciclo de práctica. En Apertura buscá los servicios que sostienen este turno. Revisá cuándo se comprobó el receptor y cuándo se actualizó Yamcs. El reloj de misión puede estar en pausa. El reloj civil sigue avanzando. Confirmá qué estación está operativa y cuánto queda de contacto. Para decidir, revisá el canal, la edad y la calidad de la medida. Acordá quién conduce el reloj y qué órdenes siguen sin confirmar. Anotá restricciones y próximo control. La guardia comienza con ese acuerdo.

**Comprobación.** Queda asentada la disponibilidad del puesto, el próximo contacto, la fuente de telemetría, las limitaciones y quién maneja el reloj.

<a id="06-ingenieria"></a>

## 06 · La misma medida en Yamcs y Open MCT

Módulo M02. [Subtítulos WebVTT](subtitulos/06-ingenieria.vtt)

**Preparación.** Perfil Operations, permiso de consulta vigente y generación de varias tramas durante contacto. Usar dos ventanas del mismo ejercicio.

| Tiempo de montaje | Acción de captura                                                                           |
| ----------------- | ------------------------------------------------------------------------------------------- |
| 00:00–00:06       | Desde Puestos abrir Yamcs y ubicar la lista de parámetros del ejercicio.                    |
| 00:06–00:12       | Seleccionar EPS_SOC y mostrar su unidad.                                                    |
| 00:12–00:18       | Ubicar una medición en el histórico y conservar la hora de generación.                      |
| 00:18–00:24       | Volver a Puestos y abrir Open MCT.                                                          |
| 00:24–00:30       | Ajustar los límites del intervalo de la curva.                                              |
| 00:30–00:36       | Localizar el parámetro y comparar hora y unidad.                                            |
| 00:36–00:42       | Mostrar una discontinuidad sólo si existe. En caso contrario indicar continuidad observada. |
| 00:42–00:48       | Volver al expediente y dejar constancia del contraste.                                      |

### Transcripción de 06

Yamcs organiza los parámetros del ejercicio en curso. Buscá EPS_SOC, la carga de batería expresada en porcentaje. Elegí una muestra y anotá el valor junto con su hora de generación UTC. Abrí Open MCT desde el mismo Hub. Elegí Estado de misión. Incluí la hora anotada y unas muestras anteriores y posteriores. Compará la misma medida sin confundir generación con recepción. Un tramo sin muestras es un hueco. Evitá interpretarlo como un cero. Ambos clientes comparten la recepción. Anotá el alcance de esta comparación.

**Comprobación.** Queda documentada la coincidencia o diferencia en un instante y la limitación de una fuente compartida.

<a id="07-observacion"></a>

## 07 · Investigar en Wazuh y Zabbix

Módulos C04 y T03. [Subtítulos WebVTT](subtitulos/07-observacion.vtt)

**Preparación.** Perfil Cyber Range habilitado, rol de Análisis y paneles activos del aula. Elegir un intervalo de demostración con datos públicos sintéticos. Con panel ausente dejar pendiente la toma.

| Tiempo de montaje | Acción de captura                                                    |
| ----------------- | -------------------------------------------------------------------- |
| 00:00–00:06       | Abrir Puestos y mostrar qué paneles del ejercicio están disponibles. |
| 00:06–00:12       | Acceder a Zabbix y filtrar el equipo indicado por Ingeniería.        |
| 00:12–00:18       | Encuadrar un ítem, última actualización y estado de problema.        |
| 00:18–00:24       | Registrar en privado la ventana de tiempo civil y el activo.         |
| 00:24–00:30       | Abrir Wazuh desde Puestos sin mostrar autenticación ni identidad.    |
| 00:30–00:36       | Mostrar únicamente los campos públicos de una fila sintética.        |
| 00:36–00:42       | Anotar dos hipótesis y solicitar una evidencia local independiente.  |
| 00:42–00:48       | En el expediente distinguir observación, hipótesis e impacto.        |

### Transcripción de 07

Confirmá que ambos paneles corresponden a la práctica que vas a investigar. En Zabbix elegí el equipo observado. Revisá sus datos más recientes. Contrastá el valor con su edad y el estado del problema. Guardá el intervalo civil del indicio. La misión tiene otro reloj. En Wazuh consultá los eventos del mismo activo e intervalo. Ubicá la hora, la regla y su nivel. Leé qué observación la originó. La coincidencia temporal ayuda a buscar. Pedí un registro que la contraste. Registrá qué sabés, qué falta y qué decisión está afectada.

**Comprobación.** Se registra intervalo, activo, vigencia, indicio y fuente de contraste. No atribuir una causa o autor a partir de la coincidencia temporal.

<a id="08-linux"></a>

## 08 · Administración autorizada de Linux

Módulos T02 y T04. [Subtítulos WebVTT](subtitulos/08-linux.vtt)

**Preparación.** Operations o Cyber Range, opción Terminal Linux y MFA activa. Ingeniería asignada en la copia descartable. Recortar a la zona autorizada de la terminal. Se muestran sólo lecturas.

| Tiempo de montaje | Acción de captura                                                            |
| ----------------- | ---------------------------------------------------------------------------- |
| 00:00–00:06       | Mostrar en el lanzador únicamente la opción Terminal Linux y MFA.            |
| 00:06–00:12       | Cortar durante todo el ingreso. Retomar en el menú del aula.                 |
| 00:12–00:18       | Usar ayuda y señalar estado.                                                 |
| 00:18–00:24       | Elegir linux y luego ayuda en la consola de ingeniería.                      |
| 00:24–00:30       | Sólo si figura en ayuda, usar ps -C nginx -o pid,user,stat,comm.             |
| 00:30–00:36       | Con ss -ltn identificar la escucha de aula. Omitir direcciones del plano.    |
| 00:36–00:42       | Volver al menú mediante salir, consultar registros y la respuesta en estado. |
| 00:42–00:48       | Registrar los hallazgos. No salir del menú principal durante otras tareas.   |

### Transcripción de 08

La terminal autorizada administra sólo la copia de entrenamiento. Completá el ingreso en privado. Confirmá tu función y el ámbito. Pedí ayuda para ver el catálogo. Elegí estado para una primera lectura. En la consola Linux consultá otra vez los comandos admitidos en esa sesión. Localizá el proceso de servicio. Anotá si existe y cómo figura. Contrastá el proceso con la escucha. Son pruebas diferentes. Revisá la respuesta y los registros antes de proponer un cambio. Informá el alcance del diagnóstico. Coordiná el cierre con el equipo.

**Comprobación.** Se distingue el proceso de la escucha y de la respuesta de servicio. La demostración termina sin modificar el receptor ni el anfitrión.

<a id="09-identidad"></a>

## 09 · Gestión de identidades de aula

Módulos C02 y C03. [Subtítulos WebVTT](subtitulos/09-identidad.vtt)

**Preparación.** Cyber Range, terminal autorizada y rol de Seguridad. Usar exclusivamente cuenta ficticia de demostración con autorización y reversión acordadas. Dos perfiles separados del navegador.

| Tiempo de montaje | Acción de captura                                                                     |
| ----------------- | ------------------------------------------------------------------------------------- |
| 00:00–00:06       | Mostrar la diferencia entre la cuenta federada y el ámbito de aula en Puestos.        |
| 00:06–00:12       | Abrir la consola del aula. Cortar durante el ingreso.                                 |
| 00:12–00:18       | Encuadrar la función efectiva de la cuenta de demostración sin nombres.               |
| 00:18–00:24       | Anotar fuera de plano el estado inicial y el número de sesiones.                      |
| 00:24–00:30       | Explicar la autorización. Interrumpir la toma durante cualquier gestión de la cuenta. |
| 00:30–00:36       | Con el perfil de uso previo hacer una consulta protegida de lectura.                  |
| 00:36–00:42       | Comprobar el nuevo ingreso fuera de cámara y mostrar sólo el resultado categórico.    |
| 00:42–00:48       | Registrar la diferencia y ejecutar el retorno autorizado fuera de plano.              |

### Transcripción de 09

Diferenciá tu cuenta personal de la identidad ficticia del aula. Usá un perfil de navegador separado para la administración autorizada. Compará grupo y función asignada. El permiso lo aplica cada servicio. Antes de actuar, registrá el alcance y las sesiones de la cuenta de prueba. Si existe autorización, aplicá sólo el cambio acordado para esa cuenta. Probá una consulta nueva del cliente que conservaba la sesión anterior. Contrastá ese resultado con el de un ingreso nuevo en el mismo servicio. Documentá cualquier acceso residual y verificá el retorno acordado.

**Comprobación.** El informe separa permisos, estado de la identidad y vigencia de la sesión de cada cliente. Las pantallas de factores y datos particulares quedan fuera de la grabación.

<a id="10-evaluacion"></a>

## 10 · Cierre y evaluación del entrenamiento

Módulos M06 y C05. [Subtítulos WebVTT](subtitulos/10-evaluacion.vtt)

**Preparación.** Sesión individual nominal autorizada para cierre, con producto de ejemplo y expediente sin datos privados. Para el contraste supervisado, mostrar sólo la rúbrica pública del participante.

| Tiempo de montaje | Acción de captura                                                                 |
| ----------------- | --------------------------------------------------------------------------------- |
| 00:00–00:06       | Revisar la cola de mando y el último estado de producto.                          |
| 00:06–00:12       | En Expediente abrir las evidencias y los pendientes.                              |
| 00:12–00:18       | Asignar responsable y próxima comprobación a cada pendiente.                      |
| 00:18–00:24       | En Relevo revisar restricciones y escribir alternativas consideradas.             |
| 00:24–00:30       | En Evaluación revisar el texto antes de pulsar Entregar y cerrar.                 |
| 00:30–00:36       | Confirmar sólo el cierre autorizado. Evitar la secuencia reservada del escenario. |
| 00:36–00:42       | Mostrar sólo el recuento de imágenes y verificaciones del caso nominal.           |
| 00:42–00:48       | Mostrar dimensiones públicas sin puntuaciones ni personas. Volver al lanzador.    |

### Transcripción de 10

Antes de entregar, revisá las órdenes y el estado real de la descarga. Contrastá cada afirmación con una trama o un registro del servicio. Dejá un responsable y un criterio para comprobar lo que queda abierto. Explicá qué decidiste y qué alternativa habrías elegido con menos evidencia. En una práctica individual, la entrega cierra el libro. Revisá antes de aceptar. En un turno supervisado coordiná la entrega con quien dirige la práctica. Una entrega técnica correcta no determina la calificación personal. Revisá la devolución con el equipo y acordá qué practicar la próxima vez.

**Comprobación.** La entrega deja un parte verificable. Se distingue el resultado técnico de la valoración humana sin mostrar la vista reservada.
