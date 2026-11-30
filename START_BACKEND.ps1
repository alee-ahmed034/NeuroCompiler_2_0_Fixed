# NeuroCompiler 2.0 - Backend Startup Script
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  NeuroCompiler 2.0 - Backend Server" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $ProjectRoot "backend"
$VenvPython = Join-Path $BackendDir "venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    Write-Host "[SETUP] Creating virtual environment..." -ForegroundColor Yellow
    C:\Python314\python.exe -m venv "$BackendDir\venv"
    Write-Host "[SETUP] Installing dependencies..." -ForegroundColor Yellow
    & "$BackendDir\venv\Scripts\pip.exe" install -r "$BackendDir\requirements.txt"
}

Write-Host "[INFO]  Backend dir : $BackendDir" -ForegroundColor Green
Write-Host "[INFO]  Python venv  : $VenvPython" -ForegroundColor Green
Write-Host "[INFO]  API URL      : http://127.0.0.1:8000" -ForegroundColor Green
Write-Host "[INFO]  Docs URL     : http://127.0.0.1:8000/docs" -ForegroundColor Green
Write-Host ""
Write-Host "Press Ctrl+C to stop the server." -ForegroundColor DarkGray
Write-Host ""

Set-Location $BackendDir
& $VenvPython -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
