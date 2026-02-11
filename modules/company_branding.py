"""
Company Branding Module
Detects companies mentioned in news headlines and fetches their logos and
CEO/founder photos for carousel cover slides.

Sources:
  - Logos: Clearbit Logo API (free, no key required)
  - Photos: Wikipedia API (free, public domain thumbnails)
"""
import re
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from modules.safe_requests import safe_get

# Instagram dimensions (must match carousel_generator.py)
INSTAGRAM_SIZE = (1080, 1350)


# ================================================================
# COMPANY DATABASE
# Map company names/aliases → domain (for logo) + key person + wiki slug
# ================================================================

COMPANY_DATABASE = {
    # === Major AI Labs ===
    "openai": {
        "domain": "openai.com",
        "person": "Sam Altman",
        "wiki": "Sam_Altman",
        "aliases": ["openai", "open ai", "chatgpt", "gpt-4", "gpt-5", "gpt4", "gpt5", "dall-e", "sora", "o1", "o3", "o4"],
    },
    "google": {
        "domain": "google.com",
        "person": "Sundar Pichai",
        "wiki": "Sundar_Pichai",
        "aliases": ["google", "deepmind", "google deepmind", "gemini", "bard", "google ai", "waymo", "alphabet"],
    },
    "anthropic": {
        "domain": "anthropic.com",
        "person": "Dario Amodei",
        "wiki": "Dario_Amodei",
        "aliases": ["anthropic", "claude", "claude ai", "claude opus", "claude sonnet"],
    },
    "meta": {
        "domain": "meta.com",
        "person": "Mark Zuckerberg",
        "wiki": "Mark_Zuckerberg",
        "aliases": ["meta", "meta ai", "llama", "llama 3", "llama 4", "facebook ai", "facebook"],
    },
    "microsoft": {
        "domain": "microsoft.com",
        "person": "Satya Nadella",
        "wiki": "Satya_Nadella",
        "aliases": ["microsoft", "copilot", "azure ai", "bing ai", "github copilot"],
    },
    "nvidia": {
        "domain": "nvidia.com",
        "person": "Jensen Huang",
        "wiki": "Jensen_Huang",
        "aliases": ["nvidia", "jensen huang", "blackwell", "h100", "h200", "b200", "cuda", "geforce"],
    },
    "apple": {
        "domain": "apple.com",
        "person": "Tim Cook",
        "wiki": "Tim_Cook",
        "aliases": ["apple", "apple intelligence", "apple ai", "siri ai", "apple vision"],
    },
    "amazon": {
        "domain": "amazon.com",
        "person": "Andy Jassy",
        "wiki": "Andy_Jassy",
        "aliases": ["amazon", "aws", "alexa ai", "amazon bedrock", "aws ai"],
    },
    
    # === AI Startups ===
    "mistral": {
        "domain": "mistral.ai",
        "person": "Arthur Mensch",
        "wiki": "Mistral_AI",
        "aliases": ["mistral", "mistral ai", "mixtral", "mistral large"],
    },
    "stability": {
        "domain": "stability.ai",
        "person": "Emad Mostaque",
        "wiki": "Emad_Mostaque",
        "aliases": ["stability", "stability ai", "stable diffusion", "sdxl", "sd3"],
    },
    "midjourney": {
        "domain": "midjourney.com",
        "person": "David Holz",
        "wiki": "Midjourney",
        "aliases": ["midjourney", "mid journey"],
    },
    "xai": {
        "domain": "x.ai",
        "person": "Elon Musk",
        "wiki": "Elon_Musk",
        "aliases": ["xai", "x.ai", "grok", "elon musk ai", "elon"],
    },
    "perplexity": {
        "domain": "perplexity.ai",
        "person": "Aravind Srinivas",
        "wiki": "Perplexity_AI",
        "aliases": ["perplexity", "perplexity ai"],
    },
    "cohere": {
        "domain": "cohere.com",
        "person": "Aidan Gomez",
        "wiki": "Cohere",
        "aliases": ["cohere", "cohere ai", "command r"],
    },
    "huggingface": {
        "domain": "huggingface.co",
        "person": "Clem Delangue",
        "wiki": "Hugging_Face",
        "aliases": ["hugging face", "huggingface", "hf"],
    },
    
    # === Hardware / Chips ===
    "amd": {
        "domain": "amd.com",
        "person": "Lisa Su",
        "wiki": "Lisa_Su",
        "aliases": ["amd", "ryzen ai", "instinct", "radeon ai"],
    },
    "intel": {
        "domain": "intel.com",
        "person": "Pat Gelsinger",
        "wiki": "Pat_Gelsinger",
        "aliases": ["intel", "intel ai", "gaudi", "core ultra"],
    },
    "tsmc": {
        "domain": "tsmc.com",
        "person": "C.C. Wei",
        "wiki": "TSMC",
        "aliases": ["tsmc", "taiwan semiconductor"],
    },
    
    # === Chinese AI Companies ===
    "baidu": {
        "domain": "baidu.com",
        "person": "Robin Li",
        "wiki": "Robin_Li",
        "aliases": ["baidu", "ernie bot", "ernie"],
    },
    "alibaba": {
        "domain": "alibaba.com",
        "person": "Daniel Zhang",
        "wiki": "Alibaba_Group",
        "aliases": ["alibaba", "qwen", "tongyi", "alibaba cloud"],
    },
    "deepseek": {
        "domain": "deepseek.com",
        "person": "Liang Wenfeng",
        "wiki": "DeepSeek",
        "aliases": ["deepseek", "deep seek"],
    },
    "zhipu": {
        "domain": "zhipuai.cn",
        "person": "Tang Jie",
        "wiki": "Zhipu_AI",
        "aliases": ["zhipu", "glm", "chatglm", "glm-5", "glm-4"],
    },
    "bytedance": {
        "domain": "bytedance.com",
        "person": "Zhang Yiming",
        "wiki": "Zhang_Yiming",
        "aliases": ["bytedance", "doubao", "tiktok ai"],
    },
    
    # === Social / Platform ===
    "twitter": {
        "domain": "x.com",
        "person": "Elon Musk",
        "wiki": "Elon_Musk",
        "aliases": ["twitter", "x.com", "x platform"],
    },
    "samsung": {
        "domain": "samsung.com",
        "person": "Jong-Hee Han",
        "wiki": "Samsung",
        "aliases": ["samsung", "samsung ai", "galaxy ai"],
    },
    "tesla": {
        "domain": "tesla.com",
        "person": "Elon Musk",
        "wiki": "Elon_Musk",
        "aliases": ["tesla", "tesla ai", "optimus", "fsd"],
    },
}


# ================================================================
# COMPANY DETECTION
# ================================================================

def detect_company(headline: str, description: str = "") -> dict | None:
    """
    Detect which company a news story is about from the headline/description.
    Returns company info dict or None if no match.
    """
    text = f"{headline} {description}".lower()
    
    best_match = None
    best_score = 0
    
    for company_key, data in COMPANY_DATABASE.items():
        for alias in data["aliases"]:
            # Use word boundary matching to avoid partial matches
            pattern = r'\b' + re.escape(alias.lower()) + r'\b'
            matches = re.findall(pattern, text)
            score = len(matches) * len(alias)  # Longer aliases score higher
            
            if score > best_score:
                best_score = score
                best_match = {
                    "key": company_key,
                    "domain": data["domain"],
                    "person": data["person"],
                    "wiki": data["wiki"],
                }
    
    if best_match:
        print(f"  🏢 Detected company: {best_match['key'].upper()} (CEO: {best_match['person']})")
    
    return best_match


# ================================================================
# LOGO FETCHER (Clearbit - Free, No Key Required)
# ================================================================

def fetch_company_logo(domain: str, output_dir: str = None) -> str | None:
    """
    Fetch a company logo using Clearbit's free Logo API.
    Returns path to saved logo PNG or None.
    """
    if not output_dir:
        output_dir = Path(__file__).parent.parent / "output"
    
    output_path = Path(output_dir) / f"logo_{domain.replace('.', '_')}.png"
    
    # Check cache
    if output_path.exists():
        print(f"  ✓ Logo cached: {output_path.name}")
        return str(output_path)
    
    try:
        # Clearbit Logo API (free, 128px PNG)
        url = f"https://logo.clearbit.com/{domain}?size=256"
        print(f"  📥 Fetching logo for {domain}...")
        
        response = safe_get(url, timeout=10)
        
        if response.status_code == 200 and len(response.content) > 500:
            img = Image.open(BytesIO(response.content))
            img = img.convert("RGBA")
            
            # Save
            output_path.parent.mkdir(parents=True, exist_ok=True)
            img.save(str(output_path), "PNG")
            print(f"  ✓ Logo saved: {output_path.name}")
            return str(output_path)
        else:
            print(f"  ⚠️ Logo not found for {domain}")
            return None
            
    except Exception as e:
        print(f"  ⚠️ Logo fetch error: {e}")
        return None


# ================================================================
# PERSONALITY PHOTO FETCHER (Wikipedia API - Free)
# ================================================================

def fetch_personality_photo(wiki_slug: str, person_name: str, output_dir: str = None) -> str | None:
    """
    Fetch a person's photo from Wikipedia.
    Returns path to saved photo or None.
    """
    if not output_dir:
        output_dir = Path(__file__).parent.parent / "output"
    
    safe_name = person_name.replace(" ", "_").lower()
    output_path = Path(output_dir) / f"person_{safe_name}.jpg"
    
    # Check cache
    if output_path.exists():
        print(f"  ✓ Photo cached: {output_path.name}")
        return str(output_path)
    
    try:
        # Wikipedia API - get page thumbnail
        api_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{wiki_slug}"
        print(f"  📥 Fetching photo of {person_name}...")
        
        response = safe_get(api_url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            thumbnail = data.get("thumbnail", {})
            img_url = thumbnail.get("source")
            
            if img_url:
                # Download the actual image
                img_response = safe_get(img_url, timeout=10)
                
                if img_response.status_code == 200:
                    img = Image.open(BytesIO(img_response.content))
                    img = img.convert("RGB")
                    
                    # Crop to square (center crop)
                    min_dim = min(img.width, img.height)
                    left = (img.width - min_dim) // 2
                    top = (img.height - min_dim) // 2
                    img = img.crop((left, top, left + min_dim, top + min_dim))
                    
                    # Resize to consistent size
                    img = img.resize((400, 400), Image.Resampling.LANCZOS)
                    
                    # Save
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    img.save(str(output_path), "JPEG", quality=95)
                    print(f"  ✓ Photo saved: {output_path.name}")
                    return str(output_path)
        
        print(f"  ⚠️ No photo found for {person_name}")
        return None
        
    except Exception as e:
        print(f"  ⚠️ Photo fetch error: {e}")
        return None


# ================================================================
# BRANDING OVERLAY (Composites logo + photo onto cover slide)
# ================================================================

def create_circular_photo(photo_path: str, size: int = 200) -> Image.Image:
    """Create a circular photo with a neon glow border."""
    photo = Image.open(photo_path).convert("RGBA")
    photo = photo.resize((size, size), Image.Resampling.LANCZOS)
    
    # Create circular mask
    mask = Image.new("L", (size, size), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.ellipse([0, 0, size, size], fill=255)
    
    # Apply mask
    circular = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    circular.paste(photo, (0, 0), mask)
    
    # Create glow ring
    border_size = size + 12
    border = Image.new("RGBA", (border_size, border_size), (0, 0, 0, 0))
    border_draw = ImageDraw.Draw(border)
    
    # Outer glow (neon cyan)
    border_draw.ellipse([0, 0, border_size, border_size], outline=(0, 255, 255, 200), width=4)
    
    # Paste photo centered on border
    offset = (border_size - size) // 2
    border.paste(circular, (offset, offset), circular)
    
    return border


def apply_company_branding(
    cover_img: Image.Image,
    logo_path: str = None,
    photo_path: str = None,
    person_name: str = None,
) -> Image.Image:
    """
    Overlay company logo and CEO photo onto the cover slide.
    
    Layout:
    - Logo: Top-left corner with padding (semi-transparent white bg)
    - Photo: Top-right corner as circular cutout with neon border + name label
    """
    img = cover_img.copy().convert("RGBA")
    
    padding = 40
    
    # --- LOGO (Top-Left) ---
    if logo_path and Path(logo_path).exists():
        try:
            logo = Image.open(logo_path).convert("RGBA")
            
            # Resize logo to fit nicely (max 120px height)
            max_logo_h = 100
            ratio = max_logo_h / logo.height
            new_w = int(logo.width * ratio)
            if new_w > 200:  # Also limit width
                ratio = 200 / logo.width
                new_w = 200
                max_logo_h = int(logo.height * ratio)
            logo = logo.resize((new_w, max_logo_h), Image.Resampling.LANCZOS)
            
            # Create a semi-transparent dark background behind the logo
            bg_pad = 15
            logo_bg = Image.new("RGBA", (new_w + bg_pad * 2, max_logo_h + bg_pad * 2), (0, 0, 0, 160))
            
            # Round corners on the background
            bg_draw = ImageDraw.Draw(logo_bg)
            
            # Paste logo onto dark bg
            logo_bg.paste(logo, (bg_pad, bg_pad), logo)
            
            # Place on cover
            img.paste(logo_bg, (padding, padding), logo_bg)
            print(f"  ✓ Logo overlaid on cover")
        except Exception as e:
            print(f"  ⚠️ Logo overlay error: {e}")
    
    # --- PERSONALITY PHOTO (Top-Right) ---
    if photo_path and Path(photo_path).exists():
        try:
            circular_photo = create_circular_photo(photo_path, size=180)
            
            # Position: top-right with padding
            x = INSTAGRAM_SIZE[0] - circular_photo.width - padding
            y = padding
            
            img.paste(circular_photo, (x, y), circular_photo)
            
            # Add name label below photo
            if person_name:
                from PIL import ImageFont
                try:
                    name_font = ImageFont.truetype("segoeui.ttf", 22)
                except:
                    try:
                        name_font = ImageFont.truetype("arial.ttf", 22)
                    except:
                        name_font = ImageFont.load_default()
                
                draw = ImageDraw.Draw(img)
                
                # Center name under photo
                bbox = draw.textbbox((0, 0), person_name, font=name_font)
                text_w = bbox[2] - bbox[0]
                name_x = x + (circular_photo.width - text_w) // 2
                name_y = y + circular_photo.height + 5
                
                # Dark bg behind text
                draw.rectangle(
                    [name_x - 5, name_y - 2, name_x + text_w + 5, name_y + 25],
                    fill=(0, 0, 0, 180)
                )
                draw.text((name_x, name_y), person_name, fill=(255, 255, 255), font=name_font)
            
            print(f"  ✓ CEO photo overlaid on cover")
        except Exception as e:
            print(f"  ⚠️ Photo overlay error: {e}")
    
    return img.convert("RGB")


# ================================================================
# MAIN UTILITY: Get All Branding Assets
# ================================================================

def get_company_branding(headline: str, description: str = "", output_dir: str = None) -> dict:
    """
    One-call function: detect company → fetch logo + photo → return paths.
    
    Returns:
        dict with keys: company, logo_path, photo_path, person_name
        or empty dict if no company detected
    """
    company = detect_company(headline, description)
    
    if not company:
        return {}
    
    # Create output dir for branding assets
    if not output_dir:
        output_dir = str(Path(__file__).parent.parent / "output" / "branding")
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    logo_path = fetch_company_logo(company["domain"], output_dir)
    photo_path = fetch_personality_photo(company["wiki"], company["person"], output_dir)
    
    return {
        "company": company["key"],
        "logo_path": logo_path,
        "photo_path": photo_path,
        "person_name": company["person"],
    }


# ================================================================
# TEST
# ================================================================

if __name__ == "__main__":
    # Test detection
    test_headlines = [
        "OpenAI Just Released GPT-5 — And It Changes Everything",
        "NVIDIA's New Blackwell GPU Destroys All Benchmarks",  
        "Meta Releases Llama 4 as Open Source",
        "Just finished building this bad boy",  # No company
        "GLM-5 Officially Released by Zhipu AI",
        "DeepSeek R1 Beats GPT-4 on Every Benchmark",
    ]
    
    for h in test_headlines:
        print(f"\n--- {h[:50]}... ---")
        result = detect_company(h)
        if result:
            print(f"  Company: {result['key']}, Person: {result['person']}")
        else:
            print("  No company detected")
