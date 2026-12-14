@echo off
setlocal EnableExtensions DisableDelayedExpansion
rem Solo establece rutas en la unidad del proyecto. No llama al instalador.
call "%~dp0scripts\entorno.cmd" instalar || exit /b 1
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -I -B scripts\distribuir.py
) else (
    "%SOCL_PYTHON%" -I -B scripts\distribuir.py
)
exit /b %errorlevel%
