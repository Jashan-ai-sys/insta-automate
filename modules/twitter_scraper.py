"""
Twitter/X News Scraper Module
Fetches the latest AI/tech news from Twitter using Nitter (free, no API key needed).
"""
import requests
from modules.safe_requests import safe_get, safe_post
from bs4 import BeautifulSoup
from datetime import datetime
from pathlib import Path
import re
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import OUTPUT_DIR

# Nitter instances (public mirrors of Twitter, no auth needed)
NITTER_INSTANCES = [
    "https://nitter.poast.org",
    "https://nitter.privacydev.net",
    "https://nitter.cz",
    "https://nitter.lucabased.xyz",
    "https://nitter.salastil.com",
    "https://nitter.no-logs.com",
    "https://nitter.soopy.moe",
]

# Key AI/Tech accounts to monitor
TECH_ACCOUNTS = [
    "AnthropicAI",      # Anthropic (Claude)
    "OpenAI",           # OpenAI
    "GoogleAI",         # Google AI
    "xaboratory",       # Grok/xAI
    "Meta",             # Meta AI
    "sama",             # Sam Altman
    "ylecun",           # Yann LeCun (Meta AI)
    "demaboris",        # Dario Amodei (Anthropic)
    "EMostaque",        # Stability AI
    "hardmaru",         # AI researcher
]


def get_working_nitter():
    """Find a working Nitter instance."""
    for instance in NITTER_INSTANCES:
        try:
            response = safe_get(f"{instance}/OpenAI", timeout=5)
            if response.status_code == 200:
                return instance
        except:
            continue
    return None


def fetch_latest_tweets(account: str, count: int = 5) -> list:
    """
    Fetch latest tweets from an account using Nitter.
    
    Args:
        account: Twitter username (without @)
        count: Number of tweets to fetch
    
    Returns:
        list: List of tweet dicts with text, date, url
    """
    nitter = get_working_nitter()
    if not nitter:
        return []
    
    try:
        url = f"{nitter}/{account}"
        response = safe_get(url, timeout=10)
        
        if response.status_code != 200:
            return []
        
        soup = BeautifulSoup(response.text, "html.parser")
        tweets = []
        
        for tweet_div in soup.select(".timeline-item")[:count]:
            content = tweet_div.select_one(".tweet-content")
            date = tweet_div.select_one(".tweet-date a")
            
            if content:
                tweets.append({
                    "text": content.get_text(strip=True),
                    "account": account,
                    "date": date.get("title") if date else "",
                    "url": f"https://twitter.com/{account}/status/{date.get('href', '').split('/')[-1]}" if date else ""
                })
        
        return tweets
    except Exception as e:
        print(f"Error fetching tweets from @{account}: {e}")
        return []


def get_trending_tech_news() -> list:
    """
    Get the latest AI/tech news from multiple Twitter accounts.
    
    Returns:
        list: List of news items sorted by recency
    """
    all_tweets = []
    
    print("Fetching latest tweets from AI/tech accounts...")
    
    for account in TECH_ACCOUNTS:
        tweets = fetch_latest_tweets(account, count=3)
        all_tweets.extend(tweets)
        if tweets:
            print(f"  ✓ @{account}: {len(tweets)} tweets")
    
    # Filter for announcement-like tweets (longer, more substantive)
    news_tweets = [t for t in all_tweets if len(t["text"]) > 100]
    
    return news_tweets


def capture_tweet_screenshot(tweet_url: str, output_path: str = None) -> str:
    """
    Capture a screenshot of a tweet.
    Tries multiple free screenshot services.
    
    Args:
        tweet_url: URL of the tweet
        output_path: Where to save the screenshot
    
    Returns:
        str: Path to screenshot image, or None if failed
    """
    from io import BytesIO
    from PIL import Image
    
    if not output_path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = str(OUTPUT_DIR / f"tweet_{timestamp}.png")
    
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # Extract tweet ID from URL
    tweet_id = tweet_url.split("/")[-1].split("?")[0]
    if not tweet_id or not tweet_id.isdigit():
        print(f"  Invalid tweet URL: {tweet_url}")
        return None
    
    # Try multiple screenshot services
    screenshot_services = [
        # Poet.so style embed image (popular service)
        f"https://zzz.buzz/twt/{tweet_id}/img",
        # Twitframe
        f"https://twitframe.com/show?url={tweet_url}",
    ]
    
    for service_url in screenshot_services:
        try:
            headers = {"User-Agent": "Mozilla/5.0"}
            response = safe_get(service_url, timeout=20, headers=headers)
            
            if response.status_code == 200 and response.headers.get("content-type", "").startswith("image"):
                img = Image.open(BytesIO(response.content))
                img = img.convert("RGB")
                img.save(output_path, "JPEG", quality=95)
                print(f"  ✓ Tweet screenshot captured")
                return output_path
        except Exception as e:
            continue
    
    print(f"  ⚠️ Could not capture tweet screenshot")
    return None


def create_tweet_embed_image(
    tweet_text: str,
    account: str,
    output_path: str = None,
    theme: str = "dark"
) -> str:
    """
    Create a styled tweet embed image locally (no API needed).
    
    Args:
        tweet_text: The tweet content
        account: Twitter username
        output_path: Where to save
        theme: "dark" or "light"
    
    Returns:
        str: Path to created image
    """
    from PIL import Image, ImageDraw, ImageFont
    import textwrap
    
    if not output_path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = str(OUTPUT_DIR / f"tweet_embed_{timestamp}.jpg")
    
    # Dimensions for embed
    width, height = 900, 500
    
    # Colors
    if theme == "dark":
        bg_color = (21, 32, 43)  # Twitter dark mode
        text_color = (255, 255, 255)
        handle_color = (139, 152, 165)
    else:
        bg_color = (255, 255, 255)
        text_color = (15, 20, 25)
        handle_color = (83, 100, 113)
    
    # Create image
    img = Image.new("RGB", (width, height), bg_color)
    draw = ImageDraw.Draw(img)
    
    # Try to get fonts
    try:
        # Import FONTS_DIR if not already available
        from config.settings import FONTS_DIR
        
        bold_font_path = FONTS_DIR / "Montserrat-Bold.ttf"
        reg_font_path = FONTS_DIR / "Montserrat-Regular.ttf"
        
        if bold_font_path.exists():
            name_font = ImageFont.truetype(str(bold_font_path), 28)
            text_font = ImageFont.truetype(str(reg_font_path), 32)
        else:
            name_font = ImageFont.truetype("arial.ttf", 28)
            text_font = ImageFont.truetype("arial.ttf", 32)
            
        handle_font = ImageFont.truetype("arial.ttf", 22)
    except:
        name_font = ImageFont.load_default()
        handle_font = ImageFont.load_default()
        text_font = ImageFont.load_default()
    
    # Draw username
    y = 40
    draw.text((80, y), f"@{account}", fill=text_color, font=name_font)
    y += 40
    
    # Draw tweet text (wrapped)
    wrapped = textwrap.wrap(tweet_text, width=45)
    for line in wrapped[:6]:  # Max 6 lines
        draw.text((80, y), line, fill=text_color, font=text_font)
        y += 45
    
    # Add Twitter/X logo placeholder
    draw.ellipse([30, 40, 65, 75], fill=(29, 155, 240))  # Twitter blue circle
    
    # Save
    img.save(output_path, "JPEG", quality=95)
    return output_path


def search_twitter_for_topic(topic: str) -> list:
    """
    Search Twitter for a specific topic.
    
    Args:
        topic: Search query
    
    Returns:
        list: List of relevant tweets
    """
    nitter = get_working_nitter()
    if not nitter:
        return []
    
    try:
        # URL encode the topic
        query = topic.replace(" ", "+")
        url = f"{nitter}/search?f=tweets&q={query}"
        
        response = safe_get(url, timeout=10)
        
        if response.status_code != 200:
            return []
        
        soup = BeautifulSoup(response.text, "html.parser")
        tweets = []
        
        for tweet_div in soup.select(".timeline-item")[:10]:
            content = tweet_div.select_one(".tweet-content")
            username = tweet_div.select_one(".username")
            
            if content:
                tweets.append({
                    "text": content.get_text(strip=True),
                    "account": username.get_text(strip=True) if username else "unknown",
                    "url": ""
                })
        
        return tweets
    except Exception as e:
        print(f"Error searching Twitter: {e}")
        return []


if __name__ == "__main__":
    print("=" * 50)
    print("Twitter News Scraper")
    print("=" * 50)
    
    news = get_trending_tech_news()
    
    if news:
        print(f"\n Found {len(news)} news items:\n")
        for i, item in enumerate(news[:5], 1):
            print(f"{i}. @{item['account']}:")
            print(f"   {item['text'][:100]}...")
            print()
    else:
        print("No news found. Nitter instances may be down.")
