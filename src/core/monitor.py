"""
Twitter monitoring service that runs in background
"""
import asyncio
import random
from typing import Optional
from loguru import logger
from src.database.database import Database
from src.core.scraper import PlaywrightFeedScraper
from src.utils.config import Config
from src.utils.utils import RateLimiter, ErrorHandler, SessionManager
from src.filters.filters import TweetFilters
from src.filters.advanced_filters import AdvancedTweetFilters
from src.core.interaction_engine import InteractionEngine


class TwitterMonitor:
    def __init__(self, db: Database, playwright_scraper: PlaywrightFeedScraper, telegram_bot, openai_client):
        self.db = db
        self.playwright_scraper = playwright_scraper
        self.telegram_bot = telegram_bot
        self.openai = openai_client
        self.is_running = False
        self.monitor_task: Optional[asyncio.Task] = None
        self.pending_tweets = {}  # Store tweet data for approval callbacks
        self.pending_tweets_timestamps = {}  # ✅ NEW: Track when tweets were sent for approval
        self.timeout_check_task: Optional[asyncio.Task] = None  # ✅ NEW: Background task for timeout checks
        self.rate_limiter = RateLimiter()
        self.session_manager = SessionManager()
        self.error_handler = ErrorHandler()
        self.interaction_engine = InteractionEngine()  # ✅ FIX: Initialize interaction engine

        # Initialize advanced filters with GPT evaluation
        self.advanced_filters = AdvancedTweetFilters(
            openai_api_key=Config.OPENAI_API_KEY,
            model=Config.OPENAI_MODEL
        )
        logger.info("Advanced filters initialized (3-layer system with GPT evaluation)")

    async def start(self):
        """Start monitoring Twitter"""
        if self.is_running:
            logger.warning("Monitor is already running")
            return

        self.is_running = True
        self.monitor_task = asyncio.create_task(self._monitor_loop())
        self.timeout_check_task = asyncio.create_task(self._timeout_check_loop())  # ✅ NEW
        logger.info("Twitter monitor started (with timeout checker)")

    async def stop(self):
        """Stop monitoring Twitter"""
        if not self.is_running:
            return

        self.is_running = False

        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass

        if self.timeout_check_task:  # ✅ NEW
            self.timeout_check_task.cancel()
            try:
                await self.timeout_check_task
            except asyncio.CancelledError:
                pass

        logger.info("Twitter monitor stopped")

    async def _monitor_loop(self):
        """Main monitoring loop"""
        logger.info("Starting monitoring loop...")

        while self.is_running:
            try:
                # ✅ NEW: Check if within active hours (09:00 - 23:00)
                if not InteractionEngine.is_active_hours():
                    logger.warning("Outside active hours (09:00-23:00), sleeping for 30 minutes...")
                    await asyncio.sleep(1800)  # 30 minutes
                    continue

                # Check daily limit
                if not self.rate_limiter.can_perform_action():
                    logger.warning(f"Daily limit reached (0/{Config.MAX_REPLIES_PER_DAY})")

                    # Notify admin
                    if self.telegram_bot.admin_chat_id:
                        await self.telegram_bot.bot.send_message(
                            chat_id=self.telegram_bot.admin_chat_id,
                            text=f"⚠️ <b>Daily limit reached</b>\n\n"
                                 f"Posted {Config.MAX_REPLIES_PER_DAY} replies today.\n"
                                 f"Monitoring paused until tomorrow.",
                            parse_mode="HTML"
                        )

                    await asyncio.sleep(3600)  # Wait 1 hour
                    continue

                logger.info("Scraping home feed...")

                # Scrape home feed with error handling (V2: Continuous scroll, no refreshes)
                try:
                    all_tweets = await self.error_handler.retry_with_backoff(
                        lambda: self.playwright_scraper.scrape_home_feed_continuous(limit=50),
                        max_retries=3
                    )
                    self.session_manager.mark_success()
                except Exception as e:
                    error_msg = await self.error_handler.handle_twitter_error(e, "scrape_feed")
                    logger.error(error_msg)
                    self.session_manager.mark_failure()

                    # Check if session is broken - reinitialize if needed
                    if "timeout" in str(e).lower() or "closed" in str(e).lower():
                        logger.warning("Session may be broken, attempting to reinitialize...")
                        try:
                            await self.playwright_scraper.close()
                            await asyncio.sleep(5)
                            await self.playwright_scraper.initialize()
                            logger.success("Playwright session reinitialized")
                        except Exception as reinit_error:
                            logger.error(f"Failed to reinitialize session: {reinit_error}")

                    # Notify admin of error
                    if self.telegram_bot.admin_chat_id:
                        await self.telegram_bot.bot.send_message(
                            chat_id=self.telegram_bot.admin_chat_id,
                            text=f"⚠️ <b>Feed Scraping Error</b>\n\n{error_msg}",
                            parse_mode="HTML"
                        )

                    await asyncio.sleep(300)  # Wait 5 minutes before retry
                    continue

                if not all_tweets:
                    logger.info("No tweets found in feed")
                    await asyncio.sleep(300)
                    continue

                # Filter by freshness
                freshness_hours = int(await self.db.get_setting("feed_freshness_hours") or "3")
                fresh_tweets = await self.playwright_scraper.filter_by_freshness(all_tweets, freshness_hours)

                if fresh_tweets:
                    logger.info(f"Found {len(fresh_tweets)} fresh tweets (<{freshness_hours}h old)")

                    # Process each tweet
                    for tweet in fresh_tweets:
                        if not self.is_running:
                            break

                        # ✅ CRITICAL FIX: Skip if bot is replying to itself OR already interacted
                        bot_username = Config.TWITTER_USERNAME.lower()
                        if tweet['author'].lower() == bot_username:
                            logger.debug(f"Skipping own tweet {tweet['id']}")
                            continue

                        # ✅ NEW: Check if bot has already replied to this tweet
                        already_replied = await self.db.has_replied_to_tweet(tweet['id'])
                        if already_replied:
                            logger.debug(f"Skipping tweet {tweet['id']} - already replied")
                            continue

                        # Check if already processed
                        if await self.db.is_tweet_processed(tweet['id']):
                            logger.debug(f"Tweet {tweet['id']} already processed, skipping")
                            continue

                        # Check rate limit again
                        if not self.rate_limiter.can_perform_action():
                            logger.warning("Daily limit reached during processing")
                            break

                        # ADVANCED FILTERS: 3-layer system (Metrics + Bait + GPT Signal/Noise)
                        logger.info(f"Running advanced filters on tweet {tweet['id']}...")
                        should_process, reason = await self.advanced_filters.should_process_tweet(
                            tweet,
                            min_views=10000
                        )

                        if not should_process:
                            logger.info(f"Tweet {tweet['id']} filtered out: {reason}")
                            await self.db.mark_tweet_processed(
                                tweet_id=tweet['id'],
                                tweet_text=tweet.get('text', ''),
                                tweet_author=tweet.get('author', ''),
                                reply_text='',
                                status='filtered'
                            )
                            continue

                        logger.success(f"Tweet {tweet['id']} passed all filters!")

                        # ✅ NEW: Always LIKE the tweet first (SIGNAL tweets deserve engagement)
                        logger.info(f"👍 Liking tweet {tweet['id']} INLINE (SIGNAL content)...")
                        try:
                            await self.playwright_scraper.like_tweet_inline(tweet['id'])
                            await asyncio.sleep(random.uniform(2, 4))
                        except Exception as e:
                            logger.error(f"Failed to like tweet inline: {e}")

                        # ✅ NEW: Decide action (70% Reply / 20% RT / 10% Just Like)
                        action = self.interaction_engine.decide_action(tweet)

                        if action == 'like_only':
                            logger.info(f"✅ Action: LIKE ONLY - moving to next tweet")
                            await self.db.mark_tweet_processed(tweet['id'])
                            continue

                        elif action == 'retweet':
                            # Check if RT-worthy
                            if self.interaction_engine.should_retweet(tweet):
                                logger.info(f"🔄 Action: RETWEET INLINE - posting RT...")
                                try:
                                    await self.playwright_scraper.retweet_tweet_inline(tweet['id'])
                                    await self.db.mark_tweet_processed(tweet['id'])
                                    await self.db.increment_today_reply_count()
                                    self.rate_limiter.increment_action_count()
                                    logger.success(f"✅ Retweeted tweet {tweet['id']} INLINE")
                                except Exception as e:
                                    logger.error(f"Failed to retweet inline: {e}")
                                continue
                            else:
                                logger.info(f"Tweet not RT-worthy, switching to REPLY")
                                action = 'reply'

                        # action == 'reply'
                        logger.info(f"💬 Action: REPLY - generating response...")

                        # Wait before processing
                        await self.rate_limiter.wait_before_action("process_tweet")

                        # Process tweet with error handling
                        try:
                            await self._process_tweet(tweet)
                            self.session_manager.mark_success()
                        except Exception as e:
                            logger.error(f"Error processing tweet {tweet['id']}: {e}")
                            self.session_manager.mark_failure()
                            continue

                        # ✅ NEW: Occasionally navigate to Notifications (hourly check)
                        if InteractionEngine.should_navigate_randomly():
                            nav_target = InteractionEngine.get_random_navigation_target()
                            logger.info(f"🔀 Navigation: {nav_target.upper()}")
                            try:
                                if nav_target == 'notifications':
                                    await self.playwright_scraper.navigate_to_notifications_once_per_hour()
                                else:
                                    # For explore, use simple navigation
                                    await self.playwright_scraper.page.goto('https://x.com/explore', wait_until='domcontentloaded')
                                    await asyncio.sleep(random.uniform(3, 5))
                                    await self.playwright_scraper.page.goto('https://x.com/home', wait_until='domcontentloaded')
                                await asyncio.sleep(random.uniform(3, 6))
                            except Exception as e:
                                logger.error(f"Failed to navigate: {e}")

                else:
                    logger.info("No fresh tweets found in feed")

                # ✅ NEW: Wait 8-12 minutes before next cycle (was 5 minutes)
                delay = InteractionEngine.get_next_check_delay()
                logger.info(f"⏱️ Waiting {delay//60} minutes before next search cycle...")
                await asyncio.sleep(delay)

            except asyncio.CancelledError:
                logger.info("Monitor loop cancelled")
                break
            except Exception as e:
                logger.error(f"Error in monitor loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error

    async def _timeout_check_loop(self):
        """
        ✅ GHOST EXPERT: Background task to check for pending tweets that have timed out (20 minutes)
        Auto-skips tweets that haven't been approved/rejected within 20 minutes
        """
        from datetime import datetime, timedelta

        logger.info("Starting timeout check loop (20-minute auto-skip)...")

        while self.is_running:
            try:
                await asyncio.sleep(60)  # Check every minute

                current_time = datetime.now()
                timeout_threshold = timedelta(minutes=20)  # ✅ Changed from 30 to 20

                # Check all pending tweets for timeout
                timed_out_tweets = []
                for tweet_id, timestamp in list(self.pending_tweets_timestamps.items()):
                    if current_time - timestamp > timeout_threshold:
                        timed_out_tweets.append(tweet_id)

                # Process timed out tweets
                for tweet_id in timed_out_tweets:
                    logger.warning(f"⏰ Tweet {tweet_id} timed out (20 minutes) - auto-skipping")

                    # Remove from pending
                    tweet_data = self.pending_tweets.pop(tweet_id, None)
                    self.pending_tweets_timestamps.pop(tweet_id, None)

                    # Mark as skipped in database
                    if tweet_data:
                        await self.db.mark_tweet_processed(
                            tweet_id=tweet_id,
                            tweet_text=tweet_data['tweet'].get('text', ''),
                            tweet_author=tweet_data['tweet'].get('author', ''),
                            reply_text='',
                            status='timeout_skipped'
                        )

                    # Notify admin
                    if self.telegram_bot.admin_chat_id:
                        try:
                            await self.telegram_bot.bot.send_message(
                                chat_id=self.telegram_bot.admin_chat_id,
                                text=f"⏰ <b>Auto-skipped (20-min timeout)</b>\n\n"
                                     f"Tweet ID: {tweet_id}\n"
                                     f"No response received within 30 minutes.\n"
                                     f"Moving to next tweet.",
                                parse_mode="HTML"
                            )
                        except Exception as e:
                            logger.error(f"Failed to send timeout notification: {e}")

            except asyncio.CancelledError:
                logger.info("Timeout check loop cancelled")
                break
            except Exception as e:
                logger.error(f"Error in timeout check loop: {e}")
                await asyncio.sleep(60)

    async def _process_tweet(self, tweet: dict):
        """
        Process a single tweet - generate reply and send for approval

        Args:
            tweet: Tweet data dictionary
        """
        logger.info(f"Processing tweet {tweet['id']} from @{tweet['author']}")

        try:
            # Generate reply using OpenAI with retry
            logger.info("Generating AI reply...")
            reply_text = await self.error_handler.retry_with_backoff(
                lambda: self.openai.generate_reply(
                    tweet_text=tweet['text'],
                    tweet_author=tweet['author']
                ),
                max_retries=3
            )

            logger.success(f"Generated reply: {reply_text}")

            # Check if auto mode is enabled
            auto_mode = await self.db.get_setting("auto_mode") or "false"

            if auto_mode == "true":
                # Auto mode: post directly without approval
                logger.info("Auto mode enabled, posting reply directly...")

                # Wait before posting
                await self.rate_limiter.wait_before_action("post_reply")

                success = await self.post_approved_reply(tweet['id'], reply_text)

                if success and self.telegram_bot.admin_chat_id:
                    await self.telegram_bot.bot.send_message(
                        chat_id=self.telegram_bot.admin_chat_id,
                        text=f"✅ <b>Auto-posted reply</b>\n\n"
                             f"Tweet from @{tweet['author']}:\n<code>{tweet['text'][:200]}</code>\n\n"
                             f"Reply:\n<code>{reply_text}</code>\n\n"
                             f"🔗 {tweet['url']}",
                        parse_mode="HTML",
                        disable_web_page_preview=True
                    )
            else:
                # Approval mode: send to Telegram for approval
                await self.send_for_approval(tweet, reply_text)

        except Exception as e:
            error_msg = await self.error_handler.handle_openai_error(e, f"generate_reply for {tweet['id']}")
            logger.error(error_msg)

            # Notify admin
            if self.telegram_bot.admin_chat_id:
                await self.telegram_bot.bot.send_message(
                    chat_id=self.telegram_bot.admin_chat_id,
                    text=f"❌ <b>Failed to process tweet</b>\n\n"
                         f"Tweet ID: {tweet['id']}\n"
                         f"Error: {error_msg}",
                    parse_mode="HTML"
                )

    async def send_for_approval(self, tweet: dict, reply_text: str):
        """
        Send tweet and generated reply to Telegram for approval

        Args:
            tweet: Tweet data
            reply_text: Generated reply text
        """
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        from datetime import datetime

        tweet_id = tweet['id']

        # Calculate tweet age
        tweet_time = datetime.fromisoformat(tweet['created_at'])
        if tweet_time.tzinfo:
            tweet_time = tweet_time.replace(tzinfo=None)

        age_minutes = int((datetime.now() - tweet_time).total_seconds() / 60)

        if age_minutes < 60:
            age_str = f"{age_minutes}m ago"
        else:
            age_hours = age_minutes // 60
            age_str = f"{age_hours}h ago"

        # Store tweet data for later use in callbacks
        self.pending_tweets[tweet_id] = {
            'tweet': tweet,
            'reply': reply_text
        }

        # ✅ NEW: Track timestamp for timeout checking
        self.pending_tweets_timestamps[tweet_id] = datetime.now()
        logger.debug(f"Tweet {tweet_id} sent for approval at {datetime.now()}")

        # Create approval keyboard
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Post", callback_data=f"approve_{tweet_id}"),
                InlineKeyboardButton(text="🔄 Regenerate", callback_data=f"regenerate_{tweet_id}")
            ],
            [
                InlineKeyboardButton(text="❌ Skip", callback_data=f"reject_{tweet_id}")
            ]
        ])

        # Enhanced message format with timestamp
        message_text = (
            f"🐦 <b>New Tweet from Feed</b>\n\n"
            f"👤 @{tweet['author']} ({tweet['author_name']})\n"
            f"⏰ Posted: {age_str}\n"
            f"👁 Views: {tweet.get('views', 0):,}\n"
            f"📝 Tweet:\n<code>{tweet['text']}</code>\n\n"
            f"🤖 <b>Generated Reply:</b>\n<code>{reply_text}</code>\n\n"
            f"📊 ❤️ {tweet['likes']} | 🔄 {tweet['retweets']} | 💬 {tweet['replies']}\n"
            f"🔗 {tweet['url']}\n\n"
            f"⏱️ <i>Auto-skip in 30 minutes if no response</i>"
        )

        # Send to admin (we'll get chat_id from first message)
        try:
            await self.telegram_bot.bot.send_message(
                chat_id=self.telegram_bot.admin_chat_id,
                text=message_text,
                reply_markup=keyboard,
                parse_mode="HTML",
                disable_web_page_preview=True
            )
            logger.info(f"Sent tweet {tweet_id} for approval (20-min timeout active)")

        except Exception as e:
            logger.error(f"Failed to send approval message: {e}")

    async def post_approved_reply(self, tweet_id: str, reply_text: str) -> bool:
        """
        Post approved reply to Twitter using Playwright

        Args:
            tweet_id: ID of tweet to reply to
            reply_text: Reply text

        Returns:
            True if successful
        """
        try:
            # Post reply with retry using Playwright (V2: Inline, no navigation)
            success = await self.error_handler.retry_with_backoff(
                lambda: self.playwright_scraper.post_reply_inline(tweet_id, reply_text),
                max_retries=3
            )

            if success:
                # Update database
                await self.db.mark_tweet_processed(
                    tweet_id=tweet_id,
                    tweet_text="",
                    tweet_author="",
                    reply_text=reply_text,
                    status="posted"
                )

                # Increment daily counter
                await self.db.increment_today_reply_count()
                self.rate_limiter.increment_action_count()

                logger.success(f"Reply posted successfully to tweet {tweet_id}")
                self.session_manager.mark_success()
                return True
            else:
                logger.error(f"Failed to post reply to tweet {tweet_id}")
                self.session_manager.mark_failure()
                return False

        except Exception as e:
            error_msg = await self.error_handler.handle_twitter_error(e, f"post_reply to {tweet_id}")
            logger.error(error_msg)
            self.session_manager.mark_failure()

            # Notify admin
            if self.telegram_bot.admin_chat_id:
                await self.telegram_bot.bot.send_message(
                    chat_id=self.telegram_bot.admin_chat_id,
                    text=f"❌ <b>Failed to post reply</b>\n\n"
                         f"Tweet ID: {tweet_id}\n"
                         f"Error: {error_msg}",
                    parse_mode="HTML"
                )

            return False
