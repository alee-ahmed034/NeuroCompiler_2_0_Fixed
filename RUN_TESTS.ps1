# NeuroCompiler 2.0 - Run All Tests
Write-Host "============================================" -ForegroundColor Yellow
Write-Host "  NeuroCompiler 2.0 - Test Suite" -ForegroundColor Yellow
Write-Host "============================================" -ForegroundColor Yellow
Write-Host ""

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

Write-Host "[RUN] NeuroLang 2.0 core tests + error accuracy tests..." -ForegroundColor Cyan
C:\Python314\python.exe -m pytest backend/tests/test_neurolang2.py backend/tests/test_error_accuracy.py -v --tb=short

Write-Host ""
Write-Host "[DONE] Test run complete." -ForegroundColor Green
