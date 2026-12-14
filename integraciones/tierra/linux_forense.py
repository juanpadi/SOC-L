"""Catálogo compartido con el puesto. Console se instancia sólo dentro de la copia Linux."""

import hashlib
import json
import os
import re
import shutil
import time
from datetime import UTC, datetime

FILE = "/srv/estacion/presentacion.txt"
BASE = "/referencia/presentacion.txt"
COPY = "/evidencia/presentacion.txt"
AUDIT = "/var/log/administracion.log"
PRESERVE = f"cp {FILE} {COPY}"
RESTORE = f"cp {BASE} {FILE}"
SERVICE = (
    "cp /referencia/estacion.conf /etc/estacion.conf",
    "ed -s /etc/estacion.conf",
    "nginx -t -c /etc/estacion.conf",
    "nginx -c /etc/estacion.conf",
)
EDIT = SERVICE[1]
SYSTEM = (
    "id",
    "cat /proc/self/status",
    "ps -C nginx -o pid,user,stat,comm",
    "top -b -n 1 -u www-data",
    "ss -ltn",
    "ip -brief address",
    "ip route",
    "curl -fsS --max-time 2 http://192.0.2.2:18120/ready",
    "ls -l /etc",
    "ls -l /var/log",
    "cat /etc/estacion.conf",
    "stat /etc/estacion.conf",
    "tail -n 12 /var/log/estacion.log",
    "diff -u /referencia/estacion.conf /etc/estacion.conf",
    "sha256sum /referencia/estacion.conf /etc/estacion.conf",
    "grep -n client_max_body_size /etc/estacion.conf",
)
FILES = (
    "ls -l /srv/estacion",
    "find /srv/estacion -type f -print",
    f"cat {FILE}",
    f"stat {FILE}",
    f"grep -n TCS_BAT_A {FILE}",
    f"cat {BASE}",
    f"diff -u {BASE} {FILE}",
    f"sha256sum {BASE} {FILE}",
    f"sha256sum {FILE}",
    f"tail -n 20 {AUDIT}",
    f"grep 550 {AUDIT}",
    f"cat {COPY}",
    f"stat {COPY}",
    f"sha256sum {COPY}",
    f"sha256sum {COPY} {FILE}",
)
CHANGES = (PRESERVE, RESTORE, *SERVICE)


def digest(value):
    return hashlib.sha256(value).hexdigest()


class Console:
    def __init__(self, native):
        import nativa as guest

        self.n = guest
        self.task = native
        self.saved = None
        self.events = []
        self.archive = guest.ROOT / COPY[1:]
        self.reference = guest.ROOT / BASE[1:]
        self.log = guest.ROOT / AUDIT[1:]
        terminal = guest.ROOT / "usr/share/terminfo/d/dumb"
        terminal.parent.mkdir(parents=True)
        shutil.copyfile("/usr/share/terminfo/d/dumb", terminal)
        terminal.chmod(0o444)
        self.log.touch(mode=0o444, exist_ok=False)
        self.reference.write_bytes(guest.GOOD)
        self.reference.chmod(0o444)
        self.archive.parent.mkdir()
        os.chown(self.archive.parent, 65532, 65532)
        self.archive.parent.chmod(0o700)
        live = guest.ROOT / FILE[1:]
        live.parent.mkdir(parents=True)
        live.touch()
        os.chown(guest.SCREEN, 65532, 65532)
        guest.SCREEN.chmod(0o644)
        guest.iso.mount(guest.SCREEN, live, readonly=False)
        self.inode = guest.SCREEN.stat().st_ino
        self.require(live.samefile(guest.SCREEN))
        self.require(self.read() == guest.GOOD)
        self.audit("apertura", sha256=digest(guest.GOOD))

    def require(self, value):
        if not value:
            raise PermissionError("Recurso no autorizado para esta terminal.")

    def audit(self, operation, **data):
        # Sólo datos de la práctica. Las entradas de texto del expediente nunca llegan a Linux.
        record = dict(at=datetime.now(UTC).isoformat(), operation=operation, **data)
        with self.log.open("a", encoding="utf8") as out:
            out.write(json.dumps(record, ensure_ascii=True, separators=(",", ":")) + "\n")

    def read(self):
        target = self.n.SCREEN
        st = target.lstat()
        self.require(
            not target.is_symlink()
            and target.is_file()
            and st.st_nlink == 1
            and st.st_ino == self.inode
            and st.st_size <= 256
        )
        value = target.read_bytes()
        self.require(value in (self.n.GOOD, self.n.DIFFERENT, self.n.REVISION))
        return value

    def source(self):
        # El origen se decide leyendo el archivo montado, sin consultar el nombre del caso.
        fields = dict(line.split("=", 1) for line in self.read().decode("ascii").splitlines())
        return fields["TCS_BAT_A"]

    def observe(self, report):
        item = {k: report[k] for k in ("evento", "hora", "regla", "sha256")}
        self.events.append(item)
        self.audit("FIM", **item)

    def _capture(self, actor):
        value = self.read()
        self.require(
            value != self.n.GOOD and not self.archive.exists() and not self.archive.is_symlink()
        )
        st = self.n.SCREEN.stat()
        result = self.n.run(self.task.lab, PRESERVE.split())
        self.require(
            result["code"] == 0 and self.archive.read_bytes() == value and self.read() == value
        )
        self.archive.chmod(0o444)
        os.chown(self.archive, 0, 0)
        self.archive.parent.chmod(0o555)
        os.chown(self.archive.parent, 0, 0)
        self.saved = dict(
            sha256=digest(value),
            content=value.decode("ascii"),
            at=time.time_ns() // 1_000_000,
            by=actor,
            metadata=dict(
                uid=st.st_uid,
                gid=st.st_gid,
                mode=oct(st.st_mode & 0o777),
                modified_ns=str(st.st_mtime_ns),
                changed_ns=str(st.st_ctime_ns),
                inode=st.st_ino,
                bytes=st.st_size,
                copy=COPY,
            ),
        )
        self.audit("preservar", by=actor, pid=result["pid"], sha256=digest(value))
        return result

    def change(self, operation, actor="asistida"):
        n = self.n
        current = self.read()
        self.require(operation in ("alterar", "documentar", "restaurar"))
        if operation == "restaurar":
            if current == n.GOOD:
                # Una repetición tras esperar FIM no debe crear otra modificación.
                self.require(self.saved is not None)
                return dict(code=0, output="El contenido coincide. Comprobá el evento posterior.")
            if self.saved is None:
                self._capture(actor)
            self.require(
                self.saved["sha256"] == digest(current) == digest(self.archive.read_bytes())
            )
            self.require(self.reference.read_bytes() == n.GOOD)
        else:
            self.require(current == n.GOOD and self.saved is None)
        self.task.screen_time = time.time()
        self.task.latest = None
        if operation == "restaurar":
            result = n.run(self.task.lab, RESTORE.split())
            self.require(result["code"] == 0 and self.read() == n.GOOD)
            self.audit("restaurar", by=actor, pid=result["pid"], sha256=digest(n.GOOD))
            return result
        n.SCREEN.write_bytes(n.DIFFERENT if operation == "alterar" else n.REVISION)

    def execute(self, data):
        cmd = data.get("command")
        actor = data.get("actor")
        self.require(isinstance(actor, str) and re.fullmatch("[a-z0-9-]{1,48}", actor))
        self.require(cmd in (*SYSTEM, *FILES, *CHANGES))
        self.require(cmd not in CHANGES or data.get("confirm") is True)
        self.require(cmd == EDIT or data.get("edit") is None)
        if cmd == PRESERVE:
            result = self._capture(actor)
        elif cmd == RESTORE:
            self.require(self.saved is not None)
            result = self.change("restaurar", actor)
        elif cmd in self.n.COMMANDS:

            def status():
                health = self.task.lab.inspect()
                return (
                    ("HTTP activo" if health["http"] else "HTTP sin respuesta")
                    + " · "
                    + digest(self.n.CONFIG.read_bytes())
                )

            before = status() if cmd in SERVICE else None
            result = self.task.native(cmd, data.get("edit"))
            if before:
                result.update(before=before, after=status())
        else:
            if cmd in FILES:
                self.read()
            result = self.n.run(self.task.lab, cmd.split())
        self.audit("terminal", by=actor, command=cmd, code=result["code"], pid=result.get("pid"))
        return dict(result, artifact=self.saved, events=self.events[-4:])
