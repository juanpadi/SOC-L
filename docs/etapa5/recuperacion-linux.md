# Recuperación de Zabbix y Wazuh en SOCL-Lab

El ensayo levanta una segunda instancia de los productos con los datos del corte. Usa la distribución dedicada `SOCL-Lab` de G y comparte sus paquetes instalados en modo de sólo lectura. Los directorios de datos, los procesos, la red y los sockets del ensayo son privados. **La prueba no sustituye el centro en servicio.**

## Repetir la comprobación

Con el laboratorio instalado, desde la raíz del repositorio en G, verificá un conjunto ya creado y ensayá la parte de Linux.

```powershell
.\scripts\Continuidad.cmd verificar base-01
.\scripts\Continuidad.cmd ensayar base-01 --parte linux
```

Para el recorrido completo, ejecutá `.\scripts\Continuidad.cmd ensayar base-01`. Para tomar un nuevo corte, elegí un nombre libre y ejecutá `.\scripts\Continuidad.cmd respaldar NOMBRE` durante una ventana de mantenimiento. Sólo la captura en frío requiere la pausa coordinada. La verificación y los ensayos pueden convivir con el centro operativo.

## Resultado medido

El conjunto `base-01` corresponde al corte del **13 de diciembre de 2026 a las 04:56:50 UTC**. El archivo Linux comprimido ocupó 296.449.750 bytes. Su generación, incluida la huella SHA-256, llevó 16,14 s dentro de los 74,53 s registrados hasta el primer intento de reanudación. Ese intento fue incompleto. La interrupción total de este primer corte no se cronometró.

El ensayo aislado de Linux tardó **32,313 s** desde la segunda comprobación del SHA-256 hasta el retiro del árbol de prueba. El descifrado y la verificación del paquete completo se midieron por separado en el recorrido integral. Los tiempos dependen de la carga, del almacenamiento y del volumen de los índices.

| Componente                    | Evidencia del ensayo con datos recuperados                                                                                                                                                                                                       |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| PostgreSQL 16.16              | Arranque del clúster por socket Unix. Una consulta SQL encontró 896 cortes históricos de `socl.snapshot` en el host de la misión.                                                                                                                |
| Zabbix 7.0.32                 | Respondieron servidor y agente. Nginx y PHP-FPM atendieron la API. Se contaron cuatro registros de cuenta. Se autenticaron las cuentas locales de administración y de consulta.                                                                  |
| Series                        | La cuenta de consulta obtuvo el último corte y su historial por [history.get de Zabbix](https://www.zabbix.com/documentation/7.0/en/manual/api/reference/history/get). Coincidieron 39 métricas y cuatro campos de contexto en el mismo segundo. |
| Wazuh Indexer 4.14.11         | El clúster de un nodo terminó en verde. El certificado de administración permitió consultar su estado. La cuenta de lectura encontró ocho alertas del grupo SOCL sin fallos de fragmentos antes de iniciar el Manager de prueba.                 |
| Manager, Dashboard y Filebeat | La base global SQLite pasó `quick_check`. El Manager autenticó la cuenta de servicio por HTTPS y el Dashboard sirvió el acceso web. El cliente Filebeat 7.10.2 completó `test output` contra el Indexer recuperado.                              |
| Aislamiento                   | Al terminar se verificaron cero directorios temporales de ensayo en Linux y la continuidad de los servicios originales.                                                                                                                          |

El último registro maestro de Zabbix tenía hora de almacenamiento **04:56:31 UTC**, 19 s antes de la hora del corte. Esa diferencia describe la antigüedad observada de una serie. Un objetivo garantizado de pérdida o tiempo de recuperación requiere más ensayos y una frecuencia de respaldo acordada.

## Qué contiene el respaldo

- **Zabbix.** Clúster PostgreSQL completo con su WAL, archivos de PostgreSQL, Zabbix, Nginx y PHP, certificados locales y de SAML, claves de las cuentas, definición del monitor, estado del importador y último acuse. El exportador comprueba el cierre limpio con `pg_controldata` y rechaza tablespaces externos. [Copia física en PostgreSQL 16](https://www.postgresql.org/docs/16/backup-file.html).
- **Wazuh.** Configuración y datos de Indexer, Manager y Dashboard, certificados, almacenes de claves, reglas, decodificadores, RBAC, colas y registros de `/var/ossec`. Incluye el módulo, la configuración y el registro de progreso de Filebeat, así como la plantilla del laboratorio.
- **Recursos comunes.** `/opt/socl`, `/etc/socl`, entrada local de observación, unidades dedicadas y versiones de diez paquetes críticos. Se conservan propietarios numéricos, permisos, ACL y atributos extendidos. El inventario exacto está en [linux_exportar.sh](../../integraciones/continuidad/linux_exportar.sh).

Quedan fuera la imagen completa de Ubuntu, la caché temporal de `/var/ossec/tmp`, los sockets efímeros, las sesiones PHP y los diarios del sistema en `/var/log`. El archivo intermedio `linux.tar.gz` contiene secretos en claro. Mantenelo dentro del espacio de trabajo privado del procedimiento. Para retención, conservá el conjunto cifrado y su mecanismo de recuperación.

## Cómo se mantiene aislado

El exportador exige la marca de la distribución y comprueba once unidades detenidas antes y después de archivar. El coordinador pausa además la misión y el puente. La prueba recibe únicamente el componente extraído tras autenticar el paquete y comprobar el inventario. Vuelve a calcular SHA-256 y envía el mismo descriptor abierto a la distribución explícita. Nunca se debe ensayar un tar de origen desconocido.

El proceso de recuperación tiene su propio espacio de nombres de montajes, red, PID, IPC y nombre de host. Sólo existe la interfaz `lo`. El sistema de archivos de prueba usa `chroot`, un `/proc` privado y un `/run` nuevo. Los datos se extraen bajo un directorio aleatorio privado de `/var/tmp` en la distribución de G. Los programas de `/usr` se montan en sólo lectura, con las carpetas recuperadas de Dashboard y Filebeat superpuestas. Se comparan las versiones instaladas con el inventario antes de arrancar los productos. Al salir PID 1 se retiran sus procesos y montajes, y el proceso exterior elimina el árbol de ensayo.

## Recuperación integral y límites

1. Identificá el último corte íntegro y conservá la instalación dañada para diagnóstico. Verificá que se dispone de la clave de recuperación y de los instaladores de la misma versión. En otro equipo hace falta un conjunto con recuperación portable configurada antes del incidente.
2. Prepará un entorno dedicado en G con las versiones y los UID/GID de servicio compatibles. Antes de cualquier sustitución, verificá y ensayá el conjunto completo, incluidas las bases de misión, el proveedor de identidad y Yamcs.
3. Para disponer de una copia privada de los ficheros usá `.\scripts\Continuidad.cmd restaurar base-01 DESTINO_NUEVO`. El archivo interno contiene las rutas relativas a la raíz de Linux. Conservá el destino protegido y separado del centro activo.
4. Si hace falta reconstruir el servicio, aprovisioná un destino limpio y detenido. Recuperá configuración, claves, clúster completo de PostgreSQL y datos de Indexer del mismo corte, preservando propietarios y permisos. No mezcles segmentos ni WAL de momentos distintos. Revisá la correspondencia de cuentas de servicio y permisos antes del arranque.
5. Arrancá PostgreSQL antes de Zabbix e Indexer antes del resto de Wazuh. Verificá las cuentas, las series, las alertas y el acceso local. Después habilitá el puente, observá muestras nuevas y comprobá el ingreso federado desde el navegador. Si falla un control, conservá ambos conjuntos separados y volvé a la instalación anterior íntegra.

La promoción permanente del destino, la sustitución de la distribución y el cambio a otro equipo quedan fuera del ensayo automático. El arranque de laboratorio usa los ejecutables nativos sin depender de systemd dentro del entorno temporal. Comprueba la salida de Filebeat sin reenviar lotes históricos. La red separada impide probar SSO o un flujo nuevo desde Windows dentro de esa copia.

La recuperación física de Indexer se comprobó en **un nodo detenido y con versiones idénticas**. Para migrar de versión, cambiar de topología o recuperar un clúster distribuido, planificá instantáneas y la [restauración de componentes centrales de Wazuh](https://documentation.wazuh.com/current/migration-guide/restoring/wazuh-central-components.html) según la documentación del fabricante.
