
from typing import List, Dict, Any
from urllib.parse import urlparse

from ddgs import DDGS

from config import (
    TRUSTED_DOMAINS,
    NEWS_REGION,
    NEWS_TIME_LIMIT
)


# ============================================================
# 1. DUCKDUCKGO NEWS SEARCH
# ============================================================

def duckduckgo_search(
    query: str,
    max_results: int = 10
) -> List[Dict[str, Any]]:
    """
    Search actual news articles using DuckDuckGo News.
    """

    try:

        with DDGS() as ddgs:

            results = ddgs.news(
                query=query,
                region=NEWS_REGION,
                safesearch="moderate",
                timelimit=NEWS_TIME_LIMIT,
                max_results=max_results
            )

            return list(results)

    except Exception as error:

        print("DuckDuckGo News Search Error:", error)

        return []


# ============================================================
# 2. EXTRACT DOMAIN
# ============================================================

def get_domain(url: str) -> str:

    try:

        hostname = urlparse(url).hostname

        if not hostname:
            return ""

        return hostname.lower().rstrip(".")

    except Exception:
        return ""


# ============================================================
# 3. TRUSTED SOURCE VALIDATION
# ============================================================

def is_trusted_url(
    url: str,
    trusted_domains: List[str] = TRUSTED_DOMAINS
) -> bool:
    """
    Validate exact publisher domains or their subdomains.
    """

    hostname = get_domain(url)

    if not hostname:
        return False

    return any(
        hostname == domain.lower()
        or hostname.endswith("." + domain.lower())
        for domain in trusted_domains
    )


# ============================================================
# 4. FILTER TRUSTED RESULTS
# ============================================================

def filter_trusted_results(
    results: List[Dict[str, Any]],
    trusted_domains: List[str] = TRUSTED_DOMAINS
) -> List[Dict[str, Any]]:

    filtered = []

    for item in results:

        url = item.get("url") or item.get("href") or ""

        if url and is_trusted_url(url, trusted_domains):
            filtered.append(item)

    return filtered


# ============================================================
# 5. NORMALIZE SEARCH RESULTS
# ============================================================

def normalize_result(
    item: Dict[str, Any]
) -> Dict[str, Any]:

    url = item.get("url") or item.get("href") or ""

    return {

        "title": item.get("title", ""),

        "url": url,

        "snippet": (
            item.get("body")
            or item.get("snippet")
            or ""
        ),

        "source": (
            item.get("source")
            or get_domain(url)
        ),

        "published_date": (
            item.get("date")
            or item.get("published")
            or item.get("published_date")
            or ""
        )
    }


# ============================================================
# 6. DISPLAY NEWS SEARCH RESULTS
# ============================================================

def display_search_results(
    results: List[Dict[str, Any]]
):

    for index, item in enumerate(results, start=1):

        article = normalize_result(item)

        print(f"\nArticle {index}")
        print("Title:", article["title"])
        print("Source:", article["source"])
        print("Published:", article["published_date"])
        print("Domain:", get_domain(article["url"]))
        print("URL:", article["url"])
        print("Trusted:", is_trusted_url(article["url"]))
