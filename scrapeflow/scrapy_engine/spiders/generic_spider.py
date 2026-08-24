import scrapy
from urllib.parse import urljoin
from scrapeflow.scrapy_engine.items import ScrapeFlowItem
from scrapeflow.utils.logger import setup_logger

logger = setup_logger("GenericSpider")

class GenericScrapeFlowSpider(scrapy.Spider):
    """
    Configurable Scrapy spider driven dynamically by YAML configuration.
    """
    name = "generic_scrapeflow_spider"

    def __init__(self, config_data: dict = None, max_pages: int = None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.config_data = config_data or {}
        
        target_cfg = self.config_data.get("target", {})
        self.start_urls = target_cfg.get("seed_urls", [])
        self.max_pages = max_pages or target_cfg.get("max_pages", 3)
        self.page_count = 0
        self.output_filepath = ""

        self.parsing_cfg = self.config_data.get("parsing", {})
        self.container_css = self.parsing_cfg.get("container_selector_css")
        self.container_xpath = self.parsing_cfg.get("container_selector_xpath")
        self.fields_cfg = self.parsing_cfg.get("fields", [])

        self.pagination_cfg = self.config_data.get("pagination", {})
        self.next_css = self.pagination_cfg.get("next_page_selector_css")
        self.next_xpath = self.pagination_cfg.get("next_page_selector_xpath")

    def parse(self, response):
        self.page_count += 1
        logger.info(f"[Scrapy] Parsing page {self.page_count}/{self.max_pages}: {response.url}")

        containers = []
        if self.container_css:
            containers = response.css(self.container_css)
        elif self.container_xpath:
            containers = response.xpath(self.container_xpath)

        for container in containers:
            item = ScrapeFlowItem()
            item["source_url"] = response.url

            for field in self.fields_cfg:
                field_name = field.get("name")
                primary_css = field.get("primary_selector_css")
                fallbacks_css = field.get("fallback_selectors_css", [])
                attribute = field.get("attribute", "text")

                value = None
                selectors = [primary_css] + fallbacks_css if primary_css else fallbacks_css
                
                for sel in selectors:
                    if not sel:
                        continue
                    el = container.css(sel)
                    if el:
                        value = self._get_scrapy_attribute(el[0], attribute, response.url)
                        if value:
                            break

                item[field_name] = value

            yield item

        # Pagination
        if self.page_count < self.max_pages:
            next_page_url = None
            if self.next_css:
                href = response.css(f"{self.next_css}::attr(href)").get()
                if href:
                    next_page_url = response.urljoin(href)
            if not next_page_url and self.next_xpath:
                href = response.xpath(f"{self.next_xpath}/@href").get()
                if href:
                    next_page_url = response.urljoin(href)

            if next_page_url:
                logger.info(f"[Scrapy] Following pagination link to: {next_page_url}")
                yield response.follow(next_page_url, callback=self.parse)

    def _get_scrapy_attribute(self, element, attribute: str, base_url: str):
        if attribute == "text":
            text = element.css("::text").getall()
            return " ".join([t.strip() for t in text if t.strip()]) if text else None
        elif attribute == "class":
            classes = element.attrib.get("class", "")
            return classes
        elif attribute in ["href", "src"]:
            val = element.attrib.get(attribute)
            return urljoin(base_url, val) if val else None
        else:
            return element.attrib.get(attribute)
