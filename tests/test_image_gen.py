
import os
from dotenv import load_dotenv
from modules.image_generator import generate_imagen_image, generate_ai_image
from config.settings import GEMINI_IMAGE_API_KEY

# Load env vars explicitly just in case
load_dotenv()

print(f"Checking API Key: {'Set ✅' if GEMINI_IMAGE_API_KEY else 'Not Set ❌'}")

if not GEMINI_IMAGE_API_KEY:
    print("⚠️  Please set GEMINI_IMAGE_API_KEY in .env to test Imagen 3.")
    # We will try the general function which should fallback
    print("\nTesting Fallback (Pollinations)...")
    try:
        path = generate_ai_image("futuristic ai agent working on code, neon lights, 8k")
        print(f"✅ Fallback Image Generated: {path}")
    except Exception as e:
        print(f"❌ Fallback Failed: {e}")
else:
    print("\nTesting Gemini Imagen 3...")
    try:
        output_path = "test_imagen.jpg"
        path = generate_imagen_image("futuristic ai agent working on code, neon lights, 8k", output_path)
        print(f"✅ Imagen Image Generated: {path}")
    except Exception as e:
        print(f"❌ Imagen Failed: {e}")
        import traceback
        traceback.print_exc()
