@echo off
setlocal EnableExtensions DisableDelayedExpansion
call "%~dp0entorno.cmd" local || exit /b 1
".venv\Scripts\python.exe" -B -m socl.avanzado %*
exit /b %errorlevel%
