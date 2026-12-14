"""Contratos de ejercicios. La ficha docente nunca se serializa para el alumno."""

import secrets
from dataclasses import dataclass

from socl.avanzado.archivo import check

from .continuidad import programs

PROFILES = ("Essential", "Operations", "Cyber Range")
MODES = ("Guiada", "Individual", "Con instructor", "Turno completo", "Evaluación")
RUBRIC = (
    "Detección",
    "Hipótesis",
    "Fuentes",
    "Evidencias",
    "Prioridad",
    "Responsabilidades",
    "Decisiones",
    "Continuidad",
    "Contención",
    "Verificación",
    "Comunicación",
    "Informe",
)


@dataclass(frozen=True)
class Program:
    name: str
    level: int
    objective: str
    assets: str
    evidence: str
    impact: str
    recovery: str
    events: tuple = ()
    tools: tuple = ("Meridiano", "Open MCT")
    participant: str = "Control de nave"
    allowed: str = "Analizar, planificar, pedir a Dirección y emitir sólo mandos de catálogo."
    requires: str = "Inicio nominal, batería en margen y primer pase sobre Córdoba."


PROGRAMS = {
    "NOM": Program(
        "Primera observación",
        0,
        "Entregar una imagen íntegra y registrar las restricciones para el relevo.",
        "PAY · OBC · EPS",
        "Energía, espacio libre, órdenes, huella de imagen y recepción posterior.",
        "Un pase que termina sin descarga requiere reservar otro contacto.",
        "Entrega íntegra comprobada con informe de relevo.",
    ),
    "GUARDIA": Program(
        "Guardia de misión",
        0,
        "Investigar una indicación durante el pase y decidir si requiere intervención.",
        "Enlace · estaciones",
        "Elevación y tramas a ambos lados de la pérdida de contacto.",
        "El fin de la ventana puede dejar datos antiguos sin incidente.",
        "Justificar la decisión y verificar otra recepción.",
    ),
    "PLAN": Program(
        "Segunda oportunidad",
        0,
        "Completar la entrega pese a cambios de disponibilidad de las estaciones.",
        "COR · USH · PAY",
        "Calendario, estación y estado del producto.",
        "La reserva puede vencer y mantener ocupado el almacenamiento.",
        "Entrega por otra estación y registro de la restricción.",
        (("GS_COR", 45),),
    ),
    "TERM": Program(
        "Protección térmica",
        0,
        "Conservar margen térmico y justificar cualquier restricción entregada al relevo.",
        "TCS · EPS · FDIR",
        "Sondas, demanda, corriente, modo y evolución.",
        "La protección autónoma puede reducir capacidad de misión.",
        "Temperatura descendente con protección y restricciones registradas.",
        (("HEATER_STUCK", 25),),
    ),
    "CYB-01": Program(
        "Fuentes de decisión",
        2,
        "Determinar qué mediciones permiten operar, preservar la nave y verificar la restitución del puesto.",
        "Representación térmica · TCS",
        "Integridad del puesto, histórico de recepción y observación cruzada.",
        "La evolución térmica puede activar protección autónoma.",
        "Integridad recuperada, comparación de datos y nueva muestra en margen.",
        (("HEATER_STUCK", 25),),
        ("Meridiano", "Yamcs", "Wazuh", "Open MCT"),
        "Control y Análisis",
        "Contrastar la recepción, preservar la nave, documentar y solicitar restauración autorizada.",
    ),
    "CYB-02": Program(
        "Continuidad de recepción",
        2,
        "Explicar la interrupción, evaluar el impacto y recuperar la capacidad de recepción.",
        "Estación · receptor",
        "Sonda, proceso, traza HTTP y generación en archivo.",
        "Puede perderse la ventana sin verificar mandos.",
        "Servicio restituido, problema cerrado y entrega nueva en contacto.",
        (),
        ("Zabbix", "Linux", "Yamcs"),
        "Ingeniería terrestre",
        "Inspeccionar y administrar sólo el receptor de la copia.",
    ),
    "CYB-03": Program(
        "Revisión de acceso",
        2,
        "Determinar el alcance de una actividad de cuenta y verificar la contención autorizada.",
        "Identidad de práctica · permisos",
        "Sesiones de aula, auditoría y solicitudes nativas.",
        "Una sesión vigente puede conservar acceso.",
        "Alta de factor investigada, restricción y cierre comprobados sin pérdida de control.",
        (),
        ("Wazuh", "Keycloak", "Yamcs"),
        "Administración de identidad y Análisis",
        "Restringir y revocar únicamente la identidad ficticia de aula.",
    ),
    **programs(Program),
    "CYB-05": Program(
        "Custodia de un activo",
        2,
        "Delimitar el alcance de un cambio de archivo, conservar evidencia y validar la recuperación.",
        "Estación · configuración de presentación",
        "Huella anterior y posterior, agente, evento y ruta.",
        "Una referencia alterada reduce la confianza en la operación del puesto.",
        "Restitución de la referencia, dos evidencias de integridad y una recepción nueva.",
        (),
        ("Wazuh", "Meridiano", "Yamcs"),
        "Seguridad e Ingeniería terrestre",
        "Inspección y reposición del único archivo del aula. Documentar antes de intervenir.",
    ),
    "CYB-06": Program(
        "Continuidad multisistema",
        2,
        "Coordinar la protección de la nave y la continuidad terrestre con evidencia parcial.",
        "TCS · estación · recepción",
        "Tendencia y antigüedad de TM, disponibilidad del enlace, bitácora y consumo de la nave.",
        "La evolución térmica continúa si el servicio de recepción se detiene.",
        "Servicio y muestras recuperados, margen térmico y protección constatados.",
        (("HEATER_STUCK", 25),),
        ("Meridiano", "Zabbix", "Linux", "Yamcs"),
        "Control, Ingeniería terrestre y Estaciones",
        "Administrar sólo el receptor de aula. Control evalúa la protección por catálogo.",
    ),
    "CYB-07": Program(
        "Vigencia de la supervisión",
        2,
        "Determinar si las fuentes de supervisión cubren todo el intervalo del turno.",
        "Observación · sonda",
        "Marcas de tiempo del sondeo, registro de entregas e histórico de la estación.",
        "Un dato sin renovación puede ocultar problemas de infraestructura.",
        "Reanudar recolección y verificar sondeo nuevo sin afirmar cobertura durante el hueco.",
        (),
        ("Zabbix", "Meridiano", "Yamcs"),
        "Análisis e Ingeniería terrestre",
        "Comprobar las fuentes y restablecer únicamente el consumidor de la copia.",
    ),
    "CYB-08": Program(
        "Revisión de cambios",
        2,
        "Reconciliar el servicio esperado con las intervenciones administrativas en el turno.",
        "Estaciones · COR",
        "Bitácora de cambios, elevación, selección de estación y última recepción.",
        "Un cambio legítimo puede interrumpir un pase utilizable.",
        "Reponer la configuración de estación, verificar una nueva trama y registrar la causa.",
        (),
        ("Meridiano", "Zabbix", "Yamcs"),
        "Estaciones y Control",
        "Revisar y ajustar las estaciones simuladas desde el puesto autorizado.",
    ),
}
PROGRAMS = dict(
    sorted(
        PROGRAMS.items(),
        key=lambda item: (
            item[0].startswith("CYB-"),
            item[0] if item[0].startswith("CYB-") else "",
        ),
    )
)


def choose(profile, scenario, mode, delay, variant):
    check(profile in PROFILES and mode in MODES, "Perfil o modalidad no reconocidos.")
    check(
        type(delay) is int and 0 <= delay <= 3600 and delay % 5 == 0,
        "Diferimiento en pasos de cinco segundos.",
    )
    check(type(variant) is int and variant in (0, 1, 2), "Variante no válida.")
    options = [key for key, value in PROGRAMS.items() if value.level <= PROFILES.index(profile)]
    if scenario == "Sorteo":
        scenario = secrets.choice(options)
    check(scenario in options, "El escenario exige otro perfil.")
    check(
        mode not in MODES[2:] or profile != "Essential",
        "La práctica dirigida requiere identidad federada y otra persona para supervisar.",
    )
    return dict(profile=profile, code=scenario, mode=mode, delay=delay, variant=variant)


# Capturas didácticas sin sesiones ni artefactos privados. Los nombres
# del catálogo anterior siguen siendo válidos para el contenido en inglés.
CAPTURAS = {
    "hub.png": "capturas/hub.png",
    "archivo-orbita.png": "capturas/meridiano.png",
    "mision.png": "capturas/meridiano.png",
    "nave.png": "capturas/nave.png",
    "mct.png": "capturas/correlacion.png",
    "archivo-zabbix.png": "capturas/zabbix-ultimos.png",
    "archivo-wazuh.png": "forense/wazuh.png",
    "archivo-acceso.png": "capturas/identidad-permisos.png",
    "expediente.png": "forense/acuse.png",
    "plan.png": "capturas/planning.png",
    "mando.png": "capturas/commands.png",
    "relevo.png": "capturas/shift.png",
}
