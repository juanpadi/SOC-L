"""Montaje local de capítulos de práctica grabados por scripts.entrada9 --tutorial."""

import argparse
import json
import os
import re
import shutil
import subprocess
import textwrap
import wave

from socl.ubicacion import RAIZ, en_unidad_local

SPEECH = r"""
$ErrorActionPreference = 'Stop'
$speaker = New-Object -ComObject SAPI.SpVoice
$voices = $speaker.GetVoices('Language=80a','')
if ($voices.Count -eq 0) {throw 'Hace falta voz local en castellano de México'}
$speaker.Voice = $voices.Item(0)
$speaker.Rate = 1
$index = 0
foreach($cue in (Get-Content -LiteralPath $env:SOC_L_GUIA -Encoding UTF8 -Raw | ConvertFrom-Json).rows) {
    $file = New-Object -ComObject SAPI.SpFileStream
    $file.Open((Join-Path -Path (Get-Location) -ChildPath ("voz"+$index+".wav")), 3)
    $speaker.AudioOutputStream=$file
    [void]$speaker.Speak($cue.message.Replace("SOC-L","ese o ce ele").Replace("Hub","jab"))
    $file.Close()
    $index++
}
"""


def stamp(ms):
    return f"00:{ms // 60000:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"


def source(parent, name):
    video = parent / name
    if (
        not re.fullmatch(r"(?:page@)?[a-f0-9]{32}\.webm", video.name)
        or video.parent != parent
        or video.resolve() != video
        or not video.is_file()
    ):
        raise ValueError("Sólo se admite una grabación local de la práctica.")
    return str(video)


def footage(parent, data, args, filters):
    """Concatenar las pestañas a velocidad real o usar un único video."""
    if "cuts" not in data:
        args.extend(["-i", source(parent, data["name"])])
        return 1, "0:v"
    cuts = data["cuts"]
    if len(cuts) != 5:
        raise ValueError("Faltan tramos de la primera misión.")
    for j, cut in enumerate(cuts):
        if not 0 <= cut["offset"] < 240000 or not 0 < cut["ms"] <= 240000:
            raise ValueError("Tiempos de captura inválidos.")
        start, duration = cut["offset"] / 1000, cut["ms"] / 1000
        args.extend(["-ss", str(start), "-t", str(duration), "-i", source(parent, cut["name"])])
        # Al cerrar cada pestaña el último fotograma puede quedar entre dos marcas.
        filters.append(
            f"[{j}:v]setpts=PTS-STARTPTS,fps=25,tpad=stop_mode=clone:stop_duration=1,"
            f"trim=duration={duration}[clip{j}]"
        )
    count = len(cuts)
    labels = "".join(f"[clip{j}]" for j in range(count))
    filters.append(
        f"{labels}concat=n={count}:v=1:a=0,tpad=stop_mode=clone:stop_duration=1[assembled]"
    )
    return count, "[assembled]"


def encode(parent, i, title):
    cues = parent / f"guion{i}.json"
    data = json.loads(cues.read_text("utf8"))
    args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin"]
    filters = []
    count, picture = footage(parent, data, args, filters)
    out = parent / title
    out.mkdir(exist_ok=False)
    subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", SPEECH],
        env={**os.environ, "SOC_L_GUIA": str(cues)},
        cwd=out,
        check=True,
        timeout=70,
    )
    subs = ["WEBVTT\n"]
    heading = {
        "03-Primera-mision": "03 Primera misión",
        "04-Investigacion-y-recuperacion": "04 Investigación y recuperación",
    }.get(title, title.replace("-", " "))
    script = ["# SOC-L · " + heading]
    for index, row in enumerate(data["rows"]):
        voice = f"voz{index}.wav"
        with wave.open(str(out / voice)) as f:
            ms = int(1000 * f.getnframes() / f.getframerate())
        if ms > row["ms"]:
            raise ValueError(f"Locución larga en {index}.")
        start = row["at"] + (60 if "cuts" in data else 350)
        args += ["-i", voice]
        filters.append(f"[{index + count}:a]adelay={start}:all=1[v{index}]")
        span = max(ms, row["ms"] - 160) if "cuts" in data else row["ms"] - 300
        subs.append(
            f"{stamp(start)} --> {stamp(start + span)}\n" + textwrap.fill(row["message"], 49) + "\n"
        )
        script.append(f"**{stamp(start)}**  {row['message']}")
    (out / "lectura.vtt").write_text("\n".join(subs), encoding="utf8", newline="\n")
    (out / "transcripcion.md").write_text("\n\n".join(script) + "\n", encoding="utf8")
    n = len(data["rows"])
    filters.append("".join(f"[v{j}]" for j in range(n)) + f"amix=inputs={n}:normalize=0,apad[a]")
    last = data["rows"][-1]
    args += [
        "-i",
        "lectura.vtt",
        "-filter_complex",
        ";".join(filters),
        "-map",
        picture,
        "-map",
        "[a]",
        "-map",
        f"{n + count}:s",
        "-t",
        str((last["at"] + last["ms"] + 300) / 1000),
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "96k",
        "-c:s",
        "mov_text",
        "-metadata:s:s:0",
        "language=spa",
        "-disposition:s:0",
        "default",
        "-metadata:s:a:0",
        "language=spa",
        "-movflags",
        "+faststart",
        title + ".mp4",
    ]
    subprocess.run(args, cwd=out, check=True, timeout=180)
    streams = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", title + ".mp4"], cwd=out
        )
    )["streams"]
    if [s["codec_type"] for s in streams] != ["video", "audio", "subtitle"] or min(
        float(s["duration"]) for s in streams
    ) < last["at"] / 1000:
        raise RuntimeError("Revisar duración del montaje.")
    if "cuts" in data:
        text = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-i",
                title + ".mp4",
                "-map",
                "0:s:0",
                "-f",
                "webvtt",
                "-",
            ],
            cwd=out,
            timeout=30,
        ).decode("utf8")
        if text.count("-->") != n or any(
            float(s["duration"]) < (last["at"] + last["ms"] - 200) / 1000 for s in streams
        ):
            raise RuntimeError("Revisar la pista de subtítulos o el cierre del video.")
    print(title, [(s["codec_name"], s["duration"]) for s in streams])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("carpeta")
    parser.add_argument("--mision", action="store_true", help="Montar sólo la primera misión")
    args = parser.parse_args()
    folder = args.carpeta
    parent = RAIZ / ".local/etapa9" / folder
    if not (
        re.fullmatch("[a-zA-Z0-9]+", folder)
        and en_unidad_local(parent)
        and parent.resolve() == parent
        and shutil.which("ffmpeg")
        and shutil.which("ffprobe")
    ):
        raise ValueError("Usá una carpeta de ensayo existente y FFmpeg local.")
    if args.mision:
        encode(parent, 2, "03-Primera-mision")
    else:
        encode(parent, 0, "01-Academia")
        encode(parent, 1, "02-Meridiano")


if __name__ == "__main__":
    main()
