# Ensayos del transporte de tierra

Estas mediciones identifican qué se comprobó en el componente. La aceptación del centro utiliza otra sesión nueva con su propio Control, sus consumidores y sus estados. [El guion integral](../../scripts/aceptacion7.py) abre `estacion(validacion=True)` y entrega al método `aceptar` una función que opera sobre el turno en ejecución. No importa un JSON de una corrida anterior.

## Pruebas previas a la aceptación

Se usó la copia de continuidad `cierre-01` en la distribución `SOCL-Lab`. Las horas de esta sección corresponden al 13 de diciembre de 2026 **UTC**. La carga, el rendimiento y la memoria son observaciones locales sobre este equipo.

| Ejecución                          | Comprobación                                                                                                                                                                                                     | Resultado                                                                                                                                                                                                                                   |
| ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Transporte inicial                 | 100 solicitudes de 954 bytes por el enlace virtual, nginx y receptor. Contraste binario individual.                                                                                                              | 100 respuestas idénticas. Media 0,751 ms, mediana 0,715 ms y máximo 1,599 ms.                                                                                                                                                               |
| `cf6649d474d2930ab516c7bd1f6f3e26` | Corte, diagnóstico, recuperación, revocación e integridad en la misma instancia con autenticación MFA.                                                                                                           | Se cumplieron las comprobaciones C, D y FIM de la estación. Los datos del corte eran bloques de ensayo de 954 bytes. Esta prueba aislada queda limitada al transporte.                                                                      |
| `c2b3573548ce033e3b6324a7c8cf3587` | Modalidad normal sin realm ni acceso de ingeniería. Se codificaron las 51 muestras de 138 parámetros de [la secuencia térmica](../../integraciones/ingenieria/ensayo.py) y se decodificaron los bytes recibidos. | 51 entregas exactas, 51 comparaciones de registros completas y ninguna entrega fallida. Media 0,749 ms, mediana 0,725 ms, máximo 1,588 ms. La prueba adicional corta elevó a 52 el total de transportes, sin incrementar el contador de TM. |

### Corte y recuperación

- A las 23:57:21.393 el gestor emitió `110741`. Zabbix mostró el problema y valor cero en la muestra de las 23:57:26. La interfaz estaba activa, nginx no estaba en ejecución, el socket estaba cerrado y HTTP no respondió. El diagnóstico leyó seis líneas del registro.
- El recorrido transmitió cinco bloques correctos en la fase sana, hizo cinco intentos fallidos durante la interrupción y obtuvo cinco respuestas completas después. Durante la caída hubo **cero entregas**. Zabbix confirmó valor uno sin problema en la muestra de las 23:57:28. Wazuh emitió `110746` y `110742` a las 23:57:29.857.
- La configuración de **Ground Segment Operations · SOCL** fue leída con el visor por la API de Zabbix. La página contenía 19 widgets. Se verificaron los valores de los ítems. Esta comprobación no cubre la representación gráfica del frontend PHP.

### Identidad e integridad

- A las 23:57:35.858 Wazuh registró `110725` por un alta TOTP de la cuenta reservada. En perfiles separados del navegador se verificó la denegación de consola al usuario investigado y la operación de seguridad en Keycloak. El cierre y el bloqueo devolvieron HTTP 204 en ambos casos. Se pasó de una sesión a cero, se comprobó la cuenta deshabilitada, se requirió nuevo inicio en el portal y se cotejaron ambos eventos administrativos. El gestor recibió `110747` y `110748`.
- El aviso de texto produjo `554` a las 23:57:42.638. Con la interfaz abajo el proceso continuó activo y la solicitud HTTP quedó interrumpida. Se confirmó la cuarentena, el contenido íntegro y la ausencia del original. El gestor recibió `553` a las 23:57:46.538. Volvieron HTTP y la medición sana posterior de Zabbix. También se observaron las reglas de administración `110743`, `110744` y `110745`.
- En el cierre, la memoria proporcional de los procesos de la copia Linux fue 462 862 KiB. La medida no incluye Windows, el navegador ni las JVM del anfitrión. Los resultados agregados se guardaron en el directorio privado de esa sesión. No se promovieron a una práctica personal.

### Pérdida prevista y operación sin terminal

La segunda sesión alternó contexto de contacto y LOS. Durante LOS se informaron 145 segundos de edad simulada, sin estación seleccionada, con Córdoba y Ushuaia habilitadas y Canarias indisponible. Después de ocho segundos de observación, Zabbix confirmó los cinco valores, servicio disponible y cero problemas activos para `SOCL-Aula`. El gestor no presentó alertas de aula. La memoria proporcional Linux observada en ese corte fue 457 694 KiB.

Se verificó el rechazo de intervención sin ingeniería y la ausencia del límite de 3 900 s en la línea efectiva de arranque de esta copia. Al salir, una comprobación no pudo seguir enviando. Esto confirma la configuración y el cierre, sin acreditar un ensayo de duración de 65 minutos ni de varios turnos.

## Cobertura y límites

- [Los controles de la adaptación](../../tests/test_tierra7.py) ejercitan respuesta inválida, corrupción, corte del canal, tamaño, distinción de comprobaciones cortas y telemetría, denegación de administración, antigüedad, contexto orbital, deduplicación, registro privado y salida. Junto con [los controles de aula](../../tests/test_tierra6.py) suman 20 pruebas unitarias.
- La comprobación de tiempos mide el intervalo monotónico de la llamada local de transporte. No estima retardo orbital ni ofrece una cota para equipos con otra carga. La antigüedad de TM en el panel proviene del modelo de misión. Las marcas de Wazuh y Zabbix siguen el reloj real.
- La prueba de identidad usa cuentas sintéticas, automatización del navegador y MFA sobre el proveedor real del aula. El ingreso humano de secretos y la renovación manual de una sesión vencida requieren revisión de operador. No se indujeron cambios administrativos sobre cuentas del centro, alteraciones de configuración no autorizadas ni caída deliberada del propio Zabbix.
- Para contrastar los resultados con una ejecución actual, usá el [procedimiento de operación](tierra.md) y las cuatro fases del [guion de navegador](../../scripts/turno7.cjs). Comprobá la última secuencia del turno, la serie de Open MCT, las observaciones del archivo de Yamcs y la sonda del mismo receptor. El caso de integridad del terminal se registra como `FIM` y se mantiene separado de las pruebas de calidad de telemetría.
