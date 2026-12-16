# Crea un respaldo verificable de data/ (base SQLite + proyectos) en backups/.
#
# Uso:
#   .\scripts\backup.ps1
#   .\scripts\backup.ps1 -Output D:\respaldos -Label antes-de-cambios
#   .\scripts\backup.ps1 -DataDir data
#
# El backend puede seguir en ejecucion: las bases SQLite se copian con la API
# de respaldo en linea. Si DATABASE_URL apunta a PostgreSQL, el respaldo solo
# cubre los archivos de data/ y lo advierte (use pg_dump para la base).

[CmdletBinding()]
param(
    [string]$Output = "backups",
    [string]$DataDir = "data",
    [string]$Label = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "No existe .venv. Ejecuta primero .\scripts\setup.ps1"
}

$scriptArgs = @(
    "scripts\backup_restore.py", "backup",
    "--data-dir", $DataDir,
    "--output", $Output,
    "--env-file", ".env"
)
if ($Label) {
    $scriptArgs += @("--label", $Label)
}

Push-Location $root
try {
    & $python @scriptArgs
    if ($LASTEXITCODE -ne 0) {
        throw "El respaldo fallo (codigo $LASTEXITCODE)."
    }
}
finally {
    Pop-Location
}
