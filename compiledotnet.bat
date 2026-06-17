@echo off
setlocal enabledelayedexpansion

:: --- CONFIGURATION ---
set "PYTHON_EXE=python"
set "SCRIPT_PATH=C:\Project-Decompiler\scripts\decompile_dotnet.py"
set "SAMPLE_DIR=C:\Project-Decompiler\samples"

echo ==================================================
echo Malware Analysis report: Batch Decompilation Started
echo ==================================================

:: Loop through the SHA-256 hashes from your list
for %%h in (
"e53f91a7121b5a3a51d33298926353341f06a812ee2811ddd7fb454428d6ef93"
"58be471fe30a2bae87665fba422e468b0ff6a2b0fff0293db6b97356810303fd"
"2ede11b1a007bfe8bc1e01cc38badf3a11ec9d8beeea332484e4f38b9372824b"
"fca7b2930d1e7ca2701bd6f96309aa8cb3a91831b194a22cb5a01674341ab659"
"73ea1789549283d04b601eddee9b945c6acedd813c20a9399cd8a27c0219da34"
"2acc18f550ed76c02b6b52480c8063f101150671a777a75f4ed1ce8fdf501809"
"d4c62215df74753371db33a19a69fccdc4b375c893a4b7f8b30172710fbd4cfa"
"6cce73ec191a3fa382ea3fce157b2cc21d5decd71db0193e07d184a5adf9b462"
"8c295763d1f6ae3cd31cefdd354dbe2208d06f5a7bb5f947d6e044da015fdf88"
"a9fbc8d8cace2c2d0fd253f7e70b012457ae9665bf8c19ed7604b00a0b819388"
"a3003d38cb630a05180f512e9195af0148770caee1f45d340f99e79f45b9302c"
"0068712434bda717df0d783b560b312854cb7dd4cf07891fa388432717b79a45"
"3deab24eb0789b5ceccaab959401f90b9da6cbcffdca824c1600d3e76bdae789"
"f9889210ed894d5da3930689339cc617fb73555d0668542665fd3b0a3a83f319"
"68feb068d998a2e068bbd3e804375ec968c71ef6c5ca3e20cce1538132cdc89b"
"40b3cb2a210fafdaabdebefe1430862bd1192a80fcde84f51ceb387136d1410c"
"1aebbb422db0bd827c25bef6d426ae748c69b421d91a914f90be48b39c01c660"
"c633934aad565bc42997938f8ae08ee93369370c5e3fe268c8a9d37944b2bf4e"
"119a44dd1bb94d0992142400a44237a5e117eddebf63e39191d9af9f364d3519"
"c985f6299a7f95022c204ec68758fca302a702b230b229ed2cd61dc53896908c"
) do (
    echo.
    echo [+] Triggering Python for: %%~h
    
    :: Call the Python script with the full path to the sample
    %PYTHON_EXE% "%SCRIPT_PATH%" "%SAMPLE_DIR%\%%~h"
    
    if !errorlevel! neq 0 (
        echo [!] Python script returned an error for %%~h
    )
)

echo.
echo ==================================================
echo All Tasks Completed.
echo ==================================================
pause