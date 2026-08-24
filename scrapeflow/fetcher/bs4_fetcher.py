import time
import random
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from typing import Optional, Dict
from scrapeflow.utils.user_agents import UserAgentRotator
from scrapeflow.utils.logger import setup_logger
from scrapeflow.fetcher.robots_checker import RobotsChecker

logger = setup_logger("BS4Fetcher")

class BS4Fetcher:
    """
    Polite and resilient web fetcher using requests with retry adapters,
    rate limiting, proxy support, and robots.txt compliance.
    """
    def __init__(self, config_settings: dict):
        self.settings = config_settings
        self.politeness_delay = float(self.settings.get("politeness_delay_seconds", 1.0))
        self.max_retries = int(self.settings.get("max_retries", 3))
        self.timeout = int(self.settings.get("timeout_seconds", 15))
        self.respect_robots = bool(self.settings.get("respect_robots_txt", True))
        self.rotate_ua = bool(self.settings.get("rotate_user_agent", True))
        self.proxies_list = self.settings.get("proxies", [])

        self.ua_rotator = UserAgentRotator()
        self.robots_checker = RobotsChecker(enabled=self.respect_robots)
        self.session = self._create_session()
        self._last_request_time = 0.0

    def _create_session(self) -> requests.Session:
        session = requests.Session()
        retry_strategy = Retry(
            total=self.max_retries,
            backoff_factor=1.5,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "HEAD"]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session

    def _apply_politeness_delay(self, url: str):
        robots_delay = self.robots_checker.get_crawl_delay(url)
        effective_delay = max(self.politeness_delay, robots_delay)
        
        # Add jitter to delay
        jitter = random.uniform(0.1, 0.5)
        total_delay = effective_delay + jitter

        elapsed = time.time() - self._last_request_time
        if elapsed < total_delay:
            wait_time = total_delay - elapsed
            logger.debug(f"Politeness delay: waiting {wait_time:.2f}s before request")
            time.sleep(wait_time)
        self._last_request_time = time.time()

    def get_proxy(self) -> Optional[Dict[str, str]]:
        if not self.proxies_list:
            return None
        proxy_url = random.choice(self.proxies_list)
        return {"http": proxy_url, "https": proxy_url}

    def fetch(self, url: str) -> Optional[requests.Response]:
        """
        Fetches an HTML document with robots.txt check, politeness delay, and custom headers.
        """
        if not self.robots_checker.is_allowed(url):
            logger.warning(f"Skipping disallowed URL by robots.txt: {url}")
            return None

        self._apply_politeness_delay(url)

        headers = self.ua_rotator.get_headers() if self.rotate_ua else {}
        proxy = self.get_proxy()

        try:
            logger.info(f"Fetching URL: {url}")
            response = self.session.get(
                url,
                headers=headers,
                proxies=proxy,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                logger.info(f"Successfully fetched ({response.status_code}): {url}")
                return response
            elif response.status_code in [403, 429]:
                logger.error(f"Rate limited / Blocked ({response.status_code}) for URL: {url}")
                return response
            else:
                logger.warning(f"HTTP {response.status_code} returned for URL: {url}")
                return response

        except requests.exceptions.Timeout:
            logger.error(f"Request timeout ({self.timeout}s) for URL: {url}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Network error fetching {url}: {e}")
        
        return None
