"""
Configuration settings for the AI Video Automation System.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# === API KEYS ===
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")
UNSPLASH_ACCESS_KEY = os.getenv("UNSPLASH_ACCESS_KEY", "")
GEMINI_IMAGE_API_KEY = os.getenv("GEMINI_IMAGE_API_KEY", "")
FREEPIK_API_KEY = os.getenv("FREEPIK_API_KEY", "")

# === INSTAGRAM CREDENTIALS ===
INSTAGRAM_USERNAME = os.getenv("INSTAGRAM_USERNAME", "")
INSTAGRAM_PASSWORD = os.getenv("INSTAGRAM_PASSWORD", "")

# === BROWSER AUTOMATION ===
CHROME_USER_DATA = os.getenv(
    "CHROME_USER_DATA", 
    str(Path.home() / "AppData" / "Local" / "Google" / "Chrome" / "User Data")
)

# === PATHS ===
BASE_DIR = Path(__file__).parent.parent
ASSETS_DIR = BASE_DIR / "assets"
AVATARS_DIR = ASSETS_DIR / "avatars"
FONTS_DIR = ASSETS_DIR / "fonts"
MUSIC_DIR = ASSETS_DIR / "music"
OUTPUT_DIR = BASE_DIR / "output"

# Create directories if they don't exist
for dir_path in [ASSETS_DIR, AVATARS_DIR, FONTS_DIR, MUSIC_DIR, OUTPUT_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# === VIDEO SETTINGS ===
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 30
VIDEO_DURATION = int(os.getenv("VIDEO_DURATION", 45))  # Target duration in seconds

# === CAPTION STYLE (Evolving AI Style) ===
CAPTION_STYLE = {
    "font": str(FONTS_DIR / "Montserrat-Bold.ttf"),
    "font_size": 70,
    "color": "white",
    "highlight_color": os.getenv("CAPTION_HIGHLIGHT_COLOR", "#FFE135"),  # Neon yellow
    "stroke_color": "black",
    "stroke_width": 3,
    "position": ("center", 0.5),  # Center of screen
    "words_per_caption": 3,  # Words shown at once
}

# === BARK TTS SETTINGS ===
BARK_SETTINGS = {
    "voice_preset": "v2/en_speaker_6",  # Clear male voice
    "use_small_models": True,  # For 8GB VRAM
}

# === SCRIPT GENERATION (GitHub Models) ===
SCRIPT_SETTINGS = {
    "model": "gpt-4o",  # Available on GitHub Models
    "max_tokens": 500,
    "temperature": 0.8,
}

# === REDDIT SETTINGS ===
REDDIT_SETTINGS = {
    "subreddits": [
        "AI_Agents",
        "Build_AI_Agents", 
        "Agent_AI",
        "ArtificialInteligence",
        "LocalLLaMA",
        "Singularity"
    ],
    "keywords": [
        "Agentic AI", 
        "AI Worker", 
        "OpenAI Frontier", 
        "Cisco AgenticOps", 
        "SwitchBot", 
        "Moltbook",
        "Claude",
        "Anthropic",
        "NVIDIA",
        "Blackwell"
    ],
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# === NEWS API SETTINGS ===
NEWS_SETTINGS = {
    "default_topic": "artificial intelligence",
    "language": "en",
    "sort_by": "publishedAt",
    "page_size": 5,
}

# === BACKGROUND MUSIC ===
MUSIC_VOLUME = 0.12  # 12% volume for background music
