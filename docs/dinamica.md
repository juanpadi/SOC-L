# Dinámica de vuelo de ÑANDÚ-1

El escenario arranca el **12 de diciembre de 2026 a las 15:00:00 UTC**. El satélite, los puntos de observación y el plan de pases son sintéticos. El instante inicial coincide con un pase diurno de Córdoba para que se pueda practicar de inmediato. El origen de tiempo queda fijo entre ejecuciones.

## Modelo y convenciones

[Flight](../socl/flight.py) inicializa el propagador [SGP4](https://pypi.org/project/sgp4/) en modo mejorado con constantes WGS‑72. Usa elementos medios introducidos por código mediante `sgp4init`. El identificador 0 es interno. La propagación prescinde de catálogos, antenas y servicios externos.

| Parámetro | Valor |
|---|---:|
| Movimiento medio | 15,05 rev/día |
| Período nominal calculado como 86 400 / 15,05 | 5 740,86 s |
| Inclinación | 97,6° |
| Ascensión recta del nodo ascendente | 236° |
| Excentricidad | 0,0005 |
| Argumento del perigeo | 0° |
| Anomalía media a la época | 321° |
| B*, primera y segunda derivadas del movimiento medio | 0 |

[Skyfield](https://rhodesmill.org/skyfield/api-satellites) transforma la solución TEME de SGP4 a coordenadas geocéntricas GCRS. La rapidez en km/s es el módulo de la velocidad en ese marco. La traza geográfica usa [latitud geodésica y altura sobre el elipsoide WGS‑84](https://rhodesmill.org/skyfield/api-topos.html), con longitudes positivas hacia el este. `track(t)` entrega pares longitud–latitud desde 50 minutos antes hasta 50 minutos después del instante consultado, a intervalos de 30 segundos. El antimeridiano introduce un salto de longitud que debe cortarse al dibujar en el mapa.

La [iluminación solar](https://rhodesmill.org/skyfield/earth-satellites.html#find-whether-a-satellite-is-in-sunlight) proviene de `is_sunlit` con el núcleo JPL DE421 incluido en [skyfield-data](https://pypi.org/project/skyfield-data/). La geometría modela la ocultación del centro del Sol por una Tierra esférica. La salida binaria omite la penumbra y la actitud de los paneles. El núcleo se abre mediante `load_file` y Skyfield usa su escala de tiempo interna con `builtin=True`. El laboratorio prescinde del archivo IERS opcional del paquete. La ausencia del núcleo local impide iniciar el modelo, sin descargas automáticas.

## Contacto geométrico

| Código | Punto simulado | Latitud | Longitud | Altura elipsoidal |
|---|---|---:|---:|---:|
| COR | Córdoba | −31,4° | −64,2° | 400 m |
| USH | Ushuaia | −54,8° | −68,3° | 30 m |
| CAN | Canarias | 28,3° | −16,5° | 600 m |

Cada estación obtiene elevación, azimut y distancia oblicua a partir del vector topocéntrico satélite menos estación. La elevación debe alcanzar **10°**. Si dos puntos cumplen la máscara, se elige el de mayor elevación. El cálculo omite relieve, refracción, obstáculos, presupuesto de enlace y demoras de conmutación.

`find_events` estima los cruces y las culminaciones. El planificador vuelve a evaluar los segundos enteros vecinos para usar la misma condición de contacto que la simulación. AOS es el primer segundo visible y LOS el primero fuera de máscara. Los intervalos son semiabiertos y el pico se expresa sobre esa misma grilla. El calendario se recalcula por día de misión, con margen para pases ya iniciados, y ofrece hasta ocho ventanas. La geometría se puede predecir aunque no se reciba telemetría.

## Reproducción y límites

A los 0 s la posición es aproximadamente −38,9013°, −64,1786°, a 563,711 km y 7,579 km/s. La elevación en Córdoba es 29,16°. El pase comenzó a los −124 s, alcanza 70,23° a los 115 s y termina a los 351 s. En la primera órbita, el intervalo de sombra va de 2 005 a 4 100 s y la siguiente adquisición ocurre en Ushuaia a los 5 228 s.

Desde la raíz del repositorio, con el entorno instalado, se pueden reproducir los controles.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_flight.py -v
```

Los [ensayos](../tests/test_flight.py) cubren los límites de cada pase, su máximo, el cambio de día, la selección entre estaciones simultáneas, la traza terrestre y la iluminación escalar y por lotes. Verifican coherencia interna del escenario. El modelo carece de determinación orbital a partir de observaciones, perturbaciones de maniobras y actualización de parámetros de orientación terrestre en línea. La resolución de un segundo pertenece al reloj de entrenamiento y no implica precisión operacional de vuelo.
