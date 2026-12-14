# Plan de integración defensiva del segmento terreno

**Estado de etapa 4.** Se desplegaron [Wazuh](etapa4/wazuh.md) y [Zabbix](etapa4/zabbix.md) en una distribución separada de uso local. El [canal y sus límites](etapa4/README.md#arquitectura-y-límites) documentan identidades, alcance de observación y controles verificados.

**Antecedentes.** La etapa 3 implementa la [observación continua](etapa3/observacion.md), los [conectores y reglas](etapa3/conectores.md) y la [revisión de confianza](etapa3/README.md#confianza-identidades-y-custodia). El gestor Wazuh y el servidor Zabbix requieren un ensayo nativo pendiente. El texto siguiente conserva el plan original.

> El [análisis de riesgos de la etapa 2](etapa2/seguridad.md) y el [formato de exportación implementado](etapa2/exportacion.md) actualizan este plan. Los apartados siguientes documentan la propuesta inicial.

**Diseño para una fase posterior · Fuentes consultadas el 12 de diciembre de 2026**

Wazuh y Zabbix se proponen como consumidores de eventos y métricas. Este documento no acredita su instalación ni una prueba de integración. Los nombres de campos de salida, identificadores de reglas, límites y objetivos de recuperación son propuestas para ensayos aislados. La primera demostración de misión debe poder funcionar sin ambos productos.

## 1. Alcance y modelo de confianza

El [NIST IR 8401, informe final de diciembre de 2022](https://csrc.nist.gov/pubs/ir/8401/final), centra el perfil de riesgo en los centros que interactúan con el bus o la carga útil para consultar, comandar o controlar. Las [figuras 1 y 2, pp. 3–4](https://nvlpubs.nist.gov/nistpubs/ir/2022/NIST.IR.8401.pdf#page=12) dejan fuera al vehículo espacial y al segmento usuario. En SOCL el activo principal es la capacidad de determinar si la evidencia de misión es confiable antes de autorizar una acción. El vehículo se representa con software propio.

Las funciones de [SPARTA CM0005](https://sparta.aerospace.org/countermeasures/CM0005) orientan la selección de defensas en tierra. [CM0031, autenticación](https://sparta.aerospace.org/countermeasures/CM0031), y [CM0034, supervisión de telemetría crítica](https://sparta.aerospace.org/countermeasures/SPARTA), aportan objetivos para una futura separación del simulador y el control. La identidad de un operador web no demuestra el origen de un paquete recibido. La [ECSS-E-ST-80C, alcance](https://ecss.nl/standard/ecss-e-st-80c-space-engineering-security-in-space-systems-lifecycles/), extiende la protección al ciclo de vida. Esto incluye controlar versiones de los modelos, dependencias, procedimientos, material de prueba y bajas de cuentas.

### Qué comprobar en cada frontera

La tabla usa los identificadores del perfil publicado en [NIST IR 8401, tablas 1 a 5](https://nvlpubs.nist.gov/nistpubs/ir/2022/NIST.IR.8401.pdf#page=19). Es una selección para el laboratorio. No equivale a una auditoría de cumplimiento.

| Función y referencia | Riesgo en la práctica | Control y evidencia a solicitar |
|---|---|---|
| Identificar · ID.AM-3 | Nueva interfaz abre una ruta fuera del entorno autorizado. | Inventario de entradas, salidas, identidad, permisos y propósito. La aplicación de misión permanece en loopback. Verificar que ningún adaptador exponga la consola o publique datos en Internet. |
| Proteger · PR.AC-4 | Un observador puede cambiar el escenario o emitir un TC. | Autorización en el servidor para cada acción. Comprobar rechazo, registro del motivo y ausencia de cambio en la nave. Separar a futuro las funciones de instructor, operador y auditor. |
| Proteger · PR.DS-6 y PR.PT-1 | Alteración de TM, historial incompleto o acciones sin atribución. | Verificación de integridad, secuencia y registro de identidad, instante real, instante simulado y resultado. Verificar una copia del archivo al inicio y tras restauración. |
| Detectar · DE.AE-3 | Se interpreta una interrupción prevista como un incidente. | Correlacionar geometría, contacto efectivo, continuidad de TM, salud del servicio y acciones del instructor. Clasificar por separado alarma de misión, fallo de infraestructura y posible incidente. |
| Responder · RS.MI-1 | Se opera con evidencia que perdió confiabilidad. | Suspender TC, aislar la instancia de prueba, preservar la copia y registrar responsable y alcance. Ningún producto de monitoreo puede comandar la nave. |
| Recuperar · RC.RP-1 | Se vuelve a operar con datos desactualizados o inconsistentes. | Restaurar en otra carpeta de G desde una copia verificada, comparar el último punto de control esperado y repetir la prueba de aceptación antes de reanudar. |

### Límites del archivo local

El [diseño del archivo](../socl/archive.py) permite distinguir el sello de un registro, la continuidad de la serie y la cabecera guardada en el punto de control. El HMAC con clave compartida protege la integridad bajo el supuesto de que la clave se mantiene secreta. Es distinto de cifrar los datos y de disponer de una firma verificable por un tercero. La verificación local tiene límites concretos.

- Un proceso con acceso de escritura a los datos y a la clave pertenece a la misma frontera de confianza. Alojar ambos en el mismo equipo limita la independencia de la prueba.
- Restaurar en bloque una versión anterior íntegra puede superar una comprobación puramente local. El paso siguiente es guardar fuera de la instancia de misión un recibo periódico autenticado con identificador de archivo, último número de cada serie, huellas de cabecera y hora real. Comparar esos recibos al restaurar.
- El padrón autenticado dentro del punto de control permite contrastar el conjunto de cuentas con la versión esperada. Conservar a futuro una referencia externa de las altas, bajas y roles permite investigar cambios administrativos legítimamente firmados pero imprevistos.
- Para un simulador en proceso separado, definir identidad de emisor, autorización del destino fijo, contador por ejecución, caducidad y autenticación antes de aceptar mensajes. Ensayar con archivos sintéticos y dos procesos locales. El sello del archivo, aplicado después de la adquisición, no acredita el origen de la TM.

## 2. Frontera de exportación propuesta

```text
G:  aplicación de misión y simulador local
      ├─ bitácora confirmada ──► proyección de eventos JSONL ───► Wazuh
      └─ salud agregada ───────► muestras de infraestructura ──► Zabbix
           Sólo lectura para los consumidores                 entorno aislado
```

1. **Primera etapa, sin servicios nuevos.** Generar en G un lote de prueba desde una copia consistente de un ejercicio. El exportador selecciona campos por lista permitida. El consumidor recibe sólo el lote. Excluir claves de integridad, contraseñas, resúmenes de contraseñas, cookies, tokens, datos de cuentas y texto libre.
2. **Segunda etapa, tras autorización de cambios del anfitrión.** Si se necesitan invitados Linux, guardar imágenes, discos, datos, respaldos y temporales en G. Probar primero cada herramienta por separado con una copia de sólo lectura del lote. Usar una red interna de laboratorio sin puente, ruta a Internet ni conexión corporativa. Mantener la interfaz de misión en loopback. Deshabilitar respuestas activas y ejecución remota. No instalar agentes en el anfitrión para este ensayo.
3. **Tercera etapa, flujo continuo.** Desacoplar la exportación del ciclo de simulación. Leer sólo registros confirmados en orden, cerrar lotes por tamaño o tiempo y publicar con renombrado atómico en el mismo volumen. Guardar el último lote confirmado y limitar la cola. Una caída del consumidor genera una alerta de retraso. Si se agota el espacio de exportación, interrumpir el exportador y conservar la fuente. Si falla la escritura de auditoría primaria, detener las acciones de cambio.

### Contrato de evento para Wazuh

Usar UTF-8, un objeto JSON por línea, campos escalares y versión explícita. Esta muestra es ficticia.

```json
{"schema":"socl.audit.v1","archive_id":"lab-01","event_id":"lab-01/42","seq":42,"observed_at":"2026-12-12T18:03:09Z","mission_ms":1797087600000,"actor_ref":"turno-a","category":"command","outcome":"denied","reason":"no_contact","severity":"info","exercise":true}
```

| Origen del registro de eventos | Transformación futura |
|---|---|
| `seq` | Conservar el orden y combinar con un `archive_id` persistente para deduplicar el evento. Separar las ramas de ejercicios restaurados. |
| `real` y `utc` | Convertir `real` a `observed_at` en UTC. Mantener en `mission_ms` los milisegundos simulados desde época Unix. Las ventanas de seguridad usan tiempo real. |
| `actor`, `kind`, `severity` | Usar un alias de operador y vocabularios acotados. Mantener separadas severidad operacional y prioridad de investigación. |
| Resultado y causa | Incorporar códigos estructurados en origen antes de exportar. No deducirlos con búsquedas de fragmentos de `detail`. Un valor desconocido requiere revisión. |

En el [control de misión](../socl/mission.py) se pueden distinguir `EJERCICIO`, `TC ACEPTADO`, `TC VERIFICADO`, `TC FALLIDO`, `ALARMA`, `ACK` y `CIERRE`. La [capa de acceso](../socl/web.py) diferencia `ACCESO`, `ACCESO FALLIDO` y `SALIDA`. La categoría `RECHAZO` admite varios motivos. Incorporar un campo específico para la causa es condición previa de la regla 110110. El futuro exportador también debe conservar el identificador del TC y el número de TM que lo verifica en campos independientes.

La [entrada localfile de Wazuh](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/localfile.html) permite `log_format=json`. Su [decodificador JSON](https://documentation.wazuh.com/current/user-manual/ruleset/decoders/json-decoder.html) excluye arreglos de objetos. En el invitado, consumir el lote mediante un archivo de prueba y controlar la posición de lectura al rotar o reiniciar. La [guía de reglas personalizadas](https://documentation.wazuh.com/current/user-manual/ruleset/rules/custom.html) propone el rango 100000–120000 y validar muestras con `wazuh-logtest`. Verificar tanto la decodificación como el disparo final tras activar las reglas en el entorno aislado.

| Regla propuesta | Casos positivos | Controles negativos |
|---|---|---|
| 110100 · Acceso | Cinco denegaciones de identidad para el mismo alias en 120 s reales. | Cuatro intentos, dos alias sin alcanzar el umbral o eventos repetidos del mismo lote. |
| 110110 · Autorización | Un TC rechazado por permisos amerita revisión del actor y del rol. | Rechazo por falta de contacto en un ejercicio previsto. |
| 110120 · Integridad | Comprobación fallida del archivo, aun con el servidor de misión detenido. Un supervisor independiente debe poder emitir el aviso. | Verificación válida o intervalo de TM sin cobertura. |
| 110130 · Configuración | Cambio de modelo o de catálogo fuera de la revisión autorizada. | Escritura normal de datos de misión o rotación aprobada. |

Para la primera regla evaluar los filtros de [frecuencia, ventana y campo dinámico](https://documentation.wazuh.com/current/user-manual/ruleset/ruleset-xml-syntax/rules.html). Reproducir lotes históricos en una cola de ensayo separada evita confundir una ráfaga de importación con una de accesos. Para la última, [FIM](https://documentation.wazuh.com/current/user-manual/capabilities/file-integrity/index.html) puede supervisar copias del catálogo y la configuración en el invitado. Eso sólo acredita cambios en la copia observada. Excluir la base de misión activa y los secretos de toda recolección de contenido.

## 3. Salud del servicio con Zabbix

Dentro del entorno aislado, un importador puede enviar las métricas a ítems [Zabbix trapper 7.0](https://www.zabbix.com/documentation/7.0/en/manual/config/items/itemtypes/trapper). Limitar los orígenes admitidos al importador y utilizar TLS con credenciales dedicadas. [Zabbix sender](https://www.zabbix.com/documentation/7.0/en/manpages/zabbix_sender) devuelve 0 para éxito total, 1 para error de envío y 2 para procesamiento parcial. Conservar el lote ante fallo y reconciliar los valores procesados antes de reintentar. El servidor de Zabbix nunca necesita acceso a la base primaria ni a los permisos del operador.

| Clave propuesta | Unidad y cadencia real | Umbral inicial para ajustar con mediciones |
|---|---|---|
| `socl.heartbeat` | Pulso cada 15 s | `nodata(/SOCL/socl.heartbeat,90s)=1`. Verificar también la cola del exportador. |
| `socl.integrity.ok` | 0 o 1 por verificación | 0 exige contención. Una comprobación ausente se considera desconocida. |
| `socl.export.lag` | Segundos de antigüedad del primer lote pendiente, cada 30 s | Más de 120 s durante dos muestras inicia revisión del flujo. |
| `socl.storage.free` | Bytes libres en G, cada 60 s | Aviso por debajo de 5 GiB. Ajustar según crecimiento medido y tamaño de una copia completa. |
| `socl.tm.missed` | Cantidad de muestras esperadas y ausentes, cada 15 s | Tres cadencias de misión incumplidas con el reloj en marcha y enlace efectivo. Excluir pausa, LOS previsto y ejercicios explícitos de corte. |

La función [nodata de Zabbix 7.0](https://www.zabbix.com/documentation/7.0/en/manual/appendix/functions/history) tiene una evaluación periódica de 30 s. Los 90 s se plantean como umbral de detección, sin garantía de latencia exacta. Una reproducción de archivos valida el mapeo de las métricas. La prueba de disponibilidad exige un productor continuo y tiempos reales.

## 4. Dimensionamiento, aceptación y vuelta atrás

La [guía rápida de Wazuh](https://documentation.wazuh.com/current/quickstart.html) recomienda para 1–25 agentes, con componentes centrales reunidos en Linux de 64 bits, 4 vCPU, 8 GiB de RAM y 50 GB para 90 días de alertas indexadas. Los [requisitos de Zabbix 7.0](https://www.zabbix.com/documentation/7.0/en/manual/installation/requirements) dan un ejemplo de 1.000 métricas con 2 núcleos y 8 GiB de memoria. Ambos son puntos de referencia para cargas diferentes. Antes de combinar productos, medir memoria disponible, ocupación del disco, retraso de escritura y latencia de la consola durante una pasada acelerada. Enviar sólo eventos y salud agregada evita duplicar el archivo de TM.

1. Ejecutar una pasada nominal, un fallo térmico controlado, una denegación por rol, una pausa y una pérdida de contacto prevista. Conservar las muestras de entrada y los resultados esperados. La alarma térmica debe permanecer en la gestión de misión salvo que exista evidencia independiente de un problema de seguridad.
2. Reprocesar el mismo lote. Verificar que no se cuente dos veces. Suspender la recepción en el invitado y comprobar que el laboratorio continúa registrando datos mientras crece el retraso. Restaurar el consumidor y conciliar los identificadores.
3. En una copia desechable de G, ejecutar una prueba local de integridad fallida. Suspender acciones de cambio, preservar la evidencia y restaurar otra copia íntegra en un directorio distinto. Comparar con el recibo independiente y repetir el ejercicio funcional antes de autorizar operaciones.
4. Medir tiempo real de recuperación y diferencia entre el último registro confirmado y el restaurado. Como objetivos iniciales del ensayo proponer 15 minutos de recuperación y 5 minutos de pérdida máxima de datos reales. Esos objetivos requieren probar copias consistentes con frecuencia suficiente. Una copia en G protege contra errores lógicos y comparte el riesgo de falla física del disco.
5. Para retirar la integración, detener los exportadores y apagar el entorno de observación. Confirmar que la consola, el historial y los controles de acceso siguen operativos, conservar el informe y dejar identificados los lotes pendientes. Cualquier cambio posterior del sistema anfitrión requiere la autorización del propietario.
