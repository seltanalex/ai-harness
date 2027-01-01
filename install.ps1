$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Universal JSON AI Harness - Installer" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

$pythonCommand = Get-Command py -ErrorAction SilentlyContinue
if (-not $pythonCommand) {
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
}

if (-not $pythonCommand) {
    Write-Warning "Python was not found. The official Python download page will be opened."
    $answer = Read-Host "Open https://www.python.org/downloads/windows/ ? (Y/N)"
    if ($answer -match '^(Y|YES)$') {
        Start-Process "https://www.python.org/downloads/windows/"
    }
    Write-Host "Install Python, enable the launcher or PATH, then run install.ps1 again." -ForegroundColor Yellow
    exit 1
}

$pythonExe = $pythonCommand.Source
& $pythonExe --version
if ($LASTEXITCODE -ne 0) { throw "Python version check failed." }

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    & $pythonExe -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Virtual environment creation failed." }
}

& ".venv\Scripts\python.exe" -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }

& ".venv\Scripts\python.exe" -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }

Write-Host "Installation completed." -ForegroundColor Green
Write-Host "Run: .\.venv\Scripts\python.exe main.py" -ForegroundColor Cyan
