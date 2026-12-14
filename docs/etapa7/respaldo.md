# Respaldo frío del centro integrado

Este procedimiento conserva el registro de ÑANDÚ-1 y los datos de su instancia de Yamcs en un mismo corte. Hacelo desde el perfil de Windows que custodia el laboratorio en G. La copia usa DPAPI de ese perfil tanto para la clave del paquete como para las credenciales internas.

## Capturar una revisión estable

1. Pausá el reloj. En **TM / TC** anotá ciclo, revisión, total de entregas, paquetes en Yamcs y pendientes. Si es posible, esperá a que la cola se vacíe y resolvé solicitudes en trámite. Guardá el relevo. Coordiná una ventana sin cambios de permisos ni configuración.
2. Desde la raíz del proyecto en G, consultá `.\scripts\Centro7.cmd estado`. Para el centro normal, solicitá `.\scripts\Centro7.cmd detener`. En el aula interactiva, cerrá con `salir` desde su terminal. Esperá la finalización de los procesos. Mantené también cerrado cualquier turno anterior sobre el mismo libro.
3. Elegí un identificador nuevo de hasta 32 caracteres. Empezá por un dígito o una letra ASCII y continuá con letras, dígitos, guiones o guiones bajos. El lanzador antepone `centro7-`. Ninguna copia existente se reemplaza.

```powershell
# Abrí PowerShell en la raíz del proyecto.
.\scripts\Centro7.cmd respaldar relevo01
.\scripts\Centro7.cmd ensayar relevo01
```

4. Compará los dos resúmenes con la revisión registrada. Guardá la constancia del corte por separado. El primer comando también informa el tamaño del archivo cifrado en `bytes`.
5. Cuando termine la captura podés volver a abrir el centro por el [procedimiento habitual](operador.md#preparar-el-puesto). El ensayo trabaja sobre una extracción privada y puede repetirse en otro momento. Verificá al reanudar que el archivo esperado corresponda al ciclo, que los pendientes converjan y, en contacto, que una TM nueva llegue a los consumidores.

| Campo                      | Cómo interpretarlo                                                                                                                                                                                             |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `copia`, `kind`, `cut_utc` | Nombre completo, tipo `centro7` y hora civil UTC del corte SQLite.                                                                                                                                             |
| `run`, `revision`, `total` | Ciclo del punto de control, revisión global y cantidad de entregas del ciclo.                                                                                                                                  |
| `packets`, `backlog`       | Ordinal del último acuse de Yamcs y entregas que faltan distribuir. Si quedaron pendientes, la copia conserva las recepciones originales. Reclamá la conciliación tras reanudar.                               |
| `ciclos`, `files`          | Directorios de ciclo de Yamcs con archivos y cantidad total de ficheros del paquete.                                                                                                                           |
| `ledger`, `cursor_hmac`    | Ambas marcas deben ser verdaderas. La primera requiere confirmar la cadena y el punto de control del libro. La segunda comprueba la autenticidad y la correspondencia del último acuse de la instancia actual. |

Si hay un proceso activo o el puerto sigue ocupado, esperá el cierre normal y reintentá. Si falla la integridad, preservá las fuentes y la última copia válida. Escalá a custodia. No borres el cursor ni regeneres claves para superar la comprobación.

## Qué se guarda y qué se verifica

El [módulo de respaldo](../../socl/centro/respaldo.py) toma el mismo bloqueo exclusivo de `etapa6\operacion` que el centro. Mientras lee el origen, reserva `127.0.0.8:18090` en modo exclusivo, sin escuchar ni abrir una sesión. Si el puerto está ocupado, rechaza el corte. Comprueba que los inventarios de Yamcs y de los auxiliares del turno sigan estables al terminar la lectura.

- En `etapa6` reutiliza el [corte de turno](../etapa6/respaldo.md). Incluye `operacion\turno.sqlite`, `operacion\turno.key` y, cuando existen, `cliente.dpapi`, `u-*.dpapi` y `accesos.jsonl`.
- En `etapa7\yamcs` incluye `cliente.dpapi`, las claves `secreto-<ciclo>.dpapi` y los archivos de `data` de la instancia operativa, incluidos los ciclos históricos. Descarta la instalación Java, la configuración generada, cachés, temporales y la instancia de ensayo.
- El [empaquetador de continuidad](../../integraciones/continuidad/paquete.py) cifra con AES-GCM, verifica el inventario con tamaños y SHA-256 y publica `centro.aes` y `clave.dpapi` en `.local\etapa5\copias\centro7-relevo01`. Tanto la preparación como la extracción usan carpetas privadas temporales en G. Prevé espacio para el corte, la copia intermedia y el archivo cifrado.
- `Centro7.cmd ensayar` autentica el paquete y extrae sus archivos en un directorio nuevo. Comprueba la integridad SQLite y la cadena de decisiones, abre las credenciales locales de Yamcs con DPAPI y verifica el HMAC-SHA256 de `canal\avance.json` vinculado al ciclo actual. Contrasta secuencia, generación, recepción y registro civil con la entrega indicada por `packets`. Usa el orden de llegada, ya que una reentrega repite secuencia y una muestra demorada puede llegar detrás de otra posterior. Al salir retira la extracción.

### Límites del ensayo

El ensayo hace comprobaciones de archivo sin ejecutar Java ni el servicio de vuelo. No abre Yarch, consulta Keycloak ni emite telecomandos. Los ciclos históricos quedan protegidos por el inventario y el cifrado. La conciliación con el libro se realiza únicamente para el ciclo del último punto de control. Una comprobación positiva tampoco prueba que otro perfil de Windows pueda descifrar las credenciales.

Para una recuperación asistida, `.\scripts\Continuidad.cmd verificar centro7-relevo01` valida el paquete y `.\scripts\Continuidad.cmd restaurar centro7-relevo01 estudio01` conserva una extracción privada en un destino nuevo bajo `.local\etapa5\restauraciones`. Esa extracción contiene material confidencial. Mantené restringido el acceso y coordiná con custodia su retiro. No hay promoción automática sobre los archivos operativos. La reinstalación de dependencias y la recuperación de Keycloak, Zabbix, Wazuh o la misión clásica requieren sus [procedimientos de continuidad](../etapa5/continuidad.md). La sesión Linux efímera se recrea al abrir el puesto.

## Reproducir las comprobaciones de desarrollo

```powershell
$env:TEMP = $env:TMP = "$PWD\.local\tmp"
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_respaldo7.py -v
```

Las [pruebas sintéticas](../../tests/test_respaldo7.py) generan un libro, credenciales y acuses temporales en G, usan DPAPI y cifrado reales y simulan la disponibilidad del puerto. Cubren el bloqueo del escritor, rutas enlazadas, cambios durante la copia, historial, demoras, duplicados, cola pendiente y alteraciones del índice, del HMAC o de la cadena. No arrancan servicios ni consultan una misión en curso.
