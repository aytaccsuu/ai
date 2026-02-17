# Ollama Kurulum Scripti

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "OLLAMA KURULUM" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Kurulum dosyasini kontrol et
$setupPath = "$env:TEMP\OllamaSetup.exe"

if (Test-Path $setupPath) {
    Write-Host "Kurulum dosyasi bulundu!" -ForegroundColor Green
    Write-Host "Konum: $setupPath" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Kurulum penceresi acilacak..." -ForegroundColor Yellow
    Write-Host "Lutfen kurulum adimlarini takip edin:" -ForegroundColor White
    Write-Host "  1. Next butonuna tiklayin" -ForegroundColor Gray
    Write-Host "  2. Install butonuna tiklayin" -ForegroundColor Gray
    Write-Host "  3. Finish butonuna tiklayin" -ForegroundColor Gray
    Write-Host ""
    
    # Kurulumu baslat
    Start-Process -FilePath $setupPath -Wait
    
    Write-Host ""
    Write-Host "Kurulum tamamlandi!" -ForegroundColor Green
    Write-Host ""
    
    # Ollama'nin yuklendigini kontrol et
    Write-Host "Ollama kontrol ediliyor..." -ForegroundColor Cyan
    Start-Sleep -Seconds 3
    
    $ollamaCmd = Get-Command ollama -ErrorAction SilentlyContinue
    
    if ($ollamaCmd) {
        Write-Host "Ollama basariyla kuruldu!" -ForegroundColor Green
        Write-Host ""
        Write-Host "Sonraki adimlar:" -ForegroundColor Yellow
        Write-Host "1. Yeni PowerShell penceresi acin" -ForegroundColor White
        Write-Host "2. Su komutu calistirin: ollama serve" -ForegroundColor White
        Write-Host "3. Baska bir pencerede: ollama pull llama3.2:3b" -ForegroundColor White
        Write-Host "4. Test icin: python ai_assistant.py" -ForegroundColor White
    }
    else {
        Write-Host "Ollama kuruldu ancak PATH'e eklenmedi." -ForegroundColor Yellow
        Write-Host "Bilgisayarinizi yeniden baslatin." -ForegroundColor White
    }
}
else {
    Write-Host "Kurulum dosyasi bulunamadi!" -ForegroundColor Red
    Write-Host "Beklenen konum: $setupPath" -ForegroundColor Gray
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
