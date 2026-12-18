# Ejecuta toda la verificacion de calidad de ARQ-AI.
#
# Uso:
#   .\scripts\check.ps1
#   .\scripts\check.ps1 -BackendOnly
#   .\scripts\check.ps1 -FrontendOnly
#   .\scripts\check.ps1 -WithE2E
#
# Falla con codigo distinto de cero si cualquier paso falla.

[CmdletBinding()]
param(
    [switch]$BackendOnly,
    [switch]$FrontendOnly,
    [switch]$WithE2E
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
$runBackend = -not $FrontendOnly
$runFrontend = -not $BackendOnly

if ($runBackend -and -not (Test-Path $python)) {
    throw "No existe .venv. Ejecuta primero .\scripts\setup.ps1"
}
if ($runFrontend -and -not (Test-Path (Join-Path $root "apps\frontend\node_modules"))) {
    throw "Faltan dependencias del frontend. Ejecuta .\scripts\setup.ps1"
}

function Invoke-Check {
    param(
        [string]$Name,
        [scriptblock]$Action
    )
    Write-Host ""
    Write-Host "== $Name" -ForegroundColor Cyan
    & $Action
    if ($LASTEXITCODE -ne 0) {
        throw "Fallo: $Name (codigo de salida $LASTEXITCODE)"
    }
}

if ($runBackend) {
    Invoke-Check "Backend: pytest" { & $python -m pytest -q }
    Invoke-Check "Backend: ruff" { & $python -m ruff check . }
    Invoke-Check "Backend: mypy" { & $python -m mypy . }
}

if ($runFrontend) {
    Push-Location (Join-Path $root "apps\frontend")
    try {
        Invoke-Check "Frontend: lint" { & npm.cmd run lint }
        Invoke-Check "Frontend: formato" { & npm.cmd run format:check }
        Invoke-Check "Frontend: typecheck" { & npm.cmd run typecheck }
        Invoke-Check "Frontend: tests" { & npm.cmd test }
        Invoke-Check "Frontend: build" { & npm.cmd run build }
        if ($WithE2E) {
            Invoke-Check "Frontend: e2e" { & npm.cmd run test:e2e }
        }
    }
    finally {
        Pop-Location
    }
}

Write-Host ""
Write-Host "TODO EN VERDE" -ForegroundColor Green
