@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Rebuild PAL 13.6 RC5 - Luces 03.1
set "MGS_GRAPHICS=2"
set "MGS_GEOMETRY=0"
set "MGS_MATERIALS=1"
set "R2_CACHE_DIR="
if /I not "%~1"=="registro" set "R2_LOG_DIR="
echo Rebuild PAL 13.6 RC5  /  Luces 03.1  /  F3 efectos  /  F4 recargar
set "MGS_PSX_PLAY=1"
set "MGS_PAL_ROLL=1"
if exist "%~dp0Mando12\ROLL.psx" set "MGS_PAL_ROLL=0"
set "MGS_PAL_RAIL=1"
if exist "%~dp0Mando12\RAIL.psx" set "MGS_PAL_RAIL=0"
set "MGS_PAL_AIM=1"
if exist "%~dp0Mando12\AIM.psx" set "MGS_PAL_AIM=0"
set "MOTOR_MIXTO=%~dp0Juego\mgs_snakes.exe"
if not exist "%MOTOR_MIXTO%" (echo Falta el motor del mando mixto. Revisa el registro de la instalacion. & pause & exit /b 1)
echo Mando mixto. 1 = GameCube, 0 = PSX
echo Voltereta %MGS_PAL_ROLL%   Barandillas %MGS_PAL_RAIL%   Disparo en primera persona %MGS_PAL_AIM%
if not exist "%~dp0INSTALACION_OK.json" (echo Instalacion incompleta. & pause & exit /b 1)
set "RB_ROOT=%~dp0"
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $m=Get-Content -Raw -LiteralPath (Join-Path $env:RB_ROOT 'INSTALACION_OK.json') -Encoding UTF8 | ConvertFrom-Json; if ($m.edicion -ne 13 -or $m.build -ne 10 -or $m.graficos -ne 'luces-03.1' -or $m.pal_hz -ne 60 -or $m.recomp -ne 'v1.2.0' -or (Get-FileHash -LiteralPath (Join-Path $env:RB_ROOT 'Juego\mgs_snakes.exe') -Algorithm SHA256).Hash -ne $m.exe) {exit 1}"
if errorlevel 1 (
 echo No se pudo verificar el motor castellano de Rebuild PAL 13 para Recomp 1.2.0.
 echo Restaura la copia completa de esta instalacion o recompila en otra carpeta.
 echo Conserva DEMOS y Juego\user. No sustituyas el ejecutable por el oficial.
 pause
 exit /b 1
)
cd /d "%~dp0Juego" || exit /b 1
set "MGS_RADIO_MAP=1"
set "MGS_NARRATIVE_TRACE="
if /I "%~1"=="registro" set "MGS_NARRATIVE_TRACE=1"
set "MGS_PSX_CODEC_V4="
set "MGS_PSX_CODEC_V5="
set "MGS_PSX_CODEC_V6="
set "R2_MODS_DIR="
set "R2_CARD_A="
set "R2_NO_CARD="
set "R2_STATE_DIR="
set "R2_STATE_SCRIPT="
set "R2_SET="
set "R2_AUDIO_CHANNELS="
set "R2_BOOT_DISC2="
set "R2_GIVE_WEAPON="
set "R2_LAUNCHER="
set "R2_SYNC_TEST="
set "R2_RESTART_TEST="
set "MGS_DEMO_EXTERNAL="
set "MGS_DEMO_DIRECT=1"
set "MGS_DEMO_DIRECT_ID="
set "MGS_DEMO_DIRECT_REVIEW=1"
set "R2_STAGE="
set "R2_RECORD="
set "R2_GROUPS="
set "R2_LOADMODE="
set "R2_INPUT="
set "R2_BACKGROUND="
set "R2_HEADLESS="
set "MGS_PSX_PLAYER="
for %%F in (ffplay.exe) do set "MGS_PSX_PLAYER=%%~$PATH:F"
if not defined MGS_PSX_PLAYER if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\ffplay.exe" set "MGS_PSX_PLAYER=%LOCALAPPDATA%\Microsoft\WinGet\Links\ffplay.exe"
if not defined MGS_PSX_PLAYER if exist "%ProgramFiles%\WinGet\Links\ffplay.exe" set "MGS_PSX_PLAYER=%ProgramFiles%\WinGet\Links\ffplay.exe"
if not defined MGS_PSX_PLAYER echo No se encuentra FFplay. Los videos se reproduciran con GameCube.
"%MOTOR_MIXTO%" --play --data "%~dp0Juego\user"
exit /b %errorlevel%
