# Zero-Cost AI Video Automation System

Automated Instagram Reels & YouTube Shorts generator using 100% free tools.
Replicates the "Evolving AI" Instagram style.

## Features
- 🔍 Auto-fetch trending AI news (NewsAPI)
- ✍️ Generate viral scripts (OpenAI API)
- 🎙️ Text-to-speech (Bark TTS)
- 🎭 AI avatar animation (LivePortrait)
- 📝 Word-by-word captions (Whisper + MoviePy)
- 📱 Auto-post to Instagram (Selenium)

## Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Install Bark TTS
```bash
pip install git+https://github.com/suno-ai/bark.git
```

### 3. Setup LivePortrait
```bash
git clone https://github.com/KwaiVGI/LivePortrait.git
cd LivePortrait
pip install -r requirements.txt
```

### 4. Configure API Keys
Copy `.env.example` to `.env` and fill in your keys:
```
OPENAI_API_KEY=your_key_here
NEWS_API_KEY=your_key_here
```

## Usage

```bash
# Generate a video about AI news
python main.py --topic "artificial intelligence"

# Generate and auto-post
python main.py --topic "AI tools" --post
```

## Project Structure
```
insta_automate/
├── config/settings.py      # Configuration
├── modules/
│   ├── researcher.py       # News fetching
│   ├── script_writer.py    # AI script generation
│   ├── voice_generator.py  # Bark TTS
│   ├── avatar_animator.py  # LivePortrait
│   ├── video_assembler.py  # MoviePy editing
│   └── poster.py           # Selenium upload
├── assets/                 # Fonts, avatars, music
├── output/                 # Generated videos
└── main.py                 # Main pipeline
```
