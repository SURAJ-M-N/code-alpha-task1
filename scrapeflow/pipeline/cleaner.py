import re
import pandas as pd
from typing import List, Dict, Any
from scrapeflow.utils.logger import setup_logger

logger = setup_logger("DataCleaner")

class DataCleaner:
    """
    Cleans, deduplicates, normalizes, and validates scraped record dicts.
    """
    def __init__(self, cleaning_config: Dict[str, Any], fields_config: List[Dict[str, Any]] = None):
        self.config = cleaning_config
        self.fields_config = fields_config or []
        self.dedup_fields = self.config.get("deduplicate_by_fields", [])
        self.drop_missing_fields = self.config.get("drop_missing_fields", [])
        self.clean_currency = self.config.get("clean_currency_symbols", True)
        self.rating_map = self.config.get("rating_word_map", {
            "One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5
        })

    def clean_records(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Runs complete cleaning workflow over a list of raw record dicts.
        """
        if not records:
            logger.warning("No records to clean.")
            return []

        initial_count = len(records)
        cleaned = []

        for record in records:
            cleaned_record = self._clean_single_record(record)
            if cleaned_record:
                cleaned.append(cleaned_record)

        # Deduplication
        if self.dedup_fields and cleaned:
            cleaned = self._deduplicate(cleaned)

        logger.info(f"Data cleaning finished: {initial_count} raw records -> {len(cleaned)} cleaned records")
        return cleaned

    def _clean_single_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        cleaned = {}
        for key, value in record.items():
            if isinstance(value, str):
                value = value.strip()
                # Clean multiple internal spaces
                value = re.sub(r"\s+", " ", value)

            # Price cleaning
            if key == "price" or (isinstance(value, str) and self.clean_currency and re.search(r"[\$£€]\d+", str(value))):
                value = self._extract_price_float(value)

            # Rating parsing
            if key == "rating" or "rating" in str(key).lower():
                value = self._parse_rating(value)

            cleaned[key] = value

        # Check required/missing fields
        for missing_check_field in self.drop_missing_fields:
            val = cleaned.get(missing_check_field)
            if val is None or val == "" or (isinstance(val, float) and pd.isna(val)):
                logger.debug(f"Dropping record due to missing required field '{missing_check_field}': {cleaned}")
                return None

        return cleaned

    def _extract_price_float(self, val: Any) -> Any:
        if isinstance(val, (int, float)):
            return float(val)
        if not val:
            return None
        match = re.search(r"(\d+\.\d+|\d+)", str(val))
        if match:
            return float(match.group(1))
        return None

    def _parse_rating(self, val: Any) -> Any:
        if isinstance(val, int):
            return val
        if not val:
            return None
        val_str = str(val)
        for word, num in self.rating_map.items():
            if word.lower() in val_str.lower():
                return num
        match = re.search(r"\d+", val_str)
        if match:
            return int(match.group(0))
        return None

    def _deduplicate(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        seen = set()
        unique_records = []
        for r in records:
            key_tuple = tuple(r.get(f) for f in self.dedup_fields)
            if key_tuple not in seen:
                seen.add(key_tuple)
                unique_records.append(r)
        
        dupes_removed = len(records) - len(unique_records)
        if dupes_removed > 0:
            logger.info(f"Deduplication removed {dupes_removed} duplicate records")
        return unique_records
