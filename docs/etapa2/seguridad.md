# Fronteras de confianza y trazabilidad

El activo principal es la **capacidad del motor de decidir y justificar una intervención a partir de evidencia consistente**. La revisión se limita a esta simulación de uso local, a su código y a pruebas defensivas con archivos efímeros. Se usó [NIST IR 8401](https://csrc.nist.gov/pubs/ir/8401/final) para delimitar el segmento terrestre y el [análisis inicial](../seguridad-futura.md) como registro de las propuestas anteriores. No se auditó el sistema operativo, no se instalaron agentes y no se acredita cumplimiento normativo.

## Responsabilidad y confianza

| Frontera | Qué se valida | Qué se confía todavía |
|---|---|---|
| Navegador → [HTTP](../../socl/web.py) | Dirección remota y Host locales, origen de POST, JSON, tamaño, sesión vigente y CSRF. El [motor](../../socl/mission.py) exige operador, revisión corriente, catálogo e interbloqueos. | Usuario local, navegador, código de la aplicación y recursos cargados en el origen. |
| P0 → P1 | Canal propio de dos extremos, sesión de ejecución, secuencia y contrato cerrado del paso. Estado físico acotado, intervalo entero y orden de simulación permitida. | P0 decide la autorización. P1 ejecuta las ecuaciones y aporta el siguiente estado físico. |
| P1 → P2 | Canal unidireccional. P2 requiere correspondencia entre paso, presencia de lecturas y geometría recibida de P0. | La identidad de los extremos procede del arranque local. P2 recibe únicamente las lecturas del modelo por este canal. |
| P1 y P2 → P0 | Se validan los dos retornos por separado. P0 contrasta estado físico, transiciones, cobertura, secuencia y contenido del paquete. | Una evolución físicamente incorrecta pero coherente con los límites y las lecturas podría pasar. Se comparte la implementación de proyección y geometría. |
| P0 → [archivo](../../socl/archive.py) | Bloqueo exclusivo de escenario, transacciones SQLite, HMAC por cadena y checkpoint, orden y padrón autenticado. Verificación integral al abrir y a demanda. | Windows, usuario local, integridad del código y custodia de la clave. |
| Archivo detenido → [lote](exportacion.md) | Origen verificado en transacción, lista de campos, seudónimos, publicación atómica y huellas SHA-256. | El manifiesto puede ser reemplazado junto a los datos. La entrega es local. No se ha confiado el lote a ningún tercero. |

Los tres procesos usan **el mismo usuario de Windows**. La interfaz no entrega a los hijos sesiones, handles de SQLite ni claves del archivo. Esta separación permite observar fallos por componente. El sistema de permisos del anfitrión puede permitir al mismo usuario leer los ficheros de otros procesos. El laboratorio carece de aislamiento frente a un proceso hostil con esos permisos.

## Integridad durante el intercambio

[ipc.py](../../socl/ipc.py) limita el mensaje completo a **4096 octetos**. Usa [`send_bytes` y `recv_bytes(maxlength)`](https://docs.python.org/3.12/library/multiprocessing.html#connection-objects) para los mensajes de operación. La preparación de hijos mediante `spawn` es una operación confiada de la biblioteca de Python. El protocolo de aplicación sólo admite bytes autenticados y JSON.

- Cada arranque crea un `run_id` aleatorio de 128 bits y tres claves independientes de 256 bits, una por canal. Se entregan como argumentos internos de arranque, sin archivos nuevos de claves, argumentos de línea de órdenes ni secretos en los registros.
- El formato lleva 32 octetos de HMAC-SHA256 seguidos de un arreglo JSON ASCII canónico `["socl.ipc.v1",run_id,ruta,paso,carga]`. El HMAC cubre todos los bytes de ese arreglo. Se comprueba con [`hmac.compare_digest`](https://docs.python.org/3.12/library/hmac.html#hmac.compare_digest) antes de interpretar el contenido. Se vuelve a serializar con los valores esperados y se exige coincidencia exacta.
- El saludo de cada hijo usa el paso 0, su nombre y su PID. Los intercambios siguientes empiezan en 1. Las rutas `step`, `readings`, `window`, `state` y `packet` tienen sentidos fijos. La forma canónica distingue booleanos de enteros, descarta datos no finitos y rechaza claves duplicadas o sobrantes en los contratos cerrados.
- Sólo se espera una respuesta por ruta y paso. Una sesión anterior, otra dirección o un paso repetido, atrasado o adelantado se rechazan. La espera de lectura del saludo es de hasta 15 s por hijo y la de cada retorno de hasta 3 s. Los hijos esperan instrucciones sin límite mientras el reloj está en pausa. Estos límites son de lectura individual. No acotan la suma de un salto, el tiempo de escritura ni un bloqueo del anfitrión.
- El CRC-16 del [paquete sintético](ccsds-yamcs.md) comprueba errores accidentales en sus octetos. El HMAC del canal autentica el mensaje entre quienes poseen la clave. Ninguno aporta confidencialidad o prueba de autoría ante terceros.

## Seguir una orden hasta la muestra

En la [demostración de referencia](README.md), el registro `TC ACEPTADO` del aislamiento y su `TC VERIFICADO` comparten `tc_id` y `run_id`. El segundo apunta con `tm_seq=63` a la TM que confirma el calefactor apagado. Esa TM incluye en `trace` la ejecución, el paso y `packet_sha256`, calculado sobre los 76 octetos ya recibidos. Para repetir el cálculo usá el [ejemplo de reconstrucción](ccsds-yamcs.md#uso-y-comprobación). El lote de eventos conserva los identificadores de correlación y omite el cuerpo de la TM.

| Campo | Interpretación |
|---|---|
| `run_id` y `trace.step` | Intento de intercambio en una ejecución. Los pasos sin recepción avanzan el contador. La última TM puede corresponder a una ejecución anterior al reabrir en pausa. |
| `seq` de TM y de evento | Contadores independientes y persistentes. El contador de 14 bits del paquete se deriva sólo del primero. Las series conservan orden aunque coincida el tiempo. |
| `tc_id` y `tm_seq` | Orden aceptada y resultado observado. `tc_id` parte de la revisión de control. No se asigna a una denegación. |
| `utc`, `real` y `t` | Milisegundos simulados, instante real del evento en UTC y segundos de escenario. La edad de la TM se mide en tiempo de misión. |
| `archive_id` y `event_id` | Referencias del lote. Para restauraciones divergentes usá escenarios con nombres diferentes, como detalla el [contrato de exportación](exportacion.md). |

Un registro HMAC de archivo cubre el cuerpo completo, incluida la traza. Las etiquetas de cada serie encadenan su antecesora y las dos cabeceras quedan selladas en el punto de control. El verificador completo recorre todas las filas, incluso las que el navegador no muestra. La consulta ordinaria de historial no repite ese recorrido criptográfico en cada lectura. La verificación de SQLite con `quick_check` es complementaria y se usa al verificar por CLI, respaldar, recuperar y exportar.

## Fallos y riesgos residuales

| Prioridad de revisión | Control existente y riesgo que queda | Respuesta recomendada |
|---|---|---|
| Alta si se comparte la PC | Clave HMAC de archivo y SQLite residen juntas. Una copia íntegra antigua puede superar la verificación. El disco es un único dominio de fallo. | Usar únicamente en la PC de laboratorio confiada. Antes de abrir a otros equipos, diseñar custodia independiente, recibos de cabeceras y una recuperación en otro medio autorizado. |
| Alta antes de añadir consumidores | El servicio sólo escucha en loopback por HTTP. Open MCT realiza consultas, comparte origen y sesión, y la CSP permite `unsafe-eval` en `/mct`. La pestaña de ingeniería no constituye una identidad de sólo lectura independiente. | Usar el rol observador para el análisis sin mando. Conservar el límite local. Yamcs sólo se evalúa como lector de copias sin credenciales ni acceso al motor. |
| Media · acceso | Argon2id, cookie HttpOnly y SameSite Strict, sesión en memoria de una hora, origen y CSRF. El límite global de cinco fallos por minuto puede bloquear accesos legítimos y se reinicia al cerrar el servicio. La sesión caduca por plazo total, sin temporizador de inactividad. | Cerrar la sesión al abandonar el puesto. Revisar aislamiento y modelo de identidad antes de ampliar el alcance. Se contrastaron las [guías de sesión](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) y [CSRF](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) de OWASP. |
| Media · disponibilidad | Una caída de proceso se comprueba antes de operar y en el ciclo del reloj, incluso en pausa. Un proceso vivo que no responde se detecta al intercambiar. No hay supervisor externo ni garantía de tiempo real. | Un fallo de canal revierte la operación, pausa y emite `FALLO IPC` si el archivo lo permite. La acción afectada devuelve HTTP 503. Los mandos posteriores se rechazan y el historial íntegro sigue disponible. Detener y [recuperar](README.md#recursos-operación-y-recuperación). |
| Media · archivo o disco | Ante una anomalía de integridad se bloquean lecturas protegidas y escrituras, y se invalidan las sesiones al atender la solicitud. Un fallo del propio almacenamiento puede impedir registrar su diagnóstico. | Conservar la fuente, verificar detenida y recuperar en un escenario nuevo. Medir espacio disponible antes de sesiones largas. Una exportación ausente jamás equivale a verificación favorable. |
| Media · distribución de evidencias | La proyección de eventos omite detalle, claves y nombres. Los seudónimos y tiempos siguen siendo correlacionables. Las huellas del lote detectan diferencias si se conserva una referencia confiable. | Mantener los lotes en G y separar el futuro medio de custodia. Revisar la selección de campos contra la [guía de registros de OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html). |

Las prioridades son cualitativas para el laboratorio actual. Las [pruebas documentadas](pruebas.md) cubren fallos concretos del protocolo y la aplicación. No se probaron aislamiento por cuentas del sistema operativo, host comprometido, pérdida física del disco, carga sostenida ni recuperación ante corte de energía.
