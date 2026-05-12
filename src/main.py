"""
Main entry point for X Reply Agent
"""
import asyncio
import sys
from pathlib import Path
from loguru import logger

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.config import Config
from src.database.database import Database
from src.bot.telegram_bot import TelegramBot
from src.core.scraper import PlaywrightFeedScraper
from src.core.monitor import TwitterMonitor
from src.ai.openai_client import OpenAIClient


async def main():
    """Initialize and start the bot"""
    try:
        # Configure logging
        logger.remove()
        logger.add(
            sys.stderr,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
            level=Config.LOG_LEVEL
        )
        logger.add("./data/bot.log", rotation="10 MB", retention="7 days", level=Config.LOG_LEVEL)

        # Validate configuration
        Config.validate()
        logger.info("Configuration validated successfully")

        # Initialize database
        db = Database(Config.DATABASE_PATH)
        await db.init_db()
        logger.info("Database initialized")

        # Initialize OpenAI client
        openai_client = OpenAIClient(db)
        logger.info("OpenAI client initialized")

        # Initialize Playwright scraper
        playwright_scraper = PlaywrightFeedScraper(db)
        logger.info("Initializing Playwright feed scraper...")

        # ✅ GHOST EXPERT: Force fresh session on first run to fix Chrome compatibility
        # Check if browser_session exists - if not, it's first run
        session_exists = Path("data/browser_session").exists()
        force_fresh = not session_exists

        if force_fresh:
            logger.info("First run detected - will create fresh Chrome session")

        playwright_initialized = await playwright_scraper.initialize(force_fresh_session=force_fresh)

        if not playwright_initialized:
            logger.warning("Playwright scraper initialization failed. Please check Twitter credentials in .env file.")
            logger.warning("You can still use the Telegram bot, but monitoring won't work.")

        # Initialize Telegram bot
        telegram_bot = TelegramBot(db)

        # Initialize Twitter monitor
        twitter_monitor = TwitterMonitor(db, playwright_scraper, telegram_bot, openai_client)
        telegram_bot.twitter_monitor = twitter_monitor

        logger.success("✅ X Reply Agent started successfully!")
        logger.info("Telegram bot is running. Press Ctrl+C to stop.")

        # Start Telegram bot
        await telegram_bot.start()

    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
        if 'twitter_monitor' in locals():
            await twitter_monitor.stop()
        if 'playwright_scraper' in locals():
            await playwright_scraper.close()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
