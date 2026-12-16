# Levanta ARQ-AI en modo desarrollo: backend FastAPI (:8000) + Vite (:5173).
#
# Uso:
#   .\scripts\dev.ps1
#   .\scripts\dev.ps1 -Open        # abre el navegador al estar listo
#   .\scripts\dev.ps1 -NoFrontend  # solo backend (sirve /app/ si existe el build)
#
# Ctrl+C detiene ambos procesos. Ollama es opcional: si no esta activo,
# la interfaz muestra el aviso correspondiente.

[CmdletBinding()]
param(
    [switch]$Open,
    [switch]$NoFrontend
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "No existe .venv. Ejecuta primero .\scripts\setup.ps1"
}
if (-not (Test-Path ".env")) {
    throw "No existe .env. Ejecuta primero .\scripts\setup.ps1"
}
if (-not $NoFrontend -and -not (Test-Path (Join-Path $root "apps\frontend\node_modules"))) {
    throw "Faltan dependencias del frontend. Ejecuta .\scripts\setup.ps1"
}

try {
    $ollama = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 2
    $modelCount = @($ollama.models).Count
    Write-Host "Ollama activo ($modelCount modelos disponibles)." -ForegroundColor Green
}
catch {
    Write-Host "Ollama no responde en :11434. El analisis DXF funciona; el chat mostrara un aviso." -ForegroundColor Yellow
    Write-Host "Para habilitarlo: ollama serve" -ForegroundColor Yellow
}

$backendArgs = @(
    "-m", "uvicorn", "app.main:app",
    "--app-dir", "apps/backend",
    "--host", "127.0.0.1",
    "--port", "8000",
    "--reload"
)

Write-Host ""
Write-Host "Backend: http://127.0.0.1:8000 (docs en /docs)" -ForegroundColor Cyan
$backend = Start-Process -FilePath $python -ArgumentList $backendArgs -WorkingDirectory $root -PassThru -NoNewWindow

try {
    $ready = $false
    for ($attempt = 1; $attempt -le 20; $attempt++) {
        Start-Sleep -Milliseconds 500
        try {
            Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health" -TimeoutSec 2 | Out-Null
            $ready = $true
            break
        }
        catch {
            if ($backend.HasExited) { break }
        }
    }
    if (-not $ready) {
        throw "El backend no respondio en 10 segundos. Revisa los logs de uvicorn."
    }
    Write-Host "Backend listo." -ForegroundColor Green

    if ($NoFrontend) {
        $appUrl = "http://127.0.0.1:8000/app/"
        Write-Host "Interfaz integrada: $appUrl (requiere npm run build)" -ForegroundColor Cyan
        if ($Open) { Start-Process $appUrl | Out-Null }
        Write-Host "Presiona Ctrl+C para detener el backend."
        Wait-Process -Id $backend.Id
    }
    else {
        Write-Host "Frontend: http://127.0.0.1:5173" -ForegroundColor Cyan
        if ($Open) {
            Start-Sleep -Seconds 2
            Start-Process "http://127.0.0.1:5173/" | Out-Null
        }
        Push-Location (Join-Path $root "apps\frontend")
        try {
            & npm.cmd run dev
        }
        finally {
            Pop-Location
        }
    }
}
finally {
    if ($backend -and -not $backend.HasExited) {
        Write-Host "Deteniendo backend..." -ForegroundColor Yellow
        & taskkill.exe /PID $backend.Id /T /F 2>$null | Out-Null
    }
}
