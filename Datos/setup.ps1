[CmdletBinding()]
param(
    [string]$CD1, [string]$CD2, [string]$DVD1, [string]$DVD2,
    [string]$Destino, [switch]$Resume, [string]$Intento
)
# Windows PowerShell 5.1, x64. La política de ejecución del equipo no se modifica.
$ErrorActionPreference = 'Stop'
if (![Environment]::Is64BitProcess -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { throw 'Usa Windows x64.' }
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()

$editionDir = 'MGS_Rebuild_PAL_RC5'
$discTitles = @('PSX · CD 1','PSX · CD 2','GameCube · DVD 1','GameCube · DVD 2','Destino')
$psFilter = 'PlayStation en castellano|*.cue;*.bin;*.iso'
$gcFilter = 'GameCube GGSPA4 PAL rev. 0|*.iso;*.gcm'
$notice = 'Se descargan el motor, las herramientas y el modelo de UVR (56 MiB). Textos y voces se procesan en tu PC. WinGet instalará lo que falte de Python, Git, CMake, Ninja, LLVM, FFmpeg y Visual Studio Build Tools. Si falta WinGet, se usarán NuGet y PSGallery. Se necesitan varios GB y Windows puede pedir permisos de administrador. Al instalar, aceptas los acuerdos de los paquetes y sus fuentes.'
function Select-ImagePath([Windows.Forms.IWin32Window]$Owner, [int]$Index) {
    $dialog = New-Object Windows.Forms.OpenFileDialog
    try {
        $dialog.Title = $discTitles[$Index]
        if ($Index -lt 2) { $dialog.Filter=$psFilter } else { $dialog.Filter=$gcFilter }
        $dialog.RestoreDirectory=$true
        if ($dialog.ShowDialog($Owner) -eq [Windows.Forms.DialogResult]::OK) { return $dialog.FileName }
    } finally { $dialog.Dispose() }
}
function Select-DirectoryPath([Windows.Forms.IWin32Window]$Owner, [string]$Title) {
    $dialog = New-Object Windows.Forms.FolderBrowserDialog
    try {
        $dialog.Description=$Title
        if ($dialog.ShowDialog($Owner) -eq [Windows.Forms.DialogResult]::OK) { return $dialog.SelectedPath }
    } finally { $dialog.Dispose() }
}
function Get-GfxAudioFolder([string]$Id,[string]$Name,[string]$Mode,[string]$Inventory) {
    # La caché anterior solo se consulta para reutilizar audio. Nunca se inicia ni se modifica.
    try {
        $folder = if ($Id -eq 'rc4') { 'PAL-13.6-rc4' } else { "PAL-13.6-rc4-GFX-$Id" }
        $pin = Join-Path $env:LOCALAPPDATA "MGSRebuild/$folder/destino.txt"
        if (![IO.File]::Exists($pin)) { return }
        $old = [IO.File]::ReadAllText($pin).Trim()
        if (!$old -or ![IO.Path]::IsPathRooted($old) -or $old.StartsWith('\\') -or $old.StartsWith('//')) { return }
        $old = [IO.Path]::GetFullPath($old)
        if ([IO.Path]::GetFileName($old) -ne $Name) { return }
        foreach ($part in @($old,(Join-Path $old 'Juego'),(Join-Path $old 'Juego/user'),(Join-Path $old 'DEMOS'))) {
            if (![IO.Directory]::Exists($part) -or ([IO.File]::GetAttributes($part) -band [IO.FileAttributes]::ReparsePoint)) { return }
        }
        $m = [IO.File]::ReadAllText((Join-Path $old 'INSTALACION_OK.json')) | ConvertFrom-Json
        if ($m.edicion -ne 13 -or $m.build -ne 9 -or
            $m.pal_hz -ne 60 -or $m.recomp -ne 'v1.2.0' -or $m.wav_base -ne 952 -or
            $m.commit -ne '678b5e8f3d6802413824b8d64e9f2c38cbfc98d8') { return }
        if ($Id -eq 'rc4') {
            if ($m.graficos) {return}
        } else {
            if ($m.graficos -ne $Id) {return}
            $shaLauncher = if ($Id -eq '0d5644786ca1') {
                'c523970d727c9755651eaba3780d14bae95108f2a0eb7fdd5814f5cf31026fe6'
            } else {
                'f221c6921f7332a12ad2467ecdc0b02c4841f2f3b1610f76bb12b709ba4f6c82'
            }
            if ((Get-FileHash -LiteralPath (Join-Path $old 'JUGAR_EXPERIMENTAL.cmd') -Algorithm SHA256).Hash -ne $shaLauncher) {return}
        }
        if ((Get-FileHash -LiteralPath (Join-Path $old 'JUGAR_MIXTO.cmd') -Algorithm SHA256).Hash -ne
            '6f12a91238ad46b8b75a78b74e018622650a27bc5be750ca2167ec486ffc375f') { return }
        $manifest = [IO.File]::ReadAllText((Join-Path $old 'DEMO_AUTOMATICAS.json')) | ConvertFrom-Json
        if ($manifest.completo -ne $true -or @($manifest.escenas).Count -ne 179) { return }
        if ($manifest.modo -cne $Mode -or $manifest.inventario -ne $Inventory -or
            $manifest.motor -cne 'UVR-13.3-HQ5-Colas1') { return }
        return $old
    } catch { return }
}
function Find-GfxAudio([string]$Mode,[string]$LocalRecipes) {
    if (!$env:LOCALAPPDATA -or $env:MGS_GFX_CLEAN -eq '1') { return }
    $inventory=(Get-FileHash -LiteralPath (Join-Path $LocalRecipes 'inventario.json') -Algorithm SHA256).Hash
    $candidate=Get-GfxAudioFolder '0d5644786ca1' 'MGS_Rebuild_PAL_Graficos_03' $Mode $inventory
    if ($candidate) {return $candidate}
    $candidate=Get-GfxAudioFolder 'rc4' 'MGS_Rebuild_PAL' $Mode $inventory
    if ($candidate) {return $candidate}
    $candidate=Get-GfxAudioFolder '9fd2c626023b' 'MGS_Rebuild_PAL_Graficos_02' $Mode $inventory
    if ($candidate) {return $candidate}
    return (Get-GfxAudioFolder '18fcda858151' 'MGS_Rebuild_PAL_Graficos' $Mode $inventory)
}
function Resolve-SetupPaths([string[]]$Values) {
    if ($Values.Count -ne 5) { throw 'Indica las cuatro imágenes y la carpeta de destino.' }
    $paths = @()
    for ($i=0; $i -lt 5; $i++) {
        $value = ([string]$Values[$i]).Trim().Trim('"')
        if (!$value) { throw ("Falta la ruta de {0}." -f $discTitles[$i]) }
        $file = [IO.Path]::GetFullPath($value)
        if ($i -lt 4) {
            if (![IO.File]::Exists($file)) { throw ("No se encuentra la imagen de {0}." -f $discTitles[$i]) }
            $valid = if ($i -lt 2) { '.cue','.bin','.iso' } else { '.iso','.gcm' }
            if ([IO.Path]::GetExtension($file) -notin $valid) { throw ("Revisa el formato de {0}." -f $discTitles[$i]) }
            if ($file -in $paths) { throw 'Selecciona cuatro imágenes distintas.' }
        } elseif ([IO.File]::Exists($file)) { throw 'El destino debe ser una carpeta.' }
        $paths += $file
    }
    if ($paths[4].Contains(';')) { throw 'Elige un destino sin punto y coma. Python lo necesita para crear el entorno de audio.' }
    # No se escribe dentro de otra instalacion, tampoco durante la preparacion.
    $candidate=[IO.DirectoryInfo]::new($paths[4])
    while ($null -ne $candidate) {
        if ($candidate.Exists -and ($candidate.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'Elige una carpeta local sin enlaces de directorio.'
        }
        foreach ($marker in @('INSTALACION_OK.json','mgs_snakes.exe','PLAY_EN.cmd')) {
            if ([IO.File]::Exists([IO.Path]::Combine($candidate.FullName,$marker))) {
                throw 'Elige una carpeta fuera de cualquier instalación de Rebuild.'
            }
        }
        $candidate=$candidate.Parent
    }
    $final = [IO.Path]::Combine($paths[4], $editionDir)
    if ([IO.Directory]::Exists($final) -or [IO.File]::Exists($final)) { throw "Ya existe $editionDir. Elige otra carpeta de destino." }
    $rootPrefix = [IO.Path]::GetFullPath($PSScriptRoot).TrimEnd([IO.Path]::DirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
    if ($final.StartsWith($rootPrefix,[StringComparison]::OrdinalIgnoreCase)) { throw 'Elige una carpeta fuera del paquete de instalación.' }
    return $paths
}
function Show-SetupWindow([string[]]$Initial) {
    $form = New-Object Windows.Forms.Form
    $form.SuspendLayout()
    $form.Text = 'Rebuild PAL · 13.6 RC5 · Luces 03.1'
    $form.Font = New-Object Drawing.Font('Segoe UI',10)
    $form.StartPosition = 'CenterScreen'
    $form.AutoScaleMode = 'Dpi'
    $form.AutoScaleDimensions = [Drawing.SizeF]::new(96,96)
    $form.FormBorderStyle = 'FixedDialog'
    $form.MaximizeBox = $false
    $form.AutoScroll = $true
    $form.ClientSize = [Drawing.Size]::new(802,548)
    $form.BackColor = [Drawing.Color]::FromArgb(245,248,249)
    $form.ForeColor = [Drawing.Color]::FromArgb(30,48,57)
    $accent = [Drawing.Color]::FromArgb(10,95,84)
    function Add-FormLabel([string]$Caption,[int]$X,[int]$Y,[int]$Width,[int]$Height) {
        $label = New-Object Windows.Forms.Label
        $label.Text = $Caption
        $label.UseMnemonic = $false
        $label.SetBounds($X,$Y,$Width,$Height)
        $form.Controls.Add($label)
        return $label
    }
    $head = Add-FormLabel 'Rebuild PAL  ·  13.6 RC5 · Luces 03.1' 24 16 480 40
    $head.Width=515
    $head.ForeColor = $accent
    $again=New-Object Windows.Forms.Button
    $again.Text='Reanudar instalación…'
    $again.SetBounds(547,19,229,33)
    $again.Add_Click({
        $dir=Select-DirectoryPath $form 'Elige la carpeta rb-XXXXXXXX del intento anterior'
        if (!$dir) { return }
        try {
            [void](Find-RebuildCache $dir)
            $script:nextAttempt=$dir
            $form.DialogResult=[Windows.Forms.DialogResult]::Retry
        } catch { $warning.Text=$_.Exception.Message }
    })
    $form.Controls.Add($again)
    $head.Font = New-Object Drawing.Font('Segoe UI',17,[Drawing.FontStyle]::Bold)
    $hintText=if ($demoMode -eq '1x') {
        'Voces a velocidad original 1×. Las frases que no caben quedan con el fondo. Los discos se leen sin cambios.'
    } else {
        'Extrae textos y voces, separa el audio con UVR y monta las cinemáticas de ambos DVD.'
    }
    if ($env:RB_PREVIOUS) { $hintText='Reanudación · Comprueba las rutas. Se reutilizará el audio compatible en una carpeta nueva.' }
    $hint = Add-FormLabel $hintText 26 60 751 25
    $formats = Add-FormLabel 'PSX admite CUE, BIN o ISO. Para vídeo de PSX usa CUE o BIN de 2352 bytes. GameCube usa ISO o GCM PAL.' 26 85 756 25
    $formats.Font = New-Object Drawing.Font('Segoe UI',9)
    $boxes = @()
    $answer = @{ Paths=$null }
    for ($i=0; $i -lt 5; $i++) {
        $y=118+43*$i
        $name = Add-FormLabel $discTitles[$i] 26 ($y+4) 146 26
        $box = New-Object Windows.Forms.TextBox
        $box.SetBounds(177,$y,496,28)
        $box.Text=[string]$Initial[$i]
        $box.TabIndex=$i*2
        $form.Controls.Add($box)
        $boxes += $box
        $browse = New-Object Windows.Forms.Button
        $browse.Text='Buscar…'
        $browse.TabIndex=$i*2+1
        $browse.Tag=$i
        $browse.SetBounds(687,($y-2),89,30)
        $browse.UseVisualStyleBackColor=$true
        $browse.Add_Click({
            param($sender,$eventArgs)
            $idx=[int]$sender.Tag
            if ($idx -lt 4) { $pick=Select-ImagePath $form $idx }
            else { $pick=Select-DirectoryPath $form "Carpeta donde se creará $editionDir" }
            if ($pick) { $boxes[$idx].Text=$pick }
        })
        $form.Controls.Add($browse)
    }
    $script:musicFiles=@()
    $output = Add-FormLabel "Se creará $editionDir en el destino." 26 333 413 25
    $music=New-Object Windows.Forms.Button
    $music.Text='Música externa (opcional)…'
    $music.SetBounds(439,330,337,31)
    $music.Add_Click({
        $dialog=New-Object Windows.Forms.OpenFileDialog
        try {
            $dialog.Title='Selecciona una o dos copias PAL con el mod musical aplicado'
            $dialog.Filter=$gcFilter
            $dialog.Multiselect=$true
            if ($dialog.ShowDialog($form) -eq 'OK') {
                if ($dialog.FileNames.Count -gt 2) {
                    $warning.Text='Elige como máximo dos imágenes musicales.'
                    return
                }
                $script:musicFiles=@($dialog.FileNames)
                $music.Text="Música de $($script:musicFiles.Count) DVD · Cambiar…"
                $warning.Text=''
            }
        } finally { $dialog.Dispose() }
    })
    $form.Controls.Add($music)
    $output.ForeColor = $accent
    $terms = Add-FormLabel $notice 26 369 750 85
    $terms.Font = New-Object Drawing.Font('Segoe UI',9)
    $terms.ForeColor = [Drawing.Color]::FromArgb(62,78,87)
    $warning = Add-FormLabel '' 26 468 463 70
    $warning.ForeColor = [Drawing.Color]::FromArgb(151,35,28)
    $cancel = New-Object Windows.Forms.Button
    $cancel.Text='Cancelar'
    $cancel.SetBounds(503,482,109,40)
    $cancel.DialogResult='Cancel'
    $cancel.TabIndex=11
    $cancel.UseVisualStyleBackColor=$true
    $form.Controls.Add($cancel)
    $form.CancelButton=$cancel
    $install = New-Object Windows.Forms.Button
    $install.Text=if ($env:RB_PREVIOUS) { 'Continuar' } else { 'Instalar' }
    $install.SetBounds(625,482,151,40)
    $install.FlatStyle='Flat'
    $install.BackColor=$accent
    $install.ForeColor=[Drawing.Color]::White
    $install.TabIndex=10
    $install.Add_Click({
        try {
            $answer.Paths=Resolve-SetupPaths ($boxes | ForEach-Object { $_.Text })
            $form.DialogResult=[Windows.Forms.DialogResult]::OK
        } catch { $warning.Text=$_.Exception.Message }
    })
    $form.Controls.Add($install)
    $form.AcceptButton=$install
    $form.ResumeLayout($true)
    try {
        if ($form.ShowDialog() -eq [Windows.Forms.DialogResult]::OK) { return $answer.Paths }
    } finally { $form.Dispose() }
}
function Assert-Exit([string]$step) {
    if ($LASTEXITCODE -ne 0) {throw "$step fallo con codigo $LASTEXITCODE"}
}
function Refresh-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User') + ";$env:LOCALAPPDATA\Microsoft\WinGet\Links;$env:ProgramFiles\WinGet\Links"
}
function Find-Python {
    $candidates=@()
    foreach ($v in @('3.12','3.13','3.11')) {
        $compact=$v.Replace('.','')
        $candidates += "$env:LOCALAPPDATA\Programs\Python\Python$compact\python.exe"
        $candidates += "$env:ProgramFiles\Python$compact\python.exe"
        foreach ($scope in @('HKCU','HKLM')) {
            $key=Get-Item -LiteralPath ("${scope}:\Software\Python\PythonCore\{0}\InstallPath" -f $v) -ErrorAction SilentlyContinue
            if ($key) { $candidates += $key.GetValue('ExecutablePath') }
        }
    }
    $candidates += @(Get-Command python.exe -All -ErrorAction SilentlyContinue | ForEach-Object { $_.Source })
    foreach ($candidate in $candidates) {
        if ($candidate -and $candidate -notmatch 'WindowsApps' -and (Test-Path -LiteralPath $candidate -PathType Leaf)) {
            & $candidate -I -c 'import sys,sysconfig,venv,ensurepip;sys.exit(0 if (3,11) <= sys.version_info[:2] <= (3,13) and sys.implementation.name==''cpython'' and sysconfig.get_platform()==''win-amd64'' and not sysconfig.get_config_var(''Py_GIL_DISABLED'') else 1)'
            if ($LASTEXITCODE -eq 0) {return $candidate}
        }
    }
}
function New-DemoEnvironment([string]$PythonExe,[string]$Folder) {
    Write-Host 'Preparando el entorno local de UVR MDX-Net para las DEMO.'
    & $PythonExe -I -m venv $Folder
    Assert-Exit 'Creación del entorno de audio'
    $exe=Join-Path $Folder 'Scripts\python.exe'
    if (!(Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'El entorno de audio no contiene python.exe.' }
    $pip = @('-I','-m','pip','--isolated','--disable-pip-version-check','--no-input')
    $installArgs = @('install','--only-binary=:all:','--retries','4','--timeout','90')
    & $exe @pip @installArgs 'numpy==2.3.5' 'scipy==1.17.0'
    Assert-Exit 'Instalación local de NumPy y SciPy'
    $verify = 'import numpy,scipy,scipy.fft,onnxruntime;providers=onnxruntime.get_available_providers();print(numpy.__version__,scipy.__version__,onnxruntime.__version__,providers);assert ''CPUExecutionProvider'' in providers'
    if ($env:MGS_UVR_CPU -ne '1') {
        try {
            Write-Host 'UVR · Preparando DirectML con cambio automático a CPU.'
            & $exe @pip @installArgs 'onnxruntime-directml==1.22.0'
            Assert-Exit 'Instalación de ONNX Runtime DirectML'
            & $exe -I -c ($verify + ';assert ''DmlExecutionProvider'' in providers')
            Assert-Exit 'Verificación de ONNX Runtime DirectML'
            return
        } catch {
            Write-Host "UVR · DirectML no disponible. Se usará CPU. $($_.Exception.Message)"
            # Los dos paquetes comparten el módulo onnxruntime. No deben coexistir.
            & $exe @pip uninstall -y onnxruntime-directml
            Assert-Exit 'Retirada de ONNX Runtime DirectML'
        }
    }
    Write-Host 'UVR · Preparando ONNX Runtime para CPU.'
    & $exe @pip @installArgs 'onnxruntime==1.22.0'
    Assert-Exit 'Instalación de ONNX Runtime para CPU'
    & $exe -I -c $verify
    Assert-Exit 'Verificación de NumPy, SciPy y ONNX Runtime'
}
function Install-Tool([string]$id,[string]$override='') {
    if (!(Get-Command winget.exe -ErrorAction SilentlyContinue)) {
        try {
            Add-AppxPackage -RegisterByFamilyName -MainPackage Microsoft.DesktopAppInstaller_8wekyb3d8bbwe -ErrorAction Stop
        } catch {Write-Host 'WinGet no registrado. Comprobando disponibilidad.'}
        if (!(Get-Command winget.exe -ErrorAction SilentlyContinue)) {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Install-PackageProvider -Name NuGet -Scope CurrentUser -Force -Confirm:$false | Out-Null
            Install-Module -Name Microsoft.WinGet.Client -Scope CurrentUser -Repository PSGallery -Force -Confirm:$false | Out-Null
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
function Find-RebuildCache([string]$Path) {
    $previous=[IO.Path]::Combine([IO.Path]::GetFullPath($Path),'local')
    if ([IO.File]::Exists((Join-Path $previous 'INSTALACION_OK.json'))) { throw 'Esa instalación está completa. Usa JUGAR.cmd en una carpeta nueva.' }
    if (![IO.File]::Exists((Join-Path $previous 'DEMO_AUTOMATICAS.json')) -and
        ![IO.Directory]::Exists((Join-Path $previous 'Juego\user\psx_audio')) -and
        ![IO.Directory]::Exists((Join-Path $Path 'Recetas\Modelo')) -and
        ![IO.Directory]::Exists((Join-Path $previous 'WAV'))) {
        throw 'Esta carpeta no contiene audio recuperable de una instalación interrumpida. Usa JUGAR.cmd.'
    }
    return $previous
}
$env:RB_PREVIOUS=$null
$explicit = $PSBoundParameters.ContainsKey('CD1') -or $PSBoundParameters.ContainsKey('CD2') -or
            $PSBoundParameters.ContainsKey('DVD1') -or $PSBoundParameters.ContainsKey('DVD2') -or
            $PSBoundParameters.ContainsKey('Destino')
do {
$script:nextAttempt=$null
if ($Resume -or $Intento) {
    if (!$Intento) {
        if ($explicit) { throw 'Para reanudar por parámetros indica también -Intento con la carpeta rb-XXXXXXXX anterior.' }
        $Intento=Select-DirectoryPath $null 'Selecciona la carpeta rb-XXXXXXXX de la instalación interrumpida'
        if (!$Intento) { exit 0 }
    }
    $env:RB_PREVIOUS=Find-RebuildCache $Intento
    $savedPaths=$null
    $saved=Join-Path $Intento 'rutas.json'
    if (Test-Path -LiteralPath $saved -PathType Leaf) {
        try {
            $savedPaths=Get-Content -LiteralPath $saved -Raw -Encoding UTF8 | ConvertFrom-Json
        } catch { Write-Warning 'No se pudieron leer las rutas anteriores. Puedes elegir los discos de nuevo.' }
    }
    if (!$explicit) {
        $Destino=[IO.Directory]::GetParent($env:RB_PREVIOUS).Parent.FullName
        if ($savedPaths) {
            $CD1=$savedPaths.CD1
            $CD2=$savedPaths.CD2
            $DVD1=$savedPaths.DVD1
            $DVD2=$savedPaths.DVD2
        }
    }
    # Antes de guardar el modo en rutas.json solo figuraba en el manifiesto.
    $savedMode=[string]$savedPaths.modo
    if ($savedMode -notin @('ajuste','1x')) {
        $oldManifest=Join-Path $env:RB_PREVIOUS 'DEMO_AUTOMATICAS.json'
        if (Test-Path -LiteralPath $oldManifest -PathType Leaf) {
            try {
                $savedMode=[string](Get-Content -LiteralPath $oldManifest -Raw -Encoding UTF8 | ConvertFrom-Json).modo
            } catch { Write-Warning 'No se pudo leer el modo del intento anterior. Se usará la selección del lanzador.' }
        }
    }
    if ($savedMode -eq '1x') { $env:MGS_DEMO_1X='1' }
    if ($savedMode -eq 'ajuste') { $env:MGS_DEMO_1X='0' }
}
if (!$env:MGS_DEMO_1X) { $env:MGS_DEMO_1X='0' }
if ($env:MGS_DEMO_1X -notin @('0','1')) { throw 'MGS_DEMO_1X debe ser 0 o 1.' }
$demoMode=if ($env:MGS_DEMO_1X -eq '1') { '1x' } else { 'ajuste' }
$values=@($CD1,$CD2,$DVD1,$DVD2,$Destino)
if ($explicit) {
    $paths=Resolve-SetupPaths $values
    Write-Host $notice
} else {
    $paths=Show-SetupWindow $values
    if ($script:nextAttempt) {
        $Intento=$script:nextAttempt
        $Resume=$true
    } elseif (!$paths) { exit 0 }
}
} while ($script:nextAttempt)
$cd1,$cd2,$dvd1,$dvd2,$parent=$paths
$dest=Join-Path $parent $editionDir
[IO.Directory]::CreateDirectory($parent) | Out-Null
if (!$env:MGS_PSX_TARJETA) { $env:MGS_PSX_TARJETA='0' }
if ($env:MGS_PSX_TARJETA -notin @('0','1')) { throw 'MGS_PSX_TARJETA debe ser 0 o 1.' }
if (!$env:MGS_PSX_VR) { $env:MGS_PSX_VR='0' }
if (!$env:RB_STREAM_MODE) { $env:RB_STREAM_MODE='keep' }
if ($env:RB_STREAM_MODE -notin @('keep','replace')) { throw 'RB_STREAM_MODE debe ser keep o replace.' }
$env:GIT_TERMINAL_PROMPT='0'
$env:GCM_INTERACTIVE='Never'
$work=Join-Path $parent ('rb-'+[guid]::NewGuid().ToString('N').Substring(0,8))
[IO.Directory]::CreateDirectory($work) | Out-Null
@{ CD1=$cd1; CD2=$cd2; DVD1=$dvd1; DVD2=$dvd2; modo=$demoMode } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $work 'rutas.json') -Encoding UTF8
Start-Transcript -LiteralPath (Join-Path $work 'instalacion.log') | Out-Null
try {
    Write-Host "Modo de las DEMO seleccionado para esta instalación · $demoMode"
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
    $env:PYTHONDONTWRITEBYTECODE='1'
    if (!(Find-Python)) {Install-Tool 'Python.Python.3.12'}
    $python=Find-Python
    if (!$python) {throw 'Se necesita Python 3.11, 3.12 o 3.13 x64 con venv y ensurepip.'}
    $src=Join-Path $work 'src'
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'conversion') -Destination (Join-Path $work 'conversion') -Recurse
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'src') -Destination $src -Recurse
    End-Phase 'Preparacion'
    Write-Host '[1/5] Verificando discos, voces STREAM y sincronizacion del codec'
    & $python -B -u (Join-Path $src 'preflight.py') $cd1 $cd2 $dvd1 $dvd2
    Assert-Exit 'Verificacion de discos'
    & $python -B -u "$src\prueba_guardias.py"
    Assert-Exit 'Perfiles PAL de guardias'
    & $python -B -u "$src\prueba_montaje.py" --recetas "$PSScriptRoot\Recetas"
    Assert-Exit 'Verificación de las recetas de edición'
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
    $demoEnv=Join-Path $work 'audio'
    New-DemoEnvironment $python $demoEnv
    $demoPython=Join-Path $demoEnv 'Scripts\python.exe'
    $recetas=Join-Path $work 'Recetas'
    & $demoPython -B -u "$src\recetas_locales.py" --modelos $recetas
    Assert-Exit 'Descarga y verificación del modelo UVR MDX-Net'
    & $demoPython -B -u "$src\prueba_montaje.py" --audio $recetas
    Assert-Exit 'Audio PSX y transformaciones de las DEMO'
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
    # La caché anterior solo se consulta por huella desde Python. Nunca se
    # incorporan sus mezclas incompletas como si fueran ediciones personales.
    End-Phase 'Verificacion y herramientas'
    Write-Host '[2/5] Descargando fuentes y comprobando revision'
    & git.exe -c core.autocrlf=false -c core.longpaths=true clone --depth 1 --branch v1.2.0 https://github.com/gminustwo/mgs-snakes.git $repo
    Assert-Exit 'Git clone'
    $commit=(& git.exe -C $repo rev-parse HEAD)
    if ($commit -ne '678b5e8f3d6802413824b8d64e9f2c38cbfc98d8') {throw 'Commit inesperado en el tag. Compilacion cancelada.'}
    & $python -B "$src\port_s25.py" --repo $repo --check-engine
    Assert-Exit 'Compatibilidad de Recomp 1.2.0'
    & $python -B -u "$PSScriptRoot\Enhanced\apply.py" $repo --check
    Assert-Exit 'Compatibilidad de los gráficos'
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
        Write-Host '[3/5] Generando las DEMO de ambos DVD y los recursos de PSX'
        & $demoPython -B -u "$src\recetas_locales.py" $cd1 $cd2 $dvd1 $dvd2 "$PSScriptRoot\Recetas" $recetas
        Assert-Exit 'Lectura de los guiones y preparación del audio de UVR'
        $savedPrevious = $env:RB_PREVIOUS
        if (!$savedPrevious) {
            $audioCache = Find-GfxAudio $demoMode $recetas
            if ($audioCache) {
                Write-Host "Se verificará el audio automático de $audioCache y se copiará solo el compatible."
                $env:RB_PREVIOUS = $audioCache
            }
        }
        & $demoPython -B -u "$src\integrar_demos.py" $cd1 $cd2 $dvd1 $dvd2 $demos $local $recetas
        Assert-Exit 'Generación automática de DEMO'
        $manifest=Join-Path $local 'DEMO_AUTOMATICAS.json'
        if (!(Test-Path -LiteralPath $manifest -PathType Leaf) -or (Get-Item -LiteralPath $manifest).Length -eq 0) {
            throw 'Falta el informe de las DEMO. Se conserva el trabajo temporal para revisar el registro.'
        }
        $report=Get-Content -LiteralPath $manifest -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($report.modo -cne $demoMode) { throw 'El modo de voz del informe no coincide con la opción de instalación.' }
        if ($report.completo -ne $true -or @($report.escenas).Count -ne 179) {
            throw 'El informe de las DEMO no confirma que se han procesado las 179 escenas.'
        }
        End-Phase 'Montaje de las cinemáticas'
        & $python -B -u "$src\material.py" build $cd1 $cd2 $dvd1 $dvd2 $demos $local $work
        Assert-Exit 'Datos locales'
        $env:RB_PREVIOUS = $savedPrevious
        Write-Host 'Leyendo los guiones PSX y compilando las condiciones en los dos STAGE PAL'
        & $python -B -u "$work\conversion\construir.py" $cd1 $cd2 $dvd1 $dvd2 $local
        Assert-Exit 'Historia, voces, sincronizacion y video'
        & $python -B "$src\port_s25.py" --repo $repo
        Assert-Exit 'Integracion'
        & $python -B "$src\pal60.py" $repo
        Assert-Exit 'Temporizacion PAL y pantalla de fin de partida'
        Write-Host 'Integrando Luces 03.1 con la geometría original'
        & $python -B -u "$PSScriptRoot\Enhanced\apply.py" $repo
        Assert-Exit 'Integración gráfica'
        $tool=Join-Path $repo 'tools\build.ps1'
        $bs=[IO.File]::ReadAllText($tool).Replace('(Resolve-Path $Disc).Path','(Resolve-Path -LiteralPath $Disc).Path')
        [IO.File]::WriteAllText($tool,$bs,[Text.UTF8Encoding]::new($false))
        End-Phase 'Recursos locales'
        Write-Host '[4/5] Compilando Rebuild PAL a 60 Hz'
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
        New-Item -ItemType Directory -Path "$local\Mando12" | Out-Null
        Set-Content -LiteralPath "$local\Mando12\integrado.txt" -Value '12' -Encoding ASCII
        Copy-Item -LiteralPath "$PSScriptRoot\MANDO_MIXTO.md" -Destination "$local\Mando12"
        Copy-Item -LiteralPath $src -Destination "$local\herramientas" -Recurse
        foreach ($util in @('ACTUALIZAR_DEMOS.cmd','COMPROBAR_CAMARA.cmd','OPCIONES_MANDO.cmd')) {
            Copy-Item -LiteralPath (Join-Path $PSScriptRoot $util) -Destination "$local\herramientas"
        }
        Copy-Item -LiteralPath "$PSScriptRoot\Enhanced\MGS_Graficos.ini" -Destination $game
        Copy-Item -LiteralPath "$PSScriptRoot\Enhanced\MGS_Materiales.ini" -Destination $game
        & $python -B "$src\finish.py" $local $build
        Assert-Exit 'Auditoria final'
        & $python -B "$PSScriptRoot\Enhanced\preset.py" $local
        Assert-Exit 'Ajustes gráficos'
        if ($script:musicFiles) {
            $images=@($script:musicFiles)
            & $python -B "$src\musica.py" $local $dvd1 $dvd2 @images
            if ($LASTEXITCODE -ne 0) { Write-Warning 'No se pudo importar la música opcional.' }
        }
        [IO.Directory]::Move($local,$dest)
    } finally {Pop-Location}
    End-Phase "Auditoria y entrega"
    Write-Host "Instalación terminada en $dest" -ForegroundColor Green
    if ($env:RB_LAUNCH_CACHE -and !$explicit) {
        [IO.File]::WriteAllText((Join-Path $env:RB_LAUNCH_CACHE 'destino.txt'),$dest,[Text.Encoding]::UTF8)
    } else {
        Write-Host "Abre $dest\JUGAR.cmd para jugar."
    }
    Write-Host "Tras probarla puedes borrar la carpeta temporal privada $work"
} finally {Stop-Transcript | Out-Null}
