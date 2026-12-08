# Crea o quita un acceso directo de Inversor. Las rutas llegan como parametros: no se arma codigo con texto.
# Solo ASCII: Windows PowerShell 5.1 lee los archivos sin BOM con la pagina de codigos del sistema.
param(
    [Parameter(Mandatory = $true)][string]$Nombre,
    [string]$Objetivo,
    [string]$Programa,
    [string]$Icono,
    [string]$Carpeta,
    [ValidateSet('Escritorio', 'Inicio')][string]$Lugar = 'Escritorio',
    [switch]$Generar,
    [switch]$Quitar
)
$ErrorActionPreference = 'Stop'

$menu = $false
if (-not $Carpeta) {
    if ($Lugar -eq 'Escritorio') {
        $Carpeta = [Environment]::GetFolderPath('Desktop')
    } else {
        $Carpeta = Join-Path ([Environment]::GetFolderPath('Programs')) 'Inversor'
        $menu = $true
    }
}
$ruta = Join-Path $Carpeta ($Nombre + '.lnk')

if ($Quitar) {
    if (Test-Path -LiteralPath $ruta) { Remove-Item -LiteralPath $ruta }
    if ($menu -and (Test-Path -LiteralPath $Carpeta) -and -not (Get-ChildItem -LiteralPath $Carpeta -Force)) {
        Remove-Item -LiteralPath $Carpeta
    }
    exit 0
}

New-Item -ItemType Directory -Force -Path $Carpeta | Out-Null
$acceso = (New-Object -ComObject WScript.Shell).CreateShortcut($ruta)
$acceso.TargetPath = $Objetivo
$argumentos = '"' + $Programa + '"'
if ($Generar) { $argumentos += ' --generar' }
$acceso.Arguments = $argumentos
$acceso.WorkingDirectory = Split-Path -Parent $Programa
$acceso.IconLocation = $Icono + ',0'
$acceso.Description = 'Analisis mensual de inversiones'
$acceso.Save()
