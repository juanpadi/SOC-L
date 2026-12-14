# Registro de aceptación · 14 de diciembre de 2026

[Alcance inicial y fallos](auditoria.md) · [Matriz de requisitos](matriz.md) · [Decisiones](arquitectura.md) · [Capturas y criterios de lectura](visual.md).

En la referencia conservada pasaron 351 pruebas en 71,997 s. Durante el desarrollo se ejecutaron 377 en 94,638 s. En el primer corte de distribución, Probar.cmd completó **379 pruebas en 77,140 s**. Tras las correcciones de reserva, aislamiento y arranque, pasaron **395 pruebas en 79,517 s** y Ruff no informó problemas. Tras añadir los casos de caché, procesos, alta de observabilidad e integridad de las entregas, pasaron **409 pruebas en 75,273 s**. Los ensayos con servicios reales se ejecutan aparte. Los números de A a H de scripts.aceptacion7 corresponden a fases de ese guion. La tabla siguiente usa los recorridos de la etapa 9.

Se verificaron las entregas de los diez CYB y las tres fichas IAM. Siete ejercicios CYB con Tierra y las tres fichas IAM incluyeron revisión sintética desde otra identidad. Los tres CYB de Essential se validaron mediante su comprobación técnica y el relevo. Se comprobó el funcionamiento de la evaluación. La valoración pedagógica con personas queda fuera de este cierre. Las guardias se realizaron en sesiones separadas. Los visores, las identidades y los cierres tienen alcances distintos, detallados en [forense](forense.md), [continuidad](continuidad.md) e [identidad](identidad.md).

| Recorrido | Ejecución y resultado | Límite y evidencia |
| --- | --- | --- |
| A · Principiante | Academia, veinte módulos, consulta de manuales, salto a NOM, dos mandos verificados, descarga de IMG01 con SHA-256 coincidente y entrega del expediente en la misma sesión. El ensayo de escritorio reabrió el respaldo en revisión 9 con 17 muestras. | [Lectura y recorridos](lectura.md) y [guion de la práctica](../../scripts/nominal9.cjs). |
| B · Misión | Cinco sesiones con roles separados. Contacto COR y USH, LOS previsto, FL-02, aislamiento por Yamcs, vuelta a nominal con autorización independiente y entrega con restricciones. | [Guion de navegador](../../scripts/turno7.cjs) y [conciliación](../../scripts/aceptacion7.py). Se usó el asistente gráfico original para los tres envíos. También se cotejaron archivo y acuses mediante la API autenticada. |
| C · Investigación | Cuatro identidades con MFA, dos alertas 550 en Threat Hunting y FIM, Zabbix, herramientas de Linux, copia, acuse, contraste de la TM 21 en Meridiano, MCT y Yamcs, recuperación y revisión en TM 43. Libro reabierto tras evaluación sintética. | [Misma guardia en el navegador](forense.md#recorrido-c-y-prueba-283-en-una-misma-guardia). |
| D · Identidades | Dos cuentas con TOTP, dos libros consecutivos, SSO, seis renovaciones observadas en Keycloak y cierre. 403 por falta de función y 401 tras revocar. Tres IAM con Samba, LDAPS y recuperación. Se verificaron desde la interfaz tres entregas, devoluciones por un segundo puesto y descargas. La observabilidad se ensayó por separado. | [Resultados por operación](identidad.md). El navegador pertenece al ensayo. Se abrió el diálogo de alta en Tk sin emitir una clave personal. |
| E · Tiempos | GUARDIA a TERM en 13,928 s. Inicios preparados en 1,335 s para Operations y 1,357 s para Cyber Range. La infraestructura de Cyber con Wazuh necesitó 59,918 s antes de comenzar. | [Comparación](preparacion.md) y [desglose de la estación](rendimiento-tierra.md). |
| F · Resiliencia | Cierre deliberadamente abrupto del Hub, dos procesos hijos finalizados, salud negativa, caducidad del pulso a los 14,45 s y reanudación en 1,84 s. Se rechazaron la sesión y la entrada anteriores con 401 y 403. Libro íntegro en T+5 con 2 TM. Reinicio independiente de Yamcs con 78 paquetes y llegada del 79. | [Corte en copia Essential](../../scripts/interrupcion9.py) y [guardia de 927 s](tierra.md). No se interrumpió un puesto personal. |
| G · Visual | Portada, Academia, ocho áreas de Meridiano, preparación, mantenimiento, Hub y visores nativos. 114 pares de variables, cuatro anchos, teclado, zoom y temas. [132 combinaciones y 43 comprobaciones de teclado](lectura.md). | [Antes y después](visual.md). El alcance es técnico. No se midió comodidad, uso con lector de pantalla ni fatiga en personas. |
| H · Aislamiento | Se probaron permisos negativos sobre funciones, datos, administración y mandos. Se reabrieron siete libros separados y se comprobaron los rechazos de escritura del visor. El caso de restitución empezó sin una copia de otro participante. | [Frontera de investigación](forense.md) y [restricciones](tierra.md). La evidencia respalda el conjunto de operaciones concedidas. No prueba aislamiento de un administrador con root sin restricciones. |

## Turno integrado

La ejecución completa duró 192,22 s en el ámbito temporal `4b96723ccdb6be2a`, con el libro `b360df3b39fc`. En la apertura se cotejaron 280 campos de ingeniería. Durante el segundo contacto, la sonda A llegó a 48,43387 °C en TM 1071. El calefactor consumía 38 W sin solicitud. El balance de la muestra era −4,75472 W. Se consultó la alarma de Yamcs y la serie TCS en Open MCT. Después de ejecutar TCS_ISOLATE, se confirmó la secuencia transmitido, recibido, aceptado, ejecutado y verificado, con CommandComplete en OK. La TM 1092 registró 33,14068 °C, consumo del calefactor de 0 W y balance de +13,22307 W. El perfil energético varía con la iluminación y la actividad. No se fijaron los valores de una práctica anterior.

La primera corrida llegó al contraste previo al reinicio y se detuvo porque el verificador todavía esperaba dos solicitudes nativas. Se incorporó el aislamiento al recuento exacto. Se repitió desde cero y se validaron las tres solicitudes SYS_QUERY, TCS_ISOLATE y SYS_MODE, además del cotejo de cada paquete antes y después del reinicio. La entrega final preservó dos productos y las restricciones de Córdoba y calefacción. La secuencia de generación llegó a 1106. Hay 79 recepciones, con un intervalo fuera de contacto y pruebas deliberadas de demora, duplicación y desorden. Al terminar, el archivo se reabrió y se retiraron las cuentas de prueba.

### Prueba desde la interfaz de mando

En la repetición `f0f7cc97df5411d6`, libro `bf8fc9733bc4`, se recorrieron todas las fases en **189,24 s**. Se utilizó el asistente [Send a command de Yamcs](https://docs.yamcs.org/yamcs-server-manual/web-interface/commanding/) de la copia local. En las dos primeras ejecuciones de este guion visual se detectó primero un selector de menú inadecuado y luego una comprobación que leía la selección antes de que terminara de actualizarse. Se pasó a identificar el valor por su texto visible y esperar su incorporación efectiva al formulario. Cada intento comenzó en una copia nueva. No se reenvían automáticamente órdenes con respuesta dudosa.

Se abrieron cinco puestos aislados en Chromium. El emisor seleccionó los argumentos en pantalla y pulsó Send para SYS_QUERY, TCS_ISOLATE y SYS_MODE. El guion confirmó una respuesta nativa por operación y un informe de Yamcs. Para el aislamiento se cotejaron los cinco acuses y CommandComplete en el archivo. El retorno a nominal fue denegado al operador sin aprobación independiente. Se confirmó la autorización de Dirección antes de liberar. Las TM 1071 y 1092 reprodujeron los valores de la corrida anterior. Se leyeron los dos consumos y ambas temperaturas en el diálogo de Open MCT. Se contrastó en la tabla de Meridiano la muestra 1092 de sonda A con calidad GOOD y tolerancia de 0,0051 °C por su redondeo. El guion combinó interfaz gráfica y acciones de la API autenticada para ajustar el ensayo, registrar el diagnóstico, liberar, entregar y evaluar. La evaluación es sintética.

![Asistente original en Yamcs para la operación sintética](capturas/yamcs-asistente.png)

![Comparación de la contingencia y la recuperación en Open MCT](capturas/recuperacion-mct.png)

El reinicio restituyó 78 recepciones, se añadió una nueva y se entregó el turno con dos productos. Quedaron registradas la indisponibilidad de COR y el aislamiento térmico. Se reabrió el archivo tras el cierre y se comprobó la retirada de las cuentas.

## Tiempos por fase

| Fase | Medición | Interpretación |
| --- | --- | --- |
| Portada en carpeta sin instalación | 0,096 s de servidor y 153 ms de navegación | Caché de paquetes disponible fuera de esa carpeta. Python sin paquetes de sitio. Sin Hub. |
| Academia sin instalación | 62 ms desde el clic | Las 20 lecciones y la comprobación de progreso completaron el recorrido previo a instalar. |
| Instalación local de dependencias | 12,86 s | Primer paquete de ensayo en otra carpeta de G. Sólo caché local, sin descargar dependencias. |
| Inicio en instalación preparada | 0,098 s hasta escuchar y 1439 ms de navegación | Las dos mediciones excluyen el tiempo que tarda Windows en abrir el navegador predeterminado. La ventana separada de mantenimiento tardó 1,391 s. |
| Essential, primer inicio tras abrir portada | 4,384 s hasta NOM disponible, 863 ms para abrir Hub | Incluye el intervalo de comprobación del puesto. |
| Misma portada y navegador | GUARDIA en 4,413 s y 874 ms para Hub. TERM en 4,389 s y 867 ms para Hub | Cada inicio crea otro libro. Los ciclos completos de NOM y GUARDIA duraron 6,988 y 6,970 s. Del primer clic en iniciar hasta la siguiente práctica disponible transcurrieron unos 11,4 s. |
| Consumo del servidor de entrada | 1,797 s de CPU, máximo residente de 66,39 MiB y E/S de lectura y escritura de 15,52 y 0,01 MiB | Contadores de Windows del servidor de entrada. La E/S incluye comunicaciones. No mide exclusivamente disco físico ni agrega todos los hijos. |
| Keycloak de ensayo | 29,92 s para arrancar | En el puesto habitual se reutiliza el proveedor central. El ensayo de identidad completo tardó 131,23 s. |
| Tierra en frío | 37,03 s frente a 46,6 s de partida | Dashboard bajo demanda requirió 42,22 s adicionales. [Desglose](tierra.md). |
| Guardia de paneles | 927 s | Continuidad durante actividad, revocación, vencimiento por inactividad y reingreso. |

La corrida posterior `cambioH` volvió a medir desde las acciones del usuario. El servidor de portada arrancó en 0,081 s, la navegación duró 1,395 s y el acceso a Academia 0,065 s. Con el sondeo ajustado durante las transiciones, los tiempos de NOM, GUARDIA y TERM fueron 2,369, 2,389 y 2,362 s. El acceso al Hub requirió entre 0,878 y 0,879 s. Desde Detener hasta la aparición del siguiente botón Abrir Hub transcurrieron 3,775 y 3,695 s. La repetición anterior dio 3,733 y 3,745 s. Se repitió el recorrido con entrega de IMG01 y 17 TM. El servidor de inicio acumuló 1,625 s de CPU, pico de 66,17 MiB y lectura/escritura de 15,54 y 0,01 MiB. Para las mediciones posteriores del segmento profesional consultá la [preparación del puesto](preparacion.md) y [Tierra](rendimiento-tierra.md).

En `cambioI`, con los cambios de lectura y procesos del último ciclo, el servidor escuchó en 0,09 s y la navegación duró 1,409 s. Academia abrió en 71 ms. El navegador completó las 20 lecciones, la entrega de IMG01 y el relevo de 17 TM. Los tres inicios tardaron 2,362, 2,386 y 2,362 s, el acceso al Hub entre 876 y 892 ms, y los cambios desde Detener hasta Abrir Hub 3,757 y 3,735 s. El servidor de entrada registró 1,766 s de CPU y un pico residente de 65,46 MiB.

La medición de Essential anterior a la portada era desde la creación del proceso hasta obtener salud. La medición desde el botón incluye la espera de la siguiente consulta. No son tiempos equivalentes. No se vació la caché de Windows. Los resultados representan este equipo y la carga del ensayo.

## Reproducción

Desde la raíz del proyecto con la instalación de pruebas preparada, ejecutar de a uno. Los guiones de navegador requieren Chromium local de Playwright. La [prueba de continuidad](continuidad.md) y la [forense](forense.md) describen cada CYB. La [prueba de identidad](identidad.md) incluye cada IAM.

```powershell
.\Probar.cmd
.\scripts\entorno.cmd local
$env:PLAYWRIGHT_BROWSERS_PATH = "$PWD\.local\browsers"
$env:TEMP = $env:TMP = $env:TMPDIR = "$PWD\.local\tmp"
.\.venv\Scripts\python.exe -B -m scripts.entrada9 --estudio
.\.venv\Scripts\python.exe -B -m scripts.entrada9 --capturas control
.\.venv\Scripts\python.exe -B -m scripts.entrada9 --continuidad --capturas continuidad
.\.venv\Scripts\python.exe -B -m scripts.validar_hub
.\.venv\Scripts\python.exe -B -m scripts.interrupcion9
.\.venv\Scripts\python.exe -B -m scripts.aceptacion7 --copia cierre-01
.\Distribuir.cmd
.\.venv\Scripts\python.exe -B -m scripts.validar_distribucion8
```

El primer ensayo de instalación encontró una aserción antigua que esperaba la letra G en el error de ruta. Se cambió por un caso de volumen de red rechazado antes de crear archivos. La prueba de distribución usa un directorio hermano temporal, extrae el commit, valida el instalador con caché sin conexión, comprueba el origen de los módulos y ejecuta los recorridos. La prueba final de cada ZIP se registra fuera del archivo para conservar su huella.

Para los dos primeros capítulos de práctica, ejecutar `scripts.entrada9 --tutorial --capturas clase` y luego `scripts.narrar9 clase` con el mismo intérprete y la opción `-m`. Usar un nombre de carpeta nuevo. Las salidas incluyen MP4, WebVTT y transcripción. La grabación no requiere una cuenta real.


La instalación aislada de `ae088f992a49` usó una carpeta temporal de G cuyo nombre contenía espacios, Ñ y una vocal acentuada. Se compararon los 626 archivos con Git. Con Python sin paquetes de sitio, el servidor tardó 0,095 s, la navegación 117 ms y la entrada en Academia 63 ms. Se verificaron las 20 lecciones y la persistencia. La instalación sin conexión tardó 10,39 s y se comprobaron 31 componentes. La regresión de esa extracción finalizó sin fallos con 409 pruebas en 75,984 s. También pasaron Primeros pasos, Entrenamiento y la escuela clásica en sus dos modalidades. Chromium emitió advertencias de rendimiento por lectura de píxeles de Canvas y WebGL en ambas modalidades clásicas. La cuenta del sistema y el equipo permanecieron iguales. Las [instrucciones de comprobación](distribucion.md) separan lo que puede verificar quien recibe la entrega de los pasos del mantenedor.

Las [instrucciones de grabación](tutoriales.md) y el [caso integral](forense.md) describen los recorridos complementarios. Con la distribución generada y el código en la misma revisión, `.\.venv\Scripts\python.exe -B -m scripts.informe9` genera una copia autónoma de la matriz con las capturas del ZIP. El informe enlaza los cuatro videos, sus textos y subtítulos cuando se incluye la carpeta adyacente `tutoriales`. Se rechaza una carpeta de lecciones incompleta. Para regenerarlo seguí el [procedimiento de verificación](distribucion.md). No incluye las credenciales ni los directorios de ensayo.
