@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0.." || exit /b 1
if /i "%~1"=="--plan" goto plan
if not "%~1"=="" exit /b 2
call ".\Asistente.cmd"
exit /b %errorlevel%

:plan
call scripts\motores.cmd || exit /b 1
"%SOCL_PYTHON%" -I -B -S -X utf8 scripts\aprovisionar.py --plan
exit /b %errorlevel%
