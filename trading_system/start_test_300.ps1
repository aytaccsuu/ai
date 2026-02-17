# 300$ TEST MODU - AI Trading + Dashboard
# Calistirilacak: .\start_test_300.ps1

$host.UI.RawUI.WindowTitle = "AI TRADING - 300$ TEST"

Write-Host ""
Write-Host ("="*70) -ForegroundColor Cyan
Write-Host "  300 DOLAR TEST MODU - AI TRADING SISTEMI" -ForegroundColor Yellow
Write-Host ("="*70) -ForegroundColor Cyan
Write-Host ""
Write-Host "  Bakiye  : 300 USD (paper trading)" -ForegroundColor Green
Write-Host "  Max Pos : 5 acik pozisyon" -ForegroundColor Green
Write-Host "  Min Conf: %80 (yalniz guclu sinyaller)" -ForegroundColor Green
Write-Host "  Leverage: AI dinamik (5x - 20x)" -ForegroundColor Green
Write-Host "  Tarama  : 5 dakikada bir" -ForegroundColor Green
Write-Host ""
Write-Host ("="*70) -ForegroundColor Cyan
Write-Host ""

$dir = Split-Path -Parent $MyInvocation.MyCommand.Definition

# Dashboard ayri pencerede basliyor
Write-Host "  Dashboard baslatiliyor (http://localhost:5000)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", `
    "Set-Location '$dir'; `$host.UI.RawUI.WindowTitle='DASHBOARD - localhost:5000'; python professional_dashboard_v2.py"

Start-Sleep -Seconds 4

# Bot basliyor
Write-Host "  AI Trading botu baslatiliyor..." -ForegroundColor Cyan
Write-Host ""
Write-Host "  Dashboard: http://localhost:5000" -ForegroundColor Yellow
Write-Host "  Durdurmak icin: Ctrl+C" -ForegroundColor Yellow
Write-Host ""

Set-Location $dir
python main_full_autonomous.py
