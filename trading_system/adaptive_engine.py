"""
adaptive_engine.py
==================
Adaptif Karar Motoru — $100 → Maksimum Kazanç

Tüm parametreler sabit değil, gerçek performansa göre kendi kendini ayarlar:
  - Güven eşiği  : son N işlemin doğruluk oranına göre
  - Pozisyon boyu: Kelly Criterion (gerçek win_rate + avg_win/avg_loss)
  - Kaldıraç     : hesap büyümesi + streak + volatilite
  - TP/SL        : ATR bazlı + win_rate'e göre asimetri
  - Max pozisyon : Drawdown ve momentum'a göre dinamik
"""

import math
import logging
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ─── Sabit sınırlar (güvenlik için) ───────────────────────────────────────────
MIN_CONFIDENCE      = 0.72   # Mutlak minimum — bunun altına asla düşme
MAX_CONFIDENCE      = 0.95   # Eşik bu değerin üstüne çıkmaz (çok kısıtlayıcı olur)
MIN_POSITION_PCT    = 0.05   # Bakiyenin min %5'i
MAX_POSITION_PCT    = 0.35   # Bakiyenin max %35'i (tek işlemde aşırı risk alma)
MIN_LEVERAGE        = 2
MAX_LEVERAGE        = 30
MIN_TP_PCT          = 3.0
MAX_TP_PCT          = 40.0
MIN_SL_PCT          = 1.5
MAX_SL_PCT          = 12.0
LOOKBACK_TRADES     = 20     # Hesaplama için kullanılan son işlem sayısı
STATE_FILE          = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'adaptive_state.json')
# ──────────────────────────────────────────────────────────────────────────────


class AdaptiveEngine:
    """
    Sistemin tüm kritik parametrelerini gerçek işlem geçmişine göre
    dinamik olarak ayarlayan motor.
    """

    def __init__(self, initial_capital: float = 100.0):
        self.initial_capital = initial_capital
        self.current_capital  = initial_capital

        # Performans geçmişi (son LOOKBACK_TRADES işlem)
        self.trade_history: List[Dict] = []

        # Anlık durum
        self.consecutive_wins  = 0
        self.consecutive_losses = 0
        self.peak_capital      = initial_capital
        self.current_drawdown  = 0.0   # % cinsinden

        # Mevcut adaptif parametreler (başlangıç değerleri)
        self.min_confidence    = 0.80
        self.kelly_fraction    = 0.20   # Kelly'nin kaçta biri — $100 için makul başlangıç
        self.base_leverage     = 5
        self.tp_multiplier     = 2.5    # TP = SL * tp_multiplier (R:R oranı)
        self.max_positions     = 5

        # Durum dosyasından yükle
        self._load_state()
        logger.info(f"[ADAPTIVE] Motor başlatıldı — conf_min={self.min_confidence:.2f} "
                    f"kelly={self.kelly_fraction:.2f} lev={self.base_leverage}x "
                    f"trades_loaded={len(self.trade_history)}")

    # ─── Durum Kalıcılığı ─────────────────────────────────────────────────────

    def _load_state(self):
        try:
            if os.path.exists(STATE_FILE):
                with open(STATE_FILE, 'r', encoding='utf-8') as f:
                    s = json.load(f)
                self.trade_history      = s.get('trade_history', [])[-LOOKBACK_TRADES*2:]
                self.consecutive_wins   = s.get('consecutive_wins', 0)
                self.consecutive_losses = s.get('consecutive_losses', 0)
                self.peak_capital       = s.get('peak_capital', self.initial_capital)
                self.current_capital    = s.get('current_capital', self.initial_capital)
                self.min_confidence     = s.get('min_confidence', 0.80)
                self.kelly_fraction     = s.get('kelly_fraction', 0.25)
                self.base_leverage      = s.get('base_leverage', 5)
                self.tp_multiplier      = s.get('tp_multiplier', 2.5)
                self.max_positions      = s.get('max_positions', 5)
        except Exception as e:
            logger.warning(f"[ADAPTIVE] Durum yüklenemedi: {e}")

    def _save_state(self):
        try:
            os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
            s = {
                'trade_history'      : self.trade_history[-LOOKBACK_TRADES*2:],
                'consecutive_wins'   : self.consecutive_wins,
                'consecutive_losses' : self.consecutive_losses,
                'peak_capital'       : self.peak_capital,
                'current_capital'    : self.current_capital,
                'min_confidence'     : self.min_confidence,
                'kelly_fraction'     : self.kelly_fraction,
                'base_leverage'      : self.base_leverage,
                'tp_multiplier'      : self.tp_multiplier,
                'max_positions'      : self.max_positions,
                '_updated_at'        : datetime.now().isoformat(),
            }
            tmp = STATE_FILE + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(s, f, indent=2, default=str)
            os.replace(tmp, STATE_FILE)
        except Exception as e:
            logger.warning(f"[ADAPTIVE] Durum kaydedilemedi: {e}")

    # ─── İşlem Kaydı ──────────────────────────────────────────────────────────

    def record_trade(self, symbol: str, pnl_pct: float, pnl_usd: float,
                     confidence: float, hold_hours: float, current_balance: float):
        """
        Bir işlem kapandığında çağrılır. Performans metriklerini günceller
        ve tüm adaptif parametreleri yeniden hesaplar.
        """
        is_win = pnl_usd > 0
        self.trade_history.append({
            'symbol'     : symbol,
            'pnl_pct'    : pnl_pct,
            'pnl_usd'    : pnl_usd,
            'confidence' : confidence,
            'hold_hours' : hold_hours,
            'is_win'     : is_win,
            'timestamp'  : datetime.now().isoformat(),
        })
        # Son LOOKBACK_TRADES*2 tut
        self.trade_history = self.trade_history[-LOOKBACK_TRADES * 2:]

        # Streak güncelle
        if is_win:
            self.consecutive_wins  += 1
            self.consecutive_losses = 0
        else:
            self.consecutive_losses += 1
            self.consecutive_wins   = 0

        # Sermaye güncelle
        self.current_capital = current_balance
        if current_balance > self.peak_capital:
            self.peak_capital = current_balance

        # Drawdown
        if self.peak_capital > 0:
            self.current_drawdown = (self.peak_capital - current_balance) / self.peak_capital * 100
        else:
            self.current_drawdown = 0.0

        # Tüm parametreleri yeniden hesapla
        self._recalculate_all()
        self._save_state()

        logger.info(
            f"[ADAPTIVE] İşlem kaydedildi: {symbol} pnl={pnl_usd:+.2f}$ "
            f"streak={'W'+str(self.consecutive_wins) if is_win else 'L'+str(self.consecutive_losses)} "
            f"dd={self.current_drawdown:.1f}% | "
            f"yeni_esik={self.min_confidence:.2f} kelly={self.kelly_fraction:.2f} lev={self.base_leverage}x"
        )

    # ─── Ana Hesaplama ─────────────────────────────────────────────────────────

    def _recalculate_all(self):
        """Tüm parametreleri mevcut performansa göre güncelle."""
        recent = self.trade_history[-LOOKBACK_TRADES:] if len(self.trade_history) >= 5 else None

        # 1. Güven Eşiği
        self.min_confidence = self._calc_min_confidence(recent)

        # 2. Kelly Fraction
        self.kelly_fraction = self._calc_kelly_fraction(recent)

        # 3. Kaldıraç
        self.base_leverage  = self._calc_leverage(recent)

        # 4. TP/SL Oranı
        self.tp_multiplier  = self._calc_tp_multiplier(recent)

        # 5. Max Pozisyon
        self.max_positions  = self._calc_max_positions()

    def _calc_min_confidence(self, recent: Optional[List[Dict]]) -> float:
        """
        Düşük doğruluk → eşiği yükselt (daha seçici ol)
        Yüksek doğruluk → eşiği biraz düşür (daha fazla fırsat yakala)
        Drawdown varsa → eşiği artır
        """
        base = 0.80

        if recent and len(recent) >= 5:
            wins = sum(1 for t in recent if t['is_win'])
            win_rate = wins / len(recent)

            # Win rate'e göre ayarla
            if win_rate >= 0.70:    # Mükemmel — biraz daha esnek ol
                base = 0.77
            elif win_rate >= 0.60:  # İyi
                base = 0.79
            elif win_rate >= 0.50:  # Orta
                base = 0.81
            elif win_rate >= 0.40:  # Zayıf — daha seçici
                base = 0.84
            else:                   # Kötü — çok seçici
                base = 0.87

        # Drawdown cezası
        if self.current_drawdown >= 30:
            base += 0.06   # Ciddi drawdown: çok seçici
        elif self.current_drawdown >= 20:
            base += 0.04
        elif self.current_drawdown >= 10:
            base += 0.02

        # Kayıp serisi cezası
        if self.consecutive_losses >= 4:
            base += 0.04
        elif self.consecutive_losses >= 2:
            base += 0.02

        # Kazanç serisi bonusu
        if self.consecutive_wins >= 5:
            base -= 0.02

        return round(max(MIN_CONFIDENCE, min(MAX_CONFIDENCE, base)), 3)

    def _calc_kelly_fraction(self, recent: Optional[List[Dict]]) -> float:
        """
        Kelly Criterion: f* = (W*R - L) / R
          W = win_rate, L = loss_rate, R = avg_win / avg_loss (R:R gerçek)
        Güvenlik için tam Kelly yerine yarısını veya çeyreğini kullan.
        """
        if not recent or len(recent) < 5:
            return 0.20  # Yeterli veri yok: muhafazakar başla

        wins  = [t for t in recent if t['is_win']]
        loses = [t for t in recent if not t['is_win']]

        if not wins or not loses:
            # Sadece kazanç veya sadece kayıp: orta yolu seç
            return 0.25 if wins else 0.10

        win_rate  = len(wins) / len(recent)
        loss_rate = 1 - win_rate
        avg_win   = abs(sum(t['pnl_pct'] for t in wins)  / len(wins))
        avg_loss  = abs(sum(t['pnl_pct'] for t in loses) / len(loses))

        if avg_loss == 0:
            return 0.20

        rr_ratio = avg_win / avg_loss  # Gerçek R:R

        # Tam Kelly formülü
        full_kelly = (win_rate * rr_ratio - loss_rate) / rr_ratio

        if full_kelly <= 0:
            # Negatif beklenti — minimum ile devam et
            logger.warning(f"[ADAPTIVE] Negatif Kelly ({full_kelly:.3f})! "
                           f"win_rate={win_rate:.2f} R:R={rr_ratio:.2f} — minimum kullanılıyor")
            return 0.08

        # Fractional Kelly (riski sınırla)
        # Drawdown'a göre Kelly'nin ne kadarını kullan
        if self.current_drawdown >= 20:
            multiplier = 0.15   # Ciddi drawdown: çok küçük bahisler
        elif self.current_drawdown >= 10:
            multiplier = 0.20
        elif win_rate >= 0.65:
            multiplier = 0.35   # Güçlü performans: Kelly'nin %35'i
        else:
            multiplier = 0.25   # Normal: Kelly'nin %25'i

        fractional = full_kelly * multiplier

        logger.debug(f"[KELLY] win={win_rate:.2f} R:R={rr_ratio:.2f} "
                     f"full={full_kelly:.3f} frac({multiplier})={fractional:.3f}")

        return round(max(0.05, min(0.35, fractional)), 3)

    def _calc_leverage(self, recent: Optional[List[Dict]]) -> int:
        """
        Kaldıraç = f(hesap büyümesi, win_rate, drawdown, streak)
        Küçük hesap ($100) için agresif ama kontrollü.
        """
        # Temel: hesap büyümesine göre
        growth = self.current_capital / self.initial_capital
        if growth >= 3.0:       # 3x büyüme: daha muhafazakar
            base_lev = 8
        elif growth >= 2.0:     # 2x büyüme
            base_lev = 10
        elif growth >= 1.5:     # %50 büyüme
            base_lev = 12
        elif growth >= 1.0:     # Başlangıç
            base_lev = 7
        else:                   # Zarar: kaldırACı düşür
            base_lev = 4

        if recent and len(recent) >= 5:
            wins = sum(1 for t in recent if t['is_win'])
            win_rate = wins / len(recent)
            # Win rate bonusu/cezası
            if win_rate >= 0.70:
                base_lev = min(MAX_LEVERAGE, base_lev + 3)
            elif win_rate < 0.40:
                base_lev = max(MIN_LEVERAGE, base_lev - 3)

        # Drawdown cezası
        if self.current_drawdown >= 30:
            base_lev = max(MIN_LEVERAGE, base_lev - 4)
        elif self.current_drawdown >= 20:
            base_lev = max(MIN_LEVERAGE, base_lev - 3)
        elif self.current_drawdown >= 10:
            base_lev = max(MIN_LEVERAGE, base_lev - 2)

        # Streak düzeltmesi
        if self.consecutive_losses >= 3:
            base_lev = max(MIN_LEVERAGE, base_lev - 2)
        if self.consecutive_wins >= 4:
            base_lev = min(MAX_LEVERAGE, base_lev + 2)

        return int(max(MIN_LEVERAGE, min(MAX_LEVERAGE, base_lev)))

    def _calc_tp_multiplier(self, recent: Optional[List[Dict]]) -> float:
        """
        TP/SL oranı (R:R)
        Yüksek win_rate → daha agresif TP hedefi (daha yüksek R:R)
        Düşük win_rate  → daha geniş TP (zaman ver) ama dar SL
        """
        if not recent or len(recent) < 5:
            return 2.5  # Varsayılan 2.5:1 R:R

        wins = sum(1 for t in recent if t['is_win'])
        win_rate = wins / len(recent)

        if win_rate >= 0.65:
            return 3.5   # Çok başarılı: agresif hedef
        elif win_rate >= 0.55:
            return 3.0
        elif win_rate >= 0.45:
            return 2.5
        elif win_rate >= 0.35:
            return 2.0   # Zayıf: daha gerçekçi hedef
        else:
            return 1.8   # Kötü: küçük kar al, zarar azalt

    def _calc_max_positions(self) -> int:
        """
        Drawdown varken az pozisyon tut.
        İyi momentum'da daha fazla pozisyon.
        """
        if self.current_drawdown >= 25:
            return 2
        elif self.current_drawdown >= 15:
            return 3
        elif self.current_drawdown >= 5:
            return 4
        elif self.consecutive_wins >= 3:
            return 5    # Momentum var
        else:
            return 5    # Normal

    # ─── Pozisyon Boyutu Hesapla ───────────────────────────────────────────────

    def get_position_size(self, balance: float, confidence: float,
                          n_open_positions: int, volatility_pct: float = 5.0) -> float:
        """
        Kelly Criterion ile pozisyon boyutu.

        Args:
            balance           : Mevcut bakiye ($)
            confidence        : AI güven skoru (0-1)
            n_open_positions  : Zaten açık pozisyon sayısı
            volatility_pct    : Coin'in son 24h volatilitesi (%)

        Returns:
            position_size_usd : $
        """
        # Kelly bazlı boyut
        kelly_size = balance * self.kelly_fraction

        # Güven çarpanı: yüksek güven → daha büyük bahis
        # 0.80 → 1.0x, 0.90 → 1.5x, 0.95 → 2.0x
        conf_multiplier = 1.0 + (confidence - 0.80) * 5.0  # 0.80→1.0, 0.95→1.75
        conf_multiplier = max(0.5, min(2.5, conf_multiplier))

        # Volatilite ayarı: yüksek volatilite → küçük pozisyon
        # Normal: 5%, Her %1 fazla volatilite → %10 küçült
        vol_factor = 1.0 - max(0, (volatility_pct - 5.0)) * 0.05
        vol_factor = max(0.4, min(1.2, vol_factor))

        # Pozisyon sayısı düzeltmesi: çok fazla açık pozisyon → küçük boyut
        max_pos = self.max_positions
        if n_open_positions >= max_pos - 1:
            pos_factor = 0.60   # Son slot: daha küçük gir
        elif n_open_positions >= max_pos - 2:
            pos_factor = 0.80
        else:
            pos_factor = 1.0

        # Streak düzeltmesi
        if self.consecutive_losses >= 3:
            streak_factor = 0.6   # Kayıp serisi: küçük bahisler
        elif self.consecutive_losses >= 2:
            streak_factor = 0.75
        elif self.consecutive_wins >= 4:
            streak_factor = 1.15  # Kazanç serisi: biraz daha büyük
        else:
            streak_factor = 1.0

        # Drawdown koruyucusu
        if self.current_drawdown >= 20:
            dd_factor = 0.50
        elif self.current_drawdown >= 10:
            dd_factor = 0.70
        else:
            dd_factor = 1.0

        raw_size = kelly_size * conf_multiplier * vol_factor * pos_factor * streak_factor * dd_factor

        # Sınır uygula
        min_size = max(5.0, balance * MIN_POSITION_PCT)
        max_size = balance * MAX_POSITION_PCT
        final_size = max(min_size, min(max_size, raw_size))

        logger.debug(
            f"[SIZE] bal={balance:.2f} kelly_base={kelly_size:.2f} "
            f"conf_mult={conf_multiplier:.2f} vol={vol_factor:.2f} "
            f"pos={pos_factor:.2f} streak={streak_factor:.2f} dd={dd_factor:.2f} "
            f"→ {final_size:.2f}$"
        )
        return round(final_size, 2)

    def get_leverage(self, confidence: float, volatility_pct: float = 5.0) -> int:
        """
        Güven ve volatiliteye göre kaldıraç.
        """
        base = self.base_leverage

        # Güven çarpanı
        if confidence >= 0.93:
            conf_add = 8
        elif confidence >= 0.89:
            conf_add = 5
        elif confidence >= 0.85:
            conf_add = 3
        elif confidence >= 0.82:
            conf_add = 1
        else:
            conf_add = 0

        # Volatilite düzeltmesi
        if volatility_pct >= 15:
            vol_sub = 4   # Çok volatil: kaldıraç azalt
        elif volatility_pct >= 10:
            vol_sub = 2
        elif volatility_pct >= 7:
            vol_sub = 1
        else:
            vol_sub = 0

        lev = base + conf_add - vol_sub
        return int(max(MIN_LEVERAGE, min(MAX_LEVERAGE, lev)))

    def get_tp_sl(self, price: float, side: str, confidence: float,
                  atr_pct: float = 3.0, volatility_pct: float = 5.0) -> Tuple[float, float]:
        """
        ATR bazlı TP/SL hesapla.

        Args:
            price         : Giriş fiyatı
            side          : 'BUY' veya 'SELL'
            confidence    : AI güven skoru
            atr_pct       : ATR (% cinsinden fiyatın yüzdesi)
            volatility_pct: 24h volatilite (%)

        Returns:
            (take_profit_price, stop_loss_price)
        """
        # SL = ATR'nin 1x-2x'i (volatiliteye göre)
        # Düşük volatilite → dar SL, Yüksek volatilite → geniş SL
        sl_atr_multiplier = 1.0 + (volatility_pct / 20.0)  # 5% vol→1.25, 10%→1.5
        sl_pct = atr_pct * sl_atr_multiplier

        # TP = SL * tp_multiplier (R:R oranı)
        # Güven yüksekse daha agresif TP
        tp_multiplier = self.tp_multiplier
        if confidence >= 0.92:
            tp_multiplier *= 1.3  # Çok güçlü sinyal: daha geniş TP
        elif confidence >= 0.87:
            tp_multiplier *= 1.1

        tp_pct = sl_pct * tp_multiplier

        # Sınır uygula
        sl_pct = max(MIN_SL_PCT, min(MAX_SL_PCT, sl_pct))
        tp_pct = max(MIN_TP_PCT, min(MAX_TP_PCT, tp_pct))

        if side == 'BUY':
            take_profit = price * (1 + tp_pct / 100)
            stop_loss   = price * (1 - sl_pct / 100)
        else:  # SHORT
            take_profit = price * (1 - tp_pct / 100)
            stop_loss   = price * (1 + sl_pct / 100)

        logger.debug(
            f"[TP/SL] price={price:.4f} side={side} conf={confidence:.2f} "
            f"ATR={atr_pct:.2f}% vol={volatility_pct:.1f}% "
            f"sl_pct={sl_pct:.2f}% tp_pct={tp_pct:.2f}% "
            f"R:R={tp_pct/sl_pct:.2f}"
        )
        return round(take_profit, 6), round(stop_loss, 6)

    def get_effective_min_confidence(self, n_open_positions: int) -> float:
        """
        Pozisyon sayısına ve mevcut performansa göre etkili güven eşiği.
        """
        base = self.min_confidence

        # Slot bazlı artış
        max_pos = self.max_positions
        if n_open_positions >= max_pos - 1:
            # Son slot: +0.05 ekstra
            slot_add = 0.05
        elif n_open_positions >= max_pos - 2:
            slot_add = 0.03
        else:
            slot_add = 0.0

        result = min(MAX_CONFIDENCE, base + slot_add)
        return round(result, 3)

    # ─── Durum Özeti ──────────────────────────────────────────────────────────

    def get_status(self) -> Dict:
        """Dashboard ve loglama için mevcut parametreler."""
        recent = self.trade_history[-LOOKBACK_TRADES:] if self.trade_history else []
        wins   = sum(1 for t in recent if t['is_win']) if recent else 0
        win_rate = wins / len(recent) if recent else 0.0

        return {
            'min_confidence'     : self.min_confidence,
            'kelly_fraction'     : self.kelly_fraction,
            'base_leverage'      : self.base_leverage,
            'tp_multiplier'      : self.tp_multiplier,
            'max_positions'      : self.max_positions,
            'current_drawdown'   : round(self.current_drawdown, 2),
            'peak_capital'       : round(self.peak_capital, 2),
            'consecutive_wins'   : self.consecutive_wins,
            'consecutive_losses' : self.consecutive_losses,
            'win_rate_recent'    : round(win_rate * 100, 1),
            'trades_in_window'   : len(recent),
            'capital_growth_pct' : round((self.current_capital / self.initial_capital - 1) * 100, 2),
        }

    def update_capital(self, current_balance: float):
        """Bakiye değiştiğinde çağrılır (pozisyon açılırken, PnL güncellenirken)."""
        self.current_capital = current_balance
        if current_balance > self.peak_capital:
            self.peak_capital = current_balance
        if self.peak_capital > 0:
            self.current_drawdown = max(0.0, (self.peak_capital - current_balance) / self.peak_capital * 100)

    def get_atr_pct(self, ohlcv: List) -> float:
        """
        OHLCV listesinden ATR'yi fiyat yüzdesi olarak hesapla.
        ohlcv: [[timestamp, open, high, low, close, vol], ...]
        """
        if not ohlcv or len(ohlcv) < 10:
            return 3.0  # Varsayılan

        trs = []
        for i in range(1, min(len(ohlcv), 20)):
            h = ohlcv[i][2]
            l = ohlcv[i][3]
            prev_c = ohlcv[i-1][4]
            tr = max(h - l, abs(h - prev_c), abs(l - prev_c))
            trs.append(tr)

        if not trs:
            return 3.0

        atr = sum(trs) / len(trs)
        close = ohlcv[-1][4]
        if close <= 0:
            return 3.0

        return round((atr / close) * 100, 3)

    def get_volatility_pct(self, ohlcv: List) -> float:
        """24h yüzde volatilitesi (high-low / close * 100)."""
        if not ohlcv or len(ohlcv) < 1:
            return 5.0
        # Son 24 mum (1h chart için 24 mum = 24 saat)
        last = ohlcv[-min(24, len(ohlcv)):]
        high  = max(c[2] for c in last)
        low   = min(c[3] for c in last)
        close = ohlcv[-1][4]
        if close <= 0:
            return 5.0
        return round((high - low) / close * 100, 2)
