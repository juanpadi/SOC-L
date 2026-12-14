"""Dos muestras espaciadas de CPU, memoria y disco del entorno activo."""

import ctypes
import json
import os
import shutil
import subprocess
import time
from datetime import UTC, datetime

from integraciones.yamcs import servidor

from .linux import BASE, WSL, check_guest
from .puente import STATUS

UNITS = [
    "wazuh-indexer",
    "wazuh-manager",
    "filebeat",
    "wazuh-dashboard",
    "zabbix-server",
    "zabbix-agent",
    "postgresql@16-main",
    "nginx",
    "php8.3-fpm",
    "socl-monitor",
    "socl-zabbix",
]
MIB = 2**20
GIB = 2**30


def gib(n):
    return round(n / GIB, 3)


def memory():
    values = (ctypes.c_ulonglong * 8)()
    values[0] = ctypes.sizeof(values)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(values)):
        raise ctypes.WinError()
    return {"total_gib": gib(values[1]), "available_gib": gib(values[2])}


def system_cpu():
    values = [ctypes.c_ulonglong() for _ in range(3)]
    if not ctypes.windll.kernel32.GetSystemTimes(*[ctypes.byref(v) for v in values]):
        raise ctypes.WinError()
    idle, kernel, user = [v.value for v in values]
    return idle, kernel + user


def guest(*command):
    return subprocess.check_output([*WSL, *command], timeout=40).decode().strip()


def linux():
    doc = {}
    text = guest("systemctl", "show", "-p", "MemoryCurrent,CPUUsageNSec,Id,ActiveState", *UNITS)
    for group in text.split("\n\n"):
        data = dict(line.split("=", 1) for line in group.splitlines())
        unit = data["Id"].removesuffix(".service")
        if data["ActiveState"] != "active":
            raise RuntimeError(f"Servicio inactivo durante el ensayo de carga: {unit}")
        doc[unit] = dict(
            mib=round(int(data["MemoryCurrent"]) / MIB, 1), cpu=int(data["CPUUsageNSec"])
        )
    return doc


def windows():
    # Selección por PID de Yamcs y ruta de la ejecución. No se exportan líneas de proceso.
    yamcs = servidor.pid()
    if not yamcs:
        raise RuntimeError("Falta Yamcs.")
    query = r"""
    $list = Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='vmmemWSL' OR ProcessId=YAMCS_PID"
    $controllers = @($list | Where-Object { $_.CommandLine -match 'ensayo_centro|integraciones\.laboratorio\.procesos socl| -m socl ' } | ForEach-Object { $_.ProcessId })
    $items = foreach ($p in $list) {
      if ($p.Name -eq 'vmmemWSL') { $group = 'WSL' }
      elseif ($p.ProcessId -eq YAMCS_PID) { $group = 'Yamcs' }
      elseif (($p.ProcessId -in $controllers) -or ($p.ParentProcessId -in $controllers)) { $group = 'SOCL' }
      elseif ($p.CommandLine -match 'integraciones\.laboratorio\.procesos') {
          $group = 'puente'
      } else { continue }
      [pscustomobject]@{group=$group; id=$p.ProcessId; bytes=[int64]$p.WorkingSetSize; cpu=[int64]$p.KernelModeTime+[int64]$p.UserModeTime}
    }
    ConvertTo-Json -Compress -InputObject @($items)
    """
    return json.loads(
        subprocess.check_output(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                query.replace("YAMCS_PID", str(yamcs)),
            ],
            timeout=25,
        )
    )


def snapshot():
    info = json.loads(STATUS.read_bytes())
    if time.time() - info.get("producer_at", 0) / 1000 > 30 or not info.get("delivered"):
        raise RuntimeError("Se necesita una misión activa con entrega confirmada.")
    return dict(
        mono=time.monotonic(),
        host=system_cpu(),
        ram=memory(),
        seq=info["sample_seq"],
        tm=info["tm_total"],
        linux=linux(),
        windows=windows(),
    )


def measure():
    check_guest()
    first = snapshot()
    time.sleep(30)
    last = snapshot()
    seconds = last["mono"] - first["mono"]
    cores = os.cpu_count()
    if first["seq"] >= last["seq"]:
        raise RuntimeError("No avanzó el observador.")
    units = {}
    for name, data in last["linux"].items():
        delta = data["cpu"] - first["linux"][name]["cpu"]
        if delta < 0:
            raise RuntimeError("Se reinició un servicio mientras se medía.")
        units[name] = dict(
            memory_mib=data["mib"], cpu_pct=round(100 * delta / (1e9 * cores * seconds), 3)
        )
    groups = {}
    previous = {x["id"]: x["cpu"] for x in first["windows"]}
    for item in last["windows"]:
        group = groups.setdefault(item["group"], {"memory_mib": 0, "cpu_pct": 0})
        group["memory_mib"] += round(item["bytes"] / MIB, 1)
        delta = item["cpu"] - previous.get(item["id"], item["cpu"])
        group["cpu_pct"] += round(100 * delta / (1e7 * cores * seconds), 3)
    for name, group in groups.items():
        group["memory_mib"] = round(group["memory_mib"], 1)
        group["cpu_pct"] = None if name == "WSL" else round(group["cpu_pct"], 3)
    idle, total = [b - a for a, b in zip(first["host"], last["host"], strict=True)]
    space = guest(
        "du",
        "-sB1",
        "/var/lib/wazuh-indexer",
        "/var/ossec",
        "/var/lib/postgresql",
        "/var/lib/filebeat",
    )
    disk = {row.split()[1]: gib(int(row.split()[0])) for row in space.splitlines()}
    disk["vhdx"] = gib((BASE / "linux" / "ext4.vhdx").stat().st_size)
    disk["yamcs"] = gib(sum(f.stat().st_size for f in servidor.BASE.rglob("*") if f.is_file()))
    disk["free_g"] = gib(shutil.disk_usage(BASE).free)
    result = dict(
        utc=datetime.now(UTC).isoformat(),
        interval_s=round(seconds, 2),
        logical_cores=cores,
        host_busy_pct=round(100 * (1 - idle / total), 2),
        memory=last["ram"],
        windows=groups,
        linux=units,
        disk_gib=disk,
        samples=[first["seq"], last["seq"]],
        tm=[first["tm"], last["tm"]],
    )
    report = json.dumps(result, indent=2)
    (BASE / "recursos.json").write_text(report + "\n", encoding="utf-8")
    print(report)
