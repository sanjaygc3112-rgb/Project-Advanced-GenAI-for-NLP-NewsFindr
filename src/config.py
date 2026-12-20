
import os
from pathlib import Path
from dotenv import load_dotenv

# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env", override=True)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-120b"
)

CUSTOMER_DB_PATH = os.getenv(
    "CUSTOMER_DB_PATH",
    str(PROJECT_ROOT / "customer.db")
)

MAX_RESULTS = int(os.getenv("MAX_RESULTS", "3"))

# ============================================================
# TRUSTED NEWS PUBLISHERS
# ============================================================

TRUSTED_DOMAINS = [

    # International news
    "reuters.com",
    "bbc.com",
    "apnews.com",
    "cnbc.com",
    "bloomberg.com",
    "theguardian.com",
    "aljazeera.com",

    # Indian news
    "thehindu.com",
    "indianexpress.com",
    "hindustantimes.com",
    "ndtv.com",
    "timesofindia.indiatimes.com",
    "economictimes.indiatimes.com",
    "business-standard.com",
    "livemint.com",
    "moneycontrol.com",

    # Automobile news
    "autocarindia.com",
    "autocar.co.uk",
    "carandbike.com",

    # Sports news
    "espncricinfo.com",
    "espn.com",
    "olympics.com",

    # Other international publications
    "washingtonpost.com",
    "nytimes.com"
]

# ============================================================
# DUCKDUCKGO CONFIGURATION
# ============================================================

NEWS_REGION = "in-en"
NEWS_TIME_LIMIT = "m"
NEWS_MAX_RESULTS_PER_INTEREST = 10
