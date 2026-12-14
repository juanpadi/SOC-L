# Rendimiento de la estación de Tierra

El 14 de diciembre de 2026 se midió el arranque frío de copias independientes de `cierre-01` en SOCL-Lab, con datos transitorios en G. En esta prueba «frío» significa que cada caso abre una raíz, servicios, cuentas de ejercicio e índices nuevos. El anfitrión y WSL estaban encendidos. La caché de archivos del sistema se dejó intacta.

## Dónde se iba el tiempo

La [medición de referencia](tierra.md#rendimiento-medido) había dado 37,031 s hasta abrir Tierra en Cyber Range y 42,219 s adicionales en el primer pedido de Wazuh Dashboard. Para localizar las esperas se repitió el arranque con marcas de tiempo externas alrededor de la apertura de la copia y marcas monotónicas transitorias dentro del proceso Linux. En esta segunda corrida, `2c4a88c8af583846df4187ebcb828107`, Tierra tardó 37,43 s. Los siguientes tiempos están redondeados.

| Fase observada | Duración aproximada |
|---|---:|
| Verificación del respaldo, hash, transmisión, extracción y montajes de la raíz desechable | 9,3 s |
| Terminal, red privada y servicio de recepción | 1,5 s |
| Autorización y arranque del gestor Wazuh, en paralelo con 3,04 s de Zabbix | 9,3 s |
| Alta de la sonda y primera muestra HTTP confirmada | 5,0 s |
| Espera restante hasta que el agente estuviera conectado y terminara la pasada FIM | 5,5 s |
| Panel, privilegios del lector, puente local y comprobación del enlace | 6,8 s |

El cronómetro independiente del visor empezó con el primer pedido de creación y terminó cuando el gestor Linux devolvió disponibilidad verificada. Tardó 36,99 s sin contar el puente de Windows. El muestreo cada 310 ms mostró 12,75 s de Indexer, políticas e índices, 15,23 s de Dashboard hasta la página de inicio de sesión, 8,39 s para crear vistas y preferencias mediante solicitudes individuales y unos 0,62 s de comprobaciones finales. Las corridas completas incluyen el puente y el sondeo del cliente de Windows. Estas cifras no se deben sumar entre corridas.

**Operations ya omitía los procesos de Wazuh.** En una prueba sin Cyber Range, `4da12db18b66300322b93054582de1ca`, la estación tardó 37,39 s. Se cronometraron 15,988 s en una sola llamada a `socket.getfqdn` durante la apertura del puente de Zabbix sobre una dirección IPv4 local. Es una espera variable que depende del equipo. No se atribuyó al arranque de PostgreSQL ni a una supuesta carga de Wazuh.

## Cambios

1. Los puentes conocen de antemano sus direcciones numéricas. Se enlazan mediante [TCPServer.server_bind](https://docs.python.org/3/library/socketserver.html#socketserver.TCPServer.server_bind) y conservan el nombre numérico y el puerto real del socket. Así se evita la [consulta inversa de HTTPServer](https://github.com/python/cpython/blob/3.12/Lib/http/server.py#L128-L133). Siguen vigentes la comprobación de Host, los orígenes, los permisos, el tope concurrente y la prohibición de reutilizar la dirección.
2. El alta de la sonda, las métricas y el tablero de Zabbix comienza cuando su API está disponible, en paralelo con el arranque del gestor. La [recarga de caché de configuración](https://www.zabbix.com/documentation/7.0/en/manual/concepts/server) sólo se pide al servidor de la copia mediante su fichero privado. Se envía una primera lectura real del enlace. La API aún debe confirmar una muestra fresca, el estado correcto del servicio y la presencia del enlace.
3. En Cyber Range se puede iniciar el agente cuando el gestor ya escucha dentro del espacio de red privado y se comprobó su alta única. Antes de entregar el segmento se exige también el éxito de la secuencia oficial de arranque, el agente conectado y la primera pasada FIM completa.
4. La provisión privada del Dashboard registra las mismas seis vistas de datos usando la ruta nativa `POST /api/saved_objects/_bulk_create`. La implementación instalada está en `src/core/server/saved_objects/routes/bulk_create.js` de Wazuh Dashboard. La respuesta se verifica objeto por objeto, incluyendo tipo, identificador y atributos. Un lote incompleto, modificado, duplicado o con un error impide declarar el visor listo. La ruta de escritura no queda autorizada al participante.

También se ensayó iniciar Dashboard al mismo tiempo que Indexer. En ese piloto se llegó a la pantalla de acceso en 28,43 s frente a 27,98 s del arranque ordenado. Se mantuvo el orden original para evitar intentos de conexión antes de aplicar las políticas del Indexer. El primer ensayo del lote rechazó una respuesta que sólo contenía el estado HTTP. Se corrigió el cliente de aprovisionamiento para comprobar el cuerpo completo con TLS.

No se guardan copias descifradas para el turno siguiente ni se clonan bases después de iniciar servicios o generar identidades. La raíz restaurada incluye permisos, datos de servicios y material de autenticación. Compartirla como caché exigiría otro límite de confianza. Una futura preparación anticipada debe asignar cada copia a un solo ejercicio, invalidarla al cancelar o cambiar de práctica y completar las comprobaciones antes de ofrecer acceso. Este ensayo no contabiliza como ahorro el tiempo que pueda transcurrir antes de que el usuario solicite el servicio.

## Repetición con el cambio aplicado

Se realizaron dos aperturas completas, en orden, con un perfil nuevo de Playwright y una copia exclusiva para cada una. La hora de la prueba y las capturas privadas se conservan junto a cada `.local/etapa8/tierra/<ejecución>/visor.json`.

| Medida | Operations `f894d675f56124925bb8a8e7c231e5b2` | Cyber Range `0da37236f0ec074c61c33b869a6ac6d1` |
|---|---:|---:|
| Tierra lista desde la solicitud de apertura | 21,047 s | 28,828 s |
| Zabbix disponible / sonda configurada desde el inicio de la fase paralela | 3,099 / 8,218 s | 3,037 / 8,009 s |
| Escucha / finalización del arranque oficial del gestor desde el inicio de la fase paralela | No activado | 5,452 / 10,410 s |
| Espera adicional al pedir Indexer y Dashboard | No solicitado | 31,250 s |
| PSS inicial / final del espacio de procesos Linux | 197576 / 206534 KiB | 451479 / 1814001 KiB |
| CPU acumulada inicial / final del espacio de procesos Linux | 15,31 / 18,60 s | 22,74 / 108,92 s |

En Cyber Range la espera inicial bajó 8,203 s y la del visor 10,969 s frente a la referencia. Sumando ambas esperas se pasó de 79,250 a 60,078 s, una reducción del 24,2 %. Esta suma excluye el trabajo de navegación entre ambas solicitudes. El perfil interno del visor marcó 14,124 s hasta aplicar las políticas, 14,872 s hasta preparar los índices, 27,700 s hasta obtener la pantalla de acceso, 28,064 s hasta confirmar el lote y 30,831 s hasta verificar el lector. Son hitos acumulados. El cliente de Windows vio el resultado en su siguiente consulta.

En ambos casos volvieron intactas las tres tramas de 954 bytes y se comprobó la recepción en Zabbix. Pasaron sus seis vistas y cuatro rechazos. Cyber Range verificó también las ocho vistas y siete rechazos de Wazuh, las dos alertas FIM 550 por cambio y restitución, y los tres esquemas auxiliares vacíos con HTTP 403 al leer o actualizar documentos. Ambos lectores recibieron HTTP 403 al revocar el permiso. En los navegadores hubo cero errores de JavaScript, solicitudes externas y denegaciones imprevistas.

**Límite del resultado.** Cada tiempo corresponde a una muestra del equipo en uso, sin borrar cachés del sistema ni detener otras cargas. El arranque en frío sigue excediendo los objetivos de 15 y 20 s. La nueva consulta al mismo visor ya listo dio 0,0000 s con redondeo a cuatro decimales. No mide un cambio de escenario. Las cifras de Tierra excluyen el arranque de Keycloak, el Hub y el resto de componentes externos a `estacion(atendida=False)`. Las lecturas de CPU y PSS incluyen servicios de la copia, sin el navegador ni Windows, y no son máximos.

## Cómo repetir

Con el entorno ya instalado y la copia verificada, desde la raíz del proyecto en una ventana de CMD de ensayo, ejecutar por separado con los puentes libres. La primera orden prepara el entorno local sin instalar dependencias.

```bat
call scripts\entorno.cmd local
.venv\Scripts\python.exe -B -m integraciones.tierra.visor --validar-copia cierre-01 --investigar --solo-zabbix
.venv\Scripts\python.exe -B -m integraciones.tierra.visor --validar-copia cierre-01 --investigar
```

El lanzador habitual emplea las direcciones de bucle local `127.0.0.13` y `127.0.0.14`. Para coexistir con otros ensayos, sólo el proceso de medición sustituyó esas direcciones por `127.0.0.33` y `127.0.0.34`. Se instrumentó `socket.getfqdn` en ese proceso para abortar ante cualquier resolución inversa por esa vía. En las pruebas de regresión, `tests/test_tierra9_rendimiento.py` comprueba el enlace de ambos puentes, el rechazo de un lote inconsistente y el cierre ante errores de las ramas de arranque. Pasaron las 45 pruebas de los módulos `test_tierra6`, `test_tierra7`, `test_tierra8_acceso`, `test_tierra9_vistas` y `test_tierra9_rendimiento`.

## Segunda pasada exclusiva de Operations

El perfil anterior de Operations confirmó que el gestor y el agente permanecían apagados, pero la extracción aún escribía sus directorios. Se desglosó una nueva apertura completa de 20,637 s sobre la ruta anterior de Operations. Las marcas en Windows y dentro del espacio Linux usan cronómetros separados.

| Tramo de referencia | Duración |
|---|---:|
| Apertura del paquete con autenticación y verificación del manifiesto | 1,320 s |
| SHA-256 adicional del componente Linux en Windows | 0,184 s |
| Transferencia por el canal local | 0,889 s |
| Extracción del tar comprimido | 6,807 s |
| Preparación de la red y del receptor | 1,258 s |
| Arranque y validación de Zabbix | 3,081 s |
| Configuración del tablero y espera hasta la primera muestra válida | 4,984 s |
| Alta del lector, comprobaciones locales y confirmación en Windows | Aproximadamente 1,56 s |

La tabla omite operaciones menores y parte de la inicialización del proceso. La recepción y el cálculo del hash en Linux transcurren durante la transferencia. No se suman dos veces. La parada de esta copia tardó 1,150 s.

### Qué se puede evitar

Sólo en el receptor profesional con `cyber=False` se omite materializar `var/ossec`, `var/lib/wazuh-indexer` y `var/lib/filebeat`. Las exclusiones literales se anclan a la raíz del archivo. El proceso comprueba que los tres directorios están ausentes después de aislarse. [GNU tar](https://www.gnu.org/software/tar/manual/tar.pdf#page=151) mantiene la extracción con permisos, propietario numérico, ACL y atributos extendidos. Se le indica como filtro fijo el [descompresor gzip de Python](https://docs.python.org/3.12/library/gzip.html#command-line-interface) ya instalado, ejecutado en modo aislado. No intervienen nombres del usuario ni entradas del ejercicio en esa orden. Si cambia la orden de extracción del restaurador, el arranque reducido se interrumpe hasta revisar la compatibilidad.

También se comprueba antes si ya respondió cada proceso hijo. La primera pausa entre intentos es de 40 ms y aumenta hasta el máximo anterior de 600 ms. Se conservan los plazos y la comprobación de vida del hijo. El sondeo de salud de la misión conserva sus intervalos. La validación del lector nativo y la espera de la primera muestra HTTP usan sesiones separadas en paralelo. Se transmite el estado observado de la interfaz, incluso si señala una caída. Para abrir el turno siguen haciendo falta el lector comprobado, la muestra reciente del servicio y la confirmación del enlace en Zabbix.

### Qué se sigue verificando

En cada inicio se autentica el paquete cifrado, se validan el inventario y los hashes de todos los componentes y se contrasta nuevamente el SHA-256 de Linux en ambos extremos del canal. Sólo después se extrae la copia. Gzip es un flujo secuencial. Aunque se excluyan rutas hay que descomprimir los bloques anteriores a los datos de PostgreSQL y al inventario final de paquetes. Una raíz reutilizable ya descifrada introduciría persistencia de credenciales y datos entre turnos. No se mantiene esa raíz, no se modificó el respaldo y no se abreviaron los controles de versiones, montaje, permisos o red. Cyber Range y la ruta heredada siguen solicitando la extracción completa.

### Dos recorridos finales de Operations

| Medida | `7bddfec43a730b7bda4dda2677796ec9` | `01deefc6489c21da813c6fc8c4f57853` |
|---|---:|---:|
| Arranque frío de Tierra | 15,906 s | 15,000 s |
| Extracción | 4,494 s | 4,203 s |
| Zabbix listo desde el comienzo de la fase paralela | 1,732 s | 1,563 s |
| Sonda y lector verificados desde el mismo origen | 7,372 s | 7,297 s |
| PSS inicial en KiB | 195524 | 186940 |
| CPU inicial del espacio de procesos en segundos | 11,03 | 10,53 |

Para el primer recorrido se reservó `127.0.0.31`. Un intento anterior alcanzó la recepción de las tres tramas en ese origen, pero el visor lo rechazó antes de iniciar la navegación. Se sustituyó en memoria exclusivamente la dirección de prueba `.33` por `.31` en el proceso de Playwright. El segundo recorrido utilizó el origen `.33` admitido por el visor sin modificarlo. Ambos recorridos completos confirmaron tres tramas íntegras, seis vistas, cuatro rechazos administrativos, la revocación con HTTP 403 y cero solicitudes externas o errores JavaScript. La validación focalizada quedó en 50 pruebas al incluir `tests/test_tierra9_arranque.py`.

Frente a los 21,047 s del primer ciclo de Operations, la mejora observada fue de 5,141 a 6,047 s. El resultado no garantiza una apertura inferior a 15 s ni un cambio completo de práctica inferior a 20 s. La transición del Campus incluye además el cierre del turno anterior y el arranque y las pruebas de otros servicios.

## Tercera pasada de Operations

El siguiente cuello de botella era esperar a que Zabbix incorporase la sonda después de iniciar el servidor. PostgreSQL, PHP y nginx ya estaban activos y el procedimiento de continuidad ya había comprobado las cuentas y las series recuperadas. En ese punto la [API de Zabbix](https://www.zabbix.com/documentation/7.0/en/manual/api) permite dar de alta la estación, la sonda, los elementos, las dependencias y el tablero en la base aislada. Al [iniciar el servidor](https://www.zabbix.com/documentation/7.0/en/manual/concepts/server) esos elementos forman parte de la primera lectura de configuración. Cyber Range y el modo heredado conservan su orden de arranque.

Para que este cambio se mantenga acotado se comprueba tanto la fase del restaurador como la orden exacta del servidor. El alta tiene que completarse una vez. Si cambia la secuencia o falla un paso posterior, se interrumpe la apertura. Las credenciales, los perfiles de lectura y las comprobaciones de conectividad del restaurador siguen vigentes. Los permisos de escritura necesarios para definir la sonda permanecen dentro del proceso que crea la copia.

La extracción de Operations usa un factor de bloqueo de 256 registros de 512 bytes. La consulta de la primera muestra de la API espera 225 ms entre intentos durante los cuatro primeros segundos. Después, el intervalo aumenta hasta 600 ms. La sonda sigue midiendo cada dos segundos. Se mantiene el requisito de una muestra posterior al inicio de la comprobación, reciente y coherente con el estado del servicio y de la alarma. Para evitar consultar el canal antes de la primera instantánea se espera su señal hasta 350 ms. Si esa señal tarda más, el cliente continúa comprobando la salud y el enlace. El vencimiento de la espera breve no autoriza el acceso.

| Medida en frío | `937b7d55ca32a53223703a5c35dfda70` | `812225ae86cc24b31d71d07f369ee7f9` |
|---|---:|---:|
| Tierra abierta con muestra y enlace confirmados | 11,750 s | 11,578 s |
| Extracción | 3,738 s | 4,107 s |
| Zabbix, incluido ahora el alta de los elementos | 2,369 s | 2,571 s |
| Sonda y lector verificados desde el mismo origen | 4,594 s | 4,020 s |
| PSS inicial en KiB | 185915 | 185364 |
| CPU inicial del espacio de procesos en segundos | 9,66 | 10,06 |

Ambas ejecuciones usaron el visor sin modificaciones en `127.0.0.33`. En cada copia se transportaron tres tramas íntegras. El navegador verificó las seis vistas de Zabbix, los cuatro rechazos administrativos y el HTTP 403 tras revocar el acceso. Hubo cero errores JavaScript, solicitudes externas o denegaciones imprevistas. Las dos copias se cerraron. Se superaron 51 pruebas focalizadas incluyendo los casos de alta incompleta, duplicada o fuera de fase, orden distinta y fallo posterior del servidor.

Frente a los 15,000 y 15,906 s anteriores, la estación aislada ganó entre 3,250 y 4,328 s en estas muestras. Son observaciones en este equipo. El [tiempo del cambio completo en Campus](preparacion.md) incluye otros procesos y debe medirse con su propio reloj.
