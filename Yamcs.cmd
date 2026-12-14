@echo off
setlocal EnableExtensions DisableDelayedExpansion
call "%~dp0scripts\entorno.cmd" local || goto error
".venv\Scripts\python.exe" -B -m integraciones.yamcs.ensayo %*
if errorlevel 1 goto error
exit /b 0

:error
echo Revisa docs\etapa3\yamcs.md y las herramientas locales del proyecto.
if not defined SOCL_NO_PAUSA pause
exit /b 1
