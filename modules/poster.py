"""
Poster Module
Automates posting to Instagram using Selenium.
Supports both single videos (Reels) and multi-image Carousels.
"""
import time
import json
import os
from pathlib import Path
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD, OUTPUT_DIR


# Cookies file for persistent login
COOKIES_FILE = OUTPUT_DIR / "instagram_cookies.json"


def get_driver() -> webdriver.Chrome:
    """Initialize Chrome WebDriver with appropriate options."""
    options = Options()
    
    # Check if we are running on Linux (likely inside Docker/Cloud)
    import sys
    if sys.platform == "linux" or sys.platform == "linux2":
        try:
            from pyvirtualdisplay import Display
            display = Display(visible=0, size=(1920, 1080))
            display.start()
            print("  🖥️ Linux detected: Virtual display started")
        except ImportError:
            print("  ⚠️ pyvirtualdisplay not found! Headless mode might fail.")
        except Exception as e:
             print(f"  ⚠️ Could not start virtual display: {e}")
             
        # Add necessary flags for Docker/Headless
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        
        # Low-Memory optimizations for Render/Free Tier
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-software-rasterizer")
        options.add_argument("--disable-component-extensions-with-background-pages")
        options.add_argument("--disable-default-apps")
        options.add_argument("--mute-audio")
        options.add_argument("--no-first-run")
        options.add_argument("--no-zygote")
        options.add_argument("--disable-accelerated-2d-canvas")
        options.add_argument("--disable-background-networking")
    
    # Run in non-headless mode for Instagram (they block headless)
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    
    # Use desktop user agent (standard Chrome)
    # options.add_argument(f"user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
    
    # Set desktop window size
    options.add_argument("--window-size=1920,1080")
    
    # Disable mobile emulation
    # mobile_emulation = {
    #     "deviceMetrics": {"width": 375, "height": 812, "pixelRatio": 3.0},
    #     "userAgent": mobile_user_agent
    # }
    # options.add_experimental_option("mobileEmulation", mobile_emulation)
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    
    # Remove webdriver property
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver


def save_cookies(driver: webdriver.Chrome):
    """Save cookies for persistent login."""
    cookies = driver.get_cookies()
    with open(COOKIES_FILE, "w") as f:
        json.dump(cookies, f)
    print("  ✓ Cookies saved")


def load_cookies(driver: webdriver.Chrome) -> bool:
    """Load saved cookies if available."""
    if not COOKIES_FILE.exists():
        return False
    
    try:
        with open(COOKIES_FILE, "r") as f:
            cookies = json.load(f)
        
        for cookie in cookies:
            try:
                driver.add_cookie(cookie)
            except:
                pass
        
        return True
    except:
        return False


def human_delay(min_sec: float = 1.0, max_sec: float = 3.0):
    """Add random human-like delay."""
    import random
    delay = random.uniform(min_sec, max_sec)
    time.sleep(delay)


def login_to_instagram(driver: webdriver.Chrome) -> bool:
    """
    Log in to Instagram.
    Returns: bool: True if login successful
    """
    if not INSTAGRAM_USERNAME or not INSTAGRAM_PASSWORD:
        print("  ⚠️ Instagram credentials not set in .env file")
        return False
    
    print("  Logging in to Instagram...")
    
    driver.get("https://www.instagram.com/")
    human_delay(3, 5)
    
    # Try loading cookies first
    if load_cookies(driver):
        driver.refresh()
        human_delay(3, 5)
        
        # Check if already logged in (look for inbox or profile)
        try:
            driver.find_element(By.CSS_SELECTOR, "svg[aria-label='Direct']")
            print("  ✓ Logged in using saved cookies!")
            return True
        except:
            pass
    
    # Manual login
    try:
        # Wait for login form
        wait = WebDriverWait(driver, 15)
        
        # Accept cookies if popup appears
        try:
            accept_btn = wait.until(EC.element_to_be_clickable(
                (By.XPATH, "//button[contains(text(), 'Accept') or contains(text(), 'Allow')]")
            ))
            accept_btn.click()
            human_delay()
        except:
            pass
        
        # Enter username
        username_input = wait.until(EC.presence_of_element_located(
            (By.CSS_SELECTOR, "input[name='username']")
        ))
        username_input.clear()
        for char in INSTAGRAM_USERNAME:
            username_input.send_keys(char)
            time.sleep(0.05)
        
        human_delay(0.5, 1)
        
        # Enter password
        password_input = driver.find_element(By.CSS_SELECTOR, "input[name='password']")
        password_input.clear()
        for char in INSTAGRAM_PASSWORD:
            password_input.send_keys(char)
            time.sleep(0.05)
        
        human_delay(0.5, 1)
        
        # Click login
        login_button = driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
        login_button.click()
        
        human_delay(5, 8)
        
        # Handle "Save Login Info" popup
        try:
            not_now = wait.until(EC.element_to_be_clickable(
                (By.XPATH, "//button[contains(text(), 'Not Now')]")
            ))
            not_now.click()
            human_delay()
        except:
            pass
        
        # Save cookies
        save_cookies(driver)
        
        print("  ✓ Login successful!")
        return True
        
    except Exception as e:
        print(f"  ✗ Automated login failed: {e}")
        print("  ⚠️ Switch to the browser and log in manually!")
        print("  Waiting for login completion...")
        
        # Wait for user to log in manually
        if wait_for_manual_login(driver):
            save_cookies(driver)
            return True
        return False

def wait_for_manual_login(driver: webdriver.Chrome, timeout: int = 300) -> bool:
    """Wait for user to manually log in."""
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            # Check for home icon, profile, or inbox
            if driver.find_elements(By.CSS_SELECTOR, "svg[aria-label='Home']") or \
               driver.find_elements(By.CSS_SELECTOR, "svg[aria-label='Direct']") or \
               driver.find_elements(By.CSS_SELECTOR, "img[alt*='profile picture']"):
                print("  ✓ Manual login detected!")
                return True
        except:
            pass
        time.sleep(2)
    print("  ✗ Manual login timed out")
    return False


def handle_popups(driver: webdriver.Chrome):
    """Dismiss common Instagram popups (Notifications, Home Screen)."""
    try:
        # "Turn on Notifications" -> "Not Now"
        not_now_btns = driver.find_elements(By.XPATH, "//button[contains(text(), 'Not Now')]")
        for btn in not_now_btns:
            try: 
                if btn.is_displayed():
                    btn.click()
                    print("  ✓ Dismissed 'Not Now' popup")
                    time.sleep(1)
            except: pass
            
        # "Add to Home Screen" -> "Cancel"
        cancel_btns = driver.find_elements(By.XPATH, "//button[contains(text(), 'Cancel')]")
        for btn in cancel_btns:
            try:
                if btn.is_displayed():
                    btn.click()
                    print("  ✓ Dismissed 'Cancel' popup")
                    time.sleep(1)
            except: pass
    except:
        pass


def post_carousel_to_instagram(
    image_paths: list,
    caption: str,
    close_browser: bool = True
) -> bool:
    """
    Post a carousel (multiple images) to Instagram.
    """
    # Verify images exist
    valid_paths = []
    for p in image_paths:
        if Path(p).exists():
            valid_paths.append(str(Path(p).absolute()))
        else:
            print(f"  ⚠️ Image not found: {p}")
    
    if not valid_paths:
        print("  ✗ No valid images to post")
        return False
        
    driver = None
    
    try:
        driver = get_driver()
        
        # Login
        if not login_to_instagram(driver):
            return False
            
        human_delay(3, 5)
        
        # Handle "Save Login Info" etc before proceeding
        handle_popups(driver)
        
        print(f"  Creating new carousel post with {len(valid_paths)} slides...")
        
        wait = WebDriverWait(driver, 10)
        create_btn = None
        
        # Check if already in upload flow (Resume)
        # MUST be inside a dialog to be a valid upload flow
        resume_flow = False
        try:
            if driver.find_elements(By.XPATH, "//div[@role='dialog']//*[contains(text(), 'Crop')]") or \
               driver.find_elements(By.XPATH, "//div[@role='dialog']//*[contains(text(), 'Next')]") or \
               driver.find_elements(By.XPATH, "//div[@role='dialog']//*[@aria-label='Next']"):
                print("  ⚠️ Already in upload flow! Resuming...")
                resume_flow = True
        except: pass

        if not resume_flow:
            # Click 'New Post' button
            print("  Looking for 'New Post' button...")
            
            selectors = [
                (By.CSS_SELECTOR, "svg[aria-label='New post']"), # Standard
                (By.XPATH, "//*[@aria-label='New post']"),      # Any element
                (By.CSS_SELECTOR, "svg[aria-label='New Post']"), # Case variation
                (By.CSS_SELECTOR, "div[role='button'] svg[aria-label='New post']"), # Nested
                (By.XPATH, "//span[contains(text(), 'Create')]"), # Desktop Sidebar
                (By.XPATH, "//div[contains(text(), 'Create')]"),  # Desktop Sidebar alt
                (By.CSS_SELECTOR, "svg[aria-label='Create']"),   # Desktop Icon
            ]
            
            for by, val in selectors:
                try:
                    elements = driver.find_elements(by, val)
                    for el in elements:
                        if el.is_displayed():
                            create_btn = el
                            print(f"  ✓ Found 'New Post' button ({val})")
                            break
                    if create_btn: break
                except:
                    pass
            
            if not create_btn:
                print("  ⚠️ Button not found. Trying direct URL fallback...")
                driver.get("https://www.instagram.com/create/select/")
                human_delay(3, 5)
                # Check if we are on the selection screen
                try:
                    wait.until(EC.presence_of_element_located((By.XPATH, "//button[contains(text(), 'Select from computer') or contains(text(), 'Select')]")))
                    print("  ✓ Direct navigation successful")
                except:
                    print("  ✗ Direct navigation failed or different UI")
                    raise Exception("Could not find 'New Post' button or navigate to create page")
            else:
                create_btn.click()
                
            human_delay(2, 3)
            
            # Upload images
            # In Selenium, we send all paths joined by \n to the file input
            try:
                file_input = wait.until(EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "input[type='file']")
                ))
            except:
                # Maybe we need to click "Select from computer" first?
                try:
                    sel_btn = driver.find_element(By.XPATH, "//button[contains(text(), 'Select')]")
                    sel_btn.click()
                    file_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='file']")))
                except:
                    raise Exception("Could not find file input element")
            
            # Join paths with newline for multiple file upload
            files_to_upload = "\n".join(valid_paths)
            file_input.send_keys(files_to_upload)
            
            print("  ✓ Images uploaded")
            human_delay(5, 8)
        
        # Post-upload flow (Next -> Next -> Caption -> Share)
        
        # State-driven navigation (Next -> Next -> Share)
        # We loop until we find the Share button or Caption input
        max_attempts = 5
        for _ in range(max_attempts):
            print("  Analyzing upload state...")
            human_delay(2, 3)
            
            # 1. Check for Share button (End state)
            try:
                share_btn = driver.find_element(By.XPATH, "//div[@role='dialog']//*[contains(text(), 'Share')]")
                print("  ✓ Found 'Share' button - Ready to post")
                
                # Check for caption input if we haven't entered it
                try:
                    caption_area = None
                    caption_selectors = [
                        (By.XPATH, "//div[@aria-label='Write a caption...']"),
                        (By.XPATH, "//div[@role='textbox']"),
                        (By.XPATH, "//div[@contenteditable='true']"),
                        (By.CSS_SELECTOR, "textarea[aria-label='Write a caption...']"),
                        (By.XPATH, "//div[contains(@aria-label, 'caption')]")
                    ]
                    
                    for by, val in caption_selectors:
                        try:
                            el = driver.find_element(by, val)
                            if el.is_displayed():
                                caption_area = el
                                print(f"  ✓ Found caption area ({val})")
                                break
                        except: pass
                        
                    if caption_area:
                        print("  Adding caption (via clipboard)...")
                        caption_area.click()
                        time.sleep(1)
                        import pyperclip
                        from selenium.webdriver.common.keys import Keys
                        pyperclip.copy(caption)
                        caption_area.send_keys(Keys.CONTROL, "v")
                        human_delay(2,3)
                    else:
                         print("  ⚠️ Could not find caption area (all selectors failed)")
                except Exception as e:
                    print(f"  ⚠️ Error entering caption: {e}")
                
                share_btn.click()
                human_delay(10, 15)
                print("  ✓ Carousel posted successfully!")
                return True
            except:
                pass

            # 2. Check for "Write a caption" specifically (sometimes appears before Share becomes clickable?)
            # Usually Share is always there but disabled? 
            
            # 3. Check for Next button (Progress state)
            try:
                # We prioritize "Next" only if we are NOT on the Share screen
                # But we handled Share above.
                next_btn = driver.find_element(By.XPATH, "//div[@role='dialog']//*[contains(text(), 'Next') or @aria-label='Next']")
                if next_btn.is_displayed():
                    print("  Found 'Next' button - Clicking...")
                    next_btn.click()
                    continue
            except:
                pass
            
            print("  Waiting for UI transition...")
            time.sleep(2)
        
        raise Exception("Timed out waiting for Share button or valid state")

    except Exception as e:
        print(f"  ✗ Error posting to Instagram: {e}")
        # Save screenshot for debugging
        if driver:
            try:
                driver.save_screenshot("debug_posting_error.png")
                print("  Saved debug screenshot to debug_posting_error.png")
                # Save HTML
                with open("debug_page.html", "w", encoding="utf-8") as f:
                    f.write(driver.page_source)
                print("  Saved debug HTML to debug_page.html")
            except:
                pass
        return False
        
    finally:
        if driver and close_browser:
            driver.quit()
