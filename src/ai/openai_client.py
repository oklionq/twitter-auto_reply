"""
OpenAI integration for generating tweet replies
GHOST EXPERT: Enhanced with Alpha Voice humanization
"""
import random
from pathlib import Path
from openai import AsyncOpenAI
from loguru import logger
from src.utils.config import Config
from src.database.database import Database
from src.ai.alpha_voice import alpha_voice


class OpenAIClient:
    def __init__(self, db: Database):
        self.db = db
        self.client = AsyncOpenAI(api_key=Config.OPENAI_API_KEY)
        self.model = Config.OPENAI_MODEL
        self.guidelines = self._load_guidelines()
        logger.info("✅ OpenAI client initialized with Alpha Voice integration")

    def _load_guidelines(self) -> str:
        """Load anti-AI guidelines from file and cache in memory"""
        # Try V2 first (production-ready with zero-tolerance)
        guidelines_path = Path("docs/ALPHA_VOICE_SYSTEM_PROMPT_V2.md")

        if not guidelines_path.exists():
            # Fallback to original
            guidelines_path = Path("docs/anti_ai_guidelines.md")

        if not guidelines_path.exists():
            logger.warning("No guidelines file found, using basic guidelines")
            return "Write naturally and avoid robotic AI patterns."

        try:
            with open(guidelines_path, 'r', encoding='utf-8') as f:
                content = f.read()
            logger.info(f"Loaded guidelines from {guidelines_path.name}")
            return content
        except Exception as e:
            logger.error(f"Failed to load guidelines: {e}")
            return "Write naturally and avoid robotic AI patterns."

    async def evaluate_tweet_relevance(self, tweet_text: str, tweet_author: str) -> bool:
        """
        Evaluate if tweet is worth replying to using lightweight YES/NO filter

        Topics: AI, tech, crypto, high-value discussions
        Returns: True if relevant, False otherwise
        """
        try:
            evaluation_prompt = f"""Is this tweet related to AI, technology, crypto, or high-value tech discussions?

Tweet from @{tweet_author}:
"{tweet_text}"

Reply with ONLY one word: YES or NO

Relevant topics include:
- Artificial Intelligence, Machine Learning, LLMs
- Software development, programming, frameworks
- Cryptocurrency, blockchain, Web3
- Startups, tech business, SaaS
- Developer tools, infrastructure, DevOps

NOT relevant:
- Politics, sports, entertainment
- Personal life updates
- Memes (unless tech-related)
- General news

Answer:"""

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a relevance filter. Reply only with YES or NO."},
                    {"role": "user", "content": evaluation_prompt}
                ],
                max_tokens=5,
                temperature=0.3
            )

            answer = response.choices[0].message.content.strip().upper()
            is_relevant = "YES" in answer

            logger.info(f"Tweet relevance evaluation: {answer} -> {is_relevant}")
            return is_relevant

        except Exception as e:
            logger.error(f"Error evaluating tweet relevance: {e}")
            # Default to True to avoid missing potentially good tweets
            return True

    async def generate_reply(self, tweet_text: str, tweet_author: str, regenerate: bool = False) -> str:
        """
        Generate a reply to a tweet using OpenAI with anti-AI guidelines and 5 distinct styles

        Args:
            tweet_text: The text of the tweet to reply to
            tweet_author: Username of the tweet author
            regenerate: If True, adds variation to the prompt

        Returns:
            Generated reply text (under 280 characters)
        """
        try:
            # Select random style (Variety Engine)
            selected_style = random.choice(['A', 'B', 'C', 'D', 'E'])

            style_instructions = {
                'A': """STYLE A: The Data Alpha (@jukan05 Style)
Mention a specific fact, price, or news update related to the topic. No commentary on the opinion.
Example: "TSMC 2nm yield is the only metric that matters rn, the rest is noise."
Be factual, specific, authoritative. Cite numbers, companies, products.""",

                'B': """STYLE B: The "Human" Builder (Pragmatic Style)
Share a personal experience. Use keywords: "literally", "save hours", "just works", "5 minutes".
Example: "tested this on a project last week. saved me 4 hours of manual coding but the refactoring was a nightmare."
Fast-paced, results-oriented, slightly impatient with inefficient tech.""",

                'C': """STYLE C: The Practical Skeptic
Question the hype using a real-world edge case. Point out what breaks in production.
Example: "Try running this on a production-level codebase with legacy dependencies. It falls apart in minutes."
Be direct, challenge with real scenarios, stay respectful.""",

                'D': """STYLE D: The Short Blunt
A one-sentence punchy statement. Maximum 15 words. High impact.
Example: "AI infrastructure is 40% of the market because it's the only thing with real margins."
Ultra-concise, punchy, memorable. No fluff.""",

                'E': """STYLE E: The Direct Challenger
Ask a specific, "uncomfortable" technical question without any intro.
Example: "How does this handle context window saturation during long-form reasoning?"
No setup, just the question. Make it sharp and technical."""
            }

            # Build enhanced system prompt with guidelines
            system_prompt = f"""You are a "Pragmatic Builder" - a fast-paced, technical, blunt developer on Twitter/X.

PERSONA TRAITS:
- Fast-paced: Get to the point immediately
- Technical: Use specific terms, frameworks, metrics
- Blunt: No sugar-coating, direct feedback
- Results-oriented: Focus on what works in production
- Impatient with inefficiency: Call out bloat and hype

{self.guidelines}

=== HARD CONSTRAINTS (FORBIDDEN - "DEATH LIST") ===
NEVER use these words or patterns:
- "Interesting take/point/shift..."
- "Great point..."
- "I'm curious..."
- "Thanks for sharing..."
- "As a builder..." (don't announce it, show it)
- "That's a fascinating..."
- AI-isms: "Delve", "Testament", "Vital role", "In the realm of", "Landscape", "Underscores", "Not just X, but Y"
- NO emojis, NO bold headers in lists, NO Title Case

=== CRITICAL RULE: NO "INTERESTING" INTRO ===
Start DIRECTLY with the core thought. Never begin with a polite opener or compliment.

=== YOUR ASSIGNED STYLE FOR THIS REPLY ===
{style_instructions[selected_style]}

=== VISUAL & GRAMMAR HUMANIZATION ===
- 50% chance: start with lowercase (mobile user style)
- Use shortcuts: rn, btw, w/, approx, tldr, tho
- No professional formatting (no lists, no bold)
- Occasionally skip final period
- Use "..." sparingly for trailing thought

=== CRITICAL RULES ===
- Maximum 280 characters
- NO emojis, NO corporate speak, NO AI patterns from the 27 filters
- Be specific: numbers, tools, results, companies, products
- Sound like a human wrote this in 10 seconds on an iPhone
- Provide VALUE or SHARP OPINION, not generic agreement"""

            # Build user prompt
            user_prompt = f"""Tweet from @{tweet_author}:
"{tweet_text}"

Execute Style {selected_style} exactly as described. Do NOT use any forbidden phrases.
{"Generate a completely different variation." if regenerate else ""}

Reply (under 280 chars):"""

            logger.info(f"Generating reply for tweet from @{tweet_author} using Style {selected_style}")

            # Call OpenAI API
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=100,
                temperature=0.8 if regenerate else 0.7,
                presence_penalty=0.6,
                frequency_penalty=0.6
            )

            reply_text = response.choices[0].message.content.strip()

            # Remove quotes if OpenAI added them
            if reply_text.startswith('"') and reply_text.endswith('"'):
                reply_text = reply_text[1:-1]
            if reply_text.startswith("'") and reply_text.endswith("'"):
                reply_text = reply_text[1:-1]

            # ✅ GHOST EXPERT: Alpha Voice validation
            if not alpha_voice.validate_reply(reply_text):
                logger.warning("❌ Reply failed Alpha Voice validation, regenerating...")
                # Regenerate with higher temperature
                return await self.generate_reply(tweet_text, tweet_author, regenerate=True)

            # ✅ GHOST EXPERT: Apply Alpha Voice humanization
            humanized_reply = alpha_voice.humanize(
                reply_text,
                apply_slang=True,
                lowercase_start=None  # 50% random
            )

            if humanized_reply is None:
                logger.error("❌ Reply contains forbidden phrases, regenerating...")
                return await self.generate_reply(tweet_text, tweet_author, regenerate=True)

            reply_text = humanized_reply

            # Ensure it's under 280 characters
            if len(reply_text) > 280:
                logger.warning(f"Reply too long ({len(reply_text)} chars), truncating...")
                reply_text = reply_text[:277] + "..."

            logger.success(f"✅ Generated & humanized reply ({len(reply_text)} chars): {reply_text[:50]}...")

            return reply_text

        except Exception as e:
            logger.error(f"Error generating reply with OpenAI: {e}")
            raise

    async def generate_multiple_options(self, tweet_text: str, tweet_author: str, count: int = 3) -> list:
        """
        Generate multiple reply options for a tweet

        Args:
            tweet_text: The text of the tweet
            tweet_author: Username of the tweet author
            count: Number of options to generate

        Returns:
            List of generated replies
        """
        replies = []

        for i in range(count):
            try:
                reply = await self.generate_reply(tweet_text, tweet_author, regenerate=(i > 0))
                replies.append(reply)
            except Exception as e:
                logger.error(f"Failed to generate option {i+1}: {e}")

        return replies

    async def analyze_tweet_sentiment(self, tweet_text: str) -> str:
        """
        Analyze the sentiment/tone of a tweet

        Args:
            tweet_text: The tweet text to analyze

        Returns:
            Sentiment description (positive, negative, neutral, question, etc.)
        """
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "Analyze the sentiment and intent of tweets. Respond with one word: positive, negative, neutral, question, or informative."
                    },
                    {
                        "role": "user",
                        "content": f"Analyze this tweet: {tweet_text}"
                    }
                ],
                max_tokens=10,
                temperature=0.3
            )

            sentiment = response.choices[0].message.content.strip().lower()
            return sentiment

        except Exception as e:
            logger.error(f"Error analyzing sentiment: {e}")
            return "neutral"
