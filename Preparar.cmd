@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "PSModuleAnalysisCachePath=NUL"
set "PSModulePath=%SystemRoot%\System32\WindowsPowerShell\v1.0\Modules"
set "ps=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
set "politica="
set "modo="
if not "%~2"=="" goto uso
if "%~1"=="" goto preparar
for %%M in (academia esencial) do if /i "%~1"=="%%M" set "modo=%%M"
if not defined modo goto uso

:preparar
rem Conservar todas las directivas explicitas, incluidas las del proceso actual.
"%ps%" -NoLogo -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; if (@(Get-ExecutionPolicy -List | Where-Object { $_.ExecutionPolicy -eq 'Undefined' }).Count -eq 5) { exit 10 }"
if "%errorlevel%"=="10" set "politica=-ExecutionPolicy RemoteSigned"
"%ps%" -NoLogo -NoProfile %politica% -File "%~dp0scripts\preparar.ps1" %modo%
set "codigo=%errorlevel%"
if "%codigo%"=="11" goto asistente
if "%codigo%"=="0" goto fin
if "%codigo%"=="3" goto fin
echo Si Windows bloqueo el script por su origen o por directiva, consulta a administracion.
echo Tambien podes usar las versiones admitidas en PATH. Consulta docs\publicacion\instalacion.md.
goto fin

:asistente
call "%~dp0Asistente.cmd"
exit /b %errorlevel%

:uso
echo Uso: Preparar.cmd [academia ^| esencial]
set "codigo=2"
:fin
if not defined SOCL_NO_PAUSA pause
exit /b %codigo%
