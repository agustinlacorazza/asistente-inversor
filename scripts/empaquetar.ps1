<#
.SYNOPSIS
    Empaqueta Inversor con PyInstaller, genera TERCEROS.txt, ejecuta --autoprueba y analiza con Defender (pasos 3-6 de 10 §7.6).
#>
param(
    [string]$NombrePaquete = "Inversor",
    [string]$Version = "",
    [switch]$ConstruirInterfaz
)

$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")

Push-Location $raiz
try {
    $env:UV_CACHE_DIR = if ($env:UV_CACHE_DIR) { $env:UV_CACHE_DIR } else { Join-Path $raiz ".uv-cache" }
    & uv sync --frozen --group empaquetado --group dev
    if ($LASTEXITCODE -ne 0) { throw "uv sync falló ($LASTEXITCODE)" }

    if ($ConstruirInterfaz -or (Test-Path (Join-Path $raiz "interfaz\package.json"))) {
        if (Test-Path (Join-Path $raiz "interfaz\package.json")) {
            & npm --prefix (Join-Path $raiz "interfaz") run build
            if ($LASTEXITCODE -ne 0) { throw "npm run build falló ($LASTEXITCODE)" }
        }
    }

    if (-not $Version) {
        $Version = (& uv run python -c "import inversor; print(inversor.__version__)").Trim()
        if ($LASTEXITCODE -ne 0 -or -not $Version) { throw "No se pudo leer inversor.__version__" }
    }

    if ($Version -match "^(\d+)\.(\d+)\.(\d+)(?:[^\d]*(\d+))?") {
        $vTupla = "($($Matches[1]), $($Matches[2]), $($Matches[3]), $(if ($Matches[4]) { $Matches[4] } else { 0 }))"
    } else {
        $vTupla = "(1, 0, 0, 0)"
    }

    New-Item -ItemType Directory -Force -Path (Join-Path $raiz "build") | Out-Null
    $terceros = Join-Path $raiz "build\TERCEROS.txt"
    & uv run python (Join-Path $raiz "scripts\terceros.py") --salida $terceros
    if ($LASTEXITCODE -ne 0) { throw "terceros.py falló ($LASTEXITCODE)" }

    $plantilla = Get-Content (Join-Path $raiz "empaquetado\version_info.plantilla") -Raw -Encoding UTF8
    $versionArchivo = Join-Path $raiz "build\version_info.py"
    $contenidoVersion = $plantilla.
        Replace("{VERSION_TUPLA}", $vTupla).
        Replace("{VERSION_TEXTO}", $Version).
        Replace("{NOMBRE_APP}", $NombrePaquete).
        Replace("{NOMBRE_EXE}", "$NombrePaquete.exe")
    Set-Content -Path $versionArchivo -Value $contenidoVersion -Encoding UTF8

    $distCarpeta = Join-Path $raiz "dist\$NombrePaquete"
    if (Test-Path $distCarpeta) {
        Remove-Item -Recurse -Force $distCarpeta
    }

    $env:INVERSOR_PACK_NAME = $NombrePaquete
    $env:INVERSOR_VERSION = $Version
    $env:INVERSOR_TERCEROS = $terceros
    $env:INVERSOR_VERSION_FILE = $versionArchivo

    & uv run pyinstaller --noconfirm --clean --workpath (Join-Path $raiz "build\pyi") --distpath (Join-Path $raiz "dist") (Join-Path $raiz "empaquetado\inversor.spec")
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller falló ($LASTEXITCODE)" }

    $exe = Join-Path $distCarpeta "$NombrePaquete.exe"
    if (-not (Test-Path $exe)) { throw "Falta ejecutable generado en $exe" }

    $autoJson = Join-Path $env:TEMP "autoprueba-$NombrePaquete.json"
    Remove-Item -Force -ErrorAction SilentlyContinue $autoJson
    $datosPrevios = $env:INVERSOR_DATOS
    Remove-Item Env:INVERSOR_DATOS -ErrorAction SilentlyContinue
    $env:INVERSOR_PACK_ID = $NombrePaquete
    try {
        $procAuto = Start-Process -FilePath $exe -ArgumentList @("--autoprueba", $autoJson) -Wait -PassThru
        $rcAuto = $procAuto.ExitCode
    } finally {
        Remove-Item Env:INVERSOR_PACK_ID -ErrorAction SilentlyContinue
        if ($datosPrevios) { $env:INVERSOR_DATOS = $datosPrevios }
    }
    if ($rcAuto -ne 0) {
        $detalle = if (Test-Path $autoJson) { Get-Content $autoJson -Raw } else { "sin salida" }
        throw "--autoprueba falló (código $rcAuto): $detalle"
    }
    $datosAuto = Get-Content $autoJson -Raw | ConvertFrom-Json
    if (-not $datosAuto.ok -or [double]$datosAuto.duracion_s -gt 15.0) {
        throw "--autoprueba fuera de criterio: $(Get-Content $autoJson -Raw)"
    }
    Write-Host "Autoprueba OK ($($datosAuto.version), $($datosAuto.duracion_s)s)"

    $mpCmd = Join-Path $env:ProgramFiles "Windows Defender\MpCmdRun.exe"
    $winDefend = Get-Service WinDefend -ErrorAction SilentlyContinue
    if ($winDefend -and $winDefend.Status -eq "Running") {
        if (-not (Test-Path $mpCmd)) { throw "No se encontró MpCmdRun.exe en $mpCmd" }
        & $mpCmd -Scan -ScanType 3 -File $distCarpeta -DisableRemediation
        if ($LASTEXITCODE -ne 0) { throw "Microsoft Defender reportó código $LASTEXITCODE en $distCarpeta" }
        Write-Host "Defender limpio (código 0): $distCarpeta"
    } else {
        $avs = (Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntivirusProduct -ErrorAction SilentlyContinue |
            Where-Object { $_.displayName -ne "Windows Defender" } |
            Select-Object -ExpandProperty displayName) -join ", "
        if (-not $avs) { $avs = "antivirus de terceros / servicio WinDefend detenido" }
        Write-Warning "WinDefend está detenido ($avs activo). Se omite MpCmdRun.exe; verificá $distCarpeta con tu antivirus antes de distribuir."
    }
} finally {
    Remove-Item Env:INVERSOR_PACK_NAME -ErrorAction SilentlyContinue
    Remove-Item Env:INVERSOR_VERSION -ErrorAction SilentlyContinue
    Remove-Item Env:INVERSOR_TERCEROS -ErrorAction SilentlyContinue
    Remove-Item Env:INVERSOR_VERSION_FILE -ErrorAction SilentlyContinue
    Pop-Location
}
