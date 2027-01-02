# Ejecutar desde la raiz con Windows PowerShell 5.1. No usa discos ni red.
$ErrorActionPreference = 'Stop'
foreach ($file in 'Inicio.ps1','Datos/setup.ps1') {
    $tokens = $null
    $errors = $null
    [void][Management.Automation.Language.Parser]::ParseFile(
        (Resolve-Path -LiteralPath $file).Path, [ref]$tokens, [ref]$errors)
    if ($errors.Count) { throw ($errors | Out-String) }
}

$startup = [IO.File]::ReadAllText((Resolve-Path 'Inicio.ps1').Path)
$template = [IO.File]::ReadAllText((Resolve-Path 'JUGAR.cmd.in').Path)
$tmp = Join-Path ([IO.Path]::GetTempPath()) ('Rebuild PAL ' + [guid]::NewGuid().ToString('N'))
$dest = Join-Path $tmp 'Destino con espacios\MGS_Rebuild_PAL_RC5'
$bin = Join-Path $dest 'Juego'
$exe = Join-Path $bin 'mgs_snakes.exe'
$manifest = Join-Path $dest 'INSTALACION_OK.json'
$original = @{}
foreach ($key in 'LOCALAPPDATA','MGS_GRAPHICS','MGS_GEOMETRY','MGS_MATERIALS') {
    $original[$key] = [Environment]::GetEnvironmentVariable($key)
}
try {
    $env:LOCALAPPDATA = Join-Path $tmp 'Datos locales'
    $pin = Join-Path $env:LOCALAPPDATA 'MGSRebuild\PAL-13.6-rc5'
    [void][IO.Directory]::CreateDirectory($pin)
    [void][IO.Directory]::CreateDirectory("$bin\user")
    Copy-Item -LiteralPath 'Datos\JUGAR.cmd' -Destination $dest
    Copy-Item -LiteralPath 'Datos\Enhanced\MGS_Graficos.ini','Datos\Enhanced\MGS_Materiales.ini' -Destination $bin

    # Compilar solo una sonda de los argumentos, el directorio y las variables.
    $source = @'
using System;
using System.IO;
public static class CheckLauncher {
    public static int Main(string[] args) {
        string cwd = Environment.CurrentDirectory;
        string folder = Path.GetDirectoryName(typeof(CheckLauncher).Assembly.Location);
        if (!String.Equals(cwd, folder, StringComparison.OrdinalIgnoreCase)) return 11;
        if (args.Length != 3 || args[0] != "--play" || args[1] != "--data" ||
            !String.Equals(args[2], Path.Combine(cwd,"user"), StringComparison.OrdinalIgnoreCase)) return 12;
        if (Environment.GetEnvironmentVariable("MGS_GRAPHICS") != "2" ||
            Environment.GetEnvironmentVariable("MGS_GEOMETRY") != "0" ||
            Environment.GetEnvironmentVariable("MGS_MATERIALS") != "1") return 13;
        foreach (string key in new string[] {"MGS_RADIO_MAP","MGS_PSX_PLAY","MGS_DEMO_DIRECT",
                "MGS_DEMO_DIRECT_REVIEW","MGS_PAL_ROLL","MGS_PAL_RAIL","MGS_PAL_AIM"})
            if (Environment.GetEnvironmentVariable(key) != "1") return 14;
        File.WriteAllText("arranque.ok", "OK");
        return 0;
    }
}
'@
    # El compilador de .NET Framework evita cargar el EXE en el proceso de pruebas.
    $compiler = Join-Path ([Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()) 'csc.exe'
    [IO.File]::WriteAllText("$tmp\CheckLauncher.cs",$source)
    & $compiler /nologo /target:exe "/out:$exe" "$tmp\CheckLauncher.cs"
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo compilar la sonda de arranque' }
    $report = @{
        edicion = 13
        build = 10
        pal_hz = 60
        graficos = 'luces-03.1'
        recomp = 'v1.2.0'
        commit = '678b5e8f3d6802413824b8d64e9f2c38cbfc98d8'
        exe = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
    }

    # Ejecutar la funcion real de seleccion sin iniciar la instalacion.
    $end = $startup.IndexOf('$game=Get-Game',[StringComparison]::Ordinal)
    if ($end -le 0) { throw 'No se encontro el selector de instalacion' }
    . ([scriptblock]::Create($startup.Substring(0,$end)))
    if (Get-Game) { throw 'Inicio incorrecto con cache vacia' }
    [IO.File]::WriteAllText("$pin\destino.txt",$dest)
    foreach ($case in @(@{build=9}, @{graficos='0d5644786ca1'})) {
        $other = $report.Clone()
        foreach ($key in $case.Keys) { $other[$key] = $case[$key] }
        [IO.File]::WriteAllText($manifest, ($other | ConvertTo-Json))
        if (Get-Game) { throw 'Se acepto una version anterior' }
    }
    [IO.File]::WriteAllText($manifest, ($report | ConvertTo-Json))
    if ((Get-Game) -ne "$dest\JUGAR.cmd") { throw 'No se detecto el lanzador de RC5' }

    # Probar ambos CMD encadenados. Sin carga ZIP, no es posible instalar.
    $outer = $template.Replace('@POWERSHELL@',$startup).Replace("`r`n","`n").Replace("`n","`r`n")
    [IO.File]::WriteAllText("$tmp\JUGAR.cmd",$outer,[Text.Encoding]::ASCII)
    $env:MGS_GRAPHICS = '0'
    $env:MGS_GEOMETRY = '1'
    $env:MGS_MATERIALS = '0'
    Push-Location -LiteralPath $tmp
    try {
        & $env:ComSpec /d /c 'JUGAR.cmd <nul'
        if ($LASTEXITCODE -ne 0) { throw "Fallo del lanzador. Codigo $LASTEXITCODE" }
        if ([IO.File]::ReadAllText("$bin\arranque.ok") -ne 'OK') { throw 'Fallo de la sonda' }
    } finally { Pop-Location }
    Write-Host 'RC5 verificada. Cache aislada, JUGAR.cmd, luces, mando y datos del usuario.'
} finally {
    foreach ($key in $original.Keys) { [Environment]::SetEnvironmentVariable($key,$original[$key]) }
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
}
