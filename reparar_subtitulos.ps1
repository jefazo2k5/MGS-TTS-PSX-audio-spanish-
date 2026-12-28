$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
function Seleccionar-Archivo([string]$Titulo, [string]$Filtro) {
    $dialogo = New-Object System.Windows.Forms.OpenFileDialog
    try {
        $dialogo.Title = $Titulo
        $dialogo.Filter = $Filtro
        $dialogo.CheckFileExists = $true
        $dialogo.RestoreDirectory = $true
        if ($dialogo.ShowDialog() -eq 'OK') { return $dialogo.FileName }
        return $null
    } finally { $dialogo.Dispose() }
}
function Comprobar-JuegoCerrado {
    if (Get-Process -Name mgs_snakes -ErrorAction SilentlyContinue) { throw 'Cierra el juego antes de reparar los subtitulos.' }
}
Comprobar-JuegoCerrado
Write-Host 'Rebuild PAL 12.1 | Subtitulos de los videos de PSX'
$inicio = Seleccionar-Archivo 'Selecciona JUGAR.cmd de la INSTALACION que usas' 'Juego instalado|JUGAR.cmd'
if (!$inicio) { exit 0 }
$base = Split-Path -LiteralPath $inicio
if (!(Test-Path -LiteralPath (Join-Path $base 'INSTALACION_OK.json') -PathType Leaf)) {
    throw 'Selecciona JUGAR.cmd del juego ya instalado, no el del paquete de instalacion.'
}
$python = [IO.File]::ReadAllText((Join-Path $base 'python.txt')).Trim()
if (!(Test-Path -LiteralPath $python -PathType Leaf)) { $python = (Get-Command python.exe).Source }
$scriptReparar = Join-Path $PSScriptRoot 'conversion\reparar_subtitulos.py'
$env:Path += ";$env:LOCALAPPDATA\Microsoft\WinGet\Links;$env:ProgramFiles\WinGet\Links"
$pendientes = @(& $python -B -X utf8 $scriptReparar $base --listar)
if ($LASTEXITCODE) { throw 'No se pudo leer el indice de videos de esta instalacion.' }
if (!$pendientes.Count) {
    Write-Host 'No quedan videos con codigos detectados por la version anterior. No se ha modificado nada.'
    exit 0
}
$opciones = @()
foreach ($n in $pendientes) {
    if ($n -notin @('1','2')) { throw 'Indice de CD no valido.' }
    $cd = Seleccionar-Archivo "PSX en castellano - CD $n (Cancelar omite este disco)" 'Pista de datos modo 2 de PSX|*.cue;*.bin'
    if ($cd) { $opciones += @("--cd$n", $cd) }
}
if (!$opciones.Count) { Write-Host 'Cancelado. No se ha modificado nada.'; exit 0 }
Comprobar-JuegoCerrado
& $python -B -X utf8 -u $scriptReparar $base @opciones
exit $LASTEXITCODE
