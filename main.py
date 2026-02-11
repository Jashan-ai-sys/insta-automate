"""
AI Instagram Carousel Automation - Main Orchestrator
Generates Instagram carousel posts about AI/tech news.

Features:
- Fetches latest AI news from Twitter or news APIs
- Generates AI-written carousel content
- Creates professional images with stock backgrounds
- Optional auto-posting to Instagram

Usage:
    python main.py --topic "AI"
    python main.py --twitter           # Get news from Twitter
    python main.py --topic "Claude AI" --manual
    python main.py --topic "AI" --post  # Auto-post to Instagram
"""
import argparse
from pathlib import Path
from datetime import datetime
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from config.settings import OUTPUT_DIR


def run_pipeline(
    topic: str = "artificial intelligence",
    auto_post: bool = False,
    manual_mode: bool = False,
    use_twitter: bool = False,
    theme: str = "dark",
    with_bg_image: bool = True,

    tweet_url: str = None,
    force_reddit: bool = False
) -> list:
    """
    Run the carousel generation pipeline.
    
    Args:
        topic: News topic to search for
        auto_post: Whether to auto-post to Instagram
        manual_mode: Skip news API and use topic directly
        use_twitter: Fetch news from Twitter instead of news API
        theme: Color theme ("dark" or "light")
        theme: Color theme ("dark" or "light")
        with_bg_image: Whether to fetch background images
        tweet_url: Specific tweet URL to process
        force_reddit: Force using Reddit as news source
    
    Returns:
        list: Paths to generated carousel images
    """
    from modules.script_writer import generate_carousel_content, generate_editorial_caption
    from modules.carousel_generator import generate_carousel
    from modules.poster import post_carousel_to_instagram
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    print("\n" + "=" * 60)
    print("🚀 AI INSTAGRAM CAROUSEL GENERATOR")
    print("=" * 60)
    
    # ===== STEP 1: GET NEWS/TOPIC =====
    news = None
    social_proof_path = None
    
    if tweet_url:
        print(f"\n📸 Processing provided tweet: {tweet_url}")
        try:
            from modules.twitter_scraper import capture_tweet_screenshot
            social_proof_path = capture_tweet_screenshot(tweet_url)
            if social_proof_path:
                print(f"   ✓ Screenshot captured: {Path(social_proof_path).name}")
            else:
                print("   ⚠️ Screenshot capture failed, creating local embed...")
                from modules.twitter_scraper import create_tweet_embed_image
                # Extract simple account/text from URL/mock for now since we didn't scrape
                account = tweet_url.split("twitter.com/")[1].split("/")[0] if "twitter.com" in tweet_url else "Unknown"
                social_proof_path = create_tweet_embed_image(
                    tweet_text=f"Featured Tweet: {tweet_url}", 
                    account=account,
                    theme=theme
                )
                print(f"   ✓ Social proof image ready: {Path(social_proof_path).name}")
        except Exception as e:
            print(f"   ⚠️ Error capturing screenshot: {e}")

    if force_reddit:
        print("\n👽 Step 1: Fetching latest from Reddit...")
        try:
            from modules.researcher import get_reddit_news
            news = get_reddit_news(topic)
            if news:
                print(f"   ✓ Found Reddit post: {news['title'][:50]}...")
                print(f"   Source: {news['source']}")
                print(f"   Category: {news.get('category', 'General AI')}")
            else:
                print("   ⚠️ No Reddit news found, falling back to other sources...")
        except Exception as e:
            print(f"   ⚠️ Reddit fetch failed: {e}")

    if not news and use_twitter:
        print("\n🐦 Step 1: Fetching latest from Twitter...")
        try:
            from modules.twitter_scraper import (
                get_trending_tech_news, 
                search_twitter_for_topic,
                capture_tweet_screenshot,
                create_tweet_embed_image
            )
            
            if topic and topic != "artificial intelligence":
                tweets = search_twitter_for_topic(topic)
            else:
                tweets = get_trending_tech_news()
            
            if tweets:
                # Use the first substantial tweet as news
                best_tweet = max(tweets, key=lambda t: len(t["text"]))
                news = {
                    "title": best_tweet["text"][:100],
                    "description": best_tweet["text"],
                    "source": f"@{best_tweet['account']}",
                    "url": best_tweet.get("url", "")
                }
                print(f"   ✓ Found tweet from @{best_tweet['account']}")
                
                # Capture screenshot or create embed
                print("   📸 Capturing tweet screenshot...")
                try:
                    if best_tweet.get("url"):
                        social_proof_path = capture_tweet_screenshot(best_tweet["url"])
                    
                    if not social_proof_path:
                        print("   ⚠️ Screenshot failed, creating local embed...")
                        social_proof_path = create_tweet_embed_image(
                            tweet_text=best_tweet["text"],
                            account=best_tweet["account"],
                            theme=theme
                        )
                    print(f"   ✓ Social proof image ready: {Path(social_proof_path).name}")
                except Exception as e:
                    print(f"   ⚠️ Could not create social proof: {e}")
            else:
                print("   ⚠️ No tweets found, trying RSS feeds...")
                # Fallback to RSS
                try:
                    from modules.researcher import get_rss_news
                    news = get_rss_news(topic if topic != "artificial intelligence" else "AI")
                    if news:
                        print(f"   ✓ Found RSS news: {news['title'][:50]}...")
                    else:
                        raise Exception("No RSS news found")
                except Exception as rss_err:
                    print(f"   ⚠️ RSS failed: {rss_err}")
                    # Fallback to MediaStack
                    try:
                        from modules.researcher import get_trending_news
                        news = get_trending_news(topic if topic != "artificial intelligence" else "AI technology")
                        print(f"   ✓ Found news: {news['title'][:50]}...")
                    except Exception as api_err:
                        print(f"   ⚠️ MediaStack also failed: {api_err}")
                        manual_mode = True
                        manual_mode = True
        except Exception as e:
            print(f"   ✗ Twitter fetch failed: {e}")
            
    # Try Reddit if not forced and still no news
    if not news and not manual_mode:
        print("\n👽 Step 1b: Checking Reddit...")
        try:
            from modules.researcher import get_reddit_news
            news = get_reddit_news(topic)
            if news:
                print(f"   ✓ Found Reddit post: {news['title'][:50]}...")
            else:
                print("   ⚠️ No Reddit news found")
        except Exception as e:
            print(f"   ⚠️ Reddit fetch failed: {e}")
            
    # Fallback chains
    if not news and not manual_mode:
             # Try MediaStack as fallback
            try:
                from modules.researcher import get_trending_news
                print("   Trying MediaStack API...")
                news = get_trending_news(topic if topic != "artificial intelligence" else "AI technology")
                print(f"   ✓ Found news: {news['title'][:50]}...")
            except Exception as api_err:
                print(f"   ⚠️ MediaStack also failed: {api_err}")
                manual_mode = True
    
    if manual_mode and not news:
        print(f"\n📝 Step 1: Using manual topic: '{topic}'")
        news = {
            "title": topic,
            "description": f"Latest updates and insights about {topic}.",
            "source": "Manual Input",
            "url": ""
        }
        print(f"   ✓ Topic set: {topic}")
    
    if not news and not manual_mode:
        print("\n📰 Step 1: Fetching news...")
        
        # Try RSS First (High quality, free)
        try:
            print("   Checking RSS feeds...")
            from modules.researcher import get_rss_news
            news = get_rss_news(topic if topic != "artificial intelligence" else "AI")
            if news:
                print(f"   ✓ Found: {news['title'][:50]}...")
                print(f"   Source: {news['source']}")
                print(f"   Category: {news.get('category', 'General AI')}")
        except Exception as e:
            print(f"   ⚠️ RSS fetch error: {e}")
            
        # Fallback to Reddit if RSS failed
        if not news:
            try:
                print("   Checking Reddit...")
                from modules.researcher import get_reddit_news
                news = get_reddit_news(topic)
                if news:
                    print(f"   ✓ Found: {news['title'][:50]}...")
            except Exception as e:
                 print(f"   ⚠️ Reddit fetch error: {e}")
            
        # Fallback to MediaStack if RSS failed
        if not news:
            try:
                print("   Trying MediaStack API...")
                from modules.researcher import get_trending_news
                news = get_trending_news(topic)
                print(f"   ✓ Found: {news['title'][:50]}...")
                print(f"   Source: {news['source']}")
            except Exception as e:
                print(f"   ✗ Error fetching news: {e}")
                print("   💡 Tip: Use --manual or --twitter flag")
                raise
    
    # ===== STEP 2: GENERATE CONTENT =====
    print("\n✍️  Step 2: Generating carousel content...")
    try:
        content = generate_carousel_content(news)
        print(f"   ✓ Generated {len(content['points'])} content slides")
        print(f"   Headline: {content['headline'][:50]}...")
    except Exception as e:
        print(f"   ✗ Error generating content: {e}")
        raise
    
    # ===== STEP 3: GET BACKGROUND IMAGE =====
    bg_image_path = None
    
    if with_bg_image:
        print("\n🖼️  Step 3: Getting background image...")
        try:
            from modules.image_generator import get_ai_prompt_for_topic, generate_ai_image
            output_dir = OUTPUT_DIR / f"carousel_{timestamp}"
            output_dir.mkdir(parents=True, exist_ok=True)
            
            category = news.get("category", "General AI")
            prompt = get_ai_prompt_for_topic(content["headline"], category)
            
            bg_image_path = generate_ai_image(
                prompt=prompt,
                output_path=str(output_dir / "background.jpg")
            )
            print(f"   ✓ Background ready")
        except Exception as e:
            print(f"   ⚠️ Could not get background: {e}")
            bg_image_path = None
    else:
        print("\n📝 Step 3: Skipping background image...")
    
    # ===== STEP 4: COMPANY BRANDING =====
    branding_data = None
    try:
        from modules.company_branding import get_company_branding
        print("\n🏢 Step 3b: Checking for company branding...")
        branding_data = get_company_branding(
            headline=content["headline"],
            description=news.get("description", ""),
            output_dir=str(OUTPUT_DIR / "branding")
        )
        if branding_data:
            print(f"   ✓ Branding assets ready for {branding_data['company'].upper()}")
        else:
            print("   ℹ️ No specific company detected, skipping branding")
    except Exception as e:
        print(f"   ⚠️ Branding detection error: {e}")
    
    # ===== STEP 5: CREATE CAROUSEL IMAGES =====
    print("\n🎨 Step 4: Creating carousel images...")
    try:
        carousel_news = {
            "title": content["headline"],
            "description": news["description"],
            "source": news["source"]
        }
        
        output_dir = OUTPUT_DIR / f"carousel_{timestamp}"
        
        image_paths = generate_carousel(
            news=carousel_news,
            content_points=content["points"],
            output_dir=str(output_dir),
            theme=theme,
            bg_image_path=bg_image_path,
            social_proof_path=social_proof_path,
            branding_data=branding_data
        )
        
        print(f"   ✓ Created {len(image_paths)} slides")
    except Exception as e:
        print(f"   ✗ Error creating carousel: {e}")
        raise
    
    # ===== STEP 5: GENERATE CAPTION =====
    print("\n📝 Step 5: Generating caption...")
    caption = generate_editorial_caption(carousel_news, content["points"])
    
    caption_path = output_dir / "caption.txt"
    with open(caption_path, "w", encoding="utf-8") as f:
        f.write(caption)
    print(f"   ✓ Caption saved")
    
    # ===== STEP 6: POST TO INSTAGRAM (optional) =====
    if auto_post:
        print("\n📱 Step 6: Posting to Instagram...")
        try:
            success = post_carousel_to_instagram(
                image_paths=image_paths,
                caption=caption
            )
            if success:
                print("   ✓ Posted successfully!")
            else:
                print("   ✗ Posting failed. Images saved for manual upload.")
        except Exception as e:
            print(f"   ✗ Error posting: {e}")
            print(f"   Images saved for manual upload.")
    else:
        print("\n📁 Carousel ready for manual upload:")
        print(f"   📂 {output_dir}")
        for path in image_paths:
            print(f"      - {Path(path).name}")
    
    # ===== DONE =====
    print("\n" + "=" * 60)
    print("✅ CAROUSEL GENERATION COMPLETE!")
    print("=" * 60)
    print(f"\n📁 All files saved to: {output_dir}")
    
    return image_paths


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate AI news carousel posts for Instagram"
    )
    
    parser.add_argument(
        "--topic", "-t",
        type=str,
        default="artificial intelligence",
        help="Topic to search for (default: 'artificial intelligence')"
    )
    
    parser.add_argument(
        "--twitter", "-tw",
        action="store_true",
        help="Fetch news from Twitter instead of news API"
    )
    
    parser.add_argument(
        "--reddit", "-r",
        action="store_true",
        help="Fetch news from Reddit"
    )
    
    parser.add_argument(
        "--manual", "-m",
        action="store_true",
        help="Use topic directly without fetching news"
    )
    
    parser.add_argument(
        "--post", "-p",
        action="store_true",
        help="Auto-post to Instagram after generation"
    )
    
    parser.add_argument(
        "--theme",
        type=str,
        choices=["dark", "light"],
        default="dark",
        help="Color theme (default: dark)"
    )
    
    parser.add_argument(
        "--no-bg",
        action="store_true",
        help="Skip background image (faster, plain background)"
    )

    parser.add_argument(
        "--tweet-url",
        type=str,
        help="URL of a specific tweet to embed (overrides automatic scraping)"
    )
    
    args = parser.parse_args()
    
    try:
        run_pipeline(
            topic=args.topic,
            auto_post=args.post,
            manual_mode=args.manual,
            use_twitter=args.twitter,
            theme=args.theme,
            with_bg_image=not args.no_bg,
            tweet_url=args.tweet_url,
            force_reddit=args.reddit
        )
    except KeyboardInterrupt:
        print("\n\nPipeline cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Pipeline failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
