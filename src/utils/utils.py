"""
Rate limiter and anti-ban utilities
"""
import asyncio
import random
from datetime import datetime, timedelta
from loguru import logger
from src.utils.config import Config


class RateLimiter:
    def __init__(self):
        self.last_action_time = None
        self.action_count_today = 0
        self.last_reset_date = datetime.now().date()

    async def wait_before_action(self, action_type: str = "reply"):
        """
        Wait appropriate time before performing action

        Args:
            action_type: Type of action (reply, search, etc.)
        """
        # Reset daily counter if new day
        current_date = datetime.now().date()
        if current_date != self.last_reset_date:
            self.action_count_today = 0
            self.last_reset_date = current_date
            logger.info("Daily counter reset")

        # Calculate random delay
        min_delay = Config.MIN_DELAY_SECONDS
        max_delay = Config.MAX_DELAY_SECONDS

        # Add extra randomness (±20%)
        delay = random.randint(min_delay, max_delay)
        jitter = random.uniform(-0.2, 0.2) * delay
        final_delay = max(30, int(delay + jitter))  # Minimum 30 seconds

        # If we have a last action time, ensure minimum delay
        if self.last_action_time:
            time_since_last = (datetime.now() - self.last_action_time).total_seconds()
            if time_since_last < final_delay:
                wait_time = final_delay - time_since_last
                logger.info(f"⏳ Waiting {int(wait_time)}s before {action_type}...")
                await asyncio.sleep(wait_time)

        self.last_action_time = datetime.now()

    def can_perform_action(self) -> bool:
        """Check if we can perform another action today"""
        current_date = datetime.now().date()

        # Reset if new day
        if current_date != self.last_reset_date:
            self.action_count_today = 0
            self.last_reset_date = current_date

        return self.action_count_today < Config.MAX_REPLIES_PER_DAY

    def increment_action_count(self):
        """Increment daily action counter"""
        self.action_count_today += 1
        logger.info(f"Daily actions: {self.action_count_today}/{Config.MAX_REPLIES_PER_DAY}")

    def get_remaining_actions(self) -> int:
        """Get remaining actions for today"""
        return max(0, Config.MAX_REPLIES_PER_DAY - self.action_count_today)


class ErrorHandler:
    """Handle various error scenarios"""

    @staticmethod
    async def handle_twitter_error(error: Exception, context: str = "") -> str:
        """
        Handle Twitter-related errors

        Returns:
            User-friendly error message
        """
        error_str = str(error).lower()

        if "rate limit" in error_str or "429" in error_str:
            logger.error(f"Rate limit hit: {context}")
            return "⚠️ Twitter rate limit reached. Waiting before retry..."

        elif "unauthorized" in error_str or "401" in error_str:
            logger.error(f"Authentication failed: {context}")
            return "❌ Twitter authentication failed. Please check credentials."

        elif "forbidden" in error_str or "403" in error_str:
            logger.error(f"Action forbidden: {context}")
            return "❌ Action forbidden by Twitter. Account may be restricted."

        elif "not found" in error_str or "404" in error_str:
            logger.error(f"Resource not found: {context}")
            return "❌ Tweet not found. It may have been deleted."

        elif "timeout" in error_str:
            logger.error(f"Request timeout: {context}")
            return "⚠️ Request timeout. Will retry..."

        else:
            logger.error(f"Twitter error: {error} | Context: {context}")
            return f"❌ Twitter error: {str(error)[:100]}"

    @staticmethod
    async def handle_openai_error(error: Exception, context: str = "") -> str:
        """
        Handle OpenAI-related errors

        Returns:
            User-friendly error message
        """
        error_str = str(error).lower()

        if "rate limit" in error_str or "429" in error_str:
            logger.error(f"OpenAI rate limit: {context}")
            return "⚠️ OpenAI rate limit reached. Please wait..."

        elif "invalid api key" in error_str or "401" in error_str:
            logger.error(f"Invalid OpenAI API key: {context}")
            return "❌ Invalid OpenAI API key. Please check configuration."

        elif "insufficient quota" in error_str or "quota" in error_str:
            logger.error(f"OpenAI quota exceeded: {context}")
            return "❌ OpenAI quota exceeded. Please add credits."

        elif "timeout" in error_str:
            logger.error(f"OpenAI timeout: {context}")
            return "⚠️ OpenAI timeout. Retrying..."

        else:
            logger.error(f"OpenAI error: {error} | Context: {context}")
            return f"❌ OpenAI error: {str(error)[:100]}"

    @staticmethod
    async def retry_with_backoff(func, max_retries: int = 3, initial_delay: float = 1.0):
        """
        Retry function with exponential backoff

        Args:
            func: Async function to retry
            max_retries: Maximum number of retries
            initial_delay: Initial delay in seconds

        Returns:
            Function result or raises last exception
        """
        delay = initial_delay

        for attempt in range(max_retries):
            try:
                return await func()
            except Exception as e:
                if attempt == max_retries - 1:
                    raise

                logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay}s...")
                await asyncio.sleep(delay)
                delay *= 2  # Exponential backoff

        raise Exception("Max retries exceeded")


class SessionManager:
    """Manage Twitter session health"""

    def __init__(self):
        self.last_successful_action = datetime.now()
        self.consecutive_failures = 0
        self.max_consecutive_failures = 5

    def mark_success(self):
        """Mark successful action"""
        self.last_successful_action = datetime.now()
        self.consecutive_failures = 0

    def mark_failure(self):
        """Mark failed action"""
        self.consecutive_failures += 1
        logger.warning(f"Consecutive failures: {self.consecutive_failures}/{self.max_consecutive_failures}")

    def should_reset_session(self) -> bool:
        """Check if session should be reset"""
        # Reset if too many consecutive failures
        if self.consecutive_failures >= self.max_consecutive_failures:
            logger.error("Too many consecutive failures. Session may need reset.")
            return True

        # Reset if no successful action in 1 hour
        time_since_success = (datetime.now() - self.last_successful_action).total_seconds()
        if time_since_success > 3600:
            logger.warning("No successful action in 1 hour. Session may be stale.")
            return True

        return False

    def reset(self):
        """Reset session state"""
        self.consecutive_failures = 0
        self.last_successful_action = datetime.now()
        logger.info("Session state reset")
