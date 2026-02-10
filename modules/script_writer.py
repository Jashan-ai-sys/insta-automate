"""
Script Writer Module
Generates viral short-form video scripts using Google Gemini 2.0 Flash.
"""
from google import genai
from google.genai import types
import os
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import SCRIPT_SETTINGS, VIDEO_DURATION

# Initialize Gemini client
# Requires GEMINI_API_KEY env var
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

MODEL_NAME = "gemini-2.5-flash"


VIRAL_SCRIPT_PROMPT = """You are an expert short-form video scriptwriter who creates viral content for Instagram Reels and YouTube Shorts.

Your style matches "Evolving AI" - punchy, engaging, and informative.

STRUCTURE (for a {duration}-second video):
1. HOOK (0-3 seconds): Start with a scroll-stopping statement. Use patterns like:
   - "This AI just made [X] completely free..."
   - "Stop using [old tool] for this..."
   - "OpenAI doesn't want you to know this..."
   - "[Big company] just dropped something insane..."

2. BODY (4-{body_end} seconds): Deliver 3-5 rapid-fire points:
   - Each point should be one short sentence
   - Use simple language (8th grade reading level)
   - Include specific numbers/facts when possible
   - Build excitement progressively

3. CTA ({cta_start}-{duration} seconds): End with engagement bait:
   - "Comment 'AI' for the full list"
   - "Follow for more AI updates"
   - "Link in bio for the free tool"

RULES:
- No emojis in the script (they don't work in TTS)
- Write exactly what should be spoken
- Keep sentences SHORT (max 15 words each)
- Total word count: approximately {word_count} words
- Sound excited but natural, not robotic

NEWS TO COVER:
Title: {title}
Description: {description}
Source: {source}

Write ONLY the script text, no headers or labels. Start immediately with the hook."""


def generate_script(
    news_article: dict,
    duration: int = None,
    custom_prompt: str = None
) -> str:
    """
    Generate a viral short-form video script from a news article.
    """
    if not client:
        raise ValueError("GEMINI_API_KEY not set in .env file")
    
    duration = duration or VIDEO_DURATION
    
    # Calculate timing based on duration
    body_end = duration - 8
    cta_start = duration - 7
    word_count = int(duration * 2.5)  # ~150 words per minute = 2.5 words/sec
    
    prompt = (custom_prompt or VIRAL_SCRIPT_PROMPT).format(
        duration=duration,
        body_end=body_end,
        cta_start=cta_start,
        word_count=word_count,
        title=news_article.get("title", ""),
        description=news_article.get("description", ""),
        source=news_article.get("source", "Unknown"),
    )
    
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=f"You are a viral content scriptwriter for AI/tech Instagram Reels.\n\n{prompt}",
        config=types.GenerateContentConfig(
            candidate_count=1,
            max_output_tokens=1000,
            temperature=0.7,
        )
    )
    
    script = response.text.strip()
    
    # Clean up any unwanted formatting
    script = script.replace("**", "")
    script = script.replace("*", "")
    script = script.replace("#", "")
    
    return script


def estimate_duration(script: str) -> float:
    """Estimate the spoken duration of a script."""
    word_count = len(script.split())
    # Average speaking rate: ~150 words per minute = 2.5 words/sec
    return word_count / 2.5


CAROUSEL_PROMPT = """You are an expert content writer for Instagram carousel posts about AI and technology news.

Create content for a carousel post (5-6 slides) based on this news:

Title: {title}
Description: {description}
Source: {source}
Category: {category}

HEADLINE RULES (CRITICAL):
- The headline MUST be in UPPERCASE.
- It MUST follow this specific pattern if it's a launch/release news:
  "[COMPANY] JUST RELEASED [PRODUCT], [KEY BENEFIT/CLAIM]. HERE ARE [X] NEW USE CASES"
- Examples:
  - "ANTHROPIC JUST RELEASED OPUS 4.6, ITS SMARTEST CLAUDE MODEL YET. HERE ARE POWERFUL NEW USE CASES"
  - "NVIDIA JUST DROPPED BLACKWELL, THE WORLD'S FASTEST AI CHIP. HERE IS WHY IT MATTERS"
  - "OPENAI JUST RELEASED SORA, GENERATING REALISTIC VIDEO FROM TEXT. HERE IS WHAT YOU NEED TO KNOW"

TONE GUIDELINES:
- "God Mode Tools": Maximum hype. use phrases like "Game Changer", "Insane", "Impossible".
- "Model Wars": Competitive and comparative. Use "GPT Killer?", "New King?", "Better than X".
- "Big Tech Drama": Urgent and serious. Use "Breaking", "Lawsuit", "Banned", "Official".
- "Hardware & Chips": Focus on power and speed. Use "Fastest", "Monster Chip", "NVIDIA Dominates".
- "AI Breakthrough": Educational and inspiring.

REQUIREMENTS:
1. HEADLINE: Follow the strict UPPERCASE format above.
2. POINTS: Break down the news into 4-5 key points/use cases/facts.
3. Each point should be punchy and standalone (2-3 sentences).
4. Use simple language (8th grade reading level).
5. Include specific facts/numbers/benchmarks.

OUTPUT FORMAT (exactly this structure):
HEADLINE: [YOUR UPPERCASE HEADLINE HERE]
POINT1: [First key point]
POINT2: [Second key point]
POINT3: [Third key point]
POINT4: [Fourth key point]
POINT5: [Fifth key point - optional summary/CTA]
"""


def generate_carousel_content(news_article: dict) -> dict:
    """
    Generate content for an Instagram carousel post.
    """
    if not client:
        raise ValueError("GEMINI_API_KEY not set in .env file")
    
    prompt = CAROUSEL_PROMPT.format(
        title=news_article.get("title", ""),
        description=news_article.get("description", ""),
        source=news_article.get("source", "Unknown"),
        category=news_article.get("category", "General AI")
    )
    
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=f"You are a viral content writer for AI/tech Instagram carousel posts.\n\n{prompt}",
        config=types.GenerateContentConfig(
            candidate_count=1,
            max_output_tokens=1000,
            temperature=0.7,
        )
    )
    
    content = response.text.strip()
    
    # Parse the response
    headline = ""
    points = []
    
    for line in content.split("\n"):
        line = line.strip()
        if not line:
            continue
        
        if line.upper().startswith("HEADLINE:"):
            headline = line.split(":", 1)[1].strip()
        elif line.upper().startswith("POINT"):
            point_text = line.split(":", 1)[1].strip() if ":" in line else line
            points.append(point_text)
    
    # Fallback if parsing fails
    if not headline:
        headline = news_article.get("title", "AI News Update")
    
    if not points:
        points = [news_article.get("description", "Check out this AI update!")]
    
    return {
        "headline": headline,
        "points": points
    }


def generate_editorial_caption(news_article: dict, content_points: list = None) -> str:
    """
    Generate a detailed, editorial-style Instagram caption.
    """
    if not client:
        # Fallback if no key
        return f"🤖 {news_article.get('title')}\n\n{news_article.get('description')}\n\n#AI #TechNews"

    points_str = "\n".join(content_points) if content_points else ""
    
    prompt = f"""Write a detailed, editorial-style Instagram caption for this news story:
Title: {news_article.get("title")}
Description: {news_article.get("description")}
Key Points:
{points_str}

STYLE GUIDELINES (Evolving AI Style):
1. OPENING: Start with 2 relevant emojis followed by a ONE-sentence hook that summarizes the biggest impact.
2. BODY: Write 3-4 short paragraphs (2-3 sentences max each).
   - Paragraph 1: Explain EXACTLY what happened (The News).
   - Paragraph 2: Explain HOW it works or specific details.
   - Paragraph 3: Explain WHY it matters or the bigger picture implication.
3. TONE: Informative, journalistic, high-signal, zero fluff. No "In a groundbreaking move..." cliches.
4. ENGAGEMENT: Add a line "What are your thoughts on this? 🤔 💭"
5. SEPARATOR: Use "___"
6. CTA: "➡️ Follow for more AI insights and updates."
7. HASHTAGS: Provide 15 relevant, high-traffic hashtags at the very bottom.

Output ONLY the caption text.
"""
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=800
            )
        )
        return response.text.strip()
    except Exception as e:
        print(f"Caption Gen Error: {e}")
        return f"🤖 {news_article.get('title')}\n\n{news_article.get('description')}\n\n#AI"


if __name__ == "__main__":
    # Test the module
    test_article = {
        "title": "Google DeepMind Unveils Gemini 2.0 Flash",
        "description": "Google's latest efficient model, Gemini 2.0 Flash, sets new benchmarks for speed and cost-efficiency in multimodal AI tasks.",
        "source": "Google Blog",
        "category": "Model Wars ⚔️"
    }
    
    try:
        # Test carousel content generation
        print("=" * 50)
        print("TESTING GEMINI CONTENT GEN:")
        print("=" * 50)
        content = generate_carousel_content(test_article)
        print(f"Headline: {content['headline']}")
        print(f"Points ({len(content['points'])}):")
        for i, point in enumerate(content['points'], 1):
            print(f"  {i}. {point}")
            
        print("\nTESTING CAPTION GEN:")
        caption = generate_editorial_caption(test_article, content['points'])
        print(caption)
        
    except Exception as e:
        print(f"Error: {e}")
