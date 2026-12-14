# Respaldo y recuperación del turno avanzado

**Alcance.** Conservá el expediente de ÑANDÚ-1 y las asignaciones locales del puesto antes de cambiar la instalación o al cerrar una jornada. El responsable debe usar una terminal privada con el perfil de Windows que custodia el laboratorio en G.

## Obtener y verificar el corte

1. En **Relevo**, guardá el informe del ciclo y anotá su identificador, la revisión del pie y la última trama. Para obtener una referencia estable, pausá el reloj y coordiná que durante el corte se eviten cambios de permisos e ingresos o salidas de sesión. El servidor puede permanecer abierto.
2. Elegí un nombre nuevo de 1 a 34 caracteres. Empezá con una letra o dígito ASCII y usá sólo letras o dígitos ASCII, guiones y guiones bajos. El lanzador agrega `turno-` automáticamente. El mismo espacio de nombres se comparte con las copias integrales de etapa 5. Ningún destino existente se reemplaza.
3. Desde la raíz del proyecto en G, ejecutá las siguientes órdenes. Sustituí `clase01` por tu identificador en ambas líneas.

```powershell
.\scripts\Turno.cmd respaldar clase01
.\scripts\Continuidad.cmd verificar turno-clase01
```

4. Verificá que el resumen indique `kind=turno` y el ciclo esperado. Registrá `cut_utc`, `run`, `revision`, `total`, `files` y `bytes`. El campo `total` cuenta las tramas recibidas del ciclo, mientras que la secuencia puede incluir huecos. Compará la hora civil del corte y la cantidad de archivos con el resultado de la segunda orden. Conservá esta constancia separada del conjunto para detectar el uso de una copia anterior.
5. Si se detectó un cambio en los archivos auxiliares, repetí la operación en una ventana estable. Si se informa pérdida de clave, inconsistencia del registro o alteración de una copia, preservá el original, suspendé la promoción y escalá a quien custodia el laboratorio.

El [módulo de respaldo](../../socl/avanzado/respaldo.py) usa una transacción de lectura de SQLite y su API de copia. Sobre el destino privado comprueba la revisión, abre el registro autenticado con `Ledger`, coteja el estado con la última decisión y verifica la integridad de SQLite. Comprueba que el inventario de archivos auxiliares permanezca estable durante la lectura. La coordinación con quienes administran accesos sigue siendo importante porque estos archivos se actualizan fuera de la transacción de SQLite.

| Ruta incluida bajo `etapa6`                      | Contenido                                                                                                |
| ------------------------------------------------ | -------------------------------------------------------------------------------------------------------- |
| `operacion\turno.sqlite` y `operacion\turno.key` | Historial, punto de control del último ciclo y clave para verificar su cadena. Son indispensables.       |
| `cliente.dpapi` y `u-*.dpapi`                    | Credencial de cliente y asignaciones locales protegidas con DPAPI, cuando existen.                       |
| `accesos.jsonl`                                  | Registro de acceso, cuando existe. Se comprueba que las líneas estén completas y contengan objetos JSON. |

El [empaquetador de continuidad](../../integraciones/continuidad/paquete.py) cifra el conjunto con AES-GCM, verifica el manifiesto con tamaños y huellas SHA-256 y publica `centro.aes` y `clave.dpapi` en `.local\etapa5\copias\turno-clase01`. Los directorios de ensayo, la salida de Tierra, las instalaciones y las bases de los proveedores de identidad y supervisión quedan fuera del paquete. Para preservarlos, coordiná el [corte integral del laboratorio](../etapa5/continuidad.md) con un nombre diferente.

## Ensayar la recuperación sin conservar datos abiertos

La acción `ensayar` de etapa 5 requiere una copia fría del centro completo. Para un conjunto de tipo `turno`, el siguiente bloque de PowerShell comprueba una recuperación temporal desde la raíz del proyecto. Reemplazá `turno-clase01` por la copia seleccionada. La extracción usa una carpeta privada de G que se retira al terminar. El código abre sólo el registro recuperado y muestra el ciclo y dos contadores de referencia sin imprimir claves ni expedientes.

```powershell
@'
from contextlib import closing
from integraciones.continuidad import paquete
from socl.avanzado.archivo import Ledger

with paquete.temp() as private:
    out = private / "ensayo"
    result = paquete.open_backup(paquete.named("copias", "turno-clase01"), out)
    meta = result["metadata"]
    source = out / "etapa6" / "operacion"
    if meta["kind"] != "turno" or not all((source / f).is_file() for f in ("turno.key", "turno.sqlite")):
        raise ValueError("El conjunto no corresponde a un turno avanzado.")
    with closing(Ledger(source)) as db:
        actual = dict(run=db.run, revision=db.revision, total=db.total)
        if any(meta[k] != v for k, v in actual.items()):
            raise ValueError("El registro recuperado difiere del inventario.")
        print(actual)
'@ | cmd.exe /d /c "call scripts\entorno.cmd local && .venv\Scripts\python.exe -B -"
```

Contrastá el identificador de ciclo, la revisión y el total de tramas con la constancia del corte. Si el turno siguió operando, identificá qué decisiones y recepciones posteriores quedarían fuera de esa recuperación. El procedimiento valida el archivo. Todavía hace falta comprobar el acceso de las personas y la operación del puesto antes de habilitarlo para un relevo.

## Recuperación en una carpeta nueva

Si hace falta una extracción duradera, elegí un destino sin uso.

```powershell
.\scripts\Continuidad.cmd restaurar turno-clase01 revision-clase01
```

El árbol resultante está en `.local\etapa5\restauraciones\revision-clase01\etapa6`. **La extracción contiene la base y su clave en claro.** Protegé esa carpeta como al original. La operación respeta la instalación en servicio. Mantené la extracción fuera de entregas, control de versiones y capturas. Retirala bajo el procedimiento de custodia cuando deje de ser necesaria.

Antes de cualquier sustitución autorizada, preservá una copia del estado actual. Reconciliá las altas, bajas y funciones posteriores al corte con Keycloak. Verificá que el cliente y las asignaciones sigan siendo utilizables por el perfil correcto. En un destino aislado, contrastá el ciclo en pausa, la cola, los expedientes abiertos, el relevo y la primera recepción nueva. Si una comprobación falla, mantené la operación original y detené la promoción. La sustitución de una instalación activa es una intervención separada.

## Límites y prueba reproducible

- Una copia en G comparte el riesgo físico del disco. La envoltura portable de etapa 5 permite proteger la clave del paquete con una frase adicional. Los archivos DPAPI internos siguen ligados a su perfil. Recuperar el paquete en otro equipo requiere resolver las identidades y permisos antes de abrir sesiones.
- El registro y la clave se recuperan juntos. La verificación local comprueba consistencia con esa clave. Para identificar un retroceso a una copia auténtica más antigua hace falta la constancia independiente del corte.
- Las [pruebas del turno](../../tests/test_respaldo6.py) se ejecutan con material sintético en `.local\tmp`, sin arrancar servidores. Se verificó la recuperación de la última revisión confirmada con otra escritura pendiente, la apertura con la CLI estándar y la lectura de cliente y permisos DPAPI. También se comprobó el rechazo de copia repetida, origen ausente, cadena alterada, enlace, acceso incompleto y cambio concurrente de asignaciones.

```powershell
cmd.exe /d /c "call scripts\entorno.cmd local && .venv\Scripts\python.exe -B -m unittest discover -s tests -p test_respaldo6.py -v"
```
