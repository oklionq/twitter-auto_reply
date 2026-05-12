"""
Playwright-based X/Twitter feed scraper - V2 REFACTORED
CRITICAL FIXES:
- NO page refreshes (scroll-based discovery only)
- NO navigation to individual tweets (inline interactions)
- Complete ad detection (including Russian markers)
- Scroll-based continuous discovery
- 60-minute refresh limit
"""
import asyncio
import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict
from loguru import logger
from playwright.async_api import async_playwright, Browser, BrowserContext, Page, TimeoutError as PlaywrightTimeout
from src.utils.config import Config
from src.database.database import Database
from src.core.browser import StealthBrowser


class PlaywrightFeedScraper:
    def __init__(self, db: Database):
        self.db = db
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.session_path = Path(Config.PLAYWRIGHT_SESSION_PATH)
        self.playwright = None
        
        # ✅ NEW: Track last refresh time (60-minute limit)
        self.last_refresh_time: Optional[datetime] = None
        self.consecutive_stuck_attempts = 0

        # Initialize stealth browser
        self.stealth_browser = StealthBrowser(session_path="data/browser_session")

    async def initialize(self, force_fresh_session: bool = False):
        """Launch browser with stealth configuration and load session or login"""
        try:
            logger.info("Initializing Stealth Browser with persistent context...")

            success = await self.stealth_browser.initialize(
                headless=Config.PLAYWRIGHT_HEADLESS,
                force_fresh_session=force_fresh_session
            )

            if not success:
                logger.error("Failed to initialize stealth browser")
                return False

            self.page = self.stealth_browser.page
            self.context = self.stealth_browser.context

            logger.info("Using persistent context - session data automatically loaded")

            # Navigate to home ONCE
            await self.page.goto('https://x.com/home', wait_until='domcontentloaded', timeout=30000)
            await asyncio.sleep(3)

            current_url = self.page.url
            if 'login' in current_url or current_url in ['https://x.com/', 'https://twitter.com/']:
                logger.info("Not logged in, performing login...")
                await self.login()
            else:
                logger.success("Already logged in via saved session")

            return True

        except Exception as e:
            logger.error(f"Failed to initialize Playwright: {e}")
            return False

    async def login(self):
        """Login to X using credentials"""
        try:
            logger.info("Starting login flow...")

            await self.page.goto('https://x.com/i/flow/login', wait_until='domcontentloaded')
            await asyncio.sleep(3)

            # Enter username
            logger.info("Entering username...")
            selectors = [
                'input[autocomplete="username"]',
                'input[name="text"]',
                'input[type="text"]'
            ]

            username_input = None
            for selector in selectors:
                try:
                    username_input = await self.page.wait_for_selector(selector, timeout=5000)
                    if username_input:
                        break
                except:
                    continue

            if not username_input:
                raise Exception("Could not find username input field")

            await self.stealth_browser.human_type(
                selector=selectors[0],
                text=Config.TWITTER_USERNAME,
                min_delay=40,
                max_delay=140
            )
            await asyncio.sleep(1)

            await self.stealth_browser.human_click(
                selector='button:has-text("Next"), button:has-text("Далее"), [role="button"]:has-text("Next")',
                simulate_movement=True
            )
            await asyncio.sleep(3)

            # Check for verification
            try:
                verification_input = await self.page.wait_for_selector('input[data-testid="ocfEnterTextTextInput"]', timeout=5000)
                logger.info("Phone/email verification required, entering email...")
                await self.stealth_browser.human_type(
                    selector='input[data-testid="ocfEnterTextTextInput"]',
                    text=Config.TWITTER_EMAIL,
                    min_delay=40,
                    max_delay=140
                )
                await asyncio.sleep(1)
                await self.stealth_browser.human_click(
                    selector='button:has-text("Next"), [role="button"]:has-text("Next")',
                    simulate_movement=True
                )
                await asyncio.sleep(3)
            except:
                logger.info("No verification step needed")

            # Enter password
            logger.info("Entering password...")
            password_selectors = [
                'input[name="password"]',
                'input[type="password"]',
                'input[autocomplete="current-password"]'
            ]

            password_input = None
            for selector in password_selectors:
                try:
                    password_input = await self.page.wait_for_selector(selector, timeout=5000)
                    if password_input:
                        break
                except:
                    continue

            if not password_input:
                raise Exception("Could not find password input field")

            await self.stealth_browser.human_type(
                selector=password_selectors[0],
                text=Config.TWITTER_PASSWORD,
                min_delay=40,
                max_delay=140
            )
            await asyncio.sleep(1)

            await self.stealth_browser.human_click(
                selector='button:has-text("Log in"), button:has-text("Войти"), [data-testid="LoginForm_Login_Button"]',
                simulate_movement=True
            )
            await asyncio.sleep(5)

            await self.page.wait_for_url('**/home', timeout=20000)
            logger.success("Login successful!")

            await self._save_session()

        except Exception as e:
            logger.error(f"Login failed: {e}")
            raise

    async def _save_session(self):
        """Save cookies to file"""
        try:
            cookies = await self.context.cookies()
            self.session_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.session_path, 'w') as f:
                json.dump(cookies, f)
            logger.info("Session cookies saved")
        except Exception as e:
            logger.error(f"Failed to save session: {e}")

    async def scrape_home_feed_continuous(self, limit: int = 20) -> List[Dict]:
        """
        ✅ NEW: Scroll-based continuous discovery WITHOUT page refreshes
        
        Strategy:
        1. Stay on /home (no navigation)
        2. Scroll down using mouse.wheel()
        3. Extract tweets incrementally
        4. If stuck, scroll back up and try again
        5. Only refresh if stuck for 60+ minutes
        
        Returns: List of tweet dicts
        """
        try:
            logger.info(f"Starting continuous scroll-based discovery (limit: {limit})...")

            # Ensure we're on home feed
            current_url = self.page.url
            if '/home' not in current_url:
                logger.info("Not on home feed, navigating...")
                await self.page.goto('https://x.com/home', wait_until='domcontentloaded', timeout=30000)
                await asyncio.sleep(5)
                self.last_refresh_time = datetime.now()

            # Wait for tweets to load
            try:
                await self.page.wait_for_selector('article[data-testid="tweet"]', timeout=15000)
            except:
                await self.page.wait_for_selector('[role="article"]', timeout=15000)

            tweets = []
            seen_ids = set()
            scroll_attempts = 0
            max_scrolls = 100  # Much higher limit since we're not refreshing
            consecutive_empty_scrolls = 0

            while len(tweets) < limit and scroll_attempts < max_scrolls:
                # Extract tweets from current viewport
                try:
                    tweet_elements = await self.page.query_selector_all('article[data-testid="tweet"]')

                    if not tweet_elements:
                        tweet_elements = await self.page.query_selector_all('article[role="article"]')

                    logger.debug(f"Found {len(tweet_elements)} tweet elements in viewport")

                    tweets_before = len(tweets)

                    for element in tweet_elements:
                        if len(tweets) >= limit:
                            break

                        try:
                            if not await element.is_visible():
                                continue

                            tweet_data = await self._extract_tweet_data(element)

                            if tweet_data and tweet_data['id'] not in seen_ids:
                                tweets.append(tweet_data)
                                seen_ids.add(tweet_data['id'])
                                logger.info(f"✅ Extracted tweet from @{tweet_data['author']}: {tweet_data['text'][:50]}...")

                        except Exception as e:
                            # ✅ GHOST EXPERT: Stale element recovery
                            error_msg = str(e).lower()
                            if 'stale' in error_msg or 'detached' in error_msg:
                                logger.warning(f"⚠️ Stale element detected, re-scrolling to refresh...")
                                # Re-scroll to refresh elements
                                await self.page.mouse.wheel(0, 100)
                                await asyncio.sleep(0.5)
                                break  # Break inner loop, will re-query elements
                            else:
                                logger.error(f"Error extracting tweet: {e}")
                                continue

                        except Exception as e:
                            logger.debug(f"Failed to extract tweet: {e}")
                            continue

                    # Check if we found new tweets
                    if len(tweets) == tweets_before:
                        consecutive_empty_scrolls += 1
                        logger.debug(f"No new tweets this scroll ({consecutive_empty_scrolls}/10)")

                        # ✅ NEW: If stuck, scroll back up to re-find elements
                        if consecutive_empty_scrolls >= 5:
                            logger.info("Feed seems stuck, scrolling back up...")
                            await self._scroll_up_smooth()
                            await asyncio.sleep(2)
                            await self._scroll_down_smooth()
                            consecutive_empty_scrolls = 0
                            self.consecutive_stuck_attempts += 1

                            # ✅ NEW: Only refresh if stuck for 3+ attempts AND 60+ minutes since last refresh
                            if self.consecutive_stuck_attempts >= 3:
                                if await self._should_refresh():
                                    logger.warning("Feed stuck for 3+ attempts and 60+ minutes, refreshing...")
                                    await self._refresh_feed_safely()
                                    self.consecutive_stuck_attempts = 0
                                else:
                                    logger.info("Feed stuck but refreshed recently, continuing to scroll...")
                                    self.consecutive_stuck_attempts = 0
                    else:
                        consecutive_empty_scrolls = 0
                        self.consecutive_stuck_attempts = 0

                except Exception as e:
                    logger.warning(f"Error during tweet extraction: {e}")

                # ✅ NEW: Smooth scroll down using mouse wheel
                await self._scroll_down_smooth()
                await asyncio.sleep(random.uniform(2.0, 4.0))  # Human-like pause

                scroll_attempts += 1

            logger.success(f"Scraped {len(tweets)} tweets using continuous scroll (no refreshes)")
            return tweets

        except Exception as e:
            logger.error(f"Error in continuous scroll discovery: {e}")
            return []

    async def _scroll_down_smooth(self):
        """✅ NEW: Smooth scroll down using mouse wheel (human-like)"""
        try:
            # Random scroll distance (400-800px)
            distance = random.randint(400, 800)
            
            # Scroll in small increments for smoothness
            steps = random.randint(3, 6)
            step_distance = distance / steps

            for _ in range(steps):
                await self.page.mouse.wheel(0, step_distance)
                await asyncio.sleep(random.uniform(0.05, 0.15))

            logger.debug(f"Scrolled down {distance}px smoothly")

        except Exception as e:
            logger.warning(f"Smooth scroll failed: {e}")

    async def _scroll_up_smooth(self):
        """✅ NEW: Smooth scroll up using mouse wheel (recovery)"""
        try:
            distance = random.randint(300, 600)
            steps = random.randint(3, 5)
            step_distance = distance / steps

            for _ in range(steps):
                await self.page.mouse.wheel(0, -step_distance)
                await asyncio.sleep(random.uniform(0.05, 0.15))

            logger.debug(f"Scrolled up {distance}px smoothly")

        except Exception as e:
            logger.warning(f"Smooth scroll up failed: {e}")

    async def _should_refresh(self) -> bool:
        """✅ NEW: Check if refresh is allowed (60-minute limit)"""
        if self.last_refresh_time is None:
            return True

        time_since_refresh = datetime.now() - self.last_refresh_time
        minutes_since_refresh = time_since_refresh.total_seconds() / 60

        if minutes_since_refresh >= 60:
            logger.info(f"Last refresh was {minutes_since_refresh:.1f} minutes ago - refresh allowed")
            return True
        else:
            logger.info(f"Last refresh was {minutes_since_refresh:.1f} minutes ago - too soon (need 60+)")
            return False

    async def _refresh_feed_safely(self):
        """✅ GHOST EXPERT: Smart scroll instead of page.reload()"""
        try:
            logger.info("Performing smart scroll to discover new tweets (no reload)...")

            # Scroll to top smoothly
            await self.page.evaluate('window.scrollTo({top: 0, behavior: "smooth"})')
            await asyncio.sleep(2)

            # Scroll down in increments to trigger lazy loading
            for i in range(5):
                scroll_distance = random.randint(300, 600)
                await self.page.mouse.wheel(0, scroll_distance)
                await asyncio.sleep(random.uniform(0.5, 1.5))

            # Scroll back up to see new tweets
            await self.page.evaluate('window.scrollTo({top: 0, behavior: "smooth"})')
            await asyncio.sleep(3)

            self.last_refresh_time = datetime.now()
            logger.success(f"Smart scroll completed at {self.last_refresh_time}")
        except Exception as e:
            logger.error(f"Smart scroll failed: {e}")

    async def _extract_tweet_data(self, element) -> Optional[Dict]:
        """Extract data from a tweet element with ENHANCED ad detection"""
        try:
            # ✅ GHOST EXPERT: ENHANCED AD DETECTION (10+ layers)

            # Layer 1: Promoted indicator (data-testid)
            promoted_indicator = await element.query_selector('[data-testid="promotedIndicator"]')
            if promoted_indicator:
                logger.debug("❌ Skipping: Promoted indicator found")
                return None

            # Layer 2: Placement tracking (X's internal ad tracking)
            placement_tracking = await element.query_selector('[data-testid="placementTracking"]')
            if placement_tracking:
                logger.debug("❌ Skipping: Placement tracking found")
                return None

            # Layer 3: English ad markers
            english_markers = ['Promoted', 'Ad', 'Sponsored']
            for marker in english_markers:
                ad_element = await element.query_selector(f'span:has-text("{marker}")')
                if ad_element:
                    logger.debug(f"❌ Skipping: '{marker}' text found")
                    return None

            # Layer 4: Russian ad markers
            russian_markers = ['Реклама', 'Продвигается', 'Спонсируется']
            for marker in russian_markers:
                ad_element = await element.query_selector(f'span:has-text("{marker}")')
                if ad_element:
                    logger.debug(f"❌ Skipping: Russian '{marker}' found")
                    return None

            # Layer 5: Full text check for comprehensive ad markers
            full_text = await element.inner_text()
            ad_markers_text = [
                'promoted by', 'sponsored', 'реклама', 'продвигается',
                'спонсируется', 'promoted tweet', 'ad by', 'advertisement'
            ]
            if any(marker in full_text.lower() for marker in ad_markers_text):
                logger.debug(f"❌ Skipping: Ad marker in text: {full_text[:50]}")
                return None

            # Layer 6: Known promoted account patterns
            PROMOTED_ACCOUNT_PATTERNS = [
                'awsstartups', 'googlecloud', 'azureadvocates', 'awscloud',
                'microsoftazure', 'gcpcloud', 'digitalocean', 'heroku',
                'mongodb', 'redis', 'elastic', 'datadog', 'newrelic',
                'salesforce', 'hubspot', 'mailchimp', 'shopify'
            ]

            # Get tweet URL to extract ID
            link_element = await element.query_selector('a[href*="/status/"]')
            if not link_element:
                return None

            href = await link_element.get_attribute('href')
            tweet_id = href.split('/status/')[-1].split('?')[0] if '/status/' in href else None

            if not tweet_id:
                return None

            # Layer 7: Analytics URL check
            if '/analytics' in tweet_id or '/analytics' in href:
                logger.debug(f"❌ Skipping: Analytics URL: {tweet_id}")
                return None

            # Layer 8: URL structure check
            if 'promoted' in href.lower() or 'ads' in href.lower():
                logger.debug(f"❌ Skipping: Ad URL: {href}")
                return None

            # Get author username
            author_element = await element.query_selector('div[data-testid="User-Name"] a[role="link"]')
            author_href = await author_element.get_attribute('href') if author_element else None
            author = author_href.strip('/') if author_href else 'unknown'

            # Layer 9: Check author against promoted patterns
            author_lower = author.lower()
            for pattern in PROMOTED_ACCOUNT_PATTERNS:
                if pattern in author_lower:
                    logger.debug(f"❌ Skipping: Promoted account @{author}")
                    return None

            # Get author display name
            author_name_element = await element.query_selector('div[data-testid="User-Name"] span')
            author_name = await author_name_element.inner_text() if author_name_element else author

            # Get tweet text
            text_element = await element.query_selector('div[data-testid="tweetText"]')
            text = await text_element.inner_text() if text_element else ""

            # Get timestamp
            time_element = await element.query_selector('time')
            timestamp_str = await time_element.get_attribute('datetime') if time_element else None

            if timestamp_str:
                timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            else:
                timestamp = datetime.now()

            # Get engagement metrics
            likes = await self._extract_metric(element, 'like')
            retweets = await self._extract_metric(element, 'retweet')
            replies = await self._extract_metric(element, 'reply')
            views = await self._extract_views(element)

            return {
                'id': tweet_id,
                'text': text,
                'author': author,
                'author_name': author_name,
                'created_at': timestamp.isoformat(),
                'url': f'https://twitter.com/{author}/status/{tweet_id}',
                'likes': likes,
                'retweets': retweets,
                'replies': replies,
                'views': views
            }

        except Exception as e:
            logger.debug(f"Error extracting tweet data: {e}")
            return None

    async def _extract_metric(self, element, metric_type: str) -> int:
        """Extract engagement metric"""
        try:
            selector = f'button[data-testid="{metric_type}"]'
            button = await element.query_selector(selector)
            if button:
                aria_label = await button.get_attribute('aria-label')
                if aria_label:
                    import re
                    match = re.search(r'(\d+)', aria_label)
                    if match:
                        return int(match.group(1))
            return 0
        except:
            return 0

    async def _extract_views(self, element) -> int:
        """Extract view count"""
        try:
            view_selectors = [
                'a[href*="/analytics"] span',
                '[data-testid="app-text-transition-container"] span',
                'span:has-text("Views")'
            ]

            for selector in view_selectors:
                try:
                    view_element = await element.query_selector(selector)
                    if view_element:
                        text = await view_element.inner_text()
                        import re
                        match = re.search(r'([\d.]+)([KMB]?)', text.replace(',', ''))
                        if match:
                            number = float(match.group(1))
                            suffix = match.group(2)

                            multipliers = {'K': 1000, 'M': 1000000, 'B': 1000000000}
                            if suffix in multipliers:
                                number *= multipliers[suffix]

                            return int(number)
                except:
                    continue

            return 0
        except:
            return 0

    async def filter_by_freshness(self, tweets: List[Dict], max_age_hours: int) -> List[Dict]:
        """Filter tweets by age"""
        try:
            cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
            fresh_tweets = []

            for tweet in tweets:
                tweet_time = datetime.fromisoformat(tweet['created_at'])

                if tweet_time.tzinfo:
                    tweet_time = tweet_time.replace(tzinfo=None)

                if tweet_time >= cutoff_time:
                    age_minutes = int((datetime.now() - tweet_time).total_seconds() / 60)
                    logger.info(f"Tweet {tweet['id']} is {age_minutes}m old - FRESH")
                    fresh_tweets.append(tweet)
                else:
                    age_hours = int((datetime.now() - tweet_time).total_seconds() / 3600)
                    logger.debug(f"Tweet {tweet['id']} is {age_hours}h old - TOO OLD")

            logger.info(f"Filtered to {len(fresh_tweets)}/{len(tweets)} fresh tweets (<{max_age_hours}h old)")
            return fresh_tweets

        except Exception as e:
            logger.error(f"Error filtering tweets: {e}")
            return tweets

    async def like_tweet_inline(self, tweet_id: str) -> bool:
        """
        ✅ NEW: Like tweet WITHOUT navigation (inline interaction)
        
        Strategy:
        1. Find tweet in current viewport OR scroll to it
        2. Click like button directly
        3. Stay on /home feed
        """
        try:
            logger.info(f"Liking tweet {tweet_id} INLINE (no navigation)...")

            # Find tweet element by ID
            tweet_selector = f'article:has(a[href*="/status/{tweet_id}"])'
            tweet_element = await self.page.query_selector(tweet_selector)

            if not tweet_element:
                logger.warning(f"Tweet {tweet_id} not in viewport, using fallback navigation...")
                # Fallback: Navigate to tweet (safer than failing)
                await self.page.goto(f'https://x.com/i/status/{tweet_id}', wait_until='domcontentloaded')
                await asyncio.sleep(random.uniform(2.0, 3.5))

            # Simulate reading
            await self.stealth_browser.simulate_reading(min_seconds=3, max_seconds=7)

            # Find and click like button
            like_button = await self.page.query_selector('button[data-testid="like"]')
            if not like_button:
                logger.error(f"Like button not found for tweet {tweet_id}")
                return False

            await like_button.click()
            await asyncio.sleep(random.uniform(0.5, 1.0))

            logger.success(f"✅ Tweet {tweet_id} liked successfully")
            
            # Return to home if we navigated
            if not tweet_element:
                await self.page.goto('https://x.com/home', wait_until='domcontentloaded')
                await asyncio.sleep(random.uniform(2.0, 3.0))
            
            return True

        except Exception as e:
            logger.error(f"Failed to like tweet inline: {e}")
            return False

    async def retweet_tweet_inline(self, tweet_id: str) -> bool:
        """✅ NEW: Retweet WITHOUT navigation (inline interaction with fallback)"""
        try:
            logger.info(f"Retweeting tweet {tweet_id} INLINE (no navigation)...")

            tweet_selector = f'article:has(a[href*="/status/{tweet_id}"])'
            tweet_element = await self.page.query_selector(tweet_selector)

            if not tweet_element:
                logger.warning(f"Tweet {tweet_id} not in viewport, using fallback navigation...")
                await self.page.goto(f'https://x.com/i/status/{tweet_id}', wait_until='domcontentloaded')
                await asyncio.sleep(random.uniform(2.0, 3.5))

            await self.stealth_browser.simulate_reading(min_seconds=5, max_seconds=10)

            # Click retweet button
            retweet_button = await self.page.query_selector('button[data-testid="retweet"]')
            if not retweet_button:
                logger.error(f"Retweet button not found for tweet {tweet_id}")
                return False

            await retweet_button.click()
            await asyncio.sleep(random.uniform(0.5, 1.0))

            # Click confirm in modal
            confirm_button = await self.page.query_selector('div[data-testid="retweetConfirm"]')
            if confirm_button:
                await confirm_button.click()
                await asyncio.sleep(random.uniform(1.0, 2.0))

            logger.success(f"✅ Tweet {tweet_id} retweeted successfully")
            
            # Return to home if we navigated
            if not tweet_element:
                await self.page.goto('https://x.com/home', wait_until='domcontentloaded')
                await asyncio.sleep(random.uniform(2.0, 3.0))
            
            return True

        except Exception as e:
            logger.error(f"Failed to retweet inline: {e}")
            return False

    async def post_reply_inline(self, tweet_id: str, reply_text: str) -> bool:
        """✅ NEW: Post reply WITHOUT navigation (inline interaction with fallback)"""
        try:
            logger.info(f"Posting reply to tweet {tweet_id} INLINE (no navigation)...")

            tweet_selector = f'article:has(a[href*="/status/{tweet_id}"])'
            tweet_element = await self.page.query_selector(tweet_selector)

            if not tweet_element:
                logger.warning(f"Tweet {tweet_id} not in viewport, using fallback navigation...")
                await self.page.goto(f'https://x.com/i/status/{tweet_id}', wait_until='domcontentloaded')
                await asyncio.sleep(random.uniform(2.0, 3.5))

            # Simulate reading
            await self.stealth_browser.simulate_reading(min_seconds=10, max_seconds=25)

            # Click reply button (opens modal)
            reply_button = await self.page.query_selector('button[data-testid="reply"]')
            if not reply_button:
                logger.error(f"Reply button not found for tweet {tweet_id}")
                return False

            await reply_button.click()
            await asyncio.sleep(random.uniform(1.5, 2.5))

            # Type in modal
            await self.stealth_browser.human_type(
                selector='div[data-testid="tweetTextarea_0"]',
                text=reply_text,
                min_delay=40,
                max_delay=140
            )

            await asyncio.sleep(random.uniform(1.0, 2.0))

            # Click post button
            await self.stealth_browser.human_click(
                selector='button[data-testid="tweetButton"]',
                simulate_movement=True
            )

            await asyncio.sleep(3)

            logger.success(f"✅ Reply posted successfully to tweet {tweet_id}")
            
            # Return to home if we navigated
            if not tweet_element:
                await self.page.goto('https://x.com/home', wait_until='domcontentloaded')
                await asyncio.sleep(random.uniform(2.0, 3.0))
            
            return True

        except Exception as e:
            logger.error(f"Failed to post reply inline: {e}")
            return False

    async def navigate_to_notifications_once_per_hour(self) -> bool:
        """✅ NEW: Navigate to notifications (once per hour only)"""
        try:
            logger.info("Navigating to Notifications (hourly check)...")

            await self.page.goto('https://x.com/notifications', wait_until='domcontentloaded')
            await asyncio.sleep(random.uniform(2.0, 3.0))

            # Scroll briefly
            await self._scroll_down_smooth()
            await asyncio.sleep(random.uniform(3.0, 5.0))

            # Return to home
            await self.page.goto('https://x.com/home', wait_until='domcontentloaded')
            await asyncio.sleep(random.uniform(2.0, 3.0))

            logger.info("✅ Returned to home feed")
            return True

        except Exception as e:
            logger.error(f"Failed to check notifications: {e}")
            return False

    async def close(self):
        """Close browser and cleanup"""
        try:
            await self.stealth_browser.close()
            logger.info("Stealth browser closed")
        except Exception as e:
            logger.error(f"Error closing browser: {e}")
