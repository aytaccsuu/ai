# 🚀 Ollama Otomatik Kurulum ve Yapılandırma

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host "🤖 OLLAMA KURULUM VE YAPILANDIRMA" -ForegroundColor Yellow
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host ""

# 1. Ollama kurulumunu başlat
Write-Host "📦 Adım 1/4: Ollama kurulumu başlatılıyor..." -ForegroundColor Cyan
Write-Host ""

$setupPath = "$env:TEMP\OllamaSetup.exe"

if (Test-Path $setupPath) {
    Write-Host "✅ Kurulum dosyası bulundu: $setupPath" -ForegroundColor Green
    Write-Host ""
    Write-Host "⚠️  Kurulum penceresi açılacak. Lütfen kurulumu tamamlayın." -ForegroundColor Yellow
    Write-Host "   1. 'Next' butonuna tıklayın" -ForegroundColor White
    Write-Host "   2. Kurulum klasörünü seçin (varsayılan önerilir)" -ForegroundColor White
    Write-Host "   3. 'Install' butonuna tıklayın" -ForegroundColor White
    Write-Host "   4. Kurulum tamamlandığında 'Finish' butonuna tıklayın" -ForegroundColor White
    Write-Host ""
    
    # Kurulumu başlat
    Start-Process -FilePath $setupPath -Wait
    
    Write-Host ""
    Write-Host "✅ Kurulum tamamlandı!" -ForegroundColor Green
}
else {
    Write-Host "❌ Kurulum dosyası bulunamadı!" -ForegroundColor Red
    Write-Host "   Beklenen konum: $setupPath" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Manuel indirme için: https://ollama.com/download/OllamaSetup.exe" -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host ""

# 2. Ollama servisini başlat
Write-Host "📦 Adım 2/4: Ollama servisi başlatılıyor..." -ForegroundColor Cyan
Write-Host ""

# Ollama'nın PATH'e eklenip eklenmediğini kontrol et
$ollamaPath = (Get-Command ollama -ErrorAction SilentlyContinue).Source

if ($ollamaPath) {
    Write-Host "✅ Ollama bulundu: $ollamaPath" -ForegroundColor Green
    
    # Servisi arka planda başlat
    Write-Host "🔧 Servis başlatılıyor..." -ForegroundColor Cyan
    Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden
    
    # Servisin başlamasını bekle
    Write-Host "⏳ Servis hazırlanıyor..." -ForegroundColor Yellow
    Start-Sleep -Seconds 5
    
    # Servis kontrolü
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -TimeoutSec 5 -ErrorAction Stop
        Write-Host "✅ Ollama servisi çalışıyor!" -ForegroundColor Green
    }
    catch {
        Write-Host "⚠️  Servis başlatılamadı. Manuel başlatmayı deneyin:" -ForegroundColor Yellow
        Write-Host "   ollama serve" -ForegroundColor White
    }
}
else {
    Write-Host "⚠️  Ollama PATH'te bulunamadı." -ForegroundColor Yellow
    Write-Host "   Bilgisayarınızı yeniden başlatın veya manuel olarak başlatın." -ForegroundColor White
    Write-Host ""
    Write-Host "Manuel başlatma:" -ForegroundColor Yellow
    Write-Host "   1. Yeni PowerShell penceresi açın" -ForegroundColor White
    Write-Host "   2. Şu komutu çalıştırın: ollama serve" -ForegroundColor White
}

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host ""

# 3. Model indir
Write-Host "📦 Adım 3/4: AI modeli indiriliyor..." -ForegroundColor Cyan
Write-Host ""

if ($ollamaPath) {
    Write-Host "📥 Llama 3.2 (3B) modeli indiriliyor..." -ForegroundColor Cyan
    Write-Host "⏳ Bu işlem 5-10 dakika sürebilir (Model boyutu: ~2GB)" -ForegroundColor Yellow
    Write-Host ""
    
    try {
        ollama pull llama3.2:3b
        Write-Host ""
        Write-Host "✅ Model başarıyla indirildi!" -ForegroundColor Green
    }
    catch {
        Write-Host ""
        Write-Host "⚠️  Model indirilemedi. Manuel indirme:" -ForegroundColor Yellow
        Write-Host "   ollama pull llama3.2:3b" -ForegroundColor White
    }
}
else {
    Write-Host "⚠️  Ollama bulunamadı. Model manuel olarak indirilmelidir." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host ""

# 4. Test et
Write-Host "📦 Adım 4/4: Sistem test ediliyor..." -ForegroundColor Cyan
Write-Host ""

if (Test-Path "ai_assistant.py") {
    Write-Host "🧪 AI asistanı test ediliyor..." -ForegroundColor Cyan
    Write-Host ""
    
    python ai_assistant.py
    
    Write-Host ""
    Write-Host "✅ Test tamamlandı!" -ForegroundColor Green
}
else {
    Write-Host "⚠️  Test dosyası bulunamadı: ai_assistant.py" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host "🎉 KURULUM TAMAMLANDI!" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 59) -ForegroundColor Cyan
Write-Host ""

Write-Host "📚 Sonraki Adımlar:" -ForegroundColor Yellow
Write-Host ""
Write-Host "1. 🧪 AI Asistanı Test Et:" -ForegroundColor White
Write-Host "   python ai_assistant.py" -ForegroundColor Gray
Write-Host ""
Write-Host "2. 🌐 AI API Başlat:" -ForegroundColor White
Write-Host "   python ai_api.py" -ForegroundColor Gray
Write-Host ""
Write-Host "3. 📊 Trading Dashboard:" -ForegroundColor White
Write-Host "   python turkish_dashboard.py" -ForegroundColor Gray
Write-Host ""
Write-Host "4. 🚀 Hızlı Başlangıç Menüsü:" -ForegroundColor White
Write-Host "   .\start_ai.ps1" -ForegroundColor Gray
Write-Host ""

Write-Host "📖 Detaylı bilgi için: AI_KURULUM_REHBERI.md" -ForegroundColor Cyan
Write-Host ""

# Kullanıcıya seçenek sun
Write-Host "Şimdi AI asistanını test etmek ister misiniz? (E/H): " -NoNewline -ForegroundColor Yellow
$testNow = Read-Host

if ($testNow -eq "E" -or $testNow -eq "e") {
    Write-Host ""
    python ai_assistant.py
}

Write-Host ""
Write-Host "👋 Kurulum scripti tamamlandı!" -ForegroundColor Green
Write-Host ""
