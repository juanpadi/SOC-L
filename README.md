# SOC-L · Space Operations & Cybersecurity Lab

[Español](README.es.md) · [Installation](docs/publicacion/instalacion.md) · [Tutorial](docs/publicacion/tutorial.md) · [Contributing](CONTRIBUTING.md)

**Can you prove that an image made it from orbit to the ground intact?** Follow ÑANDÚ-1 from a predicted pass to the final handover. SOC-L is a free, independent educational experiment for students, instructors and practitioners in space operations, software and defensive security.

![Meridiano showing a simulated orbit, spacecraft systems and the actual thermal trend of a training run](docs/etapa9/capturas/meridiano.png)

SOC-L aims to make spacecraft operations, ground segment engineering and defensive cybersecurity training accessible, from a synthetic spacecraft to investigations with real classroom tools.

The spacecraft, radio link and stations are simulated locally. The software services are real and need an isolated, authorized computer. SOC-L has no radio interface, flight validation, certification or affiliation with the organizations behind the tools.

## Choose a starting point

| Track | What you can do | What you need |
| --- | --- | --- |
| Academy | Explore 20 lessons and self-checks offline | Windows x64, a browser and Python 3.12.16 or later in the 3.12 series |
| Essential | Plan an observation, verify a PNG and hand over your shift with Meridiano and NASA Open MCT | Setup also needs pip, npm and Node.js 26.15.0 or later in the 26.x series |
| Operations | Compare packets in Yamcs, review service health in Zabbix and practice federated access | A prepared lab with WSL 2, virtualization, Java, Linux and Keycloak |
| Cyber Range | Investigate a controlled integrity alert with Wazuh and collect evidence | Operations plus a security station. Some scenarios use an isolated directory |

Only the reference Windows 11 Pro x64 host was exercised. It has 12 logical processors and 31.6 GiB usable RAM. For storage measurements, infrastructure provisioning and removal see the [installation guide](docs/publicacion/instalacion.md). A fresh Windows deployment of the professional stack still needs verification.

Open **[Asistente.cmd](Asistente.cmd)** from a fresh extraction. Start with Academy or Essential. Operations and Cyber Range are experimental and require an authorized Windows system. End-to-end Cyber Range acceptance on a clean independent system is **required before release**. See the [classroom setup guide](docs/publicacion/aprovisionamiento.md). The existing Essential setup remains available below.

## Your first image

1. Use the versioned source ZIP and `SHA256SUMS` from the same authorized release. In PowerShell run `Get-FileHash .\SOC-L-fuentes-*.zip -Algorithm SHA256` and compare all digits with the trusted reference. Extract to a new writable local folder. No Git required.
2. Double-click **Preparar.cmd**. Choose **1** for Academy (Python only) or **2** for Essential (Python and Node.js). This step uses Windows PowerShell 5.1 and `tar.exe` to download the pinned tools and verify SHA-256 before extraction. SOC-L uses these local copies first and leaves system settings unchanged. See the [installation guide](docs/publicacion/instalacion.md) if you already have compatible tools on `PATH`.
3. Open **Comprobar.cmd**. For study, open **SOC-L.cmd → Academia**. For a mission, run **Instalar.cmd**, wait for all five steps and run **Comprobar.cmd** again. Check that Essential is installed.
4. Open **SOC-L.cmd → Entrenamiento → Essential → Primera observación → Guiada**. Start the exercise, open the Hub and enter Meridiano. Keep the clock paused. Reserve acquisition at 5 seconds and downlink at 45. Release both commands and advance twice by 40 seconds.
5. Check storage after the first step and delivery after the second. Compare the PNG digest, record your evidence in **Expediente**, submit **Evaluación**, sign out and stop the exercise on the home screen.

![Academy lesson, navigation and local progress](docs/etapa9/capturas/academia.png)

The UI and detailed manuals are in Spanish. [Nine video chapters](docs/publicacion/tutorial.md) include Spanish and English captions and transcripts. Video is distributed separately through [Releases](https://github.com/juanpadi/SOC-L/releases) when available. **Chapter 7 reveals an exercise solution.**

## Review the lab

[Architecture](docs/publicacion/arquitectura.md) · [Known limitations](docs/publicacion/limitaciones.md) · [FAQ](docs/publicacion/faq.md) · [Development](docs/publicacion/desarrollo.md) · [Threat model](docs/publicacion/amenazas.md) · [Security](SECURITY.md) · [SBOM](docs/publicacion/sbom.cdx.json) · [Technical archive](docs/historial.md)

We welcome review of assumptions, teaching materials and reproducible results. Read the [contribution guide](CONTRIBUTING.md) and [conduct policy](CODE_OF_CONDUCT.md). Original code is licensed under [AGPL-3.0-only](LICENSE) and the [identified original educational texts](docs/publicacion/licencia-propuesta.md) under CC BY 4.0. [Third-party terms](THIRD_PARTY_NOTICES.md) remain applicable.
