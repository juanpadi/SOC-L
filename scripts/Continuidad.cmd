@echo off
setlocal EnableExtensions DisableDelayedExpansion
call "%~dp0entorno.cmd" local || exit /b 1
".venv\Scripts\python.exe" -B -m integraciones.continuidad %*
exit /b %errorlevel%
