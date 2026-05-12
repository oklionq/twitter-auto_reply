"""
Advanced filtering logic for tweet quality and engagement bait detection
"""
import re
from typing import Dict
from loguru import logger


class TweetFilters:
    """Anti-bait and quality filters for tweets"""

    # Engagement bait patterns (case-insensitive)
    BAIT_PATTERNS = [
        r'\bcomment\s+["\']',  # "Comment '...'"
        r'\bdrop\s+a\s+follow\b',  # "Drop a follow"
        r'\bgiving\s+it\s+away\b',  # "I'm giving it away"
        r'\blink\s+in\s+bio\b',  # "Check the link in bio"
        r'\bdistilled\s+.*\s+into\s+a\s+doc\b',  # "I've distilled everything into a doc"
        r'\bdm\s+me\b',  # "DM me"
        r'\bcheck\s+my\s+profile\b',  # "Check my profile"
        r'\bfree\s+guide\b',  # "Free guide"
        r'\bclick\s+the\s+link\b',  # "Click the link"
        r'\btag\s+someone\b',  # "Tag someone"
        r'\bretweet\s+if\b',  # "Retweet if"
        r'\blike\s+if\b',  # "Like if"
        r'\bfollow\s+for\s+more\b',  # "Follow for more"
        r'\bgiveaway\b',  # "Giveaway"
        r'\benter\s+to\s+win\b',  # "Enter to win"
    ]

    # High-signal AI/tech accounts (official labs, researchers, builders)
    HIGH_SIGNAL_ACCOUNTS = [
        'openai', 'anthropicai', 'xai', 'googleai', 'deepmind',
        'sama', 'gdb', 'karpathy', 'ylecun', 'goodfellow_ian',
        'hardmaru', 'drfeifei', 'jeffdean', 'demishassabis',
        'elonmusk', 'satyanadella', 'sundarpichai',
        'levelsio', 'naval', 'paulg', 'pmarca', 'balajis'
    ]

    @staticmethod
    def is_engagement_bait(tweet_text: str) -> bool:
        """
        Detect engagement bait patterns in tweet text

        Args:
            tweet_text: Tweet content

        Returns:
            True if tweet contains bait patterns
        """
        text_lower = tweet_text.lower()

        for pattern in TweetFilters.BAIT_PATTERNS:
            if re.search(pattern, text_lower):
                logger.info(f"Engagement bait detected: pattern '{pattern}' matched")
                return True

        return False

    @staticmethod
    def meets_popularity_threshold(tweet: Dict, min_views: int = 10000) -> bool:
        """
        Check if tweet meets minimum view count threshold

        Args:
            tweet: Tweet data dict with 'views' field
            min_views: Minimum view count (default 10,000)

        Returns:
            True if tweet has enough views
        """
        views = tweet.get('views', 0)

        if views < min_views:
            logger.info(f"Tweet {tweet['id']} has only {views} views (threshold: {min_views})")
            return False

        return True

    @staticmethod
    def is_high_signal_account(author: str) -> bool:
        """
        Check if author is a high-signal account (official labs, researchers, builders)

        Args:
            author: Twitter username (without @)

        Returns:
            True if account is high-signal
        """
        author_lower = author.lower()

        for account in TweetFilters.HIGH_SIGNAL_ACCOUNTS:
            if account in author_lower:
                logger.info(f"High-signal account detected: @{author}")
                return True

        return False

    @staticmethod
    def should_process_tweet(tweet: Dict, min_views: int = 10000) -> tuple[bool, str]:
        """
        Master filter: Check if tweet should be processed

        Args:
            tweet: Tweet data dict
            min_views: Minimum view count threshold

        Returns:
            (should_process, reason) tuple
        """
        # Filter 1: Engagement bait detection
        if TweetFilters.is_engagement_bait(tweet['text']):
            return False, "engagement_bait"

        # Filter 2: Popularity threshold (skip for high-signal accounts)
        if not TweetFilters.is_high_signal_account(tweet['author']):
            if not TweetFilters.meets_popularity_threshold(tweet, min_views):
                return False, "low_views"

        # Filter 3: Empty or very short tweets
        if len(tweet['text'].strip()) < 20:
            return False, "too_short"

        # Filter 4: Retweets (no original content)
        if tweet['text'].startswith('RT @'):
            return False, "retweet"

        return True, "passed"
