import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

print("Checking API Key...")
print(f"Key length: {len(GEMINI_API_KEY)}")
print(f"Key starts with: {GEMINI_API_KEY[:10] if GEMINI_API_KEY else 'None'}")
print(f"Key ends with: {GEMINI_API_KEY[-5:] if GEMINI_API_KEY else 'None'}")

# Check if it looks like a valid API key format
if GEMINI_API_KEY:
    if GEMINI_API_KEY.startswith('AQ.'):
        print("✅ Key format looks correct (starts with AQ.)")
    else:
        print("⚠️  Key format might be incorrect (should start with AQ.)")
        
    if '.' in GEMINI_API_KEY:
        print("✅ Key contains dots (expected for Google API keys)")
    else:
        print("⚠️  Key doesn't contain dots (might be incorrect format)")