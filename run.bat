@echo off
title Malware Analysis - Project Decompiler Orchestrator
color 0E

echo ===========================================================================
echo            MALWARE ANALYSIS - PROJECT DECOMPILER ORCHESTRATOR
echo ===========================================================================
echo.

:: Ensure working directory context is mapped correctly to the project root
set "BASE_DIR=%~dp0"
cd /d "%BASE_DIR%"

echo [*] Starting project decompiler orchestrator...
echo.

python scripts\orchestrate_decompile.py %*

echo.
if %errorlevel% neq 0 (
    echo [!] Project Decompiler failed with error code %errorlevel%.
) else (
    echo [✓] Project Decompiler executed successfully.
)
echo.
pause
