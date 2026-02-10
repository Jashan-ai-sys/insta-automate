
from modules.poster import post_carousel_to_instagram
import os
from pathlib import Path

# Path to the last generated carousel
output_dir = Path(r"c:\Users\WIN11\insta_automate\output\carousel_20260211_002352")

image_paths = [
    str(output_dir / "slide_01_cover.jpg"),
    str(output_dir / "slide_02_content.jpg")
]

# Read caption
with open(output_dir / "caption.txt", "r", encoding="utf-8") as f:
    caption = f.read()

print("Testing Instagram Upload (Selenium)...")
success = post_carousel_to_instagram(image_paths, caption, close_browser=False)

if success:
    print("✅ Upload Test Passed!")
else:
    print("❌ Upload Test Failed.")

import time
print("Keeping browser open for 300s for debugging...")
time.sleep(300)
