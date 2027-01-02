@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0.." || exit /b 1
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"
set "PYTHONPATH="
set "PYTHONHOME="
if not exist "INSTALACION_OK.json" (echo Usa la copia de la carpeta instalada. & pause & exit /b 1)
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; if(Get-Process mgs_snakes -ErrorAction SilentlyContinue){throw 'Cierra el juego.'}; $env:Path+=';'+$env:LOCALAPPDATA+'\Microsoft\WinGet\Links;'+$env:ProgramFiles+'\WinGet\Links'; $py=[IO.File]::ReadAllText((Resolve-Path -LiteralPath 'python.txt').Path); & $py -B -u '.\herramientas\material.py' update '.\DEMOS' '.'; exit $LASTEXITCODE"
set "rc=%errorlevel%"
pause
exit /b %rc%
