"""Aula privada de Operations y Cyber Range. Reanudación acotada a su misma instalación."""

import hashlib
import json
import os
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
CONTROL = LOCAL / "preparacion-aula"
STATE = CONTROL / "estado.dpapi"
PURPOSE = b"socl.aula.v1"
CENTRO = "integraciones.laboratorio"
CONTINUIDAD = "integraciones.continuidad"
COPY = "cierre-01"
DISK = LOCAL / "etapa4/linux/ext4.vhdx"
SCENARIO = LOCAL / "escenarios/etapa4"
PRIVATE = (
    "etapa5",
    "etapa4",
    "identidad",
    "escenarios/etapa4",
    "observacion/etapa4",
    "conectores/etapa4",
)
STAGES = (
    "Java de ingeniería",
    "Yamcs y diccionario de telemetría",
    "Linux del aula y canal autenticado",
    "Zabbix, agente y métricas",
    "Wazuh, certificados, índices y reglas",
    "Keycloak y Java de identidad",
    "Registro de clientes OIDC y SAML",
    "Escenario y acceso local de emergencia",
    "Respaldo de aula",
    "Cierre de los servicios de instalación",
)


class Pausa(RuntimeError):
    """Mensaje para el asistente, sin registros de las herramientas ni datos de acceso."""


def require(condition, message):
    if not condition:
        raise Pausa(message)


def safe(path):
    require(
        path.is_relative_to(LOCAL)
        and path.resolve() == path
        and not path.is_symlink()
        and not path.is_junction()
        and (not path.is_file() or path.stat().st_nlink == 1),
        "Hay una ruta enlazada en el aula. Conservá los archivos y revisá la ubicación.",
    )
    return path


def stamp(path):
    info = safe(path).stat()
    return [info.st_dev, info.st_ino]


def registered():
    from integraciones.laboratorio import linux

    return linux.registered()


def check_disk(required, previous=None):
    # Nunca iniciar, detener ni consultar internamente una distribución ajena.
    found = registered()
    if not found and not required and previous is None and not os.path.lexists(DISK.parent):
        return None
    require(
        found == [(DISK.parent, 2)] and safe(DISK).is_file(),
        "SOCL-Lab no corresponde al disco WSL 2 de esta instalación o su importación está incompleta. "
        "Se conservaron los datos. Revisá el conflicto antes de retomar.",
    )
    identity = stamp(DISK)
    require(not previous or identity == previous, "Cambió el volumen Linux del aula.")
    return identity


def initial_checks():
    from scripts.plataforma_aula import conflictos
    from scripts.requisitos import platform

    require(
        not any(
            os.path.lexists(LOCAL / name)
            for name in (
                *PRIVATE,
                "custodia",
                "campus/acceso",
                "etapa7/yamcs-campus",
                "etapa6/tierra",
                "etapa8/directorio",
            )
        )
        and not registered(),
        "Ya existe un centro o una distribución SOCL-Lab. Usá el asistente de la instalación "
        "que la creó. No se importarán configuraciones anteriores.",
    )
    hardware = platform()
    require(
        (hardware["ram_libre_gib"] or 0) >= 8 and hardware["disco_libre_gib"] >= 12,
        "El aula requiere 8 GiB de memoria disponible y 12 GiB libres para su respaldo. "
        "Se recomiendan 40 GiB libres antes de descargar.",
    )
    conflicts = conflictos()
    require(
        not conflicts,
        "Cerrá sólo tus sesiones para liberar estos puertos de aula. " + ", ".join(conflicts),
    )


def check_scope():
    # La utilidad de continuidad incluye por diseño todas las misiones de la instalación.
    for name in ("mission", "etapa3", "escenarios", "observacion", "conectores"):
        folder = safe(LOCAL / name)
        if folder.exists():
            require(
                folder.is_dir()
                and all(
                    p.name == "etapa4" and name in ("escenarios", "observacion", "conectores")
                    for p in folder.iterdir()
                ),
                "Se detectaron archivos de otra práctica. Para crear el aula usá una extracción "
                "nueva, sin escenarios, datos ni descargas previas del centro.",
            )


def record(phase, disk):
    from integraciones.continuidad.custodia import protect

    data = {
        "root": str(ROOT),
        "phase": phase,
        "disk": disk,
        "dirs": {name: stamp(LOCAL / name) for name in PRIVATE},
    }
    payload = protect(json.dumps(data).encode(), PURPOSE)
    with NamedTemporaryFile(dir=CONTROL, delete=False) as work:
        work.write(payload)
        work.flush()
        os.fsync(work.fileno())
    Path(work.name).replace(safe(STATE))


def progress():
    from integraciones.continuidad.custodia import private, recover

    if not os.path.lexists(STATE):
        check_scope()
        initial_checks()
        for name in PRIVATE:
            target = safe(LOCAL / name)
            target.mkdir(parents=True)
            private(target)
        record(0, None)
        return 0, None
    try:
        require(safe(STATE).stat().st_size <= 8192, "Estado del asistente inválido.")
        data = json.loads(recover(STATE.read_bytes(), PURPOSE))
        phase = data["phase"]
        require(
            data["root"] == str(ROOT)
            and type(phase) is int
            and 0 <= phase <= len(STAGES)
            and data["dirs"] == {name: stamp(LOCAL / name) for name in PRIVATE},
            "La carpeta del aula cambió. Conservá la instalación y retomá en su ubicación original.",
        )
        if phase < len(STAGES):
            check_scope()
        disk = check_disk(phase >= 3, data["disk"])
        return phase, disk
    except (KeyError, TypeError, ValueError, OSError):
        raise Pausa(
            "No se pudo autenticar el estado de instalación. Retomá con el mismo usuario "
            "de Windows y la carpeta original."
        ) from None


def command(module, *args):
    proc = subprocess.run(
        [sys.executable, "-B", "-m", module, *args],
        cwd=ROOT,
        check=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE if args[0] == "estado" else subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if args[0] == "estado":
        return json.loads(proc.stdout)[args[1]]


def start(name):
    command(CENTRO, "iniciar", name)
    deadline = time.monotonic() + 90
    while True:
        state = command(CENTRO, "estado", name)
        if name == "identidad":
            if state["gestionado"] is True and state["disponible"] is True:
                return
        elif state["available"] is True and (name == "zabbix" or state["connected"] is True):
            services = state["services"]
            if (
                isinstance(services, dict)
                and services
                and all(v is True for v in services.values())
            ):
                return
        require(
            time.monotonic() < deadline,
            f"El servicio {name} no confirmó disponibilidad. "
            "Revisá memoria y espacio y volvé a intentar.",
        )
        time.sleep(2)


def rescue(emergencia):
    from socl.__main__ import PASSWORD, Archive, Mission, exclusive, identities, location

    directory = location("escenarios", "etapa4")
    with exclusive(directory), closing(Archive(directory)) as archive:
        # No reabrir una misión en servicio ni cambiar una cuenta si el asistente se interrumpió.
        if archive.account("operador"):
            require(
                archive.account("operador")[0] == "operador", "Cuenta de emergencia inesperada."
            )
            return
        require(
            not archive.db.execute("SELECT 1 FROM accounts LIMIT 1").fetchone(),
            "Cuentas anteriores detectadas. Se mantienen intactas.",
        )
        provider = identities()
        require(
            not provider or not provider.reserved("operador"), "El nombre operador está reservado."
        )
        key = emergencia()
        require(
            isinstance(key, str) and 12 <= len(key) <= 256,
            "Alta de emergencia en pausa. Retomá para definir la contraseña local.",
        )
        with closing(Mission(archive)) as mission:
            mission.store.set_account("operador", "operador", PASSWORD.hash(key))
            mission.store.verify()


def verify_backup(path):
    from integraciones.continuidad import paquete

    index = paquete.open_backup(path)
    meta = index["metadata"]
    identity = hashlib.sha256(safe(SCENARIO / "integrity.key").read_bytes()).hexdigest()
    require(
        meta["kind"] == "fria"
        and set(meta["missions"]) == {"escenarios/etapa4"}
        and meta["missions"]["escenarios/etapa4"]["tm"] > 0
        and index["files"]["escenarios/etapa4/integrity.key"]["sha256"] == identity,
        "El respaldo no es una copia fría de esta aula. No se utilizará ni sobrescribirá.",
    )


def capture():
    from integraciones.continuidad import paquete

    final = paquete.named("copias", COPY)
    if final.exists():
        verify_backup(final)
        return
    # Si una copia preventiva quedó tras un corte fallido, conservarla. La publicación
    # de la nueva copia fría sólo se hace una vez comprobada su integridad y su origen.
    name = COPY
    for i in range(1, 100):
        target = paquete.named("copias", name)
        if target.exists() or not paquete.named("previos", name).exists():
            break
        name = f"{COPY}-intento-{i}"
    else:
        raise Pausa("Hay demasiados intentos anteriores. Revisá el estado de las copias.")
    if not target.exists():
        command(CONTINUIDAD, "respaldar", name)
    verify_backup(target)
    if target != final:
        target.rename(final)


def diagnose():
    from integraciones.laboratorio import aceptacion

    # Mission crea la serie inicial en contacto. El archivo de Yamcs tarda en recibirla.
    deadline = time.monotonic() + 150
    while True:
        sample = aceptacion.wait_ready()
        if sample["tm_total"] > 0 and sample["yamcs"]["last_seq"] == sample["tm_total"]:
            break
        require(
            time.monotonic() < deadline,
            "Yamcs no recibió la serie inicial. Revisá los diagnósticos antes de retomar.",
        )
        time.sleep(3)
    command(CENTRO, "diagnostico")


def execute(notificar, emergencia):
    from integraciones.continuidad import paquete

    phase, disk = progress()
    resumed_at_closure = phase == 9
    if phase == len(STAGES):
        notificar("Verificando la copia existente y la identidad persistente")
        verify_backup(paquete.named("copias", COPY))
        start("identidad")
        return

    def step(index, action, hint):
        nonlocal phase, disk
        label = STAGES[index]
        if phase > index:
            return
        require(phase == index, "Orden de instalación inesperado.")
        notificar(f"{index + 1}/{len(STAGES)} · {label}")
        try:
            if index >= 2:
                check_disk(index >= 3, disk)
            action()
            if index == 2:
                disk = check_disk(True)
            record(index + 1, disk)
            phase += 1
        except Pausa:
            raise
        except (Exception, SystemExit):
            raise Pausa(
                f"No se confirmó el paso «{label}». {hint} Conservá la carpeta para reanudar."
            ) from None

    download = (
        "Revisá la conexión a los sitios oficiales, la verificación de paquetes y el espacio."
    )
    services = "Revisá memoria, puertos y espacio libre del aula."
    step(0, lambda: command(CONTINUIDAD, "java"), download)
    step(1, lambda: command(CENTRO, "instalar", "yamcs"), download)
    step(
        2,
        lambda: command(CENTRO, "instalar", "puente"),
        "Revisá WSL 2, la virtualización y la descarga de Ubuntu.",
    )
    step(3, lambda: command(CENTRO, "instalar", "zabbix"), download)

    def wazuh():
        from integraciones.tierra.entorno import agent

        notificar("Preparando y verificando el agente de las prácticas de Cyber Range")
        try:
            agent()
        except (OSError, subprocess.SubprocessError, ValueError):
            raise Pausa(
                "No se pudo descargar o verificar el agente de Wazuh. Comprobá el acceso HTTPS "
                "a packages.wazuh.com, la fecha de Windows y los permisos de la carpeta. "
                "Reintentá con el mismo usuario. No desactives la verificación de certificados."
            ) from None
        notificar("Instalando Wazuh y esperando a que el indexador acepte las plantillas")
        command(CENTRO, "instalar", "wazuh")

    step(4, wazuh, download)
    step(5, lambda: command(CENTRO, "instalar", "identidad"), download)

    def configure():
        # El primer estado de Zabbix no puede exigir métricas de una misión aún no iniciada.
        for name in ("zabbix", "wazuh"):
            start(name)
        command(CENTRO, "configurar", "identidad")

    step(6, configure, services)

    def account():
        try:
            rescue(emergencia)
        except Pausa:
            # No dejar las consolas activas por una cancelación en la creación de la cuenta.
            command(CENTRO, "detener")
            raise

    step(7, account, "Revisá la carpeta del escenario. Puede haber servicios activos.")

    def backup():
        check_scope()
        notificar("Comprobando la telemetría, los acuses de Linux y los permisos de Yamcs")
        command(CENTRO, "iniciar")
        diagnose()
        notificar("Pausando el centro del aula, creando y verificando su copia cifrada")
        capture()
        command(CENTRO, "iniciar")
        diagnose()

    step(
        8,
        backup,
        "El centro podría seguir activo. Revisá el espacio para la copia y la salud de los servicios.",
    )

    def finish():
        if resumed_at_closure:
            verify_backup(paquete.named("copias", COPY))
        command(CENTRO, "detener")
        start("identidad")

    step(9, finish, "El cierre podría estar incompleto. Revisá el estado del centro.")


def preparar(notificar, emergencia):
    """Preparar o retomar únicamente el aula de esta carpeta, bajo el mismo usuario de Windows."""
    try:
        from integraciones.continuidad.custodia import private
        from scripts import requisitos
        from socl.__main__ import exclusive

        require(
            Path(sys.executable) == requisitos.PYTHON
            and Path.cwd() == ROOT
            and os.environ.get("SOCL_LOCAL") == str(LOCAL)
            and requisitos.inspect()["esencial"],
            "Prepará Essential y volvé a abrir el asistente desde la carpeta de esta instalación.",
        )
        private(safe(CONTROL))
        safe(CONTROL / "instance.lock")
        with exclusive(CONTROL):
            execute(notificar, emergencia)
    except Pausa:
        raise
    except SystemExit:
        raise Pausa("Otra sesión puede estar preparando el aula. Esperá a que finalice.") from None
    except Exception:
        raise Pausa(
            "No se pudo verificar el entorno del aula. Revisá las rutas, los permisos, "
            "el espacio y el estado de WSL 2. Conservá la carpeta para reanudar."
        ) from None
