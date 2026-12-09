<#
.SYNOPSIS
    Abre Inversor en modo desarrollo contra datos aislados (o una copia de tus datos reales).
#>
param(
    [switch]$ConCopiaDeMisDatos,
    [switch]$Generar
)

$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot

if ($ConCopiaDeMisDatos) {
    $destino = Join-Path $env:TEMP "inversor-dev-copia"
    if (Test-Path $destino) {
        Remove-Item -Recurse -Force $destino
    }
    New-Item -ItemType Directory -Path $destino -Force | Out-Null
    $origen = Join-Path $raiz "software\datos"
    if (Test-Path $origen) {
        Copy-Item -Path (Join-Path $origen "*") -Destination $destino -Recurse -Force
    }
    $env:INVERSOR_DATOS = $destino
} else {
    $destino = Join-Path $env:TEMP "inversor-dev"
    New-Item -ItemType Directory -Path $destino -Force | Out-Null
    $env:INVERSOR_DATOS = $destino
}

$env:INVERSOR_MODO = "desarrollo"

$argumentos = @("run", "python", "-m", "inversor.escritorio.principal")
if ($Generar) {
    $argumentos += "--generar"
}

Push-Location $raiz
try {
    & uv @argumentos
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
