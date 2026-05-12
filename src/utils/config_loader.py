"""
Configuration loader for Ghost Expert
Loads blacklists, keywords, and settings from JSON files
"""
import json
from pathlib import Path
from typing import List, Dict
from loguru import logger


class ConfigLoader:
    """Load configuration from JSON files in config/ directory"""

    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self._blacklist = None
        self._keywords = None

    @property
    def blacklist(self) -> Dict:
        """Load blacklist configuration (cached)"""
        if self._blacklist is None:
            self._blacklist = self._load_json("blacklist.json")
        return self._blacklist

    @property
    def keywords(self) -> Dict:
        """Load keywords configuration (cached)"""
        if self._keywords is None:
            self._keywords = self._load_json("keywords.json")
        return self._keywords

    def _load_json(self, filename: str) -> Dict:
        """Load JSON file from config directory"""
        file_path = self.config_dir / filename
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                logger.debug(f"Loaded config from {filename}")
                return data
        except FileNotFoundError:
            logger.warning(f"Config file not found: {filename}, using defaults")
            return {}
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in {filename}: {e}")
            return {}

    def get_ad_markers(self) -> List[str]:
        """Get list of ad markers"""
        return self.blacklist.get("ad_markers", [])

    def get_bait_patterns(self) -> List[str]:
        """Get engagement bait patterns"""
        return self.blacklist.get("engagement_bait_patterns", [])

    def get_forbidden_phrases(self) -> List[str]:
        """Get forbidden AI phrases"""
        return self.blacklist.get("forbidden_ai_phrases", [])

    def get_default_keywords(self) -> List[str]:
        """Get default monitoring keywords"""
        return self.keywords.get("default_keywords", [])

    def get_high_signal_accounts(self) -> List[str]:
        """Get high-signal Twitter accounts"""
        return self.keywords.get("high_signal_accounts", [])

    def get_min_views_threshold(self) -> int:
        """Get minimum views threshold"""
        return self.keywords.get("min_views_threshold", 10000)

    def get_max_replies_per_day(self) -> int:
        """Get maximum replies per day"""
        return self.keywords.get("max_replies_per_day", 20)


# Global config loader instance
config_loader = ConfigLoader()
