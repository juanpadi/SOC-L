# Ingeniería · instalación, migración y recuperación

## Apertura en la instalación de G

El punto de partida es la instalación de etapa 6 con el entorno Python en `.venv`, el material Java y los binarios fijados en [ingeniería](../etapa6/ingenieria.md), el [proveedor del centro](../identidad/README.md), el SDK de NASA Open MCT y los [requisitos del aula](../etapa6/tierra.md). El laboratorio debe poseer su propia copia fría compatible. `cierre-01` es el nombre usado en esta instalación. Todos los lanzadores se ejecutan desde la raíz de G con el perfil de custodia de esa instalación. El ZIP de fuentes carece deliberadamente de esa infraestructura y de datos privados.

**Antes de cambiar de versión** consultá el estado del centro anterior y obtené un corte de turno con nombre nuevo. Guardá la salida completa de verificación fuera del repositorio. La persona de Control debe haber dejado el reloj pausado y acordado la ventana. Si el libro falla la verificación, suspendé el cambio.

```powershell
.\Centro.cmd estado identidad
.\scripts\Turno.cmd verificar
.\scripts\Turno.cmd respaldar antes7
.\scripts\Continuidad.cmd verificar turno-antes7
```

Si la etapa 6 aún sirve el puerto 8766, solicitá su cierre con `.\scripts\Turno.cmd detener`. No ejecutes dos servidores de turno. Mantené disponible el proveedor de identidad. Configurá los clientes del puesto una vez por instalación con el responsable de identidad. En los arranques siguientes omití `configurar`. Ejecutá `iniciar` en una terminal y `estado` desde otra.

```powershell
.\scripts\Centro7.cmd configurar
.\scripts\Centro7.cmd iniciar --copia cierre-01
.\scripts\Centro7.cmd estado
```

La preparación incluye verificación y extracción temporal de la copia, red privada, monitoreo y arranque de la JVM. Esperá el pulso de puesto y los dos enlaces confirmados. La cuenta que usa el puesto no necesita administrar Keycloak. Primero ingresá a [Meridiano](http://127.0.0.7:8766/), después a [Yamcs del turno](http://127.0.0.8:18090/). Para una intervención de ingeniería usá la modalidad [aula](tierra.md) en lugar del inicio ordinario. Al finalizar un aula salí desde su terminal. Para un inicio ordinario usá `.\scripts\Centro7.cmd detener` y comprobá la salida de los procesos antes de otra apertura.

## Qué se migra

La misión avanzada abre el mismo `.local\etapa6\operacion`. El escritor comprueba el registro original antes de aceptar solicitudes. El primer arranque distribuye a Yamcs las recepciones confirmadas del ciclo actual que aún faltan en su archivo. El total cuenta entregas, incluida una retransmisión válida. Un aumento de secuencia sin aumento igual del total puede deberse a un intervalo sin cobertura. El contador autenticado del consumidor debe ser como máximo el total del ciclo. La secuencia sola no sirve como posición de lectura.

El puesto conserva la experiencia de escuela mediante una consigna del mismo motor avanzado. El acceso al clásico abre su aplicación histórica, con su propio esquema y cronología. La equivalencia entre los dos simuladores es parcial. No se importan bases, identidades locales, órdenes ni secuencias del clásico. No hay conversión destructiva ni un puente entre ambas naves. El enlace con Yamcs de la etapa 4 continúa asociado a su misión.

## Diagnóstico por fronteras

| Síntoma                       | Contraste y acción                                                                                                                                                                                                                            | Criterio de recuperación                                                                     |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| Sin pulso o sin autenticación | Revisar el proceso, `estado identidad` y la disponibilidad de los clientes. Evitar altas repetidas ante una clave ausente. Comprobar grupos, MFA y asignación nominativa.                                                                     | Acceso mediante el proveedor. Una petición sin sesión devuelve 401.                          |
| Sin TM nueva                  | Mirar visibilidad, estación seleccionada y plan de mantenimiento. Revisar estado y edad de la sonda Zabbix. Seguir [procedimiento de Tierra](tierra.md) si se perdió el servicio.                                                             | En contacto, comparar dos secuencias crecientes con la edad en caída y el problema resuelto. |
| Meridiano avanza sin Yamcs    | Revisar pendientes, enlace de TM y eventos de la instancia correcta. Conservar el libro y el directorio del ciclo. Con proceso ausente, el supervisor intenta recuperarlo. Ante discrepancia persistente, coordinar cierre y verificar copia. | Dos enlaces disponibles, pendientes en cero, última recepción y tiempos coherentes.          |
| TC incierto                   | Buscar origen, identificador de solicitud, ejercicio, reloj, actor y fases en ambos historiales. Un acuse de cola no autoriza repetir la acción. Reconciliar con telemetría posterior y Dirección.                                            | Resultado final con motivo. Una verificación exige una muestra nueva y válida.               |
| Gráfico vacío o congelado     | Revisar ciclo, edad simulada y civil, generación y recepción. Abrir el mismo intervalo absoluto en los tres consumidores. Distinguir recorte de ventana de ausencia real.                                                                     | Comprobar extremos y secuencia con el libro del ejercicio.                                   |
| Evento de seguridad           | Separar origen permanente, aula y validación. Acotar por identificador, periodo, regla y sujeto. Preservar registro y retirar la sesión del ámbito afectado.                                                                                  | Evidencia de restricción y acción registrada, además de continuidad del resto de servicios.  |

## Recuperación y vuelta atrás

Para un corte coordinado con el archivo de Yamcs usá [respaldo y ensayo en frío](respaldo.md). Para identidad y bases del centro permanente conservá también el [procedimiento de continuidad](../etapa5/continuidad.md). Un conjunto de sólo turno no contiene el realm. No borres archivos de cursor, acuses o bases para forzar una resincronización.

Para volver a la línea anterior cerrá el puesto, preservá el estado nuevo y verificá que el 8766 esté libre. Conservá el árbol actual y cualquier cambio local. En una ruta privada de G prepará la revisión `resguardo/etapa6-973235e` con los requisitos de etapa 6. Ensayá [la recuperación del corte anterior](../etapa6/respaldo.md) en destino nuevo. Confirmá ciclo, revisión, total y clave con el custodio. Recién entonces habilitá el puesto anterior sobre esa copia validada, con las versiones de proveedor y cliente correspondientes. No abras un turno iniciado con mandos nativos pendientes desde el motor anterior. El corte de vuelta atrás pierde las operaciones posteriores si se lo promueve. Conservá ambas historias. El cliente adicional de Yamcs puede deshabilitarse desde la consola de identidad si se retira el puesto. La promoción de una copia sobre datos operacionales y la retirada del cliente requieren coordinación explícita.
