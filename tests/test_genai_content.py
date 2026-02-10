
from google import genai
from config.settings import GEMINI_IMAGE_API_KEY
import os

client = genai.Client(api_key=GEMINI_IMAGE_API_KEY)

try:
    print("Testing client.models.generate_content with Nano Banana...")
    response = client.models.generate_content(
        model='gemini-2.5-flash-image',
        contents='futuristic ai agent working on code, neon lights, 8k',
    )
    
    print("Response received!")
    print(response.text)
        
except Exception as e:
    print(f"❌ Error: {e}")
