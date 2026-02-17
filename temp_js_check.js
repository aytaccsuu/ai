
        // Formatting Utilities
        const fmtMoney = (val) => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(val);
        const fmtPct = (val) => (typeof val === 'number' ? (val >= 0 ? '+' : '') + val.toFixed(2) + '%' : '0.00%');
        const getColor = (val) => val >= 0 ? 'positive' : 'negative';

        // Safe DOM Helpers
        function safeSetText(id, value) {
            const el = document.getElementById(id);
            if (el) el.textContent = value;
        }
        function safeSetClass(id, className) {
            const el = document.getElementById(id);
            if (el) el.className = className;
        }

        // Translation Helper (Simple Map)
        const trMap = {
            'Net Long': 'Net Uzun (Alış)', 'Net Short': 'Net Kısa (Satış)', 'Neutral': 'Nötr',
            'Strong Buy': 'Güçlü Al', 'Buy': 'Al', 'Sell': 'Sat', 'Strong Sell': 'Güçlü Sat', 'Hold': 'Tut',
            'Greed': 'Açgözlülük', 'Extreme Greed': 'Aşırı Açgözlülük', 'Fear': 'Korku', 'Extreme Fear': 'Aşırı Korku'
        };
        const t = (text) => trMap[text] || text;

        // 1. Update Dashboard (Status, Portfolio, Stats, Trades, Signals)
        function updateDashboard() {
            fetch('/api/status')
                .then(r => r.json())
                .then(data => {
                    // Update AI Badge
                    if(data.active_ai_engine) {
                        document.getElementById('ai-engine-display').textContent = data.active_ai_engine.toUpperCase();
                    }

                    // Portfolio - LIVE PnL Calculation
                    // Calculate unrealized PnL from open positions with current prices
                    let totalUnrealizedPnl = 0;
                    if (data.open_positions && data.open_positions.length > 0) {
                        data.open_positions.forEach(pos => {
                            totalUnrealizedPnl += (pos.pnl_usd || 0);
                        });
                    }
                    
                    const initCap = data.initial_capital || 500;
                    
                    // Use Backend Calculated Portfolio (includes Margin + PnL + Balance)
                    const livePortfolioValue = data.portfolio_value || (data.balance_usd + totalUnrealizedPnl);
                    
                    const pnlVal = livePortfolioValue - initCap;
                    const pnlPct = (pnlVal / initCap) * 100;
                    
                    safeSetText('portfolio-total', fmtMoney(livePortfolioValue));
                    const pnlEl = document.getElementById('portfolio-pnl');
                    if (pnlEl) {
                        pnlEl.textContent = `${fmtMoney(pnlVal)} (${fmtPct(pnlPct)})`;
                        pnlEl.className = 'portfolio-change ' + getColor(pnlVal);
                    }

                    // MACRO & CALENDAR POPULATION
                    const macroContainer = document.getElementById('macro-container');
                    if (macroContainer && data.macro_data) {
                        // RE-ORGANIZED LAYOUT
                        let html = '<div style="display:grid; grid-template-columns: repeat(2, 1fr); gap: 15px;">';

                        // 1. MACRO (1st Column)
                        html += '<div><h4 style="margin-bottom:10px; color:var(--text-primary); font-size:12px;">📈 MAKRO EKONOMİK GÖRÜNÜM</h4>';
                        html += '<div style="background:var(--bg-elevated); padding:15px; border-radius:8px; height: 180px; overflow-y:auto;">';
                        if (data.macro_data && Object.keys(data.macro_data).length > 0) {
                            Object.entries(data.macro_data).forEach(function(entry) {
                                var key = entry[0], val = entry[1];
                                if (key === 'timestamp') return;
                                var displayValue = '--';
                                var changeValue = '';
                                var color = 'var(--text-secondary)';
                                if (typeof val === 'object' && val !== null) {
                                    displayValue = val.value || '--';
                                    var change = val.change_pct || 0;
                                    if (change !== 0) {
                                        changeValue = ' (' + (change > 0 ? '+' : '') + change.toFixed(2) + '%)';
                                        color = change > 0 ? 'var(--success)' : 'var(--danger)';
                                    }
                                } else if (typeof val === 'number') { displayValue = val.toFixed(2);
                                } else if (typeof val === 'string') { displayValue = val; }
                                html += '<div style="display:flex; justify-content:space-between; margin-bottom:8px; border-bottom:1px solid var(--border-primary); padding-bottom:4px;">' +
                                    '<span style="color:var(--text-secondary); font-size:10px;">' + String(key).toUpperCase() + '</span>' +
                                    '<span style="font-family:monospace; font-weight:600; font-size:11px; color:' + color + ';">' + displayValue + changeValue + '</span>' +
                                '</div>';
                            });
                        } else { html += '<div style="text-align:center; color:var(--text-secondary); font-size:11px;">Yükleniyor...</div>'; }
                        html += '</div></div>';

                        // 2. SENTIMENT (2nd Column)
                        html += '<div><h4 style="margin-bottom:10px; color:var(--text-primary); font-size:12px;">🎭 MARKET SENTIMENT</h4>';
                        html += '<div style="background:var(--bg-elevated); padding:15px; border-radius:8px; height: 180px;">';
                        if (data.market_sentiment && data.market_sentiment.fear_greed) {
                            const fg = data.market_sentiment.fear_greed;
                            const fgValue = fg.value || 0;
                            const fgClass = fg.turkish_class || fg.classification || 'Bilinmiyor';
                            const color = fgValue < 25 ? 'var(--danger)' : (fgValue > 75 ? 'var(--success)' : 'var(--accent-yellow)');
                            html += `<div style="text-align:center; margin-bottom:10px;">
                                        <div style="font-size:24px; font-weight:700; color:${color}; margin-bottom:4px;">${fgValue}</div>
                                        <div style="font-size:11px; color:var(--text-secondary);">${fgClass}</div>
                                     </div>`;
                            let btcDom = 0;
                            if (data.market_sentiment.btc_dom_data && data.market_sentiment.btc_dom_data.btc) btcDom = data.market_sentiment.btc_dom_data.btc;
                            else if (data.market_sentiment.btc_dominance) btcDom = typeof data.market_sentiment.btc_dominance === 'object' ? (data.market_sentiment.btc_dominance.btc || 0) : data.market_sentiment.btc_dominance;
                            if (btcDom > 0) {
                                html += `<div style="border-top:1px solid var(--border-secondary); padding-top:8px; display:flex; justify-content:space-between; align-items:center;">
                                            <div style="font-size:10px; color:var(--text-secondary);">BTC Dominance</div>
                                            <div style="font-family:monospace; font-weight:600; font-size:12px;">${Number(btcDom).toFixed(1)}%</div>
                                         </div>`;
                            }
                        } else { html += '<div style="text-align:center; color:var(--text-secondary); font-size:11px;">Yükleniyor...</div>'; }
                        html += '</div></div>';

                        // 3. WHALE (3rd Column)
                        html += '<div><h4 style="margin-bottom:10px; color:var(--text-primary); font-size:12px;">🐋 BALİNA HAREKETLERİ</h4>';
                        html += '<div style="background:var(--bg-elevated); padding:15px; border-radius:8px; height: 180px;">';
                        if (data.whale_activity && Object.keys(data.whale_activity).length > 0) {
                           const w = data.whale_activity;
                           const sentiment = w.sentiment || w.whale_sentiment || 'NEUTRAL';
                           let sColor = 'var(--text-secondary)';
                           if(sentiment.includes('BUY')) sColor = 'var(--success)';
                           if(sentiment.includes('SELL')) sColor = 'var(--danger)';
                           html += `<div style="text-align:center; margin-bottom:10px;">
                                    <div style="font-size:16px; font-weight:700; color:${sColor}; margin-bottom:5px;">${sentiment}</div>
                                    <div style="font-size:11px;">Skor: <strong>${w.sentiment_score || 0}</strong></div>
                                    </div>`;
                           const buyVol = w.buy_volume_formatted || (w.buy_pressure_usd ? `$${Number(w.buy_pressure_usd).toLocaleString()}` : '$0');
                           const sellVol = w.sell_volume_formatted || (w.sell_pressure_usd ? `$${Number(w.sell_pressure_usd).toLocaleString()}` : '$0');
                           html += `<div style="display:grid; grid-template-columns: 1fr 1fr; gap:5px; margin-top:10px;">
                                    <div style="text-align:center; background:rgba(14,203,129,0.1); padding:5px; border-radius:4px;"><div style="font-size:9px; color:var(--success);">ALIM</div><div style="font-size:10px; font-weight:600;">${buyVol}</div></div>
                                    <div style="text-align:center; background:rgba(246,70,93,0.1); padding:5px; border-radius:4px;"><div style="font-size:9px; color:var(--danger);">SATIM</div><div style="font-size:10px; font-weight:600;">${sellVol}</div></div>
                                    </div>`;
                        } else { html += '<div style="text-align:center; color:var(--text-secondary); font-size:11px; padding:20px;">Yükleniyor...</div>'; }
                        html += '</div></div>';

                        // 4. ECONOMIC CALENDAR (Full Width)
                        html += '<div style="grid-column: span 3; margin-top: 10px;">';
                        html += '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">';
                        html += '<h4 style="color:var(--text-primary); font-size:12px; margin:0;">EKONOMIK TAKVIM</h4>';
                        html += '<a href="https://tr.investing.com/economic-calendar/" target="_blank" style="font-size:10px; color:var(--accent-blue); text-decoration:none;">tr.investing.com</a>';
                        html += '</div>';
                        html += '<div style="background:var(--bg-elevated); border-radius:8px; overflow:hidden;">';

                        // Safe mode banner
                        if (data.safe_mode && !data.safe_mode.is_safe) {
                            var smReason = String(data.safe_mode.reason || '').replace(/[<>]/g, '');
                            html += '<div style="background:rgba(246,70,93,0.2); color:#F6465D; padding:8px 12px; font-weight:600; font-size:11px;">SAFE MODE AKTIF: ' + smReason + '</div>';
                        } else {
                            html += '<div style="background:rgba(14,203,129,0.1); color:#0ECB81; padding:6px 12px; font-size:10px; font-weight:600;">SAFE MODE PASIF</div>';
                        }

                        // ForexFactory data table
                        if (data.economic_calendar && data.economic_calendar.length > 0) {
                            html += '<table style="width:100%; border-collapse:collapse; font-size:11px;">';
                            html += '<thead><tr style="border-bottom:1px solid var(--border-primary); color:var(--text-tertiary); font-size:10px;">' +
                                '<th style="padding:6px 8px; text-align:left; font-weight:500;">SAAT (TR)</th>' +
                                '<th style="padding:6px 8px; text-align:left; font-weight:500;">KUR</th>' +
                                '<th style="padding:6px 8px; text-align:left; font-weight:500;">ETKİ</th>' +
                                '<th style="padding:6px 8px; text-align:left; font-weight:500;">OLAY</th>' +
                                '<th style="padding:6px 8px; text-align:right; font-weight:500;">BEKLENTI</th>' +
                                '<th style="padding:6px 8px; text-align:right; font-weight:500;">ÖNCEKİ</th>' +
                                '<th style="padding:6px 8px; text-align:right; font-weight:500;">GERÇEK</th>' +
                                '</tr></thead><tbody>';

                            data.economic_calendar.forEach(function(ev) {
                                var impColor = ev.impact === 'High' ? 'var(--danger)' : ev.impact === 'Medium' ? 'var(--accent-yellow)' : 'var(--text-tertiary)';
                                var impLabel = ev.impact === 'High' ? 'YÜK' : ev.impact === 'Medium' ? 'ORT' : 'DUS';
                                var dateParts = String(ev.date || '').split('T');
                                var timeStr = dateParts.length > 1 ? dateParts[1].substring(0,5) : dateParts[0].substring(5);
                                var dateStr = dateParts[0] || '';
                                var rowBg = ev.impact === 'High' ? 'background:rgba(246,70,93,0.04);' : '';
                                var actualTxt = ev.actual || '';
                                var actualColor = '';
                                if (actualTxt && ev.forecast) {
                                    var a = parseFloat(actualTxt), f = parseFloat(ev.forecast);
                                    if (!isNaN(a) && !isNaN(f)) actualColor = a >= f ? 'color:var(--success);' : 'color:var(--danger);';
                                }
                                html += '<tr style="border-bottom:1px solid var(--border-secondary);' + rowBg + '">' +
                                    '<td style="padding:5px 8px; color:var(--text-secondary); white-space:nowrap;">' + timeStr + '<br><span style="font-size:9px;opacity:0.6;">' + dateStr + '</span></td>' +
                                    '<td style="padding:5px 8px; font-weight:700; font-size:11px;">' + (ev.currency || '') + '</td>' +
                                    '<td style="padding:5px 8px;"><span style="color:' + impColor + '; font-weight:600; font-size:10px;">' + impLabel + '</span></td>' +
                                    '<td style="padding:5px 8px; color:var(--text-primary);">' + String(ev.title || '') + '</td>' +
                                    '<td style="padding:5px 8px; text-align:right; color:var(--text-secondary);">' + (ev.forecast || '—') + '</td>' +
                                    '<td style="padding:5px 8px; text-align:right; color:var(--text-secondary);">' + (ev.previous || '—') + '</td>' +
                                    '<td style="padding:5px 8px; text-align:right; font-weight:600;' + actualColor + '">' + (actualTxt || '—') + '</td>' +
                                    '</tr>';
                            });
                            html += '</tbody></table>';
                        } else {
                            // Fallback: Investing.com iframe
                            html += '<iframe src="https://sslecal2.investing.com?columns=exc_flags,exc_currency,exc_importance,exc_actual,exc_forecast,exc_previous&importance=2,3&features=datepicker,timezone&countries=5,72,4,25&calType=week&timeZone=55&lang=10" width="100%" height="500" frameborder="0" allowtransparency="true" marginwidth="0" marginheight="0" style="display:block;"></iframe>';
                        }
                        html += '</div></div>';

                        // 5. NEWS (Full Width)
                        html += '<div style="grid-column: span 3; margin-top: 20px;"><h4 style="margin-bottom:10px; color:var(--text-primary); font-size:12px;">📰 GÜNCEL HABERLER (KRİPTO & EKONOMİ)</h4>';
                        html += '<div style="background:var(--bg-elevated); padding:15px; border-radius:8px; min-height: 250px;">';
                        html += '<div id="news-grid-container" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 15px;">';
                        const newsList = data.news || []; 
                        if (newsList.length > 0) {
                            newsList.forEach(n => {
                                let timeStr = '';
                                try {
                                    if(n.published_at) timeStr = new Date(n.published_at).toLocaleTimeString('tr-TR', {hour:'2-digit', minute:'2-digit'});
                                    else if(n.published) timeStr = new Date(n.published).toLocaleTimeString('tr-TR', {hour:'2-digit', minute:'2-digit'});
                                } catch(e) {}
                                html += `<div style="background: rgba(255,255,255,0.03); border-radius: 6px; padding: 12px; border: 1px solid var(--border-primary); display: flex; flex-direction: column; justify-content: space-between;">
                                    <div style="font-size:12px; font-weight:600; line-height:1.4; margin-bottom:8px;">
                                        <a href="${n.url}" target="_blank" style="color:var(--text-primary); text-decoration:none;">${n.title}</a>
                                    </div>
                                    <div style="display:flex; justify-content:space-between; font-size:10px; color:var(--text-secondary); align-items: center;">
                                        <span style="background: var(--bg-hover); padding: 2px 6px; border-radius: 4px; font-weight:600;">${n.source || n.category || 'HABER'}</span>
                                        <span>${timeStr}</span>
                                    </div>
                                </div>`;
                            });
                        } else { html += '<div style="grid-column: span 2; text-align:center; color:var(--text-secondary); padding:40px;">Haber verisi yüklenemiyor. Lütfen bekleyin...</div>'; }
                        html += '</div></div></div>';

                        html += '</div>'; // End Grid
                        macroContainer.innerHTML = html;
                    } 

                    // Stats
                    document.getElementById('balance-cash').textContent = fmtMoney(data.balance_usd);
                    
                    if(data.performance) {
                        safeSetText('total-trades', data.performance.total_trades || 0);
                        safeSetText('win-rate', (data.performance.win_rate || 0).toFixed(1) + '%');
                        
                        const bestTradeEl = document.getElementById('best-trade');
                        if (bestTradeEl) {
                            bestTradeEl.textContent = fmtPct(data.performance.best_trade || 0);
                            bestTradeEl.className = 'stat-value ' + getColor(data.performance.best_trade || 0);
                        }
                    }

                    // Open Orders
                    const ordersContainer = document.getElementById('orders-container');
                    if (data.open_positions && data.open_positions.length > 0) {
                        ordersContainer.innerHTML = data.open_positions.map(function(pos) {
                            const pDec = (pos.entry_price || 0) < 1 ? 6 : 2;
                            const sideColor = pos.side === 'BUY' ? 'rgba(14,203,129,0.15)' : 'rgba(246,70,93,0.15)';
                            const sideTextColor = pos.side === 'BUY' ? 'var(--success)' : 'var(--danger)';
                            const trailingHtml = pos.trailing_active && pos.trailing_stop_pnl != null
                                ? '<div style="font-size: 9px; color: #ff9800; margin-top: 4px; font-weight:600;">Kar Koruma: +$' + (pos.trailing_stop_pnl || 0).toFixed(2) + '</div>'
                                : '';
                            const monitorHtml = pos.smart_monitoring
                                ? '<div style="font-size: 9px; color: var(--accent-blue); margin-top: 4px;">AI Izlemede (' + (pos.last_check || '') + ')</div>'
                                : '';
                            const pnlSign = (pos.pnl_usd || 0) >= 0 ? '+' : '';
                            return '<div class="order-card" style="background: var(--bg-elevated); border-radius: 6px; padding: 12px; margin-bottom: 8px; border: 1px solid var(--border-primary); display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px; align-items: center;">' +
                                '<div>' +
                                    '<div style="font-family:monospace; font-weight: 600; font-size: 14px;">' + (pos.symbol || '') + ' <span style="font-size: 10px; color: var(--text-secondary);">' + (pos.leverage || '') + 'x</span></div>' +
                                    '<div style="font-size: 10px; padding: 2px 6px; border-radius: 3px; background: ' + sideColor + '; color: ' + sideTextColor + '; font-weight: 600; display: inline-block; margin-top: 4px;">' + (pos.side || '') + '</div>' +
                                    trailingHtml + monitorHtml +
                                '</div>' +
                                '<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 4px; font-size: 11px;">' +
                                    '<div style="color: var(--text-secondary);">Giris</div>' +
                                    '<div style="text-align: right; font-family:monospace;">$' + (pos.entry_price || 0).toFixed(pDec) + '</div>' +
                                    '<div style="color: var(--text-secondary);">Guncel</div>' +
                                    '<div style="text-align: right; font-family:monospace; font-weight: 600;">$' + (pos.current_price || 0).toFixed(pDec) + '</div>' +
                                    '<div style="color: var(--text-secondary);">Buyukluk</div>' +
                                    '<div style="text-align: right; font-family:monospace;">$' + (pos.position_size_usd || pos.size_usd || 0).toFixed(0) + '</div>' +
                                    '<div style="color: var(--success); opacity: 0.8;">TP</div>' +
                                    '<div style="text-align: right; font-family:monospace; color: var(--success);">$' + (pos.take_profit || 0).toFixed(pDec) + '</div>' +
                                    '<div style="color: var(--danger); opacity: 0.8;">SL</div>' +
                                    '<div style="text-align: right; font-family:monospace; color: var(--danger);">$' + (pos.stop_loss || 0).toFixed(pDec) + '</div>' +
                                    '<div style="color: #ff9800; opacity: 0.9;">LIQ</div>' +
                                    '<div style="text-align: right; font-family:monospace; color: #ff9800; font-weight: 600;">$' + (pos.liquidation_price || 0).toFixed(pDec) + '</div>' +
                                '</div>' +
                                '<div style="text-align: right;">' +
                                    '<div style="font-size: 10px; color: var(--text-secondary);">Kar/Zarar</div>' +
                                    '<div style="font-family:monospace; font-size: 14px; font-weight: 700;" class="' + getColor(pos.pnl_pct || 0) + '">' + fmtPct(pos.pnl_pct || 0) + '</div>' +
                                    '<div style="font-family:monospace; font-size: 11px; font-weight: 600;" class="' + getColor(pos.pnl_usd || 0) + '">' + pnlSign + (pos.pnl_usd || 0).toFixed(2) + '</div>' +
                                    '<div style="font-size: 10px; color: var(--text-secondary); margin-top: 4px;">' + (pos.hold_time || '') + '</div>' +
                                '</div>' +
                            '</div>';
                        }).join('');
                    } else {
                        ordersContainer.innerHTML = '<div style="text-align: center; color: var(--text-secondary); padding: 20px;">Acik islem yok</div>';
                    }

                    // AI Signals - Newest first
                    const signalsContainer = document.getElementById('signals-container');
                    if (data.ai_decisions && data.ai_decisions.length > 0) {
                        // Sort newest first by timestamp
                        const sortedSignals = [...data.ai_decisions].sort((a, b) => {
                            const ta = a.timestamp ? new Date(a.timestamp).getTime() : 0;
                            const tb = b.timestamp ? new Date(b.timestamp).getTime() : 0;
                            return tb - ta; // Descending (newest first)
                        });
                        signalsContainer.innerHTML = sortedSignals.map(sig => {
                            const type = sig.action.toUpperCase(); // BUY/SELL/HOLD
                            const typeTr = t(sig.action);
                            const typeClass = type === 'BUY' ? 'buy' : (type === 'SELL' ? 'sell' : 'hold');
                            const livePrice = sig.current_price ? `$${sig.current_price.toLocaleString(undefined, {minimumFractionDigits: sig.current_price < 1 ? 4 : 2})}` : '';
                            const conf = ((sig.confidence || 0) * 100).toFixed(0);
                            const confColor = sig.confidence >= 0.88 ? 'var(--success)' : sig.confidence >= 0.82 ? 'var(--accent-yellow)' : 'var(--text-secondary)';

                            // ── Indicators breakdown ───────────────────────────────
                            const ind = sig.indicators_used || {};
                            const rsi = ind.rsi != null ? ind.rsi.toFixed(0) : '—';
                            const rsiColor = ind.rsi > 70 ? 'var(--danger)' : ind.rsi < 30 ? 'var(--success)' : 'var(--text-primary)';
                            const macd = ind.macd_hist != null ? (ind.macd_hist >= 0 ? '+' : '') + ind.macd_hist.toFixed(4) : '—';
                            const macdColor = ind.macd_hist > 0 ? 'var(--success)' : ind.macd_hist < 0 ? 'var(--danger)' : 'var(--text-secondary)';
                            const stoch = ind.stoch_k != null ? ind.stoch_k.toFixed(0) : '—';
                            const atr = ind.atr_pct != null ? ind.atr_pct.toFixed(2) + '%' : '—';
                            const vol = ind.volume_spike != null ? ind.volume_spike.toFixed(2) + 'x' : '—';
                            const volColor = ind.volume_spike > 1.5 ? 'var(--accent-yellow)' : 'var(--text-primary)';
                            const bbPos = ind.bb_pos != null ? ind.bb_pos.toFixed(0) + '%' : '—';
                            const fg = ind.fear_greed != null ? ind.fear_greed : '—';
                            const vwap = ind.vwap_dist != null ? (ind.vwap_dist >= 0 ? '+' : '') + ind.vwap_dist.toFixed(2) + '%' : '—';
                            const p24h = ind.price_change_24h != null ? (ind.price_change_24h >= 0 ? '+' : '') + ind.price_change_24h.toFixed(2) + '%' : '—';
                            const p24hColor = ind.price_change_24h > 0 ? 'var(--success)' : ind.price_change_24h < 0 ? 'var(--danger)' : 'var(--text-primary)';
                            const bbSqueeze = sig.bb_squeeze ? '<span style="color:var(--accent-yellow);font-size:9px;"> BB-SQ</span>' : '';
                            const trendTxt = ind.trend || '—';

                            // ── MTF badges ─────────────────────────────────────────
                            const mtf = sig.mtf || {};
                            const mtfBadge = (tf, val) => {
                                const c = val === 'BULL' ? 'var(--success)' : val === 'BEAR' ? 'var(--danger)' : 'var(--text-secondary)';
                                return `<span style="font-size:9px;padding:1px 4px;border-radius:3px;background:${c}20;color:${c};border:1px solid ${c}40;">${tf}:${val||'?'}</span>`;
                            };

                            // ── Signal lists ────────────────────────────────────────
                            const bullSigs = sig.bull_signals || [];
                            const bearSigs = sig.bear_signals || [];
                            const sc = sig.signal_counts || {};
                            const nBull = sc.bull || 0;
                            const nBear = sc.bear || 0;

                            const makeSigList = (sigs, color) => sigs.length
                                ? sigs.map(s => `<div style="color:${color};font-size:9px;padding:1px 0;">• ${s}</div>`).join('')
                                : '';

                            const sigSection = (bullSigs.length || bearSigs.length) ? `
                                <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px;margin:6px 0;padding:6px;background:var(--bg-base);border-radius:4px;">
                                    <div>
                                        <div style="font-size:9px;color:var(--success);font-weight:600;margin-bottom:2px;">↑ BULL (${nBull})</div>
                                        ${makeSigList(bullSigs, 'var(--success)')}
                                    </div>
                                    <div>
                                        <div style="font-size:9px;color:var(--danger);font-weight:600;margin-bottom:2px;">↓ BEAR (${nBear})</div>
                                        ${makeSigList(bearSigs, 'var(--danger)')}
                                    </div>
                                </div>` : '';

                            // ── Lesson badge ────────────────────────────────────────
                            const lesson = sig.last_lesson;
                            const winRate = sig.win_rate_str || '';
                            const lessonBadge = lesson ? `
                                <div style="margin-top:5px;padding:5px 6px;background:rgba(255,200,50,0.07);border-left:2px solid var(--accent-yellow);border-radius:0 3px 3px 0;font-size:9px;color:var(--text-secondary);">
                                    <span style="color:var(--accent-yellow);font-weight:600;">DERS: </span>${lesson.substring(0,120)}${lesson.length>120?'…':''}
                                </div>` : '';

                            const winBadge = winRate ? `<span style="font-size:9px;color:var(--text-secondary);margin-left:6px;">${winRate}</span>` : '';

                            // ── Leverage / sizing ───────────────────────────────────
                            const lev = sig.leverage ? `${sig.leverage}x` : '';
                            const sl = sig.stop_loss_pct ? `-${sig.stop_loss_pct.toFixed(1)}%` : '';
                            const tp = sig.take_profit_pct ? `+${sig.take_profit_pct.toFixed(1)}%` : '';
                            const posSize = sig.position_size_pct ? `${sig.position_size_pct.toFixed(0)}%` : '';

                            return `
                                <div class="signal-card ${typeClass}" style="margin-bottom:6px;padding:8px;">
                                    <!-- Row 1: Header -->
                                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
                                        <div style="display:flex;align-items:center;gap:6px;">
                                            <span style="font-family:monospace;font-weight:700;font-size:12px;">${sig.symbol}</span>
                                            ${bbSqueeze}
                                            ${winBadge}
                                        </div>
                                        <div style="display:flex;align-items:center;gap:6px;">
                                            ${livePrice ? `<span style="font-size:10px;color:var(--text-secondary);">${livePrice}</span>` : ''}
                                            <span class="signal-type">${typeTr}</span>
                                            <span style="font-size:11px;font-weight:700;color:${confColor};">${conf}%</span>
                                        </div>
                                    </div>

                                    <!-- Row 2: Confidence bar (thin) -->
                                    <div style="height:3px;background:var(--bg-base);border-radius:2px;margin-bottom:5px;">
                                        <div style="width:${conf}%;height:100%;background:${confColor};border-radius:2px;"></div>
                                    </div>

                                    <!-- Row 3: MTF + SL/TP + TREND inline -->
                                    <div style="display:flex;flex-wrap:wrap;gap:3px;margin-bottom:5px;align-items:center;">
                                        ${mtfBadge('4h', mtf['4h'])}
                                        ${mtfBadge('1h', mtf['1h'])}
                                        ${mtfBadge('15m', mtf['15m'])}
                                        ${lev ? `<span style="font-size:9px;padding:1px 4px;border-radius:3px;background:rgba(255,255,255,0.05);color:var(--text-secondary);border:1px solid var(--border-secondary);">LEV ${lev}</span>` : ''}
                                        ${posSize ? `<span style="font-size:9px;padding:1px 4px;border-radius:3px;background:rgba(255,255,255,0.05);color:var(--text-secondary);border:1px solid var(--border-secondary);">SIZE ${posSize}</span>` : ''}
                                        ${sl ? `<span style="font-size:9px;padding:1px 4px;border-radius:3px;background:rgba(255,70,70,0.1);color:var(--danger);">SL ${sl}</span>` : ''}
                                        ${tp ? `<span style="font-size:9px;padding:1px 4px;border-radius:3px;background:rgba(70,255,120,0.1);color:var(--success);">TP ${tp}</span>` : ''}
                                        <span style="font-size:9px;color:var(--text-tertiary);">TREND:${trendTxt}</span>
                                    </div>

                                    <!-- Row 4: Two-column layout: indicators LEFT, signals RIGHT -->
                                    <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:4px;">
                                        <!-- Indicators 4x2 -->
                                        <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:2px;font-size:9px;">
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">RSI</div>
                                                <div style="color:${rsiColor};font-weight:600;">${rsi}</div>
                                            </div>
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">MACD</div>
                                                <div style="color:${macdColor};font-weight:600;font-size:8px;">${macd}</div>
                                            </div>
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">Stoch</div>
                                                <div style="color:var(--text-primary);font-weight:600;">${stoch}</div>
                                            </div>
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">ATR</div>
                                                <div style="color:var(--text-primary);font-weight:600;">${atr}</div>
                                            </div>
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">Vol</div>
                                                <div style="color:${volColor};font-weight:600;">${vol}</div>
                                            </div>
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">BB%</div>
                                                <div style="color:var(--text-primary);font-weight:600;">${bbPos}</div>
                                            </div>
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">F&G</div>
                                                <div style="color:var(--accent-yellow);font-weight:600;">${fg}</div>
                                            </div>
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">24h</div>
                                                <div style="color:${p24hColor};font-weight:600;">${p24h}</div>
                                            </div>
                                        </div>
                                        <!-- Bull/Bear signals RIGHT -->
                                        <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px;font-size:9px;">
                                            <div>
                                                <div style="color:var(--success);font-weight:600;margin-bottom:2px;">↑ BULL (${nBull})</div>
                                                ${makeSigList(bullSigs, 'var(--success)')}
                                            </div>
                                            <div>
                                                <div style="color:var(--danger);font-weight:600;margin-bottom:2px;">↓ BEAR (${nBear})</div>
                                                ${makeSigList(bearSigs, 'var(--danger)')}
                                            </div>
                                        </div>
                                    </div>

                                    <!-- Row 5: Reasoning (compact) -->
                                    <div style="font-size:10px;color:var(--text-secondary);line-height:1.3;border-top:1px solid var(--border-secondary);padding-top:4px;">${sig.reasoning}</div>

                                    <!-- Lesson + footer -->
                                    ${lessonBadge}
                                    <div style="display:flex;justify-content:space-between;margin-top:3px;font-size:9px;color:var(--text-tertiary);">
                                        <span>VWAP ${vwap}</span>
                                        <span>${sig.timestamp && sig.timestamp.includes('T') ? new Date(sig.timestamp).toLocaleTimeString() : (sig.timestamp || '')}</span>
                                    </div>
                                </div>
                            `;
                        }).join('');
                    } else {
                        signalsContainer.innerHTML = '<div style="text-align: center; color: var(--text-secondary); padding: 20px;">AI sinyali bekleniyor...</div>';
                    }

                     // History
                    const histContainer = document.getElementById('history-container');
                     if (data.recent_trades && data.recent_trades.length > 0) {
                        histContainer.innerHTML = data.recent_trades.map(t => {
                            const livePrice = t.current_price ? `$${t.current_price.toLocaleString(undefined, {minimumFractionDigits: t.current_price < 1 ? 4 : 2})}` : '';
                            return `
                            <div class="signal-card ${t.profit_pct >= 0 ? 'buy' : 'sell'}" style="border-left-color: ${t.profit_pct >= 0 ? 'var(--success)' : 'var(--danger)'}">
                                <div class="signal-header">
                                    <div style="font-family: monospace; font-weight: 600;">${t.symbol} <span style="font-size: 10px; color: var(--text-secondary); opacity: 0.8;">${t.leverage || '1'}x</span></div>
                                    <div style="text-align:right;">
                                        <div style="font-size: 11px; font-weight: 600;" class="${getColor(t.profit_pct)}">${fmtPct(t.profit_pct)}</div>
                                        ${livePrice ? `<div style="font-size: 10px; color: var(--text-secondary); margin-top: 2px;">Güncel: ${livePrice}</div>` : ''}
                                    </div>
                                </div>
                                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 4px; font-size: 10px; margin-bottom: 4px; color: var(--text-secondary);">
                                    <div>Giriş: <span style="font-family: monospace; color: var(--text-primary);">$${(t.entry_price || 0).toFixed(t.entry_price < 1 ? 6 : 2)}</span></div>
                                    <div style="text-align: right;">Çıkış: <span style="font-family: monospace; color: var(--text-primary);">$${(t.exit_price || 0).toFixed(t.exit_price < 1 ? 6 : 2)}</span></div>
                                </div>
                                <div style="display: flex; justify-content: space-between; font-size: 11px; padding-top: 4px; border-top: 1px solid var(--border-secondary);">
                                    <span style="color: var(--text-secondary);">Kar/Zarar</span>
                                    <div style="font-family: monospace; font-weight: 600; color: ${t.profit_usd >= 0 ? 'var(--success)' : 'var(--danger)'};">
                                        ${t.profit_usd >= 0 ? '+' : ''}${(t.profit_usd || 0).toFixed(2)}
                                    </div>
                                </div>
                                ${t.loss_analysis ? `<div style="margin-top:6px;padding:8px;background:rgba(255,50,50,0.15);border-radius:6px;font-size:11px;color:var(--danger);font-weight:700;border:1px solid var(--danger);box-shadow: 0 2px 4px rgba(0,0,0,0.2);">
                                    <div style="display:flex;align-items:center;gap:6px;margin-bottom:4px;border-bottom:1px solid rgba(255,50,50,0.3);padding-bottom:4px;">
                                        <span style="font-size:14px;">🛑</span> AI KAYIP ANALİZİ
                                    </div>
                                    <div style="opacity:0.9;font-style:italic;">"${t.loss_analysis}"</div>
                                </div>` : ''}
                            </div>
                        `}).join('');
                     } else {
                          histContainer.innerHTML = '<div style="text-align: center; color: var(--text-secondary); padding: 20px;">Geçmiş işlem yok</div>';
                     }

                    // Watchlist - AI Monitoring
                    const watchlistContainer = document.getElementById('watchlist-ai-container');
                    if (data.monitoring_list && data.monitoring_list.length > 0) {
                        // Güvene göre sırala
                        const sorted = [...data.monitoring_list].sort((a,b) => (b.confidence||0) - (a.confidence||0));
                        watchlistContainer.innerHTML = sorted.map(w => {
                            const timeAgo   = w.timestamp ? Math.floor((new Date() - new Date(w.timestamp)) / 60000) + ' dk önce' : '';
                            const dominant  = w.dominant || 'MIXED';
                            const domColor  = dominant === 'BULL' ? 'var(--accent-green)' : dominant === 'BEAR' ? 'var(--accent-red)' : 'var(--accent-yellow)';
                            const sc        = w.signal_counts || {};
                            const mtf       = w.mtf || {};
                            const conf      = ((w.confidence || 0) * 100).toFixed(0);
                            const isPending = (w.reasoning || '').includes('PENDING CONFIRMATION');
                            const labelText = isPending ? 'ONAY BEKLİYOR' : 'WATCH';
                            const labelColor= isPending ? 'var(--accent-yellow)' : 'var(--accent-blue)';
                            const labelBg   = isPending ? 'rgba(255,179,0,0.12)' : 'rgba(41,98,255,0.1)';
                            const priceStr  = w.current_price && w.current_price > 0
                                ? `$${Number(w.current_price).toLocaleString(undefined, {minimumFractionDigits: w.current_price < 1 ? 4 : 2})}`
                                : '';
                            return `
                                <div class="signal-card" style="border-left: 3px solid ${domColor};">
                                    <div class="signal-header">
                                        <div>
                                            <div style="font-family:monospace; font-weight:600; font-size:13px;">${w.symbol}</div>
                                            <div style="font-size:10px; color:${domColor}; font-weight:600; margin-top:2px;">
                                                ${dominant} | ${sc.bull||0}↑ ${sc.bear||0}↓
                                            </div>
                                        </div>
                                        <div style="text-align:right;">
                                            <div style="font-size:10px; font-weight:600; color:${labelColor}; background:${labelBg}; padding:2px 6px; border-radius:3px;">${labelText}</div>
                                            ${priceStr ? `<div style="font-size:11px; font-family:monospace; margin-top:3px;">${priceStr}</div>` : ''}
                                        </div>
                                    </div>
                                    <div style="display:flex; gap:12px; margin:5px 0; font-size:10px; color:var(--text-secondary);">
                                        <span>Güven: <b style="color:var(--accent-blue)">${conf}%</b></span>
                                        ${mtf['4h'] ? '<span>4h:<b style="color:' + (mtf['4h']==='BULL'?'var(--accent-green)':mtf['4h']==='BEAR'?'var(--accent-red)':'var(--text-secondary)') + '">' + mtf['4h'] + '</b></span>' : ''}
                                        ${mtf['1h'] ? `<span>1h:<b>${mtf['1h']}</b></span>` : ''}
                                        ${mtf['15m'] ? `<span>15m:<b>${mtf['15m']}</b></span>` : ''}
                                    </div>
                                    <div class="signal-reason" style="color:var(--text-primary); opacity:0.85; font-size:10px;">${(w.reasoning||'').substring(0,120)}</div>
                                    <div style="text-align:right; font-size:9px; color:var(--text-secondary); margin-top:4px;">${timeAgo}</div>
                                </div>
                            `;
                        }).join('');
                    } else {
                        watchlistContainer.innerHTML = `
                            <div style="text-align:center; color:var(--text-secondary); padding:30px 20px;">
                                <div style="font-size:28px; margin-bottom:8px;">👀</div>
                                <div style="font-weight:600; margin-bottom:4px;">Gözlem listesi boş</div>
                                <div style="font-size:11px; opacity:0.7;">Bot tarama yaparken yakın sinyalli<br>coinler buraya eklenir</div>
                            </div>`;
                    }

                });
        }

        // 2. Market Overview & Watchlist
        function updateTop100() {
            fetch('/api/top100')
                .then(r => r.json())
                .then(data => {
                    const coins = data.coins || [];
                    const watchlist = document.getElementById('watchlist-container');
                    
                    if (coins.length === 0) {
                        watchlist.innerHTML = '<div style="padding:10px;text-align:center;color:var(--text-secondary);">Veri yükleniyor veya bulunamadı...</div>';
                        return;
                    }

                    // Separate Active vs Market
                    const activeCoins = coins.filter(c => c.is_open);
                    const marketCoins = coins.filter(c => !c.is_open);

                    const renderCoin = (c, isActive) => {
                        // Safe Data Access
                        const symbol = (c.symbol || '???').replace('/USDT', '').replace('/', '').toUpperCase();
                        const rawSymbol = c.symbol ? c.symbol.replace('/USDT', '').replace('/', '').toLowerCase() : 'generic';
                        const price = parseFloat(c.price || 0);
                        const change = parseFloat(c.change_24h || 0);
                        const volume = parseFloat(c.volume_24h || 0);
                        
                        // Icon
                        const iconUrl = `https://raw.githubusercontent.com/spothq/cryptocurrency-icons/master/128/color/${rawSymbol}.png`;
                        
                        // Active Style (Removed individual row style, moved to container)
                        const rowStyle = isActive ? 'padding: 8px 4px;' : '';
                        
                        return `
                            <div class="watchlist-row" onclick="showChart('${symbol}')" style="align-items: center; gap: 10px; ${rowStyle}">
                                <img src="${iconUrl}" onerror="this.src='https://raw.githubusercontent.com/spothq/cryptocurrency-icons/master/128/color/generic.png';this.onerror=null;" style="width: 24px; height: 24px; flex-shrink: 0; border-radius: 50%;">
                                <div style="flex: 1; overflow: hidden;">
                                    <div class="watchlist-symbol" style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${symbol}</div>
                                    <div style="font-size: 10px; color: var(--text-secondary);">Hacim ${(volume/1000000).toFixed(1)}M</div>
                                </div>
                                <div style="text-align: right; white-space: nowrap;">
                                    <div class="watchlist-price">$${price.toLocaleString(undefined, {minimumFractionDigits: price < 1 ? 4 : 2, maximumFractionDigits: price < 1 ? 6 : 2})}</div>
                                    <div style="font-size: 11px; font-weight: 500;" class="${getColor(change)}">${fmtPct(change)}</div>
                                </div>
                            </div>
                        `;
                    };
                    
                    let html = '';
                    
                    if (activeCoins.length > 0) {
                        html += `
                            <div style="border: 1px solid var(--danger); background: rgba(246,70,93,0.05); border-radius: 6px; padding: 6px; margin: 8px 4px 12px 0;">
                                <div style="font-size:10px; font-weight:700; color:var(--danger); margin-bottom:6px; letter-spacing:0.5px; display:flex; align-items:center; gap:4px;">
                                    <span style="width:6px; height:6px; background:var(--danger); border-radius:50%; display:inline-block;"></span>
                                    AÇIK İŞLEMLER
                                </div>
                                ${activeCoins.map(c => renderCoin(c, true)).join('')}
                            </div>
                        `;
                    }
                    
                    html += `<div style="font-size:10px; font-weight:700; color:var(--text-secondary); margin:4px 0 4px 8px; letter-spacing:0.5px;">PİYASA (TOP 100)</div>`;
                    html += marketCoins.map(c => renderCoin(c, false)).join('');

                    watchlist.innerHTML = html;
                })
                .catch(e => {
                    console.error("Top 100 Error:", e);
                });
        }

        // 3. Fear & Greed & BTC Dominance
        function updateSentiment() {
            fetch('/api/market_sentiment')
                .then(r => r.json())
                .then(data => {
                    if(data.fear_greed) {
                        const fg = data.fear_greed;
                        safeSetText('fear-value', fg.value);
                        safeSetText('fear-status', t(fg.value_classification));
                        const fearStatusEl = document.getElementById('fear-status');
                        if (fearStatusEl) {
                             fearStatusEl.style.color = fg.value < 25 ? 'var(--danger)' : (fg.value > 75 ? 'var(--success)' : 'var(--accent-yellow)');
                        }
                        
                        // Circle Color
                        const color = fg.value < 25 ? 'var(--danger)' : (fg.value > 75 ? 'var(--success)' : 'var(--accent-yellow)');
                        const fearCircleEl = document.getElementById('fear-circle');
                        if (fearCircleEl) {
                            fearCircleEl.style.borderColor = color;
                        }
                    }
                    if(data.btc_dominance) {
                         const domVal = typeof data.btc_dominance === 'object' ? data.btc_dominance.btc : data.btc_dominance;
                         safeSetText('btc-dominance', domVal.toFixed(1) + '%');
                    }
                });
        }

        // Tabs
        function showTab(tabName) {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            event.target.classList.add('active');
            
            const containers = ['signals-container','positions-container','history-container','watchlist-ai-container','report-container','macro-container'];
            containers.forEach(c => { const el = document.getElementById(c); if(el) el.style.display = 'none'; });
            
            if(tabName === 'signals') document.getElementById('signals-container').style.display = 'block';
            else if(tabName === 'positions') document.getElementById('positions-container').style.display = 'block';
            else if(tabName === 'watchlist') document.getElementById('watchlist-ai-container').style.display = 'block';
            else if(tabName === 'macro') document.getElementById('macro-container').style.display = 'block';
            else if(tabName === 'report') { document.getElementById('report-container').style.display = 'block'; loadDailyReport(); }
            else document.getElementById('history-container').style.display = 'block';
        }

        // Daily PnL Report
        function loadDailyReport() {
            fetch('/api/daily-report')
                .then(r => r.json())
                .then(data => {
                    const container = document.getElementById('report-container');
                    if (!data.days || data.days.length === 0) {
                        container.innerHTML = '<div style="text-align:center;color:var(--text-secondary);padding:20px;">Henüz işlem geçmişi yok</div>';
                        return;
                    }
                    
                    // Portfolio Summary (New!)
                    let html = '';
                    if (data.portfolio) {
                        const pf = data.portfolio;
                        const pfColor = pf.total_pnl >= 0 ? 'var(--success)' : 'var(--danger)';
                        html += `
                        <div style="display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:8px;margin-bottom:8px;">
                            <div style="background:var(--bg-secondary);padding:10px;border-radius:6px;border:1px solid var(--border-primary);">
                                <div style="font-size:10px;color:var(--text-secondary);">BAŞLANGIÇ BAKİYESİ</div>
                                <div style="font-family:monospace;font-weight:700;font-size:13px;color:var(--text-primary);">$${pf.initial_balance.toFixed(2)}</div>
                            </div>
                            <div style="background:var(--bg-secondary);padding:10px;border-radius:6px;border:1px solid var(--border-primary);">
                                <div style="font-size:10px;color:var(--text-secondary);">GÜNCEL BAKİYE</div>
                                <div style="font-family:monospace;font-weight:700;font-size:13px;color:var(--accent-primary);">$${pf.current_balance.toFixed(2)}</div>
                            </div>
                            <div style="background:var(--bg-secondary);padding:10px;border-radius:6px;border:1px solid ${pfColor};">
                                <div style="font-size:10px;color:var(--text-secondary);">NET KAR/ZARAR</div>
                                <div style="font-family:monospace;font-weight:700;font-size:13px;color:${pfColor};">${pf.total_pnl >= 0 ? '+' : ''}$${pf.total_pnl.toFixed(2)} (${pf.total_pnl_pct >= 0 ? '+' : ''}${pf.total_pnl_pct.toFixed(1)}%)</div>
                            </div>
                            <div style="background:var(--bg-secondary);padding:10px;border-radius:6px;border:1px solid var(--border-primary);">
                                <div style="font-size:10px;color:var(--text-secondary);">AYLIK HACİM</div>
                                <div style="font-family:monospace;font-weight:700;font-size:13px;color:var(--text-primary);">$${(data.month_volume || 0).toLocaleString()}</div>
                            </div>
                        </div>`;
                    }

                    // Monthly Summaries Row (Existing)
                    const wrColor = data.month_win_rate >= 50 ? 'var(--success)' : 'var(--danger)';
                    html += `
                    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;margin-bottom:12px;">
                        <div style="background:var(--bg-tertiary);padding:8px;border-radius:6px;text-align:center;">
                            <div style="font-size:10px;color:var(--text-secondary);">AYLIK PNL</div>
                            <div style="font-family:monospace;font-weight:700;font-size:14px;color:${data.month_pnl >= 0 ? 'var(--success)' : 'var(--danger)'};">
                                ${data.month_pnl >= 0 ? '+' : ''}$${data.month_pnl.toFixed(2)}
                            </div>
                        </div>
                        <div style="background:var(--bg-tertiary);padding:8px;border-radius:6px;text-align:center;">
                            <div style="font-size:10px;color:var(--text-secondary);">WIN RATE</div>
                            <div style="font-weight:700;font-size:14px;color:${wrColor};">
                                ${data.month_win_rate.toFixed(1)}%
                            </div>
                        </div>
                        <div style="background:var(--bg-tertiary);padding:8px;border-radius:6px;text-align:center;">
                            <div style="font-size:10px;color:var(--text-secondary);">TOPLAM İŞLEM</div>
                            <div style="font-weight:700;font-size:14px;">${data.month_trades}</div>
                            <div style="font-size:9px;color:var(--text-secondary);">${data.month_wins}W / ${data.month_losses}L</div>
                        </div>
                    </div>
                    
                    <div style="font-size:11px;color:var(--text-secondary);margin-bottom:8px;padding-left:4px;">${data.month_label} Detayları</div>`;
                    
                    // Daily rows
                    data.days.forEach((day, idx) => {
                        const isProfit = day.total_pnl >= 0;
                        const pnlColor = isProfit ? 'var(--success)' : 'var(--danger)';
                        const dayId = 'day-detail-' + idx;
                        const winRateColor = day.win_rate >= 50 ? 'var(--success)' : 'var(--danger)';
                        
                        html += `<div style="margin-bottom:6px;">
                            <div onclick="document.getElementById('${dayId}').style.display = document.getElementById('${dayId}').style.display === 'none' ? 'block' : 'none'" 
                                 style="cursor:pointer;padding:10px 12px;background:var(--bg-secondary);border-radius:6px;display:flex;justify-content:space-between;align-items:center;border-left:3px solid ${pnlColor};transition:all 0.2s;" 
                                 onmouseover="this.style.background='var(--bg-tertiary)'" onmouseout="this.style.background='var(--bg-secondary)'">
                                <div style="display:flex;align-items:center;gap:12px;">
                                    <span style="font-weight:600;font-size:13px;">${day.date_label}</span>
                                    <span style="font-size:10px;background:rgba(255,255,255,0.05);padding:2px 6px;border-radius:4px;">${day.trade_count} işlem</span>
                                    <span style="font-size:10px;color:${winRateColor};font-weight:600;">WR: ${day.win_rate.toFixed(0)}%</span>
                                </div>
                                <div style="font-family:monospace;font-weight:700;font-size:14px;color:${pnlColor};">
                                    ${isProfit ? '+' : ''}$${day.total_pnl.toFixed(2)}
                                </div>
                            </div>
                            <div id="${dayId}" style="display:none;padding:8px;background:rgba(0,0,0,0.2);margin-top:2px;border-radius:0 0 6px 6px;">
                                <!-- Day Stats -->
                                <div style="display:flex;gap:15px;margin-bottom:8px;padding-bottom:8px;border-bottom:1px solid var(--border-secondary);font-size:10px;">
                                    <div style="flex:1;">
                                        <div style="color:var(--text-secondary);">Long Başarısı</div>
                                        <div><b style="color:${day.long_stats.pnl >= 0 ? 'var(--success)' : 'var(--danger)'};">${day.long_stats.pnl >= 0 ? '+' : ''}$${day.long_stats.pnl.toFixed(2)}</b> <span style="opacity:0.7;">(${day.long_stats.count} işlem)</span></div>
                                    </div>
                                    <div style="flex:1;">
                                        <div style="color:var(--text-secondary);">Short Başarısı</div>
                                        <div><b style="color:${day.short_stats.pnl >= 0 ? 'var(--success)' : 'var(--danger)'};">${day.short_stats.pnl >= 0 ? '+' : ''}$${day.short_stats.pnl.toFixed(2)}</b> <span style="opacity:0.7;">(${day.short_stats.count} işlem)</span></div>
                                    </div>
                                    <div style="flex:1;">
                                        <div style="color:var(--text-secondary);">Hacim</div>
                                        <div style="font-family:monospace;">$${(day.total_volume || 0).toLocaleString()}</div>
                                    </div>
                                </div>
                                
                                <!-- Best/Worst Highlight -->
                                ${day.best_trade ? `
                                <div style="font-size:10px;margin-bottom:8px;display:flex;gap:10px;">
                                    <span style="color:var(--success);">🏆 En İyi: <b>${day.best_trade.symbol}</b> (+$${day.best_trade.profit_usd.toFixed(2)})</span>
                                    ${day.worst_trade && day.worst_trade.profit_usd < 0 ? `<span style="color:var(--danger);">💀 En Kötü: <b>${day.worst_trade.symbol}</b> ($${day.worst_trade.profit_usd.toFixed(2)})</span>` : ''}
                                </div>` : ''}

                                <!-- Trades List -->
                                ${day.trades.map(t => {
                                    const tProfit = t.profit_usd >= 0;
                                    const tColor = tProfit ? 'var(--success)' : 'var(--danger)';
                                    const side = t.action === 'BUY' ? '🟢 LONG' : '🔴 SHORT';
                                    return `<div style="padding:8px 10px;margin:4px 0;background:var(--bg-primary);border-radius:4px;border-left:2px solid ${tColor};font-size:11px;">
                                        <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
                                            <div><b>${t.symbol}</b> <span style="color:var(--text-secondary);">${side} ${t.leverage || 1}x</span></div>
                                            <div style="font-family:monospace;font-weight:700;color:${tColor};">${tProfit ? '+' : ''}$${t.profit_usd.toFixed(2)} (${tProfit ? '+' : ''}${t.profit_pct.toFixed(1)}%)</div>
                                        </div>
                                        <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:4px;color:var(--text-secondary);font-size:10px;">
                                            <div>Giriş: <span style="color:var(--text-primary);font-family:monospace;">$${t.entry_price}</span></div>
                                            <div>Çıkış: <span style="color:var(--text-primary);font-family:monospace;">$${t.exit_price}</span></div>
                                            <div>Süre: <span style="color:var(--text-primary);">${t.hold_hours ? t.hold_hours.toFixed(1) + 'h' : 'N/A'}</span></div>
                                        </div>
                                        <div style="margin-top:4px;font-size:10px;color:var(--text-secondary);">
                                            <span style="opacity:0.7;">Çıkış Nedeni:</span> ${t.exit_reason || 'N/A'}
                                            ${t.confidence ? `• Güven: <span style="color:#f0b90b;">%${(t.confidence * 100).toFixed(0)}</span>` : ''}
                                        </div>
                                        ${t.reasoning ? `<div style="margin-top:4px;padding-top:4px;border-top:1px dashed var(--border-secondary);font-size:10px;color:var(--accent-blue);opacity:0.9;font-style:italic;">💡 AI: "${t.reasoning.substring(0,120)}..."</div>` : ''}
                                        ${t.loss_analysis ? `<div style="margin-top:6px;padding:8px;background:rgba(255,50,50,0.15);border-radius:6px;font-size:11px;color:var(--danger);font-weight:700;border:1px solid var(--danger);box-shadow: 0 2px 4px rgba(0,0,0,0.2);">
                                            <div style="display:flex;align-items:center;gap:6px;margin-bottom:4px;border-bottom:1px solid rgba(255,50,50,0.3);padding-bottom:4px;">
                                                <span style="font-size:14px;">🛑</span> AI KAYIP ANALİZİ
                                            </div>
                                            <div style="opacity:0.9;font-style:italic;">"${t.loss_analysis}"</div>
                                        </div>` : ''}
                                    </div>`;
                                }).join('')}
                            </div>
                        </div>`;
                    });
                    
                    container.innerHTML = html;
                });
        }

        // Charts - TradingView Widget
        let currentChartSymbol = 'BTCUSDT';
        let currentTimeframe = '60';
        
        function showChart(symbol) {
            const modal = document.getElementById('chart-modal');
            modal.style.display = 'flex';
            
            // Normalize symbol for TradingView
            const cleanSymbol = symbol.replace('/', '').replace('_', '').toUpperCase();
            currentChartSymbol = cleanSymbol.endsWith('USDT') ? cleanSymbol : cleanSymbol + 'USDT';
            
            document.getElementById('chart-symbol-title').textContent = currentChartSymbol.replace('USDT', '/USDT');
            loadTradingViewChart(currentChartSymbol, currentTimeframe);
        }
        
        function changeTimeframe(tf) {
            currentTimeframe = tf;
            // Update active button
            document.querySelectorAll('.tf-btn').forEach(btn => {
                btn.style.background = 'rgba(255,255,255,0.06)';
                btn.style.color = '#787b86';
            });
            event.target.style.background = 'rgba(41,98,255,0.3)';
            event.target.style.color = '#2962ff';
            loadTradingViewChart(currentChartSymbol, tf);
        }
        
        function loadTradingViewChart(symbol, interval) {
            const content = document.getElementById('chart-content');
            const tvSymbol = 'BINANCE:' + symbol;
            content.innerHTML = '';
            
            // Create TradingView Advanced Chart widget
            const script = document.createElement('script');
            script.src = 'https://s3.tradingview.com/tv.js';
            script.onload = function() {
                new TradingView.widget({
                    "autosize": true,
                    "symbol": tvSymbol,
                    "interval": interval,
                    "timezone": "Europe/Istanbul",
                    "theme": "dark",
                    "style": "1",
                    "locale": "tr",
                    "toolbar_bg": "#131722",
                    "enable_publishing": false,
                    "hide_top_toolbar": true,
                    "hide_legend": false,
                    "save_image": false,
                    "container_id": "chart-content",
                    "hide_volume": false,
                    "studies": ["RSI@tv-basicstudies", "MASimple@tv-basicstudies"],
                    "show_popup_button": false,
                    "popup_width": "1000",
                    "popup_height": "650",
                    "allow_symbol_change": true,
                    "withdateranges": true
                });
            };
            
            // Check if script already loaded
            if (window.TradingView) {
                new TradingView.widget({
                    "autosize": true,
                    "symbol": tvSymbol,
                    "interval": interval,
                    "timezone": "Europe/Istanbul",
                    "theme": "dark",
                    "style": "1",
                    "locale": "tr",
                    "toolbar_bg": "#131722",
                    "enable_publishing": false,
                    "hide_top_toolbar": true,
                    "hide_legend": false,
                    "save_image": false,
                    "container_id": "chart-content",
                    "hide_volume": false,
                    "studies": ["RSI@tv-basicstudies", "MASimple@tv-basicstudies"],
                    "show_popup_button": false,
                    "allow_symbol_change": true,
                    "withdateranges": true
                });
            } else {
                content.appendChild(script);
            }
        }

        // Init
        updateDashboard();
        updateTop100();
        updateSentiment();

        // Optimized update intervals for better performance
        setInterval(updateDashboard, 3000);  // 3 seconds (reduced load)
        setInterval(updateTop100, 8000);  // 8 seconds (less aggressive)
        setInterval(updateSentiment, 30000);  // 30 seconds (unchanged)

        // Dedicated news refresh every 3 minutes
        function updateNewsSection() {
            fetch('/api/news')
                .then(r => r.json())
                .then(data => {
                    const newsContainer = document.getElementById('news-grid-container');
                    if (!newsContainer) return;
                    const newsList = data.news || [];
                    if (newsList.length === 0) return;
                    let html = '';
                    newsList.forEach(function(n) {
                        let timeStr = '';
                        try {
                            const pubDate = n.published_at || n.published || '';
                            if (pubDate) {
                                const d = new Date(pubDate);
                                if (!isNaN(d.getTime())) {
                                    timeStr = d.toLocaleString('tr-TR', {month:'2-digit', day:'2-digit', hour:'2-digit', minute:'2-digit'});
                                }
                            }
                        } catch(e2) {}
                        const catColor = (n.category === 'CRYPTO') ? 'var(--accent-yellow)' : (n.category === 'ECONOMY') ? 'var(--accent-blue)' : 'var(--text-secondary)';
                        const titleHtml = n.url ? '<a href="' + n.url + '" target="_blank" style="color:var(--text-primary);text-decoration:none;">' + (n.title || '') + '</a>' : (n.title || '');
                        html += '<div style="background:rgba(255,255,255,0.03);border-radius:6px;padding:10px;border:1px solid var(--border-primary);">'
                             + '<div style="font-size:12px;font-weight:500;line-height:1.4;margin-bottom:6px;">' + titleHtml + '</div>'
                             + '<div style="display:flex;justify-content:space-between;font-size:10px;color:var(--text-secondary);align-items:center;">'
                             + '<span style="background:var(--bg-hover);padding:2px 6px;border-radius:4px;font-weight:600;color:' + catColor + ';">' + (n.source || n.category || 'HABER') + '</span>'
                             + '<span>' + timeStr + '</span></div></div>';
                    });
                    newsContainer.innerHTML = html;
                })
                .catch(function() {});
        }
        updateNewsSection();
        setInterval(updateNewsSection, 180000);  // Every 3 minutes

    