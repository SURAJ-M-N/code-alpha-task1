import argparse
import os
import sys
from scrapeflow.config_loader import ConfigLoader
from scrapeflow.utils.logger import setup_logger
from scrapeflow.fetcher.bs4_fetcher import BS4Fetcher
from scrapeflow.parser.html_parser import HTMLParserEngine
from scrapeflow.parser.pagination import PaginationHandler
from scrapeflow.pipeline.cleaner import DataCleaner
from scrapeflow.pipeline.exporter import DatasetExporter

logger = setup_logger("ScrapeFlowCLI")

def run_bs4_engine(config: ConfigLoader, max_pages: int, output_fmt: str) -> str:
    """
    Executes the BeautifulSoup scraping engine pipeline.
    """
    logger.info("Initializing BeautifulSoup Engine...")
    fetcher = BS4Fetcher(config.settings)
    parser = HTMLParserEngine(config.parsing)
    pagination = PaginationHandler(config.pagination)
    
    cleaner = DataCleaner(config.cleaning, config.parsing.get("fields", []))
    output_cfg = config.output
    if output_fmt:
        output_cfg["format"] = output_fmt
    exporter = DatasetExporter(output_cfg)

    all_raw_records = []
    urls_to_crawl = config.seed_urls.copy()
    crawled_count = 0

    while urls_to_crawl and crawled_count < max_pages:
        current_url = urls_to_crawl.pop(0)
        crawled_count += 1
        
        logger.info(f"[BS4 Engine] ({crawled_count}/{max_pages}) Scraping URL: {current_url}")
        response = fetcher.fetch(current_url)
        
        if not response or response.status_code != 200:
            logger.warning(f"Failed to retrieve 200 OK for URL: {current_url}")
            continue

        # Parse Page
        records = parser.parse_page(response.text, base_url=current_url)
        # Enrich metadata immediately with source_url
        enriched_page_records = exporter.enrich_metadata(records, source_url=current_url, engine_name="BeautifulSoup")
        all_raw_records.extend(enriched_page_records)

        # Check Next Page
        next_url = pagination.get_next_page_url(response.text, current_url)
        if next_url and next_url not in urls_to_crawl:
            urls_to_crawl.append(next_url)

    logger.info(f"BS4 Crawling completed. Total raw records extracted: {len(all_raw_records)}")

    # Clean & Normalize Data
    cleaned_records = cleaner.clean_records(all_raw_records)

    # Export Dataset
    output_filepath = exporter.export(cleaned_records, custom_filename=f"{config.output.get('filename_prefix', 'dataset')}_bs4")
    return output_filepath

def run_scrapy_engine(config: ConfigLoader, max_pages: int, output_fmt: str) -> str:
    """
    Executes the Scrapy crawling engine pipeline.
    """
    logger.info("Initializing Scrapy Engine...")
    try:
        from scrapy.crawler import CrawlerProcess
        from scrapeflow.scrapy_engine.spiders.generic_spider import GenericScrapeFlowSpider
        from scrapeflow.scrapy_engine.pipelines import ScrapeFlowPipeline
    except ImportError as e:
        logger.error(f"Scrapy dependency missing or uninstalled: {e}")
        return ""

    raw_config = config.raw_config
    if output_fmt:
        raw_config["output"]["format"] = output_fmt

    process = CrawlerProcess(settings={
        "USER_AGENT": "ScrapeFlow/1.0 (+http://scrapeflow.internal)",
        "ROBOTSTXT_OBEY": config.settings.get("respect_robots_txt", True),
        "DOWNLOAD_DELAY": config.settings.get("politeness_delay_seconds", 1.0),
        "CONCURRENT_REQUESTS": 2,
        "ITEM_PIPELINES": {
            "scrapeflow.scrapy_engine.pipelines.ScrapeFlowPipeline": 300,
        },
        "LOG_LEVEL": "INFO",
    })

    spider_kwargs = {
        "config_data": raw_config,
        "max_pages": max_pages
    }
    
    # Run Crawler Process synchronously
    crawler = process.create_crawler(GenericScrapeFlowSpider)
    process.crawl(crawler, **spider_kwargs)
    process.start()

    output_path = getattr(crawler.spider, "output_filepath", "")
    return output_path

def main():
    parser = argparse.ArgumentParser(description="ScrapeFlow - Web Scraping & Dataset Creation Framework")
    parser.add_argument("--engine", choices=["bs4", "scrapy"], default="bs4", help="Scraping engine to use (default: bs4)")
    parser.add_argument("--config", default="config.yaml", help="Path to config file (default: config.yaml)")
    parser.add_argument("--max-pages", type=int, help="Override maximum pages to scrape")
    parser.add_argument("--output-format", choices=["csv", "json", "both"], help="Override output dataset format")

    args = parser.parse_args()

    print("\n" + "="*60)
    print(" SCRAPEFLOW - WEB DATA EXTRACTION & DATASET CREATION")
    print("="*60 + "\n")

    try:
        config = ConfigLoader(args.config)
        max_pages = args.max_pages if args.max_pages is not None else config.max_pages
        
        logger.info(f"Target: {config.target_name}")
        logger.info(f"Selected Engine: {args.engine.upper()}")
        logger.info(f"Max Pages Limit: {max_pages}")
        logger.info(f"Output Format: {args.output_format or config.output.get('format')}")

        output_file = ""
        if args.engine == "bs4":
            output_file = run_bs4_engine(config, max_pages, args.output_format)
        elif args.engine == "scrapy":
            output_file = run_scrapy_engine(config, max_pages, args.output_format)

        print("\n" + "="*60)
        print(" SUCCESSFUL EXECUTION SUMMARY")
        print("="*60)
        print(f" Target Site      : {config.target_name}")
        print(f" Engine           : {args.engine.upper()}")
        print(f" Generated Dataset: {output_file}")
        print("="*60 + "\n")

    except Exception as e:
        logger.exception(f"Fatal error executing ScrapeFlow: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
