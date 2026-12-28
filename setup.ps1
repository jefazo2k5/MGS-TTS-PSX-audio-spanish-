param([switch]$Resume)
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
function Refresh-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User') + ";$env:LOCALAPPDATA\Microsoft\WinGet\Links;$env:ProgramFiles\WinGet\Links"
}
function Find-Python {
    foreach ($candidate in @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe","$env:ProgramFiles\Python312\python.exe") + @(Get-Command python.exe -All -ErrorAction SilentlyContinue | ForEach-Object {$_.Source})) {
        if ($candidate -and $candidate -notmatch 'WindowsApps' -and (Test-Path -LiteralPath $candidate)) {
            & $candidate -I -c 'import struct,sys;sys.exit(0 if sys.version_info>=(3,10) and struct.calcsize(chr(80))==8 else 1)'
            if ($LASTEXITCODE -eq 0) {return $candidate}
        }
    }
}
function Install-Tool([string]$id,[string]$override='') {
    if (!(Get-Command winget.exe -ErrorAction SilentlyContinue)) {
        try {
            Add-AppxPackage -RegisterByFamilyName -MainPackage Microsoft.DesktopAppInstaller_8wekyb3d8bbwe -ErrorAction Stop
        } catch {Write-Host 'WinGet no registrado. Comprobando disponibilidad.'}
        if (!(Get-Command winget.exe -ErrorAction SilentlyContinue)) {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Install-PackageProvider -Name NuGet -Scope CurrentUser -Force | Out-Null
            Install-Module -Name Microsoft.WinGet.Client -Scope CurrentUser -Repository PSGallery -Force | Out-Null
            Import-Module Microsoft.WinGet.Client
            Repair-WinGetPackageManager
            Refresh-Path
        }
        if (!(Get-Command winget.exe -ErrorAction SilentlyContinue)) {throw 'No se pudo preparar WinGet. Actualiza Instalador de aplicaciones en Microsoft Store.'}
    }
    $options = @('install','--id',$id,'--exact','--source','winget','--accept-source-agreements','--accept-package-agreements','--disable-interactivity')
    if ($override) {$options += @('--override',$override)} else {$options += '--silent'}
    & winget.exe @options
    Assert-Exit $id
    Refresh-Path
}
function Find-VS {
    $finder = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
    if (Test-Path -LiteralPath $finder) {& $finder -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath}
}
$psFilter = 'PSX ES|*.iso;*.bin;*.cue'
$gcFilter = 'GameCube GGSPA4 PAL rev. 0|*.iso;*.gcm'
$env:RB_PREVIOUS=$null
if ($Resume) {
    $old=Select-Folder 'Selecciona la carpeta rb-XXXXXXXX del intento anterior'
    $prev=Join-Path $old 'local'
    $hasAudio=(Test-Path -LiteralPath "$prev\Juego\user\psx_audio" -PathType Container) -or (Test-Path -LiteralPath "$prev\WAV" -PathType Container)
    if (!$hasAudio -or (Test-Path -LiteralPath "$prev\INSTALACION_OK.json")) {throw 'No se encuentra una cache WAV de instalacion interrumpida. Usa INSTALAR.cmd.'}
    $env:RB_PREVIOUS=$prev
}
$cd1 = Select-Disc '1/4 - PSX castellano CD 1 - BIN/CUE 2352 para video' $psFilter
$cd2 = Select-Disc '2/4 - PSX castellano CD 2 - BIN/CUE 2352 para video' $psFilter
$dvd1 = Select-Disc '3/4 - GameCube PAL DVD 1' $gcFilter
$dvd2 = Select-Disc '4/4 - GameCube PAL DVD 2' $gcFilter
if (!$env:MGS_PSX_TARJETA) {
    $manual=[Windows.Forms.MessageBox]::Show("Exigir que lleves equipada la tarjeta de nivel al acercarte a las puertas adaptadas, como en PSX? Elige No para conservar el acceso automatico de GameCube.",'Jugabilidad PSX | Puertas','YesNo','Question',[Windows.Forms.MessageBoxDefaultButton]::Button1)
    if ($manual -eq 'Yes') { $env:MGS_PSX_TARJETA='1' } else { $env:MGS_PSX_TARJETA='0' }
}
if ($env:MGS_PSX_TARJETA -notin @('0','1')) { throw 'MGS_PSX_TARJETA debe ser 0 o 1' }
if (!$env:MGS_PSX_VR) {
    $vr=[Windows.Forms.MessageBox]::Show("Usar una tarjeta de memoria PSX para comprobar si hay una partida de entrenamiento VR? Solo afecta a una variante de la llamada del helipuerto. La tarjeta se lee en este PC. Si no usabas VR elige No.",'Historia PSX | Memoria','YesNo','Question',[Windows.Forms.MessageBoxDefaultButton]::Button2)
    if ($vr -eq 'Yes') {
        $env:MGS_PSX_VR=Select-Disc 'Tarjeta PSX sin cabecera (128 KiB)' 'Memoria PSX|*.mcr;*.mcd'
    } else { $env:MGS_PSX_VR='0' }
}
$mode=[Windows.Forms.MessageBox]::Show("Conservar las pistas STREAM que difieren de la referencia en cada DVD? SI (recomendado para ISO parcheada) conserva otras mezclas. Se corrigen tres tomas conocidas del Ninja mediante un mod. NO permite superponer voces PSX en pistas diferentes compatibles y habilita 28 voces adicionales para DVD PAL originales. Las ISO no se modifican.",'Rebuild PAL | STREAM','YesNoCancel','Question',[Windows.Forms.MessageBoxDefaultButton]::Button1)
if ($mode -eq 'Cancel') {throw 'Seleccion cancelada.'}
$env:RB_STREAM_MODE='keep'
if ($mode -eq 'No') {$env:RB_STREAM_MODE='replace'}
if ($Resume) {
    $parent=Split-Path -Parent $old
} else {
    $parent = Select-Folder 'Carpeta donde se creara MGS-Jugabilidad-PSX-12. Usa una ruta corta fuera del repositorio.'
}
$dest = Join-Path $parent 'MGS-Jugabilidad-PSX-12'
if ((Test-Path -LiteralPath $dest) -or $dest.StartsWith($PSScriptRoot+'\',[StringComparison]::OrdinalIgnoreCase)) {throw 'Elige otra carpeta. No se sobrescriben instalaciones ni se escribe en el repositorio.'}
$consent = [Windows.Forms.MessageBox]::Show("Se descargara el motor v1.1.3 y se instalaran las herramientas que falten mediante WinGet: Python, Git, CMake, Ninja, LLVM, FFmpeg y Visual Studio Build Tools con C++. Si falta WinGet, se intentara instalar para este usuario con NuGet y Microsoft.WinGet.Client desde PSGallery. Pueden ocupar varios GB y pedir permisos de administrador. Al continuar aceptas los acuerdos de los paquetes y sus fuentes. Los discos y audios se procesan solo en este PC. Continuar?",'Rebuild PAL | Instalacion local','YesNo','Question')
if ($consent -ne 'Yes') {exit 0}
$work=Join-Path $parent ('rb-'+[guid]::NewGuid().ToString('N').Substring(0,8))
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
    if (!(Find-Python)) {Install-Tool 'Python.Python.3.12'}
    $python=Find-Python
    if (!$python) {throw 'Python x64 3.10+ no encontrado tras instalar.'}
    $src=Join-Path $work 'src'
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'conversion') -Destination (Join-Path $work 'conversion') -Recurse
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'src') -Destination $src -Recurse
    End-Phase 'Preparacion'
    Write-Host '[1/5] Edicion 12 - Verificando discos, voces STREAM y sincronizacion del codec'
    & $python -B -u (Join-Path $src 'preflight.py') $cd1 $cd2 $dvd1 $dvd2
    Assert-Exit 'Verificacion de discos'
    # A previous installation may have updated the persistent PATH while
    # Explorer or its parent console still has the old environment.
    foreach ($links in @("$env:LOCALAPPDATA\Microsoft\WinGet\Links","$env:ProgramFiles\WinGet\Links")) {
        if (Test-Path -LiteralPath $links -PathType Container) { $env:Path="$env:Path;$links" }
    }
    foreach ($pair in @('git.exe Git.Git','cmake.exe Kitware.CMake','ninja.exe Ninja-build.Ninja','ffmpeg.exe Gyan.FFmpeg')) {
        $parts=$pair.Split(' ')
        if (!(Get-Command $parts[0] -ErrorAction SilentlyContinue)) {Install-Tool $parts[1]}
        if (!(Get-Command $parts[0] -ErrorAction SilentlyContinue)) {throw "No encontrado: $pair. Reabre el instalador."}
    }
    $cmakeVersion=(& cmake.exe --version | Select-Object -First 1)
    $cmakeMatch=[regex]::Match($cmakeVersion,'cmake version ([0-9]+[.][0-9]+)')
    if (!$cmakeMatch.Success) {throw 'No se reconoce la version de CMake.'}
    if ([version]($cmakeMatch.Groups[1].Value) -lt [version]'3.25') {throw 'Se necesita CMake 3.25 o posterior. Actualiza CMake antes de compilar.'}
    if (!(Find-VS)) {Install-Tool 'Microsoft.VisualStudio.2022.BuildTools' '--quiet --wait --norestart --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended'}
    # Check ffmpeg itself, not just the presence of an executable.
    & $python -B -u (Join-Path $src 'comprobar_ffmpeg.py')
    Assert-Exit 'Audio FFmpeg'
    foreach ($videoTool in @('ffprobe.exe','ffplay.exe')) {
        if (!(Get-Command $videoTool -ErrorAction SilentlyContinue)) {
            Write-Warning "Falta $videoTool. Puede que se conserve el video de GameCube."
        }
    }
    $vs=Find-VS
    if (!$vs) {throw 'No se encuentra el compilador C++ de Visual Studio. Si se ha solicitado un reinicio, reinicia Windows.'}
    $clang=Join-Path $vs 'VC\Tools\Llvm\x64\bin\clang-cl.exe'
    if (!(Test-Path -LiteralPath $clang)) {
        $clang="$env:ProgramFiles\LLVM\bin\clang-cl.exe"
        if (!(Test-Path -LiteralPath $clang)) {Install-Tool 'LLVM.LLVM'}
    }
    if (!(Test-Path -LiteralPath $clang)) {throw 'LLVM no disponible.'}
    $repo=Join-Path $work 'engine'
    $build=Join-Path $work 'build'
    $local=Join-Path $work 'local'
    $game=Join-Path $local 'Juego'
    $demos=Join-Path $local 'DEMOS'
    New-Item -ItemType Directory -Path $game | Out-Null
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'DEMOS') -Destination $demos -Recurse
    if ($Resume -and (Test-Path -LiteralPath "$prev\DEMOS")) {
        Get-ChildItem -LiteralPath "$prev\DEMOS" -File -Recurse | Where-Object { $_.Extension -in '.ogg','.wav' } | ForEach-Object {
            $rel=$_.FullName.Substring(("$prev\DEMOS\").Length)
            $to=Join-Path $demos $rel
            [IO.Directory]::CreateDirectory((Split-Path -Parent $to)) | Out-Null
            if (Test-Path -LiteralPath $to) {
                if ((Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash -ne (Get-FileHash -LiteralPath $to -Algorithm SHA256).Hash) {
                    throw "Hay dos mezclas distintas para $rel. Conserva una sola version en la carpeta DEMOS del paquete o de la instalacion interrumpida."
                }
            } else {
                Copy-Item -LiteralPath $_.FullName -Destination $to
            }
        }
    }
    End-Phase 'Verificacion y herramientas'
    Write-Host '[2/5] Descargando fuentes y comprobando revision'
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
        & $clang /nologo /O2 /MT /LD /clang:-ffp-contract=off "$src\PSX\psdecode.c" /Fepsdecode_x64.dll
        Assert-Exit 'Decoder'
        & $clang /nologo /O2 /MT /EHsc /std:c++17 "$src\encoder_dsp.cpp" /Feencoder.exe
        Assert-Exit 'Encoder'
        End-Phase 'Descarga y compiladores'
        Write-Host '[3/5] Generando recursos privados y DEMO opcionales'
        & $python -B -u "$src\material.py" build $cd1 $cd2 $dvd1 $dvd2 $demos $local $work
        Assert-Exit 'Datos locales'
        Write-Host 'Leyendo los guiones PSX y compilando las condiciones en los dos STAGE PAL'
        & $python -B -u "$work\conversion\construir.py" $cd1 $cd2 $dvd1 $dvd2 $local
        Assert-Exit 'Historia, voces, sincronizacion y video'
        & $python -B "$src\port_s25.py" --repo $repo
        Assert-Exit 'Integracion'
        $tool=Join-Path $repo 'tools\build.ps1'
        $bs=[IO.File]::ReadAllText($tool).Replace('(Resolve-Path $Disc).Path','(Resolve-Path -LiteralPath $Disc).Path')
        [IO.File]::WriteAllText($tool,$bs,[Text.UTF8Encoding]::new($false))
        End-Phase 'Recursos locales'
        Write-Host '[4/5] Compilando para PAL 50 Hz'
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
        Write-Host '[5/5] Validando resultado'
        Copy-Item -LiteralPath "$build\mgs_snakes.exe" -Destination $game
        Get-ChildItem -LiteralPath $build -File -Filter '*.dll' | Copy-Item -Destination $game
        Copy-Item -LiteralPath "$PSScriptRoot\JUGAR.cmd" -Destination $local
        Copy-Item -LiteralPath "$PSScriptRoot\JUGAR_MIXTO.cmd" -Destination $local
        Copy-Item -LiteralPath "$PSScriptRoot\OPCIONES_MANDO.cmd" -Destination $local
        New-Item -ItemType Directory -Path "$local\Mando12" | Out-Null
        Set-Content -LiteralPath "$local\Mando12\integrado.txt" -Value '12' -Encoding ASCII
        Copy-Item -LiteralPath "$PSScriptRoot\MANDO_MIXTO.md" -Destination "$local\Mando12"
        Copy-Item -LiteralPath "$PSScriptRoot\MANDO_PAL.cmd" -Destination $local
        Copy-Item -LiteralPath "$PSScriptRoot\JUGAR_CON_REGISTRO.cmd" -Destination $local
        Copy-Item -LiteralPath "$PSScriptRoot\ACTUALIZAR_DEMOS.cmd" -Destination $local
        Copy-Item -LiteralPath "$PSScriptRoot\COMPROBAR_CAMARA.cmd" -Destination $local
        Copy-Item -LiteralPath "$PSScriptRoot\VOCES_10.csv" -Destination $local
        Copy-Item -LiteralPath "$PSScriptRoot\VOCES_11.csv" -Destination $local
        Copy-Item -LiteralPath "$PSScriptRoot\Revision_11" -Destination $local -Recurse
        Copy-Item -LiteralPath $src -Destination "$local\herramientas" -Recurse
        & $python -B "$src\finish.py" $local $build
        Assert-Exit 'Auditoria final'
        [IO.Directory]::Move($local,$dest)
    } finally {Pop-Location}
    End-Phase "Auditoria y entrega"
    Write-Host "Instalacion terminada: $dest\JUGAR_MIXTO.cmd" -ForegroundColor Green
    Get-Content -LiteralPath "$dest\RESULTADO.txt" -Encoding UTF8 | Write-Host
    Write-Host "Tras probarla puedes borrar la carpeta temporal privada $work"
} finally {Stop-Transcript | Out-Null}
