"""Asistente local de instalación. Tk sólo se manipula desde el hilo principal."""

import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk

ROOT = Path(__file__).resolve().parents[1]
if not __package__:
    sys.path.insert(0, str(ROOT))
from scripts import plataforma_aula as host  # noqa: E402
from scripts import requisitos  # noqa: E402

PERFILES = ("Academia", "Essential", "Operations", "Cyber Range")
FONDO = "#171B20"
ACERO = "#252B32"
PAPEL = "#E5E6DF"
AMBAR = "#E99640"
AZUL = "#9AC8D3"
ESTADO = ROOT / ".local/preparacion-aula/estado.dpapi"


def ejecutar(*args):
    result = subprocess.run(
        [host.SYSTEM / "cmd.exe", "/d", "/c", *args],
        cwd=ROOT,
        env={**os.environ, "SOCL_NO_PAUSA": "1"},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if result.returncode:
        # No mostrar volcados de herramientas, variables, rutas ni mensajes de proveedores.
        problem = result.stdout.decode("utf-8", errors="replace").casefold()
        if "sha-256" in problem and "incorrecto" in problem:
            raise host.Pausa(
                "La descarga no pasó la comprobación de integridad. Detené la instalación y comprobá el origen."
            )
        if "espacio" in problem or "disk full" in problem:
            raise host.Pausa(
                "Falta espacio en la unidad. Liberá espacio y reintentá desde la misma carpeta."
            )
        if "carpeta" in problem and "no coincide" in problem:
            raise host.Pausa(
                "Una herramienta existente no coincide con su huella. Conservá esta copia y usá una extracción nueva."
            )
        raise host.Pausa(
            f"{args[0]} no pudo completar la descarga o instalación. Revisá conexión, permiso de escritura y políticas de Windows. No desactives protecciones."
        )


def base(perfil, notificar):
    if perfil not in PERFILES:
        raise host.Pausa("Seleccioná un perfil.")
    info = requisitos.inspect()
    if not info["academia"] or info["entorno_antiguo"]:
        raise host.Pausa(
            "Comprobá que la carpeta sea local, completa y escribible. Si tiene un entorno antiguo conservá los datos y usá una extracción nueva."
        )
    if perfil == "Academia":
        notificar("Academia disponible. Para estudiar no hace falta instalar servicios.")
        return
    notificar("Verificando las descargas de Python y Node.js…")
    ejecutar(r".\Preparar.cmd", "esencial")
    info = requisitos.inspect()
    if not info["instalar"]:
        raise host.Pausa(
            "No se cumplen los requisitos de Essential. Abrí Comprobar.cmd para ver el diagnóstico detallado."
        )
    if not info["esencial"]:
        notificar("Instalando Essential y NASA Open MCT en la carpeta de SOC-L…")
        ejecutar(r".\Instalar.cmd", "interno")
        if not requisitos.inspect()["esencial"]:
            raise host.Pausa(
                "Essential quedó incompleto. Revisá espacio y conectividad y volvé a intentarlo."
            )
    notificar("Essential disponible con NASA Open MCT.")


def provisionar(notificar, dialogo, ventana, samba):
    from scripts import centro_aula, identidad_aula

    if Path(sys.executable) != requisitos.PYTHON or os.environ.get("SOCL_LOCAL") != str(
        ROOT / ".local"
    ):
        raise host.Pausa("Usá Asistente.cmd para retomar el aula.")
    try:
        host.requisitos(requisitos.inspect(), ESTADO.exists())
        host.preparar_wsl(notificar, lambda: dialogo(ventana.permiso_wsl))
        centro_aula.preparar(notificar, lambda: dialogo(ventana.emergencia))
        identidad_aula.configurar(
            notificar,
            lambda: dialogo(identidad_aula.pedir_cuenta, ventana.root),
            lambda alias, url: dialogo(identidad_aula.pedir_mfa, ventana.root, alias, url),
            samba=samba,
        )
    except (centro_aula.Pausa, identidad_aula.Pausa) as exc:
        raise host.Pausa(str(exc)) from None


def ficha(info):
    f = info["equipo"]
    return (
        f"Windows {f['windows_build']}    ·    {f['cpu_logicas']} CPU lógicas    ·    "
        f"RAM libre {f['ram_libre_gib']} de {f['ram_gib']} GiB    ·    Disco libre {f['disco_libre_gib']} GiB\n"
        f"Python {info['python']}    ·    Node.js {info['node'] or 'pendiente'}    ·    "
        f"Essential {'listo' if info['esencial'] else 'pendiente'}    ·    "
        f"WSL {'detectado, falta verificar' if f['wsl_ejecutable'] else 'pendiente'}"
    )


class Asistente:
    def __init__(self, root, centro=False, samba=False):
        self.root = root
        self.centro = centro
        self.salida = 0
        self.ocupado = False
        self.cola = queue.Queue()
        self.opcion = tk.StringVar(
            root, "Cyber Range" if centro or ESTADO.exists() else "Essential"
        )
        self.samba = tk.BooleanVar(root, samba)
        self.estado = tk.StringVar(root, "Comprobando equipo…")
        self.detalle = tk.StringVar(root)
        root.title("SOC-L Austral · Instalación")
        root.configure(bg=FONDO)
        root.minsize(670, 530)
        root.protocol("WM_DELETE_WINDOW", self.cerrar)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(6, weight=1)
        self.rotulo(
            0, "SOC-L     /     AUSTRAL                                      INSTALACIÓN", AMBAR, 11
        )
        self.rotulo(1, "Centro de operaciones" if centro else "Preparar el laboratorio", PAPEL, 21)
        self.rotulo(2, "", AZUL, 10, self.estado)
        b = tk.Frame(root, bg=ACERO)
        b.grid(row=3, column=0, sticky="ew", padx=22, pady=6)
        self.controles = []
        if not centro:
            for i, op in enumerate(PERFILES):
                item = tk.Radiobutton(
                    b,
                    text=op,
                    variable=self.opcion,
                    value=op,
                    command=self.actualizar,
                    font=("Segoe UI", 11),
                    bg=ACERO,
                    fg=PAPEL,
                    selectcolor=FONDO,
                    activebackground=ACERO,
                    activeforeground=AMBAR,
                    highlightcolor=AMBAR,
                    anchor="w",
                    padx=10,
                    pady=9,
                )
                item.grid(row=0, column=i, sticky="ew")
                b.columnconfigure(i, weight=1)
                self.controles.append(item)
        self.directorio = tk.Checkbutton(
            b,
            text="Samba AD · prácticas avanzadas de directorio (opcional)",
            variable=self.samba,
            font=("Segoe UI", 10),
            bg=ACERO,
            fg=PAPEL,
            selectcolor=FONDO,
            activebackground=ACERO,
            activeforeground=AMBAR,
            highlightcolor=AMBAR,
            anchor="w",
            padx=10,
            pady=6,
        )
        self.directorio.grid(row=1, column=0, columnspan=4, sticky="ew")
        self.controles.append(self.directorio)
        self.rotulo(4, "", PAPEL, 10, self.detalle)
        self.barra = ttk.Progressbar(root, mode="indeterminate")
        self.barra.grid(row=5, column=0, sticky="ew", padx=22, pady=8)
        self.log = tk.Text(
            root,
            wrap="word",
            height=7,
            bg=ACERO,
            fg=PAPEL,
            font=("Segoe UI", 10),
            borderwidth=0,
            state="disabled",
            padx=10,
            pady=6,
        )
        self.log.grid(row=6, column=0, sticky="nsew", padx=22)
        pie = tk.Frame(root, bg=FONDO)
        pie.grid(row=7, column=0, sticky="ew", padx=22, pady=14)
        self.boton = tk.Button(
            pie,
            text="Instalar o continuar" if centro else "Continuar",
            bg=AMBAR,
            fg=FONDO,
            activebackground=PAPEL,
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            padx=18,
            pady=5,
            command=self.iniciar,
        )
        self.boton.pack(side="right")
        tk.Button(
            pie,
            text="Cerrar",
            command=self.cerrar,
            relief="flat",
            bg=ACERO,
            fg=PAPEL,
            font=("Segoe UI", 11),
            padx=12,
            pady=5,
        ).pack(side="left")
        self.actualizar()
        root.after(80, self.recibir)
        self.trabajar("equipo", lambda: ficha(requisitos.inspect()))

    def rotulo(self, n, texto, color, tam, var=None):
        t = tk.Label(
            self.root,
            text=texto,
            fg=color,
            bg=FONDO,
            anchor="w",
            justify="left",
            font=("Segoe UI", tam, "bold" if n < 2 else "normal"),
            wraplength=670,
        )
        if var is not None:
            t.config(textvariable=var)
        t.grid(row=n, column=0, sticky="ew", padx=22, pady=(12 if not n else 3, 3))
        t.bind("<Configure>", lambda ev: t.config(wraplength=max(520, ev.width - 6)))

    def actualizar(self):
        op = self.opcion.get()
        pro = self.centro or op in PERFILES[2:]
        self.directorio.configure(state="normal" if pro and not self.ocupado else "disabled")
        if not pro:
            self.samba.set(False)
        if self.centro:
            mensaje = "Sólo en un equipo autorizado. Se instalarán servicios locales, una distribución Linux exclusiva, certificados y una copia cifrada con parada y reinicio del centro del aula. No cierres la ventana durante la instalación."
        elif pro:
            mensaje = "Ambos perfiles avanzados comparten Essential, WSL 2, Yamcs, Wazuh, Zabbix y Keycloak. Reservá 8 GiB de RAM disponible y espacio para el aula y su copia. El siguiente paso pide autorización antes de instalar servicios."
        elif op == "Academia":
            mensaje = "Veinte módulos de estudio. Sólo requiere Python y un navegador."
        else:
            mensaje = "Entrenamiento local con Meridiano y NASA Open MCT. Se preparan Node.js y las dependencias en esta carpeta."
        self.detalle.set(mensaje)

    def permiso_wsl(self):
        return messagebox.askyesno(
            "Autorizar WSL 2",
            "Windows necesita preparar WSL. Se pedirá permiso de administrador para instalar WSL sin una distribución predeterminada. Es posible que tengas que reiniciar el equipo. ¿Continuar?",
            default="no",
            parent=self.root,
        )

    def emergencia(self):
        while True:
            p = simpledialog.askstring(
                "Rescate local",
                "Creá una contraseña exclusiva para operador (12 a 256 caracteres). Guardala en tu gestor. No uses la del SSO.",
                show="*",
                parent=self.root,
            )
            if p is None:
                return None
            if 12 <= len(p) <= 256 and p == simpledialog.askstring(
                "Rescate local", "Repetí la contraseña de operador.", show="*", parent=self.root
            ):
                return p
            messagebox.showwarning(
                "Rescate local", "La longitud o confirmación no coincide.", parent=self.root
            )

    def iniciar(self):
        if self.ocupado:
            return
        perfil, samba = self.opcion.get(), self.samba.get()
        if self.centro:
            mensaje = "¿Autorizás preparar o retomar esta aula aislada, incluidas las descargas, configuración y parada temporal para el respaldo?"
            if not messagebox.askyesno(
                "Autorizar instalación del aula", mensaje, default="no", parent=self.root
            ):
                return
            self.trabajar("listo", lambda: provisionar(self.notificar, self.dialogo, self, samba))
        else:
            self.trabajar(
                ("samba" if samba else "aula") if perfil in PERFILES[2:] else "listo",
                lambda: base(perfil, self.notificar),
            )

    def cerrar(self):
        if self.ocupado:
            messagebox.showinfo(
                "Preparación en curso",
                "Esperá a que termine el paso en curso. Si se interrumpe, volvé a abrir Asistente.cmd desde esta carpeta.",
                parent=self.root,
            )
        else:
            self.root.destroy()

    def notificar(self, texto):
        self.cola.put(("info", texto))

    def dialogo(self, fn, *args):
        done = threading.Event()
        respuesta = []
        self.cola.put(("dialogo", (fn, args, done, respuesta)))
        done.wait()
        if not respuesta:
            raise host.Pausa("No se pudo abrir el diálogo. Reintentá con el escritorio activo.")
        return respuesta.pop()

    def trabajar(self, accion, tarea):
        self.ocupado = True
        for item in [*self.controles, self.boton]:
            item.configure(state="disabled")
        self.barra.start(15)

        def worker():
            try:
                self.cola.put((accion, tarea()))
            except host.Pausa as exc:
                self.cola.put(("pausa", str(exc)))
            except (Exception, SystemExit):
                self.cola.put(
                    (
                        "pausa",
                        "La preparación se interrumpió. Se conservaron los datos. Comprobá la instalación y reintentá desde esta misma carpeta.",
                    )
                )

        threading.Thread(target=worker, daemon=True).start()

    def linea(self, texto):
        self.log.configure(state="normal")
        self.log.insert("end", texto + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def recibir(self):
        while not self.cola.empty():
            accion, dato = self.cola.get_nowait()
            if accion == "dialogo":
                fn, args, event, out = dato
                try:
                    out.append(fn(*args))
                except Exception:
                    pass
                finally:
                    event.set()
                continue
            if accion == "info":
                self.linea(dato)
                continue
            self.ocupado = False
            self.barra.stop()
            if accion in ("aula", "samba"):
                self.salida = 22 if accion == "samba" else 21
                self.root.destroy()
                return
            if accion == "listo":
                self.linea("Preparación terminada. Abrí SOC-L.cmd y elegí tu recorrido.")
                self.boton.configure(text="Abrir SOC-L", command=self.abrir, state="normal")
                continue
            if accion == "equipo":
                self.estado.set(dato)
                if ESTADO.exists():
                    self.linea(
                        "Se detectó una preparación anterior. Se comprobará su titularidad antes de continuar."
                    )
            else:
                self.linea("En pausa · " + dato)
                self.boton.configure(text="Reintentar")
            for item in [*self.controles, self.boton]:
                item.configure(state="normal")
            self.actualizar()
        self.root.after(80, self.recibir)

    def abrir(self):
        subprocess.Popen(
            [host.SYSTEM / "cmd.exe", "/d", "/c", r".\SOC-L.cmd"],
            cwd=ROOT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        self.cerrar()


def main(args):
    if (
        args not in ([], ["--centro"], ["--directorio"])
        or Path.cwd() != ROOT
        or not requisitos.writable()
    ):
        return 2
    root = tk.Tk()
    ventana = Asistente(root, bool(args), args == ["--directorio"])
    root.mainloop()
    return ventana.salida


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
