import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('c:/Users/HP/Desktop/ai/trading_system/professional_dashboard_v2.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Patch the JSON read section to also try the .tmp file as fallback
old = """        if os.path.exists(json_path):
            try:
                # Only read if file has been modified
                current_mtime = os.path.getmtime(json_path)
                if current_mtime == json_file_mtime['autonomous_stats']:
                    # File unchanged, skip reading
                    pass
                else:
                    json_file_mtime['autonomous_stats'] = current_mtime
                    with open(json_path, 'r') as f:
                        bot_state = json.load(f)"""

new = """        # Also check .tmp file as fallback (bot writes TMP first on Windows)
        tmp_path = json_path + '.tmp'
        effective_json_path = json_path
        try:
            if os.path.exists(tmp_path) and os.path.exists(json_path):
                tmp_mtime = os.path.getmtime(tmp_path)
                json_mtime = os.path.getmtime(json_path)
                # If TMP is newer by more than 10 seconds, try to use it
                if tmp_mtime > json_mtime + 10:
                    try:
                        import shutil as _shutil, time as _t
                        _shutil.copy2(tmp_path, json_path)
                        logger.debug("Copied TMP -> JSON successfully")
                    except Exception:
                        pass  # Can't copy, will try reading directly below
        except Exception:
            pass

        if os.path.exists(json_path):
            try:
                # Only read if file has been modified
                current_mtime = os.path.getmtime(json_path)
                if current_mtime == json_file_mtime['autonomous_stats']:
                    # File unchanged, skip reading - but check if TMP has newer data
                    if os.path.exists(tmp_path):
                        try:
                            tmp_mtime = os.path.getmtime(tmp_path)
                            if tmp_mtime > current_mtime + 10:
                                # TMP is newer, read it directly
                                with open(tmp_path, 'r') as f:
                                    tmp_content = f.read()
                                if tmp_content.strip():
                                    bot_state_tmp = json.loads(tmp_content)
                                    if bot_state_tmp:
                                        json_file_mtime['autonomous_stats'] = tmp_mtime
                                        # Use tmp data directly
                                        system_state.update({k: v for k, v in bot_state_tmp.items() if k not in ('news',)})
                                        if bot_state_tmp.get('ai_decisions'):
                                            system_state['ai_decisions'] = bot_state_tmp['ai_decisions']
                                        if bot_state_tmp.get('open_positions') is not None:
                                            json_positions = bot_state_tmp.get('open_positions', [])
                                            system_state['open_positions'] = json_positions
                                        if bot_state_tmp.get('recent_trades'):
                                            system_state['recent_trades'] = bot_state_tmp['recent_trades']
                        except Exception:
                            pass
                else:
                    json_file_mtime['autonomous_stats'] = current_mtime
                    with open(json_path, 'r') as f:
                        bot_state = json.load(f)"""

if old in content:
    content = content.replace(old, new)
    with open('c:/Users/HP/Desktop/ai/trading_system/professional_dashboard_v2.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('SUCCESS: JSON/TMP fallback read added')
else:
    print('ERROR: Pattern not found')
    idx = content.find('Only read if file has been modified')
    print(f'Found at: {idx}')
    print(repr(content[idx-200:idx+300]))
