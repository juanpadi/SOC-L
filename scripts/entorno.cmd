@echo off
rem Se llama dentro del SETLOCAL del lanzador. No cambia el perfil de Windows.
if /i not "%~1"=="instalar" if /i not "%~1"=="usar" if /i not "%~1"=="local" (
    echo Ejecuta Iniciar.cmd, Instalar.cmd o Probar.cmd desde la raiz del proyecto.
    exit /b 1
)
if "%~d0"=="" exit /b 1
set "SOCL_DRIVE=%~d0"
if not "%SOCL_DRIVE:~1%"==":" exit /b 1
cd /d "%~dp0.." || exit /b 1
call scripts\motores.cmd verificar || exit /b 1
set "SOCL_LOCAL=%CD%\.local"
set "TEMP=%SOCL_LOCAL%\tmp"
set "TMP=%TEMP%"
set "TMPDIR=%TEMP%"
set "USERPROFILE=%SOCL_LOCAL%\profile"
set "HOME=%USERPROFILE%"
set "APPDATA=%USERPROFILE%\Roaming"
set "LOCALAPPDATA=%USERPROFILE%\Local"
set "XDG_CACHE_HOME=%SOCL_LOCAL%\cache"
set "XDG_CONFIG_HOME=%SOCL_LOCAL%\config"
set "PIP_CACHE_DIR=%SOCL_LOCAL%\pip"
set "PIP_CONFIG_FILE=NUL"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "PIP_NO_INPUT=1"
set "PIP_USER=0"
set "PIP_TARGET="
set "PIP_PREFIX="
set "PIP_ROOT="
set "PIP_LOG="
set "PYTHONHOME="
set "PYTHONPATH=%CD%"
set "PYTHONNOUSERSITE=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONUTF8=1"
set "OPENBLAS_NUM_THREADS=1"
set "OMP_NUM_THREADS=1"
set "MKL_NUM_THREADS=1"
set "npm_config_cache=%SOCL_LOCAL%\npm"
set "npm_config_global=false"
set "npm_config_update_notifier=false"
set "NODE_DISABLE_COMPILE_CACHE=1"
set "PLAYWRIGHT_BROWSERS_PATH=%SOCL_LOCAL%\browsers"
for %%D in ("%TEMP%" "%APPDATA%" "%LOCALAPPDATA%") do (
    if not exist "%%~D\" mkdir "%%~D" || exit /b 1
)
if /i "%~1"=="instalar" exit /b 0

rem El arranque habitual es local, incluso cuando no hay acceso a Internet.
if not exist ".venv\Scripts\python.exe" goto instalar
for %%F in (
    openmct\dist\openmct.js
    openmct\dist\espressoTheme.css
    world-atlas\countries-110m.json
    topojson-client\dist\topojson-client.min.js
    lucide\dist\umd\lucide.min.js
    @fontsource-variable\inter\files\inter-latin-wght-normal.woff2
    @fontsource\ibm-plex-mono\files\ibm-plex-mono-latin-500-normal.woff2
) do if not exist "node_modules\%%F" goto instalar
".venv\Scripts\python.exe" -I -B -c "from importlib.resources import files; import argon2, jwt, cryptography, flask, waitress, skyfield.api, sgp4.api; assert (files('skyfield_data') / 'data' / 'de421.bsp').is_file()" >nul 2>&1
if not errorlevel 1 exit /b 0

:instalar
if /i "%~1"=="local" (
    echo Faltan dependencias en la unidad del proyecto. Este modo no descarga ni instala componentes.
    exit /b 1
)
echo Faltan dependencias locales. Iniciando la instalacion en la carpeta del proyecto.
call Instalar.cmd interno
exit /b %errorlevel%
