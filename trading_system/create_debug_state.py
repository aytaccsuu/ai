"""Quick fix for dashboard - force AI status"""
import json

# Read current state
try:
    with open('dashboard_state_debug.json', 'w') as f:
        state = {
            'ai_available': True,
            'ai_model': 'Llama 3.2 (3B)',
            'active_ai_engine': 'local',
            'runtime_seconds': 0,
            'status': 'running'
        }
        json.dump(state, f, indent=2)
        print("Debug state created!")
        print(json.dumps(state, indent=2))
except Exception as e:
    print(f"Error: {e}")
