import os
import sys
from dotenv import load_dotenv
import httpx

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

# Load environment variables
load_dotenv()

from app.config import GEMINI_API_KEY, GEMINI_MODEL, GEMINI_FALLBACK_MODEL
from app.gemini_service import _client, _generate
from google.genai import types

def test_gemini_models():
    """Test if the configured Gemini models are accessible"""
    print("Testing Gemini model accessibility...")
    
    # Check if API key exists
    if not GEMINI_API_KEY:
        print("❌ GEMINI_API_KEY is not configured")
        return False
    
    print(f"✅ GEMINI_API_KEY found")
    print(f"📝 Primary model: {GEMINI_MODEL}")
    print(f"📝 Fallback model: {GEMINI_FALLBACK_MODEL}")
    
    try:
        # Test primary model
        client = _client(15000)
        print("✅ Client created successfully")
        
        # Test simple prompt with primary model
        response = _generate(
            client,
            contents="Say hello world in agriculture context",
            config=types.GenerateContentConfig(
                max_output_tokens=100,
                temperature=0.2,
            ),
        )
        
        print(f"✅ Primary model response: {response.text[:100]}...")
        
        # Test with fallback model to ensure both work
        from app.gemini_service import GEMINI_FALLBACK_MODEL as fallback_model
        if fallback_model != GEMINI_MODEL:
            # Temporarily override the model to test fallback
            original_models = [GEMINI_MODEL, GEMINI_FALLBACK_MODEL]
            from app import config
            config.GEMINI_MODEL = fallback_model
            config.GEMINI_FALLBACK_MODEL = fallback_model
            
            try:
                response = _generate(
                    client,
                    contents="Say hello world in agriculture context",
                    config=types.GenerateContentConfig(
                        max_output_tokens=100,
                        temperature=0.2,
                    ),
                )
                print(f"✅ Fallback model response: {response.text[:100]}...")
            finally:
                # Restore original models
                config.GEMINI_MODEL = original_models[0]
                config.GEMINI_FALLBACK_MODEL = original_models[1]
        
        return True
        
    except httpx.TimeoutException:
        print("❌ Timeout connecting to Gemini API")
        return False
    except Exception as e:
        print(f"❌ Error testing Gemini API: {str(e)}")
        return False

def test_chat_functionality():
    """Test the chat functionality"""
    print("\nTesting chat functionality...")
    
    try:
        from app.gemini_service import chat
        from app.schemas import CropProfile
        
        # Create a sample profile
        profile = CropProfile(
            crop="maize",
            age=3,
            growth_stage="flowering",
            soil_type="loamy",
            location="Abuja, Nigeria",
            language="en",
            symptoms=["yellowing leaves", "stunted growth"]
        )
        
        # Create a sample payload
        payload = {
            "messages": [
                {"role": "user", "content": "What could be causing yellowing leaves in my maize?"},
                {"role": "assistant", "content": "Yellowing leaves in maize can indicate nitrogen deficiency or pest infestation."},
                {"role": "user", "content": "What treatment do you recommend?"}
            ]
        }
        
        # Test chat function
        response = chat(payload, profile)
        print(f"✅ Chat function working. Response preview: {response.reply[:100]}...")
        return True
        
    except Exception as e:
        print(f"❌ Error testing chat functionality: {str(e)}")
        return False

def test_health_endpoint():
    """Test the health endpoint"""
    print("\nTesting health endpoint...")
    
    try:
        from app.main import health
        
        health_response = health()
        print(f"✅ Health endpoint working: {health_response}")
        return True
        
    except Exception as e:
        print(f"❌ Error testing health endpoint: {str(e)}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("COMPREHENSIVE GOOGLE API TEST")
    print("=" * 50)
    
    tests = [
        test_gemini_models,
        test_health_endpoint,
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ Test failed with exception: {str(e)}")
            results.append(False)
    
    print("\n" + "=" * 50)
    print("TEST RESULTS SUMMARY")
    print("=" * 50)
    
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print(f"🎉 All {total} tests passed! Google API is fully functional.")
    else:
        print(f"💥 {passed}/{total} tests passed. Some functionality may be limited.")
        
    print("\nNote: Image scanning test requires actual image data and was skipped for this basic test.")