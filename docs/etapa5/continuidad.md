# Continuidad y recuperación del laboratorio

**Punto de recuperación recomendado para el ejercicio de etapa 5** · `cierre-01`, 13 de diciembre de 2026, 05:09:32 UTC. Corresponde a esta instalación. El ZIP sólo contiene las fuentes. Para otra instalación sustituí el identificador por una copia propia y registrada.

## Objetivos propuestos

| Servicio                                   | Pérdida de datos objetivo (RPO)               | Tiempo de recuperación objetivo (RTO)       | Por qué                                                                                                                               |
| ------------------------------------------ | --------------------------------------------- | ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| SOCL, archivo, identidades y configuración | 24 h y un corte antes de cada cambio sensible | 30 min desde que se declara la contingencia | Una jornada de formación se puede repetir. Las bajas y permisos se concilian antes de habilitar sesiones.                             |
| Yamcs                                      | 24 h                                          | 45 min                                      | La lectura de ingeniería se valida tras la autoridad y la identidad. Conservar el historial original permite comparar la secuencia.   |
| Wazuh y Zabbix con sus bases               | 24 h                                          | 60 min para disponer del centro completo    | Requieren comprobar bases, usuarios, antigüedad, reglas y llegada efectiva. Si se pierde evidencia se registra expresamente el hueco. |

Estos objetivos presuponen la estación preparada, claves disponibles y versiones compatibles. Cuentan diagnóstico, aprobación, restauración y validación funcional. Los segundos de arranque medidos en [pruebas](pruebas.md) sólo cubren una parte. El plazo de 24 horas presupone una copia diaria verificada. No se programaron tareas en Windows. Si se supera el plazo, declarar el objetivo incumplido. El RTO por pérdida del disco o de la estación queda sin demostrar.

## Custodia y preparación

- Usar una terminal privada del titular del perfil. `.\scripts\Continuidad.cmd ver` requiere confirmación y muestra la copia de rescate de la misión principal. No usar grabación, salida compartida ni transcripción de consola. `.\scripts\Continuidad.cmd guardar` actualiza el archivo cifrado, sin cambiar las credenciales del escenario. Al rotar una cuenta, cambiar primero la cuenta en su escenario, verificarla y luego actualizar la copia.
- La custodia está en `.local\custodia\rescate.dpapi`, fuera del ZIP y del conjunto de continuidad. DPAPI emplea el perfil actual. Otro programa con ese mismo perfil podría descifrar los datos. La carpeta restringe herencia, pero no aísla al titular de sí mismo. Mantener un mecanismo de recuperación humana independiente. No guardar aquí la frase de recuperación de un conjunto.
- Trabajar en G con `Instalar.cmd` completado, centro aprovisionado, identidad instalada y activada, Java privado verificado y SOCL-Lab preparada. El ensayo usa de la instalación de Keycloak el JRE, las bibliotecas, proveedores y `Proveedor.class`. Aprovisionar identidad requiere `.\Centro.cmd instalar identidad` en una instalación nueva. No reinstalar encima de los datos ni registrar otra distribución con el nombre activo. Para Linux reservar paquetes compatibles con las diez versiones y los UID/GID del [ensayo](recuperacion-linux.md). Los repositorios de paquetes pueden haber cambiado.
- Revisar que G y el sistema de archivos de la distribución tengan margen para los datos, dos archivos intermedios y los procesos de prueba. El umbral automático de 12 GiB libres en G corresponde a esta escala. No garantiza espacio en Linux ni memoria suficiente. Registrar el inventario, commit, hora UTC, responsable y cambios previstos. Congelar ediciones y despliegues hasta terminar.

## Corte diario y antes de cambios

1. Avisar la pausa. Cerrar otras instancias de misión y dejar todas las misiones pausadas. Iniciar el centro completo con `.\Centro.cmd iniciar` y comprobar `.\Centro.cmd estado`, alertas abiertas y últimas secuencias. Evitar sesiones de curso durante el corte.
2. Elegir un identificador nuevo y ejecutar desde la raíz del proyecto. El ejemplo muestra un nombre para sustituir. El comando de respaldo interrumpe temporalmente los servicios.

```powershell
.\scripts\Continuidad.cmd inventario
.\scripts\Continuidad.cmd respaldar turno-AAAAMMDD
.\Centro.cmd estado
.\scripts\Continuidad.cmd verificar turno-AAAAMMDD
.\scripts\Continuidad.cmd ensayar turno-AAAAMMDD
```

3. El [orquestador](../../integraciones/continuidad/captura.py) exige salud inicial y crea una preventiva con SQLite mediante su API de backup, claves y configuración. Si falla, no inicia el cierre. La preventiva de `previos` es parcial. Para el corte completo detiene productores y consumidores, adquiere bloqueos, comprueba el archivo firmado y verifica el cierre de las bases. Intenta reanudar los originales incluso si la captura falla. El comando de verificación sobre `copias` exige un conjunto completo.
4. Revisar la salida del arranque aunque exista una copia válida. Ante error, conservar logs privados, confirmar que los recursos de la revisión están completos, ejecutar `.\Centro.cmd iniciar` y esperar pulso, secuencia y acuse. Si hace falta iniciar exclusivamente la consola, usar `.\Centro.cmd iniciar socl`. No eliminar archivos de bloqueo ni manipular directamente las bases.
5. Registrar fecha de corte, tamaño, número de archivos y resultado del ensayo. Retener como propuesta siete cortes diarios y cuatro semanales según capacidad, siempre el último validado y el previo a mantenimiento. Evitar purgas durante incidentes y retirar manualmente conjuntos vencidos sólo con autorización del custodio. Revisar también temporales interrumpidos, directorios restaurados y preventivas.

## Contenido y protección

`.local\etapa5\copias\NOMBRE` contiene `centro.aes` y `clave.dpapi`. Cada conjunto usa clave aleatoria de 256 bits, nonce aleatorio, AES-GCM y un manifiesto interior con tamaño y SHA-256 por archivo. Se verifica antes de publicar. El descifrado intermedio se hace en una carpeta privada temporal y no se extraen archivos del ZIP hasta autenticarlo. Los destinos se crean en G, se rechazan enlaces y nombres inseguros y se evita reemplazar destinos existentes. El índice no impide restaurar una copia auténtica pero antigua. Comparar su fecha con el registro independiente del turno.

| Componente | Elementos incluidos                                                                                                                                              |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| SOCL       | SQLite y clave de integridad de cada misión, canal, marcas de entrega e identidad, observaciones y conectores.                                                   |
| Keycloak   | H2 en frío, configuración, secretos técnicos, registros de reserva de nombres e invitaciones presentes, temas y registros de transacción disponibles.            |
| Yamcs      | Archivo, configuración, inventario, clases, bibliotecas, entrada y credenciales del consumidor.                                                                  |
| SOCL-Lab   | PostgreSQL completo, configuración y datos de Zabbix y Wazuh, certificados, colas y progreso de Filebeat. Ver [inventario y aislamiento](recuperacion-linux.md). |

La imagen física del Indexer sólo se probó en este nodo detenido. Para una migración se requiere evaluar el procedimiento de instantáneas nativas. La copia no incluye el sistema anfitrión, la distribución íntegra ni todos los instaladores.

### Permitir una apertura independiente del perfil

```powershell
.\scripts\Continuidad.cmd portable cierre-01
.\scripts\Continuidad.cmd verificar cierre-01 --frase
.\scripts\Continuidad.cmd ensayar cierre-01 --frase
```

Sólo el custodio debe hacerlo en privado, antes de perder el perfil. Elegir una frase aleatoria exclusiva de al menos 20 caracteres y conservarla separada de los archivos. Se añade `recuperacion.scrypt` una sola vez con derivación scrypt, sal aleatoria y clave envuelta con AES-GCM. DPAPI sigue siendo una vía válida. La modalidad se comprobó con una copia sintética, sin guardar una frase para las copias operacionales. Una copia en el mismo disco no cubre su rotura. Para cerrar ese riesgo hacen falta autorización y un soporte independiente, conservar las versiones necesarias y probar una restauración sin el perfil original.

## Recuperar sin escribir en la instalación activa

```powershell
.\scripts\Continuidad.cmd verificar cierre-01
.\scripts\Continuidad.cmd ensayar cierre-01
.\scripts\Continuidad.cmd ensayar cierre-01 --parte windows
.\scripts\Continuidad.cmd ensayar cierre-01 --parte linux
```

Los dos últimos comandos permiten aislar un diagnóstico. En Windows se revisan los archivos con el motor, se levanta Keycloak de prueba en `127.0.0.5` y se abre Yamcs en `127.0.0.6:18091`. Linux usa una raíz descartable con red y procesos separados. El ensayo automático retira sus temporales al terminar. Si el estado es dudoso, detener la promoción y revisar los [procedimientos de incidente](sgsi/incidentes.md).

**Extracción permanente sólo cuando sea necesaria.** `.\scripts\Continuidad.cmd restaurar cierre-01 revision-01` publica en `.local\etapa5\restauraciones\revision-01` una copia **descifrada** con claves y bases. Protegerla como el servicio, trabajar en un destino separado y retirar la extracción al cerrar el caso. No usarla como árbol de fuentes ni adjuntarla a un informe.

1. Preservar el origen y un punto de vuelta. Autorizar un nuevo entorno limpio y detenido. Comprobar versión de aplicaciones, compatibilidad de rutas, paquetes, propietarios, hora y permisos. Instalar los binarios compatibles antes de sustituir el estado del destino limpio.
2. Trasladar como unidad las rutas relativas a `.local` de Windows al destino limpio, con sus ACL privadas. Mantener juntas las claves y archivos de cada misión, H2 y reservas de identidad. Recuperar Linux siguiendo la [secuencia de dependencias](recuperacion-linux.md#recuperación-integral-y-límites). Impedir el arranque simultáneo de dos autoridades del mismo escenario.
3. Revisar bajas y cambios posteriores al corte con el responsable de identidad. Invalidar sesiones recuperadas que ya no correspondan, conciliar privilegios y rotar secretos expuestos antes de permitir acceso. Validar Keycloak, control local, consulta de Yamcs y salud del almacenamiento. Verificar secuencias, integridad, hora del último dato, acceso por rol, alertas y recepción nueva antes de levantar la pausa.
4. Si algo difiere, aislar el destino, mantener la misión pausada y volver al original íntegro o ensayar el corte anterior. Documentar exactamente las muestras perdidas y el tiempo hasta autorización de servicio. La promoción sobre infraestructura permanente es manual y no se ejecutó en los originales.
