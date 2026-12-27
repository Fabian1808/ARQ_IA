@echo off
setlocal
title ARQ-AI
cd /d "%~dp0"

echo.
echo ============================================
echo   ARQ-AI - Asistente local de Arquitectura
echo ============================================
echo.

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start.ps1"
set "EXIT_CODE=%ERRORLEVEL%"

if not "%EXIT_CODE%"=="0" (
    echo.
    echo [ERROR] ARQ-AI no pudo iniciarse (codigo %EXIT_CODE%).
    echo Revisa el mensaje de arriba y la guia en docs\user\GUIA_WINDOWS.md.
    echo.
    pause
)

exit /b %EXIT_CODE%
