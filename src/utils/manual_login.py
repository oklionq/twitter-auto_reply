"""
Manual login helper - run this once to save session
"""
import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright

async def manual_login():
    print("Starting manual login helper...")
    print("Browser will open. Please login manually to X/Twitter.")
    print("After successful login, press Enter in this terminal.")

    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(headless=False)
    context = await browser.new_context(
        viewport={'width': 1920, 'height': 1080},
        user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    )

    page = await context.new_page()
    await page.goto('https://x.com/i/flow/login')

    print("\n" + "="*60)
    print("INSTRUCTIONS:")
    print("1. Login to X/Twitter in the browser window")
    print("2. Wait until you see your home feed")
    print("3. Press Enter here to save the session")
    print("="*60 + "\n")

    input("Press Enter after you've logged in...")

    # Save cookies
    cookies = await context.cookies()
    session_path = Path('./data/playwright_session.json')
    session_path.parent.mkdir(parents=True, exist_ok=True)

    with open(session_path, 'w') as f:
        json.dump(cookies, f)

    print(f"\n✅ Session saved to {session_path}")
    print("You can now run the bot with: python main.py")

    await browser.close()
    await playwright.stop()

if __name__ == "__main__":
    asyncio.run(manual_login())
