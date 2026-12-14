# Procedimientos operativos de ÑANDÚ-1

Las prácticas usan exclusivamente el simulador local. El operador controla la misión. Un observador puede acompañar la revisión desde una sesión separada en el mismo equipo. Antes de cada ejercicio, registrá el nombre de escenario que figura en el pie y distinguí la hora UTC simulada de la UTC real de la bitácora.

## OPS-01 · Apertura de turno

1. Arrancá el escenario previsto. Para practicar sin afectar la misión principal podés usar `.\Iniciar.cmd --escenario practica-01` con un nombre nuevo.
2. En [Meridiano](manual.md#recorrido-por-meridiano), confirmá usuario, rol, hora simulada, estado del reloj, última trama y alarma activa. Si la instancia es recuperada, leé los últimos eventos antes de ordenar un cambio de modo.
3. En **Seguridad**, verificá el archivo. Revisá espacio en G, tamaño de la base y estado del hilo del reloj. Si se bloquea el archivo, aplicá **REC-01**.
4. En **Estaciones**, identificá la estación actual o el siguiente pase y sus tiempos previstos. En **Enlace**, verificá la antigüedad de la telemetría.
5. Continuá si la sesión está vigente, el motor está activo y se entiende el estado de la nave. Si hay una alarma, conservá la pausa hasta identificar su causa.

## THM-01 · Calefactor trabado

**Objetivo.** Resolver una activación no solicitada del calefactor y demostrar el retorno mediante telemetría y bitácora.

**Condición de partida para repetir las cifras.** Escenario recién creado en pausa a las 15:01:00 UTC del 12 de diciembre de 2026. La estación es Córdoba, la TM es la 31 y el modo es `NOMINAL`. En **Misión** deben quedar 4 min 51 s hasta la pérdida de señal (LOS). Mantené el reloj pausado durante esta práctica. Usá el botón **+60 s** de la barra del reloj para avanzar de a un minuto.

| Orden | Intervención | Evidencia para seguir |
|---:|---|---|
| 1 | En **Misión**, confirmá **Simular falla**. | Alarma THM-01, modo `SAFE` y calefactor trabado. La demanda aumenta de 24 a 54 W. |
| 2 | Pulsá **+60 s** una vez. | TM 62. La temperatura pasa de unos 27,5 a 41,1 °C. Incluso con 46 W solares la batería entrega potencia. |
| 3 | Pulsá **Reconocer alarma**. | Queda registrado el operador. La alarma y la demanda persisten. |
| 4 | Confirmá **Aislar calefactor**. | TM 63. El consumo cae a 16 W y la temperatura sigue alta. En **Enlace**, el retorno debe estar inhibido. |
| 5 | Avanzá 60 s **una sola vez**, desde la alarma o la barra del reloj. | TM 93. Unos 35,5 °C, batería por encima del 35 % y calefactor sin consumo. |
| 6 | Confirmá **Volver a nominal**. | TM 94. Modo `NOMINAL` y demanda de 24 W. Desaparece la alarma. |
| 7 | Abrí **Eventos** e **Historial → Temperatura**. | Buscá `ALARMA`, `ACK`, los pares `TC ACEPTADO` y `TC VERIFICADO` con sus identificadores, y `CIERRE`. Contrastá la curva con los instantes de las órdenes. |

![Modo seguro y alarma térmica a los 120 s](capturas/alarma.png)

La activación no solicitada dispara la protección sin esperar a que el nodo alcance 45 °C. El reconocimiento es una acción del puesto de control. El aislamiento sí cambia la nave. Las tramas 93 y 94 comparten la hora 15:03:00 UTC. La secuencia distingue la muestra previa al comando de la confirmación posterior.

**Si las condiciones difieren**, mantené `SAFE`. Cuando no haya señal, adquirí un pase antes de enviar TC. Después del aislamiento esperá hasta 38 °C o menos y al menos 35 % de batería. Si persiste el bloqueo, revisá iluminación, causa, reconocimiento y bitácora. El motor verifica los valores sin redondear. Si el ejercicio se ejecutó con otras velocidades o en otro pase, los números de secuencia pueden diferir.

![Historial térmico y confirmación de modo nominal](capturas/historial.png)

## COM-01 · Pérdida y readquisición

1. Desde el cierre de THM-01 a las 15:03:00 UTC, avanzá tres veces 60 s. El primer fin de pase previsto es a las 15:05:51. Desde el escenario inicial sin maniobra, avanzá cinco veces 60 s.
2. Confirmá la pérdida de contacto. Verificá que la posición calculada cambie y que se conserve el último número de TM. La alerta indica su edad. Los TC y la inyección de falla quedan inhibidos.
3. Abrí **Estaciones** y anotá la siguiente adquisición prevista. Al iniciar la simulación, el primer pase de Córdoba ya estaba en curso. El comienzo geométrico precede a la primera trama.
4. Confirmá **Próximo pase**. El modelo integra el intervalo y se pausa. En la primera readquisición se espera Ushuaia a las 16:27:08 UTC. Verificá la nueva TM y los eventos `LOS`, pérdida de señal, y `AOS`, adquisición de señal.
5. Comprobá en el historial la ausencia de muestras durante el intervalo. No interpretes el hueco previsto como un fallo de integridad.

## ENG-01 · Revisión en Open MCT

Abrí **Open MCT** desde la barra del reloj o desde **Historial**. En el árbol de ÑANDÚ-1 elegí **Carga de batería** y después **Temperatura**. Usá **Realtime** y avanzá el reloj en la consola para seguir la adquisición. Para reconstruir THM-01 en una misión nueva, elegí **Fixed** y consultá el 12 de diciembre de 2026 de 15:00:00 a 15:03:05 UTC.

El visor recibe puntos de las ventanas en que hubo contacto. Un comando puede compartir milisegundo UTC con otra lectura cuando la misión está en pausa. Para analizar ambos valores consultá la tabla por secuencia en la consola. Cada consulta devuelve hasta 20.000 muestras recientes del rango. Si se alcanza el límite, dividí el intervalo.

![Open MCT con la evolución de carga antes y después del aislamiento](capturas/ingenieria.png)

## OPS-02 · Modo seguro preventivo

En contacto, abrí **Enlace** y confirmá **Activar modo seguro**. Se espera `OPS-01` en el campo de alarma, carga útil desconectada y reducción de 8 W. Reconocé la alarma. Si se cumplen los márgenes térmicos y de batería, confirmá **Volver a nominal**. La evidencia de cierre es una TM nominal asociada al identificador del TC.

## EPS-01 · Reserva baja

Si la primera TM en modo seguro indica reserva ≤25 %, revisá iluminación, demanda y batería. Reconocé, conservá `SAFE` y compará muestras durante pases iluminados. Con calefactor apagado, generación superior al consumo y batería de al menos 35 %, comprobá también el límite térmico antes de volver a nominal. El modelo sencillo puede saturarse a 0 Wh sin representar el apagado de electrónica. La prueba automatizada de umbrales usa una misión temporal. La consola no permite editar directamente la batería.

## REC-01 · Interrupción y recuperación

- **Reinicio ordinario.** Cerrá con `Ctrl+C`, volvé a iniciar el mismo escenario y verificá el evento de reinicio, modo, alarma, reconocimiento y última TM. El reloj debe regresar pausado. Una alarma abierta antes del cierre sigue pendiente de resolución.
- **Archivo inconsistente.** Detené el proceso. Preservá el directorio afectado con su clave y, si existen, sus archivos auxiliares de SQLite. Registrá el último instante y secuencia confiables. No modifiques manualmente la base. Un bloqueo de integridad invalida las sesiones.
- **Restitución.** Seguí [Respaldar y recuperar](manual.md#respaldar-y-recuperar). Elegí una copia confiable anterior al incidente y un nombre nuevo. Contrastá la secuencia recuperada con la última referencia de turno, el momento de la copia y las cuentas esperadas. Explicá la pérdida de datos posterior al respaldo antes de operar. Si no existe copia confiable, iniciá otro escenario y conservá el afectado.

## FIN-01 · Cierre de turno

Pausá el reloj. Comprobá la última TM, alarmas reconocidas o pendientes, último TC verificado y siguiente pase. Verificá el archivo en **Seguridad**, cerrá sesión desde la cabecera y detené el proceso con `Ctrl+C`. Para preservar el punto de partida del próximo turno, ejecutá un respaldo con nombre único. El informe de turno debería identificar escenario, operador, UTC real, UTC simulada, última secuencia, decisiones pendientes y nombre del respaldo.
