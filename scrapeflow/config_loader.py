import os
import yaml
from typing import Dict, Any, List

class ConfigLoader:
    """
    Loads and validates YAML configurations for ScrapeFlow.
    """
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.raw_config = self._load_file()
        self._validate()

    def _load_file(self) -> Dict[str, Any]:
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"Configuration file not found at: {self.config_path}")
        with open(self.config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def _validate(self):
        if "target" not in self.raw_config or "seed_urls" not in self.raw_config["target"]:
            raise ValueError("Configuration missing required 'target.seed_urls'")
        if "parsing" not in self.raw_config or "fields" not in self.raw_config["parsing"]:
            raise ValueError("Configuration missing required 'parsing.fields'")

    @property
    def target_name(self) -> str:
        return self.raw_config.get("target", {}).get("name", "WebScraper")

    @property
    def seed_urls(self) -> List[str]:
        return self.raw_config.get("target", {}).get("seed_urls", [])

    @property
    def max_pages(self) -> int:
        return self.raw_config.get("target", {}).get("max_pages", 5)

    @property
    def settings(self) -> Dict[str, Any]:
        defaults = {
            "politeness_delay_seconds": 1.0,
            "max_retries": 3,
            "timeout_seconds": 15,
            "respect_robots_txt": True,
            "rotate_user_agent": True,
            "proxies": []
        }
        user_settings = self.raw_config.get("settings", {})
        defaults.update(user_settings)
        return defaults

    @property
    def parsing(self) -> Dict[str, Any]:
        return self.raw_config.get("parsing", {})

    @property
    def pagination(self) -> Dict[str, Any]:
        return self.raw_config.get("pagination", {})

    @property
    def cleaning(self) -> Dict[str, Any]:
        return self.raw_config.get("cleaning", {})

    @property
    def output(self) -> Dict[str, Any]:
        defaults = {
            "format": "csv",
            "output_dir": "output",
            "filename_prefix": "dataset",
            "add_metadata": True
        }
        user_output = self.raw_config.get("output", {})
        defaults.update(user_output)
        return defaults
