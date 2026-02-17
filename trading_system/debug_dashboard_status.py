import sys
import os
import json
import logging

# Setup mocking for Flask
from flask import Flask
app = Flask(__name__)

# Add current dir to path
sys.path.append(os.getcwd())

from professional_dashboard_v2 import get_status, system_state

# Setup logger to see errors
logging.basicConfig(level=logging.INFO)

print("Testing get_status() logic...")
try:
    with app.app_context():
        # Call the function
        response = get_status()
        
        # Parse response (it returns a Response object wrapping JSON)
        if hasattr(response, 'get_json'):
             data = response.get_json()
        elif hasattr(response, 'json'): # property in some flask versions/wrappers
             data = response.json
        else:
             # direct data access if it returned dict (it shouldn't, it returns jsonify)
             data = json.loads(response.data)
             
        print("\n--- STATUS DATA ---")
        keys = list(data.keys())
        print(f"Keys: {keys}")
        
        print(f"Portfolio Value: {data.get('portfolio_value')}")
        print(f"Balance: {data.get('balance_usd')}")
        print(f"Open Positions: {len(data.get('open_positions', []))}")
        print(f"Recent Trades: {len(data.get('recent_trades', []))}")
        
        if 'open_positions' in data and len(data['open_positions']) > 0:
            print("First Position Sample:", data['open_positions'][0])

except Exception as e:
    print(f"\nCRITICAL ERROR in get_status: {e}")
    import traceback
    traceback.print_exc()
