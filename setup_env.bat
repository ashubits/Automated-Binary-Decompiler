@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo      Malware Analysis report Decompiler - Environment Setup
echo ============================================================

:: 1. Check for Python
echo [*] Checking for Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Python is not installed or not in PATH.
    echo [*] Attempting to install Python via winget...
    winget install Python.Python.3.11 --silent --accept-package-agreements --accept-source-agreements
    if !errorlevel! neq 0 (
        echo [!] Automatic installation failed. Please install Python 3.11 manually.
    ) else (
        echo [+] Python installation triggered successfully.
    )
) else (
    echo [+] Python found.
)

:: 2. Check for Java (JDK 21 required for Ghidra 12)
echo [*] Checking for Java JDK 21...
java -version 2>&1 | findstr /i "21." >nul
if %errorlevel% neq 0 (
    echo [!] Java JDK 21 is not installed or not in PATH.
    echo [*] Attempting to install Microsoft OpenJDK 21 via winget...
    winget install Microsoft.OpenJDK.21 --silent --accept-package-agreements --accept-source-agreements
    if !errorlevel! neq 0 (
        echo [!] Automatic installation failed. Please install JDK 21 manually from:
        echo     https://learn.microsoft.com/en-us/java/openjdk/download
    ) else (
        echo [+] Java installation triggered successfully.
    )
) else (
    echo [+] Java JDK 21 found.
)

:: 3. Check for Toolchain
echo [*] Checking for Decompiler Toolset...
if not exist "tools\ghidra\support\analyzeHeadless.bat" (
    echo [!] Ghidra not found in tools\ghidra.
) else (
    echo [+] Ghidra found.
)

if not exist "tools\dnSpy\dnSpy.Console.exe" (
    echo [!] dnSpy not found in tools\dnSpy.
) else (
    echo [+] dnSpy found.
)

:: 4. Create required directories
echo [*] Ensuring project directories exist...
if not exist "samples" mkdir "samples"
if not exist "output" mkdir "output"
if not exist "temp" mkdir "temp"
if not exist "logs" mkdir "logs"

echo ============================================================
echo Setup check complete. 
echo Please restart your terminal to update PATH variables.
echo ============================================================
pause
