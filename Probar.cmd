@echo off
setlocal EnableExtensions DisableDelayedExpansion
if not "%~2"=="" goto uso
if not "%~1"=="" if /i not "%~1"=="navegador" if /i not "%~1"=="etapa2" if /i not "%~1"=="etapa3" if /i not "%~1"=="etapa4" goto uso
set "MODO=local"
if /i "%~1"=="navegador" set "MODO=usar"
call "%~dp0scripts\entorno.cmd" %MODO% || goto error
"%SOCL_PYTHON%" -I -B -S -X utf8 scripts\requisitos.py --node || goto error
".venv\Scripts\python.exe" -B -m unittest discover -s tests -v || goto error
if /i "%~1"=="navegador" (
    if not exist "node_modules\playwright\cli.js" call Instalar.cmd interno || goto error
    ".venv\Scripts\python.exe" -B -c "import subprocess; from scripts.requisitos import checked_node; subprocess.run([checked_node(),'node_modules/playwright/cli.js','install','chromium','--only-shell'],check=True)" || goto error
    ".venv\Scripts\python.exe" -B scripts\browser_test.py || goto error
)
if /i "%~1"=="etapa4" (
    ".venv\Scripts\python.exe" -B scripts\probar_etapa3.py || goto error
    ".venv\Scripts\python.exe" -B -m integraciones.laboratorio.aceptacion || goto error
    goto ambos
)
if /i "%~1"=="etapa3" (
    ".venv\Scripts\python.exe" -B scripts\probar_etapa3.py || goto error
)
if /i "%~1"=="etapa2" goto ambos
if /i "%~1"=="etapa3" goto ambos
goto fin

:ambos
(
    ".venv\Scripts\python.exe" -B scripts\medir_segmento.py || goto error
    echo Validando Meridiano en los modos clasico y modular sin descargas.
    if not exist "node_modules\playwright\cli.js" goto error
    ".venv\Scripts\python.exe" -B scripts\browser_test.py || goto error
    ".venv\Scripts\python.exe" -B scripts\browser_test.py --modular || goto error
)
:fin
echo Pruebas completadas.
exit /b 0

:uso
echo Uso: Probar.cmd [navegador ^| etapa2 ^| etapa3 ^| etapa4]
:error
echo Fallo la verificacion de SOC-L. Revisa los mensajes anteriores.
if not defined SOCL_NO_PAUSA pause
exit /b 1
