from bs4 import BeautifulSoup, Tag
from lxml import html as lxml_html
from urllib.parse import urljoin
from typing import List, Dict, Any, Optional
from scrapeflow.utils.logger import setup_logger

logger = setup_logger("HTMLParser")

class HTMLParserEngine:
    """
    CSS & XPath parsing engine supporting primary and fallback selectors,
    nested structures, tables, and URL resolution.
    """
    def __init__(self, parsing_config: Dict[str, Any]):
        self.config = parsing_config
        self.container_css = self.config.get("container_selector_css")
        self.container_xpath = self.config.get("container_selector_xpath")
        self.field_configs = self.config.get("fields", [])

    def parse_page(self, html_content: str, base_url: str) -> List[Dict[str, Any]]:
        """
        Parses an HTML string into structured record dicts using configured selectors.
        """
        soup = BeautifulSoup(html_content, "lxml")
        containers = []

        if self.container_css:
            containers = soup.select(self.container_css)
        
        if not containers and self.container_xpath:
            # Fallback to lxml for XPath containers
            tree = lxml_html.fromstring(html_content)
            xpath_elements = tree.xpath(self.container_xpath)
            # Match back to BS4 elements or parse directly
            containers = [BeautifulSoup(lxml_html.tostring(el), "lxml") for el in xpath_elements]

        if not containers:
            logger.warning(f"No containers found matching selector: {self.container_css or self.container_xpath}")
            return []

        logger.info(f"Found {len(containers)} container elements on page")
        records = []

        for container in containers:
            record = self._extract_record(container, base_url)
            if record:
                records.append(record)

        return records

    def _extract_record(self, container: Tag, base_url: str) -> Dict[str, Any]:
        record = {}
        for field_def in self.field_configs:
            field_name = field_def.get("name")
            primary_css = field_def.get("primary_selector_css")
            fallbacks = field_def.get("fallback_selectors_css", [])
            attribute = field_def.get("attribute", "text")

            extracted_value = None
            selectors_to_try = [primary_css] + fallbacks if primary_css else fallbacks

            for selector in selectors_to_try:
                if not selector:
                    continue
                element = container.select_one(selector)
                if element:
                    extracted_value = self._get_attribute_value(element, attribute, base_url)
                    if extracted_value is not None:
                        break # Successfully extracted

            record[field_name] = extracted_value

        return record

    def _get_attribute_value(self, element: Tag, attribute: str, base_url: str) -> Optional[str]:
        if attribute == "text":
            return element.get_text(strip=True)
        elif attribute == "class":
            classes = element.get("class", [])
            return " ".join(classes) if isinstance(classes, list) else str(classes)
        elif attribute in ["href", "src"]:
            val = element.get(attribute)
            return urljoin(base_url, val) if val else None
        else:
            val = element.get(attribute)
            return str(val).strip() if val is not None else None

    @staticmethod
    def parse_table(table_element: Tag) -> List[Dict[str, str]]:
        """
        Utility method to parse HTML table into list of row dictionaries.
        """
        headers = [th.get_text(strip=True) for th in table_element.find_all("th")]
        rows = []
        for tr in table_element.find_all("tr"):
            cells = tr.find_all(["td", "th"])
            if not cells or tr.find("th"):
                continue # Skip header row
            values = [cell.get_text(strip=True) for cell in cells]
            if headers and len(headers) == len(values):
                rows.append(dict(zip(headers, values)))
            else:
                rows.append({f"col_{i}": val for i, val in enumerate(values)})
        return rows
