"""
Advanced filtering system with 3-step quality check:
1. Metric Check (view count threshold)
2. Bait Blacklist (engagement bait patterns)
3. Signal-to-Noise Ratio (GPT-4o-mini evaluation)
"""
import re
from typing import Dict, Tuple
from loguru import logger
from openai import AsyncOpenAI


class AdvancedTweetFilters:
    """
    Multi-layer filtering system to prevent engagement bait and low-quality tweets
    """

    # Expanded engagement bait patterns (case-insensitive)
    BAIT_PATTERNS = [
        # Direct engagement requests
        r'\bscare\s+me\s+in\s+one\s+word\b',
        r'\bdrop\s+a\s+follow\b',
        r'\bcomment\s+["\']',
        r'\bgiving\s+(it\s+)?away(\s+for\s+free)?\b',
        r'\bcheck\s+(my\s+)?bio\b',
        r'\blink\s+in\s+(my\s+)?bio\b',
        r'\bRT\s+and\s+I\'ll\s+send\b',
        r'\bretweet\s+and\s+I\'ll\b',

        # Lead magnets
        r'\bdistilled\s+.*\s+into\s+a\s+doc\b',
        r'\bfree\s+guide\b',
        r'\bfree\s+template\b',
        r'\bfree\s+course\b',
        r'\bdownload\s+(my\s+)?free\b',
        r'\bget\s+(my\s+)?free\b',

        # Engagement farming
        r'\bdm\s+me\b',
        r'\bcheck\s+my\s+profile\b',
        r'\bclick\s+the\s+link\b',
        r'\btag\s+someone\b',
        r'\bretweet\s+if\b',
        r'\blike\s+if\b',
        r'\bfollow\s+for\s+more\b',
        r'\bfollow\s+me\s+for\b',

        # Giveaways
        r'\bgiveaway\b',
        r'\benter\s+to\s+win\b',
        r'\bwin\s+a\s+free\b',
        r'\bgiving\s+away\b',

        # Thread hooks (often bait)
        r'\bthread\s+\U0001F9F5\b',  # "thread 🧵"
        r'\b\d+\s+things\s+I\s+wish\s+I\s+knew\b',
        r'\bhere\'s\s+what\s+I\s+learned\b',
        r'\beverything\s+you\s+need\s+to\s+know\b',

        # Attention grabbers
        r'\bthis\s+will\s+blow\s+your\s+mind\b',
        r'\byou\s+won\'t\s+believe\b',
        r'\bmost\s+people\s+don\'t\s+know\b',
        r'\bnobody\s+is\s+talking\s+about\b',
    ]

    # High-signal accounts (bypass view threshold)
    HIGH_SIGNAL_ACCOUNTS = [
        # AI Labs
        'openai', 'anthropicai', 'xai', 'googleai', 'deepmind', 'meta',
        'mistralai', 'cohereai', 'huggingface', 'stabilityai',

        # AI Researchers & Leaders
        'sama', 'gdb', 'karpathy', 'ylecun', 'goodfellow_ian',
        'hardmaru', 'drfeifei', 'jeffdean', 'demishassabis',
        'ilyasut', 'giffmana', 'aidan_gomez', 'emollick',

        # Tech Leaders
        'elonmusk', 'satyanadella', 'sundarpichai', 'tim_cook',
        'jeffbezos', 'billgates', 'jack', 'paraga',

        # Builders & Indie Hackers
        'levelsio', 'naval', 'paulg', 'pmarca', 'balajis',
        'dhh', 'patio11', 'swyx', 'dannypostmaa', 'marc_louvion',

        # AI/Tech Journalists
        'karaswisher', 'caseynewton', 'alexeheath', 'zoeschiffer',
        'kyletibbitts', 'parmy', 'benthompson',
    ]

    def __init__(self, openai_api_key: str, model: str = "gpt-4o-mini"):
        """
        Initialize advanced filters with OpenAI client for signal/noise evaluation

        Args:
            openai_api_key: OpenAI API key
            model: Model to use for evaluation (default: gpt-4o-mini for cost efficiency)
        """
        self.openai_client = AsyncOpenAI(api_key=openai_api_key)
        self.model = model

    @staticmethod
    def check_view_threshold(tweet: Dict, min_views: int = 10000) -> Tuple[bool, str]:
        """
        FILTER 1: Check if tweet meets minimum view count

        Args:
            tweet: Tweet data dict with 'views' field
            min_views: Minimum view count (default 10,000)

        Returns:
            (passed, reason) tuple
        """
        views = tweet.get('views', 0)

        if views < min_views:
            logger.info(f"❌ FILTER 1 FAILED: Tweet {tweet['id']} has only {views:,} views (threshold: {min_views:,})")
            return False, f"low_views_{views}"

        logger.info(f"✅ FILTER 1 PASSED: Tweet has {views:,} views")
        return True, "passed_views"

    @staticmethod
    def check_engagement_bait(tweet_text: str) -> Tuple[bool, str]:
        """
        FILTER 2: Detect engagement bait patterns

        Args:
            tweet_text: Tweet content

        Returns:
            (passed, reason) tuple - False if bait detected
        """
        text_lower = tweet_text.lower()

        for pattern in AdvancedTweetFilters.BAIT_PATTERNS:
            if re.search(pattern, text_lower):
                logger.info(f"❌ FILTER 2 FAILED: Engagement bait detected - pattern '{pattern}'")
                return False, f"bait_pattern_{pattern[:20]}"

        logger.info("✅ FILTER 2 PASSED: No engagement bait detected")
        return True, "passed_bait_check"

    async def check_signal_to_noise(self, tweet_text: str, tweet_author: str) -> Tuple[bool, str]:
        """
        FILTER 3: Use GPT-4o-mini to evaluate if tweet provides value or is noise
        STRICT AI-NICHE FOCUS: Must be about AI, LLMs, or Tech

        Args:
            tweet_text: Tweet content
            tweet_author: Tweet author username

        Returns:
            (passed, reason) tuple - False if noise detected
        """
        try:
            evaluation_prompt = f"""Does this tweet provide technical value about AI/LLMs/Tech? Or is it just low-quality engagement bait?

Tweet from @{tweet_author}:
"{tweet_text}"

Answer ONLY 'SIGNAL' or 'NOISE'

SIGNAL = Must mention AI, LLMs (Claude, GPT, Gemini, Perplexity), OpenAI, Anthropic, Google AI, NVIDIA, GPU, Automation, Tech News, Product Launches, Research Findings, Technical Insights, Market Analysis

NOISE = Engagement bait, vague statements, self-promotion without substance, generic motivational content, non-tech topics (politics, sports, entertainment, personal life)

CRITICAL: If tweet does NOT mention AI/LLMs/Tech explicitly, answer NOISE.

Answer:"""

            response = await self.openai_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a quality filter for AI/Tech content. Reply only with SIGNAL or NOISE."},
                    {"role": "user", "content": evaluation_prompt}
                ],
                max_tokens=5,
                temperature=0.2
            )

            answer = response.choices[0].message.content.strip().upper()
            is_signal = "SIGNAL" in answer

            if is_signal:
                logger.info(f"✅ FILTER 3 PASSED: Tweet classified as SIGNAL (AI/Tech content)")
                return True, "signal"
            else:
                logger.info(f"❌ FILTER 3 FAILED: Tweet classified as NOISE (not AI/Tech)")
                return False, "noise"

        except Exception as e:
            logger.error(f"Error in signal/noise evaluation: {e}")
            # Default to True to avoid missing good tweets on API errors
            logger.warning("Defaulting to SIGNAL due to evaluation error")
            return True, "signal_default"

    @staticmethod
    def is_high_signal_account(author: str) -> bool:
        """
        Check if author is a high-signal account (bypasses view threshold)

        Args:
            author: Twitter username (without @)

        Returns:
            True if account is high-signal
        """
        author_lower = author.lower().strip('@')

        for account in AdvancedTweetFilters.HIGH_SIGNAL_ACCOUNTS:
            if account.lower() in author_lower or author_lower in account.lower():
                logger.info(f"⭐ HIGH-SIGNAL ACCOUNT: @{author} (bypassing view threshold)")
                return True

        return False

    async def should_process_tweet(self, tweet: Dict, min_views: int = 10000) -> Tuple[bool, str]:
        """
        Master filter: Run all 3 checks in sequence

        Args:
            tweet: Tweet data dict
            min_views: Minimum view count threshold

        Returns:
            (should_process, reason) tuple
        """
        logger.info(f"\n{'='*60}")
        logger.info(f"FILTERING TWEET {tweet['id']} from @{tweet['author']}")
        logger.info(f"Text: {tweet['text'][:100]}...")
        logger.info(f"{'='*60}")

        # Pre-filter: Skip retweets
        if tweet['text'].startswith('RT @'):
            logger.info("❌ PRE-FILTER: Skipping retweet (no original content)")
            return False, "retweet"

        # Pre-filter: Skip very short tweets
        if len(tweet['text'].strip()) < 20:
            logger.info("❌ PRE-FILTER: Tweet too short (<20 chars)")
            return False, "too_short"

        # FILTER 1: View threshold (skip for high-signal accounts)
        if not self.is_high_signal_account(tweet['author']):
            passed, reason = self.check_view_threshold(tweet, min_views)
            if not passed:
                return False, reason
        else:
            logger.info("⭐ Skipping view threshold for high-signal account")

        # FILTER 2: Engagement bait detection
        passed, reason = self.check_engagement_bait(tweet['text'])
        if not passed:
            return False, reason

        # FILTER 3: Signal-to-noise ratio (GPT evaluation)
        passed, reason = await self.check_signal_to_noise(tweet['text'], tweet['author'])
        if not passed:
            return False, reason

        logger.info(f"✅✅✅ ALL FILTERS PASSED - Tweet {tweet['id']} is ready for reply generation")
        return True, "all_filters_passed"
