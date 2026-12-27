@echo off
setlocal
title Respaldar ARQ-AI
cd /d "%~dp0"

echo.
echo ============================================
echo   ARQ-AI - Respaldo de proyectos y datos
echo ============================================
echo.

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\backup.ps1"
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if "%EXIT_CODE%"=="0" (
    echo Respaldo completado. Revisa la carpeta "backups".
) else (
    echo [ERROR] El respaldo fallo (codigo %EXIT_CODE%).
)
echo.
pause
exit /b %EXIT_CODE%
