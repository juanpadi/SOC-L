@echo off
setlocal EnableExtensions DisableDelayedExpansion
call "%~dp0scripts\entorno.cmd" local || goto error
if "%~1"=="" (
    echo Cuando la consola confirme el inicio, abri http://127.0.0.1:8765/
    echo Para detener el servicio local, usa Ctrl+C en esta ventana.
)
".venv\Scripts\python.exe" -B -m socl %*
if errorlevel 1 goto error
exit /b 0

:error
echo No se pudo completar la operacion. Revisa los mensajes anteriores.
if not defined SOCL_NO_PAUSA pause
exit /b 1
