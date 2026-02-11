"""
Instagram Carousel Generator
Creates image carousel posts for Instagram (Evolving.ai style).

Format:
- Slide 1: Cover image with bold headline
- Slides 2-N: Text content slides
- Optional: Embedded screenshots/social proof
"""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from datetime import datetime
import textwrap
import requests
from io import BytesIO
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import OUTPUT_DIR, FONTS_DIR

# Instagram dimensions
INSTAGRAM_SIZE = (1080, 1350)  # 4:5 aspect ratio (optimal for feed)
INSTAGRAM_SQUARE = (1080, 1080)  # 1:1 square

# Color schemes
COLORS = {
    "dark": {
        "bg": (15, 15, 20),
        "text": (255, 255, 255),
        "accent": (255, 225, 53),  # Yellow highlight
        "subtitle": (180, 180, 180),
    },
    "light": {
        "bg": (255, 255, 255),
        "text": (20, 20, 20),
        "accent": (255, 100, 100),
        "subtitle": (100, 100, 100),
    }
}


def get_font(name: str = "bold", size: int = 60):
    """Get a font, falling back to default if custom font not found."""
    # Try to use custom fonts first
    custom_fonts = {
        "bold": FONTS_DIR / "Montserrat-Bold.ttf",
        "regular": FONTS_DIR / "Montserrat-Regular.ttf",
        "black": FONTS_DIR / "Montserrat-Black.ttf",
    }
    
    font_path = custom_fonts.get(name)
    
    if font_path and font_path.exists():
        return ImageFont.truetype(str(font_path), size)
    
    # Try system fonts (Windows priority)
    try:
        if name == "bold":
            return ImageFont.truetype("segoeui.ttf", size) # Segoe UI Bold isn't standard file, usually segoeui.ttf is regular
        elif name == "black":
             return ImageFont.truetype("impact.ttf", size)
        else:
            return ImageFont.truetype("segoeui.ttf", size)
    except:
        try:
            return ImageFont.truetype("arial.ttf", size)
        except:
            return ImageFont.load_default()


def create_gradient(width, height, start_color, end_color):
    """Create a vertical gradient image."""
    base = Image.new('RGB', (width, height), start_color)
    top = Image.new('RGB', (width, height), end_color)
    mask = Image.new('L', (width, height))
    mask_data = []
    
    for y in range(height):
        # Linear gradient
        mask_data.extend([int(255 * (y / height))] * width)
        
    mask.putdata(mask_data)
    base.paste(top, (0, 0), mask)
    return base


def draw_glass_card(img, x, y, w, h, opacity=200):
    """Draw a semi-transparent 'glass' rounded rectangle."""
    overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    # White glass with low opacity
    draw.rounded_rectangle(
        [x, y, x + w, y + h],
        radius=30,
        fill=(30, 30, 40, opacity),
        outline=(100, 100, 120, 100),
        width=2
    )
    
    img.paste(Image.alpha_composite(img.convert('RGBA'), overlay), (0, 0))
    return img.convert('RGB')


def create_cover_slide(
    headline: str,
    brand_name: str = "AI NEWS",
    subtitle: str = None,
    bg_image_path: str = None,
    theme: str = "dark"
) -> Image.Image:
    """
    Create the cover slide with headline.
    
    Args:
        headline: Main headline text
        brand_name: Brand/channel name at top
        subtitle: Optional subtitle below headline
        bg_image_path: Optional background image
        theme: Color theme ("dark" or "light")
    
    Returns:
        PIL Image object
    """
    colors = COLORS[theme]
    
    img = Image.new("RGB", INSTAGRAM_SIZE, colors["bg"])
    draw = ImageDraw.Draw(img)
    
    # 1. Background (Full Bleed)
    if bg_image_path and Path(bg_image_path).exists():
        try:
            bg = Image.open(bg_image_path)
            # Resize with cropping to fill 4:5 aspect ratio
            bg_ratio = bg.width / bg.height
            target_ratio = INSTAGRAM_SIZE[0] / INSTAGRAM_SIZE[1]
            
            if bg_ratio > target_ratio:
                # Image is wider, crop transparency
                new_width = int(bg.height * target_ratio)
                left = (bg.width - new_width) // 2
                bg = bg.crop((left, 0, left + new_width, bg.height))
            else:
                # Image is taller/same, crop top/bottom
                new_height = int(bg.width / target_ratio)
                top = (bg.height - new_height) // 2
                bg = bg.crop((0, top, bg.width, top + new_height))
                
            bg = bg.resize(INSTAGRAM_SIZE, Image.Resampling.LANCZOS)
            img = bg.convert("RGB")
            draw = ImageDraw.Draw(img)
        except Exception as e:
            print(f"Warning: Could not load background image: {e}")
            # Fallback to gradient
            img = create_gradient(INSTAGRAM_SIZE[0], INSTAGRAM_SIZE[1], colors["bg"], (30,30,40))
            draw = ImageDraw.Draw(img)
    else:
        # Fallback gradient
        img = create_gradient(INSTAGRAM_SIZE[0], INSTAGRAM_SIZE[1], colors["bg"], (30,30,40))
        draw = ImageDraw.Draw(img)

    # === NEW VISUAL STYLE (EVOLVING AI) ===
    
    # 2. Bottom Bar (Solid Black, Lower 30%)
    # 30% of 1350 is 405 pixels. Let's make it 35% for safety.
    bar_height = int(INSTAGRAM_SIZE[1] * 0.35)
    bar_y = INSTAGRAM_SIZE[1] - bar_height
    
    # Draw solid black rectangle
    draw.rectangle(
        [(0, bar_y), (INSTAGRAM_SIZE[0], INSTAGRAM_SIZE[1])],
        fill=(0, 0, 0)
    )
    
    # 3. Neon Accent Line (Cyan)
    # A thin line separating the image from the black bar
    accent_color = (0, 255, 255) # Neon Cyan
    draw.rectangle(
        [(0, bar_y), (INSTAGRAM_SIZE[0], bar_y + 8)],
        fill=accent_color
    )
    
    # 4. Headline (Extra Bold Sans-Serif)
    try:
        headline_font = ImageFont.truetype("impact.ttf", 65)
    except:
        try:
            headline_font = ImageFont.truetype("arialbd.ttf", 60)
        except:
            headline_font = get_font("black", 60)
    
    headline = headline.upper()
    wrapped = textwrap.wrap(headline, width=25)
    
    # Calculate text height to position it
    line_height = 70
    total_text_height = len(wrapped) * line_height
    
    # Text starts inside the black bar, with padding from top of bar
    # Center vertically in the bar if possible, or fixed padding
    # Bar height is ~472px. Max text height (4 lines) is ~380px.
    # Fixed padding of 40px gives room.
    text_start_y = bar_y + 40
    
    for i, line in enumerate(wrapped):
        bbox = draw.textbbox((0, 0), line, font=headline_font)
        text_w = bbox[2] - bbox[0]
        x_text = (INSTAGRAM_SIZE[0] - text_w) / 2
        
        # White Text
        draw.text((x_text, text_start_y + (i * line_height)), line, fill=(255, 255, 255), font=headline_font)

    
    return img
        


def create_text_slide(
    title: str,
    body: str,
    slide_number: int = 1,
    total_slides: int = 5,
    theme: str = "dark",
    bg_image_path: str = None
) -> Image.Image:
    colors = COLORS[theme]
    
    # 1. Background (Image with overlay OR Gradient)
    if bg_image_path and Path(bg_image_path).exists():
        try:
            bg = Image.open(bg_image_path)
            bg = bg.resize(INSTAGRAM_SIZE, Image.Resampling.LANCZOS)
            # Heavy dark overlay for readability
            overlay = Image.new("RGBA", INSTAGRAM_SIZE, (0, 0, 0, 220)) 
            bg = bg.convert("RGBA")
            bg = Image.alpha_composite(bg, overlay)
            img = bg.convert("RGB")
            draw = ImageDraw.Draw(img)
        except:
            img = create_gradient(INSTAGRAM_SIZE[0], INSTAGRAM_SIZE[1], (10, 15, 25), (5, 5, 10))
            draw = ImageDraw.Draw(img)
    else:
        img = create_gradient(INSTAGRAM_SIZE[0], INSTAGRAM_SIZE[1], (10, 15, 25), (5, 5, 10))
        draw = ImageDraw.Draw(img)
    
    # 2. Subtle visual element (Network grid or abstract line)
    # Add a faint accent line at top
    draw.line([(0, 0), (INSTAGRAM_SIZE[0], 0)], fill=colors["accent"], width=20)
    
    # 3. Slide Counter (minimalist, top right)
    counter_text = f"{slide_number}/{total_slides}"
    counter_font = get_font("bold", 32)
    draw.text((INSTAGRAM_SIZE[0] - 50, 50), counter_text, fill=(150, 150, 150), anchor="rt", font=counter_font)

    # 4. Title (Top, Bold, Heavy)
    title_font = get_font("black", 55)
    wrapped_title = textwrap.wrap(title.upper(), width=22)
    
    y = 200
    for line in wrapped_title:
        # Shadow
        draw.text((54, y+4), line, fill=(0,0,0), font=title_font)
        # Text (Accent Color for Title to pop)
        draw.text((50, y), line, fill=colors["accent"], font=title_font)
        y += 65
    
    # 5. Body Text (Clean sans-serif)
    body_font = get_font("regular", 36)
    wrapped_body = textwrap.wrap(body, width=38)
    
    y += 50
    
    for line in wrapped_body:
        # Slight shadow for readability
        draw.text((52, y+2), line, fill=(0,0,0,150), font=body_font)
        draw.text((50, y), line, fill=colors["text"], font=body_font)
        y += 65
        
    # 6. Bottom Branding
    brand_font = get_font("bold", 24)
    draw.text((INSTAGRAM_SIZE[0]/2, INSTAGRAM_SIZE[1] - 50), "EVOLVING AI", fill=(100, 100, 100), anchor="ms", font=brand_font)

    return img


def create_image_slide(
    image_path: str,
    caption: str = None,
    slide_number: int = 1,
    total_slides: int = 5,
    theme: str = "dark"
) -> Image.Image:
    """
    Create a slide containing an image (e.g., tweet screenshot).
    
    Args:
        image_path: Path to image to embed
        caption: Optional caption below image
        slide_number: Current slide number
        total_slides: Total slides
        theme: Color theme
    
    Returns:
        PIL Image object
    """
    colors = COLORS[theme]
    
    # Gradient BG
    img = create_gradient(INSTAGRAM_SIZE[0], INSTAGRAM_SIZE[1], (10, 10, 15), (5, 5, 5))
    draw = ImageDraw.Draw(img)
    
    # Load and resize image to fit with cinematic border
    if Path(image_path).exists():
        try:
            embed = Image.open(image_path)
            
            # Target width (full width minus padding)
            target_w = INSTAGRAM_SIZE[0] - 100
            scale = target_w / embed.width
            new_h = int(embed.height * scale)
            
            # Ensure it fits height-wise too
            if new_h > INSTAGRAM_SIZE[1] - 400:
                scale = (INSTAGRAM_SIZE[1] - 400) / embed.height
                new_h = int(embed.height * scale)
                target_w = int(embed.width * scale)
                
            embed = embed.resize((target_w, new_h), Image.Resampling.LANCZOS)
            
            # Center image
            x = (INSTAGRAM_SIZE[0] - target_w) // 2
            y = (INSTAGRAM_SIZE[1] - new_h) // 2 - 50
            
            # Simple border
            draw.rectangle([x-5, y-5, x+target_w+5, y+new_h+5], outline=colors["accent"], width=2)
            img.paste(embed, (x, y))
            
        except Exception as e:
            print(f"Error loading embed image: {e}")
    
    # Minimalist caption (bottom)
    if caption:
        caption_font = get_font("bold", 32)
        wrapped = textwrap.wrap(caption, width=50)
        y_text = y + new_h + 40
        
        for line in wrapped:
            draw.text((INSTAGRAM_SIZE[0]/2, y_text), line, fill=colors["subtitle"], anchor="mm", font=caption_font)
            y_text += 40

    # Slide counter
    counter_text = f"{slide_number}/{total_slides}"
    counter_font = get_font("bold", 32)
    draw.text((INSTAGRAM_SIZE[0] - 50, 50), counter_text, fill=(100, 100, 120), anchor="rt", font=counter_font)
            
    return img


def generate_carousel(
    news: dict,
    content_points: list,
    output_dir: str = None,
    theme: str = "dark",
    bg_image_path: str = None,
    social_proof_path: str = None,
    branding_data: dict = None
) -> list:
    """
    Generate a complete Instagram carousel.
    
    Args:
        news: Dict with 'title', 'description', 'source'
        content_points: List of content points/paragraphs
        output_dir: Directory to save images
        theme: Color theme
        bg_image_path: Optional background for cover
        social_proof_path: Optional path to tweet screenshot/image
        branding_data: Optional dict with logo_path, photo_path, person_name
    
    Returns:
        list: Paths to generated images
    """
    if not output_dir:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = OUTPUT_DIR / f"carousel_{timestamp}"
    
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    generated_files = []
    
    # Calculate total slides
    total_slides = 1 + len(content_points) # Cover + content
    if social_proof_path:
        total_slides += 1
        
    print(f"Generating {total_slides} carousel slides...")
    
    # Slide 1: Cover
    print("  Creating cover slide...")
    cover = create_cover_slide(
        headline=news["title"],
        brand_name="AI NEWS",
        subtitle="Swipe for details →",
        bg_image_path=bg_image_path,
        theme=theme
    )
    
    # Apply company branding (logo + CEO photo) if available
    if branding_data:
        try:
            from modules.company_branding import apply_company_branding
            cover = apply_company_branding(
                cover_img=cover,
                logo_path=branding_data.get("logo_path"),
                photo_path=branding_data.get("photo_path"),
                person_name=branding_data.get("person_name"),
            )
        except Exception as e:
            print(f"  ⚠️ Branding overlay failed: {e}")
    
    cover_path = output_dir / "slide_01_cover.jpg"
    cover.save(str(cover_path), "JPEG", quality=95)
    generated_files.append(str(cover_path))
    
    current_slide = 2
    
    # Slide 2: Social Proof (if available)
    if social_proof_path and Path(social_proof_path).exists():
        print("  Creating social proof slide...")
        sp_slide = create_image_slide(
            image_path=social_proof_path,
            caption=f"Source: {news['source']}",
            slide_number=current_slide,
            total_slides=total_slides,
            theme=theme
        )
        sp_path = output_dir / f"slide_{current_slide:02d}_proof.jpg"
        sp_slide.save(str(sp_path), "JPEG", quality=95)
        generated_files.append(str(sp_path))
        current_slide += 1
    
    # Content slides
    for i, point in enumerate(content_points, start=0):
        print(f"  Creating content slide {current_slide}/{total_slides}...")
        
        # Split point into title and body if it has a colon
        if ":" in point:
            title, body = point.split(":", 1)
            title = title.strip()
            body = body.strip()
        else:
            title = f"Key Point #{i+1}"
            body = point
        
        slide = create_text_slide(
            title=title,
            body=body,
            slide_number=current_slide,
            total_slides=total_slides,
            theme=theme,
            bg_image_path=bg_image_path
        )
        
        slide_path = output_dir / f"slide_{current_slide:02d}_content.jpg"
        slide.save(str(slide_path), "JPEG", quality=95)
        generated_files.append(str(slide_path))
        current_slide += 1
    
    print(f"✓ Carousel saved to: {output_dir}")
    return generated_files


def generate_caption(news: dict, hashtags: list = None) -> str:
    """
    Generate Instagram caption for the carousel.
    
    Args:
        news: News dict with title, description
        hashtags: List of hashtags to include
    
    Returns:
        str: Instagram caption
    """
    default_hashtags = [
        "#AI", "#ArtificialIntelligence", "#TechNews",
        "#MachineLearning", "#Innovation", "#Tech2026"
    ]
    
    hashtags = hashtags or default_hashtags
    
    caption = f"🤖 {news['title']}\n\n"
    caption += f"{news['description']}\n\n"
    caption += "👉 Swipe to learn more!\n\n"
    caption += " ".join(hashtags)
    
    return caption


if __name__ == "__main__":
    # Test carousel generation
    test_news = {
        "title": "Anthropic Just Released Claude Opus 4.6",
        "description": "A new flagship model with bigger context and stronger reasoning.",
        "source": "Tech News"
    }
    
    test_points = [
        "1 Million Token Context: The new Opus 4.6 can handle about 3,000 pages of text in a single session.",
        "Agent Teams: Claude can now break large goals into smaller subtasks and work through them in parallel.",
        "Production Ready: Already being integrated into GitHub Copilot and Google Cloud Vertex AI.",
        "Better Reasoning: Plans smarter, runs longer tasks, and catches its own mistakes."
    ]
    
    try:
        files = generate_carousel(test_news, test_points)
        print(f"\nGenerated {len(files)} slides:")
        for f in files:
            print(f"  - {f}")
    except Exception as e:
        print(f"Error: {e}")
