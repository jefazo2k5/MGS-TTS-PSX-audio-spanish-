@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0.." || exit /b 1
if not exist "INSTALACION_OK.json" (echo Usa la copia de herramientas en la carpeta instalada. & pause & exit /b 1)
if not exist "python.txt" (echo Falta python.txt de la instalacion. & pause & exit /b 1)
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; if(Get-Process mgs_snakes -ErrorAction SilentlyContinue){throw 'Cierra el juego.'}; $py=[IO.File]::ReadAllText((Resolve-Path -LiteralPath 'python.txt').Path).Trim(); if(!(Test-Path -LiteralPath $py -PathType Leaf)){throw 'No se encuentra el Python instalado.'}; & $py -I -B -u -X utf8 '.\herramientas\comprobar_camara.py'; exit $LASTEXITCODE"
set "rc=%errorlevel%"
pause
exit /b %rc%
