"""
Import cookies from browser export to Playwright session
"""
import json
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright


async def import_cookies():
    """Import cookies from X.txt and save to Playwright persistent context"""

    # Read cookies from desktop
    cookies_file = Path(r"C:\Users\Georgijs Kolobovs\Desktop\X.txt")
    with open(cookies_file, 'r') as f:
        browser_cookies = json.load(f)

    print(f"Loaded {len(browser_cookies)} cookies from file")

    # Convert browser export format to Playwright format
    playwright_cookies = []
    for cookie in browser_cookies:
        pw_cookie = {
            'name': cookie['name'],
            'value': cookie['value'],
            'domain': cookie['domain'],
            'path': cookie['path'],
            'secure': cookie['secure'],
            'httpOnly': cookie['httpOnly'],
        }

        # Add expiration if present
        if 'expirationDate' in cookie and cookie['expirationDate']:
            pw_cookie['expires'] = int(cookie['expirationDate'])

        # Add sameSite if present
        if 'sameSite' in cookie and cookie['sameSite']:
            sameSite = cookie['sameSite']
            if sameSite == 'no_restriction':
                pw_cookie['sameSite'] = 'None'
            elif sameSite in ['lax', 'strict']:
                pw_cookie['sameSite'] = sameSite.capitalize()

        playwright_cookies.append(pw_cookie)

    print(f"Converted to {len(playwright_cookies)} Playwright cookies")

    # Initialize Playwright and add cookies to persistent context
    playwright = await async_playwright().start()

    session_path = Path("data/browser_session")
    session_path.mkdir(parents=True, exist_ok=True)

    print(f"Creating persistent context at: {session_path}")

    # Launch persistent context
    context = await playwright.chromium.launch_persistent_context(
        user_data_dir=str(session_path),
        headless=False,
        viewport={'width': 1920, 'height': 1080},
    )

    # Add cookies
    await context.add_cookies(playwright_cookies)
    print("[OK] Cookies added to persistent context")

    # Test by navigating to X
    page = context.pages[0] if context.pages else await context.new_page()
    print("Navigating to x.com/home to verify login...")
    await page.goto('https://x.com/home', wait_until='domcontentloaded')
    await asyncio.sleep(5)

    current_url = page.url
    if 'login' in current_url:
        print("[ERROR] Still on login page - cookies may be invalid or expired")
    else:
        print(f"[SUCCESS] Successfully logged in! Current URL: {current_url}")

    # Wait a bit to ensure session is saved
    print("\n[INFO] Waiting 3 seconds to ensure session is saved...")
    await asyncio.sleep(3)

    await context.close()
    await playwright.stop()

    print("[SUCCESS] Session saved! Bot will now use these cookies automatically.")


if __name__ == "__main__":
    asyncio.run(import_cookies())
