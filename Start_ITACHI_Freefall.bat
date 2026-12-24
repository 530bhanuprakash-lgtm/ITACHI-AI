@echo off
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0bridges\freefall\start_all.ps1" %*
if errorlevel 1 (
    echo.
    echo ITACHI + Freefall exited with an error.
    pause
    exit /b 1
)
