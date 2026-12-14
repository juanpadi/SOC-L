@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
set "SOCL_NO_PAUSA=1"
set "NoDefaultCurrentDirectoryInExePath=1"
echo SOC-L Austral / Asistente de instalacion
echo Se comprueba Python y, si falta, se descarga en la carpeta de SOC-L.
call ".\Preparar.cmd" academia || goto error
call ".\scripts\entorno.cmd" instalar || goto error
"%SOCL_PYTHON%" -I -B -S -X utf8 scripts\asistente.py
if "%errorlevel%"=="21" goto centro
if "%errorlevel%"=="22" goto directorio
if errorlevel 1 goto error
exit /b 0

:centro
set "perfil=--centro"
goto continuar
:directorio
set "perfil=--directorio"
:continuar
call ".\scripts\entorno.cmd" local || goto error
".venv\Scripts\python.exe" -B -X utf8 -m scripts.asistente %perfil%
if errorlevel 1 goto error
exit /b 0
:error
echo No se completo la preparacion. Revisa docs\publicacion\instalacion.md.
pause
exit /b 1
