@echo off
setlocal EnableExtensions DisableDelayedExpansion
call "%~dp0scripts\entorno.cmd" usar || goto error
".venv\Scripts\python.exe" -B -m austral.preview %*
if errorlevel 1 goto error
exit /b 0

:error
echo No se pudo iniciar la revision de Austral. Revisa los mensajes anteriores.
if not defined SOCL_NO_PAUSA pause
exit /b 1
