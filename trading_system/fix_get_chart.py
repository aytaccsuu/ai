import os

file_path = r'c:\Users\HP\Desktop\ai\trading_system\professional_dashboard_v2.py'

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Completely replace the get_chart function
old_function_start = "@app.route('/api/chart/<symbol>')"
# Next function
next_route_start = "@app.route('/api/market_sentiment')" # Wait, market_sentiment is BEFORE chart in the file now?
# Let's check the order again.
# 2516: def get_market_sentiment()
# 2557: def get_chart(symbol)
# 2622: def fetch_prices_loop()

next_route_start = "def fetch_prices_loop():"

start_index = content.find(old_function_start)
end_index = content.find(next_route_start, start_index)

if start_index != -1 and end_index != -1:
    new_function = """@app.route('/api/chart/<symbol>')
def get_chart(symbol):
    \"\"\"Get chart path for a specific coin\"\"\"
    start_time_ms = time.time() * 1000
    try:
        # Normalize symbol format
        normalized_symbol = symbol.replace('USDT', '').replace('/', '').replace('_', '').upper()
        chart_filename = f"{normalized_symbol}_USDT.html"
        chart_path = os.path.join(app.root_path, 'static', 'charts', chart_filename)

        if os.path.exists(chart_path):
            response_time_ms = int((time.time() * 1000) - start_time_ms)
            if DB_LOGGER_ENABLED and db_logger:
                db_logger.log_api_call(f'/api/chart/{symbol}', 'GET', response_time_ms, 200)
            return jsonify({
                'success': True,
                'chart_url': f'/static/charts/{chart_filename}'
            })
        else:
            response_time_ms = int((time.time() * 1000) - start_time_ms)
            if DB_LOGGER_ENABLED and db_logger:
                db_logger.log_api_call(f'/api/chart/{symbol}', 'GET', response_time_ms, 404)
            return jsonify({
                'success': False,
                'message': 'Chart not available yet. Will be generated on next analysis.'
            })
    except Exception as e:
        error_trace = traceback.format_exc()
        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call(f'/api/chart/{symbol}', 'GET', response_time_ms, 500, str(e))
        logger.error(f"Chart error for {symbol}: {e}\\n{error_trace}")
        return jsonify({'success': False, 'error': str(e)}), 500

"""
    new_content = content[:start_index] + new_function + content[end_index:]
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("Function get_chart replaced successfully.")
else:
    print(f"Could not find markers: {start_index}, {end_index}")
