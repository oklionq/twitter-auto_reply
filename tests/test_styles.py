"""
Test script to demonstrate 5 different reply styles
"""
import asyncio
from src.ai.openai_client import OpenAIClient
from src.database.database import Database
from src.utils.config import Config
from loguru import logger
import sys


async def test_style_variety():
    """Generate 5 different replies to the same tweet to show variety"""

    # Configure logging
    logger.remove()
    logger.add(sys.stderr, level="INFO")

    # Initialize
    db = Database(Config.DATABASE_PATH)
    await db.init_db()

    openai_client = OpenAIClient(db)

    # Test tweet about Claude 4
    test_tweet = "Claude 4 rumors are heating up. Context window might hit 1M tokens. Game changer for document analysis?"
    test_author = "techleader"

    print("\n" + "="*80)
    print(f"TEST TWEET from @{test_author}:")
    print(f'"{test_tweet}"')
    print("="*80 + "\n")

    # Generate 5 different replies
    for i in range(5):
        print(f"\n--- REPLY #{i+1} ---")
        try:
            reply = await openai_client.generate_reply(
                tweet_text=test_tweet,
                tweet_author=test_author,
                regenerate=(i > 0)
            )
            print(f"Length: {len(reply)} chars")
            print(f"Reply: {reply}")
        except Exception as e:
            print(f"Error: {e}")

        # Small delay between requests
        await asyncio.sleep(1)

    print("\n" + "="*80)
    print("ANALYSIS:")
    print("- Each reply should use a different style (A/B/C/D/E)")
    print("- No two replies should start with 'Interesting...' or other forbidden phrases")
    print("- Mix of lowercase/uppercase starts")
    print("- Variety in tone: factual, casual, skeptical, concise, questioning")
    print("="*80 + "\n")


if __name__ == "__main__":
    asyncio.run(test_style_variety())
