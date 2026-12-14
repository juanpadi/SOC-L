# SOCL · Centro de operaciones

**Etapa 4 · Austral–Meridiano · ÑANDÚ-1**

La consola de misión, Open MCT y los tres productos externos trabajan con el escenario sintético `etapa4`. El único componente con autoridad para aplicar acciones de misión es el motor de SOCL. Los servicios de ingeniería y supervisión se pueden detener sin cerrar el control.

[Operación y acceso](#operar-el-centro) · [Arquitectura y límites](#arquitectura-y-límites) · [Pruebas](pruebas.md) · [Yamcs](yamcs.md) · [Wazuh](wazuh.md) · [Zabbix](zabbix.md)

![Meridiano en Seguridad con los cuatro consumidores del escenario de laboratorio](meridiano.png)

## Operar el centro

En la PC preparada, abrí una terminal de Windows sin elevar privilegios en la raíz del proyecto. Ejecutá lo siguiente si el centro está detenido.

```powershell
.\Centro.cmd iniciar
.\Centro.cmd estado
```

El primer comando inicia los servicios en segundo plano, comprueba la disponibilidad y espera una entrega de métricas. Abrí [Meridiano](http://127.0.0.1:8765/#seguridad) y elegí **Seguridad → Estado de integraciones**. Los enlaces llevan a las interfaces reales. Usá **Ingresar con Keycloak**. El [acceso personal con segundo factor](../identidad/README.md) sirve para todo el centro. Cada producto conserva su sesión y los accesos locales de emergencia de la siguiente tabla. Las horas de esa sección están en UTC de anfitrión. La cabecera de la consola mantiene la UTC simulada de misión.

| Interfaz | Cómo consultar el acceso en una terminal privada | Primer dato útil |
|---|---|---|
| [SOCL](http://127.0.0.1:8765/) | `.\Centro.cmd credenciales socl` muestra las cuentas iniciales del ejercicio creado en esta PC. Usá `observador` para consultar y `operador` para continuar la misión. | El caso de aceptación terminó pausado en USH, con 180 TM. |
| [NASA Open MCT](http://127.0.0.1:8765/mct) | Abrilo desde la misma sesión de SOCL. | La [vista de ingeniería](mct.png) consulta el archivo de misión. El indicador registra la última consulta de esa sesión. |
| [Yamcs](http://127.0.0.2:18090/) | `.\Centro.cmd credenciales yamcs` | Instancia `socl` y procesador `realtime`. Usá el [intervalo del ejercicio](yamcs.md#operación) del 12 de diciembre de 2026, 15:00 a 16:28 UTC. Tras reiniciar, los valores actuales esperan una nueva muestra. El archivo histórico permanece. |
| [Wazuh Dashboard](https://localhost:18443/) | `.\Centro.cmd credenciales wazuh` | Discover, patrón `wazuh-alerts-*`, filtro `rule.groups:socl`. Elegí un intervalo que incluya el 13 de diciembre a las 03:39–03:43 UTC. Sólo se indexan avisos. |
| [Zabbix](http://127.0.0.3:18081/) | `.\Centro.cmd credenciales zabbix` | Monitorización → Datos más recientes. `SOCL-infra` para los servicios y `SOCL-etapa4` para la operación. |

Wazuh utiliza una CA privada. El navegador puede advertir que no la reconoce. Antes de ingresar datos, contrastá el certificado con la [huella del archivo local](wazuh.md#consulta-del-operador). No se agregó ninguna CA al almacén de confianza de Windows. Mantené los nombres y direcciones indicados para separar las cookies de cada origen.

La telemetría del ejercicio está archivada. Para producir lecturas nuevas ingresá como operador y avanzá con **+60 s** durante contacto. El observador toma un corte cada cinco segundos reales y Yamcs sondea su bandeja cada diez. Compará la secuencia confirmada en Yamcs con el total de SOCL. Wazuh informa por separado el último evento en su entrada y la hora de la última alerta indexada. La secuencia de Zabbix se reinicia en cada ejecución. Una diferencia de unos pocos cortes puede deberse al intervalo de consulta.

### Administración y recuperación

| Objetivo | Orden y alcance |
|---|---|
| Revisar los servicios | `.\Centro.cmd estado` informa disponibilidad, conexión y acuses. `.\Centro.cmd diagnostico` exige dos cortes, verifica la configuración de consulta en Yamcs, la entrada de Wazuh y los valores en Zabbix. |
| Medir el equipo | `.\Centro.cmd medir` toma dos mediciones espaciadas al menos 30 s y deja `.local\etapa4\recursos.json`. |
| Iniciar o detener un componente | `.\Centro.cmd iniciar yamcs` o `.\Centro.cmd detener yamcs`. También se admiten `socl`, `wazuh`, `zabbix`, `puente` y `servicios`. Este último agrupa los tres productos y el puente. |
| Recuperar | `.\Centro.cmd recuperar zabbix` reinicia sólo ese subsistema. `.\Centro.cmd recuperar` reinicia el conjunto con los datos existentes. No borra ni recrea una base dañada. |
| Detener todo | Pausá la misión y cerrá la sesión. `.\Centro.cmd detener` cierra el control administrado, el puente y los productos. La distribución puede tardar en pasar a detenida. No se fuerza el cierre de WSL. |
| Verificar la misión detenida | `.\Iniciar.cmd --escenario etapa4 --verificar` y el [procedimiento de respaldos](../manual.md#respaldar-y-recuperar). La copia de misión no incluye las bases de los productos externos. |

Un servicio arrancado mediante `Iniciar.cmd` en otra terminal conserva su propio ciclo de vida. Cerralo allí con Ctrl+C antes de administrar esa misión mediante `Centro.cmd`. Los procesos administrados usan bloqueos privados y señales de cierre en G. No hay una API web que los inicie o detenga. La puesta en marcha es explícita después de reiniciar Windows.

Si se interrumpe la entrega, revisá `.local\etapa4\estado.json`, `puente.log`, `soporte.log` y `socl.log`. Un pulso vencido deja de acreditar disponibilidad. Una alarma por integridad exige detener el ejercicio y preservar archivo y clave. El puente fija un solo `archive_id`. Una restauración con otro origen exige un entorno independiente para evitar mezclar historias. No borres cursores, claves ni archivos de misión para forzar una recuperación. Las credenciales iniciales de la demostración dejan de ser válidas si las cambiás mediante el [procedimiento de cuentas](../manual.md#cuentas-y-escenarios).

## Reproducir la instalación

Se requiere Windows x64 con WSL 2 ya habilitado, Java 17 con escritorio, Python 3.12, Node y las [dependencias de SOCL en G](../manual.md#reproducir-la-instalación-en-g). La aceptación heredada utiliza además los [recursos locales de etapa 3](../etapa3/yamcs.md#preparación-local) y Chromium Headless Shell. El instalador de etapa 4 no habilita características de Windows, instala hipervisores, configura el firewall ni modifica distribuciones existentes ajenas a SOCL. Si falta WSL 2 o Java, hay que resolver primero ese requisito con autorización del propietario.

En una copia nueva sin otra distribución `SOCL-Lab` registrada en esa cuenta, prepará las dependencias base y ejecutá `.\Centro.cmd instalar`. El aprovisionamiento obtiene software de Ubuntu, Yamcs, Eclipse, Zabbix y Wazuh mediante HTTPS. La operación normal usa recursos locales. La instalación puede reiniciar productos y regenerar configuraciones del laboratorio. Repetila sólo en una ventana de mantenimiento. Se verificó la repetición sobre esta instalación.

- La [imagen Ubuntu 24.04.5 amd64](https://releases.ubuntu.com/noble/) se contrasta con [SHA256SUMS](https://releases.ubuntu.com/noble/SHA256SUMS). El [instalador](../../integraciones/laboratorio/linux.py) fija la huella `bb415d824822c4b878125729af451a5d18fb13d1cf5cbed9a7393ad64ac6039e`. Prepara el archivo de importación en G sin configuración interactiva de primer inicio ni accesos directos de Ubuntu.
- Se [importa por usuario con WSL](https://learn.microsoft.com/en-us/windows/wsl/use-custom-distro) el disco `.local\etapa4\linux\ext4.vhdx`. La [configuración de esa distribución](https://learn.microsoft.com/en-us/windows/wsl/wsl-config) habilita systemd y desactiva el montaje automático de unidades, el montaje por fstab, la interoperabilidad y la incorporación del PATH de Windows. La distribución personal permaneció detenida y predeterminada durante los ensayos.
- Se preparan las cuentas de servicio, el canal y los productos. Una instalación nueva admite `.\Centro.cmd iniciar` para crear la cuenta del operador. Como alternativa inicial, `.\Centro.cmd ensayar` reserva un escenario nuevo, genera dos claves aleatorias, reproduce el ejercicio de referencia y lo mantiene en pausa hasta 30 minutos o hasta Ctrl+C. No lo ejecutes sobre el escenario ya usado. Después podés continuar con `.\Centro.cmd iniciar`.
- Los directorios de etapa 4 en G limitan el acceso a la cuenta actual, SYSTEM y administradores. Las claves se guardan fuera de Git. En la copia preparada, el escenario de demostración y sus dos accesos existen sólo en esta computadora.

## Arquitectura y límites

```mermaid
flowchart LR
  M[Meridiano] --> P[SOCL · control de misión]
  P <--> N[ÑANDÚ-1]
  N --> L[Enlace simulado]
  L --> P
  P --> A[(Archivo de misión)]
  P --> O[NASA Open MCT]
  P --> C[Copias verificadas en G]
  C --> B[Puente local]
  B -->|TM de 76 octetos| Y[Yamcs y RocksDB]
  B -->|WSL · entrada estándar y HMAC| D
  subgraph SOCL-Lab
    D[Receptor socl-export] -->|JSONL| W[Manager → Filebeat → Indexer → Dashboard]
    D -->|39 métricas| Z[Sender → Zabbix Server → PostgreSQL]
    G[Zabbix Agent] --> Z
  end
```

- **Operaciones.** Se conservan la [separación modular](../etapa2/README.md), los modelos, la autorización, el archivo y las 39 métricas. El observador publica además bloques de hasta 256 paquetes para el escenario `etapa4`. Valida la cadena de TM y la huella de recepción cuando existe. Las escrituras de copias quedan fuera del bloqueo de control.
- **Ingeniería.** El [puente](../../integraciones/laboratorio/puente.py) envía las secuencias pendientes desde la última confirmada en el archivo de Yamcs. El servidor sólo dispone de un enlace de entrada por archivos. Los usuarios sólo tienen privilegios de consulta. Los paquetes no habilitan un retorno hacia el motor. El [perfil](../etapa3/perfil.md) sigue siendo experimental.
- **Observabilidad y defensa.** El [receptor](../../integraciones/laboratorio/recibir.py) corre como `socl-export` por entrada estándar de la distribución explícita. El sobre y el acuse tienen HMAC-SHA256 con separadores de dirección, número creciente y ventana de 60 s. Se rechazan repeticiones y cambios de origen. Se conservan cursores y se cuentan huecos. La entrega local no requiere abrir 8765 al huésped ni ampliar el destino del emisor de Zabbix. Los productos reciben copias sin sesiones, claves de misión ni nombres de cuenta.
- **Disponibilidad.** Las señales de pérdida inesperada y de proceso caído exigen tres muestras consecutivas. El fallo conocido de integridad se informa en el primer corte. La pausa y el fin de pase previsto no son incidentes. Si el productor desaparece, el vencimiento y la regla de ausencia de Zabbix aportan la señal. El servicio de diagnóstico Linux publica sólo datos de estado. La [vista de Meridiano](../../socl/integraciones.py) filtra campos y exige una sesión de SOCL. No recibe credenciales de los productos.
- **Red e identidades.** Se comprobó la escucha local de los servicios en Windows y Linux. La [red de WSL](https://learn.microsoft.com/en-us/windows/wsl/networking) permite el acceso localhost del anfitrión. Un reenvío TCP fijo desde `127.0.0.3:18081` separa el origen de Zabbix. Yamcs usa `127.0.0.2`, SOCL `127.0.0.1` y Wazuh `localhost`. Las reservas de puerto no equivalen a autenticación. El inicio federado comparte identidad. Cada producto conserva su autorización y sus credenciales locales independientes.
- **Límites.** WSL 2 comparte núcleo y recursos con otras distribuciones que pudieran iniciarse. Desactivar los montajes reduce exposición accidental. El propietario de la distribución conserva administración local. No hay una barrera de salida de red del anfitrión ni aislamiento frente al administrador o código hostil bajo la misma identidad. La biblioteca nativa de Yamcs queda fuera de las garantías de la política de Java. SOCL no controla el archivo de intercambio de WSL ni las cachés internas de Windows. No se cambiaron sus ajustes globales.

## Capacidad y retención

Se eligió una distribución WSL 2 dedicada porque el equipo ya disponía de virtualización y WSL. La gestión de VM de Hyper-V, Docker y Podman no estaban disponibles. Una VM completa permite otra frontera de núcleo y red a costa de aprovisionamiento administrativo. Un motor de contenedores añadiría otro servicio y almacenamiento. Se usaron paquetes Linux nativos y la distribución de Yamcs para Windows. El [registro de carga](pruebas.md#recursos) describe la capacidad observada y el alcance de la medición.

Zabbix conserva un día del maestro, siete días de los dependientes y 30 de tendencias. Wazuh tiene una política de siete días para los índices del ejercicio. El JSONL de entrega rota a 8 MiB con una generación anterior. Las métricas conservan el último corte. Un lector detenido puede perder cortes intermedios. Los bloques de TM y el archivo Yamcs se conservan para permitir reconstrucción y reproducción. No se purgan automáticamente. Supervisá el tamaño de G y los registros antes de extender la operación. Una interrupción en medio de la escritura de un evento y su cursor todavía puede generar repetición. No se atribuyen garantías de entrega exactamente una vez.
