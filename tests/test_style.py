
from modules.carousel_generator import create_cover_slide
from PIL import Image

print("Generating test cover slide...")
img = create_cover_slide(
    headline="ANTHROPIC JUST RELEASED OPUS 4.6, ITS SMARTEST CLAUDE MODEL YET",
    brand_name="EVOLVING AI",
    bg_image_path=r"c:\Users\WIN11\insta_automate\output\carousel_20260211_001008\background.jpg"
)

img.save("test_style_cover.jpg")
print("✅ Saved test_style_cover.jpg")
