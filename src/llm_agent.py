from typing import List, Dict, Any

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

from config import GROQ_API_KEY, GROQ_MODEL


def load_llm():
    """
    Load Groq LLM.
    """
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is missing. Set it in your .env file.")
    llm = ChatGroq(
        api_key=GROQ_API_KEY,
        model=GROQ_MODEL,
        temperature=0.2,
    )
    return llm


def test_llm(llm) -> str:
    """
    Check that the LLM responds to a simple query.
    """
    response = llm.invoke("What is artificial intelligence in one short sentence?")
    return response.content if hasattr(response, "content") else str(response)


def generate_search_query(llm, interests: List[str]) -> str:
    """
    Expand customer interests into a precise latest-news search query.
    """
    interests_text = ", ".join(interests) if interests else "general news"

    prompt = ChatPromptTemplate.from_messages([
        ("system", "You generate concise web search queries for latest news. Return only the query text."),
        ("user", "Customer interests: {interests}\nCreate one search query for the latest relevant news.")
    ])

    msg = prompt.invoke({"interests": interests_text})
    response = llm.invoke(msg)
    query = response.content if hasattr(response, "content") else str(response)
    return query.strip().replace("\n", " ")




def filter_and_rank_urls(
    llm,
    interests,
    search_results
):
    """
    Use Groq to select the three most relevant news articles.

    The LLM can select only from supplied search results.
    URL validation is performed independently in pipeline.py.
    """

    import json

    from langchain_core.prompts import ChatPromptTemplate

    # Prepare original search results.
    articles = []

    for index, item in enumerate(search_results, start=1):

        articles.append({
            "title": item.get("title", ""),
            "url": item.get("url") or item.get("href", ""),
            "snippet": (
                item.get("body")
                or item.get("snippet")
                or ""
            ),
            "source": item.get("source", ""),
            "date": (
                item.get("date")
                or item.get("published")
                or ""
            )
        })

    # JSON braces are escaped using double braces.
    prompt = ChatPromptTemplate.from_messages([

        (
            "system",
            """
            You are NewsFindr's News Relevance Selection Agent.

            Your task is to select the most relevant and recent
            news articles according to customer interests.

            STRICT RULES:

            1. Select ONLY from the supplied search results.
            2. Never invent article URLs.
            3. Never modify original URLs.
            4. Prefer articles directly related to customer interests.
            5. Prefer articles with recent publication dates.
            6. Select a maximum of three articles.
            7. Avoid duplicate articles.
            8. Return valid JSON only.
            9. Do not include markdown code fences.

            REQUIRED JSON FORMAT:

            {{
                "selected_articles": [
                    {{
                        "title": "Original article title",
                        "url": "Original article URL",
                        "reason": "Why this article is relevant"
                    }}
                ]
            }}

            Return an empty selected_articles list if no
            suitable articles are available.
            """
        ),

        (
            "human",
            """
            CUSTOMER INTERESTS:

            {interests}

            AVAILABLE NEWS ARTICLES:

            {articles}

            Select the top three most relevant and latest
            news articles for this customer.
            """
        )

    ])

    # Prepare LLM input.
    message = prompt.invoke({

        "interests": ", ".join(interests),

        "articles": json.dumps(
            articles,
            indent=2,
            ensure_ascii=False
        )

    })

    # Execute Groq LLM.
    response = llm.invoke(message)

    result = (
        response.content
        if hasattr(response, "content")
        else str(response)
    )

    print("\n========== LLM NEWS SELECTION ==========")
    print(result)
    print("========================================")

    return result




def generate_reason(llm, interests: List[str], title: str, url: str, snippet: str = "") -> str:
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You write short recommendation reasons for news articles."),
        ("user",
         "Customer interests: {interests}\n"
         "Article title: {title}\n"
         "URL: {url}\n"
         "Snippet: {snippet}\n\n"
         "Write a 1-2 line reason why this article is relevant and trustworthy.")
    ])
    msg = prompt.invoke({
        "interests": ", ".join(interests),
        "title": title,
        "url": url,
        "snippet": snippet
    })
    response = llm.invoke(msg)
    return response.content if hasattr(response, "content") else str(response)