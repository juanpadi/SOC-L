/* Lecciones públicas. Las preguntas son autoevaluaciones, independientes de la rúbrica del turno. */
(() => {
  'use strict';
  const ref = (name, url) => ({ name, url });
  const book = {
    wsl: ref(
      'Microsoft · Windows Subsystem for Linux',
      'https://learn.microsoft.com/en-us/windows/wsl/about'
    ),
    ubuntu: ref(
      'Ubuntu · Archivos, rutas y terminal',
      'https://ubuntu.com/tutorials/command-line-for-beginners'
    ),
    net: ref(
      'Ubuntu Server · Introducción a redes',
      'https://ubuntu.com/server/docs/introduction-to-networking/'
    ),
    http: ref('IETF · Semántica HTTP, RFC 9110', 'https://www.rfc-editor.org/rfc/rfc9110.html'),
    oidc: ref('Keycloak · OpenID Connect', 'https://www.keycloak.org/securing-apps/oidc-layers'),
    kc: ref(
      'Keycloak · Administración del servidor',
      'https://www.keycloak.org/docs/latest/server_admin/'
    ),
    ops: ref('ESA · Entrenamiento OPS-SAT Space Lab', 'https://www.opssat.esa.int/training'),
    orbit: ref(
      'ESA · Tipos de órbitas',
      'https://www.esa.int/Enabling_Support/Space_Transportation/Types_of_orbits'
    ),
    conae: ref(
      'CONAE · Misión SAOCOM',
      'https://www.argentina.gob.ar/ciencia/conae/misiones-espaciales/saocom'
    ),
    power: ref(
      'NASA · Small Spacecraft Technology, capítulo 3',
      'https://www.nasa.gov/smallsat-institute/sst-soa/power-subsystems/'
    ),
    thermal: ref(
      'NASA · Small Spacecraft Technology, capítulo 7',
      'https://www.nasa.gov/smallsat-institute/sst-soa/thermal-control/'
    ),
    ground: ref(
      'NASA · Small Spacecraft Technology, capítulo 11',
      'https://www.nasa.gov/smallsat-institute/sst-soa/ground-data-systems-and-mission-operations/'
    ),
    packet: ref('CCSDS · Space Packet Protocol 133.0-B-2', 'https://ccsds.org/Pubs/133x0b2e2.pdf'),
    control: ref(
      'ECSS · Operabilidad del segmento espacial, Rev. 1',
      'https://ecss.nl/standard/ecss-e-st-70-11c-rev-1-space-segment-operability-15-october-2025/'
    ),
    tm: ref(
      'Yamcs · Interfaz de telemetría',
      'https://docs.yamcs.org/yamcs-server-manual/web-interface/telemetry/'
    ),
    tc: ref(
      'Yamcs · Envío e historial de órdenes',
      'https://docs.yamcs.org/yamcs-server-manual/web-interface/commanding/'
    ),
    mct: ref('NASA · Open MCT', 'https://nasa.github.io/openmct/'),
    item: ref('Zabbix 7.0 · Ítems', 'https://www.zabbix.com/documentation/7.0/en/manual/config/items'),
    trigger: ref(
      'Zabbix 7.0 · Disparadores',
      'https://www.zabbix.com/documentation/7.0/en/manual/config/triggers'
    ),
    pg: ref(
      'PostgreSQL 16 · Copia física consistente',
      'https://www.postgresql.org/docs/16/backup-file.html'
    ),
    hash: ref(
      'Microsoft · Comprobación con Get-FileHash',
      'https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/get-filehash'
    ),
    sha: ref(
      'NIST · Secure Hash Standard, FIPS 180-4',
      'https://csrc.nist.gov/pubs/fips/180-4/upd1/final'
    ),
    nist: ref('NIST IR 8401 · Segmento terrestre', 'https://csrc.nist.gov/pubs/ir/8401/final'),
    csf: ref('NIST · Cybersecurity Framework 2.0', 'https://www.nist.gov/cyberframework'),
    ir: ref(
      'NIST SP 800-61 Rev. 3 · Respuesta a incidentes',
      'https://csrc.nist.gov/pubs/sp/800/61/r3/final'
    ),
    ad: ref(
      'Microsoft · Active Directory Domain Services',
      'https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/get-started/virtual-dc/active-directory-domain-services-overview'
    ),
    samba: ref(
      'Samba · Administración de directorio',
      'https://www.samba.org/samba/docs/current/man-html/samba-tool.8.html'
    ),
    waz: ref(
      'Wazuh · Arquitectura',
      'https://documentation.wazuh.com/current/getting-started/architecture.html'
    ),
    rules: ref(
      'Wazuh · Análisis con reglas',
      'https://documentation.wazuh.com/current/user-manual/ruleset/index.html'
    ),
    sparta: ref('The Aerospace Corporation · SPARTA', 'https://sparta.aerospace.org/tactic/SPARTA'),
    mitre: ref('MITRE ATT&CK · Enterprise', 'https://attack.mitre.org/matrices/enterprise/'),
    isms: ref('ISO/IEC 27001:2022 · Gestión de seguridad', 'https://www.iso.org/standard/27001'),
    controls: ref(
      'ISO/IEC 27002:2022 · Controles de seguridad',
      'https://www.iso.org/standard/75652.html'
    ),
  };
  const basics = 'Fundamentos',
    mission = 'Operaciones de misión',
    ground = 'Ingeniería terrestre',
    security = 'Ciberseguridad espacial';
  window.ACADEMY = {
    es: [
      {
        id: 'F01',
        track: basics,
        title: 'Instalar y abrir la práctica correcta',
        purpose:
          'Elegir un perfil, distinguir preparación de inicio y ubicar el objetivo de la primera práctica.',
        requires:
          'Equipo autorizado con el paquete de SOC-L, Python 3.12 x64 desde 3.12.16 y un navegador local. No se necesita experiencia de terminal.',
        theory:
          'Una carpeta agrupa archivos. El lanzador abre las herramientas de la instalación en esa carpeta. Preparar dependencias habilita el programa. Iniciar crea una sesión. Essential permite practicar localmente. Operations suma servicios de ingeniería y Cyber Range añade escenarios defensivos. Cada perfil requiere recursos distintos. La nave es una simulación y los archivos de una práctica son independientes del turno operacional.',
        glossary:
          'Dependencia significa componente requerido. Perfil indica qué recursos se cargan. Una sesión es un período de acceso.',
        sources: [book.ubuntu, book.wsl],
        image: 'hub.png',
        practice:
          'Abrí SOC-L, elegí Entrenamiento y seleccioná Essential. Para preparar una instalación nueva usá Administración y abrí Mantenimiento local. En el puesto preparado elegí Primera observación y Guiada. Iniciá la práctica y, cuando el puesto responda, abrí el Hub. Leé el objetivo sin avanzar el reloj. Si falta un requisito, registrá el aviso y pedí asistencia.',
        question: 'Querés repetir una práctica local en un equipo ya preparado. ¿Qué necesitás hacer?',
        options: [
          'Reinstalar todas las herramientas',
          'Iniciar una práctica de Essential',
          'Abrir una consola de administración de Windows',
        ],
        answer: 1,
        feedback:
          'La preparación instala requisitos. Cada sesión se inicia desde el lanzador con el perfil elegido.',
        errors:
          'Abrir dos instancias para resolver una demora, cambiar de carpeta en plena instalación o confundir la escuela clásica con el ciclo del Hub.',
      },
      {
        id: 'F02',
        track: basics,
        title: 'Qué ocurre al abrir una herramienta',
        purpose: 'Distinguir cliente, servicio e identidad y clasificar dos respuestas de acceso.',
        requires:
          'F01 y acceso al Hub. Para una sesión federada se necesita una cuenta de práctica propia.',
        theory:
          'El navegador es un cliente. Envía una solicitud al servicio que atiende en una dirección y un puerto. Un servicio puede funcionar aunque rechace una solicitud. Una respuesta HTTP 401 pide autenticación válida. Un 403 indica que el servidor rechaza el acceso. En perfiles federados Keycloak comprueba la identidad y el puesto vuelve a comprobar la función. Una pestaña abierta puede conservar datos antiguos.',
        glossary:
          'HTTP es el protocolo de intercambio web. Autenticación comprueba quién ingresa. Autorización determina qué puede hacer. MFA usa varios factores de autenticación.',
        sources: [book.http, book.oidc],
        image: 'archivo-acceso.png',
        practice:
          'En el Hub, anotá perfil, función y dos herramientas disponibles. Con servicios integrados comprobá además su estado en Apertura. Usá la captura histórica de acceso sólo para reconocer Keycloak. En tu sesión abrí un recurso permitido y regresá al Hub. Explicá a quién consultarías por una función ausente. Dejá fuera del informe claves y códigos.',
        question:
          'El puesto reconoce tu cuenta y devuelve HTTP 403 al solicitar una operación. ¿Qué verificás primero?',
        options: [
          'El permiso de tu función para ese ejercicio',
          'La distancia a la nave',
          'La capacidad de la batería',
        ],
        answer: 0,
        feedback:
          'Una negativa puede ser una aplicación correcta del permiso. Confirmá función y alcance antes de pedir asistencia.',
        errors:
          'Compartir cuenta, anotar el segundo factor o diagnosticar una caída de red sólo por un rechazo de acceso.',
      },
      {
        id: 'F03',
        track: basics,
        title: 'Leer una órbita desde tierra',
        purpose:
          'Identificar una estación, medir su ventana en segundos y distinguirla de un intervalo iluminado.',
        requires: 'F01 y una vista de Estaciones o la captura orbital de referencia.',
        theory:
          'En órbita baja la nave se desplaza sobre distintas regiones de la Tierra. La traza marca el recorrido de su proyección sobre la superficie. Una estación puede verla cuando supera la elevación mínima. Aquí es de 10°. La luz depende de la sombra de la Tierra, mientras que la cobertura depende de la estación. Un pase iluminado permite planificar tareas con necesidades diferentes. SAOCOM es una misión argentina real con instrumentos propios. Ñandú-1 es ficticia.',
        glossary:
          'AOS abre la ventana. LOS la termina. Elevación es el ángulo sobre el horizonte. UTC es la referencia horaria común.',
        sources: [book.orbit, book.conae],
        image: 'archivo-orbita.png',
        practice:
          'Buscá COR en la captura histórica. Restá 14:57:56 de 15:05:51 UTC y convertí el intervalo a segundos. En Planificación localizá el próximo pase de tu ciclo y comparalo con un eclipse. Anotá las dos horas y el nombre de la estación.',
        question: '¿Cuánto dura la ventana histórica de Córdoba entre esas horas?',
        options: ['351 segundos', '795 segundos', '475 segundos'],
        answer: 2,
        feedback:
          'Hay siete minutos y 55 segundos completos. A las 15:00 quedan 351 segundos, porque el contacto ya había comenzado.',
        errors:
          'Confundir período orbital con duración del pase, mezclar horas locales con UTC o suponer que toda la zona iluminada tiene enlace.',
      },
      {
        id: 'F04',
        track: basics,
        title: 'Quién genera, orienta y protege',
        purpose: 'Vincular seis subsistemas con una lectura cada uno y calcular un margen de potencia.',
        requires: 'F03 y la página Nave de una práctica nominal.',
        theory:
          'EPS genera y distribuye energía. TCS regula temperaturas. ADCS orienta la nave. OBC procesa y almacena. COMMS transporta datos y PAY representa la cámara. FDIR reúne detección de fallas y respuestas automáticas. En simulación, la generación menos la demanda es el margen en vatios. La energía almacenada se expresa en vatios hora. Una batería puede seguir disponible cuando el margen instantáneo es negativo.',
        glossary:
          'W mide potencia. Wh mide energía. SOC expresa la fracción de carga. NADIR apunta hacia la Tierra. SAFE es un modo de protección.',
        sources: [book.power, book.thermal],
        image: 'nave.png',
        practice:
          'En Nave buscá EPS_SOLAR, TCS_CAM, ADCS_MODE, OBC_FREE, COMMS_DOWN y PAY_STATE. Registrá unidades o estados. Restá EPS_LOAD de EPS_SOLAR en la misma muestra y compará con EPS_NET. Anotá si la batería admitiría más carga.',
        question: 'Con 44,50 W solares y 33,46 W de demanda, ¿cuál es el margen?',
        options: ['11,04 Wh almacenados', '11,04 W positivos', '77,96 W disponibles'],
        answer: 1,
        feedback:
          '44,50 menos 33,46 da 11,04 W. La carga efectiva depende del tiempo, las pérdidas y la capacidad libre.',
        errors:
          'Sumar porcentajes con vatios, comparar medidas de tramas diferentes o interpretar un eclipse previsto como una avería del panel.',
      },

      {
        id: 'M01',
        track: mission,
        title: 'Abrir la guardia y validar una trama',
        purpose: 'Registrar dos muestras válidas y justificar cuál usar para decidir.',
        requires: 'F04, una sesión de lectura y permiso para coordinar el reloj con quien lo controla.',
        theory:
          'La telemetría, o TM, es la información enviada por la nave simulada. Una trama puede generarse sin llegar a tierra. El archivo ordena lo recibido y puede conservar duplicados o entregas tardías. El reloj civil continúa en pausa. La edad de TM en Meridiano se mide en segundos de misión. La calidad se evalúa por canal. Una trama más reciente puede contener un canal inválido.',
        glossary:
          'Secuencia identifica una muestra dentro del ciclo. Generación marca su origen temporal. Recepción marca su llegada. GOOD indica calidad aceptable en origen.',
        sources: [book.packet, book.tm],
        image: 'mision.png',
        practice:
          'En el Hub y en Misión registrá ciclo, objetivo y estación. En TM / TC anotá secuencia, generación y recepción. Elegí EPS_SOC en Nave y añadí calidad y edad. Durante contacto avanzá 5 s si te corresponde el reloj. Repetí la lectura y explicá cualquier diferencia.',
        question:
          'Durante la pausa pasan treinta segundos de reloj civil. ¿Qué pasa con la edad en tiempo de misión?',
        options: [
          'Se mantiene si el tiempo de misión sigue detenido',
          'Aumenta siempre treinta segundos',
          'Se crea automáticamente una trama nueva',
        ],
        answer: 0,
        feedback:
          'La pausa congela el reloj de misión. La vigencia de la sonda de un servicio terrestre se mide por separado en tiempo civil.',
        errors:
          'Usar una misma secuencia dos veces como nueva evidencia o considerar válido todo el paquete porque un solo canal es bueno.',
      },
      {
        id: 'M02',
        track: mission,
        title: 'Contrastar Yamcs y Open MCT',
        purpose: 'Comparar el mismo parámetro en dos clientes y explicar qué valida la coincidencia.',
        requires:
          'M01. Operations o Cyber Range con acceso a Yamcs y Open MCT. En Essential podés leer la serie en Open MCT y dejar pendiente la comparación.',
        theory:
          'Yamcs organiza paquetes y parámetros según una base de datos de misión. Un procesador permite consultar el flujo y el archivo. Open MCT muestra series y tablas por intervalo. En SOC-L ambos utilizan la recepción del turno. Comparar los dos permite detectar diferencias de tiempo, unidades o presentación. La coincidencia de dos clientes que comparten una fuente no aporta otra medición física.',
        glossary:
          'Parámetro es un canal identificado. Intervalo delimita el tiempo consultado. Un hueco es una zona sin muestras utilizables.',
        sources: [book.tm, book.mct],
        image: 'mct.png',
        practice:
          'Abrí Yamcs desde el puesto y buscá EPS_SOC de tu ciclo. Tomá una hora UTC de generación con dato y dos muestras vecinas. En Open MCT abrí Estado de misión y ajustá el mismo intervalo. Compará valor, unidad y huecos. En la figura comprobá cuándo la serie superior vuelve a subir.',
        question: 'Ambas consolas muestran el mismo SOC a la misma hora. ¿Qué podés sostener?',
        options: [
          'Hay dos sensores independientes',
          'Todos los canales tienen calidad buena',
          'Los clientes concuerdan en ese dato compartido',
        ],
        answer: 2,
        feedback:
          'El contraste reduce dudas de representación. Para resolver dudas de origen hace falta otra evidencia autorizada, como un registro del receptor.',
        errors:
          'Comparar el último valor de una vista en vivo con una curva detenida, mezclar ciclos o interpretar un hueco como valor cero.',
      },
      {
        id: 'M03',
        track: mission,
        title: 'De una solicitud a un efecto comprobado',
        purpose: 'Seguir una consulta de estado y reunir tres evidencias de verificación.',
        requires:
          'M01, función Control, práctica nominal en pausa, contacto y TM reciente. Observación puede seguir la traza sin emitir.',
        theory:
          'Un telecomando o TC expresa una operación y sus argumentos. La recepción de la solicitud, la aceptación de la nave, la ejecución y la verificación son etapas distintas. Para órdenes críticas se exige una aprobación de Dirección con otra identidad. La verificación requiere una TM posterior dentro del plazo, aumento del contador, marca correlacionada y efecto válido. El mismo control de misión procesa las solicitudes admitidas desde Yamcs.',
        glossary:
          'Liberar autoriza que la cola despache. Acuse confirma recepción. Plazo delimita hasta cuándo vale la evidencia. Un TC crítico exige segunda decisión.',
        sources: [book.control, book.tc],
        image: 'mando.png',
        practice:
          'En TM / TC anotá OBC_TC_COUNT y OBC_QUERIES. Con permiso, solicitá SYS_QUERY sin argumentos por una sola interfaz. En Meridiano liberá la solicitud local y avanzá 5 s. Abrí su historial. Registrá secuencia posterior, marca y aumento de consultas. Si falta evidencia, detené el ensayo.',
        question: 'La traza dice EJECUTADO pero todavía no llegó una trama nueva. ¿Qué corresponde?',
        options: [
          'Reemitir por el otro cliente',
          'Esperar evidencia hasta el plazo y conciliar si vence',
          'Anotar VERIFICADO manualmente',
        ],
        answer: 1,
        feedback:
          'El estado de ejecución no prueba el efecto medido. Una segunda orden podría repetir una acción que ya ocurrió.',
        errors:
          'Emitir por dos ventanas, usar la propia aprobación para un mando crítico o confundir una marca de correlación con una firma digital.',
      },
      {
        id: 'M04',
        track: mission,
        title: 'Reservar luz, energía y contacto',
        purpose: 'Diseñar una toma y una descarga con tiempos, memoria y reserva comprobables.',
        requires:
          'F03, F04 y M01. Primera observación nueva en T+0, con Planificación y sin reservas previas.',
        theory:
          'Una toma requiere 30 s iluminados, seguimiento NADIR y espacio para 48 MiB. Se puede cargar con antelación. La descarga necesita contacto al ejecutarse. A 2 MiB por segundo, transferir 48 MiB lleva 24 s y se reservan 25 s en la grilla de 5 s. El plan exige conservar al menos 25 % de batería. El calendario estima recursos a partir de TM recibida y geometría.',
        glossary:
          'Grilla es el paso de programación. MiB mide volumen binario. Una reserva bloquea recursos en un intervalo. Proyección es un cálculo sobre hipótesis.',
        sources: [book.power, book.ground],
        image: 'plan.png',
        practice:
          'Con el reloj en pausa comprobá FL-01, PAY_READY, OBC_FREE, NADIR y el contacto COR. En Planificación reservá una secuencia para una escena nueva, prioridad 2, toma en T+5 y bajada en T+45. Guardá los dos ID, el mínimo de carga y el margen hasta LOS. No liberes todavía.',
        question: '¿Qué intervalo ocupa la reserva completa de bajada que empieza en T+45?',
        options: ['Desde T+45 hasta T+70', 'Desde T+5 hasta T+35', 'Desde T+45 hasta T+93'],
        answer: 0,
        feedback:
          'El envío físico simulado dura 24 s. Se redondea al siguiente múltiplo de cinco para reservar el recurso.',
        errors:
          'Programar en sombra, usar un ID repetido, contar la descarga como espacio liberado o reservar sobre una estación en mantenimiento.',
      },
      {
        id: 'M05',
        track: mission,
        title: 'Entregar una escena íntegra',
        purpose:
          'Diferenciar adquisición, almacenamiento, transmisión y entrega y explicar el espacio que queda.',
        requires:
          'M04, las dos reservas vigentes, Control y autorización para usar el reloj de una práctica nominal.',
        theory:
          'La carga útil produce una escena lógica y la computadora conserva una copia. STORED indica almacenamiento. SENDING indica transferencia. DELIVERED requiere completar y contrastar el contenido. Una pérdida de recepción puede dejar progreso parcial. El archivo sigue ocupando espacio hasta un borrado autorizado. La huella SHA-256 de la miniatura identifica el PNG, cuyo tamaño puede diferir del volumen simulado.',
        glossary:
          'Producto es la escena identificada. Huella es el resumen calculado sobre bytes. Transferencia parcial conserva progreso para otra ventana.',
        sources: [book.sha, book.hash],
        image: 'mision.png',
        practice:
          'Revisá y liberá primero la toma y después la bajada. Avanzá por pasos. En T+35 comprobá producto y espacio. Hacia T+70 buscá estado final, contador de entregas y 48 MiB transferidos. Conservá la huella pública del producto de práctica. Si se autoriza guardar, usá únicamente la carpeta privada del ejercicio.',
        question:
          'Comenzaste con 512 MiB libres y acabás de entregar una escena de 48 MiB. Sin borrado, ¿cuánto queda libre?',
        options: ['512 MiB', '48 MiB', '464 MiB'],
        answer: 2,
        feedback:
          'La copia en tierra no elimina la escena de la computadora. 512 menos 48 deja 464 MiB libres.',
        errors:
          'Dar por entregada una imagen sólo por la verificación del inicio o liberar memoria antes de comprobar la integridad.',
      },
      {
        id: 'M06',
        track: mission,
        title: 'Responder y pasar la guardia',
        purpose:
          'Redactar un relevo que distinga condición, evidencia, decisión, responsable y próxima comprobación.',
        requires:
          'M01 a M03 y acceso al procedimiento del subsistema observado. Puede ensayarse con una pérdida prevista de contacto.',
        theory:
          'Una contingencia exige preservar el estado y revisar el procedimiento aplicable antes de intervenir. Una alarma reconocida puede seguir activa. Registrá hechos observados por separado de las hipótesis. Un relevo útil indica qué acción está pendiente, quién la toma y cuándo debe contrastar el resultado. La persona entrante debe poder continuar sin reconstruir todo el turno.',
        glossary:
          'Reconocimiento deja constancia de lectura. Escalamiento transfiere una decisión. Riesgo residual es lo que sigue expuesto tras una medida.',
        sources: [book.ops, book.control],
        image: 'relevo.png',
        practice:
          'En el expediente anotá la condición, UTC y TM de respaldo. Seleccioná el procedimiento pertinente. Redactá un pendiente con responsable y criterio de cierre. En Relevo incluí próximo pase, restricciones y órdenes sin verificación. Pedí a otra persona que identifique la próxima comprobación.',
        question: '¿Qué nota permite retomar el turno sin inferir la situación?',
        options: [
          'Todo parece normal',
          'TM 84 en LOS previsto. Estaciones verificará nueva recepción al próximo AOS',
          'Alarma vista',
        ],
        answer: 1,
        feedback:
          'La segunda nota permite localizar el hecho y saber quién lo revisará y en qué momento. El pase real se identifica en el calendario del turno.',
        errors:
          'Cerrar casos por reconocimiento, ocultar una orden sin verificar o atribuir una causa sin evidencia.',
      },

      {
        id: 'T01',
        track: ground,
        title: 'Seguir una trama por el segmento terrestre',
        purpose:
          'Trazar el recorrido de una trama y señalar dos puntos de observación independientes del gráfico de misión.',
        requires: 'F02 y M01. Las sondas del receptor Linux requieren un perfil con servicios.',
        theory:
          'La estación entrega el paquete a un receptor. El puesto valida la respuesta y archiva la recepción. Yamcs recibe una copia de ese flujo y Open MCT consulta el archivo. El proceso Linux, la sonda de servicio y los registros de la estación aportan señales sobre el transporte. Una respuesta del servicio de salud prueba su disponibilidad en ese instante. No basta para demostrar que recibió una trama nueva de la misión.',
        glossary:
          'Segmento terrestre reúne estación, recepción y control. Sonda es una comprobación limitada. Archivo conserva las muestras recibidas.',
        sources: [book.ground, book.net],
        image: 'archivo-zabbix.png',
        practice:
          'Dibujá estación, receptor, archivo y dos consumidores. Ubicá en ese dibujo la sonda y la secuencia de TM. En Tierra identificá la disponibilidad de la recepción y contrastala con una hora de generación. Si sólo disponés de la figura histórica, separá los servicios observados de lo que queda por comprobar.',
        question:
          'Tenés una sonda correcta y una curva sin muestras nuevas. ¿Qué comprobación aporta información adicional?',
        options: [
          'Volver a mirar la misma curva',
          'Comprobar contacto, contador del receptor y última generación archivada',
          'Cambiar la escala de la curva',
        ],
        answer: 1,
        feedback:
          'Las tres comprobaciones distinguen ausencia prevista de señal, interrupción de entrega y retraso de distribución.',
        errors:
          'Suponer que todas las vistas son sensores independientes o mezclar el centro permanente con el receptor de práctica.',
      },
      {
        id: 'T02',
        track: ground,
        title: 'Diagnóstico Linux sin modificar el servicio',
        purpose:
          'Distinguir el proceso, la escucha y la respuesta de una aplicación en la copia autorizada.',
        requires:
          'T01 y acceso concedido a Ingeniería en una terminal descartable. Sin esa terminal usá el análisis de la figura.',
        theory:
          'Linux ejecuta procesos identificados por un número. Para recibir una solicitud de red, un servicio necesita una dirección y un puerto de escucha. El proceso puede existir sin responder correctamente. Los registros permiten comparar el momento del síntoma con los cambios del servicio. La terminal de aula define sus acciones admitidas. La captura histórica muestra otra perspectiva, la del monitor de infraestructura.',
        glossary:
          'PID identifica al proceso. Escucha significa que un proceso espera conexiones. Un registro conserva un hecho y su hora.',
        sources: [book.ubuntu, book.net],
        image: 'archivo-zabbix.png',
        practice:
          'Comprobá el ámbito descartable en Puestos y en Consola Linux. Desplegá Comandos disponibles y compará la lista de procesos, los puertos locales y la respuesta de salud. Anotá existencia del proceso, escucha y resultado HTTP. Si no hay terminal, indicá qué dos de esos hechos no demuestra por sí solo el valor del agente en la figura.',
        question: 'El proceso existe pero la prueba HTTP no responde. ¿Qué harías antes de intervenir?',
        options: [
          'Reiniciar el anfitrión',
          'Marcar el servicio como recuperado',
          'Comprobar escucha, ruta del servicio y registros de la instancia',
        ],
        answer: 2,
        feedback:
          'La evidencia debe localizar dónde falla la ruta. Un proceso visible por sí solo no acredita que se pueda usar la aplicación.',
        errors:
          'Trabajar sobre una distribución personal, copiar archivos de configuración completos o intervenir antes de conservar el estado.',
      },
      {
        id: 'T03',
        track: ground,
        title: 'Leer una alerta de Zabbix',
        purpose: 'Distinguir muestra reciente, problema activo y ausencia de datos para un servicio.',
        requires: 'T01. Zabbix del ejercicio o la imagen de referencia de Datos más recientes.',
        theory:
          'Un ítem conserva una medida asociada a un equipo. Un disparador evalúa una condición sobre sus valores y puede requerir varias muestras. Un problema puede persistir mientras llega la confirmación de recuperación. Si dejó de actualizarse una sonda, el último valor puede quedar en pantalla. Consultá su edad y la frecuencia esperada antes de concluir disponibilidad.',
        glossary:
          'Equipo es el objeto observado. Ítem es la medición. Disparador es la condición evaluada. Última comprobación muestra cuándo se actualizó el dato.',
        sources: [book.item, book.trigger],
        image: 'archivo-zabbix.png',
        practice:
          'Localizá en la figura un servicio y su última comprobación. En el ejercicio, filtrá por el equipo indicado en Tierra, compará el historial del ítem con Problemas y registrá la hora civil. Repetí tras una actualización. Si la evidencia envejece, anotá ese límite en lugar de asumir continuidad.',
        question:
          'Una sonda muestra 1 pero no se actualizó durante varios intervalos. ¿Qué estado podés defender?',
        options: [
          'La última lectura fue positiva. La disponibilidad actual queda sin confirmar',
          'El receptor sigue sano',
          'El receptor está detenido',
        ],
        answer: 0,
        feedback:
          'Un valor antiguo no describe el presente. Se necesita otra medición o evidencia local de la misma instancia.',
        errors:
          'Tomar un porcentaje de memoria por disponibilidad del receptor, ignorar filtros horarios o usar el reloj simulado para fechar un problema civil.',
      },
      {
        id: 'T04',
        track: ground,
        title: 'Comprobar la recuperación de extremo a extremo',
        purpose:
          'Formular un diagnóstico y exigir tres señales posteriores a una intervención autorizada.',
        requires:
          'T02 y T03. Práctica de ingeniería con autorización explícita para actuar sobre su copia. La figura histórica de Yamcs orienta la lectura del eje UTC.',
        theory:
          'La recuperación del proceso, la recuperación del servicio y la recuperación de la misión son hitos distintos. Antes de tocar un recurso registrá la condición, el activo, la última TM y el alcance permitido. Después buscá respuesta de aplicación, actualización del monitor y entrega de una muestra realmente posterior. Fuera de contacto esa última prueba debe esperar al AOS.',
        glossary:
          'Restitución devuelve una capacidad. Criterio de éxito define el resultado observable. Reversión devuelve la copia a una condición conocida.',
        sources: [book.trigger, book.tm],
        image: 'archivo-yamcs.png',
        practice:
          'En el expediente proponé una intervención acotada y la condición para detenerla. Pedí autorización antes de usar el control previsto de la copia. Verificá respuesta del receptor, problema despejado y nueva TM en Yamcs durante contacto. Si una parte falta, documentá qué comprobación queda y quién la toma.',
        question:
          'Zabbix acaba de despejar el problema durante un LOS previsto. ¿Qué queda por comprobar?',
        options: [
          'Nada, toda la misión está verificada',
          'Una nueva entrega de TM en la próxima ventana',
          'Que se borren las alarmas anteriores',
        ],
        answer: 1,
        feedback:
          'La sonda puede estar recuperada fuera de cobertura. Una secuencia posterior en contacto aporta la evidencia de misión restante.',
        errors:
          'Afirmar recuperación por un proceso iniciado, cerrar el caso durante un hueco sin dejar pendiente o actuar sobre otro ámbito.',
      },
      {
        id: 'T05',
        track: ground,
        title: 'Continuidad, copia y retorno',
        purpose:
          'Diferenciar reanudación y restauración y proponer un ensayo que no reemplace el original.',
        requires:
          'T04. Para manipular una copia se necesita la función responsable de continuidad y una práctica propia cerrada a nuevas acciones.',
        theory:
          'Reanudar vuelve a usar un estado conservado. Restaurar parte de una copia y debe producir un destino separado para comprobarlo. Una copia consistente conserva juntos los datos que una aplicación necesita. El cifrado protege el contenido. La comprobación de integridad y la apertura de prueba responden preguntas distintas. Medí hasta qué instante llegan los datos y cuánto tarda en volver la capacidad.',
        glossary:
          'Punto de recuperación identifica el último estado recuperable. Tiempo de recuperación mide la demora. Ensayo descartable permite retirar la prueba conservando el original.',
        sources: [book.pg, book.csf],
        image: 'relevo.png',
        practice:
          'Anotá ciclo, última secuencia y producto entregado. Con el responsable, compará esos tres datos con una restauración de ensayo en otro destino. Escribí la antigüedad del corte y el tiempo de recuperación. Sin autorización de copia, prepará sólo la lista de comprobación y dejá el resultado pendiente.',
        question: '¿Qué demuestra mejor que una copia de práctica es utilizable?',
        options: [
          'Su nombre incluye una fecha reciente',
          'El archivo cifrado tiene tamaño distinto de cero',
          'Se verifica y se abre en destino aparte con datos de control concordantes',
        ],
        answer: 2,
        feedback:
          'La prueba de apertura con datos esperados complementa la integridad del archivo y conserva una vía de vuelta al original.',
        errors:
          'Copiar una base activa como si fuera un corte consistente, restaurar sobre el original o atribuir una prueba local a todos los servicios.',
      },
      {
        id: 'C01',
        track: security,
        title: 'Evaluar el riesgo sobre la misión',
        purpose:
          'Seleccionar un activo, indicar una consecuencia operativa y justificar una prioridad y un control.',
        requires: 'F02 y M01. Alcance de la práctica identificado.',
        theory:
          'Confidencialidad limita la divulgación, integridad protege los datos y disponibilidad permite usarlos a tiempo. En misión también importa cuánto falta para que termine una ventana. NIST IR 8401 aplica el análisis de seguridad al segmento terrestre. SPARTA organiza riesgos del contexto espacial y ATT&CK Enterprise ayuda a ubicar el comportamiento observado en tierra. Estas referencias ordenan el análisis sin demostrar la causa de una alerta.',
        glossary:
          'Activo es algo que se protege. Amenaza puede causarle daño. Riesgo combina posibilidad y consecuencia. Control es una medida para reducirlo.',
        sources: [book.nist, book.sparta, book.mitre],
        image: 'expediente.png',
        practice:
          'Elegí un activo entre reloj, receptor y archivo. Registrá qué decisión depende de él, una pérdida posible de integridad o disponibilidad y el tiempo disponible para actuar. Proponé una evidencia para confirmar el alcance y una medida reversible con responsable.',
        question:
          'Quedan dos minutos de contacto y se discute la vigencia de la TM. ¿Qué dato cambia la prioridad de manera directa?',
        options: [
          'Qué decisión depende de esa TM antes de LOS',
          'El número de ventanas abiertas',
          'El tamaño del monitor',
        ],
        answer: 0,
        feedback:
          'El impacto y el tiempo restante ayudan a priorizar. Primero preservá la capacidad de decidir con evidencia válida.',
        errors:
          'Asignar intención por una alerta aislada, enumerar marcos sin aplicarlos o ignorar el efecto sobre el turno.',
      },
      {
        id: 'C02',
        track: security,
        title: 'Del directorio al permiso efectivo',
        purpose:
          'Dibujar cuatro capas de identidad y comprobar un permiso de lectura sin elevar privilegios.',
        requires:
          'F02 y una ficha de cuenta sintética o un ejercicio federado autorizado. El estudio del directorio puede hacerse en papel.',
        theory:
          'Active Directory Domain Services organiza objetos como cuentas y grupos. Samba puede prestar servicios de directorio compatibles. Keycloak puede federar un directorio y emitir identidad a una aplicación. Cada aplicación decide sus permisos según sus reglas, grupos y funciones asignadas. La existencia de un grupo en un diseño no demuestra que esté conectado a este ejercicio. Comprobá qué proveedor figura en el alcance antes de evaluar.',
        glossary:
          'Directorio organiza objetos. Grupo reúne identidades. Federación permite usar un proveedor externo. Una función delimita acciones autorizadas.',
        sources: [book.ad, book.samba, book.kc],
        image: 'archivo-acceso.png',
        practice:
          'Trazá cuenta ficticia, grupo, proveedor y función del puesto. Marcá cada relación como comprobada o propuesta. Consultá una vista de lectura permitida y anotá qué autoridad tendría que habilitar un cambio de función. Sin directorio asignado dejá su integración como hipótesis.',
        question:
          'Una cuenta pertenece a un grupo en el directorio. ¿Eso demuestra que puede emitir mandos?',
        options: [
          'Sí, todos los grupos tienen el mismo alcance',
          'Falta comprobar asignación y permiso vigente en la aplicación',
          'Sí, si puede abrir el navegador',
        ],
        answer: 1,
        feedback:
          'Un grupo es sólo una entrada de la decisión. Hay que contrastar proveedor, asignación local y autorización del servicio para ese ciclo.',
        errors:
          'Confundir un directorio con el inicio de sesión, tratar una cuenta de lectura como administrativa o modificar el dominio del anfitrión.',
      },
      {
        id: 'C03',
        track: security,
        title: 'Sesiones de Keycloak y revocación',
        purpose: 'Distinguir baja de cuenta, cierre de sesión y rechazo efectivo en dos aplicaciones.',
        requires:
          'C02. Ejercicio de identidades en Cyber Range, cuentas sintéticas y autorización del responsable del aula para cualquier cambio.',
        theory:
          'Keycloak puede autenticar a una persona para varios clientes. Una aplicación puede conservar su sesión local después de una modificación en el proveedor. Bloquear nuevos ingresos, cerrar sesiones y revocar permisos tienen efectos diferentes. La comprobación correcta incluye el estado del proveedor y una nueva petición protegida en cada servicio. Una pantalla ya cargada puede mantenerse en caché.',
        glossary:
          'Realm es un ámbito de identidades. Cliente es la aplicación registrada. SSO permite usar un ingreso para varios clientes. Revocar retira una concesión.',
        sources: [book.kc, book.oidc],
        image: 'archivo-acceso.png',
        practice:
          'En un caso autorizado anotá la función efectiva y el número de sesiones antes de actuar. Coordiná con Administración el cambio permitido sobre la cuenta de aula. Comprobá por separado una petición nueva del cliente anterior y un nuevo ingreso. Registrá el tiempo hasta el rechazo o el acceso residual. No guardes identificadores personales.',
        question:
          'El proveedor indica cero sesiones, pero el cliente permite una consulta protegida nueva. ¿Qué documentás?',
        options: [
          'Cierre total demostrado',
          'Una captura vieja sin consecuencias',
          'Acceso residual del cliente, con hora y acción comprobada',
        ],
        answer: 2,
        feedback:
          'La comprobación efectiva se hace en cada servicio. Registrá el resultado y escalá el acceso que persiste.',
        errors:
          'Cerrar sólo una pestaña, compartir credenciales, capturar un código de acceso o intervenir una identidad ajena al ejercicio.',
      },
      {
        id: 'C04',
        track: security,
        title: 'Leer una alerta de Wazuh y contrastarla',
        purpose:
          'Extraer cinco datos de una alerta y contrastar una hipótesis con una evidencia de otra procedencia.',
        requires: 'C01 y T01. Vista autorizada de Wazuh o captura de referencia con eventos sintéticos.',
        theory:
          'Un agente o una entrada local aporta eventos. El gestor los interpreta con decodificadores y reglas. Cuando corresponde se genera una alerta que puede consultarse en el panel. El nivel orienta la revisión. Para sostener una conclusión hacen falta el hecho de origen y su relación temporal con el activo afectado. Si faltan alertas, revisá también si el colector sigue observando.',
        glossary:
          'Evento es el hecho registrado. Regla evalúa una condición. Alerta es el resultado que requiere revisión. Correlación relaciona hechos con un criterio explícito.',
        sources: [book.waz, book.rules],
        image: 'archivo-wazuh.png',
        practice:
          'En la figura histórica elegí una fila y localizá hora, clase, regla, nivel y secuencia. En una práctica activa acotá la consulta a su intervalo y activo. Escribí dos explicaciones posibles y elegí una fuente de contraste, por ejemplo el registro del proveedor o la sonda del receptor. Resumí sin copiar datos privados.',
        question:
          'El panel no muestra alertas en el último intervalo. ¿Qué conviene descartar antes de concluir normalidad?',
        options: [
          'Un filtro equivocado o una interrupción de la recolección',
          'Que la cámara tenga una imagen guardada',
          'Que el reloj de misión use UTC',
        ],
        answer: 0,
        feedback:
          'La falta de observación y la ausencia de eventos pueden verse iguales. Revisá origen, intervalo, filtros y salud del colector.',
        errors:
          'Equiparar criticidad con prueba de una causa, contar dos vistas del mismo registro como fuentes independientes o publicar el evento completo.',
      },
      {
        id: 'C05',
        track: security,
        title: 'Integridad, contención y ejercicio integral',
        purpose:
          'Preparar un informe con dos hipótesis, evidencia independiente, una decisión autorizada y un criterio de retorno.',
        requires: 'M06, T04 y C01 a C04. Trabajo de equipo en un ejercicio defensivo autorizado.',
        theory:
          'Una huella detecta diferencias frente a una referencia confiable. Quien puede cambiar ambos valores puede quitarle valor probatorio. Un código de autenticación con clave agrega una comprobación vinculada a esa clave y su custodia. En el turno, conservá la recepción original y separá las vistas derivadas. Evaluá impacto, limitá la intervención al ejercicio y verificá recuperación y riesgo residual antes del relevo.',
        glossary:
          'Integridad protege contra cambios indebidos. HMAC autentica datos con una clave compartida. Contención limita el impacto. Evidencia independiente procede de otra cadena de observación.',
        sources: [book.sha, book.ir, book.isms, book.controls],
        image: 'expediente.png',
        practice:
          'En el expediente registrá evidencia y dos hipótesis. Pedí contraste a otro puesto con una fuente distinta. Documentá el alcance autorizado, la alternativa de menor impacto y cómo volver atrás. Tras la decisión buscá una muestra posterior y otra señal independiente. Asigná responsable al riesgo pendiente y prepará la entrega.',
        question:
          'Dos paneles coinciden pero ambos leen el mismo archivo. ¿Cómo reforzás el diagnóstico?',
        options: [
          'Sumando una tercera gráfica de ese archivo',
          'Contrastando el registro autorizado del receptor y su hora con el dato archivado',
          'Quitando del informe los datos que discrepan',
        ],
        answer: 1,
        feedback:
          'El contraste de fuentes separadas permite distinguir un problema de presentación de una anomalía de recepción. Si no se puede resolver, dejá explícita la incertidumbre.',
        errors:
          'Tratar una huella sin referencia protegida como prueba de autoría, alterar el original o cerrar la contingencia sin verificar el retorno.',
      },
    ],
    en: [],
  };
})();
