# Yamcs y los telecomandos de ÑANDÚ-1

**Alcance del incremento A.** La estación y el servidor de control gestionan una nave simulada. No existe salida de radio ni enrutamiento hacia otra misión. La [evidencia de transporte de la etapa 7](../etapa7/yamcs-pruebas.md) demuestra archivo, alarmas y reinicio. En esta etapa se ensaya la ruta completa de autorización, petición, verificación por telemetría e historial.

## Interpretar una orden

1. Tras ingresar en el puesto, abrí el servidor correspondiente al mismo ejercicio. Contrastá la identidad, el identificador de ciclo y el procesador `austral/realtime`. El [perfil de lectura](../../integraciones/yamcs/avanzado/roles.yaml) permite consultar la base de misión, alarmas, enlaces, paquetes, parámetros e historial. Sólo Control puede recibir también `Emisor`. El procedimiento para revisar cambios de acceso está en [Identidad](identidad.md).
2. En la interfaz oficial elegí un comando de `/Austral6` y comprobá su destino, sus argumentos y sus restricciones. La confirmación de la [API nativa](https://docs.yamcs.org/yamcs-http-api/commands/issue-command/) acredita una petición. El [motor de mandos de Yamcs](https://docs.yamcs.org/yamcs-server-manual/tc/) aplica el catálogo XTCE y las [colas](../../integraciones/yamcs/avanzado/command-queue.yaml). El único enlace de mando del ejercicio entrega esa solicitud al puesto mediante un [canal local autenticado](../../integraciones/yamcs/avanzado/Solicitud.java).
3. En el [puente del puesto](../../socl/centro/red.py) se verifican ciclo, tiempo civil, sesión y funciones vigentes. El libro conserva la relación entre el identificador nativo y la orden de SOCL. Una petición crítica viaja por `revision_independiente`. Permanece solicitada en **Meridiano** hasta que Dirección la aprueba y Control la libera. Los demás códigos viajan por `solicitudes`. La segunda firma se aplica en el puesto. El nombre de la cola no acredita esa aprobación.
4. Revisá en el historial los atributos `EjercicioSOCL` y `SolicitudSOCL`, el acuse de cada fase y el cierre `CommandComplete_Status`. Un acuse del enlace puede preceder a un rechazo del puesto o de la nave. Para confirmar un efecto contrastá `Verifier_Verificado_Status`, la orden del libro y las muestras anterior y posterior con calidad adecuada. Para investigar un rechazo contrastá el mensaje del verificador con los eventos del puesto y las condiciones de vuelo.
5. Si se interrumpe el enlace entre herramientas, conciliá los dos historiales antes de solicitar de nuevo la operación. Reprocesar el mismo identificador y emitir una nueva solicitud HTTP son acciones diferentes. Una segunda emisión legítima puede producir una nueva orden.

## Contrato de argumentos

La [base de misión](../../integraciones/yamcs/avanzado/catalogo.py) y las reglas del receptor se generan a partir del mismo [diccionario de la nave](../../socl/avanzado/diccionario.py). En una prueba controlada con 5.14.2, el constructor de comandos nativo aceptó una clave adicional a las definidas para `OBC_RESTART`. Conservó el argumento conocido. Por eso el servidor de SOCL registra [una extensión del servicio HTTP](../../integraciones/yamcs/avanzado/Servidor.java) que [valida el conjunto de argumentos](../../integraciones/yamcs/avanzado/Mandos.java) antes de delegar en el método oficial. Los JAR de Yamcs se conservan intactos.

La extensión requiere el destino del ejercicio y el perfil de emisión vigente. Comprueba todas las claves, enumeraciones, booleanos JSON, identificadores de producto y prioridades enteras de 1 a 3. Admite la representación decimal canónica que usa el formulario oficial para los enteros. Un valor incompatible devuelve HTTP 400 antes de ingresar a la cola. El puesto vuelve a validar argumentos y condiciones de la orden. La extensión depende de la API Java de 5.14.2. Al cambiar de versión hay que volver a verificar el registro del controlador, los tipos que envía la interfaz y el historial de una operación aceptada y otra denegada.

## Caso nominal y controles negativos

**Ciclo `a24980b85b86`, ejecución `acb891cccd76a6af`.** Se programó `PROCESS_HANG` a T+5 s para ensayar la recuperación. Las 17 órdenes de esta tabla recorrieron las fases de transmisión, recepción, aceptación, ejecución y verificación. La columna de muestra indica la secuencia posterior que registró el controlador. Cada fila se contrastó con la solicitud y la terminación `OK` del historial nativo. El ejercicio de adquisición se hizo dos veces para cubrir tanto la interrupción como la descarga.

| Orden | Código         | Argumentos de la prueba | Aprobación de Dirección | Muestra |
| ----- | -------------- | ----------------------- | ----------------------- | ------: |
| C0001 | `OBC_RESTART`  | proceso PAYLOAD         |                         |       3 |
| C0002 | `FDIR_ACK`     | alarma OBC_PROCESS      |                         |       4 |
| C0003 | `SYS_QUERY`    | sin argumentos          |                         |       5 |
| C0004 | `EPS_CHANNEL`  | AUX deshabilitado       |                         |       6 |
| C0005 | `TCS_SELECT`   | sensor B                |                         |       7 |
| C0006 | `TCS_HEATER`   | BAT, OFF                | Sí                      |       8 |
| C0007 | `TCS_ISOLATE`  | CAM                     |                         |       9 |
| C0008 | `COMMS_SELECT` | RX, lado B              | Sí                      |      10 |
| C0009 | `ADCS_WHEEL`   | rueda R                 | Sí                      |      11 |
| C0010 | `ADCS_MODE`    | NADIR                   |                         |      12 |
| C0011 | `PAY_ACQUIRE`  | PAUSA, prioridad 1      |                         |      13 |
| C0012 | `PAY_STOP`     | sin argumentos          |                         |      14 |
| C0013 | `PAY_ACQUIRE`  | ENSAYO, prioridad 2     |                         |      15 |
| C0014 | `PAY_DOWNLINK` | ENSAYO                  |                         |      22 |
| C0015 | `PAY_DELETE`   | ENSAYO                  | Sí                      |      27 |
| C0016 | `OBC_REBOOT`   | sin argumentos          | Sí                      |      29 |
| C0017 | `SYS_MODE`     | NOMINAL                 | Sí                      |      38 |

- Las seis críticas rechazaron la liberación prematura con HTTP 409 y la aprobación por Control con HTTP 403. Luego Dirección las aprobó desde otra sesión y Control las liberó.
- La reentrega de la solicitud firmada de `C0003` al puente conservó la revisión del libro. No se creó otra orden.
- `C0018`, `PAY_STOP` sin actividad, terminó rechazada. `C0019`, `SYS_MODE SAFE` sin aprobar, agotó el plazo simulado. Ambas cerraron con `NOK` en Yamcs.
- Recibieron HTTP 400 los 16 casos con clave sobrante, las 17 omisiones individuales de argumento y seis valores inválidos. El historial mantuvo exactamente 19 registros en ese punto.
- Tras renovar la identidad de Control se envió otra consulta y se retuvo el despacho del puente durante 31 s de reloj civil. Al superar el límite de 30 s quedó rechazada antes de ingresar al libro. El puesto conservó su revisión y el adaptador confirmó el rechazo. Este límite es independiente del plazo simulado de aprobación.

Se conciliaron **39 recepciones** con el libro y se verificó su integridad. El ensayo completo terminó con código 0 en 200,45 s, incluido el inicio y el cierre de las copias. El tiempo depende del equipo y de la carga. Los resultados corresponden a una ejecución aislada de esta revisión. Aplicar el cambio al puesto en servicio requiere su reinicio coordinado.

## Reproducción independiente

En una instalación preparada en G con el respaldo privado `cierre-01` disponible y las tres direcciones de validación libres, ejecutá desde la raíz del repositorio en PowerShell.

```powershell
$env:TEMP = $env:TMP = $env:TMPDIR = "$PWD\.local\tmp"
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -B -m integraciones.yamcs.avanzado.catalogo8
```

El [ensayo integrado](../../integraciones/yamcs/avanzado/catalogo8.py) restaura una copia temporal de Keycloak en `127.0.0.5`, crea cinco identidades sintéticas con MFA, inicia un receptor Linux desechable y usa un archivo independiente del servidor de Yamcs en `127.0.0.9`. El puesto de validación escucha en `127.0.0.10`. El [cliente Playwright](../../integraciones/yamcs/avanzado/catalogo8.cjs) abre las interfaces web y usa sus sesiones para realizar las solicitudes a las API. Esta prueba cubre esas API y la autenticación de las interfaces. El uso manual de cada control gráfico requiere una comprobación adicional.

La ejecución imprime hitos sin credenciales ni identificadores de personas. Al finalizar retira las cuentas temporales y deja el resumen en `.local/etapa7/aceptacion-catalogo/<ejecución>/resultado.json`. El archivo nativo se conserva bajo `.local/etapa7/catalogo-yamcs/data/<ciclo>`. Ambos son privados. La opción `--solo-identidad` realiza el ensayo de accesos sin enviar la secuencia de mando.
