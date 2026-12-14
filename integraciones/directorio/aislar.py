"""Punto de entrada de PID 1. El entorno y la red del Linux de SOCL quedan fuera."""

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import zipfile
from pathlib import Path


def check(value):
    if not value:
        raise RuntimeError("Entorno incompatible.")


def run(*args):
    subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=120)


def extract(root):
    stream = sys.stdin.buffer
    plan = json.loads(stream.readline(200000))
    (root / "directorio.py").write_text(plan["source"])
    for i, (length, digest) in enumerate(plan["files"]):
        path = root / "carga"
        sha = hashlib.sha256()
        with path.open("xb") as f:
            while length:
                data = stream.read(min(length, 1 << 20))
                check(data)
                sha.update(data)
                f.write(data)
                length -= len(data)
        check(sha.hexdigest() == digest)
        if i == 0:
            run("tar", "-xzpf", path, "--numeric-owner", "-C", root)
            check((root / "etc/os-release").read_text().find('VERSION_ID="24.04"') >= 0)
        elif i == 1:
            with zipfile.ZipFile(path) as archive:
                for member in archive.namelist():
                    check(member.startswith("keycloak-26.8.2/") and ".." not in Path(member).parts)
                archive.extractall(root / "srv")
        else:
            run("dpkg-deb", "--extract", path, root)
        path.unlink()


def main():
    work = Path(sys.argv[1])
    check(work.parent == Path("/var/tmp") and work.name.startswith("socl-ad."))
    check(
        os.getpid() == 1
        and os.geteuid() == 0
        and Path("/etc/socl/entorno").read_text().strip() == "SOCL-Lab-v1"
    )
    check(socket.if_nameindex() == [(1, "lo")] and not any(Path("/mnt").glob("[a-z]/Repositorios")))
    check(shutil.disk_usage(work).free > 5 * (1 << 30))
    check(
        int(
            next(
                s
                for s in Path("/proc/meminfo").read_text().splitlines()
                if s.startswith("MemAvailable:")
            ).split()[1]
        )
        >= 2_000_000
    )
    socket.sethostname("dc1")
    run("ip", "link", "set", "lo", "up")
    run("ip", "addr", "add", "192.0.2.12/32", "dev", "lo")
    os.umask(0o022)
    root = work / "raiz"
    root.mkdir()
    extract(root)
    run("mount", "--bind", root, root)
    for name in ("dev", "dev/shm", "proc", "run", "tmp", "var/tmp"):
        (root / name).mkdir(parents=True, exist_ok=True)
    for name in ("dev/shm", "tmp", "var/tmp"):
        (root / name).chmod(0o1777)
    run("mount", "-t", "proc", "-o", "ro,nodev,nosuid,noexec", "proc", root / "proc")
    for name in ("null", "zero", "urandom", "random", "full", "tty"):
        target = root / "dev" / name
        target.touch()
        run("mount", "--bind", "/dev/" + name, target)
    for name in ("etc/resolv.conf", "etc/hosts", "etc/hostname"):
        (root / name).unlink(missing_ok=True)
    (root / "etc/hosts").write_text(
        "127.0.0.1 localhost sso.id.socl.test\n::1 localhost\n192.0.2.12 dc1.id.socl.test dc1\n"
    )
    (root / "etc/resolv.conf").write_text("nameserver 192.0.2.12\noptions attempts:1 timeout:1\n")
    (root / "etc/hostname").write_text("dc1\n")
    os.chroot(root)
    os.chdir("/")
    os.execve(
        "/usr/bin/python3",
        ["python3", "-IBu", "/directorio.py"],
        dict(PATH="/usr/sbin:/usr/bin:/sbin:/bin", HOME="/root", LANG="C.UTF-8", TZ="UTC"),
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(json.dumps(dict(error="raíz privada", kind=type(e).__name__)), flush=True)
        sys.exit(1)
