@echo off
setlocal EnableExtensions DisableDelayedExpansion
rem Solo configura las rutas de trabajo. Este ensayo no descarga ni instala paquetes.
call "%~dp0scripts\entorno.cmd" instalar || goto error
"%SOCL_PYTHON%" -I -B -S -X utf8 scripts\requisitos.py --node || goto error
if not exist ".venv\Scripts\python.exe" goto faltan
if not exist "node_modules\playwright\cli.js" goto faltan
".venv\Scripts\python.exe" -B -m austral.probar %*
if errorlevel 1 goto error
exit /b 0

:faltan
echo Faltan dependencias. Prepara primero SOC-L y Chromium con Probar.cmd navegador.
:error
echo No se pudo completar la prueba de Austral.
if not defined SOCL_NO_PAUSA pause
exit /b 1
