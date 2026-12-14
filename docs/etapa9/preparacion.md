# Reserva, inicio de práctica y cambio de escenario

## Operación

Instalá los componentes sólo desde Mantenimiento. Para estudiar no hace falta abrir servicios operacionales. En **Operaciones de misión** o **Cyber Range** elegí perfil, práctica, modalidad y opciones antes de preparar la infraestructura.

- **Preparar infraestructura** inicia una copia privada de Linux y un proceso de Yamcs con archivo vacío. El panel de Wazuh se espera sólo si fue solicitado. El proveedor personal sigue independiente. El puesto permite estudiar durante la espera.
- **Comenzar práctica** aparece cuando los servicios requeridos pasaron las comprobaciones. Se conserva la selección inicial. La reserva vence a los diez minutos de estar lista. Se puede cancelar desde Estado de la práctica. Al vencer se liberan los procesos. En ambos casos se conserva el último libro y no se crea uno nuevo.
- **Iniciar práctica** es la vía directa. En Cyber Range el panel opcional puede seguir iniciándose mientras se accede al Hub. Su estado se informa por separado. En Essential sólo se ofrece el inicio directo.
- **Abrir Hub** requiere el pulso del supervisor y una respuesta de salud del Hub con el identificador de esa misma instancia. En el perfil profesional iniciá sesión con tu identidad personal. Un inicio previo sólo se aprovecha mientras Keycloak lo siga autorizando.
- Para cambiar de práctica guardá tu trabajo y usá **Detener**. Al cambiar de libro en el mismo puesto personal, la sesión de Keycloak puede seguir vigente. Antes de entregar el equipo, **salí del Hub** y verificá el cierre de sesión. Detener infraestructura y cerrar una sesión personal son operaciones distintas.

## Límites de confianza

El supervisor conserva el bloqueo de una única práctica. Reserva un identificador aleatorio que no exista en el almacén de Yamcs. La reserva no publica un puesto de mando, no recibe muestras de misión y no inicia el reloj del ejercicio. Cada seis segundos se vuelven a comprobar el cliente de Keycloak, ambos enlaces y la ausencia de paquetes y órdenes pendientes, el receptor, la vigencia de la sonda de Zabbix y los paneles solicitados. La comprobación se repite al comenzar. Una pérdida invalida la preparación. Pueden quedar en disco los archivos de ingeniería de una reserva retirada, sin asignar al ejercicio siguiente.

El navegador presenta un identificador opaco vinculado a la reserva visible. La solicitud atraviesa la misma sesión privada del lanzador. Se protege localmente con DPAPI, se liga al supervisor y a la reserva, y caduca en quince segundos. Una señal atrasada no selecciona el escenario de otro supervisor. El libro, la primera trama, los roles efectivos y la sesión del Hub se crean en sus respectivas fases. El Hub queda habilitado tras conciliar la primera trama con Yamcs. Las comprobaciones de arranque son observaciones puntuales. Durante la guardia se consulta el estado vivo en Puestos.

No se comparten índices mutables, archivos de exposición, datos de misión, permisos o discos de dos ejercicios. La [medición por fase de Tierra](rendimiento-tierra.md) explica la decisión de mantener copias desechables, sin levantar Wazuh en Operations. Los visores del ensayo de preparación usan puentes separados en `127.0.0.53` y `127.0.0.54`. Los dos puentes y el retorno OIDC de la terminal de aula usan la dirección local literal para evitar una resolución inversa al arrancar.

## Mediciones desde la interfaz

En el mismo equipo y con el navegador ya abierto, la corrida `05d7054ed4a51444` utilizó preparación secuencial. En `41e5ddae5f05e51f` se solapó el inicio de Yamcs y Tierra y se eliminó la resolución inversa de los puentes. Cada arranque en frío creó una nueva copia de los servicios. No se borró la caché del anfitrión. En ambos casos el proveedor sintético se había restaurado previamente. Las diferencias describen dos ejecuciones y no aíslan el aporte individual de cada cambio.

| Intervalo real en Operations | Primera medición | Segunda medición |
| --- | ---: | ---: |
| Preparar infraestructura hasta poder comenzar | 45,091 s | 21,742 s |
| Comenzar GUARDIA hasta Abrir Hub | 3,939 s | 4,396 s |
| Abrir Hub hasta enlace de ingreso | 0,155 s | 0,147 s |
| Abrir Hub hasta página autenticada con alta MFA automatizada | 2,400 s | 2,432 s |
| Detener GUARDIA hasta poder elegir otra práctica | 2,375 s | 2,376 s |
| Inicio directo de TERM con otra copia | 47,573 s | 25,373 s |
| Cambio completo de GUARDIA a TERM | 49,951 s | 27,751 s |
| Abrir segundo Hub hasta página autenticada | 1,335 s tras salida explícita | 1,052 s con SSO |

Los tiempos del navegador incluyen las consultas de estado de la portada. No se suman los 7,2 s de inactividad intencional antes de consumir la reserva a los tiempos de lanzamiento. Se comprobó durante la espera que no hubiera libro y que Abrir Hub estuviera oculto. En el segundo recorrido el operador cerró la pestaña del primer puesto y detuvo la práctica conservando su sesión personal. No se introdujeron credenciales al abrir el siguiente. Se verificaron dos libros independientes de una muestra y el retiro de usuarios del ensayo. El cambio superó el objetivo de 20 s. Reutilizar la estación modificada invalidaría el aislamiento. [Cambios de escenario en Essential](lectura.md).

El proceso de ensayo consumió 11,266 y 10,344 s de CPU, pico residente de 79,12 y 76,94 MiB y 3365,95/2654,06 y 3365,58/2654,04 MiB de E/S de lectura/escritura. Son contadores acumulados del proceso Windows que incluye la restauración. No representan disco físico ni la memoria y CPU de todos los hijos o de WSL.

### Tercera medición desde el puesto

En `945c62da1cf935b8` se usó la [extracción selectiva para Operations](rendimiento-tierra.md#segunda-pasada-exclusiva-de-operations) después de autenticar la copia completa y se redujo el intervalo de actualización durante las transiciones. La preparación duró 19,217 s. El clic de Comenzar práctica a Abrir Hub llevó 3,858 s. El acceso al primer puesto requirió 0,155 s hasta la página de ingreso y 2,238 s incluyendo identificación y alta automatizada del factor. Detener llevó 1,347 s. TERM desde el arranque directo necesitó 21,707 s. La entrada al segundo Hub por SSO tardó 1,073 s sin completar otro formulario.

El cambio completo llevó **23,058 s** frente a 49,951 s al comienzo. La diferencia con la meta es de 3,058 s. Esta comprobación incluye una copia fresca y el archivo inicial de ingeniería. El arranque de la estación por separado aún requiere entre 15,000 y 15,906 s en los dos últimos ensayos de Tierra. Un entorno ya aprovisionado por práctica podría acortar ese intervalo, con un costo adicional de memoria y volúmenes privados. No se dejó un segundo entorno residente.

### Retiro antes de iniciar

En el mismo ensayo, cancelar PLAN desde la portada tomó 1,337 s. NOM venció y retiró los servicios en 5,361 s con el plazo de validación reducido a cuatro segundos. El navegador confirmó que no se podía abrir un Hub y la inspección final encontró exclusivamente los libros íntegros de GUARDIA y TERM. No quedó una señal para iniciar. El proceso completo de los cuatro arranques, con restauración, acumuló 16,625 s de CPU, un máximo residente de 79,68 MiB y E/S de 5909,06 y 4499,89 MiB.

### Cyber Range con Wazuh Dashboard

En `143c87dbfeee9c42`, el navegador registró 58,826 s desde Preparar infraestructura hasta poder comenzar CYB-01. El supervisor indicó 58,2 s de preparación interna. La diferencia incluye la comunicación y la espera de la siguiente consulta del lanzador. Se verificaron el agente y el panel de Wazuh, el receptor, la sonda de Zabbix, el proveedor y los dos enlaces del archivo. El tiempo para abrir la práctica ya preparada fue de **3,367 s**. Desde Abrir Hub, el acceso sin autenticar apareció en 0,156 s y la página identificada con MFA en 2,195 s. El cierre necesitó 1,873 s. Se reabrió el libro y se verificó la primera recepción.

El proceso de este ensayo acumuló 8,141 s de CPU, 75,40 MiB de pico residente y 2119,8 y 1744,12 MiB de E/S. Esta prueba acota el arranque. El [recorrido de investigación](forense.md) comprueba por separado el resto del ejercicio hasta la entrega.

![Servicios confirmados antes de crear el libro de CYB-01](capturas/reserva-cyber.png)

## Verificación del código de ingeniería

En cada inicio se comprueban el paquete original de Yamcs y el compilador ECJ con sus SHA-256. Se confrontan las bibliotecas instaladas contra sus bytes originales, excluyendo las de serie y TSE. La reutilización de las nueve clases exige un inventario exacto, rutas seguras y las dos huellas fijadas en [instancia.py](../../integraciones/yamcs/avanzado/instancia.py). La primera incluye los ocho archivos fuente, versión prevista de Java, identificadores de los paquetes y opciones de compilación. La segunda se calcula sobre los nombres y bytes de las clases. Se regeneran las clases que falten o hayan cambiado y se rechaza una salida inesperada. Si cambia el código fuente se recompila sin reutilizarlo hasta definir y revisar otra referencia. La comprobación no autentica toda la instalación de Windows ni el contenido completo de la JVM instalada.

Con `.\.venv\Scripts\python.exe -B -m tests.validar_compilacion9` se utilizó el compilador real en una carpeta privada, sin servidor. La primera preparación de bibliotecas y clases tardó 3,025 s. La repetición con las mismas huellas llevó 0,227 s. Se alteró una clase de la copia y luego se la quitó. Los intentos posteriores recompilaron y recuperaron la huella de salida en 1,169 y 1,165 s. No se toca la carpeta del operador.

## Diagnóstico del ciclo completo

En `d14bcf2a5cf64635` la práctica ya preparada se abrió en 1,340 s. En el cambio a TERM, medido desde Detener hasta poder abrir el nuevo Hub, se obtuvieron 20,540 s. La preparación paralela de Linux terminó a los 11,969 s de su fase. Para disponer del servidor de archivo se esperaron otros 5,468 s. La primera trama y el acuse llevaron 0,875 s adicionales. El tiempo de punta a punta incluye además el cierre, los controles iniciales y la actualización de la portada. El registro de fases guarda estados y tiempos relativos sin credenciales.

Se probó [limitar la compilación de HotSpot a C1](https://cr.openjdk.org/~redestad/8202711/open.01/src/hotspot/share/runtime/simpleThresholdPolicy.hpp.cdiff.html) en `7cd29677464f5c4d`. El cambio todavía llevó 20,055 s. Se retiró esa opción para conservar el comportamiento de la JVM en guardias largas.

### Resolución de nombres de la JVM de práctica

Los registros del proceso mostraron, entre otros intervalos, una pausa de unos cinco segundos antes del inicio de la extensión web y otra de unos dos segundos al inicializar la identidad del canal. No hay necesidad operacional de identificar una interfaz física. Los dos extremos de la práctica están configurados con direcciones de bucle local literales. Se generó un identificador de canal aleatorio por proceso según el mecanismo de [Netty](https://netty.io/4.1/xref/io/netty/channel/DefaultChannelId.html). Además se usa el [archivo de resolución privado de OpenJDK 17](https://github.com/openjdk/jdk17u/blob/master/src/java.base/share/classes/java/net/InetAddress.java#L1078-L1105) con una sola entrada para localhost.

Los ajustes se pasan sólo al proceso Java de Campus o de validación. No cambian el DNS de Windows, el archivo de nombres del sistema, la MAC del adaptador, la configuración global de Java ni el servidor de turnos independiente. El identificador de Netty no se usa para autenticación, atribución ni firmas. Las restricciones de sockets y de origen, el inicio de sesión y los acuses de telemetría se mantienen. La comparación mide las dos modificaciones juntas y no atribuye a cada una la duración completa de una pausa.

### Medición de Operations tras el ajuste

En `07f12e04c2827367` se mantuvieron el inicio real de los procesos, el cambio de libro y los controles de cancelación y caducidad. Los tiempos de navegador incluyen la espera hasta que las acciones se pueden utilizar.

| Acción | Tiempo |
| --- | ---: |
| Preparar GUARDIA con una estación nueva y archivo de ingeniería vacío | 12,690 s |
| Comenzar con la infraestructura comprobada | 1,335 s |
| Abrir Hub hasta el ingreso, antes de introducir el factor | 0,157 s |
| Acceso completo con el alta sintética del segundo factor | 2,312 s |
| Detener GUARDIA | 1,343 s |
| Lanzar TERM en directo con otra estación y libro | 12,583 s |
| **Cambio completo de GUARDIA a TERM, desde Detener hasta Abrir Hub** | **13,928 s** |
| Abrir el segundo Hub e ingresar con SSO | 1,104 s |
| Detener TERM | 1,344 s |
| Cancelar la reserva de PLAN | 1,336 s |
| Vencer y retirar la reserva de NOM con límite de ensayo de 4 s | 4,871 s |

La serie de cambios medidos fue 49,951 → 27,751 → 23,058 → 20,540 → 20,055 → 13,928 s. La última observación queda 6,072 s por debajo de la meta. En la fase de TERM, el archivo se encontraba disponible al finalizar los 11,172 s de preparación de la estación. La primera recepción y su confirmación llevaron otros 0,875 s. Los dos libros íntegros se reabrieron con una única muestra y referencias distintas. No se abrió un libro al cancelar o vencer. El supervisor del ensayo registró 15,328 s de CPU, un máximo residente de 79,23 MiB y 5921,54/4487,35 MiB de E/S. Los servicios descartables eran nuevos. La JVM, las bibliotecas y las clases verificadas estaban instaladas y Windows conservaba sus cachés. No se infiere una cota de tiempo para otros equipos ni para cambios de ejercicio en Cyber Range.

### Medición de Cyber Range tras el ajuste

En `0bea2d69b0cb26ea` la preparación nueva de CYB-01 con el panel y el agente de Wazuh tardó 59,918 s. El botón para comenzar apareció sólo después de confirmar esos componentes y los de Operations. La práctica preparada abrió en **1,357 s**. La página de acceso apareció en 0,142 s y el primer ingreso con MFA terminó en 2,226 s. El cierre llevó 1,833 s. Se reabrió un único libro íntegro de CYB-01 con una recepción. Para el proceso de ensayo se registraron 8,312 s de CPU, máximo residente de 75,86 MiB y 2123,00/1740,99 MiB de E/S.

La preparación de una copia completa de seguridad sigue dominando el tiempo. Se puede preparar al empezar la clase y leer el material mientras se comprueba la estación. Se conservan la restauración verificada y la reconstrucción de los índices modificables por ejercicio. El laboratorio actual no garantiza cambios en menos de 20 s entre dos entornos con Wazuh. Un segundo entorno descartable preparado de antemano requeriría memoria, almacenamiento e identidades adicionales. No se lo dejó operativo.

## Reproducción

Con el Campus instalado, la copia fría `cierre-01` y los puertos de ensayo libres, ejecutá por separado desde la raíz, en PowerShell.

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_reserva9
.\.venv\Scripts\python.exe -B -u -m scripts.preparacion9
.\.venv\Scripts\python.exe -B -u -m scripts.preparacion9 --cyber
```

El [arnés](../../scripts/preparacion9.py) aloja el supervisor en un hilo para acotar los destinos HTTP a la restauración. Usa el cliente de ensayo y los orígenes de validación en lugar de usuarios personales. Se ejecutan las herramientas reales y el [navegador](../../scripts/preparacion9.cjs) opera el lanzador y los dos puestos. El tiempo de crear un nuevo proceso del supervisor en Windows se mide por separado en Essential. Las capturas y el JSON de tiempos quedan en `.local/etapa9/preparacion`. El rastreo de cancelación, caducidad y errores de sonda incluye [pruebas controladas](../../tests/test_reserva9.py).


El guion de Operations agrega dos reservas al final de las pruebas de GUARDIA y TERM. Una se cancela por el botón de la portada. Para la última se reduce sólo en el proceso de ensayo el intervalo de 600 a 4 segundos. Se vuelve a comprobar que quedan exactamente los dos libros iniciales, que no se publicó el Hub durante la espera y que el último libro sigue siendo recuperable. Este caso acelerado no mide diez minutos de inactividad.
