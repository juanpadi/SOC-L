# Turno de formación en SOCL

La tripulación recibe ÑANDÚ-1 en contacto con Córdoba. Durante el turno tendrá que resolver una alarma térmica, explicar un hueco en la telemetría, detectar cuándo deja de publicar el observador y decidir si puede confiar en una copia recuperada.

**Duración estimada de dos horas.** Reservá diez minutos para preparar el puesto, cien para los ejercicios y diez para el relevo. Trabajá en parejas. Una persona opera y otra contrasta las decisiones con la evidencia. Intercambien funciones al terminar el tercer ejercicio. Quien coordina la práctica custodia las copias y autoriza el cierre.

| Práctica                        | Tiempo orientativo | Decisión que se evalúa                          |
| ------------------------------- | -----------------: | ----------------------------------------------- |
| 1. Operaciones de misión        |             20 min | Cuándo autorizar el retorno a nominal           |
| 2. Interpretación de telemetría |             15 min | Qué conclusiones admiten los datos recibidos    |
| 3. Indisponibilidad             |             15 min | Qué componente dejó de producir evidencia       |
| 4. Identidades                  |             15 min | Qué permiso conceder y cómo retirarlo           |
| 5. Alertas                      |             15 min | Qué investigar y qué avisos agrupar             |
| 6. Recuperación                 |             20 min | Qué demuestra el ensayo y qué queda por validar |

## Preparación y límites

- Usá un puesto de formación preparado en G. Para las prácticas 1 a 3, el puerto local 8765 debe estar libre. Si hay otra misión abierta, reservá otro turno o comenzá por las prácticas 4 y 5. **No detengas el centro en uso.**
- Abrí dos terminales de PowerShell en la raíz del proyecto. Elegí un nombre nuevo para cada grupo. Reemplazá `aula-001` en todas las órdenes si ya hay una carpeta con ese nombre en `.local\escenarios`, `.local\observacion` o `.local\conectores`. Nunca uses `principal` ni `etapa4` para simular fallas.
- Usá sólo cuentas locales creadas para ese escenario, con claves distintas y exclusivas del ensayo. No actives invitaciones personales, no provoques rechazos contra el proveedor real y no publiques eventos en los monitores del centro.
- La práctica 6 requiere un entorno de formación completo con una copia autorizada. Si falta, trabajá sobre el [informe de recuperación](recuperacion-linux.md) y marcá la actividad como **análisis documental, ejecución pendiente**.

En la primera terminal, con el escenario nuevo y detenido, creá las dos cuentas y arrancá la simulación. Cada titular ingresa su propia clave de 12 a 256 caracteres cuando se la pide el programa. Si aparece una solicitud para reemplazar una contraseña, cancelá y revisá el nombre del escenario.

```powershell
.\Iniciar.cmd --escenario aula-001 --cuenta vueloaula operador
.\Iniciar.cmd --escenario aula-001 --cuenta lecturaaula observador
.\Iniciar.cmd --modular --escenario aula-001
```

Ingresá a [Meridiano](http://127.0.0.1:8765/) con la cuenta local del ejercicio. Si aparece Keycloak, desplegá **Acceso local de emergencia**. La segunda persona puede entrar como observadora en un perfil independiente. Verificá el escenario en el pie, el rol en la cabecera y la integridad en **Seguridad**. Ante un bloqueo de integridad, suspendé las maniobras y aplicá [REC-01](../procedimientos.md#rec-01--interrupción-y-recuperación).

## 1. Operaciones de misión · Calefactor trabado

**Objetivo**

Separar el reconocimiento de una alarma, la corrección de la falla y la autorización del retorno.

**Contexto**

La nave está en modo `NOMINAL`, en pausa, a las 15:01:00 UTC simuladas. La telemetría inicial es la trama 31. Si el escenario ya tiene maniobras, usá uno nuevo para repetir esta secuencia.

**Procedimiento**

1. Anotá temperatura, consumo y estación. En **Misión**, confirmá **Simular falla**. Antes de avanzar, explicá qué protección se activó.
2. Pulsá **+60 s** una vez. Reconocé la alarma y pedile a la otra persona que determine, con el consumo a la vista, si la causa sigue activa.
3. Confirmá **Aislar calefactor**. Revisá en **Enlace** qué condición impide volver a nominal. No fuerces un comando inhibido.
4. Avanzá otros 60 s. Exigí contacto, alarma reconocida, calefactor aislado, temperatura de hasta 38 °C y batería de al menos 35 %. Si se cumplen los márgenes, confirmá **Volver a nominal** y buscá el cierre en **Eventos**.

**Resultado esperado**

El reconocimiento deja la nave en `SAFE`. Al aislar el calefactor cae la demanda. La vuelta a nominal se confirma por una trama posterior y el cierre de la alarma. Si falta una condición, mantener el modo seguro es la decisión correcta.

**Evidencia de resolución**

Registrá consumo y temperatura antes y después del aislamiento, la razón para esperar y los pares `TC ACEPTADO` y `TC VERIFICADO` de cada orden. Contrastá con [THM-01](../procedimientos.md#thm-01--calefactor-trabado).

**Reversión**

Dejá el reloj en pausa. Si la alarma sigue abierta, registrala para el relevo y repetí desde un escenario nuevo antes de pasar a la práctica 2.

## 2. Interpretación de telemetría · Dos muestras a la misma hora

**Objetivo**

Reconstruir una maniobra y distinguir un silencio orbital previsto de un fallo de adquisición.

**Contexto**

El operador afirma que la batería debería cargarse siempre que hay sol. Otra persona cree que dos tramas con la misma hora son duplicados. Usá los datos de la práctica 1 para evaluar ambas afirmaciones.

**Procedimiento**

1. En **Historial** buscá generación solar y consumo durante la falla. Calculá el balance en vatios como generación menos consumo. Compará el signo con la tendencia de la batería.
2. En Open MCT elegí **Fixed** y revisá **Temperatura** entre las 15:00:00 y las 15:03:05 UTC del 12 de diciembre de 2026. En la tabla de Meridiano compará secuencia, hora y modo antes y después del último comando.
3. Desde las 15:03:00 UTC, avanzá tres veces **+60 s**. Anotá la pérdida de señal prevista en **Estaciones** y la última trama de **Enlace**. Avanzá otro minuto y compará hora simulada, secuencia y antigüedad.
4. Confirmá **Próximo pase** y buscá el evento de adquisición. Compará la estación y la hora con la predicción. Revisá el intervalo entre pases en **Historial**.

**Resultado esperado**

Con 46 W de generación y 54 W de demanda, el balance de referencia es −8 W. Las tramas 93 y 94 del recorrido estándar comparten hora y representan estados distintos. Fuera de cobertura aumenta la edad de la última trama. Al readquirir señal vuelve a avanzar la secuencia.

**Evidencia de resolución**

Entregá el cálculo con unidades, las dos secuencias comparadas y un intervalo delimitado por pérdida y adquisición de señal. Indicá qué parte de la traza orbital es calculada y qué parte de la evolución térmica quedó sin medir. Consultá [COM-01 y ENG-01](../procedimientos.md#com-01--pérdida-y-readquisición).

**Reversión**

Cerrá Open MCT, conservá el escenario en pausa y anotá la última secuencia recibida.

## 3. Indisponibilidad · El observador dejó de publicar

**Objetivo**

Detectar una publicación vencida y demostrar que el servicio volvió a producir datos.

**Contexto**

La simulación pausada conserva la hora de misión. El [observador modular](../etapa3/observacion.md) sigue publicando aproximadamente cada cinco segundos reales. El lector de esta práctica sólo trabaja con archivos locales.

**Procedimiento**

1. En la segunda terminal ejecutá el siguiente bloque dos veces, con seis segundos de separación. Anotá las dos secuencias de publicación y el tiempo de misión.

   ```powershell
   $m = Get-Content -LiteralPath '.local\observacion\aula-001\metricas.json' -Raw -Encoding UTF8 | ConvertFrom-Json
   $m | Select-Object sample_seq, observed_at, mission_ms
   $m.values | Select-Object snapshot_valid, clock_alive, link_expected, link_up
   cmd.exe /d /c "call scripts\entorno.cmd local && .venv\Scripts\python.exe -B -m integraciones.conectores --escenario aula-001 --una-vez"
   $LASTEXITCODE
   ```

2. Con la misión pausada, cerrá las dos sesiones y detené **únicamente la terminal del escenario de aula** con `Ctrl+C`. Dejá pasar 35 segundos reales y repetí el bloque.
3. Reiniciá `.\Iniciar.cmd --modular --escenario aula-001`. Esperá la publicación inicial y repetí dos lecturas separadas por seis segundos. Contrastá la última trama de misión con la anotada al cierre.

**Resultado esperado**

En pausa avanza `sample_seq`. Tras la interrupción persiste el archivo, pero el lector informa `sin muestra reciente` y devuelve 1. En la nueva ejecución vuelve a informar `local` y devuelve 0. La numeración del observador puede reiniciarse. Evaluá el avance dentro de cada ejecución.

**Evidencia de resolución**

Armá una tabla con UTC real, secuencia, tiempo simulado, validez y código de salida en las tres fases. Explicá cómo se distingue este corte del hueco de la práctica 2. Si falla la lectura, distinguí un error de ruta de una muestra vencida.

**Reversión**

Pausá, cerrá las sesiones y detené la consola de aula. Ejecutá `.\Iniciar.cmd --escenario aula-001 --verificar`. Conservá el archivo si el control falla. Si el puesto vuelve al centro de formación, quien coordina retoma el [arranque habitual](../etapa4/README.md#operar-el-centro) antes de la práctica 6.

## 4. Identidades · Alta, cambio de función y baja

**Objetivo**

Conceder el acceso mínimo y comprobar que una autorización vencida deja de permitir acciones.

**Contexto**

Una persona necesita observar la misión y consultar Zabbix. Al finalizar el turno pierde temporalmente el dispositivo de segundo factor. La práctica usa un archivo de misión temporal y respuestas de identidad simuladas.

**Procedimiento**

1. Elegí los grupos según la [matriz de permisos](../identidad/README.md#administración-y-permisos). Decidí si corresponde habilitar órdenes o acceso a Wazuh. Explicá qué harías si la persona ya tuviera una cuenta local.
2. Escribí el orden de alta, comprobación de identidad, contraseña nueva y registro del segundo factor. Definí cómo conservarías el acceso de contingencia si se tratara del último operador.
3. Simulá en papel la pérdida del dispositivo. Elegí entre revocar sesiones y suspender la cuenta. Enumerá las sesiones de aplicaciones que requieren una comprobación adicional.
4. Contrastá tu decisión con los ensayos aislados. Leé los casos de [activación](../../tests/test_activacion.py) y [autorización](../../tests/test_oidc.py) que cubren tus decisiones.

   ```powershell
   cmd.exe /d /c "call scripts\entorno.cmd local && .venv\Scripts\python.exe -B -m unittest discover -s tests -p test_activacion.py -v"
   cmd.exe /d /c "call scripts\entorno.cmd local && .venv\Scripts\python.exe -B -m unittest discover -s tests -p test_oidc.py -v"
   ```

**Resultado esperado**

Se eligen `socl-observador` y `zabbix-lectura`. Una acción ajena al rol recibe 403. Ante revocación, cambio de rol o caída del proveedor, la sesión previa de SOCL recibe 401 y la revisión de misión queda intacta. Para la pérdida del dispositivo corresponde suspender, comprobar sesiones abiertas en cada producto y verificar identidad antes de rehabilitar.

**Evidencia de resolución**

Entregá una matriz pequeña de función, grupo, acción permitida y acción denegada. Citá dos nombres de prueba y su resultado observado. Diferenciá la simulación de una baja efectiva en Keycloak.

**Reversión**

Las pruebas retiran sus archivos temporales. No ejecutes el menú de administración del centro ni cambies factores personales.

## 5. Análisis de alertas · Una causa, varios síntomas

**Objetivo**

Priorizar eventos accionables, evitar duplicados y determinar cuándo cerrar un caso.

**Contexto**

Los siguientes cortes pertenecen a una misma ejecución sintética. La instantánea es válida, la integridad es conocida y falta señal. Antes de leer la solución, decidí en qué secuencia abrirías cada investigación.

| Muestras | Cobertura prevista | Proceso de vuelo | Integridad |
| -------- | ------------------ | ---------------- | ---------- |
| 1 a 4    | Sí                 | Caído            | Correcta   |
| 5 a 8    | Sí                 | Disponible       | Fallida    |
| 9 a 12   | Sí                 | Disponible       | Correcta   |
| 13 a 16  | No                 | Disponible       | Correcta   |

**Procedimiento**

1. Consultá [Monitoreo](monitoreo.md). Indicá cuándo revisar primero el proceso, cuándo preservar el archivo y cuándo investigar el enlace. Para cada caso elegí una comprobación en Zabbix y el evento asociado en Wazuh.
2. Agregá un segundo caso de mesa. Un mismo actor tiene cuatro fallos de autenticación, una entrega duplicada y un quinto fallo único dentro de 120 s. Decidí qué contarías si hubiese un ingreso válido antes del quinto fallo.
3. Compará tu cronología con los [casos sintéticos de monitoreo](../../tests/test_monitoreo_etapa5.py). Ejecutalos sin enviar eventos al centro.

   ```powershell
   cmd.exe /d /c "call scripts\entorno.cmd local && .venv\Scripts\python.exe -B -m unittest discover -s tests -p test_monitoreo_etapa5.py -v"
   ```

**Resultado esperado**

En la muestra 3 corresponde `PROCESS_DOWN` y en la 5, `INTEGRITY_FAILED`. La muestra 11 confirma `LINK_UNEXPECTED`. El fin de cobertura previsto no genera otra alerta. La repetición de una entrega se descarta. El quinto fallo distinto del mismo actor activa `IDP_AUTH_BURST` salvo que un acceso exitoso haya limpiado el contador.

**Evidencia de resolución**

Entregá la secuencia, regla, motivo, impacto posible y condición de cierre de cada caso. Explicá por qué un aviso de proceso y la falta de enlace simultánea pueden compartir investigación. Una muestra posterior sana requiere verificar la integridad antes de retomar operaciones.

**Reversión**

Retirá las fichas de mesa. El ensayo descarta sus temporales. Si aparece un hecho ajeno al ejercicio, separalo y seguí la [guía de incidentes](sgsi/incidentes.md).

## 6. Recuperación · Decidir si la copia sirve

**Objetivo**

Comprobar la autenticidad de un respaldo y demostrar que las aplicaciones recuperadas pueden leer datos coherentes.

**Contexto**

Quien coordina dispone de un centro de formación preparado y una copia autorizada. `base-01` identifica la referencia local. Si el conjunto asignado tiene otro nombre, sustituilo en todas las órdenes. La persona que custodia la copia ejecuta la prueba y comparte sólo los indicadores necesarios.

**Procedimiento**

1. Con el centro de formación completo disponible, consultá el inventario. Si hay comprobaciones pendientes, identificá la causa y suspendé el ensayo hasta que la persona responsable la evalúe.
2. Verificá el conjunto. Ante un error de autenticación o integridad, detenete y preservá el original. Si pasa, ejecutá el ensayo integral y anotá el tiempo transcurrido.

   ```powershell
   .\scripts\Continuidad.cmd inventario
   .\scripts\Continuidad.cmd verificar base-01
   .\scripts\Continuidad.cmd ensayar base-01 --parte todo
   ```

3. Compará la hora de corte con el último dato almacenado. Revisá la telemetría de misión, la comprobación de Keycloak y Yamcs, el historial de Zabbix y los resultados del Indexer y del Manager. Si necesitás repetir una parte, usá `--parte windows` o `--parte linux`.
4. Decidí si recomendarías continuar hacia una recuperación integral o si faltan evidencias. Consultá [Continuidad](continuidad.md), [Recuperación Linux](recuperacion-linux.md) y las [pruebas de etapa 5](pruebas.md).

**Resultado esperado**

La verificación acepta un conjunto íntegro y el ensayo devuelve resultados de las partes solicitadas. El dato más reciente puede ser anterior al corte. La duración medida incluye sólo el recorrido ejecutado. Una prueba parcial deja pendiente el resto de las aplicaciones.

**Evidencia de resolución**

Entregá hora de corte, antigüedad del último dato, segundos medidos, cantidad de series cotejadas, resultado de consulta de alertas y una decisión fundada. Identificá una comprobación todavía necesaria antes de habilitar usuarios en un destino permanente.

**Reversión**

El ensayo elimina el entorno de prueba. Comprobá el estado del centro de formación junto con quien lo custodia. No extraigas claves, no reemplaces archivos en uso y no intentes promover la copia. Si el ejercicio se interrumpe, dejá la revisión de temporales a cargo de la persona responsable.

## Evaluación y relevo

Asigná hasta **tres puntos por práctica**. Otorgá uno por elegir un procedimiento seguro, otro por explicar la decisión con datos y otro por entregar evidencia verificable y realizar el cierre. Como criterio de aula se propone aprobar con 15 de 18 puntos y las seis prácticas ejecutadas. Una actividad pendiente se vuelve a evaluar. Ante un intento de operar otra misión, cambiar una cuenta real o divulgar un secreto, interrumpí el turno y retomá desde la preparación.

Completá una fila por ejercicio en el parte de relevo. Usá el código del grupo y omití nombres personales, identificadores de cuenta, claves, códigos de segundo factor y capturas de sesiones.

| Práctica y escenario | UTC real y UTC simulada si aplica | Observación y referencia | Decisión y motivo | Reversión y pendiente | Puntos |
| -------------------- | --------------------------------- | ------------------------ | ----------------- | --------------------- | -----: |
|                      |                                   |                          |                   |                       |        |

Para cerrar, la segunda persona debe poder reconstruir una decisión con el parte y distinguir qué se observó en el simulador, qué se reprodujo con datos sintéticos y qué servicios se recuperaron efectivamente.
