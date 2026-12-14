# Evidencia de administración del segmento terrestre

Se completaron los tres casos D, E y F sobre instancias descartables. La observación procede de procesos, archivos, navegador, interfaces de red y API en ejecución. La clasificación de la situación como incidente y el impacto sobre la misión forman parte del planteo didáctico. El [manual de aula](tierra.md) describe las alternativas de intervención manual.

## Reproducción

```bat
scripts\Tierra.cmd validar --copia cierre-01
```

El ensayo requiere los componentes locales y una copia de continuidad compatible con la instalación. La ejecución crea tres identidades sintéticas nuevas y completa sus altas TOTP en perfiles separados de Chromium. El cliente automatizado sólo admite los orígenes de Keycloak y del retorno de ingeniería en el aula. [El controlador](../../integraciones/tierra/ejercicio.py) aborta si una condición obligatoria no se confirma. La secuencia E, D, F permite comprobar la autorización de ingeniería antes de alterar el servicio y la red.

### Sesión de referencia

| Dato                                 | Medición                                                                                                 |
| ------------------------------------ | -------------------------------------------------------------------------------------------------------- |
| Cierre UTC                           | 13 de diciembre de 2026, 20:06:21.617                                                                    |
| Registro local                       | `.local\etapa6\tierra\d12c5acc22bb1019c4117eeae8f8b091\resultado.json`                                   |
| SHA-256 del registro                 | `57b76db76584a4f20b8d77387038a0bc85648dcf626a6bb500ff794c9fc94b71`                                       |
| Versión y modalidad                  | `socl.ground.v1`, `validation=true`                                                                      |
| Duración de la corrida               | 92,50 s, incluida preparación y salida                                                                   |
| Base local                           | Copia `cierre-01`, SOCL-Lab en WSL2, PostgreSQL 16, Zabbix 7.0.32, Wazuh 4.14.11 y Keycloak 26.8.2       |
| Red del ejercicio                    | Dos extremos de un enlace virtual, cero rutas predeterminadas, servicio y agente disponibles al comenzar |
| Memoria proporcional Linux al inicio | 440 403 KiB, aproximadamente 430,08 MiB entre 110 procesos muestreados                                   |

La PSS suma las lecturas disponibles de `smaps_rollup` en el espacio privado de procesos tras comprobar las sondas. Es una muestra puntual. Quedan fuera la JVM Windows de Keycloak, el navegador, el resto del centro, el costo del núcleo y los picos de restauración. La medición de tiempo usa reloj monotónico. Las fuentes Windows y Linux tienen relojes distintos. La diferencia de fracciones de segundo entre mensajes no define orden causal.

## Casos verificados el 13 de diciembre de 2026

| Caso          | Evidencia de partida                                                                                                                                                                                                    | Intervención y criterio observado                                                                                                                                                                                                                                                                                                                                                                                         | Resultado |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------- |
| D · Servicio  | A las 20:06:10 UTC la API de Zabbix entregó valor `0` y problema activo. El enlace estaba arriba, faltaban el proceso y el socket y falló el GET. Se consultó el registro de nginx, con seis líneas.                    | Se repuso la configuración, se validó con `nginx -t` y se arrancó el servicio sin privilegios. Se comprobaron proceso, escucha, código HTTP 200 y cuerpo esperado. A las 20:06:12 UTC el dato de Zabbix era `1` sin problema activo.                                                                                                                                                                                      | Aprobado  |
| E · Identidad | Wazuh registró la regla `110725` a las 20:06:02.707 UTC ante `UPDATE_TOTP` de la cuenta sintética. Había una sesión activa y el usuario estaba habilitado. Se comprobó la denegación de consola al perfil de operación. | La [automatización del navegador](../../integraciones/tierra/validar.cjs) operó la consola administrativa oficial con una cuenta de seguridad nominada de ensayo. El cierre de sesiones y la deshabilitación respondieron HTTP 204. La auditoría registró ambas acciones del mismo administrador sobre la cuenta afectada. Quedaron cero sesiones y el usuario deshabilitado. Al volver al portal se pidió autenticación. | Aprobado  |
| F · Terminal  | El gestor recibió del agente la regla FIM `554` a las 20:06:12.388 UTC con la ruta de prueba.                                                                                                                           | Al bajar la interfaz de la estación se interrumpió HTTP, con proceso y escucha activos. Se trasladó el archivo autorizado, se comprobó su contenido y la ausencia del original, y se levantó la interfaz. Se constató la regla `553` a las 20:06:15.336 UTC, el retorno HTTP y una muestra nueva y saludable de Zabbix.                                                                                                   | Aprobado  |

La huella SHA-256 del texto de F es `8fd5290512915f16fb5e8e11440a0faf12834f1074a2dd0b42f0f4a89be945f8`. El control de custodia compara además el contenido completo. La captura privada `consola.png` de 52 221 bytes queda junto al registro, después del bloqueo de la cuenta de ensayo. No se distribuyen imágenes del proveedor, secretos, claves de segundo factor ni identidades de operadores reales.

Una corrida integral anterior de 89,45 s también superó D, E y F a las 19:58:30.086 UTC. La referencia de las tablas corresponde a la versión posterior, con comprobaciones de rendimiento, antigüedad, dependencia de falta de datos y lectura con el visor de Zabbix. La diferencia entre ambas duraciones depende del arranque y de la espera de las sondas.

## Comprobación adicional de la terminal de ingeniería

En una tercera copia se ejercitó la [terminal interactiva](../../integraciones/tierra/terminal.py) para D. Dos intentos auxiliares con un guion de navegador independiente agotaron la espera de ingreso sin llegar a ejecutar la intervención. Al usar el mismo flujo de navegador del validador para ingeniería se confirmó el ingreso real con MFA y OIDC. Las entradas de terminal y la justificación se suministraron por guion. No se ensayó el ingreso humano de las tres contraseñas.

El 13 de diciembre de 2026 a las 20:12:41 UTC el registro nativo indicó el cierre de nginx. La interfaz mantenía su dirección y estaba activa. El proceso y el socket estaban ausentes. El disparador de Zabbix pasó a problema a las 20:12:46 UTC. Tras la acción justificada de recuperación pasó a normal a las 20:12:50 UTC. La comprobación final de las 20:12:57 UTC encontró proceso, escucha y respuesta válidos, dato de un segundo de antigüedad y 0,135 ms en la sonda de rendimiento local. Se contaron nueve entradas de bitácora. Esta medición describe una red virtual local. La sesión se descartó sin publicar evidencia atribuible a un alumno.

## Alcance de la verificación

- Las once [pruebas unitarias](../../tests/test_tierra6.py) cubren identificación nominativa, permisos, cliente y sesiones ambiguas, revocación, vencimiento, exclusión de eventos ajenos, seudonimización, límites de distribución y comandos, evidencia incompleta, rutas, publicación por sesión, cancelación, pérdida de autorización durante la justificación y denegación de reconexión prematura o de comprobaciones con muestras viejas.
- La consola oficial se comprobó para lectura de sesiones, revocación, bloqueo y denegación al usuario afectado. El alta de usuarios en el aprovisionamiento usa la API. Las otras tareas de administración descritas en el manual no tienen una prueba individual de navegador en esta corrida.
- La configuración de ausencia de muestras en Zabbix quedó aceptada por la API. En esta secuencia se interrumpió el servicio y continuó la sonda. No se provocó una indisponibilidad de 60 s de la propia sonda. Los tiempos publicados para D corresponden a las muestras observadas por la API, sin atribuirles una latencia de detección universal.
- El entorno prueba una terminal Linux descartable y un enlace privado. No mide radiofrecuencia ni simula que una alerta FIM pruebe una intrusión. El caso E comprueba la sesión del realm de ejercicio. No implica que las aplicaciones federadas del centro hayan invalidado cookies.
- La copia y las reglas del aula se descartan al salir. Las incidencias de la sesión no pasan a los índices, al historial de Zabbix ni a las cuentas del laboratorio en servicio. Las vistas de operación y de ensayo se describen en el [manual](tierra.md).
