"""
Configuration management for X Reply Agent
"""
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()


class Config:
    # Telegram Bot
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

    # OpenAI
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    # Twitter/X
    TWITTER_USERNAME = os.getenv("TWITTER_USERNAME")
    TWITTER_PASSWORD = os.getenv("TWITTER_PASSWORD")
    TWITTER_EMAIL = os.getenv("TWITTER_EMAIL")

    # Bot Settings
    MAX_REPLIES_PER_DAY = int(os.getenv("MAX_REPLIES_PER_DAY", 20))
    MIN_DELAY_SECONDS = int(os.getenv("MIN_DELAY_SECONDS", 180))
    MAX_DELAY_SECONDS = int(os.getenv("MAX_DELAY_SECONDS", 900))
    AUTO_MODE = os.getenv("AUTO_MODE", "false").lower() == "true"

    # Database
    DATABASE_PATH = os.getenv("DATABASE_PATH", "./data/bot.db")

    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # Session storage
    TWITTER_SESSION_PATH = "./data/twitter_session.json"

    # Playwright settings
    PLAYWRIGHT_HEADLESS = os.getenv("PLAYWRIGHT_HEADLESS", "true").lower() == "true"
    PLAYWRIGHT_SESSION_PATH = "./data/playwright_session.json"

    # Feed scraping settings
    FEED_FRESHNESS_HOURS = int(os.getenv("FEED_FRESHNESS_HOURS", 3))
    FEED_SCROLL_LIMIT = int(os.getenv("FEED_SCROLL_LIMIT", 50))

    @classmethod
    def validate(cls):
        """Validate required configuration"""
        errors = []

        if not cls.TELEGRAM_BOT_TOKEN:
            errors.append("TELEGRAM_BOT_TOKEN is not set")

        if not cls.OPENAI_API_KEY:
            errors.append("OPENAI_API_KEY is not set")

        if errors:
            raise ValueError(f"Configuration errors: {', '.join(errors)}")

        # Create data directory
        Path("./data").mkdir(exist_ok=True)

        return True
