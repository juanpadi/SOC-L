[← SOC-L Austral](README.md) · [English](docs/publicacion/english.md) · [Requisitos completos](docs/publicacion/instalacion.md)

# Tu primer pase sobre Córdoba

**Objetivo** · Tomá una imagen con ÑANDÚ-1, descargala durante el contacto y verificá su integridad. Para este ejercicio alcanza con **Essential**. No hace falta una cuenta de GitHub, una máquina virtual ni un directorio corporativo.

## Verificar la descarga

1. En [v0.1.0-alpha](https://github.com/juanpadi/SOC-L/releases/tag/v0.1.0-alpha) descargá [las fuentes](https://github.com/juanpadi/SOC-L/releases/download/v0.1.0-alpha/SOC-L-fuentes-v0.1.0-alpha.zip) y [SHA256SUMS](https://github.com/juanpadi/SOC-L/releases/download/v0.1.0-alpha/SHA256SUMS). Conservá el nombre original del ZIP.
2. Abrí PowerShell en la carpeta de descarga y ejecutá esta comprobación de integridad antes de extraer los archivos.

```powershell
Get-FileHash .\SOC-L-fuentes-v0.1.0-alpha.zip -Algorithm SHA256
```

Compará los 64 caracteres de **Hash** con la línea de `SHA256SUMS` que termina en el mismo nombre de archivo. Las mayúsculas no importan. Si difieren, detenete. Comprobá el origen de la descarga antes de ejecutar cualquier programa.

## Preparar el laboratorio

Usá **Extraer todo**, elegí una carpeta local corta con permiso de escritura y abrí **Asistente.cmd** dentro de la carpeta extraída. Necesitás conexión para las descargas iniciales. Las herramientas portátiles quedan dentro de esa instalación.

| Si querés… | Elegí | Próximo paso |
| --- | --- | --- |
| Leer y practicar conceptos | Academia | Abrí la primera lección de Fundamentos. Podés volver a estudiar sin conexión. |
| Operar la nave | Essential | Pulsá **Continuar**. Cuando termine la instalación elegí **Abrir SOC-L**. |
| Preparar un aula con servicios reales | Operations o Cyber Range | Antes de instalar, revisá la [preparación del aula](docs/publicacion/aprovisionamiento.md) y sus [límites](docs/publicacion/limitaciones.md). |

Para iniciar de nuevo abrí **SOC-L.cmd** en la misma carpeta. Evitá mover la instalación una vez preparada.

## De la órbita al archivo

1. Entrá en **Entrenamiento → Essential → Primera observación → Guiada**. Pulsá **Iniciar práctica**, después **Abrir Hub** y **Abrir Meridiano**.
2. Dejá el reloj en **Pausa**. En **Planificación** elegí **Secuencia · adquirir y descargar**. Usá producto `IMG01`, inicio `5` s, bajada `45` s y estación `AUTO`.
3. Elegí **Validar y reservar**. Revisá la cola y liberá ambas órdenes mientras la estación tenga contacto. Reservar una orden la deja pendiente de liberación.
4. Volvé a **Misión** y pulsá **+40 s**. Verificá que la imagen ocupe **48 MiB** a bordo. Pulsá **+40 s** otra vez y comprobá la entrega en tierra.
5. Compará la huella SHA-256 del PNG recibido con la esperada. Registrá el resultado en **Expediente** y entregá la práctica desde **Evaluación**.
6. Salí del Hub y elegí **Detener** desde la portada. Conservá la carpeta si querés volver al libro de misión.

![Planificación de la primera secuencia en Meridiano](docs/etapa9/capturas/planning.png)

## Si el reloj sigue en pausa

En **Meridiano → Misión**, buscá la barra del reloj arriba a la derecha, debajo de las pestañas. **1×** reanuda el tiempo. **5×** y **30×** lo aceleran. Para avanzar por pasos usá **+5 s** o **+60 s**. **+40 s** aparece sólo en la introducción guiada.

Todos los puestos tienen estos controles en **Guiada** e **Individual**. En **Con instructor**, **Turno completo** y **Evaluación**, el instructor conserva el control del reloj. Si podés avanzar pero no liberar órdenes, revisá tu puesto. La primera práctica de Essential incluye Control de nave.

## Si algo falla

- **El asistente se interrumpió.** Volvé a abrirlo con el mismo usuario, en la misma carpeta y con el mismo perfil. Usá **Comprobar.cmd** para revisar los requisitos.
- **La práctica no arranca.** Comprobá si hay otra práctica activa antes de reintentar. No cierres procesos desconocidos para liberar puertos.
- **Se detuvo la preparación de Wazuh.** Revisá la [guía del aula](docs/publicacion/aprovisionamiento.md). No desactives la comprobación de certificados ni compartas claves o capturas de MFA.

[Preguntas frecuentes](docs/publicacion/faq.md) · [Tutorial subtitulado](docs/publicacion/tutorial.md) · [Informar un problema](https://github.com/juanpadi/SOC-L/issues/new/choose)
