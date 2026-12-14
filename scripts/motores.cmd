@echo off
rem Solo el proceso del lanzador. No descargar ni cambiar el PATH del equipo.
cd /d "%~dp0.." || exit /b 1
set "NoDefaultCurrentDirectoryInExePath=1"
set "NODE_OPTIONS="
set "NODE_PATH="
set "NODE_DISABLE_COMPILE_CACHE=1"
set "SOCL_PYTHON="
for %%I in (python.exe) do set "SOCL_PYTHON=%%~$PATH:I"
if exist ".local\herramientas\python\" (
    set "SOCL_PYTHON=%CD%\.local\herramientas\python\python.exe"
    set "PATH=%CD%\.local\herramientas\python;%PATH%"
)
if exist ".local\herramientas\node\" set "PATH=%CD%\.local\herramientas\node;%PATH%"
if not defined SOCL_PYTHON goto falta
if not exist "%SOCL_PYTHON%" goto falta
if /i "%~1"=="verificar" (
    "%SOCL_PYTHON%" -I -B -S -X utf8 scripts\requisitos.py --arranque || exit /b 1
)
exit /b 0
:falta
echo Falta Python. Abri Preparar.cmd y elegi Academia o Essential.
exit /b 1
