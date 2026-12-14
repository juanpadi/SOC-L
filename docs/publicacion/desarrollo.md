# Desarrollo y verificación

Trabajá en una carpeta local independiente de las prácticas, sin copiar perfiles, bases ni cachés. Para colaborar revisá los [términos de contribución](../../CONTRIBUTING.md). El ZIP incluye fuentes. Para crear ramas y reconstruir el archivo de publicación necesitás un checkout de Git de la revisión exacta.

## Preparación en Windows

En la raíz de la copia, prepará Essential con Windows PowerShell 5.1 y `tar.exe`. La primera orden equivale a hacer doble clic en **Preparar.cmd** y elegir **2**. Descarga sólo las herramientas que faltan, verifica sus huellas y las deja en `.local\herramientas`. Los lanzadores priorizan esas copias. Si ya usás las [versiones compatibles en PATH](instalacion.md), podés empezar por **Comprobar.cmd**. Ejecutá cada línea por separado y detenete ante un error.

```powershell
.\Preparar.cmd esencial
.\Comprobar.cmd instalar
.\Instalar.cmd interno
.\Comprobar.cmd esencial
.\SOC-L.cmd
```

Comprobá que puedas abrir el perfil que modificaste. Detené la práctica y cerrá la portada antes de ejecutar las pruebas. Conservá Node.js para la regresión. La segunda orden descarga Chromium si falta y abre un navegador automatizado.

```powershell
.\Probar.cmd
.\Probar.cmd navegador
```

El lanzador y el sitio de estudio están en `socl/campus`. Las pantallas operacionales y el libro de misión están en `socl/avanzado`. Revisá `integraciones` para adaptadores de servicios y `tests` para pruebas. Mantené los cambios de interfaz compatibles con el [sistema de diseño](../../DESIGN_SYSTEM.md).

## Controles del mantenedor

Con los cambios revisados y registrados, usá una copia Git limpia con Essential instalado. La primera orden abre un proceso con el entorno del proyecto para que el control de JavaScript encuentre Node.js. El barrido de historia debe hacerse sobre el candidato público. El comprobador revisa el inventario actual junto con objetos históricos alcanzables. Si se alteran dependencias, actualizá también sus bloqueos, huellas, avisos y SBOM.

```powershell
cmd.exe /d /c 'call scripts\entorno.cmd local && .venv\Scripts\python.exe -I -B -S scripts/ci_publicacion.py sintaxis'
.\.venv\Scripts\python.exe -I -B -S scripts/ci_publicacion.py documentos
.\.venv\Scripts\python.exe -I -B -S scripts/auditar_publicacion.py --historia --sbom
.\Distribuir.cmd
.\.venv\Scripts\python.exe -B -m scripts.ci_publicacion paquete
```

Distribuir usa el commit, verifica contra los blobs y deja el ZIP y la suma bajo `.local/distribuciones`. Repetir el comando protege la salida existente si el contenido cambia. No agregues los resultados a Git. La [configuración de CI](../../.github/workflows/verificar.yml) fija las acciones, limita permisos a lectura y documenta el lint de Ruff. El flujo se ejecuta ante cambios, solicitudes de incorporación o inicio manual. Construye dos veces el ZIP, comprueba la suma y lo instala en otra carpeta del mismo ejecutor Windows. Revisa también `scripts\Aprovisionar.cmd --plan` y ensaya sus decisiones con dobles de prueba. La consulta remota de avisos se reserva a repositorios públicos. Para distribuir conservá sólo el par ZIP y SHA256SUMS generado desde la revisión aprobada. Nunca vuelvas a comprimir la instalación.

Las [pruebas del centro](../etapa9/pruebas.md) requieren copias preparadas, memoria suficiente y puertos locales disponibles. Ejecutalas sólo con el custodio del laboratorio, sin sesiones ajenas. Las pruebas de integración con servicios y escritorios quedan fuera de la CI ligera. Para aceptar una instalación independiente seguí el [protocolo](aceptacion.md).
