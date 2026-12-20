
import re
from datetime import datetime, timezone
from typing import Dict, Any, List
from urllib.parse import urlparse

from config import MAX_RESULTS

from db_agent import (
    run_customer_sql_agent,
    parse_interests
)

from llm_agent import (
    generate_search_query,
    filter_and_rank_urls,
    generate_reason
)

from search_agent import (
    duckduckgo_search,
    normalize_result,
    is_trusted_url
)

from summarize_agent import summarize_top_articles


# ============================================================
# 1. URL NORMALIZATION
# ============================================================

def canonical_url(url: str) -> str:
    """
    Normalize URLs to identify duplicates.
    Removes query parameters and fragments for matching.
    """

    try:

        parsed = urlparse(str(url).strip())

        hostname = (parsed.hostname or "").lower().rstrip(".")

        if not hostname:
            return ""

        if parsed.scheme.lower() not in ("http", "https"):
            return ""

        path = parsed.path.rstrip("/") or "/"

        return f"{hostname}{path}"

    except Exception:
        return ""


# ============================================================
# 2. PUBLICATION DATE PARSING
# ============================================================

def parse_publication_date(value):

    if not value:
        return datetime.min.replace(tzinfo=timezone.utc)

    try:

        date_value = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        if date_value.tzinfo is None:

            date_value = date_value.replace(
                tzinfo=timezone.utc
            )

        return date_value

    except (ValueError, TypeError):

        return datetime.min.replace(
            tzinfo=timezone.utc
        )


# ============================================================
# 3. RELEVANCE SCORING
# ============================================================

def calculate_relevance(
    article: Dict[str, Any],
    interests: List[str]
) -> int:
    """
    Score articles according to customer interests and
    the interest-specific search that retrieved the article.
    """

    content = (
        str(article.get("title", "")) + " " +
        str(article.get("snippet", ""))
    ).lower()

    matched_interests = article.get(
        "matched_interests", []
    )

    score = len(set(matched_interests)) * 3

    stop_words = {
        "the", "and", "for", "with", "from",
        "latest", "news", "about", "india"
    }

    for interest in interests:

        interest = interest.strip().lower()

        if not interest:
            continue

        if interest in content:
            score += 2

        words = re.findall(r"\w+", interest)

        for word in words:

            if word in stop_words or len(word) <= 2:
                continue

            if word in content:
                score += 1

    return score


# ============================================================
# 4. EXTRACT URLS FROM LLM OUTPUT
# ============================================================

def extract_llm_urls(llm_output) -> List[str]:
    """
    Extract article URLs selected by Groq.
    """

    if hasattr(llm_output, "content"):
        llm_output = llm_output.content

    text_parts = []

    def collect_text(value):

        if isinstance(value, str):
            text_parts.append(value)

        elif isinstance(value, dict):

            for nested_value in value.values():
                collect_text(nested_value)

        elif isinstance(value, list):

            for nested_value in value:
                collect_text(nested_value)

    collect_text(llm_output)

    combined_text = "\n".join(text_parts)

    urls = re.findall(
        r"https?://[^\s\"'<>]+",
        combined_text
    )

    return list(dict.fromkeys(
        url.rstrip(".,);]}") for url in urls
    ))


# ============================================================
# 5. PREPARE TRUSTED ARTICLES
# ============================================================

def prepare_trusted_articles(
    raw_results: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Normalize news, validate publisher domains and
    remove duplicate URLs.
    """

    articles = []
    seen_urls = set()

    for raw in raw_results:

        article = normalize_result(raw)

        url = article.get("url", "")

        normalized_url = canonical_url(url)

        if not normalized_url:
            continue

        if normalized_url in seen_urls:
            continue

        if not is_trusted_url(url):
            continue

        seen_urls.add(normalized_url)

        article["published_date"] = (
            article.get("published_date")
            or raw.get("date")
            or ""
        )

        article["matched_interests"] = (
            raw.get("matched_interests", [])
        )

        article["relevance_score"] = 0

        articles.append(article)

    return articles


# ============================================================
# 6. INTEREST-SPECIFIC SEARCH
# ============================================================

def search_customer_interests(
    llm,
    interests: List[str],
    max_per_interest: int = 10
):
    """
    Generate an expanded search query for each interest,
    retrieve news and combine duplicate-free results.
    """

    expanded_queries = []
    all_results = {}

    print("\n[NewsFindr] Starting interest-based news searches...")

    for interest in interests:

        print(f"\nSearching Interest: {interest}")

        # Generate an expanded search query with Groq.
        query = generate_search_query(
            llm,
            [interest]
        )

        query = str(query).strip()

        if not query:
            query = f"latest {interest} news India"

        expanded_queries.append({
            "interest": interest,
            "query": query
        })

        print("Expanded Query:", query)

        # Retrieve news.
        try:

            results = duckduckgo_search(
                query,
                max_results=max_per_interest
            )

        except Exception as error:

            print(
                f"Search failed for {interest}:",
                error
            )

            continue

        print("Results Retrieved:", len(results))

        # Merge and deduplicate across interests.
        for raw in results:

            url = raw.get("url") or raw.get("href") or ""

            normalized_url = canonical_url(url)

            if not normalized_url:
                continue

            if normalized_url not in all_results:

                article = dict(raw)

                article["matched_interests"] = [interest]

                all_results[normalized_url] = article

            else:

                existing_interests = (
                    all_results[normalized_url]
                    .setdefault("matched_interests", [])
                )

                if interest not in existing_interests:
                    existing_interests.append(interest)

    return expanded_queries, list(all_results.values())


# ============================================================
# 7. LLM URL SELECTION
# ============================================================

def select_articles_with_llm(
    llm,
    interests: List[str],
    trusted_articles: List[Dict[str, Any]],
    max_results: int = 3
):
    """
    Ask Groq to select relevant article URLs.

    Every selected URL is checked against the trusted
    original search results. Unverified URLs are rejected.
    """

    if not trusted_articles:
        return [], "No trusted candidates"

    llm_candidates = []

    for article in trusted_articles:

        llm_candidates.append({

            "title": article["title"],

            "url": article["url"],

            "href": article["url"],

            "body": article["snippet"],

            "source": article["source"],

            "date": article["published_date"],

            "matched_interests": article["matched_interests"]
        })

    # LLM relevance filtering.
    llm_output = filter_and_rank_urls(
        llm,
        interests,
        llm_candidates
    )

    requested_urls = extract_llm_urls(llm_output)

    available_articles = {
        canonical_url(article["url"]): article
        for article in trusted_articles
    }

    selected = []
    selected_keys = set()

    # Keep only URLs that exist in original search results
    # and pass trusted publisher validation.
    for url in requested_urls:

        normalized = canonical_url(url)

        article = available_articles.get(normalized)

        if article is None:
            continue

        if normalized in selected_keys:
            continue

        selected_keys.add(normalized)

        selected.append(article)

        if len(selected) >= max_results:
            break

    # Transparent fallback: only trusted original results.
    # Never insert an untrusted or invented URL.
    if not selected:

        selection_method = (
            "Trusted-source relevance/date fallback"
        )

    else:

        selection_method = "LLM selected URLs"

    # If LLM selects fewer than required, complete the
    # selection using remaining verified trusted results.
    if len(selected) < max_results:

        ranked_articles = sorted(
            trusted_articles,
            key=lambda article: (
                article["relevance_score"],
                parse_publication_date(
                    article["published_date"]
                )
            ),
            reverse=True
        )

        for article in ranked_articles:

            normalized = canonical_url(article["url"])

            if normalized in selected_keys:
                continue

            selected.append(article)

            selected_keys.add(normalized)

            if len(selected) >= max_results:
                break

        if requested_urls and selected:
            selection_method = "LLM selection + trusted ranking completion"

    # Re-rank final candidates by relevance, then freshness.
    selected.sort(
        key=lambda article: (
            article["relevance_score"],
            parse_publication_date(
                article["published_date"]
            )
        ),
        reverse=True
    )

    return selected[:max_results], selection_method


# ============================================================
# 8. COMPLETE NEWSFINDR PIPELINE
# ============================================================

def run_newsfindr(
    email: str,
    llm,
    max_results: int = MAX_RESULTS,
    customer_data=None
) -> Dict[str, Any]:
    """
    Complete NewsFindr Agentic AI pipeline.

    Email
      -> SQL Agent
      -> Customer Interests
      -> Query Expansion
      -> DuckDuckGo News
      -> Trusted Publisher Validation
      -> LLM URL Selection
      -> Ranking
      -> Article Summarization
      -> Recommendations
    """

    if max_results < 1:
        raise ValueError("max_results must be at least 1.")

    # --------------------------------------------------------
    # STEP 1: CUSTOMER PROFILE AND SQL AGENT
    # --------------------------------------------------------

    print("\n[NewsFindr] Retrieving customer profile...")

    if customer_data is None:

        sql_result = run_customer_sql_agent(
            email=email,
            llm=llm
        )

        if not sql_result["found"]:

            return {
                "found": False,
                "email": email,
                "message": "Customer not found in database."
            }

        customer = sql_result["customer"]

        interests = sql_result["interests"]

    else:

        customer = customer_data

        if (
            customer.get("email", "").strip().lower()
            != email.strip().lower()
        ):
            raise ValueError(
                "Customer profile email does not match input."
            )

        interests = parse_interests(
            customer.get("interests")
        )

        sql_result = {
            "found": True,
            "customer": customer,
            "interests": interests,
            "agent_answer": "Verified customer profile supplied.",
            "tool_names": []
        }

    if not interests:

        return {
            "found": True,
            "customer": customer,
            "interests": [],
            "sql_tool_calls": sql_result["tool_names"],
            "sql_agent_answer": sql_result["agent_answer"],
            "final_articles": [],
            "message": "No customer interests are recorded."
        }

    print("Customer:", customer["name"])

    print("Interests:", interests)

    # --------------------------------------------------------
    # STEP 2: INTEREST-SPECIFIC SEARCH QUERIES
    # --------------------------------------------------------

    expanded_queries, raw_results = search_customer_interests(
        llm,
        interests,
        max_per_interest=10
    )

    expanded_query_text = " | ".join(
        item["query"]
        for item in expanded_queries
    )

    print("\n[NewsFindr] Expanded Queries:")

    for item in expanded_queries:

        print(
            item["interest"],
            "->",
            item["query"]
        )

    print("\nTotal Unique Search Results:", len(raw_results))

    # --------------------------------------------------------
    # STEP 3: CHECK SEARCH RESULTS
    # --------------------------------------------------------

    if not raw_results:

        return {
            "found": True,
            "customer": customer,
            "interests": interests,
            "sql_tool_calls": sql_result["tool_names"],
            "sql_agent_answer": sql_result["agent_answer"],
            "expanded_query": expanded_query_text,
            "expanded_queries": expanded_queries,
            "raw_results_count": 0,
            "trusted_results_count": 0,
            "final_articles": [],
            "message": "No DuckDuckGo news results were found."
        }

    print("\n[NewsFindr] Raw Results:", len(raw_results))

    # --------------------------------------------------------
    # STEP 4: TRUSTED PUBLISHER FILTERING
    # --------------------------------------------------------

    trusted_articles = prepare_trusted_articles(
        raw_results
    )

    print(
        "[NewsFindr] Trusted Articles:",
        len(trusted_articles)
    )

    # Diagnostic publisher reporting.
    print("\nPublisher Validation:")

    for raw in raw_results:

        article = normalize_result(raw)

        print(
            article["source"],
            "|",
            is_trusted_url(article["url"]),
            "|",
            article["url"]
        )

    if not trusted_articles:

        return {
            "found": True,
            "customer": customer,
            "interests": interests,
            "sql_tool_calls": sql_result["tool_names"],
            "sql_agent_answer": sql_result["agent_answer"],
            "expanded_query": expanded_query_text,
            "expanded_queries": expanded_queries,
            "raw_results_count": len(raw_results),
            "trusted_results_count": 0,
            "final_articles": [],
            "message": (
                "No search results matched the trusted publisher "
                "allow-list. Review the publisher validation output."
            )
        }

    # --------------------------------------------------------
    # STEP 5: RELEVANCE SCORING
    # --------------------------------------------------------

    for article in trusted_articles:

        article["relevance_score"] = calculate_relevance(
            article,
            interests
        )

    # --------------------------------------------------------
    # STEP 6: LLM URL SELECTION
    # --------------------------------------------------------

    print("\n[NewsFindr] Starting LLM URL selection...")

    final_candidates, selection_method = select_articles_with_llm(
        llm,
        interests,
        trusted_articles,
        max_results
    )

    print("Selection Method:", selection_method)

    print("Selected Articles:", len(final_candidates))

    if not final_candidates:

        return {
            "found": True,
            "customer": customer,
            "interests": interests,
            "sql_tool_calls": sql_result["tool_names"],
            "sql_agent_answer": sql_result["agent_answer"],
            "expanded_query": expanded_query_text,
            "raw_results_count": len(raw_results),
            "trusted_results_count": len(trusted_articles),
            "selection_method": selection_method,
            "final_articles": [],
            "message": "No suitable trusted articles were selected."
        }

    # --------------------------------------------------------
    # STEP 7: SUMMARIZE ARTICLES WITH GROQ
    # --------------------------------------------------------

    print("\n[NewsFindr] Generating article summaries...")

    summaries = summarize_top_articles(
        llm,
        final_candidates,
        interests
    )

    # --------------------------------------------------------
    # STEP 8: GENERATE RECOMMENDATION REASONS
    # --------------------------------------------------------

    final_articles = []

    for summary_item in summaries:

        article_url = summary_item.get("url", "")

        matching_article = next(
            (
                item
                for item in final_candidates
                if canonical_url(item["url"])
                == canonical_url(article_url)
            ),
            None
        )

        if matching_article is None:
            continue

        reason = generate_reason(
            llm,
            interests,
            summary_item["title"],
            article_url,
            summary_item.get("summary", "")[:400]
        )

        final_articles.append({

            "title": summary_item["title"],

            "url": article_url,

            "source": summary_item.get(
                "source",
                matching_article["source"]
            ),

            "published_date": matching_article[
                "published_date"
            ],

            "summary": summary_item.get("summary", ""),

            "reason": reason,

            "matched_interests": matching_article[
                "matched_interests"
            ],

            "relevance_score": matching_article[
                "relevance_score"
            ]
        })

    # --------------------------------------------------------
    # STEP 9: RETURN FINAL RESULT
    # --------------------------------------------------------

    return {

        "found": True,

        "customer": customer,

        "interests": interests,

        "sql_tool_calls": sql_result["tool_names"],

        "sql_agent_answer": sql_result["agent_answer"],

        "expanded_query": expanded_query_text,

        "expanded_queries": expanded_queries,

        "raw_results_count": len(raw_results),

        "trusted_results_count": len(trusted_articles),

        "selection_method": selection_method,

        "final_articles": final_articles
    }


# ============================================================
# 10. TEST THREE CUSTOMERS
# ============================================================

def run_for_multiple_emails(
    email_list: List[str],
    llm,
    max_results: int = 3
) -> List[Dict[str, Any]]:
    """
    Run NewsFindr for multiple customer emails.
    """

    results = []

    for index, email in enumerate(email_list, start=1):

        print("\n" + "=" * 75)

        print(f"NEWSFINDR TEST CASE {index}")

        print("=" * 75)

        result = run_newsfindr(
            email=email,
            llm=llm,
            max_results=max_results
        )

        results.append(result)

    return results
