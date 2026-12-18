import os
from dotenv import load_dotenv
import httpx

# Load environment variables
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

print("Checking available Gemini models...")

if not GEMINI_API_KEY:
    print("❌ GEMINI_API_KEY is not configured")
else:
    # List available models
    url = "https://generativelanguage.googleapis.com/v1beta/models"
    params = {
        "key": GEMINI_API_KEY
    }
    
    try:
        response = httpx.get(url, params=params, timeout=30.0)
        print(f"API Status Code: {response.status_code}")
        if response.status_code == 200:
            models = response.json().get('models', [])
            print(f"✅ Found {len(models)} models:")
            for model in models:
                print(f"  - {model['name']}: {model.get('displayName', 'No display name')}")
        else:
            print(f"❌ Error fetching models: {response.text}")
    except Exception as e:
        print(f"❌ Error connecting to API: {str(e)}")