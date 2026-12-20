
import json
import sys
from pathlib import Path

import pytest

# ------------------------------------------------------------
# PROJECT PATH
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

sys.path.insert(0, str(SRC_PATH))

import pipeline


# ============================================================
# 1. SAMPLE CUSTOMER
# ============================================================

@pytest.fixture
def sample_customer():

    return {
        "id": 1,
        "customer_id": "TEST001",
        "name": "Test Customer",
        "email": "test@example.com",
        "interests": '["Technology", "Automobile"]',
        "last_updated": "2026-12-19 10:00:00"
    }


# ============================================================
# 2. SAMPLE TRUSTED NEWS RESULTS
# ============================================================

@pytest.fixture
def sample_articles():

    return [

        {
            "title": "Latest Technology and AI Developments",
            "url": "https://www.reuters.com/technology/ai-update/",
            "body": "Latest artificial intelligence developments.",
            "source": "Reuters",
            "date": "2026-12-19T10:00:00+00:00"
        },

        {
            "title": "Latest Automobile Industry Developments",
            "url": "https://www.bbc.com/news/business/automobile",
            "body": "New developments in automobile technology.",
            "source": "BBC",
            "date": "2026-12-18T10:00:00+00:00"
        },

        {
            "title": "Technology and Automobile Industry News",
            "url": "https://apnews.com/article/technology-automobile",
            "body": "Automobile and technology industry updates.",
            "source": "Associated Press",
            "date": "2026-12-17T10:00:00+00:00"
        }
    ]


# ============================================================
# 3. MOCK EXTERNAL SERVICES
# ============================================================

def configure_pipeline_mocks(
    monkeypatch,
    sample_customer,
    sample_articles,
    selected_urls=None
):
    """
    Replace external LLM, SQL, search and summary calls
    with predictable test responses.
    """

    # Mock SQL Agent.
    monkeypatch.setattr(

        pipeline,

        "run_customer_sql_agent",

        lambda email, llm: {

            "found": True,

            "customer": sample_customer,

            "interests": [
                "Technology",
                "Automobile"
            ],

            "agent_answer": "Test customer retrieved.",

            "tool_names": [
                "sql_db_list_tables",
                "sql_db_schema",
                "sql_db_query_checker",
                "sql_db_query"
            ]
        }
    )

    # Mock query generation.
    monkeypatch.setattr(

        pipeline,

        "generate_search_query",

        lambda llm, interests: (
            f"latest {interests[0]} news December 2026"
        )
    )

    # Mock DuckDuckGo.
    def fake_search(query, max_results=10):

        return [
            dict(article)
            for article in sample_articles[:max_results]
        ]

    monkeypatch.setattr(
        pipeline,
        "duckduckgo_search",
        fake_search
    )

    # Mock Groq URL selection.
    if selected_urls is None:

        selected_urls = [
            article["url"]
            for article in sample_articles
        ]

    def fake_llm_filter(llm, interests, search_results):

        return json.dumps({

            "selected_articles": [

                {
                    "title": "Selected test article",
                    "url": url,
                    "reason": "Matches customer interests."
                }

                for url in selected_urls
            ]

        })

    monkeypatch.setattr(
        pipeline,
        "filter_and_rank_urls",
        fake_llm_filter
    )

    # Mock article summarization.
    def fake_summarize(llm, articles, interests):

        return [

            {
                "title": article["title"],
                "url": article["url"],
                "source": article["source"],
                "summary": (
                    f"Test summary for {article['title']}"
                )
            }

            for article in articles

        ]

    monkeypatch.setattr(
        pipeline,
        "summarize_top_articles",
        fake_summarize
    )

    # Mock recommendation explanation.
    monkeypatch.setattr(

        pipeline,

        "generate_reason",

        lambda llm, interests, title, url, snippet="": (
            "Recommended because it matches customer interests."
        )
    )


# ============================================================
# 4. TEST COMPLETE NEWSFINDR PIPELINE
# ============================================================

def test_run_newsfindr_success(
    monkeypatch,
    sample_customer,
    sample_articles
):

    configure_pipeline_mocks(
        monkeypatch,
        sample_customer,
        sample_articles
    )

    result = pipeline.run_newsfindr(
        email="test@example.com",
        llm=object(),
        max_results=3
    )

    assert result["found"] is True

    assert result["customer"]["name"] == "Test Customer"

    assert result["interests"] == [
        "Technology",
        "Automobile"
    ]

    assert len(result["expanded_queries"]) == 2

    assert result["raw_results_count"] == 3

    assert result["trusted_results_count"] == 3

    assert len(result["final_articles"]) == 3

    assert all(
        article["summary"]
        for article in result["final_articles"]
    )

    assert all(
        "https://www.reuters.com/" in article["url"]
        or "https://www.bbc.com/" in article["url"]
        or "https://apnews.com/" in article["url"]
        for article in result["final_articles"]
    )

    assert "sql_db_query" in result["sql_tool_calls"]


# ============================================================
# 5. TEST UNTRUSTED ARTICLES ARE REJECTED
# ============================================================

def test_untrusted_articles_are_rejected(
    monkeypatch,
    sample_customer
):

    untrusted_articles = [

        {
            "title": "Unverified News",
            "url": "https://unknown-example.com/news/",
            "body": "Unverified content.",
            "source": "Unknown",
            "date": "2026-12-19T10:00:00+00:00"
        }

    ]

    configure_pipeline_mocks(
        monkeypatch,
        sample_customer,
        untrusted_articles
    )

    result = pipeline.run_newsfindr(
        email="test@example.com",
        llm=object(),
        max_results=3
    )

    assert result["trusted_results_count"] == 0

    assert result["final_articles"] == []

    assert "trusted" in result["message"].lower()


# ============================================================
# 6. TEST INVENTED URL REJECTION
# ============================================================

def test_invented_llm_urls_are_not_accepted(
    monkeypatch,
    sample_customer,
    sample_articles
):

    invented_url = (
        "https://unknown-example.com/fabricated-news/"
    )

    configure_pipeline_mocks(
        monkeypatch,
        sample_customer,
        sample_articles,
        selected_urls=[invented_url]
    )

    result = pipeline.run_newsfindr(
        email="test@example.com",
        llm=object(),
        max_results=3
    )

    assert result["selection_method"] == (
        "Trusted-source relevance/date fallback"
    )

    assert len(result["final_articles"]) == 3

    assert all(
        pipeline.is_trusted_source(article["url"])
        for article in result["final_articles"]
    )

    assert all(
        invented_url != article["url"]
        for article in result["final_articles"]
    )


# ============================================================
# 7. TEST CUSTOMER NOT FOUND
# ============================================================

def test_customer_not_found(monkeypatch):

    monkeypatch.setattr(

        pipeline,

        "run_customer_sql_agent",

        lambda email, llm: {
            "found": False,
            "email": email,
            "customer": None
        }
    )

    result = pipeline.run_newsfindr(
        email="unknown@example.com",
        llm=object()
    )

    assert result["found"] is False

    assert result["message"] == (
        "Customer not found in database."
    )


# ============================================================
# 8. TEST CUSTOMER PROFILE EMAIL MISMATCH
# ============================================================

def test_customer_email_mismatch(
    sample_customer
):

    with pytest.raises(ValueError):

        pipeline.run_newsfindr(
            email="different@example.com",
            llm=object(),
            customer_data=sample_customer
        )


# ============================================================
# 9. TEST URL NORMALIZATION
# ============================================================

def test_canonical_url():

    url = (
        "https://www.reuters.com/technology/news/"
        "?source=test#section"
    )

    result = pipeline.canonical_url(url)

    assert result == (
        "www.reuters.com/technology/news"
    )


# ============================================================
# 10. TEST RELEVANCE CALCULATION
# ============================================================

def test_calculate_relevance():

    article = {

        "title": "Latest Technology News",

        "snippet": "New automobile technology developments."

    }

    score = pipeline.calculate_relevance(
        article,
        ["Technology", "Automobile"]
    )

    assert score > 0


# ============================================================
# 11. TEST PUBLICATION DATE
# ============================================================

def test_parse_publication_date():

    result = pipeline.parse_publication_date(
        "2026-12-19T10:00:00+00:00"
    )

    assert result.year == 2026

    assert result.month == 12

    assert result.day == 19


# ============================================================
# 12. TEST LLM URL EXTRACTION
# ============================================================

def test_extract_llm_urls():

    response = json.dumps({

        "selected_articles": [

            {
                "title": "Technology News",
                "url": "https://www.reuters.com/technology/news/"
            }

        ]

    })

    urls = pipeline.extract_llm_urls(response)

    assert urls == [
        "https://www.reuters.com/technology/news/"
    ]
