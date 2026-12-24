@echo off
setlocal
cd /d "%~dp0"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0progreso.ps1" -Resume
set "rc=%errorlevel%"
if not "%rc%"=="0" echo Instalacion interrumpida. Revisa el mensaje anterior.
pause
exit /b %rc%
