@echo off
setlocal EnableExtensions DisableDelayedExpansion
echo SOC-L   /   Instalacion de Essential
call "%~dp0Comprobar.cmd" instalar || goto error
call "%~dp0scripts\entorno.cmd" instalar || goto error
echo.
echo Comienza la preparacion local. Las descargas pueden tardar.
"%SOCL_PYTHON%" -I -B -S -X utf8 scripts\instalador.py || goto error
echo.
echo Essential instalado. Cerra la portada anterior y abri SOC-L.cmd.
if /i not "%~1"=="interno" if not defined SOCL_NO_PAUSA pause
exit /b 0

:error
echo Instalacion incompleta. Consulta docs\publicacion\instalacion.md.
if /i not "%~1"=="interno" if not defined SOCL_NO_PAUSA pause
exit /b 1
