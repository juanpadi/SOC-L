# Yamcs · evidencia de integración del transporte

**Ciclo del piloto `d726971b576a` · salida 0 · fuentes `bc40858`**. Se ejercitó una instancia real de Yamcs Server 5.14.2 con Java 17 en el directorio privado `.local/etapa7/verificacion-yamcs`. La [aceptación de los escenarios A–H](pruebas.md) registra por separado la intervención del receptor Linux, del operador, de Dirección y de las reglas de ejecución de la nave.

## Alcance y método

El [piloto Python](../../integraciones/yamcs/avanzado/prueba.py) abrió una copia descartable de Keycloak desde `cierre-01`, dio de alta dos cuentas sintéticas y un cliente confidencial exclusivo en esa copia e inició Yamcs en `127.0.0.9:18090`. El [ensayo Playwright](../../integraciones/yamcs/avanzado/ensayo.cjs) abrió la interfaz oficial, autenticó cada cuenta mediante Keycloak y MFA en contextos separados de Chromium y operó contra la API nativa con la sesión del navegador. Las emisiones se hicieron por el [endpoint de mandos](https://docs.yamcs.org/yamcs-http-api/commands/issue-command/) desde ese contexto. Al cerrar se retiraron las identidades de prueba y la copia del proveedor.

La fuente fue el [modelo térmico reproducible](../../integraciones/ingenieria/ensayo.py) en memoria. La entrada inicial siguió el orden de secuencias `1…18, 18, 19, 20`. La segunda entrega de 18 conservó exactamente la misma generación. Se reinició el servidor con el mismo ciclo para comprobar la persistencia sin reenviar el conjunto. El ensayo de transporte carece de autoridad para ejecutar órdenes de vuelo y devuelve un rechazo explícito a cada petición válida.

## Observaciones

| Comprobación                        | Resultado observado                                                                                                                                                                                                                                                                                                                                             |
| ----------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Identidad y catálogo                | Control obtuvo `Lector` y `Emisor`. Observación obtuvo `Lector`. Ningún sujeto era superusuario. Ambos leyeron 12 listas y 16 definiciones de comando.                                                                                                                                                                                                          |
| Procesador                          | `seq=20` con 21 entregas. Los 138 valores y los 138 códigos de calidad leídos por `parameters:batchGet` coincidieron con la referencia en ambas sesiones.                                                                                                                                                                                                       |
| Anomalía térmica                    | `TCS_BAT_A=48.82794` °C, `TCS_BAT_B=48.94794` °C, `TCS_BAT_ON=true`, `OBC_MODE=SAFE`. El archivo de alarmas devolvió `TCS_BAT_A`, `TCS_BAT_B` y `ADCS_ERROR`.                                                                                                                                                                                                   |
| Marcas de tiempo de la secuencia 20 | Generación simulada `2026-12-12T15:01:35.000Z`, recepción `2026-12-12T15:01:35.250Z`, edad 250 ms. El valor civil de referencia también es sintético.                                                                                                                                                                                                           |
| Despacho                            | Se recibieron cuatro peticiones con el sujeto de Control, sus tipos y sus valores originales. `SYS_QUERY` sin argumentos, `SYS_MODE` con `NOMINAL`, `EPS_CHANNEL` con `AUX` y `false`, `PAY_ACQUIRE` con `CASO7` y prioridad 1.                                                                                                                                 |
| Límites                             | `PAY_ACQUIRE` con prioridad 9 produjo HTTP 400. `SYS_QUERY` desde Observación produjo HTTP 403. Ninguno llegó al canal de solicitudes.                                                                                                                                                                                                                          |
| Reinicio                            | Tras detener y volver a iniciar, `/api/archive/austral/packets` devolvió los 21 paquetes. Se verificaron decodificación completa, ordinal, generación y recepción. La [reproducción](https://docs.yamcs.org/yamcs-http-api/stream-archive/list-parameter-history/) con `source=replay` devolvió las 21 secuencias en el orden esperado, incluida la repetición. |
| Historial de TC                     | Persistieron cuatro entradas con `CommandComplete_Status=NOK` y cuatro comprobantes finales del canal. No se volvió a ofrecer una solicitud ya respondida.                                                                                                                                                                                                      |
| Sesión técnica                      | Se adelantó el vencimiento local del token en memoria y se comprobó la renovación contra Yamcs. El registro privado mostró dos inicios de sesión del monitor en dos procesos sucesivos para cinco consultas de enlaces y cinco de alarmas.                                                                                                                      |

### Verificación de huecos y recuperación

Se usó como referencia `t` el instante de generación de la secuencia 20. El ensayo suministró al adaptador estados de contacto y disponibilidad de servicio. El procedimiento que detiene un servicio terrestre real corresponde al [caso C integrado](pruebas.md).

| Estímulo después del reinicio                           | Respuesta leída en Yamcs                                                                                                                             |
| ------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| Reloj `t + 20 000 ms`, sin contacto y sin servicio      | Edad 20 000 ms, `GND_STALE=1`, `GND_LOSS=0`.                                                                                                         |
| Mismo reloj, con contacto y sin servicio                | `GND_LOSS=1`. El total permanece en 21.                                                                                                              |
| Entrada 24, servicio recuperado y reloj `t + 20 250 ms` | 22 entregas, 3 huecos internos, `GND_LOSS=0`.                                                                                                        |
| Entrada 23 demorada y reloj `t + 21 250 ms`             | 23 entregas, una secuencia fuera de orden, una tardía, un duplicado acumulado y dos huecos restantes. Edad 1 250 ms respecto de la generación de 24. |

### Recursos

Una lectura de `Get-Process` sobre el PID de la segunda JVM, justo después de anunciar disponibilidad, mostró 172 351 488 bytes de conjunto de trabajo, pico acumulado de 188 112 896 bytes y 4,38 s de CPU acumulados. La medición excluye el compilador, Keycloak, Chromium y los demás procesos del centro. La [configuración de la JVM](../../integraciones/yamcs/servidor/__init__.py) establece un máximo de 384 MiB de heap y tres procesadores visibles. La memoria nativa de RocksDB queda fuera de ese límite de heap.

## Repetición en el laboratorio preparado

Se necesitan el entorno Python del repositorio, Java privado, Node y Chromium locales, la copia de continuidad `cierre-01`, `.local/etapa3/instancia/yamcs-5.14.2-win64.zip` y `.local/etapa3/ecj.jar`. El arranque comprueba ambos binarios frente a las [huellas fijadas](../../integraciones/yamcs/instancia/ensayar.py). Reservá los puertos de validación antes de repetir el piloto. La aceptación integrada usa esos mismos orígenes.

```powershell
# Abrí PowerShell en la raíz del proyecto.
$env:TEMP = $env:TMP = $env:TMPDIR = "$PWD\.local\tmp"
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -B -m unittest tests.test_yamcs7 -v
.\.venv\Scripts\python.exe -B -m integraciones.yamcs.avanzado.prueba
```

Las [13 pruebas unitarias](../../tests/test_yamcs7.py) pasaron en el corte de la integración. Cubren conservación del perfil, cobertura de listas y definición de argumentos, separación de proveedores, vinculación de mensajes al ciclo y a la ruta, alteración de acuses, reentrega y revocación de permisos, reloj, renovación de sesión y ausencia de claves en claro en la configuración. Se ejecutan sin conectarse a servicios.

El piloto crea un ciclo nuevo y conserva su archivo de ensayo. Se verificó un reinicio coordinado. No se indujo pérdida súbita de alimentación, corrupción de RocksDB ni indisponibilidad física de G. Para operación y conciliación consultá el [manual del servidor](yamcs.md).
