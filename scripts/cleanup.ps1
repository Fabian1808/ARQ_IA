# Limpieza controlada de analisis y reportes antiguos de ARQ-AI.
#
# Uso:
#   .\scripts\cleanup.ps1                      # simulacion (no borra nada)
#   .\scripts\cleanup.ps1 -Days 30             # simulacion con otra antiguedad
#   .\scripts\cleanup.ps1 -Apply               # pide confirmacion CONFIRMAR
#   .\scripts\cleanup.ps1 -Apply -Yes          # sin confirmacion interactiva
#
# Conserva siempre los ultimos RETENTION_KEEP_LATEST analisis por archivo y
# nunca elimina originals/, manifiestos, proyectos ni archivos cargados.
# Respalde antes con .\scripts\backup.ps1 si tiene dudas.

[CmdletBinding()]
param(
    [int]$Days = -1,
    [int]$KeepLatest = -1,
    [switch]$Apply,
    [switch]$Yes
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "No existe .venv. Ejecuta primero .\scripts\setup.ps1"
}

$scriptArgs = @("scripts\cleanup.py")
if ($Days -ge 0) {
    $scriptArgs += @("--days", "$Days")
}
if ($KeepLatest -ge 0) {
    $scriptArgs += @("--keep-latest", "$KeepLatest")
}
if ($Apply) {
    $scriptArgs += "--apply"
}
if ($Yes) {
    $scriptArgs += "--yes"
}

Push-Location $root
try {
    & $python @scriptArgs
    if ($LASTEXITCODE -ne 0) {
        throw "La limpieza fallo o fue cancelada (codigo $LASTEXITCODE)."
    }
}
finally {
    Pop-Location
}
