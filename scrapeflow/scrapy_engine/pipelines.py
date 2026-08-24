from scrapeflow.pipeline.cleaner import DataCleaner
from scrapeflow.pipeline.exporter import DatasetExporter
from scrapeflow.utils.logger import setup_logger

logger = setup_logger("ScrapyPipeline")

class ScrapeFlowPipeline:
    """
    Scrapy pipeline that collects items, cleans them using DataCleaner,
    and exports them via DatasetExporter when spider closes.
    """
    def __init__(self, config_data: dict = None):
        self.config_data = config_data or {}
        self.items = []

    @classmethod
    def from_crawler(cls, crawler):
        config_data = getattr(crawler.spider, "config_data", {})
        return cls(config_data=config_data)

    def process_item(self, item, spider):
        item_dict = dict(item)
        self.items.append(item_dict)
        return item

    def close_spider(self, spider):
        logger.info(f"Scrapy Spider finished. Collected {len(self.items)} items for processing.")
        
        cleaning_config = self.config_data.get("cleaning", {})
        fields_config = self.config_data.get("parsing", {}).get("fields", [])
        output_config = self.config_data.get("output", {})

        cleaner = DataCleaner(cleaning_config, fields_config)
        cleaned_items = cleaner.clean_records(self.items)

        exporter = DatasetExporter(output_config)
        # Standardize metadata source URL if missing
        seed_url = self.config_data.get("target", {}).get("seed_urls", ["N/A"])[0]
        enriched = exporter.enrich_metadata(cleaned_items, source_url=seed_url, engine_name="Scrapy")
        
        filepath = exporter.export(enriched, custom_filename="scrapy_books_dataset")
        spider.output_filepath = filepath
