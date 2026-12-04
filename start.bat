@echo off
setlocal

rem ============================================================================
rem BaGua Windows launcher
rem
rem The actual launcher lives in start.ps1.  Keeping one implementation avoids
rem the cmd.exe and PowerShell launchers drifting apart.  Most importantly, this
rem wrapper never lets a double-clicked console disappear before an error can be
rem read.
rem ============================================================================

chcp 65001 >nul 2>&1
title BaGua System Launcher

set "SCRIPT_DIR=%~dp0"
set "POWERSHELL=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
set "RUN_DIR=%TEMP%\bagua_run"

if not exist "%RUN_DIR%" mkdir "%RUN_DIR%" >nul 2>&1

if not exist "%POWERSHELL%" (
    echo.
    echo [ERROR] Windows PowerShell was not found:
    echo         %POWERSHELL%
    echo.
    echo Press any key to close this window.
    pause >nul
    exit /b 1
)

if not exist "%SCRIPT_DIR%start.ps1" (
    echo.
    echo [ERROR] start.ps1 is missing from:
    echo         %SCRIPT_DIR%
    echo.
    echo Press any key to close this window.
    pause >nul
    exit /b 1
)

"%POWERSHELL%" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%start.ps1" %*
set "LAUNCH_EXIT=%ERRORLEVEL%"

if not "%LAUNCH_EXIT%"=="0" (
    echo.
    echo ============================================================
    echo [ERROR] BaGua did not start correctly. Exit code: %LAUNCH_EXIT%
    echo         The window has been kept open so the error can be read.
    echo.
    echo Backend log : %RUN_DIR%\backend.error.log
    echo Frontend log: %RUN_DIR%\frontend.error.log
    echo Launcher log: %RUN_DIR%\launcher.log
    echo ============================================================
    echo Press any key to close this window.
    pause >nul
)

endlocal & exit /b %LAUNCH_EXIT%
