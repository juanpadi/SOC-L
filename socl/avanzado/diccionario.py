"""Contrato de ingeniería de ÑANDÚ-1. Magnitudes sintéticas en unidades de ingeniería."""

PARAMETROS = {}
COMANDOS = {}
FALLAS = {
    "HEATER_STUCK": "Contacto pegado del calefactor de batería",
    "SENSOR_BIAS": "Deriva permanente de la sonda A de batería",
    "PANEL_DEGRADED": "Ala B al 15 % de su rendimiento",
    "BATTERY_LOW": "Batería parcialmente descargada",
    "AUX_SHORT": "Sobrecorriente persistente del canal auxiliar",
    "WHEEL_JAM": "Bloqueo mecánico de la rueda X",
    "PROCESS_HANG": "Proceso de imágenes suspendido",
    "CPU_HANG": "Bloqueo transitorio de la computadora",
    "TX_LOSS": "Etapa de transmisión A sin salida",
    "RX_LOSS": "Etapa de recepción A sin respuesta",
    "STORE_FULL": "Productos pendientes saturan el almacenamiento",
}

ALARMAS = {
    "TCS_HOT": ("critical", "Temperatura de batería fuera de margen"),
    "PAY_HOT": ("critical", "Temperatura de cámara fuera de margen"),
    "TCS_DISAGREE": ("warn", "Diferencia entre sondas de batería"),
    "EPS_LOW": ("critical", "Reserva eléctrica por debajo del umbral"),
    "EPS_ARRAY": ("warn", "Asimetría de potencia entre alas iluminadas"),
    "EPS_TRIP": ("warn", "Protección de distribución activa"),
    "ADCS_TRACK": ("critical", "Error de seguimiento sostenido"),
    "OBC_PROCESS": ("warn", "Ausencia de respuesta del proceso de imágenes"),
    "OBC_WATCHDOG": ("critical", "Sin latido de la computadora de vuelo"),
    "COMMS_PATH": ("warn", "Prueba de continuidad del enlace no conforme"),
    "OBC_SPACE": ("warn", "Espacio insuficiente para otra escena"),
}
A_B = ["A", "B"]
POINTING = ["NADIR", "SUN", "HOLD"]
DRIVES = ["AUTO", "OFF", "ON"]
HEATERS = ["BAT", "CAM"]


def _param(
    code, label, unit="", kind="float", *, choices=None, limits=None, deps="", validity=None
):
    subsystem = "PAYLOAD" if code.startswith("PAY_") else code.split("_")[0]
    p = dict(
        label=label,
        unit=unit,
        subsystem=subsystem,
        kind=kind,
        period=5,
        origin="derived" if deps else "onboard",
        dependencies=deps.split(),
        calibration="Identidad en unidades de ingeniería"
        if not choices
        else "Índice desde cero según choices",
        validity=validity or "Muestra de a bordo válida en el instante de generación",
        max_age=15,
        quality="GOOD | SUSPECT | INVALID",
    )
    if choices:
        p.update(kind="enum", choices=list(choices))
    if limits:
        for key, val in zip(("min", "max"), limits, strict=True):
            if val is not None:
                p[key] = val
    PARAMETROS[code] = p


def _channels():
    p = _param
    p("EPS_WH", "Energía almacenada", "Wh")
    p("EPS_SOH", "Salud de batería", "%", limits=(75, 100))
    p("EPS_CAPACITY", "Capacidad efectiva", "Wh", deps="EPS_SOH")
    p("EPS_SOC", "Carga de batería", "%", limits=(25, 100), deps="EPS_WH EPS_CAPACITY")
    p("EPS_VOLTAGE", "Tensión de batería", "V", limits=(12, 16.9))
    p("EPS_CURRENT", "Corriente de batería · descarga positiva", "A", deps="EPS_VOLTAGE EPS_BAT_W")
    p("EPS_BUS_V", "Bus regulado", "V", limits=(11.5, 12.5))
    p("EPS_BUS_A", "Corriente distribuida", "A", deps="EPS_BUS_V EPS_LOAD")
    p("EPS_SUNLIT", "Iluminación estimada", kind="bool")
    for branch in A_B:
        p("EPS_PANEL_" + branch, "Potencia del ala " + branch, "W")
        p("EPS_ARRAY_I_" + branch, "Corriente del ala " + branch, "A", deps="EPS_PANEL_" + branch)
    p("EPS_SOLAR", "Generación solar total", "W", deps="EPS_PANEL_A EPS_PANEL_B")
    for channel, label in (
        ("ADCS", "actitud"),
        ("OBC", "computadora"),
        ("COMMS", "comunicaciones"),
        ("BAT", "calefactor de batería"),
        ("CAM", "calefactor de cámara"),
        ("PAY", "carga útil"),
        ("AUX", "auxiliares"),
        ("PDU", "distribución"),
    ):
        p("EPS_W_" + channel, "Consumo de " + label, "W")
    p(
        "EPS_LOAD",
        "Demanda total",
        "W",
        deps=" ".join(c for c in PARAMETROS if c.startswith("EPS_W_")),
    )
    p("EPS_NET", "Balance eléctrico", "W", deps="EPS_SOLAR EPS_LOAD")
    p(
        "EPS_BAT_W",
        "Potencia de batería · descarga positiva",
        "W",
        deps="EPS_NET EPS_WH EPS_CAPACITY",
    )
    p("EPS_SHUNT", "Excedente no almacenado", "W", deps="EPS_NET EPS_BAT_W")
    p("EPS_AUX_ON", "Canal auxiliar alimentado", kind="bool")
    p("EPS_PAY_ON", "Canal de cámara alimentado", kind="bool")
    p("EPS_AUX_TRIP", "Protección de sobrecorriente enclavada", kind="bool")
    for side in A_B:
        p(
            "TCS_BAT_" + side,
            "Batería · sonda " + side,
            "degC",
            limits=(0, 42),
            validity="Sospechosa con diferencia superior a 5 °C entre sondas",
        )
    p("TCS_SENSOR", "Sonda de regulación", choices=A_B)
    p("TCS_DELTA", "Discrepancia de sondas", "degC", limits=(0, 5), deps="TCS_BAT_A TCS_BAT_B")
    p("TCS_PACK", "Carcasa de batería", "degC", limits=(-5, 45))
    p("TCS_CAM", "Plano focal de cámara", "degC", limits=(-10, 45))
    p("TCS_OBC", "Procesador", "degC", limits=(-10, 65))
    p("TCS_PDU", "Distribuidor eléctrico", "degC", limits=(-15, 60))
    p("TCS_TX", "Etapa de comunicaciones", "degC", limits=(-15, 65))
    p("TCS_EXT", "Panel radiador", "degC")
    for channel, label in (("BAT", "batería"), ("CAM", "cámara")):
        prefix = "TCS_" + channel
        p(prefix + "_MODE", "Regulación de " + label, choices=DRIVES)
        p(prefix + "_CMD", "Solicitud de calor · " + label, kind="bool")
        p(prefix + "_ON", "Calefactor activo · " + label, kind="bool")
        p(prefix + "_ISO", "Alimentación aislada · " + label, kind="bool")
    p("ADCS_MODE", "Referencia de actitud", choices=POINTING)
    p("ADCS_TRACK", "Seguimiento dentro de tolerancia", kind="bool", deps="ADCS_ERROR")
    p(
        "ADCS_ERROR",
        "Error de apuntamiento",
        "deg",
        limits=(0, 4),
        deps="ADCS_ROLL ADCS_PITCH ADCS_YAW ADCS_MODE",
    )
    p("ADCS_SUN_VALID", "Sensor solar válido", kind="bool")
    p("ADCS_SUN_ANGLE", "Incidencia solar", "deg", validity="Inválido en eclipse")
    p("ADCS_STAR_VALID", "Solución estelar válida", kind="bool")
    p("ADCS_GYRO_OK", "Giróscopos disponibles", kind="bool")
    for axis, label in (("ROLL", "Alabeo"), ("PITCH", "Cabeceo"), ("YAW", "Guiñada")):
        p("ADCS_" + axis, label + " respecto del marco orbital", "deg")
    for axis in "XYZ":
        p("ADCS_GYRO_" + axis, "Velocidad angular " + axis, "deg/s")
    for axis in "XYZR":
        p("ADCS_RPM_" + axis, "Velocidad de rueda " + axis, "rpm")
        p("ADCS_I_" + axis, "Corriente de rueda " + axis, "A")
    p("ADCS_WHEEL", "Rueda asignada al eje X", choices=["X", "R"])
    p("ADCS_LOCK_S", "Tiempo de seguimiento estable", "s", "int")
    p("OBC_MODE", "Modo de la nave", choices=["NOMINAL", "SAFE", "OFF"])
    p("OBC_STATE", "Estado de cómputo", choices=["RUN", "BOOT", "STALLED", "OFF"])
    p("OBC_BOOT", "Perfil de arranque", choices=["NORMAL", "RECOVERY"])
    p("OBC_UPTIME", "Tiempo desde arranque", "s", "int")
    p("OBC_RESETS", "Reinicios", "", "int")
    p("OBC_WATCHDOG", "Edad del último latido", "s", "int", limits=(0, 5))
    p("OBC_WD_COUNT", "Intervenciones del watchdog", kind="int")
    p("OBC_CPU", "Uso de procesador", "%", limits=(0, 90))
    p("OBC_RAM", "RAM ocupada", "MiB", limits=(0, 230))
    p("OBC_RAM_FREE", "Memoria libre", "MiB", deps="OBC_RAM")
    p("OBC_FS", "Servicio de almacenamiento operativo", kind="bool")
    p("OBC_PAY_PROC", "Proceso de imágenes operativo", kind="bool")
    p("OBC_TM_PROC", "Proceso de telemetría operativo", kind="bool")
    p("OBC_CAPACITY", "Capacidad del archivo", "MiB", "int")
    p("OBC_USED", "Ocupación del archivo", "MiB", "int")
    p("OBC_FREE", "Espacio libre", "MiB", "int", limits=(48, None), deps="OBC_USED OBC_CAPACITY")
    p("OBC_LOG_COUNT", "Eventos registrados a bordo", kind="int")
    p("OBC_TC_COUNT", "Órdenes ejecutadas", kind="int")
    p("OBC_TC_TAG", "Referencia de la última orden", kind="int")
    p("OBC_QUERIES", "Consultas de estado ejecutadas", kind="int")
    p("COMMS_TX", "Transmisor seleccionado", choices=A_B)
    p("COMMS_RX", "Receptor seleccionado", choices=A_B)
    for branch in A_B:
        p("COMMS_TX_" + branch, "Prueba del transmisor " + branch, kind="bool")
        p("COMMS_RX_" + branch, "Prueba del receptor " + branch, kind="bool")
    p("COMMS_UP", "Canal ascendente disponible", kind="bool")
    p("COMMS_DOWN", "Canal descendente disponible", kind="bool")
    p("COMMS_QUALITY", "Índice de enlace simulado", "%", validity="Inválido sin ventana terrestre")
    p("COMMS_RATE", "Transferencia efectiva", "MiB/s")
    p("COMMS_BUFFER", "Datos pendientes en el transmisor", "MiB")
    p("COMMS_TM_SEQ", "Secuencia de producción TM", kind="int")
    p("COMMS_SENT", "Tramas emitidas en ventana", kind="int")
    p("COMMS_MISSED", "Tramas sin salida en ventana", kind="int")
    p("COMMS_ERRORS", "Fallos de continuidad detectados", kind="int")
    p("COMMS_SWITCHES", "Conmutaciones de cadena", kind="int")
    p("COMMS_VOLUME", "Volumen descargado", "MiB", "int")
    p("PAY_STATE", "Estado de carga útil", choices=["IDLE", "IMAGING", "SENDING", "PAUSED", "OFF"])
    p(
        "PAY_READY",
        "Preparada para adquirir",
        kind="bool",
        deps="EPS_PAY_ON OBC_PAY_PROC TCS_CAM ADCS_TRACK OBC_FREE EPS_SUNLIT",
    )
    p("PAY_CAPTURED", "Escenas almacenadas desde el inicio", kind="int")
    p("PAY_DELIVERED", "Escenas entregadas completas", kind="int")
    p("PAY_ABORTED", "Adquisiciones interrumpidas", kind="int")
    p("PAY_ONBOARD", "Productos a bordo", kind="int")
    p("PAY_PENDING", "Pendientes de entrega", kind="int")
    p("PAY_PRIORITY", "Prioridad de la tarea actual", kind="int")
    p("PAY_REMAIN_S", "Exposición restante", "s", "int")
    p("PAY_SENT", "Progreso del producto en curso", "MiB", "int")
    p("PAY_SCENE_LAT", "Latitud de última escena", "deg", validity="Inválida sin escena adquirida")
    p("PAY_SCENE_LON", "Longitud de última escena", "deg", validity="Inválida sin escena adquirida")
    p("PAY_VERIFIED", "Comparaciones de huella", kind="int")
    p("PAY_TAG", "Referencia del producto procesado", kind="int")
    p(
        "PAY_RESULT",
        "Resultado de actividad",
        choices=[
            "NONE",
            "IMAGING",
            "STORED",
            "SENDING",
            "PAUSED",
            "DELIVERED",
            "STOPPED",
            "DELETED",
            "ABORTED",
            "CORRUPT",
        ],
    )
    p("FDIR_EVENTS", "Acciones autónomas", kind="int")
    p("FDIR_ACTIVE", "Alarmas activas", kind="int")
    p("FDIR_UNACK", "Alarmas sin reconocer", kind="int")
    p("FDIR_MASK", "Mapa de alarmas vigentes", kind="int")
    p("FDIR_ACK_MASK", "Mapa de alarmas reconocidas", kind="int")
    for alarm, (_, label) in ALARMAS.items():
        p("FDIR_" + alarm, label, kind="bool")


def _catalog():
    alternatives = {
        "SYS_QUERY": "Revisar hora de recepción, secuencia y visibilidad antes de repetir.",
        "SYS_MODE": "Mantener la configuración de protección hasta disponer de nuevas muestras.",
        "EPS_CHANNEL": "Replanificar el consumo o aplazar una carga no esencial.",
        "TCS_ISOLATE": "Si la corriente persiste, limitar la operación y escalar a ingeniería.",
        "TCS_HEATER": "Contrastar corriente y temperatura antes de otra intervención.",
        "TCS_SELECT": "Comparar el gradiente de carcasa y las dos sondas.",
        "ADCS_MODE": "Revisar la estabilidad y reprogramar la adquisición.",
        "ADCS_WHEEL": "Mantener inhibida la adquisición hasta recuperar seguimiento.",
        "OBC_RESTART": "Revisar carga de la computadora y el estado del proceso.",
        "OBC_REBOOT": "Esperar el arranque de recuperación antes de repetir órdenes.",
        "COMMS_SELECT": "Revisar continuidad y la ventana de la estación seleccionada.",
        "PAY_ACQUIRE": "Reservar otro intervalo iluminado sin tareas simultáneas.",
        "PAY_DOWNLINK": "Conservar el producto y programar el saldo en un nuevo pase.",
        "PAY_STOP": "Comprobar el avance y la capacidad antes de programar otra tarea.",
        "PAY_DELETE": "Conservar el producto hasta contrastar su entrega.",
        "FDIR_ACK": "Consultar la bitácora para distinguir recurrencia y reconocimiento previo.",
    }

    def enum(label, choices):
        return dict(label=label, kind="enum", choices=list(choices), default=choices[0])

    def tc(code, label, needed, condition, *, critical=False, timeout=30, **args):
        subsystem = code.split("_")[0]
        subsystem = {"SYS": "OBC", "PAY": "PAYLOAD"}.get(subsystem, subsystem)
        COMANDOS[code] = dict(
            label=label,
            subsystem=subsystem,
            critical=critical,
            args=args,
            preconditions=needed,
            verification=condition,
            timeout=timeout,
            roles=["controller"],
            purpose=label,
            alternative=alternatives[code],
        )

    product = dict(label="Producto", kind="str", pattern="[A-Z][A-Z0-9_-]{0,11}", default="IMG01")
    tc(
        "SYS_QUERY",
        "Solicitar estado",
        "Computadora operativa",
        "OBC_QUERIES avanza y referencia coincidente",
    )
    tc(
        "SYS_MODE",
        "Cambiar modo de la nave",
        "Para nominal, alarmas críticas resueltas y reconocidas, carga ≥35 %, batería ≤37 °C y cámara ≤40 °C",
        "OBC_MODE coincide con el solicitado",
        critical=True,
        mode=enum("Modo", ["SAFE", "NOMINAL"]),
    )
    tc(
        "EPS_CHANNEL",
        "Conmutar alimentación",
        "Reapertura sólo en nominal, sin protección enclavada ni tarea en curso en el canal",
        "Estado eléctrico del canal solicitado",
        channel=enum("Canal", ["AUX", "PAY"]),
        enabled=dict(label="Habilitar", kind="bool", default=False),
    )
    tc(
        "TCS_ISOLATE",
        "Aislar circuito de calefacción",
        "Circuito conectado",
        "Canal aislado y sin consumo",
        heater=enum("Calefactor", HEATERS),
    )
    tc(
        "TCS_HEATER",
        "Configurar regulación",
        "Canal disponible. Encendido manual sólo bajo 30 °C en nominal",
        "Regulación y solicitud observadas",
        critical=True,
        heater=enum("Calefactor", HEATERS),
        mode=enum("Regulación", DRIVES),
    )
    tc(
        "TCS_SELECT",
        "Seleccionar sonda de regulación",
        "Sonda disponible",
        "TCS_SENSOR coincide",
        sensor=enum("Sonda", A_B),
    )
    tc(
        "ADCS_MODE",
        "Seleccionar referencia de actitud",
        "Sin adquisición ni protección de actitud vigente",
        "ADCS_MODE coincide y seguimiento estable",
        timeout=85,
        mode=enum("Referencia", POINTING),
    )
    tc(
        "ADCS_WHEEL",
        "Asignar rueda de control",
        "Sin adquisición y con componente disponible",
        "Rueda seleccionada y seguimiento estable",
        critical=True,
        timeout=90,
        wheel=enum("Rueda", ["R", "X"]),
    )
    tc(
        "OBC_RESTART",
        "Reiniciar proceso de imágenes",
        "Sin tarea en curso",
        "Proceso operativo",
        process=enum("Proceso", ["PAYLOAD"]),
    )
    tc(
        "OBC_REBOOT",
        "Reiniciar en recuperación",
        "Sin tarea en curso",
        "OBC_STATE en RUN y arranque de recuperación",
        critical=True,
        timeout=60,
    )
    tc(
        "COMMS_SELECT",
        "Seleccionar cadena de comunicaciones",
        "Sin transferencia. Prueba de continuidad válida",
        "Cadena activa y continuidad confirmada",
        critical=True,
        chain=enum("Cadena", ["TX", "RX"]),
        side=enum("Equipo", A_B),
    )
    tc(
        "PAY_ACQUIRE",
        "Adquirir escena",
        "Nominal, luz durante 30 s, NADIR estable, cámara disponible, 48 MiB libres y producto nuevo",
        "Adquisición iniciada o escena almacenada",
        timeout=45,
        id=product,
        priority=dict(kind="int", label="Prioridad", min=1, max=3, default=2),
    )
    tc(
        "PAY_DOWNLINK",
        "Descargar producto",
        "Contacto, producto pendiente, sin otra actividad",
        "Envío en curso o entrega completa",
        timeout=40,
        id=product,
    )
    tc(
        "PAY_STOP",
        "Interrumpir tarea",
        "Adquisición o descarga pendiente",
        "Sin actividad en curso",
    )
    tc(
        "PAY_DELETE",
        "Liberar producto entregado",
        "Entrega completa y huella verificada",
        "Se retiró el producto y se recuperó espacio",
        critical=True,
        id=product,
    )
    tc(
        "FDIR_ACK",
        "Reconocer alarma",
        "Alarma registrada y aún sin reconocer",
        "Reconocimiento registrado",
        alarm=enum("Alarma", list(ALARMAS)),
    )


_channels()
_catalog()
