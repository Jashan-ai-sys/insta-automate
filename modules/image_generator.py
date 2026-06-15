"""
Image Generator Module
Generates AI images using Pollinations.ai (Flux Model) and fetches stock photos.
"""
import requests
from modules.safe_requests import safe_get, safe_post
import random
from io import BytesIO
from PIL import Image
from pathlib import Path
import urllib.parse
import os

from google import genai
from google.genai import types
from config.settings import UNSPLASH_ACCESS_KEY, GEMINI_IMAGE_API_KEY, FREEPIK_API_KEY
import time

# Initialize Gemini Client for Images (Nano Banana)
image_client = genai.Client(api_key=GEMINI_IMAGE_API_KEY) if GEMINI_IMAGE_API_KEY else None

# Initialize Gemini Client for Dynamic Prompt Generation (Text Model)
# We use the main API key for this task
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
dynamic_prompt_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# Ensure output directory exists
OUTPUT_DIR = Path(__file__).parent.parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

POLLINATIONS_URL = "https://image.pollinations.ai/prompt"


def generate_ai_image(
    prompt: str,
    output_path: str = None,
    size: tuple = (1080, 1350),
    model: str = "flux",
    allow_stock: bool = True,
    reference_image_path: str = None
) -> str:
    """
    Generate an AI image using the ChatGPT browser automation bot.
    Falls back to Freepik/Gemini/Pollinations if ChatGPT fails.
    
    Args:
        prompt: The image description
        output_path: Optional path to save the image (default: auto-generated)
        size: Tuple of (width, height)
        model: Model to use (flux, turbo, etc)
        
    Returns:
        str: Path to the saved image file
    """
    if not output_path:
        filename = f"ai_bg_{random.randint(1000, 9999)}.jpg"
        output_path = str(OUTPUT_DIR / filename)

    # 1. Try ChatGPT Image Generator First
    try:
        from modules.chatgpt_image_generator import generate_image_via_chatgpt
        print(f"  Generating AI image (ChatGPT Bot): {prompt[:50]}...")
        result_path = generate_image_via_chatgpt(prompt, output_path, reference_image_path=reference_image_path)
        if result_path:
            return result_path
    except Exception as e:
        print(f"  ⚠️ ChatGPT Bot generation failed or skipped: {e}")

    # 2. Try Freepik Mystic
    if FREEPIK_API_KEY:
        try:
            print(f"  Generating AI image (Freepik Mystic): {prompt[:50]}...")
            return generate_freepik_image(prompt, output_path)
        except Exception as e:
            print(f"  ⚠️ Freepik generation failed: {e}")
            # Fall through to Gemini

    # 3. Try Gemini Imagen 3 / Nano Banana
    if image_client:
        try:
            print(f"  Generating AI image (Gemini Imagen 3): {prompt[:50]}...")
            return generate_imagen_image(prompt, output_path)
        except Exception as e:
            print(f"  ⚠️ Gemini Imagen failed: {e}")
            # Fall through to Pollinations
        
    try:
        # Enhance prompt with cinematic quality boosters
        quality_boosters = "photorealistic, ultra HD 8k, cinematic dramatic lighting, volumetric fog, ray tracing, professional color grading, shallow depth of field, epic composition, artstation trending"
        enhanced_prompt = f"{prompt}, {quality_boosters}"
        
        # URL encode the prompt
        encoded_prompt = urllib.parse.quote(enhanced_prompt)
        
        # Pollinations.ai URL format (Flux model is best for quality)
        url = f"{POLLINATIONS_URL}/{encoded_prompt}?width={size[0]}&height={size[1]}&model={model}&nologo=true&enhance=true"
        
        print(f"  Generating AI image (Pollinations/Flux): {prompt[:50]}...")
        
        headers = {"User-Agent": "Mozilla/5.0"}
        response = safe_get(url, timeout=60, headers=headers)
        
        if response.status_code == 200 and len(response.content) > 10000:
            img = Image.open(BytesIO(response.content))
            img = img.convert("RGB")
            img.save(output_path, "JPEG", quality=95)
            print("  ✓ AI image generated!")
            return output_path
        else:
            if not allow_stock:
                raise Exception("AI generation failed and stock fallback is disabled.")
            print("  ⚠️ AI generation failed, falling back to stock...")
            return download_stock_image(prompt, output_path)
            
    except Exception as e:
        if not allow_stock:
            raise Exception(f"AI Generation Error: {e} (Stock fallback disabled)")
        print(f"  ⚠️ AI Generation Error: {e}")
        return download_stock_image(prompt, output_path)


def generate_imagen_image(prompt: str, output_path: str) -> str:
    """
    Generate an image using Google's 'Nano Banana' (Gemini 2.5 Flash Image) model.
    """
    if not image_client:
        raise ValueError("GEMINI_IMAGE_API_KEY not set")
        
    print(f"  Generating with Nano Banana (Gemini 2.5)...")
    
    # Enhanced prompt with cinematic direction
    enhanced_prompt = f"""Create a stunning, cinematic image of: {prompt}. 
Style: Hyper-realistic, dramatic volumetric lighting, dark moody atmosphere with vibrant accent colors (neon cyan, electric blue), 
8k ultra HD, professional photography, shallow depth of field, artstation quality."""
    
    try:
        # Using generate_content for Gemini multimodal models
        response = image_client.models.generate_content(
            model='gemini-2.5-flash-image', # Nano Banana
            
            contents=enhanced_prompt,
            config=types.GenerateContentConfig(
                # response_mime_type="image/jpeg"  <-- Not supported for text/multimodal config apparently
            )
        )
        
        # Check for inline data (image bytes)
        if response.candidates and response.candidates[0].content.parts:
            part = response.candidates[0].content.parts[0]
            if part.inline_data and part.inline_data.data:
                import base64
                image_data = base64.b64decode(part.inline_data.data)
                with open(output_path, "wb") as f:
                    f.write(image_data)
                print("  ✓ Nano Banana image generated!")
                return output_path
                
        raise Exception("No image data found in response")

    except Exception as e:
        if "429" in str(e) or "quota" in str(e).lower():
            print(f"  ⚠️ Gemini Quota Exceeded (Nano Banana): {e}")
        else:
            print(f"  ⚠️ Nano Banana Error: {e}")
        raise e


def generate_freepik_image(prompt: str, output_path: str) -> str:
    """
    Generate an image using Freepik's Mystic API.
    """
    url = "https://api.freepik.com/v1/ai/mystic"
    headers = {
        "x-freepik-api-key": FREEPIK_API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    # Enhanced prompt with strong art direction for Mystic's realism model
    payload = {
        "prompt": f"{prompt}, hyper-realistic, cinematic dramatic lighting, dark moody atmosphere, volumetric fog, neon accent highlights, professional color grading, 8k ultra HD",
        "model": "realism", 
        "aspect_ratio": "social_post_4_5",
        "resolution": "4k",
        "safety_filter": True
    }

    # 1. Start generation task
    print(f"  POST {url}")
    response = safe_post(url, json=payload, headers=headers, timeout=60)
    
    if response.status_code != 200:
        raise Exception(f"Freepik API Error ({response.status_code}): {response.text}")

    data = response.json()
    task_id = data.get("data", {}).get("task_id")

    if not task_id:
        raise Exception("No task_id received from Freepik")

    print(f"  ✓ Tasks started: {task_id}. Polling...")

    # 2. Poll for results
    for _ in range(30): # Wait up to 60 seconds (2s interval)
        time.sleep(2)
        status_url = f"{url}/{task_id}"
        status_response = safe_get(status_url, headers=headers, timeout=30)

        if status_response.status_code != 200:
            print(f"  ⚠️ Status check failed: {status_response.status_code}")
            continue

        status_data = status_response.json()
        status = status_data.get("data", {}).get("status")
        
        if status == "COMPLETED":
            generated_url = status_data.get("data", {}).get("generated", [])[0]
            print("  ✓ Freepik Image Ready! Downloading...")
            download_image(generated_url, output_path)
            return output_path
        
        elif status == "FAILED":
             raise Exception("Freepik Task Status: FAILED")
             
    raise Exception("Freepik Task Timed Out")


def generate_dynamic_image_prompt(headline: str, category: str = "General") -> str:
    """
    Generate a unique, high-quality image prompt using Gemini based on the news.
    """
    # Use dynamic_prompt_client for text generation
    if not dynamic_prompt_client:
        # Fallback to image_client if it happens to be valid for text (unlikely given issues)
        # or return static
        return f"futuristic abstract concept art representing '{headline}', detailed technology, glowing lights, 8k resolution"

    sys_prompt = """You are an elite AI Art Director creating visuals for a 10M+ follower tech Instagram page called "Evolving AI".
    
    Task: Write a detailed, cinematic image generation prompt for an AI art model (Midjourney/Flux quality).
    
    Context:
    News Headline: "{headline}"
    Category: "{category}"
    
    VISUAL DIRECTION:
    1. Brand Aesthetic: Dark, futuristic, high-contrast with neon accent lighting (cyan, electric blue, purple).
    2. Composition: Create a HERO SHOT with a strong central subject that tells the story at a glance.
    3. Mood Board References: Blade Runner 2049, Tron Legacy, Ex Machina, Apple product photography.
    4. Lighting: Dramatic volumetric lighting, rim lighting, god rays, or neon glow. Dark backgrounds.
    5. Subject Ideas (pick ONE based on the news):
       - For AI Models: A glowing brain, neural network visualization, holographic interface
       - For Hardware/Chips: Macro shot of a futuristic chip, circuit board with energy flowing through it
       - For Companies: Abstract representation of power/competition (chess pieces, weapons, shields)
       - For Tools/Apps: A sleek holographic UI floating in dark space, hands interacting with light
       - For Breakthroughs: Cosmic/space imagery, DNA helixes, scientific visualization
    6. CRITICAL: NO TEXT, NO WORDS, NO LETTERS, NO NUMBERS in the image.
    
    Quality Keywords (ALWAYS append): "8k resolution, cinematic lighting, photorealistic, volumetric fog, 
    ray tracing, professional color grading, shallow depth of field, dark moody atmosphere with neon accents"
    
    Output: Write 2-3 vivid sentences describing the scene + append quality keywords. Output ONLY the prompt.
    """
    
    try:
        response = dynamic_prompt_client.models.generate_content(
            model="gemini-2.5-flash", 
            contents=sys_prompt.format(headline=headline, category=category),
            config=types.GenerateContentConfig(
                temperature=0.8,
                # max_output_tokens=300 # Removed to prevent truncation
            )
        )
        return response.text.strip()
    except Exception as e:
        print(f"  ⚠️ Dynamic Prompt Gen Failed: {e}")
        # Static Fallback
        return f"futuristic abstract concept art representing '{headline}', detailed technology, glowing lights, 8k resolution, cinematic lighting"


def get_ai_prompt_for_topic(topic: str, category: str = "General") -> str:
    """
    Generate a high-quality image prompt based on the topic and news category.
    Now uses Dynamic LLM generation for uniqueness.
    """
    print(f"  🧠 Generating creative prompt for: {topic[:30]}...")
    return generate_dynamic_image_prompt(topic, category)


def download_stock_image(query: str, output_path: str = None) -> str:
    """
    Download a stock image from Unsplash as fallback.
    """
    if not output_path:
        filename = f"stock_{random.randint(1000, 9999)}.jpg"
        output_path = str(OUTPUT_DIR / filename)

    print(f"  Searching Unsplash for: {query}...")
    
    # 1. Try Unsplash API if key exists
    if UNSPLASH_ACCESS_KEY:
        try:
            url = f"https://api.unsplash.com/photos/random?query={query}&orientation=portrait&client_id={UNSPLASH_ACCESS_KEY}"
            response = safe_get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                img_url = data["urls"]["regular"]
                download_image(img_url, output_path)
                return output_path
        except Exception as e:
            print(f"  Unsplash API error: {e}")

    # 2. Fallback to Picsum (Random)
    try:
        url = f"https://picsum.photos/1080/1350?random={random.randint(1,1000)}"
        download_image(url, output_path)
        return output_path
    
    except Exception as e:
        print(f"  Stock fallback error: {e}")
        return None


def download_image(url: str, output_path: str):
    response = safe_get(url, timeout=15)
    if response.status_code == 200:
        img = Image.open(BytesIO(response.content))
        img = img.convert("RGB")
        img.save(output_path, "JPEG", quality=95)
        print("  ✓ Stock image downloaded")
    else:
        raise Exception(f"Failed to download image: {response.status_code}")
