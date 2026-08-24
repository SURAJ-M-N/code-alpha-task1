from bs4 import BeautifulSoup
from lxml import html as lxml_html
from urllib.parse import urljoin
from typing import Optional, Dict, Any, List
from scrapeflow.utils.logger import setup_logger

logger = setup_logger("Pagination")

class PaginationHandler:
    """
    Handles next-page link extraction and URL pattern-based pagination.
    """
    def __init__(self, pagination_config: Dict[str, Any]):
        self.config = pagination_config
        self.css_selector = self.config.get("next_page_selector_css")
        self.xpath_selector = self.config.get("next_page_selector_xpath")
        self.url_pattern = self.config.get("url_pattern")
        self.visited_urls = set()

    def get_next_page_url(self, html_content: str, current_url: str) -> Optional[str]:
        """
        Extracts the next page URL from HTML content using CSS or XPath.
        """
        self.visited_urls.add(current_url)
        soup = BeautifulSoup(html_content, "lxml")
        next_url = None

        if self.css_selector:
            link = soup.select_one(self.css_selector)
            if link and link.get("href"):
                next_url = urljoin(current_url, link.get("href"))

        if not next_url and self.xpath_selector:
            try:
                tree = lxml_html.fromstring(html_content)
                nodes = tree.xpath(self.xpath_selector)
                if nodes:
                    href = nodes[0].get("href") if hasattr(nodes[0], "get") else str(nodes[0])
                    if href:
                        next_url = urljoin(current_url, href)
            except Exception as e:
                logger.warning(f"Failed XPath next page extraction: {e}")

        if next_url in self.visited_urls:
            logger.info("Next page URL was already visited, ending pagination loop.")
            return None

        if next_url:
            logger.info(f"Discovered next page URL: {next_url}")
        return next_url

    def generate_pattern_urls(self, max_pages: int) -> List[str]:
        """
        Generates URLs based on a pattern e.g., 'http://example.com/page-{page}.html'
        """
        if not self.url_pattern or "{page}" not in self.url_pattern:
            return []
        return [self.url_pattern.format(page=i) for i in range(1, max_pages + 1)]
