# De la nave al puesto de control

Cada práctica tiene su propio libro. El lanzador abre la portada en la interfaz local del equipo. Academia lee contenido del disco y mantiene el progreso del perfil. El supervisor prepara sólo los recursos del perfil elegido. La reserva previa opcional todavía no autoriza a operar.

```text
ÑANDÚ-1 → enlace simulado → Control → libro de misión → Hub y Meridiano
                               │          └── Open MCT
                               ├── paquetes y acuses → Yamcs
                               ←── solicitudes de catálogo autorizadas
                               └── estación Linux → Zabbix y Wazuh

Keycloak + segundo factor → identidad de acceso → permisos por puesto
Samba AD de ejercicio ↔ proveedor de práctica (sólo en el módulo de directorio)
```

## Qué autoridad tiene cada componente

| Componente | Responsabilidad | Comprobación |
| --- | --- | --- |
| Simulador y enlace | Producen estado sintético y modelan la comunicación | Distinguir generación, ventana y recepción |
| Control | Decide si acepta una acción, conserva estado y verifica sus efectos | Seguir identificador y estado del mando hasta la telemetría posterior |
| Hub y Meridiano | Abren el turno, permiten planificar, operar según el rol y documentar decisiones | Conciliar con el libro y la evaluación de la misma ejecución |
| Yamcs y NASA Open MCT | Archivo y solicitudes restringidas en Yamcs, análisis de ingeniería en Open MCT | Contrastar secuencia, hora, calidad y unidades. Pueden compartir origen |
| Linux, Zabbix y Wazuh | Servicios, mediciones del anfitrión e indicios de seguridad reales de un laboratorio aislado | Separar hora civil y tiempo de misión, verificar frescura y corroborar cambios |
| Keycloak y directorio opcional | Autenticación federada, MFA y grupos del ejercicio | Verificar permisos efectivos y cerrar sesiones en cada aplicación |

La vista de tierra calcula posiciones, predicciones y ventanas. Una predicción favorable no garantiza que el receptor esté disponible. El perfil binario experimental no acredita conformidad CCSDS. Los consumidores de observación carecen de autoridad de misión. La ruta de solicitud de Yamcs se somete a la validación de Control.

[Arquitectura detallada](../etapa9/arquitectura.md) · [Preparación de prácticas](../etapa9/preparacion.md) · [Identidades](../etapa9/identidad.md) · [Amenazas](amenazas.md)
