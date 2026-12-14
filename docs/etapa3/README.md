# SOCL · Interoperabilidad y observabilidad

La [etapa 4](../etapa4/README.md) implementó y verificó Yamcs persistente, Wazuh y Zabbix. Los pendientes de esta página corresponden a la referencia `v3.0.0`.

**Etapa 3 · Austral–Meridiano · ÑANDÚ-1**

El control de misión conserva la única autoridad de operación. Ingeniería recibe una copia verificable de la telemetría. Los lectores de observación consumen publicaciones acotadas, aun cuando la simulación está en pausa.

[Manual de operación](../manual.md#operar-la-etapa-3) · [Registro de pruebas](pruebas.md) · [Packet Viewer](yamcs.md) · [Instancia local](instancia.md) · [Observación](observacion.md) · [Conectores](conectores.md)

## Arquitectura en ejecución

```mermaid
flowchart LR
    UI[Meridiano] -->|sesión y rol| P0[Control de misión P0]
    P0 -->|paso y estado| P1[ÑANDÚ-1 P1]
    P1 -->|estado físico| P0
    P1 -->|lecturas| P2[Enlace P2]
    P0 -->|ventana y geometría| P2
    P2 -->|paquete sintético| P0
    P0 -->|confirma| DB[(Archivo de misión)]
    P0 -->|consulta de TM| MCT[Open MCT]
    DB -->|escenario detenido| EX[Exportador verificado]
    EX -->|copia binaria| PV[Packet Viewer]
    EX -->|lote de referencia| Y[Instancia efímera Yamcs]
    P0 -->|observador interno| OBS[Eventos y métricas en G]
    OBS -->|sólo lectura| C[Conector independiente]
    C --> W[JSONL para Wazuh]
    C --> Z[Muestra para Zabbix]
    Z -.->|opcional, loopback| R[Receptor local]
```

| Responsabilidad | Propietario de los datos | Frontera |
|---|---|---|
| Segmento espacial simulado | [P1](../../socl/nandu.py) evoluciona modo, calefactor, potencia solar, carga, batería, tensión y temperatura. | Recibe el estado aceptado y el paso. Entrega lecturas a P2 y devuelve el estado a P0. |
| Enlace simulado | [P2](../../socl/enlace.py) combina lecturas con cobertura, estación, hora, secuencia y geometría terrestres. | Entrega a P0 un paquete local de 76 octetos durante contacto. Fuera de cobertura puede haber un paso válido sin recepción. |
| Operaciones | [P0](../../socl/mission.py) decide autorizaciones, maniobras del ejercicio, tiempo, alarmas y confirmación del archivo. | El navegador opera mediante controles de sesión, rol, revisión e interbloqueos. Los consumidores añadidos carecen de ruta hacia ese contrato. |
| Ingeniería | Open MCT consulta la historia y las novedades. El [exportador](perfil.md) reconstruye el perfil de recepción. | Dos lectores independientes del emisor y una [instancia temporal](instancia.md) evalúan copias. No hay importación de valores hacia P0. |
| Observabilidad | Un [hilo interno de P0](observacion.md) obtiene cortes confirmados. Un proceso independiente conserva cursores y proyecta las métricas. | Cinco segundos de anfitrión entre publicaciones previstas. La caída del conector no frena a P0. El estado de P0 requiere supervisar el vencimiento desde afuera. |
| Ciberseguridad | Los controles de autenticación, integridad y autorización permanecen en SOCL. La [proyección Wazuh](conectores.md#wazuh) correlaciona indicios a partir de eventos seudonimizados. | Las reglas producen señales para revisión. No ejecutan respuestas automáticas ni usan privilegios de operador. |

Hay seis responsabilidades y tres procesos de misión. El conector se inicia por separado. Las dos JVM de ingeniería se ejecutan por lote. Ninguna herramienta externa forma parte de la transacción de control.

## Decisiones técnicas y límites

- **Preservar la serie.** `v2.0.0` apunta al commit `bbd8cca` en `etapa2/segmento-terrestre`. Se conservaron el motor, la dinámica, el códec de paquetes, la web y los recursos visuales. La observación continua se activa con `--modular`. El modo clásico conserva su funcionamiento y puede exportar TM con la misión detenida.
- **Identificar por origen y secuencia.** La hora por sí sola perdería cambios de estado. La secuencia completa del lote permite distinguir eventos simultáneos aunque el contador corto vuelva a cero. El [perfil](perfil.md#diccionario-y-origen-de-los-datos) identifica las siete variables del modelo de nave y los doce atributos calculados en tierra. El APID, la codificación del tiempo y el CRC son convenciones del laboratorio. Se ensayó un subconjunto de XTCE y del protocolo de paquetes. No se acredita conformidad CCSDS, un enlace espacial ni validación integral del esquema.
- **Separar publicación y entrega.** Se reutilizan `socl.audit.v1` y `socl.metrics.v1` con metadatos de ejecución. La última instantánea y dos bloques de eventos evitan una base de datos paralela. Se contabilizan huecos. No se promete entrega exactamente una vez. Para una reconstrucción se conserva la [exportación puntual](../etapa2/exportacion.md).
- **Separar ambos relojes.** La UTC del anfitrión determina vencimiento y correlación de seguridad. La UTC de misión determina edad de TM y cobertura. Pausa, LOS previsto y falta de datos recientes son estados distintos. Los [criterios de alerta](conectores.md#zabbix-70) requieren contexto y persistencia.
- **Acotar dependencias.** No se agregaron paquetes al entorno de Python o Node. La prueba con Yamcs usa el software oficial local y un compilador portátil. Se reutiliza el decodificador JSON de Wazuh y se contrasta el protocolo de Zabbix con el cliente nativo.

## Confianza, identidades y custodia

Se mantienen las [fronteras de etapa 2](../etapa2/seguridad.md). Los canales internos usan claves efímeras distintas por arranque y ruta, HMAC y paso esperado. P0 conserva la clave de integridad del archivo junto a la base local. El respaldo requiere proteger ambos archivos. El observador comparte esa confianza dentro de P0. Verifica el punto de control, la última TM y los eventos que lee, sin sustituir la verificación integral al inicio o a demanda.

Los archivos de intercambio omiten cuentas, claves, sesiones y texto libre. Los observadores externos no reciben una identidad en la consola. El conector sólo abre sus propios archivos y las publicaciones. Su cliente TCP opcional admite exclusivamente `127.0.0.1`. El visor y la instancia carecen de permisos Java de conexión y de lectura de la base de misión. La prueba de instancia además exige cero flujos de mando, enlaces y servicios iniciados. La aceptación coteja el archivo de la misión temporal antes y después de ambos lectores.

**Riesgo residual.** Los procesos se ejecutan con la misma cuenta de Windows. Un programa arbitrario con derechos de esa cuenta podría acceder a los archivos. La política Java 17 no confina una biblioteca nativa a nivel del sistema operativo. Las huellas de un manifiesto sustituible y los cursores locales no autentican al escritor. Los seudónimos son correlacionables. La disponibilidad de un proceso tampoco asegura que responda. Un uso fuera del banco de pruebas exigiría identidades distintas, permisos de lectura sobre copias dedicadas, custodia independiente de claves y de recibos de integridad y aislamiento de red verificado. No se cambiaron permisos del anfitrión, perfiles de Windows, servicios ni reglas de red.

## Infraestructura evaluada y hoja de ruta

El equipo inspeccionado usa Windows 11 Pro x64. Tenía aproximadamente 31,6 GiB de memoria visible, 18,1 GiB disponibles y 415 GiB libres en G al relevarlo. Hay Java 17 y un entorno de SOCL preparado. Las [herramientas de ingeniería](yamcs.md#preparación-local) y el [emisor oficial](conectores.md#contraste-independiente-con-el-cliente-oficial) están en G, fuera de Git. No se encontraron Docker ni Podman en PATH. La distribución personal de WSL estaba detenida. No se identificó un huésped Linux aislado dedicado al laboratorio. Se evitó iniciar o alterar esa distribución. Los servidores de monitoreo no están desplegados.

| Siguiente comprobación | Entorno necesario | Evidencia para aceptarla |
|---|---|---|
| Wazuh nativo | Huésped Linux descartable sin acceso a la misión. La [guía de Wazuh](https://documentation.wazuh.com/current/quickstart.html) propone 4 vCPU, 8 GiB y 50 GB para 1 a 25 agentes y 90 días con los componentes centrales juntos. | Ejecutar `wazuh-logtest` sobre las 14 líneas, obtener las cuatro señales previstas, comprobar rotación y documentar pérdidas. |
| Zabbix Server 7.0 | Servidor, base y frontend aislados. La [guía de Zabbix](https://www.zabbix.com/documentation/7.0/en/manual/installation/requirements) ejemplifica 2 CPU y 8 GiB para 1.000 métricas. Dimensionar el disco por retención. Ejecutar emisor y receptor en el mismo loopback con copias de ensayo. | Importar la plantilla, revisar los 43 dependientes, ausencia, recuperación y silencio durante LOS. No ampliar la escucha de SOCL. |
| Ingeniería sostenida | Ejecutar Yamcs en una identidad aislada y un archivo propio de reproducción con copias sintéticas. | Contrastar persistencia, reinicio, duplicados y conservación de las dos lecturas de cada UTC. Revalidar la ausencia de rutas de mando. |
| Resiliencia y fidelidad | Custodia independiente, recibos fuera del archivo, reloj y geometría de contraste. | Detectar una restauración anterior válida, verificar una estación indisponible bajo cobertura y cuantificar tolerancias antes de ampliar el modelo. |

Los tamaños publicados son referencias para planificar ensayos secuenciales. No se reservó capacidad ni se autorizó una modificación del anfitrión. Todo el recorrido actual usa datos sintéticos, archivos locales e intercambio de prueba sobre loopback, sin radiofrecuencia ni infraestructura operativa externa.
