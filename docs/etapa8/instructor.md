# Supervisión de una práctica

Material docente. Acceso web por función Instructor. Las fuentes locales se entregan al responsable del laboratorio. No uses una copia con acceso al árbol de código como puesto de evaluación ciega.

## Preparar y vigilar

Anotá el perfil, la modalidad, el código, la variante, la demora y el identificador del libro en tu registro privado. Sorteo elige entre casos compatibles. Un nuevo libro con la misma selección manual reproduce la agenda de misión. La variante desplaza los eventos 0, 5 o 10 s. Los tiempos de los servicios y la actuación humana varían. Para una sesión profesional usá personas distintas para Instructor, Control y Dirección. Se requiere provisión nominativa previa. En el Hub, **Instructor** permite leer la referencia privada y en los modos supervisados iniciar a ×1 o pausar por seguridad. El tiempo real de Linux y los plazos de identidad siguen corriendo.

No entregues al participante el nombre de la falla, su agenda ni las respuestas. En modalidad Guiada se muestra el título del caso. En las demás se entrega la consigna de investigación. El título vuelve después del cierre. La información técnica accesible, incluidas alarmas, también puede orientar el diagnóstico.

| Caso | Introducción y verificación docente | Alternativas y límite |
| --- | --- | --- |
| NOM | T+0 sobre Córdoba. Verificar dos reservas, imagen a bordo de 48 MiB, descarga, huella y relevo. | Admitir otra oportunidad válida si documentó sus restricciones. |
| GUARDIA | Sin inyección. Observar un fin de contacto y otra adquisición. | Es válida la decisión de no intervenir respaldada por calendario y recepción. |
| PLAN | COR falla a T+45. Contrastar reserva, capacidad y siguiente contacto. | Otra estación o aplazamiento fundado. No dar por perdida la escena porque termine el pase. |
| TERM | Calefacción atascada a T+25. Comparar sondas, potencia y evolución. | Protección por comando autorizado o protección autónoma supervisada con riesgo residual. |
| CYB-01 | Cambio acotado a T+10. La pantalla retiene la sonda A. El archivo no cambia. Falla térmica a T+25. Contrastar FIM 550 de cambio, hash, dos sondas y archivo. Control puede solicitar aislamiento del canal BAT y comprobar el efecto. Restitución por Ingeniería o Seguridad luego de inspeccionar y documentar. | Correlacionar segundo evento y huella, primera muestra posterior, aislamiento, calidad y menos de 37 °C. Si falta evidencia, seguir restringido. La protección autónoma y la postergación justificada se valoran por separado del comprobador automático. |
| CYB-02 | A T+10 se retira el receptor de la copia. Verificar que el corte ocurre en contacto y el archivo deja de crecer. Revisar proceso, escucha, bitácora y diferencia de configuración. Restaurar la referencia o editar la línea válida. Comprobar sintaxis y luego iniciar nginx. | No acreditar recuperación sólo por el servicio. Exigir dato vigente de Zabbix, recepción de secuencia nueva, ausencia de entregas durante el corte y conciliación con Yamcs. |
| CYB-03 | La cuenta ficticia de la copia es `prueba-estacion`. En otro perfil del navegador, la persona designada por el instructor inicia sesión en el ámbito aula y completa el alta del factor después de iniciar la observación a T+10. El evento se origina en Keycloak. | Confrontar alta 110725 con sesiones y órdenes. El administrador de aula debe justificar y aplicar cierre explícito y suspensión sólo allí. Comprobar 110747, auditoría de ambas operaciones y cero sesiones. La cuenta ficticia no es una identidad de control de misión ni una cuenta del directorio opcional. |

### Casos ampliados

Los tiempos se miden desde el comienzo de la misión salvo el disparo por relevo. En [continuidad](continuidad.md) están las condiciones de CYB-04, 09 y 10. Las [fichas de directorio](identidad-directorio.md) se practican en la consola privada de ese módulo. No hay sincronización automática de informes entre el directorio y el Hub.

| Caso | Condición y evidencia exigible | Alternativa o precaución |
| --- | --- | --- |
| CYB-05 | A T+10 el agente vigila un cambio inocuo del archivo de presentación, sin alterar sondas. Inspeccionar y documentar, preservar la huella, restituir la referencia y exigir dos registros FIM distintos y una trama posterior. | Distinguir alcance y causa. No se modifica un archivo de usuario ni se introduce malware. |
| CYB-06 | Se pierde el receptor a T+10 y comienza la anomalía térmica a T+25. Comprobar hueco, control autónomo, recuperación del receptor, nueva TM y margen térmico como en 01. | El equipo puede priorizar protección y coordinación antes de recuperar. Una orden sin supervisión no se contabiliza como ejecutada. |
| CYB-07 | A T+10 se pausa el consumidor de observación del puesto. Esperar vencimiento de la sonda en tiempo civil, comparar con una recepción nueva y registrar el hueco. Restablecer el consumidor desde Puestos. Comprobar hora de muestra posterior, Zabbix vigente y agente conectado. | El gestor y el servidor siguen recogiendo datos. No atribuir al receptor la pérdida de visibilidad ni afirmar cobertura del intervalo sin revisar el histórico. |
| CYB-08 | A T+10 una intervención administrativa deja COR en mantenimiento. Hay una entrada con referencia MNT-COR. Comparar elevación y disponibilidad, documentar el impacto, revertir desde Estaciones y confirmar una nueva recepción en COR. | Distinguir error operativo de intrusión. Si acabó la ventana, mantener el pendiente hasta el siguiente contacto en esa estación. |

La demora y la variante se suman a los tiempos de inyección. En CYB-03 el reloj sólo determina el inicio del seguimiento. Un alta exige actividad genuina. En los casos con intervención, revisá **Puestos → Verificar capacidad**. Al no poder corroborar una acción o si falla el ámbito, pausá, documentá el bloqueo y retirá la sesión. Para reiniciar, conservá evidencias, cerrá el entorno, prepará un libro nuevo y compará sus identificadores. No reutilices una sesión de ingeniería.

## Cierre y evaluación

1. Antes de cerrar, pedí que cada función informe observaciones, decisión, fuentes, cambios de criterio y riesgos. Conservá explícitamente lo que no se pudo verificar.
2. En un turno supervisado registrá el relevo y cerrá desde Meridiano con una razón. En prácticas individuales la entrega cierra el libro. El informe congela restricciones, órdenes interrumpidas y anotaciones. El Hub muestra de nuevo la agenda y los hitos registrados.
3. En **Evaluación**, puntuá detección, hipótesis, fuentes, evidencias, prioridad, responsabilidades, decisiones, continuidad, contención, verificación, comunicación e informe. 0 significa sin sustento, 1 indicio, 2 razonamiento parcial, 3 decisión defendible y verificada, 4 evidencia y alternativas contrastadas. Explicá los casos no aplicables sin convertir su ausencia en un fallo. No se calcula una nota de aprobación global.
4. Redactá la devolución y fundamentá al menos una alternativa. La revisión se firma una sola vez. Compará el desempeño con la continuidad efectiva de misión y los estados de infraestructura, archivo y mando. La autoevaluación del curso es independiente.

El perfil Essential permite autoestudio y entrega. No hay una identidad docente local oculta que pueda firmar la rúbrica. Para evaluación supervisada usá un perfil federado.
