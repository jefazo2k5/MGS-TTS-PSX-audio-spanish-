@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Metal Gear Solid - Rebuild PAL
pushd "%~dp0" || exit /b 1
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0Datos\setup.ps1" -Resume %*
set "rc=%errorlevel%"
popd
if not "%rc%"=="0" echo Instalacion interrumpida. Revisa el mensaje anterior.
if not "%rc%"=="0" if "%~1"=="" pause
exit /b %rc%
