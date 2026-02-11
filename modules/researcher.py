"""
News Researcher Module
Fetches trending AI/tech news from MediaStack API.
"""
import requests
import json
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import NEWS_API_KEY, NEWS_SETTINGS, REDDIT_SETTINGS, BASE_DIR
import random
import time


# Cache file to avoid duplicate stories
CACHE_FILE = BASE_DIR / "output" / "news_cache.json"

import feedparser
from urllib.parse import urlparse

# RSS Feeds (High quality sources)
RSS_FEEDS = [
    # primary research
    {"name": "OpenAI", "url": "https://openai.com/news/rss.xml"},
    {"name": "Anthropic", "url": "https://www.anthropic.com/index.xml"},
    {"name": "Google DeepMind", "url": "https://deepmind.google/blog/rss.xml"},
    {"name": "Meta AI", "url": "https://ai.meta.com/blog/rss.xml"},
    {"name": "Hugging Face", "url": "https://huggingface.co/blog/feed.xml"},
    
    # big tech & hardware
    {"name": "NVIDIA Blog", "url": "https://blogs.nvidia.com/feed/"},
    {"name": "Microsoft AI", "url": "https://blogs.microsoft.com/ai/feed/"},
    {"name": "Apple Machine Learning", "url": "https://machinelearning.apple.com/rss.xml"},
    
    # community & tech news
    {"name": "MIT Tech Review", "url": "https://www.technologyreview.com/feed/"},
    {"name": "Arxiv CS.AI", "url": "http://export.arxiv.org/rss/cs.AI"},
    {"name": "Hacker News (Newest)", "url": "https://hnrss.github.io/newest?q=AI"},
]

# MediaStack API endpoint
MEDIASTACK_URL = "http://api.mediastack.com/v1/news"


def categorize_news(title: str, text: str) -> str:
    """Categorize news into user-defined segments."""
    content = (title + " " + text).lower()
    
    if any(x in content for x in ["sora", "genie", "veo", "video generation", "musicgen", "runway", "pika"]):
        return "God Mode Tools 🎬"
        
    if any(x in content for x in ["benchmark", "beats gpt", "better than", "performance", "leaderboard", "elo"]):
        return "Model Wars ⚔️"
        
    if any(x in content for x in ["nvidia", "gpu", "h100", "blackwell", "chip", "hardware", "tpu", "groq"]):
        return "Hardware & Chips 💾"
        
    if any(x in content for x in ["lawsuit", "regulation", "eu act", "congress", "ban", "ethics", "safety"]):
        return "Big Tech Drama ⚖️"
        
    return "AI Breakthrough 🚀"


def get_rss_news(topic: str = "AI") -> dict:
    """
    Fetch latest news from RSS feeds.
    
    Args:
        topic: Keyword to filter by (optional)
        
    Returns:
        dict: News item or None if nothing found
    """
    print("Fetching news from RSS feeds...")
    
    all_entries = []
    
    for feed in RSS_FEEDS:
        try:
            parsed = feedparser.parse(feed["url"])
            if not parsed.entries:
                continue
                
            print(f"  ✓ {feed['name']}: Found {len(parsed.entries)} entries")
            
            for entry in parsed.entries[:5]: # Check top 5 from each
                # basic cleaning
                title = entry.get("title", "")
                summary = entry.get("summary", "") or entry.get("description", "")
                link = entry.get("link", "")
                
                # Check for topic relevance if specific topic requested
                text_content = (title + " " + summary).lower()
                category = categorize_news(title, summary)
                
                if topic and topic.lower() not in text_content and topic != "AI":
                    # If specific topic strictly required and not found, skip
                    continue
                
                all_entries.append({
                    "title": title,
                    "description": summary[:500] + "...", # Truncate long descriptions
                    "url": link,
                    "source": feed["name"],
                    "category": category,
                    "published_at": entry.get("published", datetime.now().isoformat()),
                    "timestamp": datetime.now().timestamp() # Use current time as fallback sort
                })
        except Exception as e:
            print(f"  ⚠️ Error fetching {feed['name']}: {e}")
            
    if not all_entries:
        return None
        
    # Sort by published date if possible, currently just returning first/best match
    # For now, let's just return the first one that hasn't been used
    cache = load_cache()
    
    for article in all_entries:
        if article["url"] in cache:
            continue
            
        # Add to cache
        cache.append(article["url"])
        save_cache(cache)
        
        return article
        
    print("  ⚠️ All received RSS items already in cache")
    return None


def load_cache() -> list:
    """Load previously used article URLs from cache."""
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, "r") as f:
                return json.load(f)
        except:
            return []
    return []


def save_cache(cache: list):
    """Save used article URLs to cache."""
    # Keep only last 100 entries
    cache = cache[-100:]
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f)


def get_trending_news(topic: Optional[str] = None) -> dict:
    """
    Fetch the top trending news story about a topic using MediaStack API.
    
    Args:
        topic: Search topic (default: "artificial intelligence")
    
    Returns:
        dict: {
            "title": str,
            "description": str,
            "url": str,
            "source": str,
            "published_at": str
        }
    
    Raises:
        Exception: If no news found or API error
    """
    if not NEWS_API_KEY:
        raise ValueError("NEWS_API_KEY not set in .env file")
    
    topic = topic or NEWS_SETTINGS["default_topic"]
    
    # MediaStack API parameters
    params = {
        "access_key": NEWS_API_KEY,
        "keywords": topic,
        "languages": "en",
        "sort": "published_desc",
        "limit": 10,
    }
    
    response = requests.get(MEDIASTACK_URL, params=params)
    
    if response.status_code != 200:
        raise Exception(f"MediaStack API error: {response.status_code} - {response.text}")
    
    data = response.json()
    
    # Check for API errors
    if "error" in data:
        raise Exception(f"MediaStack API error: {data['error'].get('message', 'Unknown error')}")
    
    articles = data.get("data", [])
    
    if not articles:
        raise Exception(f"No news found for topic: {topic}")
    
    # Load cache and filter out already-used articles
    cache = load_cache()
    
    for article in articles:
        article_url = article.get("url", "")
        
        # Skip if already used
        if article_url in cache:
            continue
        
        # Skip articles without proper content
        if not article.get("title") or not article.get("description"):
            continue
        
        # Found a new article - add to cache
        cache.append(article_url)
        save_cache(cache)
        
        return {
            "title": article["title"],
            "description": article.get("description", article["title"]),
            "url": article_url,
            "source": article.get("source", "Unknown"),
            "published_at": article.get("published_at", ""),
        }
    
    raise Exception("All recent articles have been used. Try a different topic.")


def get_reddit_news(topic: Optional[str] = None) -> dict:
    """
    Fetch trending AI news from Reddit subreddits.
    
    Args:
        topic: filtered topic (optional)
        
    Returns:
        dict: News item
    """
    print("Fetching news from Reddit...")
    
    subreddits = REDDIT_SETTINGS["subreddits"]
    keywords = REDDIT_SETTINGS["keywords"]
    user_agent = REDDIT_SETTINGS["user_agent"]
    
    # Shuffle subreddits to get variety
    random.shuffle(subreddits)
    
    all_posts = []
    
    for sub in subreddits:
        try:
            url = f"https://www.reddit.com/r/{sub}/hot.json?limit=10"
            headers = {"User-Agent": user_agent}
            
            try:
                response = requests.get(url, headers=headers, timeout=10)
            except requests.exceptions.SSLError:
                response = requests.get(url, headers=headers, timeout=10, verify=False)
            
            if response.status_code != 200:
                print(f"  ⚠️ Error fetching r/{sub}: {response.status_code}")
                continue
                
            data = response.json()
            posts = data.get("data", {}).get("children", [])
            
            print(f"  ✓ r/{sub}: Found {len(posts)} posts")
            
            for post in posts:
                post_data = post.get("data", {})
                
                title = post_data.get("title", "")
                selftext = post_data.get("selftext", "")
                url = post_data.get("url", "")
                score = post_data.get("score", 0)
                permalink = f"https://www.reddit.com{post_data.get('permalink', '')}"
                
                # Basic validation
                if post_data.get("stickied") or post_data.get("is_video"):
                    continue
                    
                # Content combination
                full_text = (title + " " + selftext).lower()
                
                # Check for priority keywords
                priority_score = 0
                for kw in keywords:
                    if kw.lower() in full_text:
                        priority_score += 10  # Boost score for relevant keywords
                        
                # Create post object
                post_obj = {
                    "title": title,
                    "description": selftext[:500] if selftext else title,
                    "url": url if "reddit.com" not in url else permalink,
                    "source": f"r/{sub}",
                    "score": score + priority_score,
                    "published_at": datetime.fromtimestamp(post_data.get("created_utc", 0)).isoformat(),
                    "category": categorize_news(title, selftext)
                }
                
                all_posts.append(post_obj)
                
            # Be nice to Reddit API
            time.sleep(0.5)
            
        except Exception as e:
            print(f"  ⚠️ Error processing r/{sub}: {e}")
            continue

    if not all_posts:
        return None
        
    # Sort by score (which includes priority boost)
    all_posts.sort(key=lambda x: x["score"], reverse=True)
    
    # Filter used posts
    cache = load_cache()
    
    for post in all_posts:
        if post["url"] in cache:
            continue
            
        # Add to cache
        cache.append(post["url"])
        save_cache(cache)
        
        return post
        
    print("  ⚠️ All received Reddit items already in cache")
    return None


if __name__ == "__main__":
    # Test the module
    try:
        news = get_trending_news("AI")
        print("=" * 50)
        print("TRENDING NEWS FOUND:")
        print("=" * 50)
        print(f"Title: {news['title']}")
        print(f"Source: {news['source']}")
        print(f"Description: {news['description'][:200]}...")
        print(f"URL: {news['url']}")
    except Exception as e:
        print(f"Error: {e}")
