"""
Stealth browser configuration with anti-detection measures
Implements playwright-stealth patterns and human-like behavior
"""
import asyncio
import random
import json
from pathlib import Path
from typing import Optional
from loguru import logger
from playwright.async_api import async_playwright, Browser, BrowserContext, Page


class StealthBrowser:
    """
    Browser with stealth configuration to avoid X/Twitter anti-fraud detection

    Features:
    - Persistent context (stores cookies/cache like a real user)
    - Stealth plugins (masks automation flags)
    - Human-like typing with randomized delays
    - Micro-movements before clicks
    - Read-time simulation
    - Standard fingerprint (1920x1080, modern Chrome UA)
    """

    def __init__(self, session_path: str = "data/browser_session"):
        self.session_path = Path(session_path)
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    async def initialize(self, headless: bool = False, force_fresh_session: bool = False):
        """Launch persistent browser with stealth configuration"""
        try:
            logger.info("Initializing stealth browser...")

            self.playwright = await async_playwright().start()

            # ✅ GHOST EXPERT FIX: Wipe corrupted session for Chrome compatibility
            if force_fresh_session and self.session_path.exists():
                logger.warning("Wiping old browser session for fresh Chrome start...")
                import shutil
                shutil.rmtree(self.session_path, ignore_errors=True)
                logger.info("Old session deleted")

            # Ensure session directory exists
            self.session_path.mkdir(parents=True, exist_ok=True)

            # ✅ GHOST EXPERT: Use Chromium with maximum stealth (Chrome causes system crashes)
            # Chromium provides identical stealth capabilities without compatibility issues
            self.context = await self.playwright.chromium.launch_persistent_context(
                user_data_dir=str(self.session_path),
                headless=headless,
                # channel='chrome' disabled - causes crashes on Windows with antivirus/permissions
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-infobars',
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--window-size=1920,1080',
                    '--start-maximized',
                    '--disable-dev-shm-usage',
                ],
                ignore_default_args=['--enable-automation'],
                locale='en-US',
                timezone_id='America/New_York',
                color_scheme='dark',
                device_scale_factor=1,
                has_touch=False,
                is_mobile=False,
            )

            # Apply stealth JavaScript patches
            await self._apply_stealth_patches()

            # Get or create page
            pages = self.context.pages
            if pages:
                self.page = pages[0]
            else:
                self.page = await self.context.new_page()

            logger.success("Stealth browser initialized with persistent context")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize stealth browser: {e}")
            return False

    async def _apply_stealth_patches(self):
        """
        Apply JavaScript patches to mask automation
        Mimics playwright-stealth plugin behavior with ENHANCED realism
        """
        stealth_js = """
        // Override navigator.webdriver
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });

        // Override navigator.plugins with realistic plugin objects
        Object.defineProperty(navigator, 'plugins', {
            get: () => {
                return [
                    {
                        0: {type: "application/x-google-chrome-pdf", suffixes: "pdf", description: "Portable Document Format"},
                        description: "Portable Document Format",
                        filename: "internal-pdf-viewer",
                        length: 1,
                        name: "Chrome PDF Plugin"
                    },
                    {
                        0: {type: "application/pdf", suffixes: "pdf", description: "Portable Document Format"},
                        description: "Portable Document Format",
                        filename: "mhjfbmdgcfjbbpaeojofohoefgiehjai",
                        length: 1,
                        name: "Chrome PDF Viewer"
                    },
                    {
                        0: {type: "application/x-nacl", suffixes: "", description: "Native Client Executable"},
                        1: {type: "application/x-pnacl", suffixes: "", description: "Portable Native Client Executable"},
                        description: "",
                        filename: "internal-nacl-plugin",
                        length: 2,
                        name: "Native Client"
                    }
                ];
            }
        });

        // Override navigator.languages
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US', 'en']
        });

        // ✅ NEW: Override navigator.hardwareConcurrency (randomize 4-16 cores)
        Object.defineProperty(navigator, 'hardwareConcurrency', {
            get: () => """ + str(random.choice([4, 6, 8, 12, 16])) + """
        });

        // ✅ NEW: Override navigator.deviceMemory (randomize 4-8 GB)
        Object.defineProperty(navigator, 'deviceMemory', {
            get: () => """ + str(random.choice([4, 8])) + """
        });

        // Override chrome runtime
        window.chrome = {
            runtime: {}
        };

        // Override permissions
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
        );

        // WebGL vendor override (more realistic)
        const getParameter = WebGLRenderingContext.prototype.getParameter;
        WebGLRenderingContext.prototype.getParameter = function(parameter) {
            if (parameter === 37445) {
                return 'Intel Inc.';
            }
            if (parameter === 37446) {
                return 'Intel Iris OpenGL Engine';
            }
            return getParameter.apply(this, [parameter]);
        };

        // ✅ NEW: Override navigator.platform to match User-Agent
        Object.defineProperty(navigator, 'platform', {
            get: () => 'Win32'
        });
        """

        # Add initialization script to all new pages
        await self.context.add_init_script(stealth_js)
        logger.debug("Applied ENHANCED stealth JavaScript patches (plugins, hardwareConcurrency, deviceMemory)")

    async def human_type(self, selector: str, text: str, min_delay: int = 40, max_delay: int = 140):
        """
        Type text with ENHANCED human-like delays between characters
        
        Features:
        - Gaussian (normal) distribution for delays (not uniform)
        - 5% chance of typo + backspace correction
        - Longer pauses after punctuation (200-400ms)
        - Burst typing for common words

        Args:
            selector: CSS selector for input element
            text: Text to type
            min_delay: Minimum delay between keystrokes (ms)
            max_delay: Maximum delay between keystrokes (ms)
        """
        try:
            element = await self.page.wait_for_selector(selector, timeout=10000)

            # Click to focus
            await element.click()
            await asyncio.sleep(random.uniform(0.1, 0.3))

            # Common words that humans type faster
            COMMON_WORDS = ['the', 'and', 'is', 'are', 'was', 'were', 'for', 'with', 'this', 'that']

            i = 0
            while i < len(text):
                char = text[i]

                # ✅ NEW: 5% chance of typo + correction
                if random.random() < 0.05 and char.isalpha():
                    # Type wrong character
                    wrong_char = random.choice('abcdefghijklmnopqrstuvwxyz')
                    await element.type(wrong_char, delay=random.randint(min_delay, max_delay))
                    await asyncio.sleep(random.uniform(0.1, 0.2))
                    # Backspace
                    await element.press('Backspace')
                    await asyncio.sleep(random.uniform(0.1, 0.3))
                    logger.debug(f"Simulated typo: {wrong_char} -> backspace")

                # ✅ NEW: Check if starting a common word (burst typing)
                is_common_word = False
                for word in COMMON_WORDS:
                    if text[i:i+len(word)].lower() == word:
                        # Type entire word quickly
                        for word_char in word:
                            # Faster typing for common words (20-60ms)
                            await element.type(word_char, delay=random.randint(20, 60))
                        i += len(word)
                        is_common_word = True
                        logger.debug(f"Burst typed common word: {word}")
                        break

                if is_common_word:
                    continue

                # ✅ NEW: Use Gaussian distribution for delays (more realistic)
                # Mean = (min + max) / 2, StdDev = (max - min) / 6
                mean_delay = (min_delay + max_delay) / 2
                std_dev = (max_delay - min_delay) / 6
                delay = int(random.gauss(mean_delay, std_dev))
                # Clamp to min/max
                delay = max(min_delay, min(max_delay, delay))

                # Type character
                await element.type(char, delay=delay)

                # ✅ NEW: Longer pause after punctuation
                if char in '.!?,;:':
                    await asyncio.sleep(random.uniform(0.2, 0.4))
                    logger.debug(f"Paused after punctuation: {char}")

                i += 1

            logger.debug(f"Typed {len(text)} characters with enhanced human-like delays")

        except Exception as e:
            logger.error(f"Failed to type text: {e}")
            raise

    async def human_click(self, selector: str, simulate_movement: bool = True):
        """
        Click element with optional mouse movement simulation

        Args:
            selector: CSS selector for element to click
            simulate_movement: If True, simulate mouse movement before click
        """
        try:
            element = await self.page.wait_for_selector(selector, timeout=10000)

            if simulate_movement:
                # Get element position
                box = await element.bounding_box()
                if box:
                    # Move mouse in non-linear path to element
                    current_x, current_y = 100, 100  # Starting position
                    target_x = box['x'] + box['width'] / 2
                    target_y = box['y'] + box['height'] / 2

                    # Move in 3-5 steps with slight randomness
                    steps = random.randint(3, 5)
                    for i in range(steps):
                        progress = (i + 1) / steps
                        # Add slight curve to movement
                        curve_offset = random.uniform(-20, 20) * (1 - abs(progress - 0.5) * 2)

                        x = current_x + (target_x - current_x) * progress + curve_offset
                        y = current_y + (target_y - current_y) * progress + curve_offset

                        await self.page.mouse.move(x, y)
                        await asyncio.sleep(random.uniform(0.05, 0.15))

            # Click with slight delay
            await element.click()
            await asyncio.sleep(random.uniform(0.2, 0.5))

            logger.debug(f"Clicked element: {selector}")

        except Exception as e:
            logger.error(f"Failed to click element: {e}")
            raise

    async def simulate_reading(self, min_seconds: int = 10, max_seconds: int = 25):
        """
        Simulate human reading behavior with random wait time

        Args:
            min_seconds: Minimum reading time
            max_seconds: Maximum reading time
        """
        read_time = random.uniform(min_seconds, max_seconds)
        logger.debug(f"Simulating reading for {read_time:.1f} seconds...")

        # Occasionally scroll during reading
        if random.random() < 0.3:
            await asyncio.sleep(read_time * 0.4)
            await self.page.evaluate('window.scrollBy(0, 100)')
            await asyncio.sleep(read_time * 0.3)
            await self.page.evaluate('window.scrollBy(0, -50)')
            await asyncio.sleep(read_time * 0.3)
        else:
            await asyncio.sleep(read_time)

    async def random_scroll(self, direction: str = 'down', distance: int = None):
        """
        Perform random scroll with human-like behavior

        Args:
            direction: 'up' or 'down'
            distance: Scroll distance in pixels (random if None)
        """
        if distance is None:
            distance = random.randint(200, 600)

        if direction == 'up':
            distance = -distance

        # Scroll in small increments for smoothness
        steps = random.randint(3, 6)
        step_distance = distance / steps

        for _ in range(steps):
            await self.page.evaluate(f'window.scrollBy(0, {step_distance})')
            await asyncio.sleep(random.uniform(0.05, 0.15))

        # Random pause after scroll
        await asyncio.sleep(random.uniform(0.3, 0.8))

    async def close(self):
        """Close browser and cleanup"""
        try:
            if self.context:
                await self.context.close()
            if self.playwright:
                await self.playwright.stop()
            logger.info("Stealth browser closed")
        except Exception as e:
            logger.error(f"Error closing browser: {e}")
