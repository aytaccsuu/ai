import json
import requests
import sys
import os

def fetch_price(symbol):
    try:
        url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol.replace('USDT', '')}USDT"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            return float(resp.json()['price'])
    except Exception as e:
        print(f"Error fetching {symbol}: {e}")
    return 0.0

def main():
    json_path = 'logs/autonomous_stats.json'
    if not os.path.exists(json_path):
        print(f"File not found: {json_path}")
        return

    with open(json_path, 'r') as f:
        data = json.load(f)

    print(f"DEBUG PnL CALCULATION")
    print(f"Timestamp: {data.get('timestamp')}")
    print(f"Balance USD (Cash): {data.get('balance_usd')}")
    
    positions = data.get('open_positions', [])
    print(f"Open Positions: {len(positions)}")
    
    total_margin = 0.0
    total_pnl = 0.0
    
    for pos in positions:
        symbol = pos['symbol']
        entry = pos['entry_price']
        size_usd = pos.get('size_usd', 0)
        leverage = pos.get('leverage', 1)
        side = pos.get('side', 'BUY')
        
        current_price = fetch_price(symbol)
        
        if current_price == 0:
            print(f"Failed to fetch price for {symbol}, using entry")
            current_price = entry
            
        # PnL Calc
        raw_pnl = 0
        pnl_usd = 0
        if current_price > 0 and entry > 0:
            pct_change = ((current_price - entry) / entry) * 100
            if side == 'SELL':
                pct_change = -pct_change
            
            pnl_pct = pct_change * leverage
            pnl_usd = size_usd * (pnl_pct / 100)
            
        total_margin += size_usd
        total_pnl += pnl_usd
        
        print(f"  {symbol:<12} | Side: {side:<4} | Size: ${size_usd:<6.2f} | Entry: {entry:<8.5f} | Curr: {current_price:<8.5f} | PnL: ${pnl_usd:.2f}")

    print("-" * 50)
    print(f"Total Margin: ${total_margin:.2f}")
    print(f"Total Live PnL: ${total_pnl:.2f}")
    print(f"Balance (Cash): ${data.get('balance_usd'):.2f}")
    
    calc_portfolio = data.get('balance_usd') + total_margin + total_pnl
    print(f"Calculated Portfolio Value: ${calc_portfolio:.2f}")
    
    print(f"JSON Portfolio Value: {data.get('portfolio_value')}")

if __name__ == "__main__":
    main()
