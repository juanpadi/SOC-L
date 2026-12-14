![SOC-L Austral · Space Operations & Cybersecurity Lab](austral.svg)

[**Download for Windows x64**](https://github.com/juanpadi/SOC-L/releases/download/v0.1.0-alpha/SOC-L-fuentes-v0.1.0-alpha.zip) · [Checksums](https://github.com/juanpadi/SOC-L/releases/download/v0.1.0-alpha/SHA256SUMS) · [Release notes](https://github.com/juanpadi/SOC-L/releases/tag/v0.1.0-alpha) · [Español](../../README.md)

# From orbit to a verified image

ÑANDÚ-1 is about to pass over Córdoba. Plan an observation, schedule a downlink and prove the image arrived intact. SOC-L is a free, independent educational lab for satellite operations, ground segment engineering and defensive cybersecurity. The spacecraft, link and stations are simulated. There is no radio interface, flight certification or institutional affiliation.

![Meridiano displaying a training pass, spacecraft subsystems and thermal telemetry](../etapa9/capturas/meridiano.png)

## Install and run

The interface and detailed manuals are in Spanish. Use Windows x64, a modern browser and an internet connection for the initial downloads. Windows 11 Pro is the reference system.

1. Download the **SOC-L-fuentes** ZIP above. In PowerShell run `Get-FileHash .\SOC-L-fuentes-v0.1.0-alpha.zip -Algorithm SHA256`. Compare the full hash with the matching line in `SHA256SUMS`. Stop if they differ. GitHub's automatic source archives have different checksums.
2. Extract everything to a new writable local folder. Double-click **Asistente.cmd**. Choose **Academia** for 20 self-paced lessons or **Essential → Continuar → Abrir SOC-L** for a full mission with Meridiano and NASA Open MCT. The assistant prepares Python and, for Essential, Node.js and npm. Use **SOC-L.cmd** to reopen the lab.
3. Open **Entrenamiento → Essential → Primera observación → Guiada → Iniciar práctica → Abrir Hub → Abrir Meridiano**. Leave the clock paused.
4. In **Planificación**, select **Secuencia · adquirir y descargar**. Use product `IMG01`, acquisition at 5 seconds and downlink at 45 seconds. Choose **Validar y reservar** and release both orders. In **Misión**, advance twice by **+40 s**. Check onboard storage after the first step and PNG delivery after the second.
5. Compare the image digest, record evidence in **Expediente**, submit **Evaluación** and sign out. Stop the exercise with **Detener** on the home screen.

All roles can pause, advance or accelerate time in **Guiada** and **Individual**. Command authorization remains separate. In supervised exercises the instructor controls time.

## Classroom profiles

**Operations** adds Yamcs, Zabbix and Keycloak. **Cyber Range** adds Wazuh and security exercises. Both are experimental and require a dedicated authorized Windows environment, virtualization and WSL 2. Plan for 16 GiB RAM with 8 GiB available, six logical processors and 40 GiB free storage. The previous VM trial needed assistance with Wazuh. The fixes in this release have not completed a full unassisted installation and recovery exercise on a new VM.

[Installation](instalacion.md) · [Classroom setup](aprovisionamiento.md) · [Architecture](arquitectura.md) · [Known limitations](limitaciones.md)

## Course and community

[Download the optional course](https://github.com/juanpadi/SOC-L/releases/download/v0.1.0-alpha/SOC-L-Academy-c080c74475b2.zip) and open `SOC-L-Tutorial/Indice.html`. It contains a 56-minute silent tutorial, nine chapters, Spanish and English captions and transcripts. Chapter 7 shows a solution. Advanced demonstrations start in a prepared classroom.

[Contributing](../../CONTRIBUTING.md) · [Private security reports](../../SECURITY.md) · [Development](desarrollo.md) · [Component inventory](sbom.cdx.json)

Original code is [AGPL-3.0-only](../../LICENSE). [Identified original educational texts](licencia-propuesta.md) are CC BY 4.0. See [third-party notices](../../THIRD_PARTY_NOTICES.md) and [media credits](derechos-medios.md).
