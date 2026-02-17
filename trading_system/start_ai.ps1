# 🤖 AI Trading Sistemi - Hızlı Başlangıç

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host "🤖 AI TRADING SİSTEMİ - HIZLI BAŞLANGIÇ" -ForegroundColor Yellow
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host ""

# Ollama kontrolü
Write-Host "📡 Ollama servisi kontrol ediliyor..." -ForegroundColor Cyan
try {
    $response = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -TimeoutSec 2 -ErrorAction Stop
    Write-Host "✅ Ollama çalışıyor!" -ForegroundColor Green
    $ollamaRunning = $true
} catch {
    Write-Host "❌ Ollama çalışmıyor!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Ollama'yı başlatmak için:" -ForegroundColor Yellow
    Write-Host "  1. Yeni PowerShell penceresi açın" -ForegroundColor White
    Write-Host "  2. Şu komutu çalıştırın: ollama serve" -ForegroundColor White
    Write-Host ""
    $ollamaRunning = $false
}

Write-Host ""

# Model kontrolü
if ($ollamaRunning) {
    Write-Host "📦 Yüklü modeller kontrol ediliyor..." -ForegroundColor Cyan
    try {
        $models = ollama list 2>&1
        if ($models -match "llama3.2") {
            Write-Host "✅ Llama 3.2 modeli yüklü!" -ForegroundColor Green
        } else {
            Write-Host "⚠️  Model bulunamadı!" -ForegroundColor Yellow
            Write-Host ""
            Write-Host "Model indirmek için:" -ForegroundColor Yellow
            Write-Host "  ollama pull llama3.2:3b" -ForegroundColor White
            Write-Host ""
        }
    } catch {
        Write-Host "⚠️  Model listesi alınamadı" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host "🚀 BAŞLATMA SEÇENEKLERİ" -ForegroundColor Yellow
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host ""

Write-Host "1. 🧪 AI Asistanı Test Et" -ForegroundColor White
Write-Host "   python ai_assistant.py" -ForegroundColor Gray
Write-Host ""

Write-Host "2. 🌐 AI API Sunucusunu Başlat" -ForegroundColor White
Write-Host "   python ai_api.py" -ForegroundColor Gray
Write-Host ""

Write-Host "3. 📊 Trading Dashboard'u Başlat" -ForegroundColor White
Write-Host "   python turkish_dashboard.py" -ForegroundColor Gray
Write-Host ""

Write-Host "4. 🔧 Ollama Servisi Başlat" -ForegroundColor White
Write-Host "   ollama serve" -ForegroundColor Gray
Write-Host ""

Write-Host "5. 📥 Model İndir (Llama 3.2 - 3B)" -ForegroundColor White
Write-Host "   ollama pull llama3.2:3b" -ForegroundColor Gray
Write-Host ""

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host ""

# Kullanıcıdan seçim al
Write-Host "Seçiminizi yapın (1-5) veya Enter'a basarak çıkın: " -NoNewline -ForegroundColor Yellow
$choice = Read-Host

switch ($choice) {
    "1" {
        Write-Host ""
        Write-Host "🧪 AI Asistanı test ediliyor..." -ForegroundColor Cyan
        python ai_assistant.py
    }
    "2" {
        Write-Host ""
        Write-Host "🌐 AI API sunucusu başlatılıyor..." -ForegroundColor Cyan
        Write-Host "📡 API: http://localhost:8001" -ForegroundColor Green
        Write-Host "📚 Docs: http://localhost:8001/docs" -ForegroundColor Green
        Write-Host ""
        python ai_api.py
    }
    "3" {
        Write-Host ""
        Write-Host "📊 Trading Dashboard başlatılıyor..." -ForegroundColor Cyan
        python turkish_dashboard.py
    }
    "4" {
        Write-Host ""
        Write-Host "🔧 Ollama servisi başlatılıyor..." -ForegroundColor Cyan
        Write-Host "⚠️  Bu pencereyi kapatmayın!" -ForegroundColor Yellow
        Write-Host ""
        ollama serve
    }
    "5" {
        Write-Host ""
        Write-Host "📥 Llama 3.2 (3B) modeli indiriliyor..." -ForegroundColor Cyan
        Write-Host "⏳ Bu işlem 5-10 dakika sürebilir..." -ForegroundColor Yellow
        Write-Host ""
        ollama pull llama3.2:3b
    }
    default {
        Write-Host ""
        Write-Host "👋 Çıkılıyor..." -ForegroundColor Gray
    }
}

Write-Host ""
