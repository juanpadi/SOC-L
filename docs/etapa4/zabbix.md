# Zabbix Server en SOCL-Lab

**Resultado verificado.** Zabbix 7.0.32 recibió las publicaciones de ÑANDÚ-1 en el escenario `etapa4`. La API del servidor confirmó las **39 métricas y los cuatro campos de contexto** del mismo corte, sin discrepancias. Las seis condiciones de la plantilla pasaron de normal a problema y volvieron a normal en un equipo de ensayo separado. La pérdida de señal orbital prevista quedó en silencio.

La [evidencia de ejecución](zabbix.json) documenta los estados y controles. Esta prueba completa para Zabbix la validación pendiente en la [etapa 3](../etapa3/conectores.md). Se reutilizaron la [plantilla](../../integraciones/zabbix/plantilla.json) y el [emisor](../../integraciones/zabbix/sender.py).

## Acceso y operación

Desde la raíz del repositorio en G, con el laboratorio preparado, ejecutá estos comandos en PowerShell.

```powershell
.\Centro.cmd iniciar
.\Centro.cmd estado zabbix
.\Centro.cmd credenciales zabbix
```

Abrí el [frontend oficial](http://127.0.0.3:18081/). La cuenta de consulta `visor-socl` entra en **Monitorización → Datos más recientes** con `SOCL-infra` seleccionado. En el filtro de equipos, elegí `SOCL-etapa4` y aplicá el cambio para consultar los canales de misión. En la fila **TM recibida**, elegí **Gráficas**. La escala horizontal usa tiempo real del laboratorio, en UTC. El valor es el acumulado de tramas recibidas. Con el simulador en pausa, el acumulado permanece estable y el observador sigue publicando.

![Serie nativa de TM recibida en Zabbix, desde la trama 31 a la 180](zabbix-metricas.png)

Para administrar sólo este componente, usá `Centro.cmd iniciar zabbix`, `Centro.cmd detener zabbix` o `Centro.cmd recuperar zabbix`. El productor SOCL y el puente de exportación tienen que estar activos para renovar los datos. En un despliegue nuevo, el instalador general del [centro](../../Centro.cmd) prepara la distribución dedicada y sus archivos. La instalación de Zabbix usa los [paquetes oficiales para Ubuntu](https://www.zabbix.com/documentation/7.0/en/manual/installation/install_from_packages/debian_ubuntu), una clave de repositorio acotada a esa fuente y el esquema PostgreSQL correspondiente. Los servicios se arrancan a pedido.

## Qué se observa

| Equipo        | Cobertura y señales                                                                                                                                                                                                                        |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `SOCL-etapa4` | Un maestro `socl.snapshot`, 39 dependientes numéricos y cuatro campos de contexto. Contadores de recepción, velocidades, edad de TM, alarma operativa, geometría del enlace, rechazos, integridad, salud de los procesos y almacenamiento. |
| `SOCL-infra`  | Doce ítems del agente pasivo. Disponibilidad del agente, CPU libre, memoria disponible, porcentaje libre en Linux, procesos PostgreSQL, cinco puertos locales y dos indicadores de SOCL y Yamcs.                                           |

![Infraestructura en la interfaz oficial de Zabbix con las señales de los servicios en 1](zabbix-infraestructura.png)

Los recursos de Linux corresponden a la distribución de laboratorio. El espacio disponible del volumen virtual puede diferir del espacio físico en G. Para este último, consultá **Espacio libre en el volumen** de `SOCL-etapa4`.

El agente comprueba cada 10 s si están en escucha los puertos de Zabbix Server, nginx, Wazuh API, Dashboard e Indexer mediante [net.tcp.listen](https://www.zabbix.com/documentation/7.0/en/manual/config/items/itemtypes/zabbix_agent). La escucha indica disponibilidad de transporte. Para confirmar procesamiento e indexación, consultá las pruebas propias de cada herramienta. El indicador de Yamcs exige una publicación reciente con `available=true`. El de SOCL confirma una instantánea reciente compatible con el contrato. Los avisos de servicio requieren tres observaciones consecutivas fallidas. Si faltan datos del propio agente durante 60 s se informa la indisponibilidad del agente.

Una alarma térmica pertenece a la operación de misión. El contador de pérdidas de señal y la edad creciente de la última TM aportan contexto. Sólo se informa una anomalía de enlace si tres muestras válidas de la misma ejecución indican contacto previsto, enlace ausente y pérdida imprevista. La verificación fallida de integridad exige un resultado conocido. Durante una parada planificada puede aparecer el aviso de falta de publicaciones tras 60 s. Revisá el estado del productor y el puente antes de atribuir la ausencia a la nave.

## Canal, identidades y almacenamiento

El puente del laboratorio entrega la proyección autenticada a `/var/lib/socl/entrada`. El [lector Linux](../../integraciones/zabbix/monitor.py) corre como `socl-zbx`, con el grupo lector `socl-read`. Consume `metricas.json` y `yamcs.json`, sin abrir el archivo de misión. Comprueba la marca real y la secuencia, limita los campos al contrato y envía el maestro a `127.0.0.1:10051` dentro de SOCL-Lab. Guarda en `/var/lib/socl-zabbix/acuse.json` el par ejecución y secuencia confirmado por el servidor. Se prioriza el corte actual. Las muestras intermedias perdidas durante una parada pueden quedar ausentes del histórico.

| Componente             | Configuración comprobada                                                                                                                                                                                                                                                                                       |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Server y agente 7.0.32 | TCP en `127.0.0.1:10051` y `127.0.0.1:10050` del huésped. [Lista de claves permitidas](https://www.zabbix.com/documentation/7.0/en/manual/config/items/restrict_checks) seguida de denegación general. El emisor TCP local confía en los procesos de la distribución.                                          |
| PostgreSQL 16.16       | Socket Unix local, autenticación SCRAM para la cuenta de aplicación. Datos bajo `/var/lib/postgresql/16/main` en el disco de la distribución de G.                                                                                                                                                             |
| Frontend oficial       | nginx 1.24.0 y PHP-FPM 8.3.6 en `127.0.0.1:18081` del huésped. El navegador de Windows usa el reenvío local en `127.0.0.3:18081` para mantener separadas las cookies. El acceso a `/api_jsonrpc.php` con el nombre de host del navegador devolvió HTTP 403. El filtrado por Host complementa la autenticación. |
| Identidades            | `visor-socl` vio únicamente dos equipos y cero editables. La cuenta de administración, la de consulta y la de base de datos tienen claves distintas. Las claves quedan en Linux bajo `/etc/socl/zabbix`, con archivo privado de root y configuraciones de servicio de acceso restringido.                      |

Para mantenimiento explícito, `wsl.exe -d SOCL-Lab -u root --cd / --exec /opt/socl/zabbix/lab.sh credenciales-admin` muestra únicamente la cuenta administrativa. Evitá guardar la salida en registros. Un usuario con control de root sobre la distribución también controla sus archivos privados.

La plantilla conserva el maestro durante un día, los dependientes y los datos del agente durante siete días, y tendencias numéricas durante 30 días. PostgreSQL ocupaba 75.856.919 bytes lógicos de base en la medición inicial. Es una medición puntual. La retención efectiva se debe revisar según el crecimiento, la limpieza periódica y el espacio libre en G.

## Comprobaciones repetibles

```powershell
wsl.exe -d SOCL-Lab -u root --cd / --exec /opt/socl/zabbix/lab.sh comprobar
wsl.exe -d SOCL-Lab -u root --cd / --exec /opt/socl/zabbix/lab.sh validar
```

**Comprobar.** Consulta [item.get](https://www.zabbix.com/documentation/7.0/en/manual/api/reference/item/get) como visor. Espera un maestro con antigüedad máxima de 30 s, exige que todos los dependientes compartan el instante de comprobación y compara sus valores con el JSON del maestro. Informa además los ítems de infraestructura. No modifica el equipo operativo.

**Validar.** Crea un equipo y un grupo transitorios con la plantilla importada mediante [configuration.import](https://www.zabbix.com/documentation/7.0/en/manual/api/reference/configuration/import). Introduce muestras sintéticas directamente en el receptor local del servidor. Verifica que la pérdida prevista permanezca en silencio y observa por API la apertura y recuperación de los seis problemas. Al terminar elimina únicamente el equipo y grupo de ensayo. Conviene reservar varios minutos para la espera real de `nodata` y la evaluación periódica de los disparadores.

| Caso probado                               | Resultado observado     |
| ------------------------------------------ | ----------------------- |
| Verificación de integridad fallida         | Problema y recuperación |
| Proceso de control detenido en la muestra  | Problema y recuperación |
| Instantánea inválida con procesos sanos    | Problema y recuperación |
| Menos de 1 GiB libre en la muestra         | Problema y recuperación |
| Pérdida de enlace bajo cobertura prevista  | Problema y recuperación |
| Interrupción del envío durante más de 60 s | Problema y recuperación |

En una prueba independiente se detuvieron y arrancaron realmente las seis unidades de Zabbix, incluidas la base y la publicación local. El ciclo duró 13,62 s. Tras reiniciar, los 1.005 bytes del maestro de la muestra 54 seguían idénticos en PostgreSQL. Se comprobó una nueva muestra 57 con sus 43 dependientes. La [evidencia](zabbix.json) incluye huella, estados, versiones y resultados sin credenciales ni tramas.

Para diagnosticar un fallo, empezá por `Centro.cmd estado zabbix`. Si el frontend responde con métricas vencidas, revisá el puente y el diario de `socl-zabbix`. Si falla el servicio, revisá `zabbix-server`, `zabbix-agent`, `postgresql@16-main`, `php8.3-fpm` y `nginx` dentro de SOCL-Lab. Recuperá el componente con `Centro.cmd recuperar zabbix` y repetí la comparación. La reinstalación no sustituye una copia de seguridad de PostgreSQL.
