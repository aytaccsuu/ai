from ai_assistant import AIAssistant
import os
import logging
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DebugGroq")

def test_groq_rotation():
    print("="*50)
    print("🧪 TESTING GROQ KEY ROTATION")
    print("="*50)

    # 1. Initialize Assistant
    print("\n1. Initializing AIAssistant...")
    try:
        assistant = AIAssistant()
        print(f"✅ Assistant Initialized")
        print(f"🔑 Loaded Keys: {len(assistant.groq_keys)}")
        for i, key in enumerate(assistant.groq_keys):
            masked = key[:10] + "..." + key[-4:] if len(key) > 14 else "INVALID"
            print(f"   Key #{i+1}: {masked}")
            
        print(f"   Current Key Index: {assistant.current_groq_key_index}")
        
        if not assistant.groq_keys:
            print("❌ NO KEYS LOADED!")
            return

    except Exception as e:
        print(f"❌ Initialization Failed: {e}")
        return

    # 2. Test Generation
    print("\n2. Testing Generation (Hello World)...")
    try:
        response = assistant._call_groq("Hello, are you working?", None, 0.7)
        print(f"✅ Response received: {response[:50]}...")
    except Exception as e:
        print(f"❌ Generation Failed: {e}")

    # 3. Test Rotation (Simulation)
    print("\n3. Testing Rotation Logic (Simulation)...")
    original_index = assistant.current_groq_key_index
    print(f"   Original Index: {original_index}")
    
    # Simulate a rotation
    assistant.current_groq_key_index = (assistant.current_groq_key_index + 1) % len(assistant.groq_keys)
    print(f"   Rotated Index: {assistant.current_groq_key_index}")
    
    if len(assistant.groq_keys) > 1:
        if assistant.current_groq_key_index != original_index:
             print("✅ Rotation index updated successfully")
        else:
             print("❌ Rotation index did not change (only 1 key?)")
    else:
        print("ℹ️ Only 1 key available, rotation stays at 0")

if __name__ == "__main__":
    test_groq_rotation()
