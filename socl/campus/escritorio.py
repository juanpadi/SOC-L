"""Interfaz de operador local. Instalable con Python estándar y Tk, sin servidor web."""

import hashlib
import http.client
import json
import os
import re
import secrets
import shutil
import subprocess
import time
import tkinter as tk
from contextlib import closing
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk
from zipfile import ZipFile

from scripts.requisitos import preflight
from socl.ubicacion import en_unidad_local

from .programas import MODES, PROFILES, PROGRAMS, choose

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / ".local"
EXE = ROOT / ".venv/Scripts/python.exe"
DARK = "#11181C"
STEEL = "#202D32"
LIGHT = "#E5E6DF"
AMBER = "#F2AB4C"
BLUE = "#90D6DC"


def installed():
    return EXE.is_file() and (ROOT / "node_modules/openmct/dist/openmct.js").is_file()


def prepare_update(package, expected):
    """Preparar en paralelo sin ejecutar archivos del paquete ni tocar el árbol actual."""
    from scripts.distribuir import allowed

    if (
        not re.fullmatch(r"SOC-?L-fuentes-[0-9a-f]{12}\.zip", package.name)
        or not en_unidad_local(package)
        or package.resolve() != package
    ):
        raise ValueError("Elegí en la unidad del proyecto un paquete de fuentes de Distribuir.cmd.")
    with package.open("rb") as raw:
        if hashlib.file_digest(raw, "sha256").hexdigest() != expected.lower():
            raise ValueError("La huella no coincide con la referencia.")
        raw.seek(0)
        with ZipFile(raw) as z:
            items = [f for f in z.infolist() if not f.is_dir()]
            if len(items) > 5000 or sum(f.file_size for f in items) > 512 * 1024**2:
                raise ValueError("Paquete fuera del límite.")
            names = set()
            for f in items:
                prefix, _, name = f.filename.partition("/")
                p = Path(name)
                if (
                    prefix != package.stem
                    or not allowed(name)
                    or not p.parts
                    or p.is_absolute()
                    or p.drive
                    or p.as_posix() != name
                    or p.is_reserved()
                    or "\\" in name
                    or ":" in name
                    or any(k == ".." or k.endswith((" ", ".")) for k in p.parts)
                    or name.casefold() in names
                ):
                    raise ValueError("Estructura del archivo inválida.")
                names.add(name.casefold())
            if (
                not {"scripts/socl.cmd", "instalar.cmd", "requirements.txt", "package-lock.json"}
                <= names
            ):
                raise ValueError("Edición incompleta.")
            dest = ROOT.parent / (package.stem + "-" + secrets.token_hex(3))
            dest.mkdir()
            for f in items:
                path = dest / f.filename.split("/", 1)[1]
                path.parent.mkdir(exist_ok=True, parents=True)
                with z.open(f) as src, path.open("xb") as out:
                    shutil.copyfileobj(src, out)
    return dest


def connected(entry):
    from .sesion import ADDRESS

    if not entry or entry["state"] != "listo":
        return False
    try:
        with closing(http.client.HTTPConnection(*ADDRESS[entry["profile"]], timeout=0.6)) as c:
            c.request("GET", "/salud")
            r = c.getresponse()
            return r.status == 200 and json.loads(r.read(512)).get("instance") == entry["sid"]
    except (OSError, http.client.HTTPException, ValueError, AttributeError):
        return False


def spawn(args, *, terminal=False, install=False):
    if install:
        cmd = [os.environ["COMSPEC"], "/d", "/c", "Instalar.cmd", "interno"]
    else:
        cmd = [str(EXE), "-B", "-m", "socl.campus", *args]
    if terminal:
        return subprocess.Popen(cmd, cwd=ROOT, creationflags=subprocess.CREATE_NEW_CONSOLE)
    path = LOCAL / "tmp" / ("hub-" + secrets.token_hex(6) + ".log")
    with path.open("xb") as out:
        job = subprocess.Popen(
            cmd,
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            stdout=out,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    job.report = path
    return job


class Desktop:
    def __init__(self, root, open_url=os.startfile):
        self.root = root
        self.open_url = open_url
        root.title("SOC-L  /  Austral · Mantenimiento local")
        root.configure(bg=DARK)
        root.minsize(725, 530)
        root.columnconfigure(0, weight=1)
        self.status = tk.StringVar(value="Revisando el entorno…")
        self.note = tk.StringVar()
        self.profile = tk.StringVar(value=PROFILES[0])
        self.mode = tk.StringVar(value=MODES[0])
        self.program = tk.StringVar()
        self.variant = tk.StringVar(value="0")
        self.delay = tk.StringVar(value="0")
        self.dashboard = tk.BooleanVar()
        self.actions = {}
        self.ready = False
        self.job = None
        self.action = ""
        self.last = None
        self.changed = 0
        tk.Frame(root, bg=AMBER, height=4).grid(row=0, sticky="ew")
        self.title("SOC-L   /   AUSTRAL     +     MERIDIANO", 1, AMBER, 11)
        self.title("Mantenimiento local", 2, LIGHT, 23)
        self.title("01     PREPARAR EJERCICIO", 3, BLUE, 10)
        fields = tk.Frame(root, bg=DARK)
        fields.grid(row=4, sticky="ew", padx=24)
        fields.columnconfigure(1, weight=1)
        boxes = {}
        for i, (label, var, values, width) in enumerate(
            [
                ("Perfil", self.profile, PROFILES, 16),
                ("Práctica", self.program, (), 30),
                ("Modalidad", self.mode, MODES, 18),
                ("Variante", self.variant, ("0", "1", "2"), 8),
            ]
        ):
            tk.Label(fields, text=label, bg=DARK, fg=LIGHT).grid(row=0, column=i, sticky="w")
            box = ttk.Combobox(
                fields, textvariable=var, values=values, state="readonly", width=width
            )
            box.grid(row=1, column=i, sticky="ew", padx=(0, 8), pady=5)
            boxes[label] = box
        self.boxes = boxes
        boxes["Perfil"].bind("<<ComboboxSelected>>", self.select)
        options = tk.Frame(root, bg=DARK)
        options.grid(row=5, padx=24, sticky="ew")
        tk.Label(options, text="Diferir eventos (s)", bg=DARK, fg=LIGHT).pack(side="left")
        ttk.Spinbox(options, from_=0, to=3600, increment=5, width=7, textvariable=self.delay).pack(
            side="left", padx=8
        )
        self.checks = []
        for var, text in ((self.dashboard, "Wazuh Dashboard"),):
            check = tk.Checkbutton(
                options,
                text=text,
                variable=var,
                bg=DARK,
                fg=LIGHT,
                selectcolor=STEEL,
                activebackground=STEEL,
                activeforeground=LIGHT,
                disabledforeground="#8594a2",
            )
            check.pack(side="left", padx=8)
            self.checks.append(check)
        self.select()
        self.buttons(
            6,
            [
                ("iniciar", "Iniciar práctica"),
                ("abrir", "Abrir Hub →"),
                ("reanudar", "Reanudar"),
                ("detener", "Detener"),
            ],
        )
        self.title("02     ESTADO DEL SERVICIO", 7, BLUE, 10)
        for row, v, color, size in ((8, self.status, LIGHT, 12), (9, self.note, BLUE, 10)):
            tk.Label(
                root,
                textvariable=v,
                bg=STEEL,
                fg=color,
                font=("Segoe UI", size),
                anchor="w",
                wraplength=690,
                justify="left",
                padx=14,
                pady=5,
            ).grid(row=row, padx=24, sticky="ew")
        self.title("03     MANTENIMIENTO LOCAL", 10, BLUE, 10)
        self.buttons(
            11,
            [
                ("diagnosticar", "Diagnosticar"),
                ("instalar", "Instalar"),
                ("configurar", "Configurar SSO"),
                ("actualizar", "Actualizar"),
            ],
        )
        self.buttons(
            12,
            [
                ("respaldar", "Respaldar libro"),
                ("recuperar", "Recuperar copia"),
                ("directorio", "Directorio"),
                ("manual", "Manual local"),
                ("alta", "Identidades"),
            ],
        )
        self.update()

    def title(self, text, row, color, size):
        tk.Label(self.root, text=text, fg=color, bg=DARK, font=("Segoe UI", size, "bold")).grid(
            row=row, padx=22, pady=(10, 3), sticky="w"
        )

    def buttons(self, row, values):
        group = tk.Frame(self.root, bg=DARK)
        group.grid(row=row, padx=24, pady=6, sticky="ew")
        for i, (key, label) in enumerate(values):
            primary = key in ("iniciar", "abrir")
            group.columnconfigure(i, weight=1, uniform="ops")
            b = tk.Button(
                group,
                text=label,
                bg=AMBER if primary else STEEL,
                fg=DARK if primary else LIGHT,
                disabledforeground="#88919a",
                activebackground=BLUE,
                activeforeground=DARK,
                font=("Segoe UI", 10, "bold"),
                relief="flat",
                pady=7,
                command=lambda k=key: self.command(k),
            )
            b.grid(row=0, column=i, sticky="ew", padx=(0, 6))
            self.actions[key] = b

    def select(self, event=None):
        index = PROFILES.index(self.profile.get())
        names = [k + " · " + v.name for k, v in PROGRAMS.items() if v.level <= index] + ["Sorteo"]
        self.boxes["Práctica"].configure(values=names)
        self.program.set(names[0])
        self.boxes["Modalidad"].configure(values=MODES if index else MODES[:2])
        self.mode.set(MODES[0])
        for c in self.checks:
            c.configure(state="normal" if index == 2 else "disabled")
        self.dashboard.set(index == 2)
        self.note.set(
            [
                "Para empezar, elegí Iniciar práctica y después Abrir Hub.",
                "Requiere Keycloak, copia de continuidad, WSL y Yamcs en la unidad del proyecto.",
                "Usá el panel oficial de Wazuh sólo si hay recursos para el indexador.",
            ][index]
        )

    def command(self, name):
        try:
            if name == "alta":
                from .alta import abrir

                abrir(self.root)
                return
            if name == "manual":
                os.startfile(ROOT / "docs/etapa9/guia.md")
                return
            if name == "instalar":
                if installed() or (ROOT / "node_modules").exists():
                    raise ValueError("Para actualizar, prepará una carpeta nueva con Actualizar.")
                if not messagebox.askokcancel(
                    "Dependencias locales",
                    "Instalar en esta carpeta desde los registros de paquetes del proyecto. ¿Continuar?",
                ):
                    return
                self.job = spawn([], install=True)
                self.action = name
                self.changed = time.monotonic()
                return
            from .sesion import BASE, cancel, grant, info, log, private, read

            private(BASE)
            entry = info()
            log(name, "solicitado")
            if name == "abrir":
                if not connected(entry):
                    raise ValueError("Esperá la confirmación del Hub.")
                self.open_url(grant(entry))
                return
            if name == "detener":
                cancel()
                self.note.set("Cierre solicitado. Esperá a que se liberen los servicios.")
                return
            if name == "diagnosticar":
                paths = {
                    "Python": EXE,
                    "Open MCT": ROOT / "node_modules/openmct/dist/openmct.js",
                    "OIDC": BASE / "acceso/cliente.dpapi",
                    "Yamcs": LOCAL / "etapa7/yamcs-campus/cliente.dpapi",
                    "Copia de aula": LOCAL / "etapa5/copias/cierre-01",
                }
                self.note.set(
                    " · ".join(
                        k + (" presente" if v.exists() else " ausente") for k, v in paths.items()
                    )
                    + f" · {shutil.disk_usage(ROOT).free / 2**30:.1f} GiB libres"
                )
                return
            if entry:
                raise ValueError("Cerrá primero la práctica activa.")
            if name == "directorio":
                if not messagebox.askokcancel(
                    "Directorio de práctica",
                    "Abrir un dominio temporal aislado en una consola local. Requiere el módulo opcional previamente preparado. ¿Continuar?",
                ):
                    return
                self.action = name
                self.changed = time.monotonic()
                self.job = subprocess.Popen(
                    [str(EXE), "-B", "-m", "integraciones.directorio", "administrar"],
                    cwd=ROOT,
                    creationflags=subprocess.CREATE_NEW_CONSOLE,
                )
                return
            if name == "actualizar":
                file = filedialog.askopenfilename(
                    initialdir=LOCAL / "distribuciones", filetypes=[("SOC-L", "*.zip")]
                )
                if not file:
                    return
                sha = simpledialog.askstring(
                    "Validar procedencia",
                    "Ingresá el SHA-256 de la entrega de confianza. Se abrirá una carpeta nueva sin cambiar la instalación actual.",
                )
                if sha:
                    dest = prepare_update(Path(file), sha.strip())
                    log(name, "preparada", dest.name)
                    self.note.set(
                        "Edición nueva en " + str(dest) + ". Abrí Preparar.cmd y luego Instalar.cmd en esa carpeta."
                    )
                return
            args = [name]
            terminal = False
            if name == "iniciar":
                code = self.program.get().split(" · ")[0]
                spec = choose(
                    self.profile.get(),
                    code,
                    self.mode.get(),
                    int(self.delay.get()),
                    int(self.variant.get()),
                )
                args += [
                    "--perfil",
                    spec["profile"],
                    "--escenario",
                    code,
                    "--modalidad",
                    spec["mode"],
                    "--demora",
                    str(spec["delay"]),
                    "--variante",
                    str(spec["variant"]),
                ]
                if self.dashboard.get():
                    args.append("--panel")
            if name == "recuperar":
                key = simpledialog.askstring(
                    "Recuperar sin sobrescribir",
                    "Identificador del respaldo",
                    initialvalue=read(BASE / "ultimo.local")["key"]
                    if (BASE / "ultimo.local").is_file()
                    else "",
                )
                if not key:
                    return
                if not re.fullmatch("[a-f0-9]{16}", key):
                    raise ValueError("Identificador inválido.")
                args += ["--libro", key]
            self.changed = time.monotonic()
            self.job = spawn(args, terminal=terminal)
            self.action = name
            self.note.set("En curso. Podés seguir el progreso en esta ventana.")
            self.buttons_state({}, True)
        except (ValueError, OSError, ImportError, KeyError, RuntimeError) as exc:
            self.note.set(
                str(exc)[:190]
                if isinstance(exc, ValueError)
                else "Revisá la instalación, el último libro y el acceso a la carpeta de trabajo."
            )

    def buttons_state(self, entry, busy):
        for k, b in self.actions.items():
            enabled = (
                k == "manual"
                or (k == "instalar" and not installed() and not busy)
                or (
                    installed()
                    and (
                        (k in ("diagnosticar", "alta"))
                        or (k == "abrir" and self.ready)
                        or (k == "detener" and bool(entry))
                        or (k not in ("detener", "abrir", "instalar") and not entry and not busy)
                    )
                )
            )
            b.configure(
                state="normal" if enabled else "disabled",
                bg=AMBER if enabled and k in ("iniciar", "abrir") else STEEL,
                disabledforeground="#9ca9b1",
            )

    def update(self):
        entry = {}
        try:
            if installed():
                from .sesion import info

                entry = info()
                self.last = info(False)
            self.ready = connected(entry)
            if self.job and self.job.poll() is not None:
                code = self.job.returncode
                label = self.action.capitalize()
                path = getattr(self.job, "report", None)
                if code:
                    self.note.set(
                        label
                        + " no se completó. "
                        + (
                            f"Revisá .local/tmp/{path.name}."
                            if path
                            else "Revisá el diagnóstico y los requisitos del perfil."
                        )
                    )
                elif self.action in ("respaldar", "recuperar"):
                    self.note.set(
                        label + " completado. Libro " + path.read_text("utf8").strip()[-16:]
                    )
                else:
                    self.note.set(
                        "Proceso completado. Si instalaste dependencias, volvé a abrir el lanzador."
                    )
                self.job = None
            if entry:
                text = (
                    entry["phase"]
                    + f" · {entry['profile']} · {entry['seconds']:.0f} s · {entry['key']}"
                )
                if entry["state"] == "listo" and not self.ready:
                    text = "Esperando confirmación del Hub…"
            elif self.job:
                text = self.action.capitalize() + f" · {time.monotonic() - self.changed:.0f} s"
            elif self.last and self.last["state"] in ("cerrado", "error"):
                text = self.last["phase"]
            else:
                text = "Sin práctica activa" if installed() else "Comenzá por Instalar"
            self.status.set(text)
            self.buttons_state(entry, self.job is not None)
        except (ImportError, OSError, RuntimeError, ValueError, KeyError):
            self.status.set(
                "No se pudo validar el estado. Abrí el manual local y revisá la instalación."
            )
            self.buttons_state({}, True)
        self.root.after(1000, self.update)


def main():
    if not en_unidad_local(ROOT) or not preflight():
        raise SystemExit("Se necesita Python 3.12 x64 desde 3.12.16 en un laboratorio sobre un disco local.")
    root = tk.Tk()
    Desktop(root)
    root.mainloop()


if __name__ == "__main__":
    main()
