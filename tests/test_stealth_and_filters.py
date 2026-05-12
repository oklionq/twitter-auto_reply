"""
Test script for Stealth Browser and Advanced Filters
Demonstrates Step 1 and Step 2 implementation
"""
import asyncio
from loguru import logger
from src.scrapers.stealth_browser import StealthBrowser
from src.filters.advanced_filters import AdvancedTweetFilters
from src.utils.config import Config


async def test_stealth_browser():
    """Test stealth browser initialization and human-like actions"""
    logger.info("\n" + "="*60)
    logger.info("TESTING STEALTH BROWSER (STEP 1)")
    logger.info("="*60 + "\n")

    browser = StealthBrowser(session_path="data/test_session")

    try:
        # Initialize with stealth configuration
        success = await browser.initialize(headless=False)
        if not success:
            logger.error("Failed to initialize stealth browser")
            return

        # Navigate to X/Twitter
        await browser.page.goto('https://x.com', wait_until='domcontentloaded')
        logger.info("✅ Navigated to X with stealth configuration")

        # Test human-like scroll
        logger.info("Testing human-like scroll...")
        await browser.random_scroll(direction='down', distance=300)
        await asyncio.sleep(1)
        await browser.random_scroll(direction='up', distance=150)

        # Test reading simulation
        logger.info("Testing reading simulation (10-15 seconds)...")
        await browser.simulate_reading(min_seconds=10, max_seconds=15)

        logger.info("✅ Stealth browser test completed successfully")

    except Exception as e:
        logger.error(f"Stealth browser test failed: {e}")
    finally:
        await browser.close()


async def test_advanced_filters():
    """Test advanced filtering system with sample tweets"""
    logger.info("\n" + "="*60)
    logger.info("TESTING ADVANCED FILTERS (STEP 2)")
    logger.info("="*60 + "\n")

    filters = AdvancedTweetFilters(
        openai_api_key=Config.OPENAI_API_KEY,
        model="gpt-4o-mini"
    )

    # Test tweets (mix of good and bad)
    test_tweets = [
        {
            'id': '1',
            'author': 'sama',
            'text': 'GPT-5 training is going well. New capabilities in reasoning and multimodal understanding.',
            'views': 500000
        },
        {
            'id': '2',
            'author': 'random_user',
            'text': 'Drop a follow and I\'ll send you my free guide to making $10k/month with AI!',
            'views': 50000
        },
        {
            'id': '3',
            'author': 'tech_builder',
            'text': 'Just shipped a new feature using Claude API. Response time went from 2s to 200ms. Insane improvement.',
            'views': 15000
        },
        {
            'id': '4',
            'author': 'engagement_farmer',
            'text': 'Scare me in one word. I\'ll go first: deadlines',
            'views': 100000
        },
        {
            'id': '5',
            'author': 'low_reach_user',
            'text': 'AI is changing everything. The future is here.',
            'views': 500
        },
        {
            'id': '6',
            'author': 'karpathy',
            'text': 'Working on a new neural architecture for efficient long-context processing. Early results show 3x speedup with same accuracy.',
            'views': 8000  # Low views but high-signal account
        }
    ]

    results = []

    for tweet in test_tweets:
        logger.info(f"\n{'─'*60}")
        should_process, reason = await filters.should_process_tweet(tweet, min_views=10000)
        results.append({
            'tweet_id': tweet['id'],
            'author': tweet['author'],
            'should_process': should_process,
            'reason': reason
        })
        await asyncio.sleep(1)  # Rate limiting

    # Summary
    logger.info("\n" + "="*60)
    logger.info("FILTER TEST RESULTS SUMMARY")
    logger.info("="*60)

    for result in results:
        status = "✅ PASS" if result['should_process'] else "❌ SKIP"
        logger.info(f"{status} | Tweet {result['tweet_id']} (@{result['author']}) | Reason: {result['reason']}")

    passed = sum(1 for r in results if r['should_process'])
    logger.info(f"\nTotal: {passed}/{len(results)} tweets passed all filters")


async def main():
    """Run all tests"""
    logger.info("\n" + "="*80)
    logger.info("STEP 1 & 2 IMPLEMENTATION TEST")
    logger.info("Stealth Browser + Advanced Filters")
    logger.info("="*80 + "\n")

    # Test 1: Stealth Browser
    await test_stealth_browser()

    # Wait between tests
    await asyncio.sleep(2)

    # Test 2: Advanced Filters
    await test_advanced_filters()

    logger.info("\n" + "="*80)
    logger.info("ALL TESTS COMPLETED")
    logger.info("="*80 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
