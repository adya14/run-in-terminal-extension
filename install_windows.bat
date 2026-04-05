@echo off
:: ── install_windows.bat ────────────────────────────────────────────────────
:: Installs the native messaging host for "Select → Run in Terminal" on Windows.
:: Run as Administrator: install_windows.bat <your-extension-id>
:: ──────────────────────────────────────────────────────────────────────────

setlocal enabledelayedexpansion

set "EXTENSION_ID=%~1"
if "%EXTENSION_ID%"=="" (
    echo Usage: install_windows.bat ^<your-chrome-extension-id^>
    echo   Find your ID at chrome://extensions after loading the unpacked extension.
    pause
    exit /b 1
)

set "INSTALL_DIR=C:\Program Files\RunInTerminal"
set "MANIFEST_NAME=com.select.runterminal"
set "REG_KEY=HKCU\Software\Google\Chrome\NativeMessagingHosts\%MANIFEST_NAME%"
set "MANIFEST_PATH=%INSTALL_DIR%\%MANIFEST_NAME%.json"
set "SCRIPT_DIR=%~dp0"

echo -- Creating install directory: %INSTALL_DIR%
mkdir "%INSTALL_DIR%" 2>nul

echo -- Copying native host script
copy /Y "%SCRIPT_DIR%run_in_terminal_windows.py" "%INSTALL_DIR%\" >nul

echo -- Writing native messaging manifest
(
    echo {
    echo   "name": "%MANIFEST_NAME%",
    echo   "description": "Run selected text in Terminal",
    echo   "path": "%INSTALL_DIR%\\run_in_terminal_windows.py",
    echo   "type": "stdio",
    echo   "allowed_origins": [
    echo     "chrome-extension://%EXTENSION_ID%/"
    echo   ]
    echo }
) > "%MANIFEST_PATH%"

echo -- Registering manifest in Windows Registry
reg add "%REG_KEY%" /ve /t REG_SZ /d "%MANIFEST_PATH%" /f >nul

echo -- Verifying Python 3
where python >nul 2>&1
if errorlevel 1 (
    echo   ERROR: Python 3 not found. Install from https://python.org and add to PATH.
    pause
    exit /b 1
)

echo.
echo Installation complete!
echo   Extension ID : %EXTENSION_ID%
echo   Host script  : %INSTALL_DIR%\run_in_terminal_windows.py
echo   Manifest     : %MANIFEST_PATH%
echo.
echo Reload your Chrome extension and try selecting any command on a webpage.
pause