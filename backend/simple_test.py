import os
from dotenv import load_dotenv
import httpx

# Load environment variables
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

print("Checking Gemini API configuration...")

if not GEMINI_API_KEY:
    print("❌ GEMINI_API_KEY is not configured")
else:
    print(f"✅ GEMINI_API_KEY found (length: {len(GEMINI_API_KEY)})")
    
    # Test basic API connectivity
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent"
    headers = {
        "Content-Type": "application/json"
    }
    params = {
        "key": GEMINI_API_KEY
    }
    data = {
        "contents": [{
            "parts": [{
                "text": "Hello, world!"
            }]
        }]
    }
    
    try:
        response = httpx.post(url, headers=headers, params=params, json=data, timeout=30.0)
        print(f"API Status Code: {response.status_code}")
        if response.status_code == 200:
            print("✅ Basic API connectivity test passed")
            print(f"Response preview: {response.json()['candidates'][0]['content']['parts'][0]['text'][:50]}...")
        elif response.status_code == 401:
            print("❌ API key is invalid or unauthorized")
        elif response.status_code == 403:
            print("❌ API key doesn't have proper permissions")
        elif response.status_code == 404:
            print("❌ Model not found")
        else:
            print(f"❌ Unexpected error: {response.text}")
    except Exception as e:
        print(f"❌ Error connecting to API: {str(e)}")