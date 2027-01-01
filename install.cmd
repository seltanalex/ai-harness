@echo off
setlocal
cd /d "%~dp0"
echo ==========================================
echo Universal JSON AI Harness - Installer
echo ==========================================

where py >nul 2>nul
if %errorlevel%==0 (
    set "PY=py"
    goto :python_found
)
where python >nul 2>nul
if %errorlevel%==0 (
    set "PY=python"
    goto :python_found
)

echo Python was not found.
echo The installer can download Python from the official source:
echo https://www.python.org/downloads/windows/
choice /M "Open the official Python download page"
if errorlevel 2 exit /b 1
start "" "https://www.python.org/downloads/windows/"
echo Install Python, enable the Python launcher or PATH, then run install.cmd again.
exit /b 1

:python_found
%PY% --version
if errorlevel 1 exit /b 1

if not exist ".venv\Scripts\python.exe" (
    %PY% -m venv .venv
    if errorlevel 1 exit /b 1
)

".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 exit /b 1

echo.
echo Installation completed.
echo Run: .venv\Scripts\python.exe main.py
endlocal
