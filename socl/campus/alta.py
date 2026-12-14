"""Altas de Campus. El configurador local y la sesión de Seguridad son independientes."""

import hashlib
import re
import secrets
import threading

from socl.avanzado.acceso import subject
from socl.avanzado.archivo import check, secure, wall

from . import sesion
from .funciones import SEPARADOS, Sesion

OPERACIONES = {"alta": "Alta de participante", "recuperación": "Reiniciar contraseña"}
MINUTO = 60_000


def confirmar_nombre(name):
    check(
        isinstance(name, str) and re.fullmatch("aula-[a-z][a-z0-9-]{2,20}", name),
        "Usá aula- y entre 3 y 21 letras minúsculas, dígitos o guiones. Empezá con letra.",
    )


def pendiente(access):
    path = secure(access.folder / "solicitud.local")
    if not path.exists():
        return None
    item = sesion.read(path)
    return item if 0 < item["expires"] - wall() <= 3 * MINUTO else None


def solicitar(access, name, operation):
    confirmar_nombre(name)
    check(operation in OPERACIONES, "Acción desconocida.")
    check(not pendiente(access), "Ya hay un pedido vigente en el configurador.")
    item = dict(
        target=name, action=operation, id=secrets.token_hex(16), expires=wall() + 3 * MINUTO
    )
    sesion.save(secure(access.folder / "solicitud.local"), item)
    access.audit("configurador", f"Solicitud de {operation} · {item['id']}")
    return item


def respuesta(access, item):
    check(re.fullmatch("[0-9a-f]{32}", item["id"]), "Identificador no válido.")
    return secure(access.folder / ("firma-" + item["id"] + ".local"))


def autorizar(access, account, data):
    from .permisos import mfa

    check(
        isinstance(account, Sesion)
        and mfa(account, reciente=True)
        and account.account.provider.client == "socl-campus"
        and account.account.auth_session
        and access.resolve(account.sub, account.role)[1] == ["security"],
        "Necesitás una sesión reciente de Administración de seguridad.",
    )
    with access.grants.lock:
        item = pendiente(access)
        check(
            item and all(data.get(k) == item[k] for k in ("target", "action", "id")),
            "El pedido cambió o venció. Actualizá la pantalla.",
        )
        confirmar_nombre(item["target"])
        path = respuesta(access, item)
        check(not path.exists(), "Este pedido ya fue autorizado.")
        sesion.save(
            path,
            dict(
                request=item,
                uid=account.sub,
                scope=account.role,
                session=hashlib.sha256(account.account.auth_session.encode()).hexdigest(),
                expires=wall() + 30_000,
                authenticated=account.auth_time,
            ),
        )
        access.audit(subject(account.sub), f"Autoriza {item['action']} · {item['id']}")
    return dict(estado="Autorización emitida para el configurador. Verificá allí el resultado.")


def aplicar(access, item):
    """Consumir una vez y exigir rol de base y sesión aún activa ante Keycloak."""
    from integraciones.identidad import admin, cuentas

    name = item["target"]
    confirmar_nombre(name)
    check(pendiente(access) == item, "Pedido vencido o sustituido.")
    path = respuesta(access, item)
    data = sesion.read(path)
    # Una segunda ejecución concurrente pierde el archivo antes de invocar la API.
    path.unlink()
    secure(access.folder / "solicitud.local").unlink()
    uid = data["uid"]
    check(
        data["request"] == item
        and 0 < data["expires"] - wall() <= 30_000
        and 0 <= wall() - data["authenticated"] * 1000 <= 300_000
        and access.resolve(uid, data["scope"])[1] == ["security"],
        "Autorización inválida o vencida.",
    )
    sessions = admin.request("GET", f"/users/{uid}/sessions")
    check(
        any(
            "socl-campus" in row["clients"].values()
            and hashlib.sha256(row["id"].encode()).hexdigest() == data["session"]
            for row in sessions
        ),
        "La sesión administrativa ya no está activa.",
    )
    path = secure(
        access.folder / ("gestion-" + hashlib.sha256(name.encode()).hexdigest() + ".local")
    )
    account = admin.find(name)
    secret = secrets.token_urlsafe(24)
    if item["action"] == "alta":
        check(not path.exists() and not account, "Ese identificador ya está reservado.")
        group = cuentas.shift_group()
        target = admin.create(name, [], secret, temporary=True)
        try:
            access.assign(target, ["observer"], scope="turno")
            cuentas.link_shift(target, group)
            sesion.save(path, dict(uid=target))
        except Exception:
            # No borrar cuentas ajenas ni dejar activa un alta incompleta.
            admin.request("PUT", f"/users/{target}", dict(enabled=False))
            raise
    else:
        check(
            item["action"] == "recuperación"
            and path.exists()
            and account
            and account["enabled"]
            and account["id"] == sesion.read(path)["uid"]
            and account["id"] != uid,
            "No es una cuenta activa gestionada por este Campus.",
        )
        target = account["id"]
        base = "/users/" + target
        check(
            [g["path"] for g in admin.request("GET", base + "/groups")] == ["/socl-turno"]
            and not SEPARADOS.intersection(access.resolve(target, "turno")[1]),
            "La cuenta cambió de ámbito o tiene funciones reservadas.",
        )
        admin.request("POST", base + "/logout")
        check(not admin.request("GET", base + "/sessions"), "No se confirmó la revocación.")
        admin.request(
            "PUT", base + "/reset-password", dict(type="password", value=secret, temporary=True)
        )
    access.audit(
        subject(uid), f"Configurador · {item['action']} · {subject(target)} · {item['id']}"
    )
    return secret


def abrir(root):
    """Panel de administración local. Ningún servicio se inicia desde este panel."""
    import tkinter as tk
    from tkinter import ttk

    window = tk.Toplevel(root)
    window.title("SOC-L · Participantes del Campus")
    window.configure(bg="#182226")
    box = tk.Frame(window, bg="#182226", padx=24, pady=20)
    box.pack(fill="both", expand=True)

    def label(text, large=False):
        w = tk.Label(
            box,
            text=text,
            bg="#182226",
            fg="#e5e7df",
            justify="left",
            anchor="w",
            font=("Segoe UI", 15 if large else 11),
            wraplength=530,
        )
        w.pack(fill="x", pady=6)
        return w

    label("Participantes del Campus", True)
    label(
        "Iniciá una práctica federada con una cuenta de Administración de seguridad. Verificá la identidad del participante antes de autorizar."
    )
    label("Alias de laboratorio · por ejemplo aula-patagonia")
    name = ttk.Entry(box, width=42)
    name.insert(0, "aula-")
    name.pack(fill="x", pady=3)
    status = label("La cuenta nueva podrá consultar. Asigná sus puestos desde Mis accesos.")
    result = ttk.Entry(box, show="•", state="readonly", width=42)
    result.pack(fill="x", pady=5)
    password = tk.StringVar(window, "")
    result.configure(textvariable=password)

    def clear():
        password.set("")
        result.configure(show="•")

    def show():
        result.configure(show="" if result.cget("show") else "•")

    ttk.Button(box, text="Mostrar u ocultar clave temporal", command=show).pack(anchor="w")
    actions = tk.Frame(box, bg="#182226")
    actions.pack(fill="x", pady=12)
    task = []

    def end(msg, secret=""):
        status.configure(text=msg)
        if secret:
            password.set(secret)
            window.after(90_000, clear)
        name.configure(state="normal")
        for button in buttons:
            button.configure(state="normal")

    def monitor(access, item):
        if not window.winfo_exists():
            return
        if not respuesta(access, item).exists():
            if wall() >= item["expires"]:
                end("Venció la espera. Generá otro pedido.")
            else:
                window.after(500, monitor, access, item)
            return

        def work():
            try:
                task.append(aplicar(access, item))
            except (OSError, RuntimeError, ValueError, KeyError):
                task.append(None)

        def complete():
            if not task:
                window.after(300, complete)
                return
            key = task.pop()
            if key:
                end(
                    "Operación confirmada. Entregá la clave temporal en privado. Se ocultará en 90 segundos. Keycloak exigirá cambiarla. Se conserva el segundo factor existente.",
                    key,
                )
            else:
                end(
                    "No se confirmó. Revisá el estado de la cuenta, la vigencia de la autorización y la disponibilidad de Keycloak."
                )

        threading.Thread(target=work, daemon=True).start()
        complete()

    def request(operation):
        clear()
        try:
            access = sesion.Federated()
            item = solicitar(access, name.get().strip(), operation)
        except (OSError, RuntimeError, ValueError):
            end("Revisá el alias, la preparación del Campus y que no haya otro pedido vigente.")
            return
        name.configure(state="disabled")
        for button in buttons:
            button.configure(state="disabled")
        status.configure(
            text="En Mis accesos elegí Actualizar y controlá el alias y la acción. Tenés 3 minutos para confirmar con tu segundo factor."
        )
        monitor(access, item)

    buttons = []
    for op, title in OPERACIONES.items():
        btn = ttk.Button(actions, text=title, command=lambda k=op: request(k))
        btn.pack(side="left", padx=3)
        buttons.append(btn)
