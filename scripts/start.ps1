# Inicia ARQ-AI para uso normal en Windows (doble clic via "Iniciar ARQ-AI.bat").
#
# Que hace:
#   1. Si falta el entorno (.venv, .env o node_modules), ejecuta scripts\setup.ps1.
#   2. Si falta el build de la interfaz o hay cambios nuevos, compila apps\frontend\dist.
#   3. Aplica migraciones pendientes (alembic upgrade head).
#   4. Si ARQ-AI ya esta abierto en :8000, abre el navegador y termina.
#   5. Inicia el servidor local en http://127.0.0.1:8000/app/ y abre el navegador.
#
# Uso:
#   .\scripts\start.ps1
#   .\scripts\start.ps1 -NoBrowser
#   .\scripts\start.ps1 -Port 8000

[CmdletBinding()]
param(
    [int]$Port = 8000,
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$appUrl = "http://127.0.0.1:$Port/app/"
$healthUrl = "http://127.0.0.1:$Port/api/v1/health"
$python = Join-Path $root ".venv\Scripts\python.exe"
$frontend = Join-Path $root "apps\frontend"
$nodeModules = Join-Path $frontend "node_modules"
$distIndex = Join-Path $frontend "dist\index.html"

function Write-Step([string]$Message) {
    Write-Host ""
    Write-Host "== $Message" -ForegroundColor Cyan
}

function Test-FrontendBuildStale {
    if (-not (Test-Path $distIndex)) {
        return $true
    }
    $distTime = (Get-Item $distIndex).LastWriteTimeUtc
    $watchPaths = @(
        (Join-Path $frontend "index.html"),
        (Join-Path $frontend "package.json"),
        (Join-Path $frontend "vite.config.ts"),
        (Join-Path $frontend "tsconfig.json")
    )
    foreach ($item in $watchPaths) {
        if ((Test-Path $item) -and ((Get-Item $item).LastWriteTimeUtc -gt $distTime)) {
            return $true
        }
    }
    $srcDir = Join-Path $frontend "src"
    if (Test-Path $srcDir) {
        $newer = Get-ChildItem -Path $srcDir -Recurse -File |
            Where-Object { $_.LastWriteTimeUtc -gt $distTime } |
            Select-Object -First 1
        if ($null -ne $newer) {
            return $true
        }
    }
    return $false
}

function Test-ServerReady {
    try {
        $health = Invoke-RestMethod -Uri $healthUrl -TimeoutSec 2
        return ($null -ne $health -and $health.status -eq "ok")
    }
    catch {
        return $false
    }
}

# 1. Instalacion inicial si falta el entorno.
$needsSetup = (-not (Test-Path $python)) -or (-not (Test-Path (Join-Path $root ".env"))) -or (-not (Test-Path $nodeModules))
if ($needsSetup) {
    Write-Step "Primera ejecucion: preparando ARQ-AI (puede tardar unos minutos)"
    & (Join-Path $root "scripts\setup.ps1")
    if ($LASTEXITCODE -ne 0) {
        throw "No se pudo completar la instalacion inicial."
    }
}

# 2. Compilar interfaz integrada si falta o quedo desactualizada.
if (Test-FrontendBuildStale) {
    Write-Step "Preparando la interfaz web"
    if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
        throw "No se encontro npm. Descarga e instala Node.js LTS desde https://nodejs.org/ y vuelve a intentar."
    }
    Push-Location $frontend
    try {
        & npm.cmd run build
        if ($LASTEXITCODE -ne 0) {
            throw "No se pudo compilar la interfaz web."
        }
    }
    finally {
        Pop-Location
    }
}

# 3. Asegurar base de datos actualizada.
Write-Step "Verificando base de datos local"
& $python -m alembic upgrade head
if ($LASTEXITCODE -ne 0) {
    throw "No se pudieron aplicar las migraciones de la base de datos."
}

# 4. Evitar error si ARQ-AI ya esta abierto en otra ventana.
if (Test-ServerReady) {
    Write-Host ""
    Write-Host "ARQ-AI ya esta abierto en $appUrl" -ForegroundColor Green
    if (-not $NoBrowser) {
        Start-Process $appUrl | Out-Null
    }
    exit 0
}

# 5. Estado opcional de Ollama.
try {
    $ollama = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 2
    $modelCount = @($ollama.models).Count
    Write-Host "Asistente local (Ollama): activo ($modelCount modelos)." -ForegroundColor Green
}
catch {
    Write-Host "Asistente local (Ollama): no detectado (opcional)." -ForegroundColor Yellow
    Write-Host "El analisis DXF, visor 2D y reportes funcionan igual sin Ollama." -ForegroundColor Yellow
}

# 6. Iniciar servidor local con la interfaz integrada.
Write-Step "Iniciando ARQ-AI en $appUrl"
$backendArgs = @(
    "-m", "uvicorn", "app.main:app",
    "--app-dir", "apps/backend",
    "--host", "127.0.0.1",
    "--port", "$Port"
)
$backend = Start-Process -FilePath $python -ArgumentList $backendArgs -WorkingDirectory $root -PassThru -NoNewWindow

try {
    $ready = $false
    for ($attempt = 1; $attempt -le 40; $attempt++) {
        Start-Sleep -Milliseconds 500
        if (Test-ServerReady) {
            $ready = $true
            break
        }
        if ($backend.HasExited) {
            break
        }
    }
    if (-not $ready) {
        throw "ARQ-AI no respondio a tiempo en el puerto $Port. Revisa el mensaje de arriba."
    }

    Write-Host ""
    Write-Host "ARQ-AI esta listo: $appUrl" -ForegroundColor Green
    Write-Host "Deja esta ventana abierta mientras trabajas." -ForegroundColor White
    Write-Host "Para cerrar ARQ-AI, presiona Ctrl+C o cierra esta ventana." -ForegroundColor White
    Write-Host ""

    if (-not $NoBrowser) {
        Start-Process $appUrl | Out-Null
    }

    Wait-Process -Id $backend.Id
}
finally {
    if ($backend -and -not $backend.HasExited) {
        Write-Host "Cerrando ARQ-AI..." -ForegroundColor Yellow
        & taskkill.exe /PID $backend.Id /T /F 2>$null | Out-Null
    }
}
