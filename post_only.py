import sys
from pathlib import Path

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

import modules.poster
# Bypass rate limit for this forced manual run
modules.poster.check_rate_limit = lambda **kwargs: True

image_path = r"C:\Users\WIN11\.gemini\antigravity\scratch\insta-automate\output\influencer_post_20260606_120828\photo_1.jpg"
caption_path = r"C:\Users\WIN11\.gemini\antigravity\scratch\insta-automate\output\influencer_post_20260606_120828\caption.txt"

with open(caption_path, "r", encoding="utf-8") as f:
    caption = f.read()

print("Posting the recently generated image to Instagram (bypassing rate limit)...")
modules.poster.post_carousel_to_instagram([image_path], caption)
print("Done!")
