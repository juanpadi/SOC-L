# SOCL Austral · Turno avanzado de ÑANDÚ-1

[Entrar a Meridiano](http://127.0.0.7:8766/) · [Primera escena sobre Córdoba](operador.md#primera-escena-en-el-pase-de-córdoba) · [Comprobaciones A–I](pruebas.md)

**Objetivo de la primera guardia**. Programá una escena en una ventana iluminada, verificá su almacenamiento a bordo, obtené el producto durante un contacto y entregá el relevo con evidencia. La persona de Control decide cuándo liberar. El turno conserva la distinción entre una orden ejecutada y un efecto comprobado.

## Abrir y entregar el puesto

Desde PowerShell, en la raíz de la instalación completa en G y con la cuenta de Windows que custodia el laboratorio, comprobá primero el proveedor. Con Keycloak disponible, ejecutá `configurar` una vez por instalación si todavía falta el cliente y luego `iniciar` si el puesto está cerrado.

```powershell
.\Centro.cmd estado identidad
.\scripts\Turno.cmd configurar
.\scripts\Turno.cmd iniciar
```

Entrá con tu identidad individual. La primera apertura empieza en pausa a T+0 y la siguiente continúa el último estado en pausa. En el primer pase usá `AUSTRAL` como nombre de escena, toma a T+5 y descarga por COR a T+45. Reservá el par, liberá ambas órdenes y avanzá primero hasta T+40 y luego hasta T+80. Antes de pasar a contingencias, contrastá las dos trazas y el producto con el [manual del operador](operador.md).

Para una orden crítica necesitás una segunda identidad habilitada exclusivamente para Dirección. Para preparar una práctica nueva necesitás Instructor. La [guía de seguridad](seguridad.md) describe el alta, los perfiles y la custodia. Usá perfiles de navegador independientes. La consola de la misión anterior permanece en [127.0.0.1:8765](http://127.0.0.1:8765/). Cada centro tiene un reloj, un escenario, un archivo y una cola distintos. Elegí uno para toda la práctica.

Al entregar la guardia, anotá los pendientes y generá el informe. Para cerrar el servicio, pausá, verificá la revisión y ejecutá las órdenes desde otra terminal. El respaldo requiere un nombre nuevo en cada ocasión.

```powershell
.\scripts\Turno.cmd verificar
.\scripts\Turno.cmd respaldar clase01
.\scripts\Continuidad.cmd verificar turno-clase01
.\scripts\Turno.cmd detener
```

## Manuales y decisiones

| Necesito                                                               | Documentación                                                                                                                                    |
| ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| Tomar una guardia, planificar, investigar una alarma o hacer el relevo | [Operador](operador.md)                                                                                                                          |
| Entender los presupuestos, la protección y los mandos                  | [Modelo de ingeniería](nave.md) · [Diccionario y catálogo](../../socl/avanzado/diccionario.py) · [Procedimientos](../../socl/avanzado/reglas.py) |
| Comparar telemetría, secuencias y tiempos                              | [Ingeniería, Yamcs y Open MCT](ingenieria.md) · [Pruebas de lectura](ingenieria-pruebas.md)                                                      |
| Preparar una práctica guiada o sin asistencia y evaluarla              | [Instructor](instructor.md) · [Administración de aula](tierra.md)                                                                                |
| Ver qué cambió y qué privilegios necesita                              | [Auditoría inicial, investigación y decisiones](arquitectura.md) · [Seguridad](seguridad.md)                                                     |
| Conservar el turno y validar la recuperación                           | [Respaldo](respaldo.md) · [Continuidad del centro original](../etapa5/continuidad.md)                                                            |
| Repetir la aceptación                                                  | [Casos A–I](pruebas.md) · [Pruebas de Tierra](tierra-pruebas.md)                                                                                 |

## Matriz de capacidades y límites

| Capacidad                | Qué se puede practicar y verificar                                                                                                                                                         | Alcance y restricción                                                                                                                                                                                                  |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Nave                     | EPS, TCS, ADCS, OBC, COMMS, carga útil y FDIR acoplados. 138 parámetros, calidad, diferencias entre indicación y estado, redundancia y degradación.                                        | Modelo discreto de 5 s, actitud simplificada y constantes didácticas. Sin navegación real, predicción de vida útil ni RF.                                                                                              |
| Plan de misión           | Calendario móvil de 12 h, AOS/LOS, altura máxima, superposiciones, eclipse, almacenamiento y reserva eléctrica. Propuesta de hasta 12 actividades por solicitud.                           | Tierra proyecta desde la última muestra y última generación iluminada. La reserva del 25 % se comprueba hasta las tomas planificadas. El cálculo no garantiza energía ni enlace tras fallas sobrevenidas.              |
| Estaciones               | COR, USH y CAN con geometría, selección fija o automática, cambios de seguimiento, mantenimiento, recuperación y replanificación.                                                          | Una estación seleccionada por vez. Sin antena, diversidad física ni continuidad garantizada de una transferencia al cambiar de sitio.                                                                                  |
| Operación de carga útil  | Captura, prioridad, reserva, producto almacenado, entrega, descarga de PNG y contraste SHA-256.                                                                                            | 48 MiB modelados por escena. La representación sintética de 128 × 96 no contiene datos de observación reales.                                                                                                          |
| TM y TC                  | Perfil experimental APID 43, XTCE generado, 16 órdenes de catálogo, seis con segunda firma, historial, plazos y comprobación posterior.                                                    | El mando es interno a SOCL. La instancia de Yamcs existente conserva su archivo clásico. El procesador real de Yamcs 5.14.2 examina el lote avanzado a demanda, sin enlace de mando.                                   |
| Ingeniería               | Nueve vistas de NASA Open MCT, límites calculados por Yamcs y orden de recepción.                                                                                                          | Hasta 2.048 recepciones por ventana de consulta. Los gráficos pueden superponer tiempos iguales. La cadena de archivo conserva las entregas.                                                                           |
| Formación                | Diez funciones autorizadas, modalidades guiada y operativa, puesto de Instructor, 17 eventos programables de vuelo, enlace o estación, nueve procedimientos versionados y revisión humana. | Las cuentas independientes respaldan la segunda firma. Una persona con acceso al custodio o al código puede leer el guion. Las pruebas evalúan la mecánica de registro, no la competencia profesional.                 |
| Administración terrestre | Diagnóstico e intervención real sobre Linux descartable, red privada, agente y gestor Wazuh, API y sondas Zabbix, consola administrativa oficial de Keycloak.                              | Una práctica de tierra por vez. La estación HTTP del aula permite ensayar indisponibilidad sin cortar el motor de misión. El vínculo con el turno es evidencia importada, sin propagación automática del fallo físico. |
| Seguridad y relevo       | Casos por dominio, pasos con referencias, evidencia de aula contrastada, informe JSON, archivo autenticado y copia de recuperación.                                                        | Sin borrado de alertas históricas, sin envío de pruebas nuevas al centro activo y sin respuesta destructiva automática. La protección local depende del perfil de Windows.                                             |

## Preparar otra instalación

El ZIP contiene fuentes y contratos. Partí de [la preparación del centro](../etapa4/README.md), [identidad](../identidad/README.md) y [continuidad](../etapa5/continuidad.md) en G. El puesto necesita los paquetes bloqueados de Python y Node, el SDK Open MCT y el proveedor local. Para la lectura de Yamcs se requieren el ZIP oficial, ECJ y el Java 17 privado indicados en [ingeniería](ingenieria-pruebas.md). Para el aula, seguí los [requisitos de WSL y copia compatible](tierra.md). Las credenciales, distribuciones instaladas, copias, informes de alumno y archivos de ejecución quedan fuera del ZIP.

El puesto se lanza a demanda. No agrega inicio automático, servicios de Windows, rutas ni excepciones de firewall. El modelo es experimental. Los resultados no acreditan certificación, conformidad aeroespacial ni capacidad operativa sobre infraestructura externa.
