import scrapy

class ScrapeFlowItem(scrapy.Item):
    """
    Dynamic Scrapy Item container. Accepts arbitrary dynamic fields.
    """
    def __setitem__(self, key, value):
        if key not in self._values:
            self.fields[key] = scrapy.Field()
        super().__setitem__(key, value)
