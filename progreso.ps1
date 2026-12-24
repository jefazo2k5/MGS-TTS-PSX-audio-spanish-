param([switch]$Resume)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$log = Join-Path ([IO.Path]::GetTempPath()) ("Rebuild-" + [guid]::NewGuid().ToString('N') + ".log")
$writer = [IO.StreamWriter]::new($log,$false,[Text.Encoding]::UTF8)
$writer.AutoFlush=$true
$step=0
$last=''
$done=$false
$code=1
$names=@('Preparando el instalador','Comprobando discos y herramientas','Descargando componentes','Preparando el audio','Compilando el juego','Verificando la instalacion')
function Show-Step([string]$label) {
    if ($label -ne $script:last) {
        Write-Host ("[$step/5] " + $label)
        $script:last=$label
    }
}
Write-Host 'Rebuild PAL | Selecciona los cuatro discos en las ventanas del instalador.'
$line='powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File .\setup.ps1'
if ($Resume) {$line+=' -Resume'}
try {
    & "$env:SystemRoot\System32\cmd.exe" /d /c ($line+' 2>&1') | ForEach-Object {
        $writer.WriteLine([string]$_)
        if ($_ -match '^Directorio privado:') { Show-Step $names[0] }
        elseif ($_ -match '^\[([1-5])/5\] ') {
            $step=[int]$Matches[1]
            Show-Step $names[$step]
        } elseif ($step -eq 4 -and $_ -match '^\[(\d+)/(\d+)\]\s' -and [int]$Matches[2] -gt 0) {
            $pct=[Math]::Min(99.0,[Math]::Floor(100.0*[int]$Matches[1]/[int]$Matches[2]))
            Show-Step "Compilando el juego | $pct%"
        } elseif ($step -eq 3 -and $_ -match '^Lotes VOX ') {
            Show-Step 'Preparando conversaciones'
        } elseif ($step -eq 3 -and $_ -match '^WAV exactos desde PSX:') {
            Show-Step 'Procesando voces'
        } elseif ($_ -match '^Instalacion terminada: ') {
            $done=$true
            Write-Host "[5/5] 100% | $_" -ForegroundColor Green
        }
    }
    $code=$LASTEXITCODE
} finally {$writer.Dispose()}
if ($code -ne 0) {Write-Host "No se pudo completar la instalacion. Registro local: $log" -ForegroundColor Yellow}
elseif (!$done) {Write-Host 'Instalacion cancelada.'}
exit $code
