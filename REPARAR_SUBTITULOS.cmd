@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
chcp 65001 >nul
set "PYTHONNOUSERSITE=1"
set "PYTHONUTF8=1"
set "PYTHONHOME="
set "PYTHONPATH="
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0reparar_subtitulos.ps1"
set "rc=%errorlevel%"
pause
exit /b %rc%
