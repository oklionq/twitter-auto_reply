"""
Test script for OpenAI integration
"""
import asyncio
from loguru import logger
from src.database.database import Database
from src.ai.openai_client import OpenAIClient
from src.utils.config import Config


async def test_openai():
    """Test OpenAI reply generation"""
    try:
        # Initialize database
        db = Database(Config.DATABASE_PATH)
        await db.init_db()

        # Initialize OpenAI client
        openai = OpenAIClient(db)
        logger.info("Testing OpenAI client...")

        # Test tweet
        test_tweet = "Just discovered the new GPT-4o model and it's incredible! The speed improvements are game-changing for real-time applications. 🚀"
        test_author = "techguru"

        logger.info(f"\nTest Tweet from @{test_author}:")
        logger.info(f"{test_tweet}\n")

        # Generate reply
        logger.info("Generating reply...")
        reply = await openai.generate_reply(test_tweet, test_author)

        logger.success(f"\n✅ Generated Reply ({len(reply)} chars):")
        logger.success(f"{reply}\n")

        # Test regeneration
        logger.info("Testing regeneration...")
        reply2 = await openai.generate_reply(test_tweet, test_author, regenerate=True)

        logger.success(f"\n✅ Regenerated Reply ({len(reply2)} chars):")
        logger.success(f"{reply2}\n")

        # Test sentiment analysis
        logger.info("Testing sentiment analysis...")
        sentiment = await openai.analyze_tweet_sentiment(test_tweet)
        logger.success(f"Sentiment: {sentiment}")

    except Exception as e:
        logger.error(f"Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_openai())
