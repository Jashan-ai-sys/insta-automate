import json
import os
import sys
from pathlib import Path
from google import genai
from google.genai import types
from dotenv import load_dotenv

# Fix Windows console encoding
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except:
        pass

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

def generate_30_day_calendar(output_file: str = "content_calendar.json") -> bool:
    """Generates a 30-day continuous lifestyle story for a viral AI influencer."""
    if not client:
        print("Error: GEMINI_API_KEY not set.")
        return False

    print("📅 Generating 30-day Viral Influencer Content Calendar...")
    
    prompt = """You are the master content strategist for a highly viral, stunning 28-year-old Instagram model/baddie. 
Your goal is to write a 30-day continuous life story for her Instagram feed. 
Her aesthetic is highly attractive, glamorous, flirty, and "thirst trap" style (but strictly within Instagram's SFW guidelines).

Create exactly 15 entries as a JSON array. Each entry must have:
- "day": The day number (1 to 15)
- "scenario": A highly descriptive, visual scene of what she is doing and wearing. Make it extremely glamorous, fashionable, and attractive. Example: "wearing a sleek red evening gown getting out of a sports car", "relaxing by the pool in a stylish summer resort outfit with a cocktail", "glowing after a gym session in form-fitting athletic wear". 
  WARNING: DO NOT use words like "lingerie", "barely-there", "tiny bikini", "seductive", "provocative", or anything that could trigger AI image safety filters (no nudity/erotic content). Keep the outfits stylish, form-fitting, and elegant. The story should flow logically from day to day.
- "caption": A flirty, teasing, short caption in the first person. Do NOT use double quotes inside the caption string. Example: Felt cute, might delete later... thoughts? 😉
- "tags": A string of 20 highly viral Instagram modeling hashtags without commas (e.g., "#baddie #modelshoot #explorepage #fitnessgirl").

CRITICAL: Return ONLY valid JSON array format. No markdown blocks. Ensure all strings are properly escaped.
"""

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.8,
                max_output_tokens=8000,
                response_mime_type="application/json"
            )
        )
        
        content = response.text.strip()
        
        # Validate it's JSON
        data = json.loads(content)
        
        if not isinstance(data, list) or len(data) == 0:
            raise ValueError("Returned JSON is not a valid list.")
            
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
            
        print(f"✅ Successfully generated {len(data)} days of content and saved to {output_file}")
        return True
        
    except Exception as e:
        print(f"❌ Error generating calendar: {e}")
        return False

if __name__ == "__main__":
    generate_30_day_calendar()
