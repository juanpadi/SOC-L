# Archivo técnico anterior a la primera edición alfa

Los hitos, dependencias y rutas siguientes corresponden a revisiones previas. Usá la [guía de instalación actual](publicacion/instalacion.md) para una copia nueva.

# SOC-L · Space Operations & Cybersecurity Lab

En este laboratorio educativo podés practicar el seguimiento de ÑANDÚ-1, revisar telemetría e investigar incidentes de una estación terrestre simulada. Todo ocurre en un entorno local, sin radiofrecuencia ni conexión a una nave real.

**Abrí [SOC-L.cmd](../SOC-L.cmd) en Windows y elegí Academia.** Para estudiar necesitás Python 3.12 de 64 bits, un navegador y una carpeta local con permiso de escritura. No hace falta instalar las herramientas operacionales para leer, consultar manuales o responder las veinte autoevaluaciones.

![Bienvenida a SOC-L sin una práctica iniciada](../docs/etapa9/capturas/inicio.png)

## Tu primera guardia

1. Leé [Primeros pasos](../docs/etapa9/guia.md). Para preparar el entorno de misión entrá en **Administración → Abrir mantenimiento local → Instalar**. La instalación de dependencias usa Python con pip y Node.js con npm. Al terminar, cerrá la portada y volvé a abrirla.
2. En **Entrenamiento** elegí Essential, Primera observación y Guiada. Pulsá **Iniciar práctica**. Cuando aparezca **Abrir Hub**, revisá el objetivo y pasá a Meridiano.
3. Para una guardia federada, consultá [identidades y puestos](../docs/etapa9/identidad.md). Si la instalación dispone de Operations o Cyber Range, podés [preparar la infraestructura](../docs/etapa9/preparacion.md) antes del ejercicio. La reserva dura diez minutos. Un ZIP de fuentes no incluye máquinas virtuales, bases, archivos de misión ni cuentas.

![Meridiano con tendencia térmica de la práctica y alerta activa](../docs/etapa9/capturas/meridiano.png)

[Arquitectura y decisiones](../docs/etapa9/arquitectura.md) · [Pruebas y mediciones](../docs/etapa9/pruebas.md) · [Matriz](../docs/etapa9/matriz.md) · [Forense](../docs/etapa9/forense.md) · [Monitoreo](../docs/etapa9/tierra.md) · [Continuidad](../docs/etapa9/continuidad.md) · [Diseño](../DESIGN_SYSTEM.md) · [Tutoriales](../docs/etapa9/tutoriales.md) · [Verificar la distribución](../docs/etapa9/distribucion.md).

## Versiones anteriores y herramientas complementarias

La escuela clásica de [Iniciar.cmd](../Iniciar.cmd) usa su propio acceso local. [scripts/SOCL.cmd](../scripts/SOCL.cmd) conserva el nombre de archivo histórico y abre la nueva portada. El [manual de instalación avanzada](../docs/etapa8/README.md) conserva los pasos para preparar servicios. Donde se menciona G se describe la unidad del laboratorio original.

[Academia](../docs/etapa8/academia/README.md) · [Operación](../docs/etapa8/operacion.md) · [Ingeniería](../docs/etapa8/ingenieria.md) · [Seguridad](../docs/etapa8/seguridad.md) · [Arquitectura y riesgos](../docs/etapa8/arquitectura.md) · [Resultados y limitaciones](../docs/etapa8/pruebas.md) · [Dependencias](../docs/etapa8/sbom.md).

El Hub conserva la identidad Meridiano y usa un libro de práctica separado por sesión. La simulación no tiene radiofrecuencia ni acceso a una nave real. Los perfiles profesionales requieren servicios previamente preparados.

## Etapa 7 · Puesto integrado

Abrí [Apertura de turno](http://127.0.0.7:8766/) con el centro en marcha. El [manual del centro](../docs/etapa7/README.md) explica cómo iniciarlo con `.\scripts\Centro7.cmd iniciar`, elegir la modalidad, trabajar con el archivo avanzado de Yamcs y correlacionar el estado de recepción de Linux con Zabbix, Wazuh y Open MCT. [Operación](../docs/etapa7/operador.md) · [Ingeniería y recuperación](../docs/etapa7/ingenieria.md) · [Instructor](../docs/etapa7/instructor.md) · [Aceptación A–H](../docs/etapa7/pruebas.md).

Los lanzadores anteriores se conservan para prácticas históricas y vuelta atrás. Usá un solo proceso sobre el libro de turno y el puerto 8766.

## Etapa 6 · Turno avanzado de ÑANDÚ-1

El [puesto avanzado](../docs/etapa6/README.md) se abre con `.\scripts\Turno.cmd iniciar` en [Meridiano · 127.0.0.7:8766](http://127.0.0.7:8766/). Usa Keycloak y mantiene su propio escenario. Seguí el [primer pase](../docs/etapa6/operador.md#primera-escena-en-el-pase-de-córdoba) para reservar una escena, transmitir las órdenes, comprobar la entrega y generar el relevo. Consultá [ingeniería](../docs/etapa6/ingenieria.md), [instructor](../docs/etapa6/instructor.md), [aula de tierra](../docs/etapa6/tierra.md) y [resultados A–I](../docs/etapa6/pruebas.md).

## Etapa 5 · Seguridad, resiliencia y preparación operacional

La [guía de turno](../docs/etapa5/README.md) reúne la [auditoría técnica](../docs/etapa5/auditoria.md), el [monitoreo](../docs/etapa5/monitoreo.md), el [plan de recuperación](../docs/etapa5/continuidad.md), el [SGSI experimental](../docs/etapa5/sgsi/README.md) y [seis ejercicios de formación](../docs/etapa5/entrenamiento.md). El centro conserva el escenario `etapa4`. Para revisar el inventario con el centro activo ejecutá `.\scripts\Continuidad.cmd inventario`. Para consultar los resultados y límites de recuperación leé el [registro de pruebas](../docs/etapa5/pruebas.md).

## Etapa 4 · Centro de operaciones

[Acceso y administración](../docs/etapa4/README.md) · [Validación de los productos](../docs/etapa4/pruebas.md) · [Recursos](../docs/etapa4/recursos.json)

En esta PC, `.\Centro.cmd iniciar` abre el escenario modular `etapa4` como servicio local e inicia los consumidores. Ingresá en [Meridiano → Seguridad](http://127.0.0.1:8765/#seguridad) para consultar las recepciones y abrir Open MCT, [Yamcs](../docs/etapa4/yamcs.md), [Wazuh](../docs/etapa4/wazuh.md) y [Zabbix](../docs/etapa4/zabbix.md). Seleccioná **Ingresar con Keycloak**. La [guía de identidad](../docs/identidad/README.md) explica cómo activar una cuenta personal con `.\Centro.cmd activar identidad`, configurar TOTP y usar las cinco aplicaciones con la misma sesión. Para consultar los accesos locales de emergencia de la demostración usá `.\Centro.cmd credenciales socl` en una terminal privada. Para los demás productos sustituí `socl` por `yamcs`, `wazuh` o `zabbix`.

```powershell
.\Centro.cmd estado
.\Centro.cmd diagnostico
.\Probar.cmd etapa4
```

Pausá la misión y ejecutá `.\Centro.cmd detener` para cerrar el conjunto. El [procedimiento de instalación](../docs/etapa4/README.md#reproducir-la-instalación) explica los requisitos de una copia nueva. La distribución Linux `SOCL-Lab` y el archivo de Yamcs están en G y quedan fuera de Git. El servidor permanece en modo de consulta. Los recorridos de etapas anteriores se conservan a continuación.

## Etapa 3 · Interoperabilidad y observabilidad

[Arquitectura y decisiones](../docs/etapa3/README.md) · [Manual de operación](../docs/manual.md#operar-la-etapa-3) · [Pruebas y límites](../docs/etapa3/pruebas.md)

Con el entorno preparado, iniciá `.\Iniciar.cmd --modular --escenario etapa3`. El control publica **39 métricas** y una ventana de eventos cada cinco segundos reales. El [lector independiente](../docs/etapa3/conectores.md) prepara JSONL para Wazuh y una muestra para Zabbix. Se ensayó el emisor oficial con un receptor local. En etapa 4 se completó la validación con los dos servidores reales.

Con el escenario detenido, `.\Iniciar.cmd --escenario etapa3 --exportar-tm lote-01` genera los paquetes sintéticos. `.\Yamcs.cmd lote-01` contrasta sus valores, unidades, secuencias y horas contra [Yamcs Packet Viewer](../docs/etapa3/yamcs.md). La [instancia temporal de Yamcs](../docs/etapa3/instancia.md) también procesó la serie de referencia sin habilitar mandos.

La aceptación completa se repite con `.\Probar.cmd etapa3` y requiere los [artefactos locales verificados](../docs/etapa3/yamcs.md#preparación-local). Para generar un ZIP de fuentes del commit actual desde Git, ejecutá [Distribuir.cmd](../Distribuir.cmd). El [procedimiento de distribución](../docs/manual.md#distribuir-el-código-fuente) detalla las exclusiones.

## Etapa 2 · Segmento terrestre local

El [modo modular](../docs/etapa2/README.md) ejecuta ÑANDÚ-1, el enlace y el control de misión en tres procesos de la misma PC. Conserva Austral–Meridiano, la autoridad de mando del motor actual y Open MCT para ingeniería. En la raíz de instalación, iniciá un escenario independiente.

```powershell
.\Iniciar.cmd --modular --escenario etapa2
```

En **Seguridad** podés revisar los tres procesos y el paso de ejecución. Para repetir la validación sin instalaciones, ejecutá `.\Probar.cmd etapa2`. Una vez detenido el escenario, `.\Iniciar.cmd --escenario etapa2 --exportar turno-01` genera un lote local de eventos y métricas. Elegí un nombre de lote nuevo en cada exportación.

| Para revisar | Evidencia de la etapa 2 |
|---|---|
| Arquitectura, arranque y recuperación | [Procesos y responsabilidades](../docs/etapa2/README.md) · [Seguridad y riesgos residuales](../docs/etapa2/seguridad.md) |
| Decisiones de integración | [Perfil de TM y evaluación de Yamcs](../docs/etapa2/ccsds-yamcs.md) · [Contrato de exportación para Wazuh y Zabbix](../docs/etapa2/exportacion.md) |
| Regresión y ergonomía | [Auditoría inicial](../docs/etapa2/base.md) · [Pruebas y mediciones](../docs/etapa2/pruebas.md) · [Vector en Salud](../docs/etapa2/vector.md) |

## Primer contacto

En Windows, abrí **[Iniciar.cmd](../Iniciar.cmd)** desde la carpeta de instalación. La primera vez elegí una contraseña local de 12 a 256 caracteres. Podés aceptar `operador` como nombre de usuario. Mantené la terminal abierta e ingresá en [127.0.0.1:8765](http://127.0.0.1:8765/) con esa cuenta. El servicio se inicia en pausa y sólo escucha en la propia PC.

Para ver telemetría en vivo, elegí **1×**. Para reproducir los números de la práctica, usá una misión nueva y dejá el reloj pausado.

| Paso del ejercicio térmico | Evidencia que debería observarse |
|---|---|
| Abrí **Misión** | Enlace con Córdoba, 31 tramas, hora simulada 15:01:00 UTC, modo nominal. |
| Confirmá **Simular falla** y pulsá **+60 s** una vez | THM-01, modo seguro, 54 W de consumo y temperatura cercana a 41,1 °C. |
| Elegí **Reconocer alarma** y confirmá **Aislar calefactor** | La demanda baja a 16 W. El modo sigue siendo seguro. |
| Avanzá **60 s** una vez y confirmá **Volver a nominal** | Unos 35,5 °C, 24 W y TM 94 en modo nominal. |
| Abrí **Historial → Temperatura** y **Eventos** | La curva y los eventos permiten correlacionar la maniobra con el enfriamiento. |

Abrí **Open MCT** en la barra del reloj o en **Historial** para consultar nueve canales históricos y en vivo. El reloj de la consola gobierna ambos clientes. Para terminar, pausá el reloj, cerrá sesión desde la cabecera y detené el servidor con `Ctrl+C` en la terminal. La próxima ejecución recupera la última transacción confirmada.

## Alcance de la versión 1

El cálculo de SGP4 y Skyfield usa elementos sintéticos y una efeméride DE421 local. La adquisición de telemetría se limita a la visibilidad geométrica de tres estaciones simuladas. El modelo de energía y el nodo térmico evolucionan durante los huecos de enlace. SQLite conserva muestras, alarmas, acciones y estado. El simulador no dispone de interfaz de radio.

El laboratorio integra NASA Open MCT como cliente de consulta. El control de misión, los modelos de subsistemas, las reglas de operación y su interfaz son propios. El alcance excluye calificación de vuelo, certificación normativa y conexión a infraestructura externa. La exportación puntual de la etapa 2 sigue disponible junto a la observación continua de la etapa 3.

## Documentación y evidencia

| Necesidad | Documento |
|---|---|
| Preparar la PC, administrar cuentas, crear escenarios y respaldos | [Manual de instalación y operación](../docs/manual.md) |
| Practicar en consola y resolver contingencias | [Procedimientos de turno](../docs/procedimientos.md) |
| Consultar el diseño de Meridiano y comparar las tres propuestas originales | [Sistema de diseño](../DESIGN_SYSTEM.md) · [Referencias visuales](../austral/docs/referencias.md) · [Comparador histórico](../austral/revision.html) |
| Ver el inventario y entender la elección del software | [Auditoría del equipo](../docs/auditoria.md) · [Selección tecnológica](../docs/seleccion-tecnologica.md) |
| Entender las responsabilidades del segmento terreno | [Investigación NASA, ESA, ECSS y CCSDS](../docs/referencias-operacionales.md) |
| Revisar ecuaciones, límites, API y componentes | [Arquitectura](../docs/arquitectura.md) · [Dinámica de vuelo](../docs/dinamica.md) |
| Revisar accesos, integridad y evolución del monitoreo | [NIST IR 8401, SPARTA, Wazuh y Zabbix](../docs/seguridad-futura.md) |
| Contrastar resultados y repetir la validación | [Registro de pruebas](../docs/pruebas.md) · [Hoja de ruta](../docs/arquitectura.md#hoja-de-ruta) |

## Aceptación histórica del modo clásico

```powershell
# Desde la carpeta que contiene Iniciar.cmd
.\Probar.cmd navegador
```

Este comando ejecuta la suite de Python, abre un Chromium de prueba sin interfaz visible, opera una misión temporal y guarda capturas en `.local\capturas`. La primera preparación de Chromium puede descargar componentes a G. Para ejecutar sólo las pruebas de Python, usá `.\Probar.cmd`. La misión principal y las cuentas personales quedan fuera de la prueba.

El código está en `socl/`. Los lanzadores llaman a `scripts/entorno.cmd` para ubicar dependencias y cachés junto a la instalación. Los secretos, archivos de misión, entornos y perfiles de prueba están excluidos de Git. El archivo `requirements.txt` fija paquetes y hashes para CPython 3.12 en Windows x64. `package-lock.json` fija las dependencias de npm. Los recursos gráficos propios y las copias locales de D3 están en [socl/ui](../socl/ui). Al iniciar el servicio, [el empaquetador](../socl/frontend.py) actualiza los recursos de pantalla en `socl/static/`.
