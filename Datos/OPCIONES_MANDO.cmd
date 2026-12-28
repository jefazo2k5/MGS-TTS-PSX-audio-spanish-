@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
if not exist "INSTALACION_OK.json" (echo Abre este menu desde la carpeta instalada junto a JUGAR.cmd. & pause & exit /b 1)
if not exist "Mando12\integrado.txt" if not exist "Mando12\motor\mgs_snakes.exe" (echo Primero instala el mando mixto. & pause & exit /b 1)
:menu
cls
set "roll=GameCube"
set "rail=GameCube"
set "aim=GameCube"
if exist "Mando12\ROLL.psx" set "roll=PSX"
if exist "Mando12\RAIL.psx" set "rail=PSX"
if exist "Mando12\AIM.psx" set "aim=PSX"
echo.
echo    MGS  /  MANDO MIXTO
echo.
echo    1    Voltereta al correr        %roll%
echo    2    Agarre de barandillas     %rail%
echo    3    Disparo al apuntar        %aim%
echo.
echo    GameCube habilita la accion. PSX conserva el filtro.
echo    Los cambios se guardan al pulsar cada numero.
echo    Solo afectan a JUGAR_MIXTO.cmd en el siguiente inicio.
echo.
echo    J    Jugar con estas opciones
echo    S    Salir
echo.
choice /C 123JS /N /M "   Elige 1, 2, 3, J o S   "
if errorlevel 6 exit /b 1
if errorlevel 5 exit /b 0
if errorlevel 4 goto jugar
if errorlevel 3 goto aim
if errorlevel 2 goto rail
if errorlevel 1 goto roll
exit /b 1
:aim
set "flag=AIM"
goto cambio
:rail
set "flag=RAIL"
goto cambio
:roll
set "flag=ROLL"
:cambio
if exist "Mando12\%flag%.psx" goto encender
> "Mando12\%flag%.psx" echo PSX
if not exist "Mando12\%flag%.psx" goto error
goto menu
:encender
del /q "Mando12\%flag%.psx"
if exist "Mando12\%flag%.psx" goto error
goto menu
:error
echo No se pudo guardar la opcion. Comprueba los permisos de la carpeta.
pause
goto menu
:jugar
JUGAR_MIXTO.cmd
