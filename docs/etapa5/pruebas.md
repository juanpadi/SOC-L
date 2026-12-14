# Registro de verificación · 13 de diciembre de 2026

Se usaron la PC preparada en G y la distribución de laboratorio `SOCL-Lab`. Cada cifra corresponde a una ejecución concreta. Las pruebas de paquetes y credenciales usan recursos sintéticos. Las restauraciones parten de copias reales del laboratorio sin sustituir las bases en uso.

## Cómo repetir

```powershell
.\Probar.cmd etapa4
.\scripts\Continuidad.cmd inventario
.\scripts\Continuidad.cmd verificar cierre-01
.\scripts\Continuidad.cmd ensayar cierre-01
.\.venv\Scripts\python.exe -B -m integraciones.identidad.prueba centro
.\.venv\Scripts\python.exe -B -m integraciones.identidad.prueba expiracion
.\.venv\Scripts\python.exe -B -m integraciones.zabbix.probar_saml
.\.venv\Scripts\python.exe -B -m integraciones.yamcs.servidor.validar_identidad
.\Centro.cmd estado
```

Iniciar los componentes y confirmar el escenario `etapa4` antes de ejecutar. El nombre del comando de regresión conserva compatibilidad y descubre también los casos nuevos. Para repetir sólo la parte local usar `.\Probar.cmd`. Sustituir el nombre del conjunto por uno propio cuando corresponda. Los ensayos de identidad requieren el navegador instalado, administran usuarios desechables del ámbito local y generan eventos reales de auditoría. Ejecutar de forma secuencial. No usar credenciales humanas.

## Regresión y estado

- **Base `68e6b9c1db25`.** Pasaron las 168 pruebas iniciales de `Probar.cmd etapa4`, diagnóstico e integración, comparación y las dos ejecuciones en navegador.
- **Etapa 5.** La entrega reúne 195 pruebas, las 168 iniciales y 27 nuevas de continuidad (15), monitoreo (8) y SGSI (4). La ejecución completa en el directorio de trabajo pasó 200 casos en 20,916 s para la fase local. Ese total incluye cinco pruebas adicionales de una revisión visual simultánea que no pertenece a los commits de esta etapa. El ZIP se valida aparte.
- **Corrección durante el ensayo.** En el primer intento tras el cambio de Java, la instancia descartable de Yamcs no encontraba el módulo del proyecto al usar Python aislado. Se añadió la raíz fija del programa tras validar rutas, manteniendo `-I`. La repetición completa pasó. Packet Viewer leyó 180 tramas y contrastó 3.420 valores, preservando los pares de secuencias 31/32, 62/63 y 93/94 con marca temporal compartida. La instancia confirmó 180 tuplas y cierre OFFLINE. En ambos modos, Chromium recorrió ocho vistas en escritorio y móvil, y Open MCT leyó la historia y 30 muestras nuevas.
- **Persistencia.** La misión principal conservó 31 tramas y el escenario del centro 180. Consultando en modo de lectura, los primeros 24 caracteres de SHA-256 sobre la concatenación UTF-8 de `str(row)` para las tuplas `SELECT * FROM tm ORDER BY seq` fueron `2430e801364b4cfeca4de07e` y `98966a4e7e65445ea662ba25` respectivamente en Python 3.12. Es una comprobación comparativa de filas locales, independiente de la verificación criptográfica del archivo.
- **Identidad.** Con cuentas de prueba se validó un único MFA para SOCL, Open MCT, Yamcs, Zabbix y Wazuh. Se confirmó la denegación sin rol, HTTP 403 de observador al actuar y HTTP 401 después de revocar, suspender y esperar 302 s en el ensayo independiente de expiración. Se retiraron los usuarios de prueba. Los 302 s corresponden al acceso en SOCL. No se extrapolan a todas las sesiones del navegador.
- **Aplicaciones.** En Zabbix pasaron 16 comprobaciones SAML, entre ellas autenticación local, firma y cifrado, un único cierre iniciado por el usuario, consulta, retiro de grupo, desaprovisionamiento en la siguiente entrada y eliminación de la cuenta de ensayo. Yamcs confirmó MFA, rol de consulta, cero mandos, 401 sin grupo, revocación y acceso local de contingencia.
- **Contingencia.** El corte completo ejerció la detención y recuperación de servicios. La [prueba específica con Keycloak ausente](../identidad/pruebas.md) es antecedente de la línea base. Una caída aislada del proveedor y el restablecimiento de un TOTP personal no se incluyeron en la medición de continuidad.
- **Permisos y versiones.** Se verificó la custodia cifrada de la cuenta local principal contra su registro sin cambiarla, el retiro de permisos amplios y la ejecución de Yamcs con Java privado. El [inventario](auditoria.md) devolvió los seis controles favorables.
- **Controles de copia.** Pasaron 15 pruebas locales de continuidad. Cubren el propósito de DPAPI, terminal privada, GCM, recuperación de una copia sintética con frase sin el archivo DPAPI, ruta, manifiesto, enlaces, destino existente, fallas del cierre, reanudación y barreras de la distribución Linux.
- **Monitoreo.** Se ejecutaron 18 simulaciones de ingestión, dos entregas del mismo lote con 14 recepciones y siete documentos, ocho casos de infraestructura y seis de misión. El [registro operativo](monitoreo.md) detalla el primer intento acelerado fallido y su repetición. Las ejecuciones de producto no se suman al contador de pruebas unitarias.

## Copia y recuperación

| Medición                 | `base-01`                                                        | `cierre-01`                                                                                              |
| ------------------------ | ---------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| Corte UTC                | 04:56:50                                                         | 05:09:32                                                                                                 |
| Entradas del manifiesto  | 116                                                              | 136                                                                                                      |
| Bytes de `centro.aes`    | 341.494.619                                                      | 335.955.380                                                                                              |
| Captura y comprobación   | 77,86 s hasta salida con error de reanudación                    | 76,17 s con reanudación correcta                                                                         |
| Interrupción observada   | 74,53 s hasta el primer intento de reanudación. Total sin medir. | 72,47 s de cierre y reanudación                                                                          |
| Misión                   | 31 y 180 tramas                                                  | 31 y 180 tramas                                                                                          |
| Identidad                | H2, MFA, usuarios, grupos, auditoría y cuatro clientes           | Mismos controles                                                                                         |
| Ingeniería               | Secuencia 180 y cero mandos                                      | Secuencia 180 y cero mandos                                                                              |
| Zabbix                   | 896 cortes, 39 métricas y 4 campos de contexto                   | 1.030 cortes, 39 métricas, 4 campos de contexto y 20 ítems de infraestructura                            |
| Wazuh                    | 8 alertas de SOCL, clúster verde                                 | 15 alertas de SOCL, clúster verde y clasificación `socl_clasificacion_v1` con código y tipos recuperados |
| Restauración descartable | Windows y Linux por separado. 42,359 s y 32,313 s.               | Recorrido conjunto en 65,125 s y repetición en 67,235 s.                                                 |

El primer arranque de SOCL encontró una referencia a un recurso visual ausente durante una edición concurrente. Se conservó la copia, se comprobó la referencia y se reanudó la consola original. Se añadió una comprobación de recursos antes del corte y se completó la segunda captura. La protección requiere evitar ediciones simultáneas.

En la repetición final de `cierre-01`, los hitos acumulados fueron 1,250 s para descifrado y extracción, 1,344 s hasta verificar las misiones, 19,891 s hasta verificar el proveedor y 34,313 s hasta completar Yamcs. El tramo de Linux tomó 31,657 s. El último corte de Zabbix fue a las 05:09:20 UTC, 12 s antes de la marca del conjunto. La recuperación del servidor de ingeniería comprobó lectura sin superusuario, ningún comando en el diccionario y SHA-256 de paquetes `ea15fbdff0a6e694108851b11e08dccd9dfb0e2c8b700c50cc35573d8f1e652d`.

El ensayo verifica componentes y sus archivos en puertos y espacios de nombres diferentes. La federación integrada se probó sobre el centro original. No se midieron la reconstrucción desde una estación vacía, la promoción, el ingreso federado entre copias aisladas ni el cambio de soporte físico. Para interpretar los tiempos y el riesgo de pérdida, consultar [continuidad](continuidad.md) y [recuperación Linux](recuperacion-linux.md).
