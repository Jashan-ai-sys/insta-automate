
import os
from dotenv import load_dotenv
from modules.image_generator import generate_freepik_image
from config.settings import FREEPIK_API_KEY

# Load env vars
load_dotenv()

print(f"Checking Freepik API Key: {'Set ✅' if FREEPIK_API_KEY else 'Not Set ❌'}")

if not FREEPIK_API_KEY:
    print("⚠️  Please set FREEPIK_API_KEY in .env to test Freepik Mystic.")
else:
    print("\nTesting Freepik Mystic...")
    try:
        output_path = "test_freepik.jpg"
        path = generate_freepik_image("cyberpunk street with neon lights, detailed", output_path)
        print(f"✅ Freepik Image Generated: {path}")
    except Exception as e:
        print(f"❌ Freepik Failed: {e}")
        import traceback
        traceback.print_exc()
