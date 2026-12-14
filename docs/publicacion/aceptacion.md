# Aceptación de Cyber Range en un Windows independiente

**Protocolo de aceptación del perfil avanzado.** El recorrido autónomo de diez pasos sigue pendiente en la alpha. La disponibilidad de las fuentes no acredita la instalación del aula. Registrar fecha UTC, versión de Windows, memoria, CPU, almacenamiento y virtualización anidada, revisión completa, nombre del ZIP y SHA-256. Usar sólo el ZIP versionado de `Distribuir.cmd` y su suma verificada. El equipo debe ser nuevo o restaurado a una instantánea limpia y descartable autorizada. Sin SOC-L, distribuciones WSL previas, credenciales, servicios, cachés privadas, unidades compartidas ni recursos del puesto de desarrollo. Reservar una red aislada con descargas autorizadas para instalación. No habilitar ingreso desde la LAN.

Una persona nueva debe poder seguir únicamente la [guía de instalación](instalacion.md) y el [asistente](aprovisionamiento.md). Documentá el tiempo y resultado de cada paso, los reinicios y la intervención necesaria. Si se necesita una orden manual de aprovisionamiento o asistencia del desarrollador, registrá el fallo, corregí la causa, reconstruí y volvé a empezar en una copia limpia. La CI, los ensayos sintéticos y las evidencias de etapas históricas no sustituyen el recorrido.

| Paso | Acción observable | Evidencia mínima sin datos personales |
| --- | --- | --- |
| 1 | Al finalizar el asistente abrí SOC-L desde la instalación nueva | Portada, perfil disponible y estado de requisitos |
| 2 | Iniciá sesión mediante el proveedor del aula y el segundo factor | Puesto autorizado y retorno a la portada o Hub. No grabes el inicio de sesión |
| 3 | Elegí Cyber Range, ejercicio CYB-07, y prepará la infraestructura con panel y receptor | Identificador sintético del ejercicio, estado de los servicios y hora de inicio |
| 4 | Abrí Wazuh desde Mis accesos y entrá en Threat Hunting | Señal del agente de esta práctica, intervalo y hora de recepción. Si no aparece, comprobar el filtro temporal y el agente |
| 5 | Abrí Zabbix y consultá los últimos datos del mismo ejercicio | Valor, antigüedad e identificador de la sonda antes del incidente |
| 6 | Abrí Yamcs y Open MCT en la sesión autorizada | Dos lecturas comparables de la misma muestra con secuencia y hora de misión |
| 7 | Investigá la interrupción simulada de la sonda siguiendo el enunciado de CYB-07 | Diferenciá la falta de datos de la sonda y la recepción de telemetría de nave. Conservá hipótesis, evidencias de las consolas y límites |
| 8 | Desde el puesto de Análisis confirmá la recuperación prevista por el ejercicio | Acción autorizada en la bitácora y hora de ejecución |
| 9 | Verificá que la sonda vuelve a entregar datos | Nueva muestra posterior a la intervención, agente activo y Zabbix actualizado. La recuperación no reconstruye el hueco previo |
| 10 | Cerrá expediente, evaluación y sesión. Detené la práctica en la portada | Confirmación de cierre y servicios del ejercicio detenidos. Distinguir el proveedor persistente de los procesos de la práctica |

Si el alta se pide al abrir el Hub, registrá el momento real de la autenticación. Repetí el acceso después de cerrar la sesión para verificar persistencia. Registrá cualquier diferencia con estas instrucciones antes de aceptar. Un paso fallido, omitido o sin evidencia deja el resultado abierto. No adjuntes URLs de sesión, factores, alias personales, bases, material criptográfico, registros crudos o copias de la VM.

La prueba adicional de operaciones verifica que Yamcs reciba telemetría durante contacto y que las vistas de ingeniería sean de consulta. Academia requiere persistencia de la primera lección tras recargar. Essential requiere una primera imagen entregada con integridad comprobada. Para finalizar verificá la recuperación de la VM sólo bajo autorización de su custodio.
