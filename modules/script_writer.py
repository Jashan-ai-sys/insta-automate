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


VIRAL_SCRIPT_PROMPT = """You are a top-performing short-form video scriptwriter. Your Reels consistently get 1M+ views.

Channel: "Evolving AI" — fast-paced, hype but credible, sounds like a tech insider sharing breaking intel.

STRUCTURE (for a {duration}-second video):

1. HOOK (0-3 seconds) — THE MOST IMPORTANT PART. If this fails, viewers scroll away.
   Use ONE of these proven scroll-stopping patterns:
   - "This AI just made [expensive thing] completely free"
   - "Stop what you're doing. [Company] just dropped something insane"
   - "[Company] doesn't want you to know this, but..."
   - "Everyone is sleeping on this AI tool"
   - "In the next 30 seconds, I'll show you [specific outcome]"
   - "This changes everything about [field/tool]"
   
2. BODY (4-{body_end} seconds) — Deliver 3-5 rapid-fire facts:
   - Each fact = ONE short sentence (max 12 words)
   - Use specific numbers: "3x faster", "costs zero dollars", "trained on 10 trillion tokens"
   - Build excitement: start interesting, end MIND-BLOWING
   - Use contrast: "What used to take 3 hours now takes 5 seconds"
   - Speak directly to viewer: "You can use this RIGHT NOW"

3. CTA ({cta_start}-{duration} seconds) — Drive engagement:
   - "Comment 'SEND' and I'll DM you the link"
   - "Follow for daily AI updates that actually matter"
   - "Save this before it blows up"
   - "Share this with someone who needs to see this"

RULES:
- NO emojis (they don't work in TTS)
- Write EXACTLY what should be spoken aloud
- Keep sentences SHORT (max 12 words each)
- Total word count: approximately {word_count} words
- Tone: Excited but credible. Like telling a friend about something amazing you just found.
- Never say "groundbreaking" or "game-changer" — show WHY it's a game changer instead.

NEWS TO COVER:
Title: {title}
Description: {description}
Source: {source}

Write ONLY the script text. No headers, labels, or formatting. Start immediately with the hook."""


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


CAROUSEL_PROMPT = """You are an elite AI/Tech Instagram content strategist with 10M+ followers. 
You write carousel posts that consistently go VIRAL (100K+ reach).

Create content for a carousel post (5-6 slides) based on this news:

Title: {title}
Description: {description}
Source: {source}
Category: {category}

HEADLINE RULES (CRITICAL — this is your HOOK, it determines if people swipe):
- The headline MUST be in UPPERCASE.
- It MUST create URGENCY + CURIOSITY using one of these proven patterns:
  - "[COMPANY] JUST RELEASED [PRODUCT] — AND IT CHANGES EVERYTHING"
  - "[PRODUCT] IS HERE. [SHOCKING CLAIM]. HERE'S WHAT YOU NEED TO KNOW"
  - "BREAKING: [EVENT]. THIS CHANGES THE ENTIRE [INDUSTRY] GAME"
  - "FORGET [OLD THING]. [NEW THING] JUST MADE IT OBSOLETE"
  - "[NUMBER] INSANE THINGS [PRODUCT] CAN DO THAT NO ONE IS TALKING ABOUT"
- Examples:
  - "ANTHROPIC JUST RELEASED OPUS 4.6 — THE SMARTEST AI MODEL EVER. HERE ARE 5 INSANE USE CASES"
  - "FORGET CHATGPT. THIS FREE AI TOOL JUST CHANGED EVERYTHING"
  - "NVIDIA JUST DROPPED A CHIP THAT MAKES GPT-5 POSSIBLE. HERE'S WHY IT MATTERS"

TONE GUIDELINES (match these EXACTLY):
- "God Mode Tools 🎬": Maximum hype. "This is INSANE", "Game Changer", "Jaw-dropping", "I can't believe this is free".
- "Model Wars ⚔️": Competitive drama. "GPT Killer?", "The New King", "Destroys the competition", "Benchmark SHATTERED".
- "Big Tech Drama ⚖️": Urgent and serious. "BREAKING", "Major lawsuit", "Banned", "Government steps in".
- "Hardware & Chips 💾": Power-focused. "Fastest EVER", "100x faster", "Monster chip", "NVIDIA dominates AGAIN".
- "AI Breakthrough 🚀": Mind-blowing educational. "Scientists stunned", "Never been done before", "This changes everything".

CONTENT REQUIREMENTS:
1. HEADLINE: Follow the strict UPPERCASE format above. Make it scroll-stopping.
2. POINTS: Break down the news into 4-5 key points that make people SHARE the post.
3. Each point should be punchy, standalone, and tweetable (2-3 sentences max).
4. Use power words: "insane", "game-changing", "mind-blowing", "revolutionary", "free", "secret".
5. Include specific facts/numbers/benchmarks ("3x faster", "$0 cost", "1M tokens").
6. Last point should be a forward-looking statement or opinion that sparks debate.

OUTPUT FORMAT (exactly this structure):
HEADLINE: [YOUR UPPERCASE HEADLINE HERE]
POINT1: [First key point - the WHAT]
POINT2: [Second key point - the HOW]
POINT3: [Third key point - WHY it matters]
POINT4: [Fourth key point - comparison or benchmark]
POINT5: [Fifth key point - future implications or hot take]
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
    Generate a viral, editorial-style Instagram caption with strategic hashtags.
    """
    if not client:
        return f"🤖 {news_article.get('title')}\n\n{news_article.get('description')}\n\n#AI #TechNews #ArtificialIntelligence"

    points_str = "\n".join(content_points) if content_points else ""
    
    prompt = f"""You are a top-performing Instagram content strategist. Your captions consistently achieve 100K+ reach and 5%+ engagement rates.

Write a VIRAL Instagram caption for this AI/tech news post:

Title: {news_article.get("title")}
Description: {news_article.get("description")}
Key Points:
{points_str}

VIRAL CAPTION FRAMEWORK:

1. HOOK (First 2 lines — CRITICAL, this is what shows before "...more"):
   - Start with 2 relevant emojis
   - Write ONE powerful sentence that creates FOMO or curiosity
   - Examples: "The AI war just got a new player.", "This tool does in 5 seconds what takes humans 3 hours."
   - DO NOT start with "In a groundbreaking move" or any cliche

2. BODY (3-4 short paragraphs):
   - Paragraph 1: WHAT happened (the news, specific facts)
   - Paragraph 2: HOW it works or key details 
   - Paragraph 3: WHY it matters (impact on regular people)
   - Keep each paragraph to 2-3 sentences MAX
   - Use line breaks between paragraphs for readability

3. ENGAGEMENT HOOK (after body):
   - Ask a specific, debatable question (NOT generic)
   - Good: "Do you think this makes ChatGPT obsolete? Drop your answer below 👇"
   - Bad: "What do you think? 🤔"

4. SEPARATOR: Use "___" on its own line

5. CALL TO ACTION:
   - "➡️ Follow @evolving.ai for daily AI updates that keep you ahead"

6. HASHTAGS (THIS IS CRITICAL FOR REACH):
   Write exactly 30 hashtags organized in 3 tiers:
   
   TIER 1 — HIGH REACH (10 hashtags, 1M+ posts each):
   #AI #ArtificialIntelligence #TechNews #Technology #Innovation #MachineLearning #DeepLearning #FutureOfAI #TechTrends #DigitalTransformation
   
   TIER 2 — NICHE TARGETED (10 hashtags, 100K-1M posts):
   Pick from: #AINews #AITools #AIUpdate #GenerativeAI #LLM #NeuralNetwork #AIResearch #AIStartup #TechUpdate #AIRevolution #AITechnology #OpenSource #CloudComputing #DataScience #BigData #TechInnovation
   
   TIER 3 — COMMUNITY & TRENDING (10 hashtags, under 100K posts):
   Pick from: #AIDaily #TechDaily #AIFuture #AICommunity #AIForEveryone #BuildWithAI #LearnAI #AIAgent #AIAutomation #FutureIsAI #TechGeek #AIWorld #TechWorld2026 #AIUpdates #Tech2026
   
   IMPORTANT: Also add 2-3 hashtags SPECIFIC to the news topic (company name, product name, technology).

TONE: Informative but exciting. High-signal, zero fluff. Sound like a tech insider sharing alpha.

Output ONLY the caption text with hashtags at the bottom.
"""
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.75,
                max_output_tokens=1200
            )
        )
        caption = response.text.strip()
        
        # Clean up any markdown artifacts
        caption = caption.replace("**", "").replace("```", "")
        
        return caption
    except Exception as e:
        print(f"Caption Gen Error: {e}")
        return f"🤖 {news_article.get('title')}\n\n{news_article.get('description')}\n\n#AI #ArtificialIntelligence #TechNews #MachineLearning #Innovation"

def generate_influencer_caption(scenario: str) -> str:
    """
    Generate a lifestyle Instagram caption for an AI influencer.
    """
    if not client:
        return f"Loving this moment! ✨ {scenario} #vacation #vibes #travel"

    prompt = f"""You are a popular 28-year-old female Instagram travel and lifestyle influencer.
Write a caption for a photo where you are: {scenario}

RULES:
- Speak in the first person ("I", "my").
- Sound natural, authentic, and slightly playful.
- Keep it relatively short (2-4 sentences max).
- Include 2-3 relevant emojis in the text.
- Add 10-15 relevant hashtags at the very bottom (mix of travel, fashion, lifestyle, and location-specific).
- Do NOT use quotes around the caption.
- Do NOT sound like a robot or AI.
"""
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.8,
                max_output_tokens=500
            )
        )
        caption = response.text.strip()
        return caption.replace('"', '')
    except Exception as e:
        print(f"Caption Gen Error: {e}")
        return f"Living the dream! ✨ #vacation #travel #lifestyle"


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
