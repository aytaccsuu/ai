import json
import os

stats_path = "logs/autonomous_stats.json"

try:
    with open(stats_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # If already valid, do nothing
    try:
        json.loads(content)
        print("JSON is already valid.")
        exit(0)
    except json.JSONDecodeError as e:
        print(f"Detected JSON error: {e}")

    # Finds the last closing brace
    last_brace = content.rfind('}')
    if last_brace != -1:
        # Keep everything up to and including the brace
        repaired_content = content[:last_brace+1]
        
        # Verify if it's now valid JSON
        try:
            json.loads(repaired_content)
            print("Successfully repaired JSON structure.")
            
            with open(stats_path, 'w', encoding='utf-8') as f:
                f.write(repaired_content)
                print("Saved repaired content.")
        except:
            print("Repair failed, content still invalid.")
    else:
        print("Could not find closing brace.")

except Exception as e:
    print(f"Error: {e}")
