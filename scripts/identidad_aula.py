"""Alta local de aula. El segundo factor sólo se registra en el proveedor de identidad."""

import json
import os
import re
import subprocess
import zipfile

from integraciones import directorio, identidad
from integraciones.continuidad.custodia import private
from integraciones.identidad import admin, cuentas
from integraciones.laboratorio import linux, procesos
from socl.__main__ import exclusive
from socl.avanzado.acceso import subject
from socl.avanzado.archivo import secure
from socl.avanzado.reglas import ROLES
from socl.campus import sesion
from socl.campus.__main__ import client_setup
from socl.oidc import reservation

CUENTA = identidad.ISSUER + "/account/"
INDIVIDUAL = "controller+analyst"
PUESTOS = {INDIVIDUAL: "Control y Análisis · práctica individual", **ROLES}


class Pausa(RuntimeError):
    """Se puede mostrar este motivo al responsable sin divulgar datos de la cuenta."""


def _samba():
    from integraciones.directorio.__main__ import resources

    directorio.owner()
    linux.check_guest()
    mantener = procesos.running("soporte")
    if not mantener:
        procesos.start("soporte")
    try:
        directorio.prepare()
        resources()
    finally:
        if not mantener:
            procesos.stop("soporte")


def _datos(alias, puesto, clave):
    try:
        cuentas._personal(alias)
    except ValueError:
        raise Pausa("Usá un alias personal válido y no reservado.") from None
    if alias.startswith("aula-") or puesto not in PUESTOS:
        raise Pausa("Elegí un puesto de la lista y un alias sin el prefijo reservado aula-.")
    if not 14 <= len(clave) <= 256 or alias.casefold() == clave.casefold() or not clave.strip():
        raise Pausa("Elegí una contraseña exclusiva de entre 14 y 256 caracteres.")


def _alta(alias, puesto, clave):
    _datos(alias, puesto, clave)
    marker = reservation(alias)
    if marker.exists() or marker.with_suffix(".pendiente").exists() or admin.find(alias):
        raise Pausa("Ese alias ya está ocupado. Elegí otro. La cuenta anterior se conserva.")
    try:
        cuentas._check_local(alias, include_primary=True)
    except ValueError:
        raise Pausa("Ese alias ya tiene acceso local. Elegí otro.") from None
    # El titular eligió su propia clave. Todavía no tiene grupo ni permisos de misión.
    uid = admin.create(alias, [], clave)
    return dict(alias=alias, uid=uid, puesto=puesto)


def _usuario(item):
    uid = item["uid"]
    user = admin.find(item["alias"])
    if (
        not re.fullmatch(r"[A-Za-z0-9-]{1,100}", uid)
        or not user
        or user["id"] != uid
        or user.get("username") != item["alias"]
        or user["enabled"] is not True
        or item["puesto"] not in PUESTOS
    ):
        raise Pausa("La identidad cambió o está suspendida. Solicitá revisión al custodio.")
    return user


def _mfa(user):
    credentials = admin.request("GET", "/users/" + user["id"] + "/credentials")
    return not user.get("requiredActions") and any(c.get("type") == "otp" for c in credentials)


def _grupos(uid):
    return [g["path"] for g in admin.request("GET", "/users/" + uid + "/groups")]


def _verificar(access, item):
    user = _usuario(item)
    uid = user["id"]
    if (
        not _mfa(user)
        or _grupos(uid) != ["/" + cuentas.SHIFT]
        or access.resolve(uid, "turno")[1] != item["puesto"].split("+")
    ):
        raise Pausa("El puesto o el segundo factor cambió. No se reemplazó la asignación.")


def _completar(access, item, registrar_mfa):
    user = _usuario(item)
    uid, alias = item["uid"], item["alias"]
    roles = item["puesto"].split("+")
    marker = reservation(alias)
    if not marker.exists():
        with marker.open("x", encoding="ascii") as out:
            json.dump({"id": uid}, out)
    if json.loads(marker.read_bytes()).get("id") != uid:
        raise Pausa("El alias pertenece a otra identidad. No se tocó la reserva.")
    grant = secure(access.folder / (subject(uid) + ".dpapi"))
    if _grupos(uid):
        # Una interrupción pudo ocurrir después del enlace y antes de guardar el paso.
        if not grant.is_file():
            raise Pausa("La cuenta ya tiene permisos ajenos al alta inicial.")
        _verificar(access, item)
        return
    if not _mfa(user):
        if not registrar_mfa(alias, CUENTA):
            raise Pausa("Registro pendiente. Al reanudar usá el mismo alias en Keycloak.")
        if not _mfa(_usuario(item)):
            raise Pausa("Keycloak aún no confirma el segundo factor. Reanudá para completarlo.")
    path = "/users/" + uid
    if admin.request("GET", path + "/sessions"):
        admin.request("POST", path + "/logout")
        if admin.request("GET", path + "/sessions"):
            raise Pausa("No se pudo cerrar la sesión de alta en Keycloak. Volvé a comprobar.")
    if grant.exists():
        if access.resolve(uid, "turno")[1] != roles:
            raise Pausa("El puesto cambió durante el alta. No se sobrescribió.")
    else:
        # El permiso queda limitado al Campus. Las modalidades reservadas son exclusivas.
        access.assign(uid, roles, scope="turno")
    cuentas.link_shift(uid, cuentas.shift_group())
    _verificar(access, item)
    access.audit(subject(uid), "Alta local de aula con segundo factor confirmado")


def _puestos(access, notificar, cuenta, registrar_mfa):
    archivo = secure(access.folder / "alta-inicial.local")
    estado = sesion.read(archivo) if archivo.exists() else dict(listos=[], pendiente=None)
    for item in estado["listos"]:
        _verificar(access, item)
    if estado.get("cerrada"):
        return
    while True:
        if not estado["pendiente"]:
            notificar("Identidad personal y puesto del aula")
            eleccion = cuenta()
            if eleccion == ():
                raise Pausa("El alta se pausó. Podés reanudarla desde el asistente.")
            if eleccion is None:
                if not estado["listos"]:
                    raise Pausa("Para usar el aula hace falta una identidad con segundo factor.")
                estado["cerrada"] = True
                sesion.save(archivo, estado)
                return
            estado["pendiente"] = _alta(*eleccion)
            del eleccion
            sesion.save(archivo, estado)
        notificar("Confirmando identidad y segundo factor en Keycloak")
        _completar(access, estado["pendiente"], registrar_mfa)
        estado["listos"].append(estado["pendiente"])
        estado["pendiente"] = None
        sesion.save(archivo, estado)
        notificar("Puesto confirmado. Podés finalizar o registrar a otra persona presente.")


def _proveedor():
    if not procesos.running("identidad") or not identidad.ready():
        raise Pausa("Keycloak no está disponible. Reanudá la preparación del proveedor.")
    flujo = admin.request("GET", "/authentication/flows/socl-mfa/executions")
    # Misma rama que configura admin.enforce_mfa(). Un formulario obligatorio dentro
    # de una rama condicional o desactivada no demuestra que el factor sea obligatorio.
    indices = [n for n, item in enumerate(flujo) if item.get("providerId") == "auth-otp-form"]
    if admin.request("GET", "").get("browserFlow") != "socl-mfa" or len(indices) != 1:
        raise Pausa("No se confirmó el flujo de segundo factor del laboratorio.")
    otp = indices[0]
    rama = next((row for row in reversed(flujo[:otp]) if row.get("level") == 1), {})
    if not all(row.get("requirement") == "REQUIRED" for row in (rama, flujo[otp])):
        raise Pausa("El flujo de autenticación no exige el segundo factor. Revisá el proveedor.")


def configurar(notificar, cuenta, registrar_mfa, samba=False):
    """Invocar desde la fase privada de Essential, nunca desde un servidor de práctica."""
    error = "No se pudo verificar el proveedor. Reanudá tras comprobar su disponibilidad."
    try:
        if os.environ.get("SOCL_VALIDACION_ESSENTIAL"):
            raise Pausa("Cerrá la validación de Essential antes del alta permanente.")
        _proveedor()
        with exclusive(private(sesion.BASE)):
            if samba:
                error = (
                    "El directorio opcional requiere SOCL-Lab propio, 6 GiB de disco, 3 GiB de "
                    "memoria y paquetes Ubuntu verificados. Reintentá o desmarcá Samba AD."
                )
                notificar("Verificando los paquetes del directorio opcional Samba AD")
                _samba()
            error = "No se pudieron registrar los clientes SSO. Comprobá Keycloak y Yamcs."
            notificar("Configurando el acceso federado del Hub y Yamcs")
            private(sesion.BASE / "libros")
            client_setup()
            error = "No se pudo confirmar el puesto. Reanudá con el mismo perfil de Windows."
            _puestos(sesion.Federated(), notificar, cuenta, registrar_mfa)
            notificar("Acceso federado y puestos del aula confirmados")
    except Pausa:
        raise
    except SystemExit:
        raise Pausa("Otro proceso utiliza el aula. Cerralo antes de reanudar.") from None
    except (
        OSError,
        ValueError,
        RuntimeError,
        LookupError,
        TypeError,
        subprocess.SubprocessError,
        zipfile.BadZipFile,
    ):
        raise Pausa(error) from None


def _panel(parent, title, detail):
    import tkinter as tk

    box = tk.Toplevel(parent)
    box.withdraw()
    box.transient(parent)
    box.title("SOC-L · " + title)
    box.configure(bg="#171B20", padx=20, pady=15)
    box.columnconfigure(0, weight=1)

    def label(text, *, emphasis=False):
        w = tk.Label(
            box,
            text=text,
            fg="#E99640" if emphasis else "#E5E6DF",
            font=("Segoe UI", 13, "bold") if emphasis else ("Segoe UI", 10),
            bg="#171B20",
            anchor="w",
            justify="left",
            wraplength=485,
        )
        w.grid(sticky="ew", pady=(4, 2))
        return w

    label(title, emphasis=True)
    label(detail)
    return box, label


def _boton(parent, text, action, *, primary=False):
    import tkinter as tk

    btn = tk.Button(
        parent,
        text=text,
        command=action,
        fg="#171B20" if primary else "#E5E6DF",
        bg="#E99640" if primary else "#252B32",
        font=("Segoe UI", 10),
        padx=12,
        pady=6,
        relief="flat",
    )
    btn.pack(side="left", padx=(0, 6))
    return btn


def _esperar(box, first):
    box.bind("<Escape>", lambda _event: box.destroy())
    box.deiconify()
    box.wait_visibility()
    box.grab_set()
    first.focus_set()
    box.wait_window()


def pedir_cuenta(parent):
    """El titular elige su propia contraseña. No se imprime ni se persiste en el asistente."""
    import tkinter as tk
    from tkinter import ttk

    box, label = _panel(
        parent,
        "Alta personal de aula",
        "Para una práctica individual CYB-07 elegí Control y Análisis. En equipo, asigná "
        "un puesto a cada titular presente. Seguridad, Dirección e Instrucción requieren "
        "identidades separadas. Cuando hayas registrado a todos, elegí Finalizar altas.",
    )

    def entrada(text, hidden=False):
        label(text)
        w = tk.Entry(
            box,
            font=("Segoe UI", 11),
            show="•" if hidden else "",
            bg="#252B32",
            fg="#E5E6DF",
            insertbackground="#E5E6DF",
            exportselection=False,
        )
        w.grid(sticky="ew", ipady=3)
        if hidden:
            for event in ("<<Copy>>", "<<Cut>>"):
                w.bind(event, lambda _e: "break")
        return w

    alias = entrada("Alias sintético · 3 a 32 caracteres, empezá con letra minúscula")
    label("Puesto")
    puesto = ttk.Combobox(
        box, state="readonly", values=list(PUESTOS.values()), font=("Segoe UI", 10)
    )
    puesto.grid(sticky="ew", ipady=3)
    clave = entrada("Contraseña exclusiva de Keycloak · 14 a 256 caracteres", True)
    repetir = entrada("Confirmá tu contraseña", True)
    error = label("")
    error.configure(fg="#E99640")
    acciones = tk.Frame(box, bg="#171B20")
    acciones.grid(sticky="ew", pady=(8, 0))
    result = None

    def registrar():
        nonlocal result
        if puesto.current() < 0 or clave.get() != repetir.get():
            error.configure(text="Seleccioná un puesto y comprobá que ambas claves coincidan.")
            return
        values = alias.get().strip(), list(PUESTOS)[puesto.current()], clave.get()
        try:
            _datos(*values)
        except Pausa as exc:
            error.configure(text=str(exc))
            return
        result = values
        clave.delete(0, "end")
        repetir.delete(0, "end")
        box.destroy()

    _boton(acciones, "Registrar y activar MFA", registrar, primary=True)

    def finalizar():
        nonlocal result
        result = False
        box.destroy()

    _boton(acciones, "Finalizar altas", finalizar)
    _esperar(box, alias)
    return () if result is None else result or None


def pedir_mfa(parent, alias, url):
    """El usuario interactúa directamente con Keycloak, sin reenviar su QR ni su código."""
    import tkinter as tk

    if url != CUENTA:
        raise Pausa("Dirección inesperada del proveedor de identidad.")
    box, label = _panel(
        parent,
        "Activar el segundo factor",
        f"En el navegador elegí Iniciar sesión con el alias {alias} y tu contraseña. "
        "Registrá el autenticador directamente en Keycloak y confirmá el código. Si ves "
        "una sesión ajena, usá una ventana privada nueva. No guardes capturas del QR.",
    )
    label(CUENTA)
    label(
        "Volvé aquí y elegí Verificar MFA. Se cerrará la sesión de alta antes de asignar el puesto."
    )
    error = label("")
    actions = tk.Frame(box, bg="#171B20")
    actions.grid(sticky="ew", pady=(10, 0))
    success = False

    def abrir():
        try:
            os.startfile(CUENTA)
        except OSError:
            error.configure(text="Abrí la dirección local anterior en tu navegador.")

    def confirmar():
        nonlocal success
        success = True
        box.destroy()

    open_btn = _boton(actions, "Abrir Keycloak", abrir)
    _boton(actions, "Verificar MFA", confirmar, primary=True)
    _boton(actions, "Pausar", box.destroy)
    _esperar(box, open_btn)
    return success
