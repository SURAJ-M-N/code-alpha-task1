import os
import json
import pandas as pd
from datetime import datetime, timezone
from typing import List, Dict, Any, Union
from scrapeflow.utils.logger import setup_logger

logger = setup_logger("DatasetExporter")

class DatasetExporter:
    """
    Enriches dataset records with traceability metadata and exports to CSV, JSON, or DataFrame.
    """
    def __init__(self, output_config: Dict[str, Any]):
        self.config = output_config
        self.fmt = self.config.get("format", "csv").lower()
        self.output_dir = self.config.get("output_dir", "output")
        self.filename_prefix = self.config.get("filename_prefix", "dataset")
        self.add_metadata = self.config.get("add_metadata", True)

        os.makedirs(self.output_dir, exist_ok=True)

    def enrich_metadata(self, records: List[Dict[str, Any]], source_url: str, engine_name: str) -> List[Dict[str, Any]]:
        """
        Appends source_url, scraped_at_utc, and scraper_engine metadata.
        """
        if not self.add_metadata:
            return records

        timestamp = datetime.now(timezone.utc).isoformat()
        enriched = []
        for r in records:
            r_copy = r.copy()
            if "source_url" not in r_copy:
                r_copy["source_url"] = source_url
            r_copy["scraped_at_utc"] = timestamp
            r_copy["scraper_engine"] = engine_name
            enriched.append(r_copy)
        return enriched

    def to_dataframe(self, records: List[Dict[str, Any]]) -> pd.DataFrame:
        """
        Converts record list into a Pandas DataFrame.
        """
        if not records:
            return pd.DataFrame()
        return pd.DataFrame(records)

    def export(self, records: List[Dict[str, Any]], custom_filename: str = None) -> str:
        """
        Exports records according to configured output format (CSV / JSON).
        Returns the absolute filepath of the generated file.
        """
        df = self.to_dataframe(records)
        if df.empty:
            logger.warning("Empty dataset. Skipping export.")
            return ""

        timestamp_suffix = datetime.now().strftime("%Y%m%d_%H%M%S")
        name = custom_filename or f"{self.filename_prefix}_{timestamp_suffix}"
        
        if self.fmt == "csv":
            filepath = os.path.join(self.output_dir, f"{name}.csv")
            df.to_csv(filepath, index=False, encoding="utf-8-sig")
            logger.info(f"Exported CSV dataset ({len(df)} records) -> {filepath}")
            return os.path.abspath(filepath)
            
        elif self.fmt in ["json", "jsonl"]:
            filepath = os.path.join(self.output_dir, f"{name}.json")
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(records, f, indent=2, ensure_ascii=False)
            logger.info(f"Exported JSON dataset ({len(df)} records) -> {filepath}")
            return os.path.abspath(filepath)
            
        elif self.fmt == "both":
            csv_path = os.path.join(self.output_dir, f"{name}.csv")
            json_path = os.path.join(self.output_dir, f"{name}.json")
            df.to_csv(csv_path, index=False, encoding="utf-8-sig")
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(records, f, indent=2, ensure_ascii=False)
            logger.info(f"Exported CSV & JSON datasets ({len(df)} records) -> {csv_path}, {json_path}")
            return os.path.abspath(csv_path)

        else:
            filepath = os.path.join(self.output_dir, f"{name}.csv")
            df.to_csv(filepath, index=False, encoding="utf-8-sig")
            logger.info(f"Exported fallback CSV dataset ({len(df)} records) -> {filepath}")
            return os.path.abspath(filepath)
