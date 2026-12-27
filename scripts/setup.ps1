# Prepara el entorno local de ARQ-AI (Windows / PowerShell).
#
# Uso:
#   .\scripts\setup.ps1
#   .\scripts\setup.ps1 -UsePostgres
#   .\scripts\setup.ps1 -Force        # reinstala dependencias en un .venv existente
#   .\scripts\setup.ps1 -SkipFrontend
#
# El script es idempotente: no borra datos ni sobrescribe .env existente.

[CmdletBinding()]
param(
    [switch]$UsePostgres,
    [switch]$Force,
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Write-Step([string]$Message) {
    Write-Host ""
    Write-Host "== $Message" -ForegroundColor Cyan
}

function Find-PythonLauncher {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($version in @("3.13", "3.12", "3")) {
            & py "-$version" -c "import sys" 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) {
                return @{ Command = "py"; Arguments = @("-$version") }
            }
        }
    }
    if (Get-Command python -ErrorAction SilentlyContinue) {
        return @{ Command = "python"; Arguments = @() }
    }
    throw "No se encontro Python 3.12 o superior. Descargalo desde https://www.python.org/downloads/ y marca la casilla 'Add python.exe to PATH' durante la instalacion."
}

$venvPython = Join-Path $root ".venv\Scripts\python.exe"
$venvCreated = $false

if (-not (Test-Path $venvPython)) {
    Write-Step "Creando entorno virtual .venv"
    $launcher = Find-PythonLauncher
    $launcherArgs = $launcher.Arguments
    & $launcher.Command @launcherArgs -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el entorno virtual." }
    $venvCreated = $true
}

$python = $venvPython
& $python -c "import sys; assert sys.version_info >= (3, 12), sys.version" 2>$null
if ($LASTEXITCODE -ne 0) {
    throw "El entorno .venv no usa Python 3.12 o superior. Borra .venv y vuelve a ejecutar."
}

if ($venvCreated -or $Force) {
    Write-Step "Instalando dependencias de Python"
    & $python -m pip install --upgrade pip --disable-pip-version-check
    if ($LASTEXITCODE -ne 0) { throw "Fallo la actualizacion de pip." }
    & $python -m pip install -e ".[dev]" --disable-pip-version-check
    if ($LASTEXITCODE -ne 0) { throw "Fallo la instalacion de dependencias de Python." }
}
else {
    Write-Host "Dependencias de Python ya presentes (.venv). Usa -Force para reinstalar."
}

if (-not (Test-Path ".env")) {
    Write-Step "Creando .env a partir de .env.example"
    Copy-Item ".env.example" ".env"
    if (-not $UsePostgres) {
        $envContent = [System.IO.File]::ReadAllText((Join-Path $root ".env"))
        $envContent = $envContent.Replace(
            "DATABASE_URL=postgresql+psycopg://arqai:change_me@localhost:5432/arqai",
            "DATABASE_URL=sqlite:///./data/arqai_dev.db"
        )
        $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
        [System.IO.File]::WriteAllText((Join-Path $root ".env"), $envContent.TrimEnd(), $utf8NoBom)
        Write-Host "DATABASE_URL apunta a SQLite local (data/arqai_dev.db)." -ForegroundColor Yellow
    }
    Write-Host "Revisa .env y ajusta rutas, modelo de Ollama o credenciales si aplica."
}
else {
    Write-Host ".env ya existe; no se modifica."
}

Write-Step "Aplicando migraciones (alembic upgrade head)"
& $python -m alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw "Fallo la aplicacion de migraciones." }

if (-not $SkipFrontend) {
    $frontend = Join-Path $root "apps\frontend"
    if (-not (Test-Path (Join-Path $frontend "node_modules"))) {
        Write-Step "Instalando dependencias del frontend"
        if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
            throw "No se encontro npm. Descarga e instala Node.js LTS desde https://nodejs.org/ y vuelve a intentar."
        }
        Push-Location $frontend
        try {
            if (Test-Path "package-lock.json") {
                & npm.cmd ci --no-fund --no-audit
            }
            else {
                & npm.cmd install --no-fund --no-audit
            }
            if ($LASTEXITCODE -ne 0) { throw "Fallo la instalacion del frontend." }
        }
        finally {
            Pop-Location
        }
    }
    else {
        Write-Host "Dependencias del frontend ya presentes."
    }
}

Write-Step "Entorno listo"
Write-Host "Siguiente paso: .\scripts\dev.ps1"
Write-Host "Verificacion:   .\scripts\check.ps1"
Write-Host "Demo:           .\.venv\Scripts\python.exe scripts\demo_seed.py"
Write-Host "Asistente IA:   ollama serve  (modelo por defecto: qwen3.5:4b)"
