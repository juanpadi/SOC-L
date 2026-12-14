# Auditoría de partida · Austral–Meridiano

Se tomó `design/meridiano` en `47eb61c63d8fa0c490f28ba0597b580fe2285463` con el árbol limpio. Se creó `etapa2/segmento-terrestre` en ese punto. Las pruebas corrieron **antes** de editar el motor, en misiones descartables de G. No requieren credenciales preexistentes ni una copia de la misión principal.

## Hallazgos y decisiones

| Lugar en la versión de partida | Evidencia | Decisión para la segunda etapa |
|---|---|---|
| `socl/mission.py` | La misma clase avanza el reloj, integra energía y temperatura, forma la muestra, decide alarmas y valida órdenes. | Extraer evolución y formación de TM. Mantener reloj, reglas, revisión y confirmación de órdenes en una única autoridad. |
| `socl/flight.py` | SGP4 y DE421 locales, tres estaciones sintéticas, máscara de 10°, máximo de elevación, intervalos semiabiertos. | Reusar la geometría y comprobar cada adquisición contra la selección de estación. Conservar el muestreo original en los bordes. |
| `socl/archive.py` | Un escritor SQLite con bloqueo reentrante, transacción y cadenas HMAC de eventos y TM. La clave reside junto a la base. | Mantener formato, verificación y recuperación. Autenticar también los mensajes transitorios y conservar su correlación. |
| `socl/web.py` y `socl/static/mct.js` | Waitress en loopback, sesiones compartidas, dos roles, Open MCT consume lecturas. La ruta de ingeniería comparte origen con la consola. | Mantener el cliente de ingeniería y el único punto de escritura. Revisar los privilegios efectivos del navegador. |
| `scripts/entorno.cmd`, `Probar.cmd` | Si faltan recursos, el arranque puede instalar. La aceptación habitual solicita a Playwright preparar Chromium. | Dar a la etapa modular una ruta estrictamente local que falle ante faltantes. |
| `docs/seguridad-futura.md` | Monitoreo externo sólo propuesto. Eventos con texto libre y dos escalas de tiempo. | Publicar lotes locales con campos permitidos y relojes distintos. Evitar transferir archivos de misión a los consumidores. |

## Repetición en el punto de partida

En una copia ya preparada de ese commit, desde la raíz del proyecto en G, con CPython 3.12.10 x64, Node 26.13.1, Open MCT 4.3.1, Playwright 1.66.0 y Chromium headless shell revisión 1259 en `.local\browsers`, se ejecutó la suite y directamente el ensayo de navegador. Para repetir en una terminal **cmd.exe** descartable con las dependencias presentes, usá los comandos siguientes. Si faltan dependencias, detené la prueba antes de llamar al lanzador histórico, que admite instalación automática.

```bat
call scripts\entorno.cmd usar
call Probar.cmd
.venv\Scripts\python.exe -B scripts\browser_test.py
```

| Insumo | SHA-256 |
|---|---|
| `requirements.txt` | `6c716d56f4cee4b342a4aee6bcfb122b6756f486bc894be14c7291e529cf6c3e` |
| `package-lock.json` | `c7ff51426f2abd4c017338f5ee68e3f19f25556755edb7cb6ff8debf3d6e80f7` |

**Resultado observado** · 31 de 31 en 4,954 s en una ejecución. Incluye 6 pruebas de CLI, 19 de misión, archivo y HTTP, y 6 de geometría. Chromium completó las ocho vistas en escritorio y móvil, ambos roles, THM-01, ACK, aislamiento, enfriamiento, vuelta a nominal, histórico, 30 muestras adicionales en Open MCT, pérdida de señal y adquisición en USH. Hubo avisos de rendimiento de lectura del lienzo. El archivo descartable superó la verificación al cierre. La duración es una observación local, sin objetivo garantizado.

## Patrón independiente de regresión

Antes de extraer código se fijaron cuatro huellas en [test_referencia.py](../../tests/test_referencia.py). Cada SHA-256 cubre **todas** las muestras en orden ascendente hasta el paso indicado, serializadas con `archive.encode`. Se excluye únicamente la extensión `trace`, variable por ejecución. Los eventos con hora real, las claves y las cuentas quedan fuera del patrón. El propio patrón se verificó primero contra el motor de partida.

| Acción desde una misión nueva y pausada | T+ (s) | Última TM | Enlace | Inicio de SHA-256 |
|---|---:|---:|---|---|
| Inicialización | 60 | 31 | COR | `9a1a24cf` |
| HEATER_FAULT, STEP60, ACK, ISOLATE, STEP60, NOMINAL | 180 | 94 | COR | `edeac5b0` |
| Tres STEP60 | 360 | 179 | Sin contacto | `51e11180` |
| NEXT_PASS | 5228 | 180 | USH | `1e30c2f3` |

El hueco conserva la última muestra, aunque la temperatura y carga internas sigan evolucionando. Esta prueba detecta cambios de unidades, redondeo, orden, cobertura y muestreo dentro del recorrido. No acredita el modelo físico fuera del ejercicio.
