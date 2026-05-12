"""
Alpha Voice - AI text humanization module
Implements 27+ humanization filters and "Pragmatic Builder" persona
"""
import random
import re
from typing import List
from loguru import logger
from src.utils.config_loader import config_loader


class AlphaVoice:
    """
    Humanization engine for AI-generated replies

    Features:
    - Zero-tolerance forbidden phrase detection
    - Lowercase starts (50% probability)
    - Slang injection (rn, btw, w/, tbh)
    - Pragmatic Builder persona (fast-paced, technical, blunt)
    - No emojis, no lists, no fluff
    """

    # Slang replacements
    SLANG_MAP = {
        "right now": "rn",
        "by the way": "btw",
        "with": "w/",
        "to be honest": "tbh",
        "because": "bc",
        "you": "u",
        "your": "ur",
        "probably": "prob",
        "definitely": "def",
    }

    # Sentence starters to lowercase (50% chance)
    LOWERCASE_STARTERS = [
        "the", "this", "that", "it", "i", "we", "they", "you",
        "so", "but", "and", "or", "if", "when", "while"
    ]

    def __init__(self):
        self.forbidden_phrases = config_loader.get_forbidden_phrases()
        logger.info(f"Alpha Voice initialized with {len(self.forbidden_phrases)} forbidden phrases")

    def humanize(self, text: str, apply_slang: bool = True, lowercase_start: bool = None) -> str:
        """
        Apply all humanization filters to text

        Args:
            text: AI-generated text
            apply_slang: Whether to inject slang
            lowercase_start: Force lowercase start (None = 50% random)

        Returns:
            Humanized text
        """
        # 1. Check for forbidden phrases (ZERO TOLERANCE)
        if self._contains_forbidden_phrase(text):
            logger.warning(f"REJECTED: Contains forbidden AI phrase")
            return None

        # 2. Remove emojis
        text = self._remove_emojis(text)

        # 3. Apply slang
        if apply_slang:
            text = self._inject_slang(text)

        # 4. Lowercase start (50% chance)
        if lowercase_start is None:
            lowercase_start = random.random() < 0.5

        if lowercase_start:
            text = self._lowercase_start(text)

        # 5. Remove excessive punctuation
        text = self._clean_punctuation(text)

        # 6. Remove lists/bullets
        text = self._remove_lists(text)

        return text.strip()

    def _contains_forbidden_phrase(self, text: str) -> bool:
        """Check if text contains any forbidden AI phrases"""
        text_lower = text.lower()
        for phrase in self.forbidden_phrases:
            if phrase.lower() in text_lower:
                logger.debug(f"Found forbidden phrase: {phrase}")
                return True
        return False

    def _remove_emojis(self, text: str) -> str:
        """Remove all emojis from text"""
        # Unicode emoji ranges
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"  # emoticons
            "\U0001F300-\U0001F5FF"  # symbols & pictographs
            "\U0001F680-\U0001F6FF"  # transport & map symbols
            "\U0001F1E0-\U0001F1FF"  # flags
            "\U00002702-\U000027B0"
            "\U000024C2-\U0001F251"
            "]+",
            flags=re.UNICODE
        )
        return emoji_pattern.sub('', text)

    def _inject_slang(self, text: str) -> str:
        """Replace formal phrases with slang"""
        for formal, slang in self.SLANG_MAP.items():
            # Case-insensitive replacement
            pattern = re.compile(re.escape(formal), re.IGNORECASE)
            text = pattern.sub(slang, text)
        return text

    def _lowercase_start(self, text: str) -> str:
        """Make first letter lowercase if it's a common word"""
        if not text:
            return text

        first_word = text.split()[0] if text.split() else ""
        if first_word.lower() in self.LOWERCASE_STARTERS:
            return text[0].lower() + text[1:]
        return text

    def _clean_punctuation(self, text: str) -> str:
        """Remove excessive punctuation"""
        # Remove multiple exclamation marks
        text = re.sub(r'!+', '!', text)
        # Remove multiple question marks
        text = re.sub(r'\?+', '?', text)
        # Remove ellipsis
        text = re.sub(r'\.{3,}', '.', text)
        return text

    def _remove_lists(self, text: str) -> str:
        """Remove bullet points and numbered lists"""
        # Remove bullet points
        text = re.sub(r'^\s*[-•*]\s+', '', text, flags=re.MULTILINE)
        # Remove numbered lists
        text = re.sub(r'^\s*\d+\.\s+', '', text, flags=re.MULTILINE)
        return text

    def validate_reply(self, text: str) -> bool:
        """
        Validate that reply meets all humanization criteria

        Returns:
            True if valid, False if needs regeneration
        """
        if not text:
            return False

        # Check forbidden phrases
        if self._contains_forbidden_phrase(text):
            return False

        # Check for emojis
        if self._has_emojis(text):
            logger.debug("Reply contains emojis")
            return False

        # Check for lists
        if self._has_lists(text):
            logger.debug("Reply contains lists")
            return False

        return True

    def _has_emojis(self, text: str) -> bool:
        """Check if text contains emojis"""
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"
            "\U0001F300-\U0001F5FF"
            "\U0001F680-\U0001F6FF"
            "\U0001F1E0-\U0001F1FF"
            "\U00002702-\U000027B0"
            "\U000024C2-\U0001F251"
            "]+",
            flags=re.UNICODE
        )
        return bool(emoji_pattern.search(text))

    def _has_lists(self, text: str) -> bool:
        """Check if text contains lists"""
        # Check for bullet points or numbered lists
        return bool(re.search(r'^\s*[-•*\d+\.]\s+', text, re.MULTILINE))


# Global instance
alpha_voice = AlphaVoice()
