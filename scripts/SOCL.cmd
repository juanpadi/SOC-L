@echo off
setlocal EnableExtensions DisableDelayedExpansion
call "%~dp0entorno.cmd" instalar || goto error
if exist ".venv\Scripts\python.exe" (
    "%SOCL_PYTHON%" -I -B -S -c "import subprocess; subprocess.Popen([r'.venv\Scripts\python.exe','-B','-m','socl.campus.inicio'],creationflags=subprocess.CREATE_NO_WINDOW)" || goto error
    exit /b 0
)
"%SOCL_PYTHON%" -B -m socl.campus.inicio
if not errorlevel 1 exit /b 0
:error
echo SOC-L necesita Python 3.12 x64 desde 3.12.16. Consulta docs\publicacion\instalacion.md
if not defined SOCL_NO_PAUSA pause
exit /b 1
