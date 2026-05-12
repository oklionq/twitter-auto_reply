"""
Interaction Engine - handles Like/RT/Reply decisions with probability logic
GHOST EXPERT: Enhanced with config integration and Like-before-Reply
"""
import random
import asyncio
from typing import Dict, Literal, Optional
from loguru import logger
from datetime import datetime
from src.utils.config_loader import config_loader


class InteractionEngine:
    """
    Ghost Expert interaction logic:
    - ALWAYS Like before any action (Reply/RT)
    - 70% Reply / 20% RT / 10% Just Like
    - High-signal accounts get RT priority
    - Human-like delays between actions
    """

    def __init__(self):
        # Load high-signal accounts from config
        self.rt_worthy_accounts = config_loader.get_high_signal_accounts()
        logger.info(f"Loaded {len(self.rt_worthy_accounts)} high-signal accounts from config")

    def decide_action(self, tweet: Dict) -> Literal['reply', 'retweet', 'like_only']:
        """
        Decide what action to take on a SIGNAL tweet
        ✅ GHOST EXPERT: Considers tweet author for RT priority

        Args:
            tweet: Tweet data dict with 'author' field

        Returns:
            'reply' (70%), 'retweet' (20%), or 'like_only' (10%)
        """
        # Check if RT-worthy account (boost RT probability)
        is_high_signal = self.should_retweet(tweet)

        if is_high_signal:
            # High-signal accounts: 50% Reply / 40% RT / 10% Like
            rand = random.random()
            if rand < 0.50:
                action = 'reply'
            elif rand < 0.90:  # 0.50 + 0.40
                action = 'retweet'
            else:
                action = 'like_only'
            logger.info(f"🎲 High-signal action: {action.upper()} (roll: {rand:.2f})")
        else:
            # Normal accounts: 70% Reply / 20% RT / 10% Like
            rand = random.random()
            if rand < 0.70:
                action = 'reply'
            elif rand < 0.90:  # 0.70 + 0.20
                action = 'retweet'
            else:
                action = 'like_only'
            logger.info(f"🎲 Action decision: {action.upper()} (roll: {rand:.2f})")

        return action

    def should_retweet(self, tweet: Dict) -> bool:
        """
        Check if tweet is RT-worthy (major news from verified sources)
        ✅ GHOST EXPERT: Uses config for high-signal accounts

        Args:
            tweet: Tweet data dict

        Returns:
            True if tweet should be retweeted
        """
        author = tweet['author'].lower()

        # Check if from RT-worthy account (from config)
        for account in self.rt_worthy_accounts:
            if account.lower() in author:
                logger.info(f"⭐ RT-worthy account detected: @{tweet['author']}")
                return True

        # Check if it's major news (high engagement)
        views = tweet.get('views', 0)
        likes = tweet.get('likes', 0)

        if views > 100000 and likes > 1000:
            logger.info(f"⭐ High engagement detected: {views:,} views, {likes:,} likes")
            return True

        return False

    @staticmethod
    async def simulate_reading_time(min_seconds: int = 5, max_seconds: int = 15):
        """
        Simulate human reading time before taking action

        Args:
            min_seconds: Minimum reading time
            max_seconds: Maximum reading time
        """
        read_time = random.uniform(min_seconds, max_seconds)
        logger.debug(f"📖 Simulating reading time: {read_time:.1f}s")
        await asyncio.sleep(read_time)

    @staticmethod
    def is_active_hours() -> bool:
        """
        Check if current time is within active hours (09:00 - 23:00 local time)

        Returns:
            True if within active hours
        """
        current_hour = datetime.now().hour

        if 9 <= current_hour < 23:
            return True
        else:
            logger.warning(f"⏰ Outside active hours (current: {current_hour}:00, active: 09:00-23:00)")
            return False

    @staticmethod
    def get_next_check_delay() -> int:
        """
        Get randomized delay for next feed check (8-12 minutes)

        Returns:
            Delay in seconds
        """
        delay_minutes = random.uniform(8, 12)
        delay_seconds = int(delay_minutes * 60)

        logger.info(f"⏱️ Next check in {delay_minutes:.1f} minutes ({delay_seconds}s)")
        return delay_seconds

    @staticmethod
    def should_navigate_randomly() -> bool:
        """
        Decide if should navigate to Notifications/Explore (every 5-7 tweets)

        Returns:
            True if should navigate (20% chance per tweet)
        """
        return random.random() < 0.20  # ~1 in 5 tweets

    @staticmethod
    def get_random_navigation_target() -> Literal['notifications', 'explore']:
        """
        Get random navigation target

        Returns:
            'notifications' or 'explore'
        """
        return random.choice(['notifications', 'explore'])
