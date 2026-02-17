
import requests
import json
import time

try:
    print("Testing /api/top100...")
    r = requests.get('http://localhost:5009/api/top100', timeout=5)
    print(f"Status Code: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        print(f"Data Type: {type(data)}")
        if isinstance(data, list):
            print(f"Item Count: {len(data)}")
            if len(data) > 0:
                print("First Item:", json.dumps(data[0], indent=2))
        else:
             print("Data is not a list!")
             print(data)
    else:
        print("Error Response:", r.text)
except Exception as e:
    print(f"Request failed: {e}")
