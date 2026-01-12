import os
from dotenv import load_dotenv
import google.generativeai as genai

# 1. Load your key
load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    print("❌ Error: API Key not found in .env")
else:
    # 2. Configure the library
    genai.configure(api_key=api_key)

    print("🔍 Scanning for available models...")
    try:
        # 3. List all models available to your key
        found = False
        for m in genai.list_models():
            # We only care about models that can generate text (chat)
            if 'generateContent' in m.supported_generation_methods:
                print(f"   ✅ Available: {m.name}")
                found = True
        
        if not found:
            print("❌ No chat models found. Your key might be restricted.")
            
    except Exception as e:
        print(f"❌ Error listing models: {e}")