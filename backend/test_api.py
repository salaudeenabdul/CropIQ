import os
import sys
from dotenv import load_dotenv
import httpx

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

# Load environment variables
load_dotenv()

from app.config import GEMINI_API_KEY, GEMINI_MODEL
from app.gemini_service import _client, _generate
from google.genai import types

def test_gemini_api():
    """Test if the Gemini API is working properly"""
    print("Testing Gemini API connection...")
    
    # Check if API key exists
    if not GEMINI_API_KEY:
        print("❌ GEMINI_API_KEY is not configured")
        return False
    
    print(f"✅ GEMINI_API_KEY found")
    print(f"📝 Using model: {GEMINI_MODEL}")
    
    try:
        # Create client with proper timeout (minimum 10 seconds as per error message)
        client = _client(10000)
        print("✅ Client created successfully")
        
        # Test simple prompt
        response = _generate(
            client,
            contents="Say hello world",
            config=types.GenerateContentConfig(
                max_output_tokens=100,
                temperature=0.2,
            ),
        )
        
        print(f"✅ API Response received: {response.text[:100]}...")
        return True
        
    except httpx.TimeoutException:
        print("❌ Timeout connecting to Gemini API")
        return False
    except Exception as e:
        print(f"❌ Error testing Gemini API: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_gemini_api()
    if success:
        print("\n🎉 All tests passed! Google API is working correctly.")
    else:
        print("\n💥 Google API test failed!")