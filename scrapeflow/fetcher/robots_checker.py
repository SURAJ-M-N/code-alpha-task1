import time
from urllib.parse import urlparse, urljoin
from urllib.robotparser import RobotFileParser
from scrapeflow.utils.logger import setup_logger

logger = setup_logger("RobotsChecker")

class RobotsChecker:
    """
    Parses site robots.txt rules and enforces crawl delay compliance.
    """
    def __init__(self, user_agent: str = "*", enabled: bool = True):
        self.user_agent = user_agent
        self.enabled = enabled
        self._parsers = {}

    def get_parser(self, url: str) -> RobotFileParser:
        parsed_url = urlparse(url)
        base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
        
        if base_url in self._parsers:
            return self._parsers[base_url]

        robots_url = urljoin(base_url, "/robots.txt")
        parser = RobotFileParser()
        parser.set_url(robots_url)
        try:
            parser.read()
            logger.info(f"Loaded robots.txt from: {robots_url}")
        except Exception as e:
            logger.warning(f"Could not fetch robots.txt from {robots_url}: {e}")
        
        self._parsers[base_url] = parser
        return parser

    def is_allowed(self, url: str) -> bool:
        if not self.enabled:
            return True
        try:
            parser = self.get_parser(url)
            allowed = parser.can_fetch(self.user_agent, url)
            if not allowed:
                logger.warning(f"URL disallowed by robots.txt: {url}")
            return allowed
        except Exception as e:
            logger.warning(f"Error checking robots.txt for {url}: {e}")
            return True # Default allow on parsing error

    def get_crawl_delay(self, url: str) -> float:
        if not self.enabled:
            return 0.0
        try:
            parser = self.get_parser(url)
            delay = parser.crawl_delay(self.user_agent)
            return float(delay) if delay else 0.0
        except Exception:
            return 0.0
