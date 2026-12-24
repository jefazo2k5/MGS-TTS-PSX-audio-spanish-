@echo off
setlocal
cd /d "%~dp0"
if not exist "INSTALACION_OK.json" (echo Usa la copia de la carpeta instalada. & pause & exit /b 1)
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; if(Get-Process mgs_snakes -ErrorAction SilentlyContinue){throw 'Cierra el juego.'}; $py=[IO.File]::ReadAllText((Resolve-Path -LiteralPath 'python.txt').Path); & $py -B -u '.\herramientas\material.py' update '.\DEMOS' '.'; exit $LASTEXITCODE"
set "rc=%errorlevel%"
pause
exit /b %rc%
