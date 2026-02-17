# 🚀 AI Trading Sistemi - Hızlı Başlatma

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "🤖 AI TRADING SİSTEMİ - PROFESYONEL DASHBOARD" -ForegroundColor Yellow
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""

Write-Host "📊 SİSTEM BİLEŞENLERİ:" -ForegroundColor Cyan
Write-Host "  1. Binance Canlı Veri + AI Otomatik Trading" -ForegroundColor White
Write-Host "  2. Profesyonel Dashboard (Modern Tasarım)" -ForegroundColor White
Write-Host "  3. Paper Trading (Sahte para, gerçek piyasa)" -ForegroundColor White
Write-Host ""

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "BAŞLATMA SEÇENEKLERİ" -ForegroundColor Yellow
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""

Write-Host "1. 🎯 TAM SİSTEM (Dashboard + AI Trading)" -ForegroundColor Green
Write-Host "   Dashboard + Binance canlı veri + AI otomatik işlem" -ForegroundColor Gray
Write-Host ""

Write-Host "2. 📊 Sadece Dashboard" -ForegroundColor White
Write-Host "   Profesyonel dashboard'u başlat" -ForegroundColor Gray
Write-Host ""

Write-Host "3. 🤖 Sadece AI Trading" -ForegroundColor White
Write-Host "   Binance canlı veri + AI otomatik trading" -ForegroundColor Gray
Write-Host ""

Write-Host "4. 🧪 AI Asistanı Test" -ForegroundColor White
Write-Host "   Lokal AI'ı test et" -ForegroundColor Gray
Write-Host ""

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""

$choice = Read-Host "Seçiminiz (1-4)"

switch ($choice) {
    "1" {
        Write-Host ""
        Write-Host "🚀 TAM SİSTEM BAŞLATILIYOR..." -ForegroundColor Green
        Write-Host ""
        Write-Host "📊 Dashboard: http://localhost:8000" -ForegroundColor Cyan
        Write-Host "🤖 AI Trading: Arka planda çalışıyor" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "⚠️  Her iki pencereyi de açık tutun!" -ForegroundColor Yellow
        Write-Host ""
        
        # Dashboard'u arka planda başlat
        Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD'; python professional_ai_dashboard.py"
        
        Start-Sleep -Seconds 3
        
        # AI Trading'i başlat
        Write-Host "🤖 AI Trading başlatılıyor..." -ForegroundColor Cyan
        python binance_live_trader.py
    }
    "2" {
        Write-Host ""
        Write-Host "📊 DASHBOARD BAŞLATILIYOR..." -ForegroundColor Cyan
        Write-Host ""
        Write-Host "🌐 Tarayıcınızda açın: http://localhost:8000" -ForegroundColor Green
        Write-Host ""
        python professional_ai_dashboard.py
    }
    "3" {
        Write-Host ""
        Write-Host "🤖 AI TRADING BAŞLATILIYOR..." -ForegroundColor Cyan
        Write-Host ""
        Write-Host "📊 Binance canlı verileri kullanılıyor" -ForegroundColor Green
        Write-Host "💰 Paper Trading modu (Gerçek para yok)" -ForegroundColor Yellow
        Write-Host ""
        python binance_live_trader.py
    }
    "4" {
        Write-Host ""
        Write-Host "🧪 AI ASİSTANI TEST EDİLİYOR..." -ForegroundColor Cyan
        Write-Host ""
        python ai_assistant.py
    }
    default {
        Write-Host ""
        Write-Host "❌ Geçersiz seçim!" -ForegroundColor Red
        Write-Host ""
    }
}

Write-Host ""
