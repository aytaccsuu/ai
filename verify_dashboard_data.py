import json
import os
import sys
from datetime import datetime

# Mimic Dashboard Logic
system_state = {
    'open_positions': [],
    'ai_decisions': [],
    'recent_trades': [],
    'initial_capital': 500.0,
    'portfolio_value': 500.0,
    'balance_usd': 500.0
}

latest_prices = {}

def sync_from_json():
    print(f"\n--- Syncing Data from JSON ---")
    
    # EXACT LOGIC from updated professional_dashboard_v2.py
    json_path = 'trading_system/logs/autonomous_stats.json'
    # Fallback for local development or different CWD
    if not os.path.exists(json_path):
         json_path = 'logs/autonomous_stats.json'

    print(f"Checking path: {json_path}")
    if os.path.exists(json_path):
        print("✅ File Found!")
        try:
            with open(json_path, 'r') as f:
                bot_state = json.load(f)
            
            # Key checks
            if 'ai_decisions' in bot_state:
                decisions = bot_state['ai_decisions']
                print(f"AI Decisions in JSON: {len(decisions)}")
                if decisions:
                    d = decisions[0]
                    print(f"Sample Decision Confidence: {d.get('confidence')} (Expected ~0.5)")
                    
            if 'open_positions' in bot_state:
                pos = bot_state['open_positions']
                print(f"Open Positions in JSON: {len(pos)}")
            
            # Simulate Dashboard Position Enrichment Logic
            enriched_positions = []
            for p in pos:
                # Basic enrichment logic
                entry = p.get('entry_price', 0)
                current = latest_prices.get(p['symbol'], entry)
                pnl = (current - entry) * p['quantity']
                enriched_positions.append({
                    'symbol': p['symbol'], 
                    'pnl_usd': pnl,
                    'pnl_pct': (pnl / (p['quantity']*entry))*100 if entry else 0
                })
            
            print(f"Enriched Positions: {len(enriched_positions)}")
            if enriched_positions:
                print(f"Sample Enriched Pos: {enriched_positions[0]}")

        except Exception as e:
            print(f"❌ Error reading JSON: {e}")
    else:
        print("❌ File NOT Found!")

if __name__ == "__main__":
    # Check CWD
    print(f"CWD: {os.getcwd()}")
    sync_from_json()
