@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0actualizar_mando.ps1"
set "rc=%errorlevel%"
if not "%rc%"=="0" echo Actualizacion interrumpida. Revisa el mensaje anterior.
pause
exit /b %rc%
