import os
os.chdir('c:/Users/HP/Desktop/ai/trading_system')

with open('main_full_autonomous.py', 'r', encoding='utf-8-sig') as f:
    content = f.read()

STARTUP_VALIDATION = '''
            # ── STARTUP VALIDATION: Check live prices for resumed positions ──────
            # If a position hit stop/TP while bot was offline, close it now
            positions_to_close = []
            for sym, pos in list(self.positions.items()):
                try:
                    ticker = self.exchange.fetch_ticker(sym)
                    live_price = ticker['last']
                    entry = pos['entry_price']
                    side = pos.get('side', 'BUY')
                    sl = pos.get('stop_loss')
                    tp = pos.get('take_profit')
                    lev = pos.get('leverage', 1)
                    size_usd = pos.get('size_usd', 0)

                    price_chg = ((live_price - entry) / entry) * 100
                    if side == 'SELL':
                        price_chg = -price_chg
                    pnl_pct = price_chg * lev
                    pnl_usd = size_usd * (pnl_pct / 100)

                    # Check stop loss / take profit
                    hit_reason = None
                    if sl and side == 'BUY' and live_price <= sl:
                        hit_reason = f'STOP LOSS @ {sl:.4f}'
                    elif sl and side == 'SELL' and live_price >= sl:
                        hit_reason = f'STOP LOSS @ {sl:.4f}'
                    elif tp and side == 'BUY' and live_price >= tp:
                        hit_reason = f'TAKE PROFIT @ {tp:.4f}'
                    elif tp and side == 'SELL' and live_price <= tp:
                        hit_reason = f'TAKE PROFIT @ {tp:.4f}'

                    # Update live PnL on the position
                    pos['current_price'] = live_price
                    pos['pnl_pct'] = pnl_pct
                    pos['pnl_usd'] = pnl_usd

                    if hit_reason:
                        logger.warning(f'[STARTUP] {sym}: Hit {hit_reason} while offline (entry={entry} live={live_price:.4f} pnl={pnl_pct:+.1f}%)')
                        positions_to_close.append((sym, live_price, pnl_pct, pnl_usd, hit_reason))
                    else:
                        logger.info(f'[STARTUP] {sym}: Position OK (entry={entry} live={live_price:.4f} pnl={pnl_pct:+.1f}%)')
                except Exception as val_e:
                    logger.warning(f'[STARTUP] Could not validate {sym}: {val_e}')

            # Close positions that hit stop/TP while offline
            for sym, live_price, pnl_pct, pnl_usd, reason in positions_to_close:
                try:
                    pos = self.positions[sym]
                    size_usd = pos.get('size_usd', 0)
                    new_balance = self.balance_usd + size_usd + pnl_usd
                    logger.warning(f'[STARTUP CLOSE] {sym}: {reason} | PnL: ${pnl_usd:+.2f} ({pnl_pct:+.1f}%) | Balance: ${self.balance_usd:.2f} -> ${new_balance:.2f}')
                    self.balance_usd = new_balance
                    # Normalize symbol for DB update (handle both PAXG/USDT and PAXGUSDT formats)
                    sym_db = sym.replace('/', '')  # PAXG/USDT -> PAXGUSDT
                    sym_slash = sym if '/' in sym else sym.replace('USDT', '/USDT')  # PAXGUSDT -> PAXG/USDT
                    cursor.execute("""
                        UPDATE trades SET status='closed', exit_price=?, pnl=?, pnl_percent=?,
                        exit_reason=?, closed_at=CURRENT_TIMESTAMP
                        WHERE symbol IN (?, ?) AND LOWER(status)='open'
                    """, (live_price, pnl_usd, pnl_pct, reason, sym_db, sym_slash))
                    # Record in completed trades
                    entry_time = pos.get('entry_time')
                    hold_h = 0
                    if isinstance(entry_time, datetime):
                        hold_h = (datetime.now() - entry_time).total_seconds() / 3600
                    self.completed_trades.append({
                        'symbol': sym, 'side': pos['side'],
                        'entry_price': pos['entry_price'], 'exit_price': live_price,
                        'pnl_usd': pnl_usd, 'pnl_pct': pnl_pct,
                        'hold_hours': hold_h, 'reason': reason,
                        'timestamp': datetime.now().isoformat()
                    })
                    del self.positions[sym]
                except Exception as close_e:
                    logger.error(f'Error closing startup position {sym}: {close_e}')
            if positions_to_close:
                conn.commit()
                logger.info(f'[STARTUP] Closed {len(positions_to_close)} positions that hit stop/TP while offline')
'''

# Insert after "Resumed X active positions" line
MARKER = '            logger.info(f"\u2705 Resumed {len(self.positions)} active positions from database.")'
NEXT_SECTION = '\n            \n            # Load Performance Stats'

if MARKER in content:
    content = content.replace(
        MARKER + NEXT_SECTION,
        MARKER + '\n' + STARTUP_VALIDATION + '\n            # Load Performance Stats'
    )
    with open('main_full_autonomous.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('OK: Startup validation patch applied')
else:
    # Try alternative
    idx = content.find('active positions from database.')
    if idx > 0:
        print(f'Found at {idx}:')
        print(repr(content[idx-100:idx+200]))
    else:
        print('MARKER NOT FOUND')
