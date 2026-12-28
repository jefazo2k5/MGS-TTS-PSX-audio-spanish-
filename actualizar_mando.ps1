param()
# Windows PowerShell 5.1, x64. No global execution policy changes.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.Application]::EnableVisualStyles()
if (![Environment]::Is64BitProcess -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { throw 'Usa Windows x64.' }
function Select-Disc([string]$title,[string]$filter) {
    $dialog = New-Object System.Windows.Forms.OpenFileDialog
    $dialog.Title = $title
    $dialog.Filter = $filter
    $dialog.RestoreDirectory = $true
    if ($dialog.ShowDialog() -ne 'OK') {throw 'Seleccion cancelada.'}
    return $dialog.FileName
}
function Select-Folder([string]$title) {
    $dialog = New-Object System.Windows.Forms.FolderBrowserDialog
    $dialog.Description = $title
    if ($dialog.ShowDialog() -ne 'OK') {throw 'Seleccion cancelada.'}
    return $dialog.SelectedPath
}
function Assert-Exit([string]$step) {
    if ($LASTEXITCODE -ne 0) {throw "$step fallo con codigo $LASTEXITCODE"}
}
function Find-VS {
    $finder = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
    if (Test-Path -LiteralPath $finder) {& $finder -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath}
}
if (Get-Process mgs_snakes -ErrorAction SilentlyContinue) {throw 'Cierra el juego antes de actualizar.'}
$launcher=Select-Disc 'Elige JUGAR.cmd de la instalacion PAL 9, 10 u 11' 'Lanzador de la instalacion|JUGAR.cmd'
$base=Split-Path -LiteralPath $launcher
if (!(Test-Path -LiteralPath "$base\INSTALACION_OK.json")) {throw 'Elige el lanzador instalado, no el del paquete de fuentes.'}
if (Test-Path -LiteralPath "$base\Mando12") {throw 'Esta instalacion ya tiene la opcion. Abre JUGAR_MIXTO.cmd.'}
$meta=Get-Content -Raw -LiteralPath "$base\INSTALACION_OK.json" -Encoding UTF8 | ConvertFrom-Json
if (($meta.edicion -notin @(9,10,11)) -or ($meta.pal_hz -ne 50)) {throw 'Se requiere una instalacion PAL 9, 10 u 11.'}
$python=[IO.File]::ReadAllText("$base\python.txt").Trim()
if (!(Test-Path -LiteralPath $python -PathType Leaf)) {throw 'No se encuentra el Python de la instalacion. Revisa python.txt.'}
$dvd1=$null
foreach ($line in [IO.File]::ReadAllLines("$base\Juego\user\settings.ini")) {
    if ($line -match '^\s*disc_path\s*=\s*(.*?)\s*$') {
        $dvd1=$Matches[1].Trim('"')
        if ($dvd1 -and ![IO.Path]::IsPathRooted($dvd1)) {$dvd1=Join-Path "$base\Juego" $dvd1}
        break
    }
}
if (!$dvd1 -or !(Test-Path -LiteralPath $dvd1 -PathType Leaf)) {
    $dvd1=Select-Disc 'Elige el DVD 1 PAL usado por tu instalacion' 'GameCube GGSPA4 PAL rev. 0|*.iso;*.gcm'
}
$parent=Split-Path -Parent $base
$vs=Find-VS
if (!$vs) {throw 'No se encuentran las herramientas de Visual Studio C++ de la instalacion anterior.'}
$clang=Join-Path $vs 'VC\Tools\Llvm\x64\bin\clang-cl.exe'
if (!(Test-Path -LiteralPath $clang)) {$clang="$env:ProgramFiles\LLVM\bin\clang-cl.exe"}
if (!(Test-Path -LiteralPath $clang)) {throw 'No se encuentra el compilador clang-cl.exe.'}
foreach ($cmd in @('git.exe','cmake.exe','ninja.exe')) {
    if (!(Get-Command $cmd -ErrorAction SilentlyContinue)) {throw "Falta $cmd en el PATH de Windows."}
}
Write-Host "Instalacion anterior: $base"
Write-Host "DVD 1: $dvd1"
Write-Host 'Se descargara el codigo de la recompilacion v1.1.3 y se compilara un segundo motor. No se modifican las voces, los discos ni el ejecutable anterior.'
$env:PYTHONNOUSERSITE='1'
$env:PYTHONHOME=''
$env:PYTHONPATH=''
$work=Join-Path $parent ('mando-build-'+[guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $work | Out-Null
Start-Transcript -LiteralPath (Join-Path $work 'instalacion.log') | Out-Null
try {
    $clock=[Diagnostics.Stopwatch]::StartNew()
    $phase=[Diagnostics.Stopwatch]::StartNew()
    function End-Phase([string]$name) {
        Write-Host ("TIEMPO {0} {1:N1} s | acumulado {2:N1} s" -f $name,$phase.Elapsed.TotalSeconds,$clock.Elapsed.TotalSeconds)
        $phase.Restart()
    }
    $cores=[Environment]::ProcessorCount
    $jobs=4
    try {
        $freeGB=(Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).FreePhysicalMemory / 1MB
        $jobs=[int][Math]::Max(1.0,[Math]::Min(12.0,[Math]::Min([Math]::Ceiling($cores/2.0),[Math]::Floor(($freeGB-3)/2.0))))
    } catch { $jobs=[Math]::Min(4,$cores) }
    if ($env:RB_JOBS -match '^([1-9]|1[0-2])$') { $jobs=[int]$env:RB_JOBS }
    $env:RB_AUDIO_WORKERS=[string][Math]::Min(6,$jobs)
    Write-Host "CPU logicas $cores | tareas de compilacion $jobs | audio $env:RB_AUDIO_WORKERS"
    Write-Host "Directorio privado: $work"
    $env:PYTHONUTF8='1'
    $env:PYTHONNOUSERSITE='1'
    $env:PYTHONPATH=''
    $env:PYTHONHOME=''
    $src=Join-Path $work 'src'
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'conversion') -Destination (Join-Path $work 'conversion') -Recurse
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'src') -Destination $src -Recurse
    End-Phase 'Preparacion'
    Write-Host '[1/3] Verificando la instalacion anterior y el DVD 1'
    & $python -B -X utf8 "$src\mixto.py" preparar $base $work $dvd1
    Assert-Exit 'Preparacion del mando'
    $repo=Join-Path $work 'engine'
    $build=Join-Path $work 'build'
    Write-Host '[2/3] Preparando el motor PAL'
    & git.exe -c core.autocrlf=false clone --depth 1 --branch v1.1.3 https://github.com/gminustwo/mgs-snakes.git $repo
    Assert-Exit 'Git clone'
    $commit=(& git.exe -C $repo rev-parse HEAD)
    if ($commit -ne 'f8279fa0a6cd63f96a14bbb3ed01b22270a5ba48') {throw 'Commit inesperado en el tag. Compilacion cancelada.'}
    & git.exe -C $repo -c core.longpaths=true submodule update --init --recursive --jobs 4
    Assert-Exit 'Submodulos'
    $vc=Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat'
    cmd.exe /d /c "`"$vc`" >nul && set" | ForEach-Object {
        if ($_ -match '^([^=]+)=(.*)$') {Set-Item -LiteralPath "env:$($Matches[1])" -Value $Matches[2]}
    }
    Assert-Exit 'Entorno C++'
    Push-Location -LiteralPath $work
    try {
        & $python -B "$src\port_s25.py" --repo $repo
        Assert-Exit 'Integracion'
        $tool=Join-Path $repo 'tools\build.ps1'
        $bs=[IO.File]::ReadAllText($tool).Replace('(Resolve-Path $Disc).Path','(Resolve-Path -LiteralPath $Disc).Path')
        [IO.File]::WriteAllText($tool,$bs,[Text.UTF8Encoding]::new($false))
        End-Phase 'Recursos locales'
        Write-Host '[3/3] Compilando para PAL 50 Hz'
        $env:CMAKE_BUILD_PARALLEL_LEVEL=[string]$jobs
        $zdir=Join-Path $build '_deps\zlib-build'
        $originalPath=$env:Path
        $env:Path="$zdir;$originalPath" 
        try {
            $compileArgs=@("-DR2_GEN_JOBS=$jobs",'-DR2_RELEASE=OFF',"-DMGS_PYTHON:FILEPATH=$python","-DMGS_REGLAS:FILEPATH=$src\jugabilidad.py")
            if ($env:MGS_PSX_CPU -eq 'compatible') { $compileArgs += '-DR2_ARCH=' }
            & $tool -Disc $dvd1 -BuildDir $build -Configure -Target mgs_snakes -Config Release -ClangCl $clang -CMakeArgs $compileArgs
            Assert-Exit 'Compilacion'
        } catch {
            if (!(Test-Path -LiteralPath "$build\mgsrecomp.exe")) {throw}
            & $python -B "$src\recuperar_generador_s25.py" --repo $repo --build $build --disc $dvd1 --startup-only
            Assert-Exit 'Comprobacion del generador'
            & $tool -BuildDir $build -Target mgs_snakes -Config Release -ClangCl $clang
            Assert-Exit 'Reintento de compilacion'
        } finally { $env:Path=$originalPath }
        if ((Test-Path -LiteralPath "$zdir\zlib1.dll") -and !(Test-Path -LiteralPath "$build\zlib1.dll")) {
            Copy-Item -LiteralPath "$zdir\zlib1.dll" -Destination $build
        }
        End-Phase 'Compilacion'
        if (Get-Process mgs_snakes -ErrorAction SilentlyContinue) {throw 'Cierra el juego antes de instalar los nuevos lanzadores.'}
        & $python -B -X utf8 "$src\mixto.py" publicar $base $work $PSScriptRoot
        Assert-Exit 'Instalacion del segundo motor'
    } finally {Pop-Location}
    Write-Host "Mando listo: $base\JUGAR_MIXTO.cmd" -ForegroundColor Green
    Write-Host 'Puedes cambiar las tres opciones por separado en OPCIONES_MANDO.cmd'
    Write-Host "Tras probarlo puedes eliminar solo la carpeta de compilacion $work"
} finally {Stop-Transcript | Out-Null}
