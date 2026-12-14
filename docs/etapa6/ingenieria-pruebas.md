# Comprobación de ingeniería · caso térmico B

[Manual de ingeniería](ingenieria.md) · [Ensayo reproducible](../../integraciones/ingenieria/ensayo.py) · [Navegador](../../integraciones/ingenieria/ensayo.cjs) · [Regresión](../../tests/test_ingenieria6.py)

**Resultado.** Yamcs 5.14.2 detectó una excursión de temperatura, NASA Open MCT 4.3.1 mostró su evolución y las dos herramientas coincidieron en la secuencia de inicio y en el último valor. Este ensayo independiente abarca los lectores de ingeniería. La intervención se programó en una nave temporal en memoria. La autorización del operador y el seguimiento del procedimiento corresponden al ensayo integrado de turno.

## Repetir desde la raíz en G

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_ingenieria6 -v
.\.venv\Scripts\python.exe -B -m integraciones.ingenieria.ensayo
.\.venv\Scripts\python.exe -B -m integraciones.ingenieria.ensayo --ventana
```

Se requieren las dependencias del laboratorio, el SDK y Chromium locales, el ZIP de Yamcs 5.14.2 y ECJ de etapa 3 y el JRE privado de etapa 5. Los ensayos no instalan paquetes. El primero sólo usa datos sintéticos. El segundo crea una aplicación efímera en loopback con autorización aleatoria de prueba y abre Chromium sin perfil personal. El tercero valida el límite de ventana directamente en el lector Java. Los dos últimos emiten JSON de resultados. Los temporales se retiran al finalizar. La instancia de operación persistente no recibe datos.

## Caso térmico

Sol y contacto fijos, paso de cinco segundos. El perfil determinista comienza el 12 de diciembre de 2026 a las 15:00:00 UTC de simulación. Se inyecta `HEATER_STUCK` después de la TM 4 y se ejecuta `TCS_ISOLATE` del canal BAT tras la TM 22. Se conserva el aislamiento hasta la última entrega. La hora civil del banco se fija para repetir los octetos.

| Comprobación          | Resultado esperado                                                                                  | Observación                                                                                                                                                                                                      |
| --------------------- | --------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Carga y contraste     | El procesador de Yamcs debe extraer todas las recepciones y coincidir con SOCL.                     | Java 17.0.21.1+2. 51 paquetes de 954 octetos, 7.038 magnitudes cotejadas, más calidad, cabeceras, tiempos, unidades y límites. Cero definiciones de mando y cero enlaces.                                        |
| Detección             | Marcar la primera lectura de sonda A superior a 42 °C.                                              | TM 15, 15:01:10 UTC, 42,35416 °C, GOOD y WARNING. El proveedor de Open MCT encontró la misma primera excursión.                                                                                                  |
| Investigación         | Trabajar sobre el mismo intervalo sin buscar el día manualmente.                                    | El conductor abarcó de 14:59:50 a 15:04:15,250 UTC. Las ocho vistas compuestas y la tabla de recepciones consultaron 51 muestras por serie. Se verificó el máximo en la leyenda visible de la vista TCS.         |
| Evidencia cruzada     | Comprobar si el calentamiento sigue la solicitud de calor.                                          | La solicitud se mantuvo en 0. El calefactor estuvo activo y llegó a 38 W. El máximo de sonda A fue 51,0545 °C en la TM 22. La sonda B alcanzó 51,1745 °C en el mismo corte.                                      |
| Efecto y recuperación | Alimentación aislada, consumo nulo, enfriamiento posterior y salida de límite comprobada por Yamcs. | El aislamiento aparece en TM 23 con 0 W. La sonda A vuelve a IN_LIMITS en TM 31, a las 15:02:30 UTC, con 41,70908 °C. La TM 51 marca 30,64318 °C, protección térmica desactivada y alimentación todavía aislada. |

La consulta nativa tardó 3,636 s en una corrida. Al final del último paquete, la JVM informó 9.140.584 bytes de heap ocupado. Son lecturas puntuales en esta estación. La duración incluye preparación de la copia y compilación. La memoria indicada excluye el proceso Python, el navegador y las reservas nativas.

## Ventana máxima y orden de entrega

Se clonó una lectura nominal para variar exclusivamente el transporte. Se asignaron 2.047 secuencias consecutivas desde 16.380, pares de tiempos de generación iguales y dos entregas en orden inverso. Al final se agregó una copia tardía de la primera secuencia con nuevas marcas de recepción.

Yamcs procesó **2.048 paquetes y 282.624 valores**. El analizador contó 2.047 identidades distintas, una repetición, una entrega tardía y una fuera de orden, sin huecos ni conflictos. El contador de 14 bits pasó por cero y la secuencia completa permaneció distinguible. El segundo ensayo de referencia tardó 4,829 s, con 84.074.312 bytes de heap usado al terminar el último paquete. No se midieron picos de memoria ni rendimiento de una sesión continua.

| Objeto cotejado           | SHA-256 del ensayo                                                 |
| ------------------------- | ------------------------------------------------------------------ |
| XTCE de 138 señales       | `525dff3526c8bc1a6d4ec48e68f823738694172caca717255752b8998b1f32b9` |
| Caso térmico, 51 paquetes | `0f8ecf4383de6815863093cb9fe75b1293a2e0a08e9fd75ce8b59179019b3d83` |
| Ventana máxima            | `a60fa01bc2abb61231d5071e22e6f88dc47a9bc5b7c67f9575b93822fab330dd` |

Las ocho pruebas de regresión pasaron. Cubren codificación de frontera, lectura de desplazamientos XTCE por un camino independiente, CRC recalculada sobre cabeceras incorrectas, rechazo de entradas inválidas, vigencia, huecos, retransmisión y conflicto, cambio de corrida, ausencia de Java y las dos ubicaciones previstas de la marca de la consola. Las pruebas de interfaz del banco usan una historia ya generada. No se infiere de ellas entrega en tiempo real sin interrupciones.
