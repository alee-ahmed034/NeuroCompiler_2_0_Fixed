# NeuroCompiler 2.0 - Frontend Startup Script
Write-Host "============================================" -ForegroundColor Magenta
Write-Host "  NeuroCompiler 2.0 - Frontend Dev Server" -ForegroundColor Magenta
Write-Host "============================================" -ForegroundColor Magenta
Write-Host ""

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$FrontendDir = Join-Path $ProjectRoot "frontend"

if (-not (Test-Path "$FrontendDir\node_modules")) {
    Write-Host "[SETUP] Installing npm dependencies..." -ForegroundColor Yellow
    Set-Location $FrontendDir
    npm install
}

Write-Host "[INFO]  Frontend dir : $FrontendDir" -ForegroundColor Green
Write-Host "[INFO]  App URL      : http://localhost:5173" -ForegroundColor Green
Write-Host ""
Write-Host "Press Ctrl+C to stop the server." -ForegroundColor DarkGray
Write-Host ""

Set-Location $FrontendDir
npm run dev
