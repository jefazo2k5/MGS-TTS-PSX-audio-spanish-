# Ejecutado por JUGAR.cmd. La ruta de instalacion pertenece al usuario de Windows.
$ErrorActionPreference='Stop'
$root=Join-Path $env:LOCALAPPDATA 'MGSRebuild\PAL-13.6-rc2'
$cache=Join-Path $root 'destino.txt'
function Get-Game {
    if (Test-Path -LiteralPath $cache -PathType Leaf) {
        $path=[IO.File]::ReadAllText($cache)
        $file=Join-Path $path 'JUGAR_MIXTO.cmd'
        $info=Join-Path $path 'INSTALACION_OK.json'
        if ((Test-Path -LiteralPath $file -PathType Leaf) -and (Test-Path -LiteralPath $info -PathType Leaf)) {
            $meta=[IO.File]::ReadAllText($info) | ConvertFrom-Json
            if ($meta.edicion -eq 13 -and $meta.build -eq 7 -and $meta.pal_hz -eq 60) {return $file}
        }
    }
}
$game=Get-Game
if (!$game) {
    Write-Host 'Preparando el instalador de Rebuild PAL...'
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Directory]::CreateDirectory($root) | Out-Null
    $work=Join-Path $root ([guid]::NewGuid().ToString('N'))
    [IO.Directory]::CreateDirectory($work) | Out-Null
    $zip=Join-Path $work 'Datos.zip'
    $files=Join-Path $work 'Instalador'
    $text=[IO.File]::ReadAllText($env:RB_SOURCE)
    $tag=':DATOS'+'_ZIP:'
    $offset=$text.LastIndexOf($tag,[StringComparison]::Ordinal)
    if ($offset -lt 0) { throw 'El archivo JUGAR.cmd esta incompleto.' }
    [IO.File]::WriteAllBytes($zip,[Convert]::FromBase64String($text.Substring($offset+$tag.Length)))
    if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne '@HASH@') {throw 'Datos incorrectos. Descarga el ZIP de nuevo.'}
    [IO.Compression.ZipFile]::ExtractToDirectory($zip,$files)
    Remove-Item -LiteralPath $zip
    $env:RB_LAUNCH_CACHE=$root
    & (Join-Path $files 'Datos\setup.ps1')
    if (!$?) { throw 'La instalacion no se ha completado.' }
    $game=Get-Game
    if (!$game) {return}
}
& $game
exit $LASTEXITCODE
