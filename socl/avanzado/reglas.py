"""Catálogo de funciones, procedimientos y evidencias de relevo."""

ROLES = {
    "director": "Dirección de misión",
    "controller": "Control de nave",
    "engineer": "Ingeniería de nave",
    "ground": "Ingeniería terrestre",
    "station": "Estaciones",
    "planner": "Planificación",
    "analyst": "Análisis de seguridad",
    "security": "Administración de seguridad",
    "instructor": "Instructor",
    "observer": "Observación",
}
OPS = {"controller", "engineer", "director", "station", "planner"}
WRITE = set(ROLES) - {"observer", "instructor"}
AUTH = {
    "step": {"controller", "director", "instructor"},
    "speed": {"controller", "director", "instructor"},
    "plan": {"planner", "controller"},
    "order": {"controller"},
    "approve": {"director"},
    "release": {"controller"},
    "cancel": {"director", "controller", "planner"},
    "station": {"station", "ground"},
    "incident": WRITE,
    "follow": WRITE,
    "note": WRITE,
    "procedure": WRITE,
    "handover": WRITE,
    "exercise": {"instructor"},
    "inject": {"instructor"},
    "finish": {"instructor"},
    "grade": {"instructor"},
    "import": {"ground", "analyst", "security"},
}


def proc(name, goal, when, channels, limit, steps, commands, expected, stop, owner):
    return dict(
        name=name,
        version="1.0",
        goal=goal,
        when=when,
        channels=channels.split(),
        limit=limit,
        steps=steps.split("|"),
        commands=commands.split(),
        expected=expected,
        stop=stop,
        escalation=owner,
        closure="Contrastar el resultado con evidencia posterior y registrar la restricción residual o su levantamiento.",
    )


PROCEDURES = {
    "FL-01": proc(
        "Adquisición y entrega",
        "Obtener y verificar una escena sintética.",
        "Ventana de luz y capacidad disponibles.",
        "EPS_SOC OBC_FREE ADCS_TRACK PAY_STATE PAY_CAPTURED PAY_DELIVERED",
        "Reserva de 25 %, 48 MiB libres y 30 s de luz.",
        "Elegir una escena y un contacto, validar la proyección|Reservar las dos actividades y solicitar su liberación|Confirmar almacenamiento y después comparar el producto recibido con su huella",
        "PAY_ACQUIRE PAY_DOWNLINK PAY_STOP",
        "Contador de entrega incrementado y producto íntegro.",
        "Abortar por pérdida de apuntamiento, energía o reserva de contacto.",
        "Planificación",
    ),
    "FL-02": proc(
        "Discrepancia térmica",
        "Determinar si hay calentamiento o una indicación inconsistente.",
        "Cambio sostenido o divergencia de canales.",
        "TCS_BAT_A TCS_BAT_B TCS_DELTA TCS_BAT_CMD TCS_BAT_ON EPS_W_BAT TCS_BAT_ISO",
        "Conservar protección si las mediciones son incompatibles.",
        "Contrastar sondas, corriente y orden de calefacción en el mismo intervalo|Registrar una hipótesis y una medida discriminante|Elegir la intervención compatible con las mediciones|Confirmar tendencia con nuevas tramas y registrar cualquier aislamiento",
        "TCS_SELECT TCS_ISOLATE TCS_HEATER FDIR_ACK",
        "Fuentes concordantes o degradación documentada, temperatura dentro de margen y descendente.",
        "Si continúa el ascenso o se pierde referencia válida, mantener protección.",
        "Ingeniería térmica",
    ),
    "FL-03": proc(
        "Balance eléctrico",
        "Mantener reserva hasta la próxima iluminación.",
        "Reducción de autonomía o protección eléctrica.",
        "EPS_PANEL_A EPS_PANEL_B EPS_SOLAR EPS_LOAD EPS_SOC EPS_W_AUX EPS_NET",
        "No restablecer canales protegidos sin conocer su condición.",
        "Contrastar generación y carga por canal|Proyectar reserva al final del eclipse|Repriorizar tareas y seleccionar una carga prescindible|Verificar consumo antes y después y documentar capacidad remanente",
        "EPS_CHANNEL PAY_STOP SYS_MODE",
        "Menor consumo confirmado y nueva autonomía calculada.",
        "Interrumpir actividad no esencial si cae la reserva.",
        "Ingeniería eléctrica",
    ),
    "FL-04": proc(
        "Restitución controlada",
        "Recuperar la capacidad autorizada después de protección.",
        "Condición estable con telemetría fresca.",
        "OBC_MODE FDIR_ACTIVE FDIR_UNACK EPS_SOC TCS_PACK",
        "Requiere aprobación independiente para cambiar el modo de nave.",
        "Determinar qué limitación permanece|Documentar condición y tratar las protecciones aplicables|Obtener aprobación y liberar el cambio|Verificar modo y restricciones en una nueva muestra",
        "FDIR_ACK SYS_MODE SYS_QUERY",
        "Modo esperado y riesgo residual anotado.",
        "No continuar si reaparece la alarma.",
        "Dirección",
    ),
    "FL-05": proc(
        "Pérdida de servicio terrestre",
        "Distinguir LOS previsto de falla del servicio.",
        "Falta recepción durante visibilidad.",
        "COMMS_UP COMMS_DOWN COMMS_MISSED COMMS_BUFFER",
        "No intervenir en infraestructura fuera del aula.",
        "Contrastar ventana, estación y selección|Comparar salud del transporte y de la nave|Seleccionar otra ventana viable y replanificar|Comprobar nueva secuencia y acuse",
        "COMMS_SELECT SYS_QUERY",
        "Nueva trama o contingencia escalada y recursos reasignados.",
        "No atribuir una falla de nave sin discriminar el segmento terrestre.",
        "Estaciones",
    ),
    "FL-06": proc(
        "Recursos de plataforma",
        "Restablecer un proceso o liberar espacio.",
        "Alarma de almacenamiento, proceso o actitud.",
        "OBC_FREE OBC_CPU OBC_PAY_PROC ADCS_ERROR ADCS_TRACK",
        "Conservar los productos sin verificación de entrega.",
        "Comprobar proceso, espacio y actitud|Identificar operaciones afectadas|Escoger una intervención acotada y autorizada|Comprobar recuperación o mantener la limitación",
        "OBC_RESTART OBC_REBOOT PAY_DELETE ADCS_MODE ADCS_WHEEL",
        "Proceso, espacio o actitud recuperados con evidencia.",
        "Detenerse ante reinicio recurrente o pérdida de control.",
        "Ingeniería de nave",
    ),
    "GS-01": proc(
        "Indisponibilidad de servicio",
        "Validar disponibilidad con una medición nueva.",
        "Problema de infraestructura en Zabbix.",
        "",
        "Ejercicio D sólo dentro del laboratorio descartable.",
        "Relacionar disparador y dependencia|Consultar proceso, servicio y registros en Tierra|Recuperar el servicio autorizado|Importar el resultado y validar una muestra posterior",
        "",
        "Recuperación en Zabbix y estado saludable.",
        "Si falta aislamiento, cancelar el ejercicio.",
        "Ingeniería terrestre",
    ),
    "SEC-01": proc(
        "Identidad y revocación",
        "Contener una sesión de aula.",
        "Evento de autenticación corroborado en Wazuh.",
        "",
        "Sólo identidad temporal del caso E.",
        "Identificar sujeto y emisor en el evento|Contrastar sesiones en la consola oficial|Revocar o suspender con autorización|Comprobar denegación y adjuntar evidencia",
        "",
        "Acceso revocado y alcance comprobado.",
        "Si existe una sesión SAML residual, escalar por aplicación.",
        "Administración de seguridad",
    ),
    "SEC-02": proc(
        "Integridad del puesto",
        "Verificar el evento y recuperar el puesto.",
        "Cambio de archivo en el endpoint de formación.",
        "",
        "Ejercicio F con artefactos inocuos exclusivamente.",
        "Correlacionar agente y registro|Aislar sólo el endpoint de aula|Preservar evidencia y retirar el artefacto de prueba|Confirmar integridad y nueva recepción",
        "",
        "Artefacto bajo custodia y sensor activo.",
        "No intervenir fuera del namespace de ensayo.",
        "Análisis de seguridad",
    ),
}


def report(state, actor, events):
    row = state["last"]
    values = row["values"]
    pending = [c for c in state["commands"] if c["status"] not in ("VERIFICADO", "CANCELADO")]
    limits = [k for k, v in state["alarms"].items() if v["active"] or not v["ack"]]
    limits.extend(
        name + " indisponible"
        for name, x in state["stations"].items()
        if x["failed"] or x["maintenance"]
    )
    limits.extend(k for k in ("TCS_BAT_ISO", "TCS_CAM_ISO", "EPS_AUX_TRIP") if values.get(k))
    return dict(
        run=state["run"],
        by=actor,
        t=state["t"],
        sample=row["seq"],
        generated=row["utc"],
        age=state["t"] - row["t"],
        mode=values["OBC_MODE"],
        soc=values["EPS_SOC"],
        free=values["OBC_FREE"],
        station=state["selection"],
        restrictions=limits,
        pending=[{k: c[k] for k in ("id", "code", "station", "status", "at")} for c in pending],
        cases=[i for i in state["incidents"] if i["status"] != "CERRADO"],
        products=state["products"],
        procedures=state["procedures"],
        journal=events[-20:],
    )
