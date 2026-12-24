@echo off
setlocal
if not exist "%~dp0INSTALACION_OK.json" (echo Instalacion incompleta. & pause & exit /b 1)
cd /d "%~dp0Juego" || exit /b 1
set "MGS_RADIO_MAP=1"
set "MGS_NARRATIVE_TRACE="
set "MGS_PSX_CODEC_V4="
set "MGS_PSX_CODEC_V5="
set "MGS_PSX_CODEC_V6="
set "R2_MODS_DIR="
set "MGS_DEMO_EXTERNAL="
set "MGS_DEMO_DIRECT=1"
set "MGS_DEMO_DIRECT_ID="
set "MGS_DEMO_DIRECT_REVIEW=1"
mgs_snakes.exe
exit /b %errorlevel%
