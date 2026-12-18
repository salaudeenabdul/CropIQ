import os
from dotenv import load_dotenv
import httpx

# Load environment variables
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

print("Final test of Gemini API with corrected configuration...")

if not GEMINI_API_KEY:
    print("❌ GEMINI_API_KEY is not configured")
else:
    print(f"✅ GEMINI_API_KEY found")
    
    # Test basic API connectivity with correct model
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent"
    headers = {
        "Content-Type": "application/json"
    }
    params = {
        "key": GEMINI_API_KEY
    }
    data = {
        "contents": [{
            "parts": [{
                "text": "Hello, agricultural world! What is your purpose?"
            }]
        }]
    }
    
    try:
        response = httpx.post(url, headers=headers, params=params, json=data, timeout=30.0)
        print(f"API Status Code: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            text_response = result['candidates'][0]['content']['parts'][0]['text']
            print("✅ Basic API connectivity test passed")
            print(f"Response: {text_response}")
        elif response.status_code == 401:
            print("❌ API key is invalid or unauthorized")
        elif response.status_code == 403:
            print("❌ API key doesn't have proper permissions")
        elif response.status_code == 404:
            print("❌ Model not found - checking available models...")
            # List available models
            url = "https://generativelanguage.googleapis.com/v1beta/models"
            params = {
                "key": GEMINI_API_KEY
            }
            response = httpx.get(url, params=params, timeout=30.0)
            if response.status_code == 200:
                models = response.json().get('models', [])
                print("Available models:")
                for model in models:
                    if 'gemini' in model['name']:
                        print(f"  - {model['name']}: {model.get('displayName', 'No display name')}")
        else:
            print(f"❌ Unexpected error: {response.text}")
    except Exception as e:
        print(f"❌ Error connecting to API: {str(e)}")