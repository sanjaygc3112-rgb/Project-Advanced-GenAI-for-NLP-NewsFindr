
import sys
from pathlib import Path

import pytest

# ------------------------------------------------------------
# PROJECT PATH
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

sys.path.insert(0, str(SRC_PATH))

import search_agent


# ============================================================
# 1. SAMPLE NEWS DATA
# ============================================================

@pytest.fixture
def sample_news():

    return [
        {
            "title": "Latest Artificial Intelligence Developments",
            "url": "https://www.reuters.com/technology/ai-news/",
            "body": "Latest developments in artificial intelligence.",
            "source": "Reuters",
            "date": "2026-12-19T10:00:00+00:00"
        },
        {
            "title": "Latest Automobile Industry News",
            "url": "https://www.bbc.com/news/business/automobile",
            "body": "Automobile industry developments.",
            "source": "BBC",
            "date": "2026-12-18T10:00:00+00:00"
        },
        {
            "title": "Unverified Technology Website",
            "url": "https://unknown-example.com/technology/",
            "body": "Some technology information.",
            "source": "Unknown Website",
            "date": "2026-12-17T10:00:00+00:00"
        }
    ]


# ============================================================
# 2. TEST DOMAIN EXTRACTION
# ============================================================

def test_get_domain():

    domain = search_agent.get_domain(
        "https://www.reuters.com/world/india/"
    )

    assert domain == "www.reuters.com"


# ============================================================
# 3. TEST TRUSTED DOMAIN
# ============================================================

def test_trusted_reuters_domain():

    result = search_agent.is_trusted_url(
        "https://www.reuters.com/technology/ai-news/"
    )

    assert result is True


# ============================================================
# 4. TEST TRUSTED SUBDOMAIN
# ============================================================

def test_trusted_subdomain():

    result = search_agent.is_trusted_url(
        "https://edition.reuters.com/news/"
    )

    assert result is True

# ============================================================
# 5. TEST LOOKALIKE DOMAIN REJECTION
# ============================================================

def test_reject_lookalike_domain():

    result = search_agent.is_trusted_url(
        "https://reuters.com.fake-example.com/news/"
    )

    assert result is False



# ============================================================
# 6. TEST NEWS RESULT NORMALIZATION
# ============================================================

def test_normalize_result(sample_news):

    article = search_agent.normalize_result(
        sample_news[0]
    )

    assert article["title"] == (
        "Latest Artificial Intelligence Developments"
    )

    assert article["url"].startswith("https://")

    assert article["source"] == "Reuters"

    assert article["published_date"].startswith("2026-12-19")


# ============================================================
# 7. TEST TRUSTED RESULT FILTERING
# ============================================================

def test_filter_trusted_results(sample_news):

    filtered = search_agent.filter_trusted_results(
        sample_news
    )

    assert len(filtered) == 2

    assert all(
        search_agent.is_trusted_url(item["url"])
        for item in filtered
    )


# ============================================================
# 8. TEST DUCKDUCKGO NEWS FUNCTION
# ============================================================

def test_duckduckgo_news_search(
    monkeypatch,
    sample_news
):
    """
    Mock DDGS so the test does not call external services.
    """

    class FakeDDGS:

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def news(self, **kwargs):

            assert kwargs["query"] == "latest technology news"

            assert kwargs["max_results"] == 3

            assert kwargs["timelimit"] == search_agent.NEWS_TIME_LIMIT

            return sample_news[:3]

    monkeypatch.setattr(
        search_agent,
        "DDGS",
        FakeDDGS
    )

    results = search_agent.duckduckgo_search(
        "latest technology news",
        max_results=3
    )

    assert len(results) == 3

    assert results[0]["source"] == "Reuters"


# ============================================================
# 9. TEST EMPTY SEARCH QUERY
# ============================================================

def test_empty_search_query(monkeypatch):

    def fake_news(self, **kwargs):
        return []

    class FakeDDGS:

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        news = fake_news

    monkeypatch.setattr(
        search_agent,
        "DDGS",
        FakeDDGS
    )

    results = search_agent.duckduckgo_search(
        "unknown topic",
        max_results=5
    )

    assert results == []


# ============================================================
# 10. TEST NEWS DISPLAY
# ============================================================

def test_display_search_results(
    sample_news,
    capsys
):

    search_agent.display_search_results(
        sample_news[:1]
    )

    output = capsys.readouterr().out

    assert "Artificial Intelligence" in output

    assert "Reuters" in output

    assert "Trusted: True" in output
