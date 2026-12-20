param(
    [switch]$Rapido
)

$ErrorActionPreference = "Stop"
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")

$InicioTotal = Get-Date
$Resumen = New-Object System.Collections.Generic.List[string]

function Ejecutar-Paso {
    param(
        [string]$Numero,
        [string]$Nombre,
        [scriptblock]$Accion
    )
    Write-Host ""
    Write-Host "[$Numero] $Nombre" -ForegroundColor Cyan
    $t0 = Get-Date
    $global:LASTEXITCODE = 0
    & $Accion
    $codigo = $LASTEXITCODE
    if ($null -eq $codigo) { $codigo = 0 }
    if ($codigo -ne 0) {
        Write-Host "FALLÓ [$Numero] $Nombre (código $codigo)" -ForegroundColor Red
        exit $codigo
    }
    $seg = [math]::Round(((Get-Date) - $t0).TotalSeconds, 2)
    $Resumen.Add("[$Numero] $Nombre : OK (${seg}s)")
}

function Omitir-Paso {
    param([string]$Numero, [string]$Nombre, [string]$Motivo)
    Write-Host ""
    Write-Host "[$Numero] $Nombre — omitido: $Motivo" -ForegroundColor DarkGray
    $Resumen.Add("[$Numero] $Nombre : omitido ($Motivo)")
}

# [1] Sincronización de dependencias
if ($Rapido) {
    Omitir-Paso "1" "uv sync --frozen" "modo -Rapido"
} else {
    Ejecutar-Paso "1" "uv sync --frozen" { uv sync --frozen }
}

# [2] Formato y lint con ruff
Ejecutar-Paso "2" "ruff format --check y ruff check" {
    uv run ruff format --check codigo scripts
    if ($LASTEXITCODE -ne 0) { return }
    uv run ruff check codigo scripts
}

# [3] Tipado estático (mypy) desde E3
$TieneNucleoTipado = Test-Path "codigo/inversor/nucleo/dinero.py"
if ($TieneNucleoTipado) {
    Ejecutar-Paso "3" "mypy" { uv run mypy codigo/inversor/nucleo codigo/inversor/config }
} else {
    Omitir-Paso "3" "mypy" "todavía no existe nucleo/dinero.py tipado (E3)"
}

# [4] Contratos de capas (import-linter) desde E2
$PyprojectTexto = Get-Content "pyproject.toml" -Raw -ErrorAction SilentlyContinue
if ($PyprojectTexto -match "tool\.importlinter") {
    Ejecutar-Paso "4" "lint-imports" { uv run lint-imports }
} else {
    Omitir-Paso "4" "lint-imports" "todavía no existen capas (E2)"
}

# [5] Pruebas de Python
if ($Rapido) {
    Ejecutar-Paso "5" "pytest (-Rapido)" { uv run pytest -m "not red and not lento" }
} else {
    Ejecutar-Paso "5" "pytest" { uv run pytest }
}

# [6] Auditoría de dependencias Python
if ($Rapido) {
    Omitir-Paso "6" "pip-audit" "modo -Rapido"
} else {
    Ejecutar-Paso "6" "pip-audit" { uv run pip-audit }
}

# [7] Esquema OpenAPI desde E6
if (Test-Path "scripts/exportar_openapi.py") {
    Ejecutar-Paso "7" "OpenAPI" { uv run python scripts/exportar_openapi.py --verificar }
} else {
    Omitir-Paso "7" "OpenAPI" "todavía no existe scripts/exportar_openapi.py (E6)"
}

# [8]-[11] Interfaz
if (Test-Path "interfaz/package.json") {
    Ejecutar-Paso "8" "interfaz verificación" {
        npm --prefix interfaz ci --ignore-scripts
        if ($LASTEXITCODE -ne 0) { return }
        npm --prefix interfaz run verificar
    }
    if (-not $Rapido) {
        Ejecutar-Paso "9" "interfaz build" { npm --prefix interfaz run build }
        Ejecutar-Paso "10" "Playwright" {
            Push-Location interfaz
            try {
                npx playwright test
            } finally {
                Pop-Location
            }
        }
        Ejecutar-Paso "11" "npm audit" { npm --prefix interfaz audit --omit=dev --audit-level=high }
    } else {
        Omitir-Paso "9" "interfaz build" "modo -Rapido"
        Omitir-Paso "10" "Playwright" "modo -Rapido"
        Omitir-Paso "11" "npm audit" "modo -Rapido"
    }
} else {
    Omitir-Paso "8-11" "interfaz/" "todavía no existe interfaz/ (verificación web legada)"
    Ejecutar-Paso "8L" "interfaz legada (node --check y motor.prueba.js)" {
        Get-ChildItem "software/web/*.js" | ForEach-Object {
            node --check $_.FullName
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
        node software/web/pruebas/motor.prueba.js
    }
}

# [12] Validación de paleta (E11)
if (Test-Path "scripts/validar_paleta.py") {
    Ejecutar-Paso "12" "validar_paleta.py y generar_escalas.py --verificar" {
        uv run python scripts/generar_escalas.py --verificar
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        uv run python scripts/validar_paleta.py
    }
} else {
    Omitir-Paso "12" "validar_paleta.py" "todavía no existe scripts/validar_paleta.py (E11)"
}

# [13] Paridad de vectores del motor Python <-> TS (v4 Fase 3)
if (Test-Path "scripts/exportar_vectores_motor.py") {
    Ejecutar-Paso "13" "exportar_vectores_motor.py --verificar" { uv run python scripts/exportar_vectores_motor.py --verificar }
} else {
    Omitir-Paso "13" "exportar_vectores_motor.py" "todavía no existe scripts/exportar_vectores_motor.py"
}

$TotalSeg = [math]::Round(((Get-Date) - $InicioTotal).TotalSeconds, 2)
Write-Host ""
Write-Host "=== RESUMEN DE VERIFICACIÓN (${TotalSeg}s) ===" -ForegroundColor Green
$Resumen | ForEach-Object { Write-Host "  $_" }
exit 0
