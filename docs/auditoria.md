# Auditoría del entorno local

**Relevamiento del 12 de diciembre de 2026, hora de Buenos Aires.** El directorio de trabajo estaba vacío, sin repositorio Git previo. Se inicializó la rama `main` en la raíz del proyecto. El relevamiento se limitó a recursos y herramientas necesarios para seleccionar y validar la solución.

| Recurso | Observación inicial | Decisión |
|---|---|---|
| Sistema | Windows 11 Pro x64, 10.0.26300, PowerShell 7.7.0 | Lanzadores CMD y un proceso Python nativo. |
| CPU | AMD Ryzen 5 8400F, 6 núcleos físicos, 12 procesadores lógicos, virtualización habilitada | Un hilo para el reloj y un hilo de OpenBLAS. No se necesita hipervisor. |
| RAM | 33.124.088 KiB visibles, 18.630.476 KiB libres al medir, aproximadamente 31,6 y 17,8 GiB | Margen para navegador y simulación. La memoria libre cambia con la carga de la PC. |
| GPU | NVIDIA GeForce RTX 4060 | Consola principal con Canvas 2D. El gráfico de Open MCT usa WebGL. Sin instalación de controladores. |
| G | Unidad fija NTFS, estado Healthy, 1.000.186.310.656 bytes totales y 448.172.421.120 disponibles, aproximadamente 417,4 GiB libres | Proyecto, dependencias, efeméride, temporales, navegador de pruebas y datos en el mismo volumen. Riesgo común ante pérdida del disco. |
| Python | CPython 3.12.10 x64 y pip 25.2 instalados previamente en C | Reutilización del ejecutable. Entorno virtual sin paquetes globales en `.venv` de G. |
| Almacenamiento y cifrado | SQLite 3.49.1 y OpenSSL 3.0.16 vinculados al intérprete | Escritor único y diario de reversión. El archivo de misión carece de cifrado en reposo. |
| Herramientas | Git 2.56.1.windows.2 existente en C, Node.js 26.13.1 y npm 11.20.0 existentes en G | Git local y paquetes web instalados por proyecto. |
| Alternativas | JRE 17 de Adoptium. Ubuntu en WSL 2 detenido. No se resolvieron `docker`, `podman`, `mvn` ni `javac` mediante `PATH` | Se evitó instalar o configurar una plataforma de virtualización, un JDK o contenedores. |
| Servicio | No se observó escucha TCP en el puerto 8765 al comienzo | Se validó Waitress localmente y se detuvo luego de la prueba. |

## Método reproducible de sólo lectura

Ejecutar desde PowerShell en el proyecto. El listado de herramientas muestra lo que está resolviendo la consola en ese momento. Los valores de capacidad y ocupación se vuelven a medir al ejecutar los comandos.

```powershell
Get-CimInstance Win32_OperatingSystem |
  Select-Object Caption,Version,OSArchitecture,TotalVisibleMemorySize,FreePhysicalMemory
Get-CimInstance Win32_Processor |
  Select-Object Name,NumberOfCores,NumberOfLogicalProcessors,VirtualizationFirmwareEnabled
Get-CimInstance Win32_VideoController | Select-Object Name
Get-Volume -DriveLetter G | Select-Object DriveType,FileSystem,HealthStatus,Size,SizeRemaining
Get-Command git,python,node,npm,java,javac,mvn,wsl,docker,podman -ErrorAction SilentlyContinue |
  Select-Object Name,Source,Version
wsl.exe --list --verbose
python -I -B -c "import platform,sqlite3,ssl;print(platform.python_version(),sqlite3.sqlite_version,ssl.OPENSSL_VERSION)"
Get-NetTCPConnection -State Listen -LocalPort 8765 -ErrorAction SilentlyContinue |
  Select-Object LocalAddress,LocalPort
```

## Huella y límites

Se midieron tamaños lógicos aproximados de 64,4 MiB en `.venv`, 97,7 MiB en `node_modules` y 295,9 MiB en `.local\browsers`. Esos valores excluyen cachés de paquetes, capturas, Git y archivos de misión. Una instalación de control en una ruta con espacios quedó en `.local\tmp\SOCL copia de control`, con unos 202 MiB, separada del código mantenido y sin base de misión. La revisión automática bloqueó su eliminación. Los datos de cada prueba de operación se crearon y cerraron en un directorio propio temporal.

No se habilitaron servicios permanentes, reglas de firewall, tareas programadas ni interfaces de radio. Los procesos del proyecto trabajan con rutas en G. La auditoría no instrumentó las escrituras internas de Windows ni de otros programas ya instalados. Las pruebas de navegador usaron un perfil descartable. No se inspeccionaron cuentas personales, historiales, redes de terceros ni infraestructura de empresas.

La [selección tecnológica](seleccion-tecnologica.md) documenta las fuentes, versiones contrastadas, estimaciones de requisitos y mediciones del propagador. Las conclusiones se limitan a esta estación y a la carga de una nave simulada.
