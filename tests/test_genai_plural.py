
from google import genai
from google.genai import types
from config.settings import GEMINI_IMAGE_API_KEY
import os

client = genai.Client(
    api_key=GEMINI_IMAGE_API_KEY,
    http_options={'api_version': 'v1alpha'}
)

try:
    print("Testing client.models.generate_images...")
    response = client.models.generate_images(
        model='gemini-2.5-flash-image',
        prompt='futuristic ai agent working on code, neon lights, 8k',
        config=types.GenerateImagesConfig(
            number_of_images=1,
            aspect_ratio="3:4",
        )
    )
    
    if response.generated_images:
        image = response.generated_images[0]
        image.image.save("test_imagen_plural.jpg")
        print("✅ Success! Image saved to test_imagen_plural.jpg")
    else:
        print("❌ No images returned")
        
except Exception as e:
    print(f"❌ Error: {e}")
