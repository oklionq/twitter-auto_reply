"""
Test script for Twitter client functionality
"""
import asyncio
from loguru import logger
from src.database.database import Database
from twitter_client import TwitterClient
from src.utils.config import Config


async def test_twitter_client():
    """Test Twitter client initialization and search"""
    try:
        # Initialize database
        db = Database(Config.DATABASE_PATH)
        await db.init_db()

        # Initialize Twitter client
        twitter = TwitterClient(db)
        logger.info("Testing Twitter client initialization...")

        initialized = await twitter.initialize()

        if not initialized:
            logger.error("Failed to initialize Twitter client")
            return

        logger.success("Twitter client initialized successfully!")

        # Test search
        logger.info("Testing tweet search for keyword 'AI'...")
        tweets = await twitter.search_tweets("AI", limit=5)

        if tweets:
            logger.success(f"Found {len(tweets)} tweets!")
            for i, tweet in enumerate(tweets, 1):
                logger.info(f"\nTweet {i}:")
                logger.info(f"  Author: @{tweet['author']}")
                logger.info(f"  Text: {tweet['text'][:100]}...")
                logger.info(f"  URL: {tweet['url']}")
        else:
            logger.warning("No tweets found")

        await twitter.close()

    except Exception as e:
        logger.error(f"Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_twitter_client())
