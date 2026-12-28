@echo off
setlocal DisableDelayedExpansion
set "MGS_PSX_PLAY=1"
set "MGS_PAL_ROLL=1"
if exist "%~dp0Mando12\ROLL.psx" set "MGS_PAL_ROLL=0"
set "MGS_PAL_RAIL=1"
if exist "%~dp0Mando12\RAIL.psx" set "MGS_PAL_RAIL=0"
set "MGS_PAL_AIM=1"
if exist "%~dp0Mando12\AIM.psx" set "MGS_PAL_AIM=0"
set "MOTOR_MIXTO=%~dp0Mando12\motor\mgs_snakes.exe"
if exist "%~dp0Mando12\integrado.txt" set "MOTOR_MIXTO=%~dp0Juego\mgs_snakes.exe"
if not exist "%MOTOR_MIXTO%" (echo Falta el motor del mando mixto. Ejecuta ACTUALIZAR_MANDO.cmd desde el paquete. & pause & exit /b 1)
echo Mando mixto. 1 = GameCube, 0 = PSX
echo Voltereta %MGS_PAL_ROLL%   Barandillas %MGS_PAL_RAIL%   Disparo en primera persona %MGS_PAL_AIM%
if not exist "%~dp0INSTALACION_OK.json" (echo Instalacion incompleta. & pause & exit /b 1)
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
set "R2_BOOT_DISC2="
set "R2_LAUNCHER="
set "R2_SYNC_TEST="
set "R2_RESTART_TEST="
set "MGS_DEMO_EXTERNAL="
set "MGS_DEMO_DIRECT=1"
set "MGS_DEMO_DIRECT_ID="
set "MGS_DEMO_DIRECT_REVIEW=1"
set "R2_STAGE="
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
