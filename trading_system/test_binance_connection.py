"""
Test Binance API connectivity and provide diagnostics
"""
import socket
import requests
import time

print("\n=== BINANCE API CONNECTION TEST ===\n")

# Test 1: DNS Resolution
print("[1] Testing DNS resolution...")
try:
    ip = socket.gethostbyname('api.binance.com')
    print(f"    [OK] api.binance.com resolves to: {ip}")
except Exception as e:
    print(f"    [ERROR] DNS resolution failed: {e}")
    print("    Possible causes:")
    print("    - Internet connection down")
    print("    - DNS server issues")
    print("    - Binance blocked by ISP/firewall")

# Test 2: HTTP Connection
print("\n[2] Testing HTTP connection...")
try:
    response = requests.get('https://api.binance.com/api/v3/ping', timeout=10)
    if response.status_code == 200:
        print(f"    [OK] Binance API is reachable")
    else:
        print(f"    [WARN] Unexpected status: {response.status_code}")
except requests.exceptions.ConnectionError as e:
    print(f"    [ERROR] Connection failed: {e}")
    print("    Possible solutions:")
    print("    - Check your internet connection")
    print("    - Try using a VPN")
    print("    - Check firewall/antivirus settings")
    print("    - Wait and retry (temporary outage)")
except Exception as e:
    print(f"    [ERROR] {type(e).__name__}: {e}")

# Test 3: Alternative endpoint
print("\n[3] Testing alternative endpoint (testnet)...")
try:
    response = requests.get('https://testnet.binance.vision/api/v3/ping', timeout=10)
    if response.status_code == 200:
        print(f"    [OK] Binance testnet is reachable")
        print("    You can use testnet as fallback")
    else:
        print(f"    [WARN] Status: {response.status_code}")
except Exception as e:
    print(f"    [ERROR] {type(e).__name__}: {str(e)[:100]}")

# Test 4: General internet
print("\n[4] Testing general internet connectivity...")
try:
    response = requests.get('https://google.com', timeout=5)
    print(f"    [OK] Internet connection working")
except Exception as e:
    print(f"    [ERROR] No internet: {e}")

print("\n=== RECOMMENDATIONS ===")
print("If Binance API is unreachable:")
print("1. Check your internet connection")
print("2. Try using a VPN (Binance may be blocked in your region)")
print("3. Check Windows Firewall / Antivirus settings")
print("4. Wait 5-10 minutes and retry (temporary issue)")
print("5. Use demo/offline mode for development")

print("\n=== END ===\n")
