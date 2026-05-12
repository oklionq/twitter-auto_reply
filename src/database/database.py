"""
Database schema and initialization for X Reply Agent
"""
import aiosqlite
from pathlib import Path
from loguru import logger


class Database:
    def __init__(self, db_path: str = "./data/bot.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    async def init_db(self):
        """Initialize database tables"""
        async with aiosqlite.connect(self.db_path) as db:
            # Table for processed tweets (to avoid duplicate replies)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS processed_tweets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tweet_id TEXT UNIQUE NOT NULL,
                    tweet_text TEXT,
                    tweet_author TEXT,
                    reply_text TEXT,
                    replied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'pending'
                )
            """)

            # Table for keywords to monitor
            await db.execute("""
                CREATE TABLE IF NOT EXISTS keywords (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    keyword TEXT UNIQUE NOT NULL,
                    active INTEGER DEFAULT 1,
                    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Table for target accounts to monitor
            await db.execute("""
                CREATE TABLE IF NOT EXISTS target_accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    active INTEGER DEFAULT 1,
                    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Table for bot settings
            await db.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Table for daily reply counter
            await db.execute("""
                CREATE TABLE IF NOT EXISTS daily_stats (
                    date TEXT PRIMARY KEY,
                    reply_count INTEGER DEFAULT 0
                )
            """)

            # Insert default system prompt if not exists
            await db.execute("""
                INSERT OR IGNORE INTO settings (key, value)
                VALUES ('system_prompt', 'You are a tech-savvy professional engaging in Twitter discussions. Generate short, insightful, and human-like replies. Be helpful, authentic, and avoid robotic phrases. Keep responses under 280 characters.')
            """)

            # Insert default feed freshness hours
            await db.execute("""
                INSERT OR IGNORE INTO settings (key, value)
                VALUES ('feed_freshness_hours', '3')
            """)

            # Insert default keywords
            default_keywords = ["AI", "OpenAI", "Artificial Intelligence", "ИИ", "Machine Learning"]
            for keyword in default_keywords:
                await db.execute(
                    "INSERT OR IGNORE INTO keywords (keyword) VALUES (?)",
                    (keyword,)
                )

            await db.commit()
            logger.info("Database initialized successfully")

    async def is_tweet_processed(self, tweet_id: str) -> bool:
        """Check if tweet has already been processed"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT 1 FROM processed_tweets WHERE tweet_id = ?",
                (tweet_id,)
            ) as cursor:
                result = await cursor.fetchone()
                return result is not None

    async def has_replied_to_tweet(self, tweet_id: str) -> bool:
        """
        Check if bot has already replied to this tweet
        (checks for status='posted' to avoid counting filtered/rejected tweets)
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT 1 FROM processed_tweets WHERE tweet_id = ? AND status = 'posted'",
                (tweet_id,)
            ) as cursor:
                result = await cursor.fetchone()
                return result is not None

    async def mark_tweet_processed(self, tweet_id: str, tweet_text: str,
                                   tweet_author: str, reply_text: str, status: str = "approved"):
        """Mark tweet as processed"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO processed_tweets (tweet_id, tweet_text, tweet_author, reply_text, status)
                VALUES (?, ?, ?, ?, ?)
            """, (tweet_id, tweet_text, tweet_author, reply_text, status))
            await db.commit()

    async def get_keywords(self) -> list:
        """Get all active keywords"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT keyword FROM keywords WHERE active = 1"
            ) as cursor:
                rows = await cursor.fetchall()
                return [row[0] for row in rows]

    async def add_keyword(self, keyword: str):
        """Add new keyword"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR IGNORE INTO keywords (keyword) VALUES (?)",
                (keyword,)
            )
            await db.commit()

    async def remove_keyword(self, keyword: str):
        """Remove keyword"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE keywords SET active = 0 WHERE keyword = ?",
                (keyword,)
            )
            await db.commit()

    async def get_setting(self, key: str) -> str:
        """Get setting value"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT value FROM settings WHERE key = ?",
                (key,)
            ) as cursor:
                result = await cursor.fetchone()
                return result[0] if result else None

    async def update_setting(self, key: str, value: str):
        """Update setting value"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR REPLACE INTO settings (key, value, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            """, (key, value))
            await db.commit()

    async def get_today_reply_count(self) -> int:
        """Get today's reply count"""
        from datetime import date
        today = str(date.today())

        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT reply_count FROM daily_stats WHERE date = ?",
                (today,)
            ) as cursor:
                result = await cursor.fetchone()
                return result[0] if result else 0

    async def increment_today_reply_count(self):
        """Increment today's reply count"""
        from datetime import date
        today = str(date.today())

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO daily_stats (date, reply_count)
                VALUES (?, 1)
                ON CONFLICT(date) DO UPDATE SET reply_count = reply_count + 1
            """, (today,))
            await db.commit()
