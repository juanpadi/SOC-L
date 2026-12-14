# Contribuir a SOC-L · Contributing

Bienvenidas las revisiones de estudiantes, docentes, operadores, investigadores y profesionales de la industria. Podés revisar una explicación o reproducir un resultado sin programar. Acordá el alcance antes de preparar un cambio grande. Las contribuciones de código requieren que el titular apruebe primero los términos de licencia.

## Informar un error

Usá la [plantilla de error](.github/ISSUE_TEMPLATE/error.yml) cuando el repositorio esté disponible. Antes de eso, entregá el informe al responsable del laboratorio. Incluí versión, perfil, modalidad, módulo, secuencia mínima, resultado esperado y resultado observado. Distinguí hora UTC del anfitrión, segundo simulado y secuencia de la muestra. Indicá si se repite con un libro nuevo.

Un buen informe identifica un paso concreto. Por ejemplo, al volver de Evaluación se esperaba ver la entrega registrada en el mismo libro. Indicá si el libro se cerró y si la sesión seguía activa. Usá sólo ejemplos sintéticos y omití nombres, rutas, claves, capturas de autenticación y archivos de ejecución. Para un posible fallo de seguridad seguí [SECURITY.md](SECURITY.md).

## Proponer una mejora o un modelo

Usá la [plantilla de mejora](.github/ISSUE_TEMPLATE/mejora.yml). Explicá qué decisión mejora, para qué estudiante y cómo se comprobaría. Para un modelo incluí referencia pública y licencia, magnitudes y unidades, marco de referencia, rango de validez, hipótesis, incertidumbre y ejemplo numérico comprobable. Indicá qué pasaría en el límite, qué telemetría cambiaría y cómo conservar comparaciones con ejercicios anteriores.

## Revisar un cambio

1. Trabajá en una rama corta sobre una copia aislada. Mantené un objetivo por cambio. Para preparar las pruebas en Windows, elegí **2** en **Preparar.cmd**, abrí **Comprobar.cmd**, ejecutá **Instalar.cmd** y comprobá Essential antes de abrir **SOC-L.cmd**. La [guía de desarrollo](docs/publicacion/desarrollo.md) incluye los comandos para PowerShell.
2. Reproducí el problema con datos inventados, protegé el caso con una prueba y aplicá el cambio mínimo.
3. Seguí la [guía de desarrollo](docs/publicacion/desarrollo.md). Para una vista incluí una captura sanitizada, prueba de teclado y zoom. Para datos registrá unidades y referencia temporal.
4. Completá la [plantilla de revisión](.github/PULL_REQUEST_TEMPLATE.md). Separá resultados observados de pruebas pendientes. Identificá procedencia y permisos de todo material agregado.

**English.** We welcome corrections, teaching feedback and reproducible model comparisons. Use the bug or idea form for ordinary issues once the repository is available. Include version, scenario, synthetic inputs, units, time basis and expected versus observed behavior. Keep private reports out of public issues. For code, wait for approved contribution terms, change one thing per branch, add a regression test and disclose untested environments. Use **Preparar.cmd** option **2** for local Python and Node.js, then follow the [development guide](docs/publicacion/desarrollo.md). Follow the [code of conduct](CODE_OF_CONDUCT.md).
