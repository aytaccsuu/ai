-- AI Trading System Database Schema
-- PostgreSQL 14+

-- Semboller tablosu (tüm Binance coinleri)
CREATE TABLE IF NOT EXISTS semboller (
    id SERIAL PRIMARY KEY,
    sembol VARCHAR(20) UNIQUE NOT NULL,
    base_asset VARCHAR(10) NOT NULL,
    quote_asset VARCHAR(10) NOT NULL,
    aktif BOOLEAN DEFAULT true,
    hacim_24h DECIMAL(20, 8),
    fiyat_degisim_24h DECIMAL(10, 4),
    son_guncelleme TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_semboller_aktif ON semboller(aktif);
CREATE INDEX idx_semboller_hacim ON semboller(hacim_24h DESC);

-- Market verileri (OHLCV)
CREATE TABLE IF NOT EXISTS market_verileri (
    id BIGSERIAL PRIMARY KEY,
    sembol_id INTEGER REFERENCES semboller(id),
    zaman TIMESTAMP NOT NULL,
    acilis DECIMAL(20, 8) NOT NULL,
    yuksek DECIMAL(20, 8) NOT NULL,
    dusuk DECIMAL(20, 8) NOT NULL,
    kapanis DECIMAL(20, 8) NOT NULL,
    hacim DECIMAL(20, 8) NOT NULL,
    zaman_dilimi VARCHAR(10) DEFAULT '1h',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(sembol_id, zaman, zaman_dilimi)
);

CREATE INDEX idx_market_sembol_zaman ON market_verileri(sembol_id, zaman DESC);
CREATE INDEX idx_market_zaman ON market_verileri(zaman DESC);

-- Teknik göstergeler
CREATE TABLE IF NOT EXISTS teknik_gostergeler (
    id BIGSERIAL PRIMARY KEY,
    sembol_id INTEGER REFERENCES semboller(id),
    zaman TIMESTAMP NOT NULL,
    rsi DECIMAL(10, 4),
    macd DECIMAL(20, 8),
    macd_signal DECIMAL(20, 8),
    macd_diff DECIMAL(20, 8),
    ema_20 DECIMAL(20, 8),
    ema_50 DECIMAL(20, 8),
    ema_200 DECIMAL(20, 8),
    bollinger_ust DECIMAL(20, 8),
    bollinger_orta DECIMAL(20, 8),
    bollinger_alt DECIMAL(20, 8),
    atr DECIMAL(20, 8),
    atr_pct DECIMAL(10, 4),
    hacim_ma DECIMAL(20, 8),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(sembol_id, zaman)
);

CREATE INDEX idx_teknik_sembol_zaman ON teknik_gostergeler(sembol_id, zaman DESC);

-- Haber verileri
CREATE TABLE IF NOT EXISTS haberler (
    id BIGSERIAL PRIMARY KEY,
    baslik TEXT NOT NULL,
    icerik TEXT,
    kaynak VARCHAR(100),
    url TEXT,
    yayinlanma_zamani TIMESTAMP,
    duygu_skoru DECIMAL(5, 4),  -- -1 ile 1 arası
    etki_skoru DECIMAL(5, 4),    -- 0 ile 1 arası
    guven_skoru DECIMAL(5, 4),   -- 0 ile 1 arası
    bahsedilen_coinler TEXT[],
    yuksek_etkili BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_haberler_zaman ON haberler(yayinlanma_zamani DESC);
CREATE INDEX idx_haberler_coinler ON haberler USING GIN(bahsedilen_coinler);

-- AI Sinyaller
CREATE TABLE IF NOT EXISTS ai_sinyaller (
    id BIGSERIAL PRIMARY KEY,
    sembol_id INTEGER REFERENCES semboller(id),
    zaman TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Teknik sinyal
    teknik_sinyal VARCHAR(10),  -- BUY, SELL, HOLD
    teknik_guven DECIMAL(5, 4),
    teknik_detay JSONB,

    -- Haber sinyali
    haber_sinyali VARCHAR(10),
    haber_guven DECIMAL(5, 4),
    haber_detay JSONB,

    -- On-chain sinyali
    onchain_sinyali VARCHAR(10),
    onchain_guven DECIMAL(5, 4),
    onchain_detay JSONB,

    -- Birleşik sinyal
    final_sinyal VARCHAR(10) NOT NULL,
    final_guven DECIMAL(5, 4) NOT NULL,

    -- AI açıklaması
    ai_aciklama TEXT NOT NULL,
    ai_model VARCHAR(50),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_sinyaller_sembol_zaman ON ai_sinyaller(sembol_id, zaman DESC);
CREATE INDEX idx_sinyaller_final ON ai_sinyaller(final_sinyal, final_guven DESC);

-- AI Kararlar (trade önerileri)
CREATE TABLE IF NOT EXISTS ai_kararlar (
    id BIGSERIAL PRIMARY KEY,
    sinyal_id BIGINT REFERENCES ai_sinyaller(id),
    sembol_id INTEGER REFERENCES semboller(id),
    zaman TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Karar detayları
    aksiyon VARCHAR(20) NOT NULL,  -- OPEN_LONG, OPEN_SHORT, CLOSE, HOLD
    guven DECIMAL(5, 4) NOT NULL,

    -- Fiyat bilgileri
    guncel_fiyat DECIMAL(20, 8) NOT NULL,
    giris_fiyat_min DECIMAL(20, 8),
    giris_fiyat_max DECIMAL(20, 8),
    stop_loss DECIMAL(20, 8),
    take_profit_1 DECIMAL(20, 8),
    take_profit_2 DECIMAL(20, 8),

    -- Pozisyon bilgisi
    pozisyon_boyutu_pct DECIMAL(5, 2),
    risk_odul_orani DECIMAL(10, 4),

    -- AI açıklaması
    karar_nedeni TEXT NOT NULL,
    kullanilan_veriler JSONB,  -- Hangi veriler kullanıldı

    -- Risk değerlendirmesi
    risk_skoru DECIMAL(5, 4),
    volatilite_durumu VARCHAR(20),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_kararlar_sembol_zaman ON ai_kararlar(sembol_id, zaman DESC);
CREATE INDEX idx_kararlar_aksiyon ON ai_kararlar(aksiyon);

-- Risk Kontrolleri
CREATE TABLE IF NOT EXISTS risk_kontrolleri (
    id BIGSERIAL PRIMARY KEY,
    karar_id BIGINT REFERENCES ai_kararlar(id),
    zaman TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Kontrol sonucu
    onaylandi BOOLEAN NOT NULL,
    red_nedeni TEXT,

    -- Risk metrikleri
    gunluk_zarar DECIMAL(20, 8),
    gunluk_zarar_limit DECIMAL(20, 8),
    acik_pozisyon_sayisi INTEGER,
    acik_pozisyon_limit INTEGER,
    toplam_maruz_kalanlik_pct DECIMAL(5, 2),
    toplam_maruz_kalanlik_limit_pct DECIMAL(5, 2),

    -- Değiştirilen parametreler
    orijinal_pozisyon_pct DECIMAL(5, 2),
    degistirilmis_pozisyon_pct DECIMAL(5, 2),

    risk_skoru DECIMAL(5, 4),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_risk_karar ON risk_kontrolleri(karar_id);
CREATE INDEX idx_risk_onay ON risk_kontrolleri(onaylandi, zaman DESC);

-- İşlemler (Gerçek veya Paper Trading)
CREATE TABLE IF NOT EXISTS islemler (
    id BIGSERIAL PRIMARY KEY,
    karar_id BIGINT REFERENCES ai_kararlar(id),
    sembol_id INTEGER REFERENCES semboller(id),

    -- İşlem tipi
    islem_tipi VARCHAR(20) NOT NULL,  -- PAPER, LIVE

    -- Emir bilgileri
    emir_id VARCHAR(100),  -- Exchange'den dönen ID
    taraf VARCHAR(10) NOT NULL,  -- BUY, SELL
    emir_turu VARCHAR(20) NOT NULL,  -- MARKET, LIMIT
    miktar DECIMAL(20, 8) NOT NULL,
    fiyat DECIMAL(20, 8),

    -- İşlem durumu
    durum VARCHAR(20) NOT NULL,  -- PENDING, FILLED, CANCELLED, REJECTED
    dolum_miktari DECIMAL(20, 8) DEFAULT 0,
    ortalama_dolum_fiyati DECIMAL(20, 8),

    -- Zaman bilgileri
    olusturma_zamani TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    dolum_zamani TIMESTAMP,

    -- Stop-loss / Take-profit
    stop_loss DECIMAL(20, 8),
    take_profit DECIMAL(20, 8),

    -- Ücretler
    komisyon DECIMAL(20, 8),
    komisyon_asset VARCHAR(10),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_islemler_sembol ON islemler(sembol_id, olusturma_zamani DESC);
CREATE INDEX idx_islemler_durum ON islemler(durum);
CREATE INDEX idx_islemler_tip ON islemler(islem_tipi);

-- Pozisyonlar
CREATE TABLE IF NOT EXISTS pozisyonlar (
    id BIGSERIAL PRIMARY KEY,
    sembol_id INTEGER REFERENCES semboller(id),
    giris_islem_id BIGINT REFERENCES islemler(id),

    -- Pozisyon bilgileri
    yon VARCHAR(10) NOT NULL,  -- LONG, SHORT
    miktar DECIMAL(20, 8) NOT NULL,
    giris_fiyati DECIMAL(20, 8) NOT NULL,
    guncel_fiyat DECIMAL(20, 8),

    -- PnL
    gerceklesmemis_kar_zarar DECIMAL(20, 8),
    gerceklesmemis_kar_zarar_pct DECIMAL(10, 4),

    -- Stop-loss / Take-profit
    stop_loss DECIMAL(20, 8),
    take_profit DECIMAL(20, 8),

    -- Durum
    durum VARCHAR(20) DEFAULT 'OPEN',  -- OPEN, CLOSED
    acilma_zamani TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    kapanma_zamani TIMESTAMP,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_pozisyonlar_sembol ON pozisyonlar(sembol_id);
CREATE INDEX idx_pozisyonlar_durum ON pozisyonlar(durum);

-- Tamamlanan İşlemler (Kar/Zarar)
CREATE TABLE IF NOT EXISTS tamamlanan_islemler (
    id BIGSERIAL PRIMARY KEY,
    pozisyon_id BIGINT REFERENCES pozisyonlar(id),
    sembol_id INTEGER REFERENCES semboller(id),

    -- İşlem detayları
    yon VARCHAR(10) NOT NULL,
    giris_fiyati DECIMAL(20, 8) NOT NULL,
    cikis_fiyati DECIMAL(20, 8) NOT NULL,
    miktar DECIMAL(20, 8) NOT NULL,

    -- Kar/Zarar
    brut_kar_zarar DECIMAL(20, 8) NOT NULL,
    net_kar_zarar DECIMAL(20, 8) NOT NULL,
    kar_zarar_pct DECIMAL(10, 4) NOT NULL,
    toplam_komisyon DECIMAL(20, 8),

    -- Zaman bilgileri
    acilma_zamani TIMESTAMP NOT NULL,
    kapanma_zamani TIMESTAMP NOT NULL,
    sure_saat DECIMAL(10, 2),

    -- Kapanış nedeni
    kapanis_nedeni VARCHAR(50),  -- TAKE_PROFIT, STOP_LOSS, MANUAL, AI_DECISION

    -- Kazanan mı?
    kazanan BOOLEAN NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_tamamlanan_sembol ON tamamlanan_islemler(sembol_id, kapanma_zamani DESC);
CREATE INDEX idx_tamamlanan_kazanan ON tamamlanan_islemler(kazanan);
CREATE INDEX idx_tamamlanan_zaman ON tamamlanan_islemler(kapanma_zamani DESC);

-- Sistem Logları
CREATE TABLE IF NOT EXISTS sistem_loglari (
    id BIGSERIAL PRIMARY KEY,
    seviye VARCHAR(20) NOT NULL,  -- DEBUG, INFO, WARNING, ERROR, CRITICAL
    modul VARCHAR(100),
    mesaj TEXT NOT NULL,
    detaylar JSONB,
    zaman TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_loglar_seviye_zaman ON sistem_loglari(seviye, zaman DESC);
CREATE INDEX idx_loglar_zaman ON sistem_loglari(zaman DESC);

-- Performans Metrikleri (günlük özet)
CREATE TABLE IF NOT EXISTS performans_metrikleri (
    id SERIAL PRIMARY KEY,
    tarih DATE UNIQUE NOT NULL,

    -- Sermaye
    baslangic_sermaye DECIMAL(20, 8),
    bitis_sermaye DECIMAL(20, 8),
    gunluk_kar_zarar DECIMAL(20, 8),
    gunluk_kar_zarar_pct DECIMAL(10, 4),

    -- İşlemler
    toplam_islem INTEGER DEFAULT 0,
    kazanan_islem INTEGER DEFAULT 0,
    kaybeden_islem INTEGER DEFAULT 0,
    kazanma_orani DECIMAL(5, 2),

    -- Metrikler
    sharpe_ratio DECIMAL(10, 4),
    max_dusus DECIMAL(10, 4),
    ortalama_kazanc DECIMAL(20, 8),
    ortalama_kayip DECIMAL(20, 8),

    -- Risk
    gunluk_max_risk DECIMAL(5, 2),
    toplam_komisyon DECIMAL(20, 8),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_performans_tarih ON performans_metrikleri(tarih DESC);

-- View: Aktif Pozisyonlar Özeti
CREATE OR REPLACE VIEW aktif_pozisyonlar_ozet AS
SELECT
    p.id,
    s.sembol,
    p.yon,
    p.miktar,
    p.giris_fiyati,
    p.guncel_fiyat,
    p.gerceklesmemis_kar_zarar,
    p.gerceklesmemis_kar_zarar_pct,
    p.stop_loss,
    p.take_profit,
    p.acilma_zamani,
    EXTRACT(EPOCH FROM (NOW() - p.acilma_zamani)) / 3600 AS sure_saat
FROM pozisyonlar p
JOIN semboller s ON p.sembol_id = s.id
WHERE p.durum = 'OPEN'
ORDER BY p.acilma_zamani DESC;

-- View: Günlük Performans
CREATE OR REPLACE VIEW gunluk_performans AS
SELECT
    DATE(kapanma_zamani) AS tarih,
    COUNT(*) AS toplam_islem,
    SUM(CASE WHEN kazanan THEN 1 ELSE 0 END) AS kazanan_islem,
    SUM(CASE WHEN NOT kazanan THEN 1 ELSE 0 END) AS kaybeden_islem,
    ROUND(AVG(CASE WHEN kazanan THEN 1.0 ELSE 0.0 END) * 100, 2) AS kazanma_orani,
    SUM(net_kar_zarar) AS gunluk_kar_zarar,
    AVG(CASE WHEN kazanan THEN net_kar_zarar END) AS ort_kazanc,
    AVG(CASE WHEN NOT kazanan THEN net_kar_zarar END) AS ort_kayip
FROM tamamlanan_islemler
GROUP BY DATE(kapanma_zamani)
ORDER BY tarih DESC;

-- View: Sembol Bazlı Performans
CREATE OR REPLACE VIEW sembol_performansi AS
SELECT
    s.sembol,
    COUNT(*) AS toplam_islem,
    SUM(CASE WHEN t.kazanan THEN 1 ELSE 0 END) AS kazanan_islem,
    ROUND(AVG(CASE WHEN t.kazanan THEN 1.0 ELSE 0.0 END) * 100, 2) AS kazanma_orani,
    SUM(t.net_kar_zarar) AS toplam_kar_zarar,
    AVG(t.net_kar_zarar) AS ort_kar_zarar,
    MAX(t.net_kar_zarar) AS en_yuksek_kazanc,
    MIN(t.net_kar_zarar) AS en_buyuk_kayip
FROM tamamlanan_islemler t
JOIN semboller s ON t.sembol_id = s.id
GROUP BY s.sembol
ORDER BY toplam_kar_zarar DESC;

-- Fonksiyon: Günlük metrikleri güncelle
CREATE OR REPLACE FUNCTION guncelle_gunluk_metrikler()
RETURNS void AS $$
BEGIN
    INSERT INTO performans_metrikleri (
        tarih,
        toplam_islem,
        kazanan_islem,
        kaybeden_islem,
        kazanma_orani,
        gunluk_kar_zarar
    )
    SELECT
        tarih,
        toplam_islem,
        kazanan_islem,
        kaybeden_islem,
        kazanma_orani,
        gunluk_kar_zarar
    FROM gunluk_performans
    WHERE tarih = CURRENT_DATE
    ON CONFLICT (tarih) DO UPDATE SET
        toplam_islem = EXCLUDED.toplam_islem,
        kazanan_islem = EXCLUDED.kazanan_islem,
        kaybeden_islem = EXCLUDED.kaybeden_islem,
        kazanma_orani = EXCLUDED.kazanma_orani,
        gunluk_kar_zarar = EXCLUDED.gunluk_kar_zarar;
END;
$$ LANGUAGE plpgsql;
