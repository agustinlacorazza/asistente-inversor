<#
.SYNOPSIS
    Prueba automática de empaquetado, instalación, actualización con delta, esquema futuro y desinstalación (`11` §10.2).
    Nunca toca %APPDATA%\Inversor, %LOCALAPPDATA%\Inversor ni publicaciones\.
#>
$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")

$tmp = Join-Path $env:TEMP "inversor-prueba-e7b-$PID"
$canal = Join-Path $tmp "canal"
$datos = Join-Path $tmp "datos"
$instalado = Join-Path $tmp "instalado"
$v1Copia = Join-Path $tmp "v1_copia"
$localPrueba = Join-Path $env:LOCALAPPDATA "InversorPrueba"

$initPy = Join-Path $raiz "codigo\inversor\__init__.py"
$migrPy = Join-Path $raiz "codigo\inversor\adaptadores\base\migraciones.py"
$initOrigBytes = [IO.File]::ReadAllBytes($initPy)
$migrOrigBytes = [IO.File]::ReadAllBytes($migrPy)
$utf8NoBom = [Text.UTF8Encoding]::new($false)
$initOrig = $utf8NoBom.GetString($initOrigBytes)
$migrOrig = $utf8NoBom.GetString($migrOrigBytes)

Push-Location $raiz
try {
    $verBase = (& uv run python -c "import inversor; print(inversor.__version__.split('-')[0])").Trim()
    $v1 = "$verBase-prueba.1"
    $v2 = "$verBase-prueba.2"

    New-Item -ItemType Directory -Force -Path $canal, $datos, $instalado, $v1Copia | Out-Null
    $env:INVERSOR_PACK_ID = "InversorPrueba"
    & dotnet tool restore | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "dotnet tool restore falló" }

    Write-Host "[1/8] Construyendo v1 ($v1)..."
    [IO.File]::WriteAllText($initPy, ($initOrig -replace '__version__\s*=\s*"[^"]+"', "__version__ = `"$v1`""), $utf8NoBom)
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $raiz "scripts\empaquetar.ps1") -NombrePaquete "InversorPrueba" -Version $v1
    if ($LASTEXITCODE -ne 0) { throw "empaquetar v1 falló" }

    $vpkComun = @(
        "tool", "run", "vpk", "--", "pack",
        "--packId", "InversorPrueba",
        "--packTitle", "InversorPrueba",
        "--packAuthors", "Inversor",
        "--packDir", (Join-Path $raiz "dist\InversorPrueba"),
        "--mainExe", "InversorPrueba.exe",
        "--icon", (Join-Path $raiz "software\iconos\inversor.ico"),
        "--splashImage", (Join-Path $raiz "empaquetado\instalador.png"),
        "--shortcuts", "None",
        "--aumid", "Inversor.Prueba",
        "--channel", "prueba",
        "--runtime", "win-x64",
        "--outputDir", $canal,
        "--noPortable"
    )
    & dotnet @($vpkComun + @("--packVersion", $v1))
    if ($LASTEXITCODE -ne 0) { throw "vpk pack v1 falló" }

    Write-Host "[2/8] Autoprueba del binario construido v1..."
    $auto1 = Join-Path $tmp "auto1.json"
    $procA1 = Start-Process -FilePath (Join-Path $raiz "dist\InversorPrueba\InversorPrueba.exe") -ArgumentList @("--autoprueba", $auto1) -Wait -PassThru
    if ($procA1.ExitCode -ne 0) { throw "autoprueba v1 falló ($($procA1.ExitCode))" }

    Write-Host "[3/8] Instalando en silencio en $instalado..."
    $setup = Get-Item (Join-Path $canal "InversorPrueba-prueba-Setup.exe")
    Write-Host "Instalador de prueba: $($setup.Name) ($([math]::Round($setup.Length / 1MB, 2)) MB)"
    $procInst = Start-Process -FilePath $setup.FullName -ArgumentList @("--silent", "--installto", $instalado) -PassThru -Wait
    if ($procInst.ExitCode -ne 0) { throw "Setup.exe falló ($($procInst.ExitCode))" }
    $exeInst = Join-Path $instalado "current\InversorPrueba.exe"
    $updInst = Join-Path $instalado "Update.exe"
    if (-not (Test-Path $exeInst)) { throw "No se instaló $exeInst" }
    Copy-Item -Path (Join-Path $instalado "current\*") -Destination $v1Copia -Recurse -Force

    Write-Host "[4/8] Creando datos sintéticos..."
    $env:INVERSOR_DATOS = $datos
    @"
from inversor.adaptadores.base import RepositorioSQLite
r = RepositorioSQLite.abrir()
r.guardar_preferencia('version_anterior', '$v1')
r.conexion.execute("INSERT INTO corridas (fecha) VALUES ('2026-12-08')")
r.conexion.execute("INSERT INTO planes (corrida_id, fecha, perfil_riesgo, horizonte_meses, monto_ars, estado, json, creado) VALUES (1, '2026-12-08', 'moderado', 3, 100000.0, 'vigente', '{}', '2026-12-08T10:00:00Z')")
r.commit()
r.cerrar()
"@ | & uv run python -
    if ($LASTEXITCODE -ne 0) { throw "No se pudo crear la base sintética" }

    Write-Host "[5/8] Construyendo v2 ($v2) con migración de prueba y paquete de diferencias..."
    Remove-Item Env:INVERSOR_DATOS -ErrorAction SilentlyContinue
    [IO.File]::WriteAllText($initPy, ($initOrig -replace '__version__\s*=\s*"[^"]+"', "__version__ = `"$v2`""), $utf8NoBom)
    $extraMigr = "`nMIGRACIONES.append((900, [`"CREATE TABLE IF NOT EXISTS _prueba_actualizacion_e7b (id INTEGER PRIMARY KEY)`"]))`n"
    [IO.File]::WriteAllText($migrPy, ($migrOrig + $extraMigr), $utf8NoBom)
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $raiz "scripts\empaquetar.ps1") -NombrePaquete "InversorPrueba" -Version $v2
    if ($LASTEXITCODE -ne 0) { throw "empaquetar v2 falló" }
    & dotnet @($vpkComun + @("--packVersion", $v2))
    if ($LASTEXITCODE -ne 0) { throw "vpk pack v2 falló" }

    $delta = Get-ChildItem -Path $canal -Filter "InversorPrueba-$v2-prueba-delta.nupkg" -ErrorAction SilentlyContinue
    if (-not $delta) { throw "No se generó paquete de diferencias para $v2 en $canal" }
    Write-Host "Delta generado: $($delta.Name) ($([math]::Round($delta.Length / 1MB, 2)) MB)"

    Write-Host "[6/8] Ejecutando actualización automática desde carpeta local..."
    $env:INVERSOR_DATOS = $datos
    $salidaAct = Join-Path $tmp "actualizar.json"
    $procAct = Start-Process -FilePath $exeInst -ArgumentList @("--actualizar-prueba", $canal, $salidaAct) -Wait -PassThru
    if ($procAct.ExitCode -ne 0) { throw "--actualizar-prueba falló ($($procAct.ExitCode))" }

    $deadline = (Get-Date).AddSeconds(35)
    $verActual = ""
    while ((Get-Date) -lt $deadline) {
        Start-Sleep -Milliseconds 700
        $auto2 = Join-Path $tmp "auto2.json"
        Remove-Item -Force -ErrorAction SilentlyContinue $auto2
        try {
            $procA2 = Start-Process -FilePath $exeInst -ArgumentList @("--autoprueba", $auto2) -Wait -PassThru
            if ($procA2.ExitCode -eq 0 -and (Test-Path $auto2)) {
                $verActual = (Get-Content $auto2 -Raw | ConvertFrom-Json).version
                if ($verActual -eq $v2) { break }
            }
        } catch {}
    }
    if ($verActual -ne $v2) { throw "La versión instalada tras actualizar fue '$verActual' y se esperaba '$v2'" }

    # Verificar migración, datos intactos, respaldo y auditoría
    & uv run python -c @"
import sqlite3, pathlib
datos = pathlib.Path(r'$datos')
copias = list((datos / 'copias').glob('antes-de-actualizar-a-$v2-*'))
assert len(copias) >= 1, 'Falta respaldo antes-de-actualizar'
con = sqlite3.connect(datos / 'inversor.db')
assert con.execute('SELECT COUNT(*) FROM corridas').fetchone()[0] == 1
assert con.execute('SELECT COUNT(*) FROM planes').fetchone()[0] == 1
assert con.execute('SELECT MAX(version) FROM version_esquema').fetchone()[0] == 900
assert con.execute(\"SELECT 1 FROM sqlite_master WHERE type='table' AND name='_prueba_actualizacion_e7b'\").fetchone()
assert con.execute(\"SELECT COUNT(*) FROM auditoria WHERE accion='app.actualizada'\").fetchone()[0] >= 1
con.close()
print('Verificación v2 OK: respaldo =', copias[0].name)
"@
    if ($LASTEXITCODE -ne 0) { throw "Verificación de base migrada v2 falló" }

    Write-Host "[7/8] Verificando protección de esquema (v1 contra base v2)..."
    $autoEsq = Join-Path $tmp "auto_esquema.json"
    $procEsq = Start-Process -FilePath (Join-Path $v1Copia "InversorPrueba.exe") -ArgumentList @("--autoprueba", $autoEsq) -Wait -PassThru
    if ($procEsq.ExitCode -ne 2) { throw "v1 tenía que rechazar la base v2 con código 2 y devolvió $($procEsq.ExitCode)" }
    $objEsq = Get-Content $autoEsq -Raw | ConvertFrom-Json
    if ($objEsq.codigo -ne "esquema_futuro") { throw "Código inesperado: $($objEsq.codigo)" }

    Write-Host "[8/8] Desinstalando InversorPrueba y comprobando datos intactos..."
    $procUn = Start-Process -FilePath $updInst -ArgumentList @("--uninstall", "-s") -PassThru -Wait
    if ($procUn.ExitCode -ne 0) { throw "Desinstalación falló ($($procUn.ExitCode))" }
    if (Test-Path (Join-Path $instalado "current\InversorPrueba.exe")) { throw "La app no desapareció al desinstalar" }
    if (-not (Test-Path (Join-Path $datos "inversor.db"))) { throw "La base temporal desapareció al desinstalar" }

    Write-Host "=== PRUEBA COMPLETA DE ACTUALIZACIÓN EN VERDE ($v1 -> $v2) ==="
} finally {
    Remove-Item Env:INVERSOR_DATOS -ErrorAction SilentlyContinue
    Remove-Item Env:INVERSOR_PACK_ID -ErrorAction SilentlyContinue
    [IO.File]::WriteAllBytes($initPy, $initOrigBytes)
    [IO.File]::WriteAllBytes($migrPy, $migrOrigBytes)
    if (Test-Path $tmp) { Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $tmp }
    if (Test-Path $localPrueba) { Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $localPrueba }
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue (Join-Path $raiz "dist\InversorPrueba")
    Pop-Location
}
