
"""
Poster Module (Instagrapi)
Automates posting to Instagram using the private mobile API.
"""
import os
from pathlib import Path
from instagrapi import Client
from instagrapi.exceptions import TwoFactorRequired, ChallengeRequired, LoginRequired
from config.settings import INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD, OUTPUT_DIR

# Session file for persistent login
SESSION_FILE = OUTPUT_DIR / "instagram_session.json"

def get_client() -> Client:
    """Initialize Instagrapi Client."""
    cl = Client()
    cl.delay_range = [1, 3] # Random delay between requests
    return cl

def login_to_instagram(cl: Client) -> bool:
    """
    Log in to Instagram with session management.
    """
    if not INSTAGRAM_USERNAME or not INSTAGRAM_PASSWORD:
        print("  ⚠️ Instagram credentials not set in .env file")
        return False

    # 1. Try loading session
    if SESSION_FILE.exists():
        print("  Loading saved session...")
        try:
            cl.load_settings(SESSION_FILE)
            cl.login(INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD) # Validates session
            print("  ✓ Logged in via session")
            return True
        except (LoginRequired, ChallengeRequired) as e:
            print(f"  ⚠️ Session invalid: {e}")
            # Continue to full login
        except Exception as e:
            print(f"  ⚠️ Error loading session: {e}")

    # 2. Full Login
    print("  Logging in with password...")
    try:
        cl.login(INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD)
        
        # Save session
        cl.dump_settings(SESSION_FILE)
        print("  ✓ Login successful & session saved")
        return True
        
    except TwoFactorRequired:
        # This is hard to handle in non-interactive mode.
        # Ideally, we would ask the user for code.
        print("  ❌ 2FA Required! Please run 'python modules/poster.py' interactively to setup login.")
        return False
    except ChallengeRequired:
        print("  ❌ Instagram Challenge! Account might be flagged. Try logging in via app.")
        return False
    except Exception as e:
        print(f"  ✗ Login failed: {e}")
        return False

def post_carousel_to_instagram(image_paths: list, caption: str) -> bool:
    """
    Post a carousel (album) to Instagram.
    """
    # Verify images
    valid_paths = [Path(p) for p in image_paths if Path(p).exists()]
    if not valid_paths:
        print("  ✗ No valid images found.")
        return False

    cl = get_client()
    
    if not login_to_instagram(cl):
        return False

    print(f"  Uploading album with {len(valid_paths)} slides...")
    try:
        # Instagrapi expects list of paths
        media = cl.album_upload(
            paths=valid_paths,
            caption=caption
        )
        print(f"  ✓ Posted successfully! Link: https://www.instagram.com/p/{media.code}/")
        return True
    except Exception as e:
        print(f"  ✗ Upload failed: {e}")
        return False

if __name__ == "__main__":
    # Interactive Login Setup
    print("=== Instagram Login Setup ===")
    cl = get_client()
    
    if not INSTAGRAM_USERNAME or not INSTAGRAM_PASSWORD:
        print("Error: Credentials missing in .env")
        exit(1)

    try:
        print(f"Attempting login for {INSTAGRAM_USERNAME}...")
        cl.login(INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD)
        cl.dump_settings(SESSION_FILE)
        print("✓ Login successful! Session saved.")
    except TwoFactorRequired:
        code = input("Enter 2FA Code: ")
        cl.two_factor_login(code)
        cl.dump_settings(SESSION_FILE)
        print("✓ 2FA Login successful! Session saved.")
    except Exception as e:
        print(f"Error: {e}")
