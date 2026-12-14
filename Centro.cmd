@echo off
setlocal EnableExtensions DisableDelayedExpansion
call "%~dp0scripts\entorno.cmd" local || exit /b 1
".venv\Scripts\python.exe" -B -m integraciones.laboratorio %*
if errorlevel 1 goto error
exit /b 0
:error
echo Revisa docs\etapa4\README.md y el diagnostico local.
if not defined SOCL_NO_PAUSA pause
exit /b 1
