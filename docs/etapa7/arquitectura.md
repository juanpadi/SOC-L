# Centro integrado · auditoría y decisiones

## Corte previo · 13 de diciembre de 2026

El punto de recuperación de fuentes es `973235ea4166`, ramas `etapa6/operaciones-avanzadas` y `resguardo/etapa6-973235e`. En `etapa7/integracion-operacional` se conservaron sin integrar las ediciones de identidad y otros archivos locales preexistentes. La regresión inicial completó 255 pruebas en 32,902 s. Se obtuvo y verificó el paquete privado `turno-previa7` con el archivo de operación, clave, registro de accesos y cliente del turno. La base de misión seguía en revisión 1, con una trama. Este paquete no incluye Keycloak ni el histórico de las demás aplicaciones.

| Observación comprobada al inicio               | Evidencia y consecuencia                                                                                                                                                                                                                                                                                                                           |
| ---------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Dos misiones distintas                         | `Centro.cmd estado` informó `etapa4` en TM 633 con pulso y consumidores disponibles. `Turno.cmd verificar` devolvió una recepción del ciclo avanzado. No son dos vistas del mismo archivo. No concatenar secuencias ni trasladar mandos entre ellas.                                                                                               |
| El servidor anterior consumía otro diccionario | La instancia de Yamcs en `127.0.0.2:18090` confirmó TM 633. El [lector avanzado](../../integraciones/ingenieria/lector.py) preparaba una JVM por consulta sobre una copia de hasta 2.048 recepciones. La [comparación de etapa 6](../etapa6/ingenieria-pruebas.md) demuestra compatibilidad de lectura, sin demostrar continuidad ni mando nativo. |
| El aula quedaba fuera de la recepción          | La [prueba de turno anterior](../../scripts/turno6.cjs) leía `/api/ground` y adjuntaba un resultado ya publicado. [Control](../../socl/avanzado/control.py) entregaba las filas del enlace directamente al archivo. Detener nginx en el aula no impedía verificar una orden.                                                                       |
| El tiempo de ingeniería era parcial            | El perfil transporta generación, recepción y reloj civil. El SDK de Open MCT consumía el reloj simulado y una ventana limitada. El cálculo de huecos por secuencia también incluye muestras cuya generación ocurrió fuera de visibilidad.                                                                                                          |
| Identidad y mando                              | Cliente `socl-turno` con código OIDC, MFA del realm y validación de sesión en cada petición. Función local ligada al sujeto y grupo. El motor de turno era el único escritor. El proveedor y el sistema operativo siguen siendo puntos comunes de confianza.                                                                                       |
| Recuperación                                   | La copia fría `cierre-01` es material para una red descartable. No es una imagen actual de las dos misiones. Sus servicios y secretos no deben promoverse al centro.                                                                                                                                                                               |

## Diseño elegido antes de implementar

```mermaid
flowchart LR
  KC[Keycloak local] --> M[Meridiano]
  KC --> Y[Yamcs avanzado]
  M --> C[Control y reglas de vuelo]
  Y -->|solicitudes nominativas| C
  C -->|TC sólo de catálogo| N[ÑANDÚ-1 virtual]
  N --> L[Enlace simulado]
  L -->|APID 43| R[Recepción Linux aislada]
  R -->|eco y validación| C
  C --> A[Registro autenticado y punto de control]
  A --> O[NASA Open MCT]
  A -->|cursor por entrega| Y
  C -->|historial TC| Y
  Z[Zabbix] -->|sonda y métricas| R
  W[Wazuh] -->|agente de integridad| R
  T[Terminal de ingeniería] --> R
  M -. consulta histórica separada .-> E[Escuela anterior]
```

1. Un puesto de entrada en `127.0.0.7:8766`, una sola aplicación de las reglas de vuelo y un ejercicio seleccionable. Conservar la escuela clásica y sus herramientas disponibles para equivalencia, emergencia y reversión. El ejercicio integrado reutiliza el libro avanzado y no promueve las cuentas locales de emergencia a emisores externos.
2. El receptor Linux debe participar en la transacción de cada entrega. Si falla, la simulación sigue avanzando pero no se reemplaza la última muestra, no se verifica el mando por el mero paso del tiempo y no se publica una TM nueva. AOS/LOS sigue siendo un cálculo de tierra. El diagnóstico usa observaciones independientes de la recepción y de los servicios.
3. Yamcs mantiene su propio proceso, diccionario y almacenamiento por ciclo. El perfil clásico de producción del laboratorio queda separado. Servir a Open MCT y a Yamcs desde las recepciones confirmadas. Un fallo del consumidor demora la distribución, sin destruir la fuente ni bloquear el archivo. Una reentrega válida es una recepción adicional. Reanudar con un contador de entregas, no con el último número de generación.
4. La cola nativa sólo entrega solicitudes de catálogo al mismo control que usa Meridiano. Validar identidad efectiva, procedencia, ejercicio y caducidad. La segunda firma de Dirección y la liberación se resuelven en Control. Ningún mensaje de salida puede dirigirse a dispositivos externos.
5. Pruebas en copia de identidad, red privada y archivo independiente. Las maniobras de disponibilidad sólo deben afectar esa red. Repetir los escenarios en el mismo turno verificando las fuentes al momento de intervenir. Conservar los resultados de etapa 6 separados.

## Fuentes oficiales aplicadas

- [NASA, sistemas de tierra y operaciones](https://www.nasa.gov/smallsat-institute/sst-soa/ground-data-systems-and-mission-operations/) y [ESA, operación rutinaria](https://www.esa.int/es/articles/about-us/meet-us/sites-and-establishments/esa-esoc/routine-operations) orientan la separación de planificación, contacto, operación y recuperación. Las estaciones y dinámica de SOCL siguen siendo ficticias.
- [CCSDS 133.0-B-2](https://ccsds.org/Pubs/133x0b2e2.pdf) aporta el vocabulario de paquetes. La secuencia extendida, relojes y calidad del [perfil experimental](../etapa6/ingenieria.md) son decisiones locales. No se acredita conformidad.
- [Gestión de datos de Yamcs](https://docs.yamcs.org/yamcs-server-manual/data-management/), [colas y verificadores](https://docs.yamcs.org/yamcs-server-manual/tc/) y [emisión nativa](https://docs.yamcs.org/yamcs-http-api/commands/issue-command/) sustentan separar privilegio previo, aceptación en cola y resultado efectivo. Un HTTP satisfactorio no verifica el estado de nave.
- [NASA Open MCT](https://nasa.github.io/openmct/) aporta vistas y conducción de tiempo. SOCL conserva el origen, la secuencia y el reloj de misión. [Keycloak](https://www.keycloak.org/docs/latest/server_admin/index.html) conserva la sesión y la identidad, con comprobación adicional por acción en el centro.
- [NIST IR 8401](https://csrc.nist.gov/pubs/ir/8401/final), [integridad en Wazuh](https://documentation.wazuh.com/current/user-manual/capabilities/file-integrity/index.html) y [dependencias de Zabbix](https://www.zabbix.com/documentation/7.0/en/manual/config/triggers/dependencies) orientan la separación entre condición de servicio, indicio de seguridad, impacto y comprobación posterior. El aula comparte núcleo y anfitrión con la estación de trabajo.
