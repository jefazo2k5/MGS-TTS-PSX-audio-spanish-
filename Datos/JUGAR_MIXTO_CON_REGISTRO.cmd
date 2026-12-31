@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"
set "PYTHONPATH="
set "PYTHONHOME="
if not exist "INSTALACION_OK.json" (echo Usa el lanzador de la carpeta instalada. & pause & exit /b 1)
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; if(Get-Process mgs_snakes -ErrorAction SilentlyContinue){throw 'Cierra el juego.'}; $py=[IO.File]::ReadAllText((Resolve-Path -LiteralPath 'python.txt').Path); & $py -B '.\herramientas\registro.py' --mixto; exit $LASTEXITCODE"
set "rc=%errorlevel%"
pause
exit /b %rc%
