# Tierra profesional · pruebas de los componentes

## Preparación y alcance

El 14 de diciembre de 2026 UTC se abrieron copias descartables a partir de `cierre-01`. La aceptación utiliza cuentas de ensayo originadas en un proveedor de aula nuevo. No se reutilizaron las pruebas ni las identidades de la etapa anterior. La operación de laboratorio preexistente conservó sus aplicaciones y puertos.

### Cómo repetir las pruebas

Usá Símbolo del sistema en la raíz del proyecto de G. La primera prueba sólo ejecuta las comprobaciones unitarias de Tierra. La última abre una copia adicional, usa los navegadores de Playwright ya instalados en G y requiere SOCL-Lab, una copia autenticada y los puertos de los dos puentes disponibles. Reservá esa ejecución para cuando no haya otro Campus con Tierra en esas direcciones.

```bat
call scripts\entorno.cmd local
.venv\Scripts\python.exe -B -m unittest discover -s tests -p "test_tierra*.py"
.venv\Scripts\python.exe -B -m integraciones.tierra.visor --validar-copia cierre-01
```

El [ensayo visual](../../integraciones/tierra/visor.py) entrega tres tramas sintéticas, espera el conteo de Zabbix y abre las herramientas en [Chromium](../../integraciones/tierra/visor.cjs) con otros orígenes bloqueados. Para cada producto revisa contenido renderizado, rechazo de una API fuera de alcance y denegación posterior al retiro del permiso. El permiso de este ensayo es un callback revocable local. La autenticación de Campus y las decisiones de instructor se verifican por separado. Con `--solo-zabbix` se omiten el Indexer, Dashboard, gestor, agente y cambios de texto de la estación. Las capturas de navegador y `visor.json` permanecen en `.local/etapa8/tierra/<identificador>`. El informe distingue el resultado de cada interfaz, sus denegaciones, los errores de JavaScript y la huella de la captura. El campo `ok` requiere el contenido previsto y los controles negativos. No acredita la totalidad de los complementos.

### Aceptación de los componentes de operación

La prueba de componente usó `estacion(copia="cierre-01", validacion=True, profesional=True, cyber=True)` y un navegador Chromium sin interfaz gráfica. Se verificó la primera carga del tablero de Zabbix con un permiso transitorio. En `aceptar(paso)` se entregaron bloques térmicos sintéticos mediante el códec de 138 parámetros y el transporte real. El resultado restringido `.local/etapa8/tierra/9db1931a49d5e4f641216e3f0a024a43/resultado.json` conserva los casos C, D y FIM. El esquema `socl.ground.v7` se mantiene por compatibilidad. La lectura de pantalla y el ensayo del visor opcional se registraron por separado.

| Comprobación               | Observación                                                                                                                                                                                                                     | Alcance                                                                                                                                                                                       |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Zabbix 7.0.32 en Chromium  | `SOCL · Infraestructura: Tablero` y `Ground Segment Operations · SOCL`. Diecinueve widgets, disponibilidad 1 y tiempo TCP 0,19 ms en la consulta inicial.                                                                       | Menú limitado a tableros, problemas, equipos y datos más recientes. La API pública y el intento posterior a revocar el acceso al puente recibieron HTTP 403.                                  |
| Recepción sana             | Tres cargas de 954 bytes recibidas antes de intervenir.                                                                                                                                                                         | Paso por el servidor de la estación y comparación de los bytes.                                                                                                                               |
| Indisponibilidad           | Tres intentos fallidos y cero entregas mientras faltaba el proceso. La red seguía activa. Zabbix midió cero a las 02:11:16 UTC.                                                                                                 | Lectura del servidor de Zabbix, considerada vigente sólo con antigüedad de hasta 10 s. Wazuh registró 110741.                                                                                 |
| Ingeniería                 | UID 65532, capacidades efectivas y permitidas vacías, `NoNewPrivs=1`, seis solicitudes de rutas ajenas denegadas. Diagnóstico con utilidades de procesos, red, registros y comparación.                                         | Las seis denegaciones fueron del despacho de comandos. La inspección de límites se efectuó desde un proceso de la raíz de ingeniería.                                                         |
| Recuperación               | Tras restablecer la configuración, validarla e iniciar el servicio por separado, regresó HTTP y la escucha. Zabbix midió uno a las 02:11:20. Wazuh registró 110742. Tres entregas posteriores íntegras.                         | Decisiones de la prueba automatizadas. La práctica atendida exige decisiones humanas. La prueba de este componente termina en el retorno al control y no acredita sola la recepción en Yamcs. |
| Investigación de identidad | Alerta 110725 de alta de segundo factor a las 02:11:26,756. La consola rechazó al operador. El administrador recibió dos respuestas 204. Sesiones de 1 a 0, usuario deshabilitado, auditoría de ambas acciones y alerta 110747. | Sesión de una identidad ficticia de Keycloak en el reino del ejercicio. La prueba no afirma la invalidación universal de sesiones externas.                                                   |
| Integridad y contención    | El alta de un archivo inocuo produjo 554 a las 02:11:34,860. El aislamiento interrumpió HTTP y mantuvo el proceso. La cuarentena preservó la huella y produjo 553 a las 02:11:38,523.                                           | Se recuperaron HTTP y Zabbix. Al cerrar, la muestra más reciente tenía un segundo de antigüedad y el aula Linux medía 457 642 KiB de PSS.                                                     |

### Discrepancia de presentación

Se comprobó el cambio y la recuperación de `/srv/estacion/presentacion.txt` en `terminal-aula`. El agente y el gestor produjeron alertas 550 diferentes. La comparación del digest posterior evita acreditar una recuperación a partir de la alerta de modificación anterior.

| UTC          | Identificador del gestor | SHA-256 posterior                                                  |
| ------------ | ------------------------ | ------------------------------------------------------------------ |
| 02:11:01,068 | `1797214261.1241`        | `36b30a7fbac37ac4ce16fac7d52c92e7fcbcc76d658312daf129a9d704702d7b` |
| 02:11:01,260 | `1797214261.2495`        | `bd16ddbc19cef398658ad94f28ee42a9575b0ed9e369c66cd9ef7d905ab15778` |

La segunda huella corresponde a la referencia inicial. El artefacto no contiene órdenes, código ni información de usuarios. El efecto sobre la interpretación de las vistas y la protección de la misión debe comprobarse en la aceptación del escenario completo.

### Estado del acceso visual de seguridad

En el primer diseño, la prueba obtuvo un documento FIM y abrió una sesión restringida de Dashboard a los 79 s. La carga de JavaScript de la interfaz en Chromium falló por un prefijo de compilación que el puente rechazaba. Dos intentos posteriores terminaron antes de validar la vista, durante el alta de roles por la API del índice restaurado. Uno registró HTTP 500 tras reintentos. No se determinó una causa interna de ese código.

Se incorporaron las rutas de lectura de recursos versionados, un directorio de datos vacío por copia y la inicialización oficial de roles en ese nodo separado. La siguiente ejecución encontró una restricción indebida de las consultas de cuenta del propio lector. Se limitaron las excepciones a dos GET de consulta y la operación de inicio de ISM que lee la cuenta propia. El puente comprueba la operación y reconstruye el cuerpo. Rechaza métodos de cambio, destinos distintos y datos adicionales. Se mantuvieron los permisos del rol.

La captura de la ejecución `5e4c73952d4ad549972b5c2a3f393388` mostró los eventos 554 y 550 en Discover. El verificador informó un fallo por exigir que la dirección posterior a la carga coincidiera literalmente con la inicial. Se conservó ese resultado negativo y se cambió la comprobación para validar el origen, la vista renderizada, el nombre del agente, la descripción, la ruta de presentación y el identificador de la regla.

Pasaron 34 pruebas unitarias del segmento, con las generaciones anteriores incluidas. Las comprobaciones de política con dobles en [test_tierra8_acceso.py](../../tests/test_tierra8_acceso.py) quedan separadas del ensayo real de navegador. La validación de ingeniería usó la restauración mediante `cp`. La edición alternativa con `ed` no se verificó en vivo en este corte. El gestor tiene reglas de vigilancia de configuración e integridad. No se ensayó una evaluación completa de políticas SCA del sistema.

### Resultado visual confirmado

La ejecución `5de2b29f453e003c08b0ed3568915f02` completó el ensayo con código de salida cero. El informe y las dos capturas de 1860 × 1200 se guardaron en el directorio privado de esa ejecución. Se verificó también el contenido de ambas imágenes.

| Instante UTC  | Evidencia                                                                                                                                                                                                                                                                   |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 02:42:32,244  | Inicio de la copia separada.                                                                                                                                                                                                                                                |
| 02:43:24      | El tablero de Zabbix mostraba 19 widgets, tres paquetes transportados, cero entregas fallidas, disponibilidad 1 y tiempo TCP 0,15 ms. La captura se completó a los 53,7 s.                                                                                                  |
| 02:43:25,973  | Wazuh Manager detectó la modificación de la referencia por 550, evento `1797216205.1241`.                                                                                                                                                                                   |
| A los 95,8 s  | Dashboard y nodo de datos nuevo listos, usuario de prueba con acceso al índice de la estación y denegado en el índice de contraste.                                                                                                                                         |
| A los 102,0 s | Discover mostró el alta de la referencia 554 y el cambio 550 en el mismo agente y archivo. El visor de OpenSearch 2.19.7 terminó en `/app/data-explorer/discover/`. El horario del cambio mostrado en el navegador era 23:43:25,973 del día anterior, hora de Buenos Aires. |
| 02:44:14,185  | El gestor registró 550 por retorno a la huella original, evento `1797216254.2495`. La captura se tomó antes de esta restitución.                                                                                                                                            |
| 02:44:14,619  | Fin de medición. El espacio de procesos de la copia registró 1 770 142 KiB de PSS. Este valor excluye los navegadores y procesos de Windows.                                                                                                                                |

En ambas aplicaciones se confirmaron cero solicitudes externas, cero errores JavaScript, HTTP 403 al intentar la API fuera del permiso y HTTP 403 al solicitar otra página tras el retiro del permiso. Los complementos de seguridad y preparación general de Dashboard recibieron además dos respuestas 403 durante la carga. El alcance visual confirmado es Discover y los datos del escenario. El acceso general al gestor continúa bloqueado. La política permite recargar la dirección final de Discover sólo por GET, con control unitario de esa excepción.

| Archivo privado | SHA-256                                                            |
| --------------- | ------------------------------------------------------------------ |
| `zabbix.png`    | `49965fa190d73a87f10c2c632e6e1cbb76398ce06ca370add06bbe090ff29dda` |
| `wazuh.png`     | `3fc8c1f87568b3a6e3d360ea2b5c2d73acb132bd14a63cf2f38e7dbb54e705cd` |
