import os
import re

file_path = r'c:\Users\HP\Desktop\ai\trading_system\professional_dashboard_v2.py'

with open(file_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Fix Indentation in get_whale_activity (around line 2490)
# We know line 2491 starts with '        if not whale_tracker_instance:' (8 spaces)
for i in range(len(lines)):
    if 'if not whale_tracker_instance:' in lines[i]:
        # The lines below it should be indented. 
        # But we saw they were messed up.
        # Let's rebuild the block.
        
        # Check if lines[i+1] is empty or has fewer spaces than intended
        if i + 4 < len(lines):
            # Repairing the block
            lines[i+1] = "            response_time_ms = int((time.time() * 1000) - start_time_ms)\n"
            lines[i+2] = "            if DB_LOGGER_ENABLED and db_logger:\n"
            lines[i+3] = "                db_logger.log_api_call('/api/whale_activity', 'GET', response_time_ms, 200)\n"
            lines[i+4] = "            return jsonify({'success': False, 'error': 'Whale Tracker not initialized', 'whale_data': None})\n"

with open(file_path, 'w', encoding='utf-8') as f:
    f.writelines(lines)

print("Indentation fixed.")
