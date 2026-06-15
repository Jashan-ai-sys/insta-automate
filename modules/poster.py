"""
Poster Module
Automates posting to Instagram using Selenium.
Supports both single videos (Reels) and multi-image Carousels.

Anti-detection measures:
  - Persistent Chrome profile (reuses real browser fingerprint)
  - Realistic User-Agent rotation
  - Advanced JS fingerprint masking (webdriver, plugins, languages, etc.)
  - Session warmup (scrolls feed before posting)
  - Human-like random delays with jitter
  - Posting rate limiter (max 1 post per 2 hours)
  - Cookie persistence
"""
import time
import json
import os
import random
from pathlib import Path
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD, OUTPUT_DIR


# --- File Paths ---
COOKIES_FILE = OUTPUT_DIR / "instagram_cookies.json"
RATE_LIMIT_FILE = OUTPUT_DIR / "last_post_time.json"
CHROME_PROFILE_DIR = OUTPUT_DIR / "chrome_profile"


# --- Realistic User Agents (Windows Chrome latest builds) ---
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
]


# ================================================================
# ANTI-DETECTION: Chrome Driver Setup
# ================================================================

def get_driver() -> webdriver.Chrome:
    """Initialize Chrome WebDriver with full anti-detection."""
    options = Options()
    
    # --- 1. Persistent Chrome Profile (KEY: reuses real cookies, cache, fingerprint) ---
    CHROME_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    options.add_argument(f"--user-data-dir={str(CHROME_PROFILE_DIR)}")
    
    # --- 2. Linux/Docker specific flags ---
    if sys.platform in ("linux", "linux2"):
        try:
            from pyvirtualdisplay import Display
            display = Display(visible=0, size=(1920, 1080))
            display.start()
            print("  🖥️ Linux detected: Virtual display started")
        except ImportError:
            print("  ⚠️ pyvirtualdisplay not found!")
        except Exception as e:
             print(f"  ⚠️ Could not start virtual display: {e}")
             
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-software-rasterizer")
        options.add_argument("--disable-component-extensions-with-background-pages")
        options.add_argument("--disable-default-apps")
        options.add_argument("--mute-audio")
        options.add_argument("--no-first-run")
        options.add_argument("--no-zygote")
        options.add_argument("--disable-accelerated-2d-canvas")
        options.add_argument("--disable-background-networking")
    
    # --- 3. Core Anti-Detection Flags ---
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
    options.add_experimental_option("useAutomationExtension", False)
    
    # --- 4. Realistic User Agent ---
    user_agent = random.choice(USER_AGENTS)
    options.add_argument(f"--user-agent={user_agent}")
    print(f"  🕶️ User-Agent: ...Chrome/{user_agent.split('Chrome/')[1][:5]}")
    
    # --- 5. Window Size (realistic desktop resolution) ---
    resolutions = [(1920, 1080), (1536, 864), (1440, 900), (1366, 768)]
    width, height = random.choice(resolutions)
    options.add_argument(f"--window-size={width},{height}")
    
    # --- 6. Disable automation signals ---
    options.add_argument("--disable-infobars")
    
    # Extra preferences to appear normal
    prefs = {
        "credentials_enable_service": False,
        "profile.password_manager_enabled": False,
        "profile.default_content_setting_values.notifications": 2,  # Block notification popup
    }
    options.add_experimental_option("prefs", prefs)
    
    # --- Build Driver ---
    # Selenium 4.6+ has built-in Selenium Manager to handle drivers automatically
    try:
        driver = webdriver.Chrome(options=options)
    except Exception as e:
        print(f"  ⚠️ Built-in driver failed, trying fallback: {e}")
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
    
    # --- 7. Advanced JavaScript Fingerprint Masking ---
    stealth_js = """
    // Remove webdriver flag
    Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
    
    // Fake plugins (real Chrome has at least 3)
    Object.defineProperty(navigator, 'plugins', {
        get: () => [
            { name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer' },
            { name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai' },
            { name: 'Native Client', filename: 'internal-nacl-plugin' }
        ]
    });
    
    // Override navigator.languages
    Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
    
    // Override navigator.platform (match UA)
    Object.defineProperty(navigator, 'platform', { get: () => 'Win32' });
    
    // Fake permissions API behavior
    const originalQuery = window.navigator.permissions.query;
    window.navigator.permissions.query = (parameters) => (
        parameters.name === 'notifications' ?
            Promise.resolve({ state: Notification.permission }) :
            originalQuery(parameters)
    );
    
    // Hide automation-related properties
    delete window.cdc_adoQpoasnfa76pfcZLmcfl_Array;
    delete window.cdc_adoQpoasnfa76pfcZLmcfl_Promise;
    delete window.cdc_adoQpoasnfa76pfcZLmcfl_Symbol;
    
    // Fake Chrome runtime
    window.chrome = {
        runtime: { connect: () => {}, sendMessage: () => {} },
        loadTimes: () => {},
        csi: () => {}
    };
    
    // Override Hairline (used by some detection scripts)
    Object.defineProperty(navigator, 'maxTouchPoints', { get: () => 0 });
    
    // Override WebGL vendor/renderer to look like real hardware
    const getParameter = WebGLRenderingContext.prototype.getParameter;
    WebGLRenderingContext.prototype.getParameter = function(parameter) {
        if (parameter === 37445) return 'Intel Inc.';        // UNMASKED_VENDOR_WEBGL
        if (parameter === 37446) return 'Intel Iris OpenGL Engine';  // UNMASKED_RENDERER_WEBGL
        return getParameter.apply(this, arguments);
    };
    """
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": stealth_js})
    
    # Also execute immediately for current page
    driver.execute_script(stealth_js)
    
    print("  ✓ Anti-detection measures applied")
    return driver


# ================================================================
# RATE LIMITER (Prevents posting too frequently)
# ================================================================

def check_rate_limit(min_gap_minutes: int = 120) -> bool:
    """Check if enough time has passed since last post. Default: 2 hours."""
    # Bypassed per user request - always allow posting
    return True


def record_post_time():
    """Save the current time as the last post time."""
    with open(RATE_LIMIT_FILE, "w") as f:
        json.dump({"last_post_time": datetime.now().isoformat()}, f)
    # Sync to cloud for persistence
    try:
        from modules.cloud_storage import upload_rate_limit
        upload_rate_limit(str(RATE_LIMIT_FILE))
    except:
        pass


# ================================================================
# HUMAN-LIKE BEHAVIOR
# ================================================================

def human_delay(min_sec: float = 1.0, max_sec: float = 3.0):
    """Add random human-like delay with gaussian distribution (more realistic)."""
    mean = (min_sec + max_sec) / 2
    std = (max_sec - min_sec) / 4
    delay = max(min_sec, min(max_sec, random.gauss(mean, std)))
    time.sleep(delay)


def human_scroll(driver: webdriver.Chrome, scrolls: int = 3):
    """Scroll the page like a human (varies speed and direction)."""
    for i in range(scrolls):
        # Random scroll distance (200-600px)
        distance = random.randint(200, 600)
        driver.execute_script(f"window.scrollBy(0, {distance});")
        time.sleep(random.uniform(0.8, 2.5))
    
    # Sometimes scroll back up slightly
    if random.random() < 0.3:
        driver.execute_script(f"window.scrollBy(0, -{random.randint(50, 150)});")
        time.sleep(random.uniform(0.5, 1.0))


def random_mouse_movement(driver: webdriver.Chrome):
    """Move mouse to random positions to mimic real user behavior."""
    try:
        actions = ActionChains(driver)
        body = driver.find_element(By.TAG_NAME, "body")
        
        # Move to 2-3 random spots
        for _ in range(random.randint(2, 3)):
            x_offset = random.randint(50, 500)
            y_offset = random.randint(50, 400)
            actions.move_to_element_with_offset(body, x_offset, y_offset)
            actions.pause(random.uniform(0.3, 0.8))
        
        actions.perform()
    except:
        pass  # Not critical


def warm_up_session(driver: webdriver.Chrome):
    """
    Browse Instagram feed for a bit before posting.
    This makes the session look like a real user, not a bot that logs in just to post.
    """
    print("  🔥 Warming up session (browsing feed)...")
    
    try:
        # Visit home
        driver.get("https://www.instagram.com/")
        human_delay(3, 5)
        
        # Scroll through feed
        human_scroll(driver, scrolls=random.randint(2, 4))
        
        # Maybe click on Explore
        if random.random() < 0.4:
            try:
                explore = driver.find_element(By.CSS_SELECTOR, "svg[aria-label='Explore']")
                explore.click()
                human_delay(2, 4)
                human_scroll(driver, scrolls=random.randint(1, 3))
                
                # Go back home
                driver.get("https://www.instagram.com/")
                human_delay(2, 3)
            except:
                pass
        
        # Random mouse movements
        random_mouse_movement(driver)
        
        print("  ✓ Warmup complete")
    except Exception as e:
        print(f"  ⚠️ Warmup error (non-critical): {e}")


# ================================================================
# COOKIE / LOGIN MANAGEMENT
# ================================================================

def save_cookies(driver: webdriver.Chrome):
    """Save cookies for persistent login (local + cloud)."""
    cookies = driver.get_cookies()
    with open(COOKIES_FILE, "w") as f:
        json.dump(cookies, f)
    print("  ✓ Cookies saved locally")
    # Sync to cloud for Cloud Run persistence
    try:
        from modules.cloud_storage import upload_cookies
        upload_cookies(str(COOKIES_FILE))
    except:
        pass


def load_cookies(driver: webdriver.Chrome) -> bool:
    """Load saved cookies (from cloud first, then local)."""
    # Try to download from cloud first (for Cloud Run)
    try:
        from modules.cloud_storage import download_cookies
        download_cookies(str(COOKIES_FILE))
    except:
        pass
    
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
        
        print(f"  ✓ Loaded {len(cookies)} cookies")
        return True
    except:
        return False


def login_to_instagram(driver: webdriver.Chrome) -> bool:
    """Log in to Instagram with human-like behavior."""
    print("  Logging in to Instagram...")
    
    driver.get("https://www.instagram.com/")
    human_delay(3, 5)
    
    # Try loading cookies first
    if load_cookies(driver):
        driver.refresh()
        human_delay(3, 5)
        
        try:
            driver.find_element(By.CSS_SELECTOR, "svg[aria-label='Direct']")
            print("  ✓ Logged in using saved cookies!")
            return True
        except:
            pass
            
    if not INSTAGRAM_USERNAME or not INSTAGRAM_PASSWORD:
        print("  ⚠️ Instagram credentials not set in .env file")
        print("  ⚠️ Please switch to the browser and log in manually!")
        if wait_for_manual_login(driver):
            save_cookies(driver)
            return True
        return False
    
    # Manual login flow
    try:
        wait = WebDriverWait(driver, 15)
        
        # Accept cookies popup
        try:
            accept_btn = wait.until(EC.element_to_be_clickable(
                (By.XPATH, "//button[contains(text(), 'Accept') or contains(text(), 'Allow')]")
            ))
            accept_btn.click()
            human_delay()
        except:
            pass
        
        # Enter username (type like a human - variable speed per character)
        username_input = wait.until(EC.presence_of_element_located(
            (By.CSS_SELECTOR, "input[name='username']")
        ))
        username_input.clear()
        for char in INSTAGRAM_USERNAME:
            username_input.send_keys(char)
            time.sleep(random.uniform(0.03, 0.12))  # Variable typing speed
        
        human_delay(0.5, 1.5)
        
        # Enter password
        password_input = driver.find_element(By.CSS_SELECTOR, "input[name='password']")
        password_input.clear()
        for char in INSTAGRAM_PASSWORD:
            password_input.send_keys(char)
            time.sleep(random.uniform(0.03, 0.12))
        
        human_delay(0.5, 1.5)
        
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
        
        save_cookies(driver)
        print("  ✓ Login successful!")
        return True
        
    except Exception as e:
        print(f"  ✗ Automated login failed: {e}")
        print("  ⚠️ Switch to the browser and log in manually!")
        print("  Waiting for login completion...")
        
        if wait_for_manual_login(driver):
            save_cookies(driver)
            return True
        return False


def wait_for_manual_login(driver: webdriver.Chrome, timeout: int = 300) -> bool:
    """Wait for user to manually log in."""
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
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
        not_now_btns = driver.find_elements(By.XPATH, "//button[contains(text(), 'Not Now')]")
        for btn in not_now_btns:
            try: 
                if btn.is_displayed():
                    btn.click()
                    print("  ✓ Dismissed 'Not Now' popup")
                    time.sleep(1)
            except: pass
            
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


# ================================================================
# MAIN POSTING FUNCTION
# ================================================================

def post_carousel_to_instagram(
    image_paths: list,
    caption: str,
    close_browser: bool = True
) -> bool:
    """
    Post a carousel (multiple images) to Instagram with full anti-detection.
    """
    # --- Rate Limit Check ---
    if not check_rate_limit(min_gap_minutes=120):
        print("  ⚠️ Skipping post due to rate limit. Try again later.")
        return False
    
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
        
        # Handle popups
        handle_popups(driver)
        
        # --- SESSION WARMUP (browse before posting) ---
        warm_up_session(driver)
        
        print(f"  Creating new carousel post with {len(valid_paths)} slides...")
        
        wait = WebDriverWait(driver, 10)
        create_btn = None
        
        # Check if already in upload flow (Resume)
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
                (By.CSS_SELECTOR, "svg[aria-label='New post']"),
                (By.XPATH, "//*[@aria-label='New post']"),
                (By.CSS_SELECTOR, "svg[aria-label='New Post']"),
                (By.CSS_SELECTOR, "div[role='button'] svg[aria-label='New post']"),
                (By.XPATH, "//span[contains(text(), 'Create')]"),
                (By.XPATH, "//div[contains(text(), 'Create')]"),
                (By.CSS_SELECTOR, "svg[aria-label='Create']"),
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
                try:
                    wait.until(EC.presence_of_element_located((By.XPATH, "//button[contains(text(), 'Select from computer') or contains(text(), 'Select')]")))
                    print("  ✓ Direct navigation successful")
                except:
                    print("  ✗ Direct navigation failed or different UI")
                    raise Exception("Could not find 'New Post' button or navigate to create page")
            else:
                try:
                    # Click parent to ensure it registers
                    driver.execute_script("arguments[0].closest('a, div[role=\"button\"], div[role=\"link\"]').click();", create_btn)
                except:
                    create_btn.click()
                
                human_delay(1, 2)
                
                # New Instagram UI requires clicking "Post" from a dropdown
                try:
                    post_menu_btns = driver.find_elements(By.XPATH, "//*[text()='Post']")
                    for btn in post_menu_btns:
                        if btn.is_displayed():
                            driver.execute_script("arguments[0].click();", btn)
                            human_delay(1, 2)
                            break
                except:
                    pass
                
            human_delay(2, 3)
            
            # Upload images
            try:
                file_input = wait.until(EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "input[type='file']")
                ))
            except:
                try:
                    sel_btn = driver.find_element(By.XPATH, "//button[contains(text(), 'Select')]")
                    sel_btn.click()
                    file_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='file']")))
                except:
                    raise Exception("Could not find file input element")
            
            files_to_upload = "\n".join(valid_paths)
            file_input.send_keys(files_to_upload)
            
            print("  ✓ Images uploaded")
            human_delay(5, 8)
        
        # Post-upload flow (Next -> Next -> Caption -> Share)
        max_attempts = 5
        for _ in range(max_attempts):
            print("  Analyzing upload state...")
            human_delay(2, 3)
            
            # 1. Check for Share button (End state)
            try:
                share_btn = driver.find_element(By.XPATH, "//div[@role='dialog']//*[contains(text(), 'Share')]")
                print("  ✓ Found 'Share' button - Ready to post")
                
                # Enter caption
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
                        pyperclip.copy(caption)
                        caption_area.send_keys(Keys.CONTROL, "v")
                        human_delay(2, 3)
                    else:
                         print("  ⚠️ Could not find caption area (all selectors failed)")
                except Exception as e:
                    print(f"  ⚠️ Error entering caption: {e}")
                
                # Click share
                share_btn.click()
                human_delay(10, 15)
                
                # --- Record Post Time (rate limiter) ---
                record_post_time()
                
                print("  ✓ Carousel posted successfully!")
                return True
            except:
                pass

            # 2. Check for Next button
            try:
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
        if driver:
            try:
                driver.save_screenshot("debug_posting_error.png")
                print("  Saved debug screenshot to debug_posting_error.png")
                with open("debug_page.html", "w", encoding="utf-8") as f:
                    f.write(driver.page_source)
                print("  Saved debug HTML to debug_page.html")
            except:
                pass
        return False
        
    finally:
        if driver and close_browser:
            driver.quit()
