# Etapa 5 · Seguridad, resiliencia y preparación operacional

Guía para la estación local de SOCL Austral–Meridiano sobre la base `68e6b9c1db25`. El nombre del escenario en servicio sigue siendo `etapa4`. Usá esta guía con la [operación del centro](../etapa4/README.md) y la [administración de identidades](../identidad/README.md).

## Inicio del turno

1. Comprobá `.\Centro.cmd estado`. Si el centro está detenido, usá `.\Centro.cmd iniciar`. Revisá que el escenario y el pulso sean los esperados, que los consumidores hayan recibido datos y que la secuencia coincida con el parte anterior.
2. Ingresá con MFA por [Meridiano](http://127.0.0.1:8765/). En **Seguridad**, verificá la salud de los servicios y la edad de las observaciones. Separá el tiempo de misión del reloj UTC del anfitrión.
3. Revisá los [avisos de infraestructura y misión](monitoreo.md) y el último [corte verificado](continuidad.md). Una pérdida de contacto prevista no requiere abrir un incidente por sí sola.
4. Antes de operar, anotá cualquier diferencia de identidad, secuencia, reloj o integridad. Ante una discrepancia de integridad conservá la pausa, preservá la evidencia y aplicá el [procedimiento de incidentes](sgsi/incidentes.md).

| Tarea                                              | Referencia                                                                                                                                      |
| -------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| Revisar límites técnicos, comunicaciones y cuentas | [Auditoría](auditoria.md) y [versiones, avisos y certificados](versiones.md)                                                                    |
| Interpretar Wazuh, Zabbix y una baja de identidad  | [Monitoreo y revocación](monitoreo.md)                                                                                                          |
| Respaldar, verificar y recuperar                   | [Plan de continuidad](continuidad.md) y [detalle de SOCL-Lab](recuperacion-linux.md)                                                            |
| Contrastar tiempos, resultados y límites           | [Registro de pruebas](pruebas.md)                                                                                                               |
| Priorizar riesgos y controles                      | [SGSI experimental](sgsi/README.md), [tratamientos](sgsi/riesgos.md), [aplicabilidad](sgsi/aplicabilidad.md) y [evidencias](sgsi/evidencias.md) |
| Organizar un turno de prácticas                    | [Seis ejercicios y parte de relevo](entrenamiento.md)                                                                                           |

## Entrega y próximos controles

`.\Distribuir.cmd` crea un ZIP del commit actual y su `SHA256SUMS` en `.local\distribuciones`. Conservá ese identificador junto al inventario del corte. Las credenciales, bases de datos, binarios instalados y copias cifradas quedan fuera. Al preparar un entorno, seguir las instrucciones de instalación de [SOCL](../../README.md), [centro](../etapa4/README.md) e [identidad](../identidad/README.md), y verificar el runtime de ingeniería con `.\scripts\Continuidad.cmd java`.

Antes de depender de esta instalación para un curso, rotar los secretos que se hayan compartido y comprobar el acceso de contingencia. Priorizar una copia independiente y su ensayo sin el perfil original, un procedimiento nominal de recuperación de TOTP, parches pendientes y el cierre de sesiones SAML por aplicación. Repetir el turno con una segunda persona y registrar el tiempo real de recuperación incluyendo la decisión de volver a operar. Los responsables, objetivos y controles del SGSI son propuestas sujetas a revisión.
