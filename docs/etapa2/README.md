# SOCL · Segmento terrestre local

**Etapa 2 · Austral–Meridiano · ÑANDÚ-1**

Una misión sintética, tres procesos Python y una sola autoridad operacional. El motor de control mantiene el reloj, las autorizaciones y el archivo de referencia. El objetivo del ensayo es comprobar que se puede separar la adquisición de telemetría sin cambiar el resultado operativo de [Meridiano](base.md).

## Demostración desde G

Con las dependencias ya preparadas, comprobá que el puerto 8765 esté disponible. Desde PowerShell en la raíz del proyecto ejecutá lo siguiente.

```powershell
.\Iniciar.cmd --modular --escenario etapa2
```

1. La terminal muestra tres PID y el identificador de ejecución. Si el escenario es nuevo, creá su operador local. Abrí [Meridiano](http://127.0.0.1:8765/). El pie identifica el escenario y el modo modular.
2. En **Seguridad** comprobá los tres procesos, el número de paso y el prefijo de la ejecución. En una misión nueva en pausa coinciden el paso 31 y la TM 31. El paso cuenta también intercambios sin recepción. Una restauración puede mostrar el paso 0 junto a una TM de la ejecución anterior.
3. En **Misión**, sin activar el reloj, confirmá **Simular falla**, avanzá **+60 s** y reconocé THM-01. En **Enlace** aislá el calefactor. La verificación remite a la TM 63. Avanzá **+60 s** y volvé a nominal. La TM 94 cierra la alarma. Consultá **Eventos** y la temperatura en **Open MCT**.
4. Avanzá tres veces **+60 s**. En T+360 s desaparece el enlace. La última recepción sigue en TM 179. **Próximo pase** produce TM 180 en Ushuaia a T+5228 s. El número de paso avanzó también durante el hueco. La [prueba de referencia](../../tests/test_referencia.py) compara todas esas muestras.
5. Pausá, cerrá sesión y detené el servicio con Ctrl+C antes de verificar o exportar. Usá un identificador de lote nuevo.

```powershell
.\Iniciar.cmd --escenario etapa2 --verificar
.\Iniciar.cmd --escenario etapa2 --exportar turno-01
```

El escenario queda en `.local\escenarios\etapa2` y el lote en `.local\exportaciones\turno-01`. La misión principal sigue en `.local\mission`. **`.\Iniciar.cmd` sin argumentos mantiene el modo clásico.** Los dos modos usan el mismo puerto, en turnos separados. El modo se elige al arrancar, sin migración del esquema SQLite. Para repetir el ejercicio desde cero elegí otro nombre de escenario.

![Seguridad en Meridiano con control, simulador y enlace activos](seguridad-modular.png)

## Arquitectura en ejecución

```mermaid
flowchart LR
    UI["Meridiano<br/>Operador y observador"] <-->|"HTTP local"| M
    O["NASA Open MCT<br/>Ingeniería"] -->|"GET latest e history"| M
    subgraph PC["Una PC Windows · mismo usuario"]
        M["P0 · Control de misión<br/>Reloj, vuelo, reglas, HTTP"]
        N["P1 · ÑANDÚ-1<br/>Energía, calor, modo"]
        L["P2 · Enlace<br/>Cobertura y paquete de TM"]
        A[("SQLite<br/>TM, eventos y estado")]
        M -->|"Paso y orden autorizada"| N
        N -->|"Estado físico propuesto"| M
        N -->|"Lecturas sintéticas"| L
        M -->|"Geometría, tiempo y secuencia"| L
        L -->|"Paquete validable o ausencia"| M
        M <-->|"Único escritor de misión"| A
    end
    A -. "Misión detenida" .-> E["Exportación local<br/>Eventos, métricas y manifiesto"]
```

El navegador corre en la misma PC. Las flechas entre P0, P1 y P2 representan tres canales privados de `multiprocessing.Pipe`. Los enlaces entre procesos no abren puertos TCP o UDP. La consulta a Open MCT se sirve desde el origen de la consola. El exportador es un comando de mantenimiento fuera del ciclo de control.

| Responsabilidad | Implementación | Límite |
|---|---|---|
| P0 · Control | [Mission](../../socl/mission.py), [Flight](../../socl/flight.py), [archivo](../../socl/archive.py) y [HTTP](../../socl/web.py) | Autoriza al actor por rol y revisión. Calcula órbita, iluminación, ventanas y condiciones de mando. Es el único que decide alarmas, reloj, aceptación de TM y persistencia. |
| P1 · Simulador | [nandu.py](../../socl/nandu.py) | Recibe únicamente el estado físico, intervalo, luz, contacto, posible orden aprobada y condición de muestreo. Devuelve un estado candidato al motor y envía las lecturas directamente a P2. Nunca recibe las cuentas ni la clave de archivo por esta interfaz. |
| P2 · Enlace | [enlace.py](../../socl/enlace.py) y [paquete.py](../../socl/paquete.py) | Con las lecturas y geometría del mismo paso decide si se recibe. Forma el producto sintético con metadatos de tierra. No aprueba órdenes ni opera el reloj. |
| Coordinación | [segmento.py](../../socl/segmento.py) y [canales](../../socl/ipc.py) | Arranca los hijos con `spawn`, comprueba su respuesta, correlaciona cada intercambio y valida el resultado. El estado definitivo vive en P0. |
| Ingeniería | [Adaptador de Open MCT](../../socl/static/mct.js) | Consulta nueve canales y recupera muestras históricas. La actualización depende del reloj de P0. Ningún segundo motor sincroniza la misión. |

### Un avance completo

1. El reloj o una acción con revisión vigente toma el bloqueo del archivo y abre una transacción. P0 divide el intervalo según los pases, con pasos de hasta 2 s en contacto y 10 s fuera, ajustados a los límites y al instante final. Se conservan [las ecuaciones originales](../dinamica.md).
2. Para cada paso, P0 entrega a P1 el estado físico anterior y a P2 la geometría de muestreo, con tiempo y siguiente secuencia. En puntos intermedios de un hueco se transmite una ventana nula. Un TC o la falla didáctica usan un paso de duración cero.
3. P1 calcula la evolución y envía las lecturas directamente a P2. La respuesta de estado a P0 permite continuar la simulación durante la pérdida de contacto. **El estado interno de la nave no se publica como TM recibida.**
4. P2 aplica la máscara de 10° y elige la estación de mayor elevación entre COR, USH y CAN. Con cobertura forma un paquete de 76 octetos. Sin cobertura o sin muestreo responde con ausencia explícita. Una respuesta ausente por error de transporte es un fallo.
5. P0 verifica las transiciones discretas de la nave, el mensaje, la estructura del paquete y la coherencia de los datos con el estado candidato, la geometría y la secuencia. Sólo entonces agrega la TM y resuelve alarmas y confirmaciones. Se conserva la última TM durante un hueco.
6. El conjunto de pasos, eventos, revisión y punto de control se confirma en una transacción. Ante un fallo del intercambio, se revierte hasta el último estado confirmado y se registra la pausa en otra transacción si el archivo está disponible. El control queda bloqueado hasta reiniciar. No se conmuta automáticamente al modo clásico.

La orden de entrenamiento viaja del motor al simulador después de comprobar contacto e interbloqueos. Esta etapa simula la recepción de TM y la condición de contacto para los mandos. Quedan fuera los protocolos de subida, receptor físico, demodulación, latencia de propagación, colas de retransmisión y almacenamiento a bordo diferido.

## Decisiones y condiciones para avanzar

| Decisión | Fundamento y condición de revisión |
|---|---|
| Procesos locales con dos hijos sin estado persistente | Permiten interrumpir cualquiera de ellos y descartar una operación incompleta. La misma física sirve para el modo clásico. Un reloj independiente o una cola asíncrona requerirían reglas de retraso y reconciliación. |
| Canales de biblioteca estándar y una solicitud por paso | Evitan un servicio de mensajería, puertos adicionales y otra fuente de persistencia. El coste es espera síncrona bajo bloqueo, medido en las [pruebas](pruebas.md). |
| Paquete experimental con cabecera SPP | Permite ensayar longitud, APID, contador, precisión y detección de errores. El contenido integra mediciones de tierra. El [contrato y las fuentes CCSDS](ccsds-yamcs.md) delimitan lo implementado. |
| Yamcs bajo evaluación | El primer ensayo previsto es la lectura offline de copias con diccionario de TM. Falta contrastar un lector independiente. Sin servidor instalado, acceso a la API ni autoridad de mando. |
| Exportación local cerrada | La [proyección](exportacion.md) permite diseñar futuras entradas de Wazuh y Zabbix sin agentes en el anfitrión. Falta probar cada consumidor en un entorno autorizado. |
| Meridiano operativo, Vector experimental | [La comparación de Salud](vector.md) muestra una ventaja vertical y una pérdida de ancho para las tendencias. Se conserva el ensayo de C en Austral sin modificar la vista operativa de Salud. |

## Recursos, operación y recuperación

- Entorno ensayado en [Windows 11 x64, NTFS en G y CPython 3.12.10](../auditoria.md). Se reutilizan `.venv`, `node_modules` y la efeméride DE421 local. Para aceptación de navegador se requiere Node, Playwright y el Chromium ya preparado en `.local\browsers`. Las dependencias bloqueadas siguen siendo las de la [línea base](base.md). El modo de misión y `Probar.cmd etapa2` se detienen si faltan componentes, sin instalarlos.
- Una sesión de misión necesita loopback `127.0.0.1:8765` disponible, permiso de ejecución de procesos locales y escritura en el proyecto de G. El servidor utiliza cuatro hilos de trabajo. Se suman los dos procesos Python al motor existente y el navegador del operador. No exige permisos de administrador, máquinas virtuales, Java, agentes ni servicios residentes.
- Reservá espacio para base, diario de transacción, archivos temporales, respaldos y lotes. Revisá **Seguridad → Infraestructura local** antes de ejercicios prolongados. La prueba corta mide el tamaño de una misión pequeña, sin establecer capacidad máxima ni requisito mínimo de RAM. El archivo mantiene el historial y su verificación completa crece con el número de filas.
- Si falla el segmento, revisá el aviso, el último TC confirmado, la última TM y **Eventos**. Detené la consola y verificá el escenario. Ante una verificación correcta, repetí el arranque modular y contrastá el estado recuperado antes de decidir otra acción. Cada inicio crea una ejecución distinta y recupera el reloj pausado.
- Si falla la integridad, conservá la carpeta afectada y usá la [recuperación verificada](../manual.md) en otro escenario. Los respaldos contienen las credenciales y la clave. Para regresar a la referencia histórica, la rama `design/meridiano` conserva `47eb61c`. No hace falta retroceder en Git para ejecutar el modo clásico.

La [revisión de seguridad](seguridad.md) detalla las fronteras, los controles y los riesgos residuales. La [validación reproducible](pruebas.md) distingue las pruebas observadas del trabajo futuro.
