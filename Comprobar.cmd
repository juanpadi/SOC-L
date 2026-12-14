@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
set "modo=resumen"
if "%~1"=="" goto comprobar
for %%M in (academia instalar esencial --json) do if /I "%~1"=="%%M" set "modo=%%M"
if /I "%modo%"=="resumen" (
    echo Uso: Comprobar.cmd [academia ^| instalar ^| esencial ^| --json]
    exit /b 2
)
:comprobar
set "codigo=1"
call scripts\motores.cmd || goto fin
"%SOCL_PYTHON%" -I -B -S -X utf8 scripts\requisitos.py %modo%
set "codigo=%errorlevel%"
:fin
if /I "%modo%"=="resumen" if not defined SOCL_NO_PAUSA pause
exit /b %codigo%
