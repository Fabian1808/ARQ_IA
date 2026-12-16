# Restaura un respaldo ZIP de ARQ-AI en data/ tras validar rutas, checksums e
# integridad SQLite. Detenga el backend antes de restaurar.
#
# Uso:
#   .\scripts\restore.ps1 backups\arqai-backup-20261216-101500.zip
#   .\scripts\restore.ps1 backups\arqai-backup-....zip -Force
#   .\scripts\restore.ps1 backups\arqai-backup-....zip -DataDir D:\datos\arqai -Force
#
# Sin -Force se niega si data/ no esta vacio. Con -Force guarda antes un
# respaldo de seguridad en backups\pre-restore\ (salvo -NoPreRestoreBackup).

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Archive,
    [string]$DataDir = "data",
    [switch]$Force,
    [switch]$NoPreRestoreBackup
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "No existe .venv. Ejecuta primero .\scripts\setup.ps1"
}

$scriptArgs = @(
    "scripts\backup_restore.py", "restore", $Archive,
    "--data-dir", $DataDir,
    "--env-file", ".env"
)
if ($Force) {
    $scriptArgs += "--force"
}
if ($NoPreRestoreBackup) {
    $scriptArgs += "--no-pre-restore-backup"
}

Push-Location $root
try {
    & $python @scriptArgs
    if ($LASTEXITCODE -ne 0) {
        throw "La restauracion fallo (codigo $LASTEXITCODE)."
    }
}
finally {
    Pop-Location
}
