"""Aula de tierra desechable. El único Linux admisible es SOCL-Lab."""

import hashlib
import json
import os
import queue
import secrets
import shutil
import subprocess
import threading
from contextlib import contextmanager
from pathlib import Path

from integraciones.continuidad import linux, paquete
from integraciones.continuidad.custodia import ROOT, private
from integraciones.laboratorio.linux import WSL
from socl.ubicacion import en_unidad_local

HERE = Path(__file__).resolve().parent
BASE = ROOT / ".local/etapa6/tierra"
BASE7 = ROOT / ".local/etapa7/tierra"
BASE8 = ROOT / ".local/etapa8/tierra"
AGENT = "wazuh-agent_4.14.11-1_amd64.deb"
URL = "https://packages.wazuh.com/4.x/apt/pool/main/w/wazuh-agent/" + AGENT
SHA = (
    "be316bf792cf03c5af52d82b989d73771c47d3aab3e847bd97d5bfe65903fb3d"
    "510d5959348d69a3d23ab8e648161c716dd07e1d261856538315918e8e370ca6"
)


def safe(path):
    if (
        not en_unidad_local(path)
        or not (
            path.is_relative_to(BASE) or path.is_relative_to(BASE7) or path.is_relative_to(BASE8)
        )
        or path.resolve() != path
        or path.is_symlink()
        or path.is_junction()
        or (path.is_file() and path.stat().st_nlink != 1)
    ):
        raise ValueError("Ruta de aula fuera de la unidad local o enlazada.")
    return path


def agent():
    folder = private(safe(BASE / "paquetes"))
    deb = safe(folder / AGENT)
    if not deb.exists():
        partial = safe(folder / (AGENT + "." + secrets.token_hex(8) + ".part"))
        try:
            # Schannel completa la cadena con el almacén de Windows. El propio proceso
            # crea el archivo en la carpeta privada para que herede los permisos del aula.
            curl = Path(os.environ["SystemRoot"]) / "System32" / "curl.exe"
            with partial.open("xb") as dst:
                subprocess.run(
                    [
                        curl,
                        "-q",
                        "--proto",
                        "=https",
                        "--fail",
                        "--silent",
                        "--show-error",
                        "--location",
                        "--max-redirs",
                        "0",
                        "--retry",
                        "2",
                        "--max-time",
                        "120",
                        "--max-filesize",
                        "13673850",
                        URL,
                    ],
                    stdin=subprocess.DEVNULL,
                    stdout=dst,
                    stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    check=True,
                    timeout=380,
                )
            with partial.open("rb") as fp:
                if hashlib.file_digest(fp, "sha512").hexdigest() != SHA:
                    raise ValueError("Agente no autenticado.")
            partial.rename(deb)
        finally:
            partial.unlink(missing_ok=True)
    with deb.open("rb") as fp:
        if hashlib.file_digest(fp, "sha512").hexdigest() != SHA:
            raise ValueError("Agente incompatible con el ejercicio.")
    return deb


SHELL = r"""
set -eu
test "$(cat /etc/socl/entorno)" = SOCL-Lab-v1 && test "$(id -u)" = 0 || exit 40
umask 077
work=$(mktemp -d /var/tmp/socl-recuperar.XXXXXXXX)
clean() {
    [[ "$work" == /var/tmp/socl-recuperar.???????? && ! -L "$work" ]] || exit 45
    rm -rf --one-file-system -- "$work"
}
trap clean EXIT
timeout --kill-after=5s 3900s unshare --mount --propagation private --net --pid \
    --ipc --uts --fork --kill-child=KILL --mount-proc \
    /usr/bin/python3 -IBu -c "$1" "$work"
"""

BOOT = """
import json,sys,shutil,hashlib,os,types
from pathlib import Path
work=Path(sys.argv[1])
assert os.getpid()==1 and os.geteuid()==0 and work.parent==Path('/var/tmp') and work.name.startswith('socl-recuperar.')
inp=sys.stdin.buffer
params=json.loads(inp.readline(480000))
for k in ('deb','copy'):
    count,digest=params[k]
    h=hashlib.sha512() if k=='deb' else hashlib.sha256()
    with (work/k).open('xb') as f:
        while count>0:
            b=inp.read(min(1<<20,count))
            assert b
            f.write(b)
            count-=len(b)
            h.update(b)
    assert h.hexdigest()==digest
engine=types.ModuleType("continuidad_privada")
sys.modules["continuidad_privada"]=engine
namespace=vars(engine)
exec(params['engine'],namespace)
outer=sys.stdin
def preload(source,target,readonly=True):
    if str(source)=='/usr':
        shutil.move(work/'deb',work/'sistema'/'agente.deb')
    original_mount(source,target,readonly)
original_mount=namespace['mount']
namespace['mount']=preload
try:
    with (work/'copy').open('rb') as tar:
        sys.stdin=tar
        if params.get('arranque'):
            if params['cyber'] is not False or not params['nativa'] or not params['recepcion']:
                raise ValueError("Perfil")
            startup=types.ModuleType("linux_arranque")
            sys.modules["linux_arranque"]=startup
            exec(params["arranque"],vars(startup))
            startup.aislar(engine,work)
        else:
            namespace['isolate'](work)
    namespace['mount']=original_mount
    sys.stdin=outer
    if params['recepcion']:
        lab=types.ModuleType("aula_privada")
        sys.modules["aula_privada"]=lab
        lab.RECEPCION=True
        lab.PROFESIONAL=bool(params["nativa"])
        lab.CYBER=params["cyber"]
        exec(params['guest'],vars(lab))
        if lab.PROFESIONAL:
            for name in ("linux_proxy","linux_zabbix","linux_forense"):
                if params.get(name):
                    module=types.ModuleType(name)
                    sys.modules[name]=module
                    exec(params[name],vars(module))
            aux=types.ModuleType("nativa")
            sys.modules["nativa"]=aux
            exec(params["nativa"],vars(aux))
            if lab.CYBER:
                aux.SOURCE=params["panel"]
        exec(params['recepcion'],{'__name__':'__main__'})
    else:
        exec(params['guest'],{'__name__':'__main__'})
except Exception as e:
    import traceback
    where=[frame.lineno for frame in traceback.extract_tb(e.__traceback__) if frame.filename=='<string>']
    print(json.dumps({'fatal':namespace.get('stage','aislamiento'),'kind':type(e).__name__+str(where)}),flush=True)
    sys.exit(1)
"""


class Channel:
    def __init__(self, process):
        self.p = process
        self.lock = threading.Lock()
        self.ended = False
        self.q = queue.Queue(32)

        def read():
            for line in process.stdout:
                try:
                    self.q.put(json.loads(line), timeout=2)
                except (ValueError, queue.Full):
                    break
            self.q.put({"fatal": "canal cerrado"})

        threading.Thread(target=read, daemon=True).start()

    def reply(self, timeout):
        try:
            result = self.q.get(timeout=timeout)
        except queue.Empty:
            raise TimeoutError("Venció la espera de la copia Linux.") from None
        if result.get("fatal"):
            raise RuntimeError(
                f"Aula Linux detenida en {result['fatal']} ({result.get('kind', 'salida')})."
            )
        if result.get("error") and "phase" not in result:
            if result["error"] == "PermissionError":
                raise PermissionError("Acceso denegado en la copia.")
            raise RuntimeError("Rechazo en aula Linux: " + result["error"])
        return result

    def call(self, action, *, timeout=60, **params):
        with self.lock:
            if self.ended:
                raise RuntimeError("Canal de aula cerrado.")
            self.p.stdin.write((json.dumps({"action": action, **params}) + "\n").encode())
            self.p.stdin.flush()
            try:
                return self.reply(timeout)
            except TimeoutError:
                self.ended = True
                raise


@contextmanager
def aula(copia, *, recepcion=False, profesional=False, cyber=True):
    if WSL != ["wsl.exe", "-d", "SOCL-Lab", "-u", "root", "--cd", "/", "--exec"]:
        raise ValueError("Distribución no permitida.")
    private(safe(BASE))
    deb = agent() if not profesional or cyber else None
    with paquete.temp() as tmp:
        source = tmp / "soporte"
        meta = paquete.open_backup(paquete.named("copias", copia), source)
        copy = linux._path(source / "linux.tar.gz")
        signature = meta["files"]["linux.tar.gz"]["sha256"]
        with copy.open("rb") as fp:
            if linux._sha(fp) != signature:
                raise ValueError("Linux sin verificar.")
            guest = (HERE / "linux_aula.py").read_text("utf8")
            command = SHELL
            if recepcion:
                # La vida del segmento queda ligada a su canal anónimo y al proceso principal.
                command = command.replace("timeout --kill-after=5s 3900s ", "")
            args = {
                "deb": [deb.stat().st_size, SHA] if deb else [0, hashlib.sha512(b"").hexdigest()],
                "cyber": bool(cyber or not profesional),
                "nativa": (HERE / "linux_nativa.py").read_text("utf8") if profesional else None,
                **{
                    name: (HERE / (name + ".py")).read_text("utf8")
                    for name in ("linux_proxy", "linux_zabbix", "linux_forense")
                    if profesional and (HERE / (name + ".py")).is_file()
                },
                "arranque": (HERE / "linux_arranque.py").read_text("utf8")
                if profesional and recepcion and not cyber
                else None,
                "panel": (HERE / "linux_wazuh.py").read_text("utf8")
                if profesional and cyber
                else None,
                "copy": [copy.stat().st_size, signature],
                "engine": (linux.HERE / "linux_prueba.py").read_text("utf8"),
                "guest": guest,
                "recepcion": (HERE / "linux_recepcion.py").read_text("utf8") if recepcion else None,
            }
            p = subprocess.Popen(
                [*WSL, "bash", "-ec", command, "aula", BOOT],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            try:
                channel = Channel(p)
                p.stdin.write((json.dumps(args) + "\n").encode())
                if deb:
                    with deb.open("rb") as payload:
                        shutil.copyfileobj(payload, p.stdin, 1 << 20)
                shutil.copyfileobj(fp, p.stdin, 1 << 20)
                p.stdin.flush()
                channel.info = channel.reply(250)
                yield channel
            finally:
                if p.poll() is None:
                    p.stdin.close()
                try:
                    p.wait(timeout=90)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
                    raise
                finally:
                    p.stdout.close()
            if p.returncode != 0:
                raise RuntimeError("No se confirmó el cierre normal del aula Linux.")
