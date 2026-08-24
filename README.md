# 🚀 ScrapeFlow - Web Data Extraction & Dataset Creation Framework

ScrapeFlow is a modular, enterprise-grade Python framework designed for automated web scraping, data extraction, data cleaning, and structured dataset generation. It bridges lightweight static page extraction (**BeautifulSoup** + `requests`) with scalable multi-page crawling (**Scrapy**), all managed dynamically via a central YAML configuration file.

---

## 📐 Project Architecture

```
scrapeflow/
├── config.yaml                     # Central YAML config (URLs, delays, selectors, fallbacks, schema, export)
├── requirements.txt                # Python dependencies (requests, bs4, scrapy, pandas, pyyaml, lxml)
├── main.py                         # Unified CLI entrypoint (BS4 engine & Scrapy engine runner)
├── scrapeflow/
│   ├── __init__.py
│   ├── config_loader.py            # YAML configuration loader & validator
│   ├── fetcher/
│   │   ├── bs4_fetcher.py          # Requests session with retries, rotating UA, proxies & rate-limiting
│   │   └── robots_checker.py       # Robots.txt compliance checker & politeness delay manager
│   ├── parser/
│   │   ├── html_parser.py          # CSS/XPath selector engine with primary & fallback array support
│   │   └── pagination.py           # Relative next-page link extractor & pattern-based URL generator
│   ├── scrapy_engine/
│   │   ├── items.py                # Dynamic Scrapy Item model
│   │   ├── pipelines.py            # Scrapy pipeline connecting to cleaner & exporter
│   │   └── spiders/
│   │       └── generic_spider.py   # Config-driven dynamic Scrapy spider
│   ├── pipeline/
│   │   ├── cleaner.py              # Data cleaning: deduplication, float conversion, rating word map, null checks
│   │   └── exporter.py             # CSV/JSON/DataFrame export & metadata enrichment
│   └── utils/
│       ├── logger.py               # Structured console & file logging engine
│       └── user_agents.py          # Rotating User-Agent header generator
└── output/                         # Generated output datasets directory
    ├── sample_books_dataset.csv
    └── sample_books_dataset.json
```

---

## ⚡ Features & Capabilities

1. **Dual Engine Support**:
   - **BeautifulSoup Engine**: Ideal for simple, static pages with custom HTTP headers, exponential backoff retries, and strict rate-limiting.
   - **Scrapy Engine**: Built for high-speed, multi-page crawling and deep website link traversal.
2. **Politeness & Compliance**:
   - Automatically checks `robots.txt` (`urllib.robotparser`).
   - Configurable politeness crawl delays with random jitter to avoid server overload.
3. **Resilient Selector System**:
   - CSS & XPath selector support.
   - **Fallback Selectors**: Tries primary selector first, then iterates through alternative fallback selectors if DOM structures vary across pages.
4. **Data Normalization & Cleaning Pipeline**:
   - Automatic currency symbol stripping (`£51.77` -> `51.77` float).
   - Word-to-number rating conversions (`"Three"` -> `3`).
   - Deduplication based on composite key fields (`title`, `detail_url`).
   - Required field validation (drops incomplete rows).
5. **Traceability Metadata**:
   - Automatically attaches `source_url`, `scraped_at_utc`, and `scraper_engine` to every record.
6. **Configurable Output Formats**:
   - Export directly to `CSV`, `JSON`, or inspect as Pandas `DataFrame`.

---

## 🔧 Installation & Setup

### 1. Prerequisites
- Python **3.9+** installed on your system.

### 2. Clone / Setup Workspace
Navigate to the project directory and create a virtual environment (optional but recommended):

```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

---

## 💡 Quickstart & Usage

Run ScrapeFlow from the command line using `main.py`:

### Run with BeautifulSoup Engine (Default)
```bash
python main.py --engine bs4 --max-pages 3 --output-format both
```

### Run with Scrapy Engine
```bash
python main.py --engine scrapy --max-pages 3 --output-format both
```

### CLI Command Options
| Flag | Description | Default |
| :--- | :--- | :--- |
| `--engine` | Scraping engine (`bs4` or `scrapy`) | `bs4` |
| `--config` | Path to custom YAML configuration file | `config.yaml` |
| `--max-pages` | Override maximum pages to crawl | Defined in YAML |
| `--output-format` | Override dataset export format (`csv`, `json`, `both`) | `csv` |

---

## ⚙ Configuration Guide (`config.yaml`)

You can modify target URLs, scraping politeness, DOM selectors, cleaning rules, and export preferences without changing code.

```yaml
target:
  name: "Books to Scrape"
  seed_urls:
    - "https://books.toscrape.com/catalogue/page-1.html"
  max_pages: 3

settings:
  politeness_delay_seconds: 1.0
  max_retries: 3
  timeout_seconds: 15
  respect_robots_txt: true
  rotate_user_agent: true
  proxies: [] # Add proxies if needed: ["http://proxy1.com:8080"]

pagination:
  next_page_selector_css: "li.next a"
  next_page_selector_xpath: "//li[@class='next']/a"

parsing:
  container_selector_css: "article.product_pod"
  fields:
    - name: "title"
      type: "string"
      required: true
      primary_selector_css: "h3 a"
      fallback_selectors_css:
        - "h3"
        - ".product_pod h3 a"
      attribute: "title"

    - name: "price"
      type: "float"
      required: true
      primary_selector_css: "p.price_color"
      fallback_selectors_css:
        - ".product_price .price_color"
      attribute: "text"

cleaning:
  deduplicate_by_fields: ["title", "detail_url"]
  drop_missing_fields: ["title", "price"]
  clean_currency_symbols: true

output:
  format: "csv"
  output_dir: "output"
  filename_prefix: "books_dataset"
  add_metadata: true
```

---

## 📊 Sample Output Dataset

Excerpt from generated `output/sample_books_dataset.csv`:

| title | price | availability | rating | detail_url | source_url | scraped_at_utc | scraper_engine |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| A Light in the Attic | 51.77 | In stock | 3 | https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html | https://books.toscrape.com/catalogue/page-1.html | 2026-08-24T14:39:25Z | BeautifulSoup |
| Tipping the Velvet | 53.74 | In stock | 1 | https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html | https://books.toscrape.com/catalogue/page-1.html | 2026-08-24T14:39:25Z | BeautifulSoup |
| Soumission | 50.10 | In stock | 1 | https://books.toscrape.com/catalogue/soumission_998/index.html | https://books.toscrape.com/catalogue/page-1.html | 2026-08-24T14:39:25Z | BeautifulSoup |

---

## 🖱 No-Code Alternative Workflow (Octoparse & ParseHub Setup Guide)

For team members or non-technical stakeholders who require data extraction without writing code, visual point-and-click scraping tools like **Octoparse** or **ParseHub** offer a reliable alternative.

### 1. Octoparse Step-by-Step Setup Guide

#### Step 1: Initialize Task
1. Download and launch **Octoparse** desktop application.
2. Paste the target seed URL (e.g., `https://books.toscrape.com`) into the main search bar and click **Start**.
3. Octoparse will load the page in an embedded browser with auto-detection enabled.

#### Step 2: Visual Field Selection
1. Click on the first product card title (e.g., *A Light in the Attic*). Octoparse will highlight similar elements on the page.
2. Select **"Select all"** in the Action Tips panel to create a loop container.
3. Click **"Extract text of the selected element"** for titles, prices, ratings, and detail links.

#### Step 3: Handle Pagination
1. Scroll to the bottom of the page and click the **"Next"** pagination button.
2. In the Action Tips panel, select **"Click target link"**.
3. Toggle the option **"Load page in a loop"** to automatically iterate across all pages.

#### Step 4: Data Cleaning & Cloud Scheduling
1. Open the Data Field settings panel to clean extracted fields (apply Regex replace to remove currency symbols `£`/`$`).
2. Set execution mode to **Cloud Extraction** for scheduled weekly/monthly runs, or **Local Extraction** for instant execution.
3. Click **Export** and choose **CSV**, **Excel**, or **JSON**.

---

### 2. ParseHub Setup Guide

#### Step 1: Project Creation
1. Open **ParseHub** and click **New Project**.
2. Enter the target URL and click **Start project on this URL**.

#### Step 2: Command Building
1. By default, ParseHub creates a `Select` command. Click on a product title on the live page preview.
2. ParseHub auto-detects similar items (turns them green). Click the second item to confirm the pattern.
3. Rename the command to `book_title`.

#### Step 3: Extracting Relative Fields & Links
1. Click the `+` button next to the selection command and choose **Relative Select**.
2. Click the product title, then click the product price to link price extraction to the book title.
3. Repeat for stock availability and book image links.

#### Step 4: Run & Export
1. Click **Get Data** -> **Run**.
2. Once complete, download the generated dataset as **CSV** or **JSON**.

---

### ⚖ Code-Based Framework vs. No-Code Tools Comparison

| Feature / Criteria | ScrapeFlow (Python Framework) | No-Code Tools (Octoparse/ParseHub) |
| :--- | :--- | :--- |
| **Target Audience** | Developers, Data Engineers | Non-technical Analysts, Marketers |
| **Speed & Throughput** | High (Multi-threaded & Asynchronous with Scrapy) | Medium (Constrained by visual browser rendering) |
| **Automation / CI/CD** | Full CLI, Cron, Docker & Pipeline Integration | Cloud dashboard UI / API webhooks |
| **DOM Drift Resilience** | High (Primary + Array of Fallback Selectors) | Medium (May break on heavy redesigns) |
| **Data Cleaning** | Automated Pandas & Custom Logic Pipelines | Basic Regex & Text Replace Rules |
| **Cost** | 100% Free & Open Source | Free Tier + Paid Cloud Subscriptions |

---

## 📜 License
MIT License - Free for academic, personal, and commercial usage.
#   c o d e - a l p h a - t a s k 1  
 