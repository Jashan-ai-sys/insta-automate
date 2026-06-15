"""
ChatGPT Image Generator Module
Uses deterministic Playwright automation to generate and download images from ChatGPT.
"""
import asyncio
import os
import sys
import time
from pathlib import Path
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

# Fix Windows console encoding for standalone execution
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except:
        pass

async def run_chatgpt_agent(prompt: str, output_path: str, reference_image_path: str = None) -> bool:
    """
    Run Playwright to automate ChatGPT, generate the image, and save to output_path.
    """
    browser_profile_dir = Path(__file__).parent.parent / "browser_profile"
    
    async with async_playwright() as p:
        print("  [ChatGPT Agent] Launching browser...")
        context = await p.chromium.launch_persistent_context(
            user_data_dir=str(browser_profile_dir),
            channel="chrome",
            headless=False,
            args=["--no-sandbox", "--disable-blink-features=AutomationControlled"],
            accept_downloads=True,
            viewport={"width": 1280, "height": 900}
        )
        
        page = await context.new_page()
        
        try:
            print("  [ChatGPT Agent] Navigating to ChatGPT...")
            await page.goto("https://chatgpt.com", wait_until="domcontentloaded")
            
            # 1. Check if we are logged out by looking for the Login button
            try:
                # Wait briefly to see if login button exists
                login_btn = await page.wait_for_selector('[data-testid="login-button"]', timeout=3000)
                if login_btn:
                    print("\n" + "!" * 60)
                    print("🔔 AGENT PAUSED: ChatGPT requires login.")
                    print("Please go to the open Chrome window and log in manually.")
                    print("!" * 60)
                    input("Press Enter here in this console AFTER you have successfully logged in... ")
                    # Reload page after login, ignoring redirects if the user is still authenticating
                    try:
                        await page.goto("https://chatgpt.com", wait_until="domcontentloaded")
                    except Exception as e:
                        print(f"  [ChatGPT Agent] Note: {e}")
            except PlaywrightTimeoutError:
                # No login button found, which means we are likely logged in
                pass
                
            # Make sure prompt textarea is ready
            await page.wait_for_selector("#prompt-textarea", timeout=30000)

            # 1.5 Handle reference image upload if provided
            final_prompt = f"Generate an image: {prompt}"
            if reference_image_path and Path(reference_image_path).exists():
                print(f"  [ChatGPT Agent] Uploading reference image: {Path(reference_image_path).name}...")
                try:
                    await page.set_input_files('input[type="file"]', reference_image_path)
                    # Wait for upload to complete (usually a pill appears)
                    await asyncio.sleep(4)
                    final_prompt = f"Please use the attached image strictly as a character reference to ensure the generated face matches it as closely as possible. {final_prompt}"
                    print("  [ChatGPT Agent] Image uploaded successfully.")
                except Exception as e:
                    print(f"  ⚠️ [ChatGPT Agent] Failed to upload reference image: {e}")

            # 2. Type prompt
            print(f"  [ChatGPT Agent] Typing prompt: {final_prompt[:50]}...")
            await page.fill("#prompt-textarea", final_prompt)
            
            # Wait a tiny bit and press Enter
            await asyncio.sleep(1)
            await page.press("#prompt-textarea", "Enter")
            
            # 3. Wait for the image generation to complete
            # We will wait for the download button to appear inside the chat.
            # DALL-E images usually get an aria-label="Download image" button or similar.
            # However, sometimes it takes 30-60 seconds.
            print("  [ChatGPT Agent] Waiting for image generation (this can take 30-60 seconds)...")
            
            # Wait for the image to generate
            image_selector = "img[alt*='Generated image']"
            
            try:
                await page.wait_for_selector(image_selector, timeout=90000)
            except PlaywrightTimeoutError:
                print("  ⚠️ [ChatGPT Agent] Timed out waiting for the image to appear. Generation might have failed.")
                return False
                
            print("  [ChatGPT Agent] Image generated! Extracting and downloading...")
            
            # 4. Extract image URL and download it
            try:
                elements = await page.locator(image_selector).all()
                if not elements:
                    print("  ⚠️ [ChatGPT Agent] No images found.")
                    return False
                    
                img_url = await elements[-1].get_attribute("src")
                print(f"  [ChatGPT Agent] Found image URL, downloading...")
                
                # Fetch image using browser context to maintain auth/cookies
                response = await page.context.request.get(img_url)
                image_data = await response.body()
                
                with open(output_path, "wb") as f:
                    f.write(image_data)
                    
                print(f"  ✓ ChatGPT Image saved to: {output_path}")
                return True
                
            except Exception as e:
                print(f"  ⚠️ [ChatGPT Agent] Failed to download image from URL: {e}")
                return False
            
        except Exception as e:
            print(f"  ⚠️ ChatGPT Agent Error: {e}")
            return False
            
        finally:
            await context.close()


def generate_image_via_chatgpt(prompt: str, output_path: str, reference_image_path: str = None) -> str:
    """
    Synchronous wrapper to run the deterministic playwright agent.
    """
    try:
        success = asyncio.run(run_chatgpt_agent(prompt, output_path, reference_image_path))
        if success:
            return output_path
        return None
    except Exception as e:
        print(f"  ⚠️ ChatGPT Execution Error: {e}")
        return None

if __name__ == "__main__":
    # Test script
    import sys
    # Fix for windows event loop
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    out = generate_image_via_chatgpt("A futuristic space city", str(Path(__file__).parent.parent / "test_download.jpg"))
    print(out)
