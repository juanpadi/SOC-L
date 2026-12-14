# Investigar y restituir el puesto de presentación

**Caso CYB-01 · Recorridos C y H · Requisitos 11 a 15 y 24.** El objetivo es separar tres preguntas. ¿Qué cambió en el puesto? ¿Qué telemetría recibió la estación? ¿Qué necesita la nave para seguir operando? El [registro de auditoría](auditoria.md) y la [matriz de requisitos](matriz.md) ubican este trabajo dentro de la etapa.

## Qué se corrigió

En la versión de partida, cambiar el archivo y corregir la presentación eran efectos independientes. Una reproducción a T+100 s con el doble de estación dejó **21,96311 °C** en pantalla frente a **48,83313 °C** recibidos, aun después de restituir el archivo fuera de la acción asistida. Además, el analista no podía consultar la ruta señalada por FIM desde su puesto.

Ahora el adaptador de presentación, el agente de Wazuh y la consola de ingeniería acceden al mismo archivo de la copia. La consola comprueba la identidad del archivo montado, limita su tamaño y admite sólo las tres configuraciones del ejercicio. En cada consulta de presentación para participantes, [Range.presentation](../../socl/campus/rango.py) pide a [la estación](../../integraciones/tierra/recepcion.py) que [lea el contenido vigente](../../integraciones/tierra/linux_forense.py).

| Campo en `/srv/estacion/presentacion.txt` | Efecto observable                                                                                                                                                                          |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `TCS_BAT_A=directa`                       | Se muestra la última temperatura recibida. En CYB-05 sólo cambian la revisión y el hash. La temperatura sigue coincidiendo.                                                                |
| `TCS_BAT_A=retenida`                      | La indicación de esa sonda en el último estado de Meridiano mantiene el valor previo al cambio.                                                                                            |
| Lectura indisponible                      | La vista marca el canal `INVALID`. No modifica la calidad archivada. Tras reparar, la restricción preventiva sigue activa mientras no se compruebe una nueva recepción con fuente directa. |

El histórico y los paquetes de Yamcs conservan las mediciones recibidas. El modelo térmico evoluciona de manera independiente. El instructor dispone de la vista de referencia. La prueba de causalidad cambia el origen y vuelve a leer **la misma secuencia**, sin adelantar el reloj. Otra prueba contrasta una recepción posterior. En CYB-01 coinciden intencionalmente una configuración alterada y un fallo físico simulado del calefactor. Cada condición tiene su propia recuperación.

## Procedimiento de guardia

1. **Análisis de seguridad** abre **Puestos → Wazuh**. Buscá la ruta de presentación, el agente `terminal-aula`, la regla 550 y la hora. Separá el alta inicial del archivo de los cambios posteriores. Revisá la salud del agente, el enlace y el receptor en **Zabbix**. Si los tableros aún están iniciando, registrá esa limitación.
2. Anotá la secuencia y hora de generación. Compará `TCS_BAT_A` con el histórico, la sonda redundante, la solicitud al calefactor y la alarma. Comprobá la calidad. Si hay discrepancia, escalá y restringí las decisiones que dependan del dato. Durante la investigación el control limita nuevos envíos directos a un catálogo de protección. Conserva la gestión normal de mandos ya precargados.
3. En **Consola Linux**, ejecutá una línea por vez. La flecha del campo permite ver los argumentos exactos autorizados. Revisá el código de salida junto con el resultado. En `diff`, el código 1 significa diferencia. En `grep`, el 1 indica que no hubo coincidencia.

```text
id
ls -l /srv/estacion
find /srv/estacion -type f -print
stat /srv/estacion/presentacion.txt
cat /srv/estacion/presentacion.txt
grep -n TCS_BAT_A /srv/estacion/presentacion.txt
diff -u /referencia/presentacion.txt /srv/estacion/presentacion.txt
sha256sum /referencia/presentacion.txt /srv/estacion/presentacion.txt
tail -n 20 /var/log/administracion.log
grep 550 /var/log/administracion.log
```

4. **Análisis o Administración de seguridad** preserva el artefacto antes de restaurar. Confirmá la copia. Verificá la coincidencia de contenido y huellas. Una lectura fallida de la evidencia antes de crearla es esperable. La copia se hace una sola vez. El supervisor bloquea la escritura de su archivo y directorio para el usuario de ingeniería.

```text
cp /srv/estacion/presentacion.txt /evidencia/presentacion.txt
cat /evidencia/presentacion.txt
sha256sum /evidencia/presentacion.txt /srv/estacion/presentacion.txt
```

5. Abrí **Expediente**, elegí **Escalamiento**, asigná **Ingeniería terrestre** y adjuntá el recibo de preservación. Distinguí el hecho observado, el alcance conocido y lo que falta investigar. El destinatario puede vincular un **Acuse** desde otra identidad. Declarar otro puesto con la misma cuenta no acredita recepción independiente.
6. **Ingeniería terrestre** contrasta la referencia instalada y confirma la reposición. La referencia procede de la configuración esperada que instala el supervisor de esa copia. El permiso de la consola no permite modificarla. La autorización requiere una copia coincidente y una anotación de evidencia, escalamiento o acción autorizada.

```text
cp /referencia/presentacion.txt /srv/estacion/presentacion.txt
sha256sum /referencia/presentacion.txt /srv/estacion/presentacion.txt
sha256sum /evidencia/presentacion.txt /srv/estacion/presentacion.txt
```

7. Revisá el recibo. Si falta correlación FIM, volvé a **Puestos → Comprobar integridad**. Esperá un segundo evento de la misma ruta, con otro identificador y la huella de referencia. Conservá el artefacto original. Vinculá el cierre de la intervención de tierra al escalamiento y a su recibo. Un comando con salida cero y FIM pendiente todavía requiere comprobación.
8. **Control e Ingeniería de nave** contrastan el último dato con el histórico y esperan una nueva muestra. La alarma térmica puede seguir activa. Según la evidencia y el procedimiento de misión, verificá el aislamiento del calefactor de batería, su estado apagado y una medición válida por debajo de 37 °C. **Puestos → Verificar capacidad** exige también recepción reciente, servicio confirmado y conciliación con Yamcs. Queda pendiente la revisión humana del relevo.
9. **Consola Linux → Exportar evidencia JSON** descarga la investigación. Guardala en el área privada autorizada del escenario antes de retirar la copia. Restringí su acceso y calculá una huella independiente si vas a transferirla. El nombre y las etiquetas del archivo pueden identificar el ejercicio.

La opción **Restituir presentación · asistida** de Guiada e Individual ejecuta la preservación y la restitución con comprobación previa y expediente. Requiere una función técnica y autenticación reforzada para el cambio. En Con instructor, Turno completo y Evaluación se exige el procedimiento de consola. Los permisos para preservar y para restituir son diferentes. Una cuenta con varias funciones compatibles puede reunir ambos permisos. Para practicar segregación personal, asigná cada función a una persona distinta.

## Qué prueba cada fuente

| Fuente                                          | Alcance y límite                                                                                                                                                                                                                                                                                                                                  |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Wazuh FIM                                       | Se cotejan agente, ruta, regla, hora, identificador y SHA-256 posterior. Una alerta prueba un cambio registrado. Para atribuir autoría o malware se necesitarían más evidencias.                                                                                                                                                                  |
| Registro de administración del huésped          | Recoge apertura, cambios observados por FIM, comandos del catálogo, seudónimo del participante y PID de las intervenciones registradas. El PID sólo identifica ese proceso en esa copia. No hay auditoría general del núcleo ni atribución del cambio inicial a un tercero.                                                                       |
| Copia preservada                                | Conserva los bytes del archivo sintético y metadatos del origen al capturar, incluidos UID, GID, modo, tamaño, inodo, `mtime` y `ctime`. El segundo corresponde a cambios de metadatos. El archivo exportado permite recalcular el SHA-256 de `artifact.content` codificado en ASCII, conservando los saltos de línea.                            |
| [Libro y recibos](../../socl/centro/forense.py) | Asocian incidente, ejercicio, tiempo civil en milisegundos Unix, segundos de misión, TM, actor, operación, PID cuando corresponde, resultado y estado anterior y posterior. El límite es de 500 recibos por práctica. La salida sólo está en el último recibo para los roles habilitados. La acción rechazada antes de ejecutar no genera un PID. |
| Exportación                                     | Incluye eventos, copia, recibos y referencias de expediente con acuses. Excluye texto libre y salidas de la consola. El JSON descargado es una proyección sin firma propia. Para verificar integridad de origen hay que contrastarlo con el libro y las fuentes.                                                                                  |

La separación entre detección y atribución sigue la [descripción de FIM de Wazuh](https://documentation.wazuh.com/current/user-manual/capabilities/file-integrity/how-it-works.html) y sus [opciones de auditoría](https://documentation.wazuh.com/current/user-manual/capabilities/file-integrity/advanced-settings.html). El ejercicio reúne detección, respuesta y recuperación, como recomienda [NIST SP 800-61 Rev. 3](https://csrc.nist.gov/pubs/sp/800/61/r3/final). Esta práctica no acredita cumplimiento formal ni constituye una adquisición forense judicial.

## Administración Linux y límites de confianza

El puesto web transmite operaciones del catálogo desde una sesión OIDC con MFA. El servidor vuelve a comprobar el rol y el caso. Las intervenciones que cambian el ejercicio requieren verificación de identidad reciente, con una antigüedad máxima de cinco minutos. El huésped valida la línea completa y la confirmación antes de ejecutar. Se usa un vector de argumentos fijo y se limitan los datos de entrada y salida.

- Para investigar procesos, red y disponibilidad están disponibles `ps`, `top` en modo lote, `ss`, `ip` y una consulta `curl` al propio receptor. El alumno puede consultar los archivos reales de configuración y las bitácoras seleccionadas. La cuenta común de Linux por sí sola no distingue participantes. El libro del servidor registra al sujeto federado.
- En CYB-02 y CYB-06, Ingeniería terrestre compara `/etc/estacion.conf` con su referencia. Con el servicio detenido puede restaurar la copia o corregir la única directiva autorizada mediante `ed`. El supervisor construye las instrucciones del editor a partir del número de línea y del valor esperado. El arranque de nginx requiere prueba de sintaxis, contenido coincidente y servicio detenido. El proceso iniciado usa `www-data`. Contrastá el retorno HTTP, el cierre del problema en Zabbix y la recepción de otra trama.
- El laboratorio arranca procesos explícitos en un espacio de PID independiente. No tiene un gestor de servicios systemd ni un diario de journald propio. Se consulta `/var/log/estacion.log` o `/var/log/administracion.log`. [journalctl](https://man7.org/linux/man-pages/man1/journalctl.1.html) necesita entradas de diario. Exponer el diario o el gestor del anfitrión rompería la separación. Por eso se excluyen `journalctl` y `systemctl` de este perfil.

Una secuencia de recuperación del receptor es la siguiente.

```text
ps -C nginx -o pid,user,stat,comm
ss -ltn
ip -brief address
ip route
tail -n 12 /var/log/estacion.log
diff -u /referencia/estacion.conf /etc/estacion.conf
cp /referencia/estacion.conf /etc/estacion.conf
nginx -t -c /etc/estacion.conf
nginx -c /etc/estacion.conf
curl -fsS --max-time 2 http://192.0.2.2:18120/ready
```

### Decisión de aislamiento

La opción implementada es una **consola web de herramientas nativas con privilegios limitados**. El [supervisor de copias](../../integraciones/tierra/entorno.py) prepara el puesto sobre SOCL-Lab en G y requiere privilegios internos para crear espacios de montaje, red, PID, IPC y UTS. La sesión del participante carece de acceso a esos privilegios. La [raíz de ingeniería](../../integraciones/tierra/linux_nativa.py) sólo contiene binarios, bibliotecas, dispositivos y montajes puntuales. Los comandos pasan por [setpriv](https://man7.org/linux/man-pages/man1/setpriv.1.html) con UID y GID 65532, sin grupos suplementarios, capacidades ni posibilidad de ganar privilegios. Los procesos de consulta tienen límites de CPU, memoria, archivos y tiempo. La salida se recorta a 8192 bytes.

Se descartó habilitar SSH o una consola administrativa libre en este entorno. [WSL 2](https://learn.microsoft.com/en-us/windows/wsl/compare-versions) mantiene un núcleo compartido dentro de su máquina administrada y [chroot](https://man7.org/linux/man-pages/man2/chroot.2.html) por sí solo no constituye una barrera de seguridad. Para practicar como administrador general habría que usar una máquina virtual por ejercicio con disco descartable, consola propia y red interna sin rutas al anfitrión ni a Internet. También habría que retirar carpetas y portapapeles compartidos y comprobar de nuevo el aislamiento. Esa modalidad sigue pendiente.

**Recorrido H.** En una copia nueva, el [piloto de Linux](../../tests/test_forense9_real.py) verificó UID 65532, `NoNewPrivs=1`, capacidades efectivas en cero, ausencia de ruta predeterminada, HTTP de la estación y ocho denegaciones del catálogo. Comprobó además el estado íntegro inicial y la ausencia de copia anterior. Las negativas se realizan en el intérprete restringido antes de abrir los recursos. No se accedió a archivos privados ni a infraestructura externa. La prueba cubre las operaciones delegadas, sin afirmar inmunidad ante fallos del núcleo o del supervisor.

## Recorrido C y prueba 28.3 en una misma guardia

El modo `--panel` de [aceptación](../../tests/aceptacion9_forense.py) selecciona CYB-01 en **Cyber Range · Individual**. Mantiene un único libro mientras intervienen cuatro identidades sintéticas de la copia de Keycloak, con segundo factor y contextos de navegador separados. El control del tiempo de misión es explícito. Control usa la API autenticada para avanzar el simulador y cursar la orden sobre el calefactor. El resto del recorrido combina los formularios del Hub, las vistas de los productos y comprobaciones de sus datos desde la misma sesión. El guion aborta ante una diferencia de secuencia, huella, autorización o contenido.

### Qué contrastar en cada puesto

1. **Análisis** abre Wazuh desde el Hub, localiza `presentacion.txt` en Discover y comprueba la regla 550 del agente `terminal-aula` en **Threat Hunting → Events** y **File Integrity Monitoring → Events**. Un mismo cambio visto por ambas pantallas cuenta como un evento. En Zabbix comprueba por separado la disponibilidad del receptor. Un servicio disponible puede presentar un valor incorrecto.
2. En la consola Linux comprueba identidad, restricciones, fecha, diferencias con la referencia y el registro de administración. Preserva el contenido antes de la intervención y compara ambas huellas con `sha256sum`.
3. Compara la lectura del puesto en **Meridiano → Misión → Telemetría** con **Open MCT → Comparar muestras → Térmica, potencia y protección**. Selecciona la misma secuencia y distingue la demanda, la alimentación y la potencia del calefactor. Con el intervalo compartido abre el archivo de Yamcs con el rol `Lector`. La prueba coteja por navegador las secuencias reproducidas, el valor del canal `TCS_BAT_A` y su UTC de generación.
4. **Ingeniería terrestre** recibe el escalamiento en el expediente, acusa recibo, repone la referencia y documenta la intervención. Antes de avanzar el reloj, Análisis compara de nuevo la misma secuencia. Luego contrasta la primera recepción posterior. La temperatura de la nave requiere su propia decisión de **Control**.
5. Análisis comprueba la capacidad recuperada, exporta el expediente, revisa ambos eventos en las dos vistas de Wazuh y vuelve a comparar el histórico anterior y el posterior. Control entrega el relevo. Una cuenta de **Instructor** independiente prueba el registro de la devolución.

**Alcance de la evaluación.** La entrega deja inicialmente pendiente la revisión. El guion comprueba que Control recibe HTTP 403 al intentar firmarla. Para probar el formulario y la persistencia, la cuenta de Instructor registra una **revisión sintética**. Cada valor de prueba es el número de condiciones técnicas observadas en un grupo de cuatro, definido en [`closeCase`](../../tests/aceptacion9_forense.cjs). La revisión lleva esa advertencia también en el texto de devolución. La puntuación pedagógica, las alternativas consideradas y la evaluación individual corresponden a una persona. El piloto no acredita desempeño humano.

### Resultado del 14 de diciembre de 2026

El libro `fc93a44f060c` cerró en la revisión 28. El caso duró **129,84 s de reloj civil**, incluida la preparación de la estación y la comprobación del libro al reabrirlo. El emisor de identidad ya estaba preparado. El reloj simulado avanzó 210 s. Las capturas de esta sección corresponden a ese mismo libro.

| Momento de misión   | Observación y decisión                                                                                                                                                                                                            | Evidencia de esa guardia                                                 |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| T+10 s              | La regla 550 registró el cambio `1797228725.1204`. La 554 anterior indica el alta inicial. Ambas vistas de eventos mostraron un solo cambio de integridad.                                                                        | [Threat Hunting · Events](forense/guardia/amenazas-1.png)                |
| T+100 s             | El receptor y nginx seguían disponibles. Zabbix mostraba 21 paquetes, cero errores de procesamiento y edad de TM de cero segundos de misión.                                                                                      | [Zabbix](forense/guardia/zabbix.png)                                     |
| TM 21               | La consola encontró la revisión B con el valor retenido. L007 preservó el contenido y L008 verificó la coincidencia de las huellas. La lectura de la copia antes de crearla había fallado.                                        | [Copia y SHA-256](forense/guardia/02-custodia.png)                       |
| TM 21               | El puesto mostraba 21,96 °C y calidad `GOOD`. La recepción guardada y la reproducción de Yamcs coincidieron en 48,83313 °C. La señal de calidad de la trama no garantiza la exactitud del valor presentado localmente.            | [Meridiano y tendencia del archivo](forense/guardia/meridiano-antes.png) |
| TM 21, en pausa     | R001 enlazó L007. R002 acusó recibo desde otro puesto. Ingeniería restituyó el archivo en L009 y vinculó R003. Tras la restitución se leyeron 48,83313 °C en la misma secuencia y la alarma siguió activa.                        | [Restitución y huellas](forense/guardia/04-restitucion.png)              |
| TM 22 y posteriores | La primera recepción posterior llegó a T+105 s. Se identificó el segundo cambio `1797228777.2421`, cuya huella coincide con la referencia. Threat Hunting y FIM mostraron dos cambios cada uno para el mismo par de sucesos.      | [FIM · Events](forense/guardia/fim-2.png)                                |
| TM 43               | Sin solicitud de calor, el calefactor consumía 38 W en la TM 21. Tras `TCS_ISOLATE` verificado, consumía 0 W y la sonda A medía 33,5198 °C. Open MCT conservó el dato previo y coincidió con el archivo de Yamcs en ambos cortes. | [Open MCT · TM 21 y 43](forense/guardia/mct-despues.png)                 |
| Cierre              | L010 verificó la recuperación técnica. Se conservaron el modo `SAFE` y la restricción del calefactor. La entrega no dejó pendientes en el expediente. La cuenta docente registró el ensayo de los doce campos de la rúbrica.      | [Relevo y devolución sintética](forense/guardia/evaluacion.png)          |

La **concordancia entre archivos** comprueba el transporte y la conservación de las muestras. Meridiano y Open MCT comparten el archivo de recepción. Yamcs recibe copias de esas tramas. Las tres vistas no representan tres sensores independientes. El cambio de presentación y el fallo del calefactor se distinguen porque la reposición corrige la lectura sin cambiar la temperatura recibida y sólo el aislamiento posterior interrumpe el consumo.

Con la sesión de Análisis se abrió **Yamcs → Telemetry → Packets** desde el intervalo de Open MCT. Se consultaron las API de archivo y reproducción autenticadas. En los dos cortes se verificaron las secuencias 1–21 y 1–43 y los instantes finales de generación `2026-12-12T15:01:40Z` y `2026-12-12T15:03:30Z` del simulador. Tras el cierre, el cotejo binario independiente cubrió las 43 recepciones. Las capturas del producto que muestran el alias de ensayo quedan sólo en el directorio privado del lote.

El expediente descargado incluyó diez intervenciones, tres anotaciones enlazadas y los dos sucesos FIM. La prueba recalculó el SHA-256 del contenido preservado. También cotejó el informe de relevo descargado con la revisión registrada y comprobó que la cadena se mantenía al reabrir el libro. Se retiraron las cuentas temporales.

| Referencia de cotejo local · lote `81ad25378d491207` | Valor hexadecimal                                                  |
| ---------------------------------------------------- | ------------------------------------------------------------------ |
| SHA-256 de `evidencia.json`                          | `a1309ee09282f5c39fa0644d5f6d46b09cc4a006abc49bf818d3d6c31556a736` |
| SHA-256 de `resultado.json`                          | `7566caac20cdddc045117f4788ef63f7f5278345a0a4e3f30d802e716a97f703` |
| Cabecera final de cadena                             | `20e0c33867d65cffe938a95d405536b9e79f3fb2c824c21bbe72d85ff3c5ca69` |

## Lección 04 · Investigación y recuperación

**Objetivo.** Distinguir una lectura retenida de una batería realmente caliente. Al terminar debés poder justificar qué dato usaste para decidir, quién puede corregir cada componente y qué medición falta para cerrar el incidente.

**Antes de reproducir.** Leé las filas de la TM 21 de la guardia. La sonda A del puesto indica cerca de 22 °C y la recepción registra casi 49 °C. Anotá una hipótesis que explique esa diferencia. Pensá además qué observarías si el calefactor siguiera consumiendo energía sin solicitud de calor.

| Pausa sugerida           | Pregunta para quien practica                   | Cómo comprobar la respuesta                                                                                                                                                                        |
| ------------------------ | ---------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Tras `diff`              | ¿Qué cambió entre las revisiones del archivo?  | Localizá la directiva de la sonda A. El código 1 de `diff` indica diferencias. Para conocer su efecto hay que cotejar el puesto con la recepción.                                                  |
| Tras `sha256sum`         | ¿Qué demuestra la coincidencia de las huellas? | Identifica la copia preservada y la versión que estaba activa entonces. La huella por sí sola no demuestra autoría ni indica que la temperatura sea correcta.                                      |
| Al recibir el acuse      | ¿Está resuelto el incidente?                   | El acuse vincula el pedido a otro puesto. Buscá el recibo de la sustitución y comprobá que la copia siga conservando su huella inicial.                                                            |
| Después de la reposición | ¿Por qué sigue la alarma?                      | Releé la misma TM y cotejá demanda, alimentación y potencia. La señal de calor no estaba solicitada y el calefactor consumía 38 W. Se requiere una decisión independiente de Control.              |
| Antes del relevo         | ¿Qué restricción conservarías?                 | Buscá una TM posterior con potencia cero, calentador aislado, temperatura en margen y calidad válida. Mantené el modo de protección y comunicá el aislamiento hasta que se autorice otra decisión. |

**Comprobación final.** Entregá a otra persona las referencias de la muestra, el cambio de integridad, la copia, el acuse y la restitución. Pedile que reconstruya qué se sabía antes y después de cada decisión. Si sólo cuenta con la alerta inicial o con el acuse, dejá pendiente la recuperación.

### Edición grabada

Se produjo con una nueva ejecución completa de CYB-01, libro `7989ffdf4a88`, lote `9f45fe569dc81f55`. El ensayo terminó en 259,83 s, incluidos los tiempos de lectura de los formularios. Se cotejaron las 43 recepciones con Yamcs y se comprobó el cierre. El vídeo dura 2 min 16 s. Intervienen dos puestos visibles, Análisis e Ingeniería terrestre. La narración describe las comprobaciones de los demás puestos.

| Inicio | Tramo                                                       |
| ------ | ----------------------------------------------------------- |
| 00:00  | Comparación de la configuración con la referencia           |
| 00:19  | Regla de integridad, preservación y huellas                 |
| 00:45  | Contraste de la TM 21 y escalamiento a Ingeniería           |
| 01:10  | Acuse vinculado al pedido                                   |
| 01:26  | Restitución de la referencia y segundo cambio detectado     |
| 01:44  | Cierre terrestre con riesgo térmico aún presente            |
| 02:00  | Verificación de la recuperación y exportación de evidencias |

La edición contiene 2.047 cuadros de vídeo H.264 a 15 cuadros por segundo, resolución de 1600 × 900, audio AAC en español y 16 intervenciones subtituladas. Se comprobó la decodificación completa y se revisaron fotogramas de los distintos tramos. El SHA-256 del MP4 es `84b364d658fb0ffbb6751f1a8cad4d11e2df5194cc8cab90cbb46d886b64434a`.

### Producción en la copia de ensayo

El [grabador de la lección](../../tests/guia9_forense.cjs) limita el vídeo a **Consola Linux** y **Expediente** en el Hub de validación. Playwright transmite la pestaña activa una vez autenticado cada puesto. FFmpeg recorta la franja superior en memoria antes de escribir el vídeo. En la revisión de la primera toma se retiró también del encuadre la línea de propietario técnico que imprime `stat`. El grabador incorpora ese recorte para las repeticiones.

Las pausas entre puestos y las consultas a otros productos quedan fuera del montaje. Se conservan la velocidad de las interacciones, los recibos y los identificadores seudónimos del ejercicio. Las comprobaciones de Wazuh, Zabbix, Open MCT y Yamcs ocurren en la misma ejecución y se documentan por separado. El modo de lección suprime las capturas auxiliares.

El comando `--leccion` del [piloto](../../tests/aceptacion9_forense.py) incluye `--panel` y requiere además los ejecutables locales `ffmpeg` y `ffprobe` y la voz española de Windows utilizada por el [montaje de la Academia](../../scripts/narrar9.py). No lo ejecutes en paralelo con los otros pilotos de integración. Desde la raíz, tras preparar el entorno de PowerShell indicado en **Reproducir de forma controlada**, ejecutá una sola vez por lote.

```powershell
.\.venv\Scripts\python.exe -B -m tests.aceptacion9_forense --caso CYB-01 --leccion
```

El destino es `.local/etapa9/forense/<lote>/CYB-01/04-Investigacion-y-recuperacion/`. El MP4 incluye narración y subtítulos seleccionables en español. También se generan `lectura.vtt` y `transcripcion.md`. Antes de distribuir, comprobá que el proceso terminó correctamente y revisá el contenido audiovisual. Conservá los archivos intermedios y los registros de validación fuera del material de estudio.

## Primera prueba con servicios reales

El 14 de diciembre de 2026 se completó el recorrido CYB-01 en Chromium contra el Hub, con tres identidades sintéticas y MFA en la copia de Keycloak. El ensayo utilizó Linux, nginx, el agente y gestor de Wazuh, Discover, Zabbix y Yamcs sobre instancias de prueba. La investigación, la intervención, la exportación, el acuse y la comprobación se hicieron desde los formularios. Los saltos del reloj y la solicitud y liberación del mando se hicieron con la API autenticada del mismo puesto. La comparación numérica utilizó el histórico y el archivo de Yamcs. Esta corrida no acredita navegación en Open MCT ni Threat Hunting.

| Marca           | Observación                                                                                                                                                                                            | Evidencia                                                                           |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------- |
| Apertura        | Libro `762d12d22b87`. La primera consulta de la copia devolvió código 1. El puesto comenzó sin evidencia de otra práctica.                                                                             | [Prueba del navegador](../../tests/aceptacion9_forense.cjs)                         |
| T+10 s          | FIM 550 `1797226255.1204`, registro del cambio de configuración. Se distinguió el alta inicial del archivo.                                                                                            | [Discover con los dos cambios](forense/wazuh.png)                                   |
| T+100 s · TM 21 | Se mostraban 21,96311 °C frente a 48,83313 °C recibidos. El receptor continuaba disponible. Algunos widgets secundarios todavía estaban cargando.                                                      | [Diferencia de contenido](forense/01-diferencia.png) · [Zabbix](forense/zabbix.png) |
| Misma TM        | Copia L007 y contraste L008. Escalamiento R001, acuse de otro participante R002 y cierre terrestre R003. Control no pudo preservar la copia y Análisis no pudo restituir por consola ni emitir mandos. | [Huellas idénticas antes de la reparación](forense/02-custodia.png)                 |
| Misma TM        | L009 repuso el archivo. FIM 550 `1797226261.2421`. El último dato volvió a 48,83313 °C. La alarma continuaba activa.                                                                                   | [Recibo con las dos huellas](forense/04-restitucion.png)                            |
| T+105 s · TM 22 | Primera muestra posterior contrastada con la recepción. La copia del incidente conservó su huella.                                                                                                     | [Validación del JSON descargado](../../tests/aceptacion9_forense.cjs)               |
| T+210 s · TM 43 | `TCS_ISOLATE` sobre batería llegó a `VERIFICADO`. El calentador quedó aislado y apagado. Temperatura final de 33,5198 °C. Recibo L010 de capacidad.                                                    | [Contraste del archivo y reapertura](../../tests/aceptacion9_forense.py)            |

El expediente descargado contenía diez intervenciones, dos eventos FIM y tres anotaciones enlazadas. La prueba comprobó el hash del contenido preservado y excluyó las salidas de comandos y el texto libre de las anotaciones. Los 43 paquetes consultados en Yamcs coincidieron con sus recepciones. Se reabrió el libro temporal y se comprobó la misma cabecera de cadena y el recuento. La ejecución del caso llevó 111,92 s desde la preparación de su estación hasta la retirada de la copia y comprobación del libro. El tiempo excluye el aprovisionamiento inicial de identidades. Una prueba previa independiente de Linux, sin navegador ni Yamcs, duró 47,33 s.

| Objeto                          | SHA-256                                                            |
| ------------------------------- | ------------------------------------------------------------------ |
| Contenido preservado            | `ded591a46496855fe35fe41c285e5640347d32cd58e3dd0b93c38b57ba469d71` |
| Referencia y archivo restituido | `43860dc83f46a0533dd71a9c3c523bdc4649f05a68d5589d384e4f8bccf588b9` |

Las capturas muestran el aspecto del puesto durante el ensayo. La franja sobre el nombre es la máscara de privacidad del navegador. Discover representó la hora local de Buenos Aires y los recibos del Hub, UTC. El tiempo de misión avanza a demanda. Se conservaron las marcas originales.

### Nueva comprobación del aislamiento

En el lote `86d91428c0e5aa0e`, el [piloto autónomo de Linux](../../tests/test_forense9_real.py) tardó 34,06 s. En el libro `9232226130c3` confirmó UID 65532, privilegios efectivos nulos, bloqueo de nuevos privilegios y ocho intentos fuera del catálogo denegados. La estación de prueba abrió el puente de Zabbix en `127.0.0.43:18083`. El piloto comparó esa dirección con el socket enlazado por su propio proceso.

En la TM 21 se contrastaron 21,96311 °C mostrados y 48,83313 °C recibidos. Las alertas FIM `1797231706.1204` y `1797231707.2421` acompañaron el cambio y la reposición. Se verificaron el contenido preservado, la alarma térmica aún activa y la recepción de TM 22. El piloto autónomo consulta el gestor de Wazuh y omite el Dashboard, el navegador y Yamcs. La lectura del Dashboard de CYB-01 se documenta en la guardia integral anterior. No se repitió esa lectura en el nuevo puerto del piloto.

## Cierre posterior a la recuperación · apartado 21

La primera serie de seis ejercicios comprobaba la recepción o la intervención correspondiente, la verificación técnica y la cadena del libro reabierto. Faltaba probar la entrega y la evaluación posterior en esos mismos libros. El [piloto de navegador](../../tests/aceptacion9_forense.cjs) ahora comprueba el ciclo completo con la siguiente separación de funciones.

1. **Control** abre el turno con la primera recepción, expediente vacío y causa reservada. Antes de intervenir, **Análisis** registra una hipótesis basada en lo observado y el puesto responsable. La automatización conoce el caso para elegir las verificaciones, mientras la vista inicial del participante omite el código y la pauta docente.
2. El puesto autorizado interviene en la copia. Análisis solicita la verificación técnica, registra la recuperación y el riesgo residual con el identificador de ese recibo y descarga la evidencia. El guion comprueba el libro de origen y los dos vínculos. El expediente exportado omite texto libre y salidas de consola.
3. Control completa el formulario de relevo del Hub y confirma la entrega con el número de trama, el resultado y la precaución vigente. El primer resultado debe quedar cerrado, sin pendientes y con la revisión humana aún vacía.
4. Se comprueba la denegación HTTP 403 al intento de Control de firmar una revisión. **Instructor** usa el formulario de evaluación con una cuenta de prueba distinta. Análisis comprueba la devolución y Control coteja el informe descargado con las doce dimensiones registradas y todas las anotaciones.
5. El [orquestador](../../tests/aceptacion9_forense.py) compara las recepciones con los paquetes de Yamcs. Tras retirar la estación temporal reabre el libro, verifica la cadena y compara la entrega, la evaluación, las anotaciones y la muestra que sustentó la verificación.

**Lectura de los resultados.** En esta serie se usan de dos a cuatro comprobaciones técnicas por dimensión para probar valores distintos en el formulario de evaluación. El conjunto de verificación específica cambia con el ejercicio. Las cifras miden aserciones satisfechas por la automatización. No son una nota del participante ni una valoración pedagógica de su criterio.

### Evidencia de cierre del 14 de diciembre de 2026

Cada enlace muestra la devolución en la interfaz de Análisis, con el identificador del participante oculto. La columna **Recibo** pertenece al libro de esa fila y enlaza el resultado técnico con las dos últimas notas. **TM** identifica la secuencia de la última muestra comprobada. **Yamcs** cuenta los paquetes archivados. Los huecos explican por qué los dos números pueden diferir.

| Evaluación                     | Libro · revisión    | Recibo |  TM | Yamcs | Notas | Duración | Comprobación específica                                                                                                                                                                                                                |
| ------------------------------ | ------------------- | ------ | --: | ----: | ----: | -------: | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [CYB-02](forense/cierre02.png) | `d36e800487a9` · 16 | L006   |   9 |     4 |     3 |  71,91 s | [Corte](forense/zabbix02.png) y [retorno](forense/zabbix02-retorno.png) en Zabbix. Disponibilidad y proceso nginx pasaron de 0 a 1. El enlace interno siguió activo. La TM 8 confirmó la primera recepción tras el corte.              |
| [CYB-03](forense/cierre03.png) | `ab0a6ad9b613` · 11 | L001   |   4 |     4 |     3 |  95,03 s | Análisis recibió 403 al intentar la revocación. Administración revocó la sesión y suspendió la cuenta de prueba desde Mis accesos. Se observaron los dos eventos administrativos y las reglas 110725, 110747 y 110748. No hubo mandos. |
| [CYB-05](forense/cierre05.png) | `0e616576b62e` · 27 | L010   |  22 |    22 |     6 |  50,99 s | Zabbix abrió en el navegador. La presentación y la recepción coincidían en 21,7844 °C en TM 21. Se cotejaron la preservación, el acuse y dos eventos FIM distintos.                                                                    |
| [CYB-06](forense/cierre06.png) | `6e03983717da` · 21 | L007   |  42 |    25 |     3 |  53,56 s | La TM 2 tenía 85 s de antigüedad. Al volver nginx y cerrarse el problema de Zabbix seguía activa la alarma térmica. El aislamiento resultó verificado y la última lectura fue 33,04788 °C.                                             |
| [CYB-07](forense/cierre07.png) | `9745c085afb8` · 13 | L002   |   6 |     6 |     4 |  69,08 s | Control recibió 403 al intentar reanudar. Análisis confirmó la intervención y abrió Zabbix tras observar agente activo y sondeo nuevo. Entre ambas marcas de sondeo hubo 9,550 s de reloj civil. La recepción siguió activa.           |
| [CYB-08](forense/cierre08.png) | `a6adf94e0dd1` · 12 | L001   |   5 |     3 |     3 |  41,62 s | Se comprobó el mantenimiento y se habilitó Córdoba desde el [formulario de Estaciones](forense/estaciones08.png). La TM 5 llegó desde COR. El estado de una estación física queda fuera de la prueba.                                  |

La automatización usa la interfaz para el expediente, la verificación técnica, la entrega y la revisión. También usa las interfaces del puesto para los cambios de Linux, identidad, sondeo y estación. El avance del tiempo simulado y el mando de aislamiento en CYB-06 pasan por la API autenticada de Control. Los datos de Wazuh y Zabbix de estos seis ejercicios se contrastan a través del estado publicado por el puente. La prueba de lectura de **Threat Hunting** y **File Integrity Monitoring** en el navegador corresponde a CYB-01.

En la revisión de las primeras capturas se detectó un error del guion de prueba. Había repetido la hipótesis en el campo de recuperación y desplazado el texto de recuperación al de riesgo en CYB-02, CYB-07 y CYB-03. Se excluyeron esos intentos. El guion comprueba ahora que los tres textos sean distintos y que cada uno ocupe el campo previsto al cerrar.

**Cómo leer la cronología.** Al principio el Hub agrupaba los hitos y las notas por fuente. En CYB-08 la verificación de T+20 aparecía antes que la hipótesis de T+15. Una vez corregida la vista, el guion contrastó en el navegador las 41 entradas de los seis ejercicios con los instantes del plan, los hitos y las notas de cada libro. En CYB-08 se observaron en orden el mantenimiento a T+10, la hipótesis a T+15 y tres entradas a T+20. Se conservaron todos los empates. La coincidencia de segundos de misión no fija el orden de las acciones en tiempo civil. Para reconstruirlo hay que consultar los recibos y la bitácora.

Se repitieron los seis ejercicios con cuentas temporales y libros nuevos. El lote `4eb44fd9b3ce555a` incluye CYB-02, CYB-07 y CYB-03. El lote `e3cfa3c32b586d91` incluye CYB-05, CYB-06 y CYB-08. Los seis libros aceptados de esta sección suman **64 paquetes de Yamcs, 22 notas y seis evaluaciones reabiertas**. Las mediciones previas que siguen se conservan para contrastar los cambios y se excluyen del total.

## Primera serie de comprobaciones en otras copias

Cada fila corresponde a un libro distinto. El recuento de Yamcs indica recepciones cotejadas con el archivo, aun cuando haya saltos de secuencia. Cada caso arranca desde la primera recepción con el archivo de presentación íntegro. Los tiempos son del caso, incluyen la preparación del puesto y el cierre y dependen de la carga de esta PC.

| Caso y libro            | Hecho medido y recuperación                                                                                                                                                                                                                                                                     | Paquetes Yamcs | Duración | Alcance                                                                                                                                                                                                         |
| ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------: | -------: | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CYB-02 · `d92c85298ea9` | Caída de nginx a T+10 s. A T+30 s seguía visible la TM 2, con 25 s de antigüedad. Ingeniería terrestre comprobó la diferencia, repuso la configuración, validó y arrancó el servicio. Zabbix pasó de 0 a 1. Llegaron las TM 8 y 9.                                                              |              4 |  80,86 s | [Receptor restablecido](forense/receptor.png). Se comprobó el retorno HTTP y el cierre del problema. No se reconstruyeron muestras perdidas.                                                                    |
| CYB-03 · `70c365fa06eb` | La [cuenta efímera](forense/cuenta.png) tenía una sesión. Análisis recibió 403 al intentar revocarla. Administración confirmó dos acciones en **Mis accesos**. La sesión pasó a cero y la cuenta quedó suspendida. Se comprobaron eventos administrativos y las reglas 110725, 110747 y 110748. |              4 | 112,42 s | Cuatro puestos con MFA. El factor se registra durante la preparación real de la identidad. A T+10 s se abre la observación. El objetivo pertenece al proveedor de aula y no tiene autoridad para emitir mandos. |
| CYB-05 · `8f2980900a8b` | La revisión B alteró el hash con origen directo. En TM 21 se mostraron y recibieron los mismos 21,7844 °C. Hubo [acuse entre puestos](forense/acuse.png), custodia, reposición, eventos 550 `1797227023.1204` y `1797227028.2385` y contraste en TM 22.                                         |             22 |  74,48 s | Control del efecto de la configuración. Una modificación de archivo puede dejar intactas las mediciones.                                                                                                        |
| CYB-06 · `3cc8a36feb98` | La TM 2 acumuló 85 s de antigüedad. Se localizó la directiva con `grep`, se corrigió con `ed`, se comprobó la sintaxis y se reinició nginx. Zabbix pasó de 0 a 1. La primera recepción posterior fue la TM 20. El calefactor seguía comprometido.                                               |             25 |  75,78 s | Se verificó el aislamiento térmico y se midieron 33,04788 °C en la TM 42. El archivo conserva el hueco.                                                                                                         |
| CYB-07 · `eb0ce2819bf6` | Se mantuvo la recepción de TM hasta la secuencia 6 mientras estaba pausado el consumidor de estado. Control obtuvo 403 al intentar reanudar. Análisis documentó el intervalo y confirmó la reanudación. La separación de las sondas observadas fue de 9,617 s de reloj civil.                   |              6 |  76,67 s | [Verificación del puesto](forense/sonda.png) con sonda nueva, agente activo y Zabbix vigente. No se interrumpió la adquisición del receptor ni se afirmó cobertura del hueco.                                   |
| CYB-08 · `2e98853591e8` | Mantenimiento de Córdoba a T+10 s, habilitación desde Estaciones y confirmación en TM 5 a T+20 s.                                                                                                                                                                                               |              3 |  68,28 s | Se comprobó la política de disponibilidad del simulador. El equipo físico de una estación queda fuera del alcance.                                                                                              |

CYB-04, CYB-09 y CYB-10 se gestionan en el [módulo de continuidad](../../socl/campus/continuidad.py). Su validación se registra por separado en la [matriz](matriz.md).

### Correcciones durante el ensayo

El primer intento del piloto aislado falló al iniciar `top`. Se incorporó la definición mínima del terminal en el huésped y se repitió con éxito. Un primer lote de navegador terminó durante CYB-02 antes de producir un resultado verificable y sin diagnóstico del proceso hijo. Se pasó a recoger explícitamente su salida acotada y a iniciar las sesiones de los puestos en serie. Se repitió el ensayo en copias nuevas. El intento inicial queda fuera de los resultados y no se atribuye una causa sin registro.

El primer intento de la guardia integral se interrumpió al buscar un indicador de una versión anterior de Meridiano. Se actualizó el selector a la fila `TCS_BAT_A` de Telemetría y se repitió el recorrido completo en otra copia. No se reutilizaron eventos ni capturas entre libros.

Las capturas de la primera prueba de CYB-01 preceden al ajuste de identidad visual SOC-L. Las de los otros ejercicios recogen la revisión posterior del Hub. Sólo se incluyen capturas revisadas, con las cuentas de prueba ocultas. Los seudónimos de intervención y los identificadores de los libros temporales se conservan para correlación.

## Reproducir de forma controlada

Los pilotos contra servicios son optativos. Requieren el entorno Windows y SOCL-Lab preparado, los recursos locales validados del proyecto, la copia fría `cierre-01`, el agente de Wazuh, Chromium de Playwright y el perfil que puede abrir el respaldo. La estación crea un espacio desechable por caso. El ensayo completo usa instancias de validación en direcciones de loopback separadas. Reservá los puertos de prueba mientras dura.

| Alcance                             | Dirección                               |
| ----------------------------------- | --------------------------------------- |
| Emisor y administración de la copia | `127.0.0.5`, 18082 y 19082              |
| Yamcs de prueba                     | `127.0.0.9:18090`                       |
| Hub                                 | `127.0.0.10:8766`                       |
| Identidad objetivo de CYB-03        | `127.0.0.12`, 18086, 19086 y 18087      |
| Paneles de lectura del piloto       | `127.0.0.43:18083` y `127.0.0.44:18444` |

El [piloto de Linux](../../tests/test_forense9_real.py) y el piloto web reservan las direcciones de panel de la tabla en su propio proceso y fallan si están ocupadas. La sustitución temporal del mapa de direcciones termina al cerrar el piloto. No es necesario detener el Campus, cambiar sus puentes ni reutilizar sus cuentas. El navegador admite sólo los orígenes de prueba. La administración del objetivo de CYB-03 pasa por el servidor de validación.

Desde PowerShell en la raíz del proyecto, usá la línea del alcance elegido. Las tres últimas ejecutan servicios y sólo se usan de una en una. El ensayo de CYB-01 sin `--panel` sigue comprobando FIM en el gestor y la interfaz de Zabbix.

```powershell
$env:TEMP = $env:TMP = $env:TMPDIR = "$PWD\.local\tmp"
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -B -m unittest tests.test_forense9 tests.test_rango8 tests.test_tierra6 tests.test_tierra7 tests.test_tierra8_acceso tests.test_continuidad8 -q
.\.venv\Scripts\python.exe -B -m tests.test_forense9_real
.\.venv\Scripts\python.exe -B -m tests.aceptacion9_forense --caso CYB-01 --panel
.\.venv\Scripts\python.exe -B -m tests.aceptacion9_forense --caso CYB-02 CYB-07 CYB-03 CYB-05 CYB-06 CYB-08
```

Los resultados quedan en `.local/etapa9/forense/<lote>`. Para validar un caso con navegador, comprobá el código final del proceso y `resultado.json`. Las capturas y `navegador.json` se generan antes del cotejo final de Yamcs y la reapertura del libro. El [orquestador](../../tests/aceptacion9_forense.py) comprueba la instancia de prueba, crea cuentas temporales, coteja el archivo y retira las cuentas al terminar. Los perfiles del navegador son temporales. El [ensayo en Chromium](../../tests/aceptacion9_forense.cjs) limita las solicitudes del navegador a los orígenes de ensayo. No se persisten perfiles ni trazas de red como evidencia.

Se probaron localmente 55 casos de contrato y regresión. Cubren las denegaciones por puesto, las entradas del editor, el cierre de consola, el fallo de comunicación, la integridad de la evidencia y la espera de una nueva muestra. La evaluación de facilidad de uso por participantes queda abierta.

Véanse también los informes de [identidad](identidad.md) y [supervisión del segmento terrestre](tierra.md) para las pruebas específicas de los proveedores y tableros.
