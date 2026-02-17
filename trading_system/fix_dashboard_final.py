import os

file_path = r'c:\Users\HP\Desktop\ai\trading_system\professional_dashboard_v2.py'

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Completely replace the get_whale_activity function
old_function_start = "@app.route('/api/whale_activity')"
# We search for the start of the next route or end of file
next_route_start = "@app.route('/api/market_sentiment')"

start_index = content.find(old_function_start)
end_index = content.find(next_route_start, start_index)

if start_index != -1 and end_index != -1:
    new_function = """@app.route('/api/whale_activity')
def get_whale_activity():
    \"\"\"Get whale activity data\"\"\"
    start_time_ms = time.time() * 1000
    try:
        if not whale_tracker_instance:
            response_time_ms = int((time.time() * 1000) - start_time_ms)
            if DB_LOGGER_ENABLED and db_logger:
                db_logger.log_api_call('/api/whale_activity', 'GET', response_time_ms, 200)
            return jsonify({
                'success': False,
                'error': 'Whale Tracker not initialized',
                'whale_data': None
            })

        whale_data = whale_tracker_instance.analyze_whale_activity()
        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call('/api/whale_activity', 'GET', response_time_ms, 200)

        return jsonify({
            'success': True,
            'whale_data': whale_data
        })
    except Exception as e:
        error_trace = traceback.format_exc()
        logger.error(f"Error in get_whale_activity: {e}\\n{error_trace}")
        return jsonify({'success': False, 'error': str(e)}), 500

"""
    new_content = content[:start_index] + new_function + content[end_index:]
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("Function get_whale_activity replaced successfully.")
else:
    print(f"Could not find markers: {start_index}, {end_index}")
