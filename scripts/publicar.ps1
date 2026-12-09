<#
.SYNOPSIS
    Publica una nueva versión de Inversor en el canal local (publicaciones\) con Velopack (`10` §7.6).
#>
param(
    [string]$Rama = "",
    [string]$Canal = "estable",
    [string]$Salida = "",
    [string]$SignParams = "",
    [string]$AzureTrustedSignFile = "",
    [switch]$Completa
)

$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")

Push-Location $raiz
try {
    if ($Rama) {
        & git checkout main
        if ($LASTEXITCODE -ne 0) { throw "No se pudo cambiar a main" }
        & git merge --ff-only $Rama
        if ($LASTEXITCODE -ne 0) { throw "No se pudo unir $Rama con --ff-only" }
    }

    $ramaActual = (& git rev-parse --abbrev-ref HEAD).Trim()
    if ($ramaActual -ne "main") {
        throw "publicar.ps1 solo publica desde main (actual: $ramaActual)"
    }
    $sucio = & git status --porcelain
    if ($sucio) {
        throw "El árbol de git tiene cambios sin commitear."
    }

    $version = (& uv run python -c "import inversor; print(inversor.__version__)").Trim()
    if (-not $version) { throw "No se pudo leer inversor.__version__" }

    $salidaDir = if ($Salida) { $Salida } else { Join-Path $raiz "publicaciones" }
    New-Item -ItemType Directory -Force -Path $salidaDir | Out-Null
    $nupkgExistente = Get-ChildItem -Path $salidaDir -Filter "Inversor-$version-*" -ErrorAction SilentlyContinue
    if ($nupkgExistente) {
        throw "La versión $version ya está publicada en $salidaDir (nunca se pisa)."
    }

    $novedades = Join-Path $raiz "NOVEDADES.md"
    $primeraLineaVer = (& uv run python -c "from pathlib import Path; from inversor.aplicacion.actualizaciones import leer_secciones_novedades; s = leer_secciones_novedades(Path('NOVEDADES.md')); print(s[0][0] if s else '')").Trim()
    if ($primeraLineaVer -ne $version) {
        throw "La primera sección de NOVEDADES.md ($primeraLineaVer) no coincide con __version__ ($version)."
    }

    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $raiz "scripts\verificar.ps1")
    if ($LASTEXITCODE -ne 0) { throw "verificar.ps1 falló ($LASTEXITCODE)" }

    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $raiz "scripts\empaquetar.ps1") -NombrePaquete "Inversor" -Version $version -ConstruirInterfaz
    if ($LASTEXITCODE -ne 0) { throw "empaquetar.ps1 falló ($LASTEXITCODE)" }

    if ($Completa) {
        & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $raiz "scripts\probar_actualizacion.ps1")
        if ($LASTEXITCODE -ne 0) { throw "probar_actualizacion.ps1 falló ($LASTEXITCODE)" }
    }

    & dotnet tool restore
    if ($LASTEXITCODE -ne 0) { throw "dotnet tool restore falló" }

    $notasTmp = Join-Path $raiz "build\notas-$version.md"
    & uv run python -c "from pathlib import Path; from inversor.aplicacion.actualizaciones import notas_version_novedades; Path(r'$notasTmp').write_text(notas_version_novedades('$version', Path('NOVEDADES.md')) or '', encoding='utf-8')"

    $vpkArgs = @(
        "tool", "run", "vpk", "--", "pack",
        "--packId", "Inversor",
        "--packTitle", "Inversor",
        "--packAuthors", "Inversor",
        "--packVersion", $version,
        "--packDir", (Join-Path $raiz "dist\Inversor"),
        "--mainExe", "Inversor.exe",
        "--icon", (Join-Path $raiz "software\iconos\inversor.ico"),
        "--splashImage", (Join-Path $raiz "empaquetado\instalador.png"),
        "--shortcuts", "Desktop,StartMenuRoot",
        "--aumid", "Inversor.Aplicacion",
        "--releaseNotes", $notasTmp,
        "--channel", $Canal,
        "--runtime", "win-x64",
        "--outputDir", $salidaDir,
        "--noPortable"
    )
    if ($SignParams) { $vpkArgs += @("--signParams", $SignParams) }
    if ($AzureTrustedSignFile) { $vpkArgs += @("--azureTrustedSignFile", $AzureTrustedSignFile) }

    & dotnet @vpkArgs
    if ($LASTEXITCODE -ne 0) { throw "vpk pack falló ($LASTEXITCODE)" }

    $setup = Get-ChildItem -Path $salidaDir -Filter "Inversor-$Canal-Setup.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
    $delta = Get-ChildItem -Path $salidaDir -Filter "Inversor-$version-$Canal-delta.nupkg" -ErrorAction SilentlyContinue | Select-Object -First 1
    Write-Host "=== PUBLICACIÓN COMPLETA ==="
    Write-Host "Versión: $version"
    if ($setup) { Write-Host "Instalador: $($setup.FullName) ($([math]::Round($setup.Length / 1MB, 2)) MB)" }
    if ($delta) { Write-Host "Paquete delta: $($delta.FullName) ($([math]::Round($delta.Length / 1MB, 2)) MB)" } else { Write-Host "Paquete delta: N/A (primera versión)" }
} finally {
    Pop-Location
}
