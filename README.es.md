# SOC-L · Laboratorio de operaciones espaciales y ciberseguridad

[English](README.md) · [Instalación](docs/publicacion/instalacion.md) · [Tutorial](docs/publicacion/tutorial.md) · [Preguntas frecuentes](docs/publicacion/faq.md)

**¿Cómo comprobarías que una imagen llegó íntegra desde la órbita?** En SOC-L podés planificar un pase de ÑANDÚ-1, seguir la recepción y dejar evidencia para el relevo. Es un proyecto educativo experimental, gratuito e independiente para estudiantes, docentes y profesionales de operaciones espaciales, informática y defensa.

![Portada de Austral con Academia, Operaciones y Entrenamiento](docs/etapa9/capturas/inicio.png)

La nave, las estaciones y el enlace son simulados. Los programas y servicios consumen recursos y gestionan datos reales. Usá un equipo autorizado y aislado. No hay radiofrecuencia, certificación, validación para vuelo ni aval de los proveedores.

SOC-L busca democratizar el acceso a las operaciones espaciales, la ingeniería del segmento terrestre y la ciberseguridad defensiva. La formación empieza con una nave sintética y permite avanzar hasta el análisis de incidentes en herramientas reales del aula.

## Elegí tu recorrido

| Recorrido | Qué vas a hacer | Qué necesitás |
| --- | --- | --- |
| Academia | Estudiar veinte módulos y responder autoevaluaciones sin iniciar una guardia | Windows x64, navegador y Python 3.12 desde la versión 3.12.16 |
| Essential | Planificar una toma, leer telemetría y verificar un PNG con Meridiano y NASA Open MCT | Para instalar sumá pip, npm y Node.js 26 desde la versión 26.15.0 |
| Operations | Contrastar paquetes en Yamcs y revisar servicios en Zabbix con identidad federada | Aula preparada con virtualización, WSL 2, Java, Linux y Keycloak |
| Cyber Range | Investigar una alerta controlada en Wazuh y preservar evidencias | Operations y estación de seguridad. Algunos casos usan directorio aislado |

Se probó en Windows 11 Pro x64 con 12 procesadores lógicos y 31,6 GiB de RAM utilizables. La [guía](docs/publicacion/instalacion.md) detalla consumo, instalación, actualización y retiro. Falta verificar el aprovisionamiento completo desde cero en otro Windows.

## Tu primera observación

La vía recomendada es **[Asistente.cmd](Asistente.cmd)**, desde una extracción nueva. Elegí Academia para estudiar o Essential para practicar. Operations y Cyber Range son experimentales. El [asistente de aula](docs/publicacion/aprovisionamiento.md) requiere un equipo autorizado. La prueba integral desde cero en otro Windows es **obligatoria antes de publicar**. El recorrido clásico de Essential sigue disponible.

1. Usá el ZIP de fuentes y `SHA256SUMS` de la misma versión autorizada. En PowerShell ejecutá `Get-FileHash .\SOC-L-fuentes-*.zip -Algorithm SHA256` y compará la huella completa con una referencia de confianza. Extraé todo en una carpeta local nueva. Podés usarla sin Git.
2. Hacé doble clic en **Preparar.cmd**. Elegí **1** para Academia (sólo Python) o **2** para Essential (Python y Node.js). Este paso usa Windows PowerShell 5.1 y `tar.exe`, descarga versiones fijas y verifica el SHA-256 antes de extraerlas. SOC-L prioriza esas copias locales sin cambiar la configuración de Windows. Si ya tenés herramientas compatibles en `PATH`, consultá la [guía](docs/publicacion/instalacion.md).
3. Abrí **Comprobar.cmd**. Para estudiar, entrá en **SOC-L.cmd → Academia**. Para practicar, ejecutá **Instalar.cmd**, esperá los cinco pasos y volvé a abrir **Comprobar.cmd**. Confirmá que Essential figure instalado.
4. Abrí **SOC-L.cmd → Entrenamiento → Essential → Primera observación → Guiada**. Iniciá la práctica, abrí el Hub y entrá en Meridiano con el reloj en pausa.
5. Reservá adquisición en el segundo 5 y descarga en el 45. Liberá ambas órdenes. Avanzá 40 segundos para ver el producto a bordo y otros 40 para comprobar la entrega.
6. Compará la huella del PNG. Registrá el resultado en **Expediente**, entregá en **Evaluación**, salí del Hub y detené la práctica desde la portada.

![Meridiano durante una práctica con tendencia térmica y alerta activa](docs/etapa9/capturas/meridiano.png)

El [tutorial en nueve capítulos](docs/publicacion/tutorial.md) se distribuye por separado, con subtítulos en español e inglés. Consultá los adjuntos disponibles en [Versiones](https://github.com/juanpadi/SOC-L/releases). **El capítulo 7 revela la solución de un ejercicio.**

## Revisar y participar

[Arquitectura](docs/publicacion/arquitectura.md) · [Limitaciones](docs/publicacion/limitaciones.md) · [Desarrollo](docs/publicacion/desarrollo.md) · [Amenazas](docs/publicacion/amenazas.md) · [Seguridad](SECURITY.md) · [Inventario](docs/publicacion/sbom.cdx.json) · [Archivo técnico](docs/historial.md)

Nos interesa tu revisión del modelo y de las actividades. Consultá [cómo contribuir](CONTRIBUTING.md) y el [código de conducta](CODE_OF_CONDUCT.md). El código original se ofrece bajo [AGPL-3.0-only](LICENSE) y los [textos educativos originales identificados](docs/publicacion/licencia-propuesta.md) bajo CC BY 4.0. Se mantienen los [términos de terceros](THIRD_PARTY_NOTICES.md).
