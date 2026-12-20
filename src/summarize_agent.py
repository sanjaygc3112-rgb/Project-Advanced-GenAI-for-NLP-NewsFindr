from typing import Dict, List, Any
import requests
from bs4 import BeautifulSoup

from langchain_core.prompts import ChatPromptTemplate


def fetch_article_text(url: str, timeout: int = 12) -> str:
    """
    Fetch page text from URL.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        r = requests.get(url, headers=headers, timeout=timeout)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")

        # Remove irrelevant tags
        for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "aside"]):
            tag.decompose()

        text = " ".join(soup.get_text(separator=" ", strip=True).split())
        return text[:12000]  # keep prompt manageable
    except Exception:
        return ""


def summarize_article(llm, title: str, url: str, text: str, interests: List[str]) -> str:
    """
    Summarize an article in a concise way.
    """
    if not text:
        text = f"Title: {title}\nURL: {url}\nThis article could not be fully fetched. Use the title and URL to infer context."

    prompt = ChatPromptTemplate.from_messages([
        ("system",
         "You are a news summarizer. Write a short factual summary in 3-4 lines. "
         "Mention why it matters and keep it simple."),
        ("user",
         "Customer interests: {interests}\n\n"
         "Article title: {title}\n"
         "Article URL: {url}\n"
         "Article text:\n{text}\n\n"
         "Summarize this news.")
    ])

    msg = prompt.invoke({
        "interests": ", ".join(interests),
        "title": title,
        "url": url,
        "text": text
    })
    response = llm.invoke(msg)
    return response.content if hasattr(response, "content") else str(response)


def summarize_top_articles(llm, articles: List[Dict[str, Any]], interests: List[str]) -> List[Dict[str, Any]]:
    """
    Summarize top news articles.
    """
    output = []
    for art in articles:
        title = art.get("title", "")
        url = art.get("url", "")
        snippet = art.get("snippet", "")
        text = fetch_article_text(url)
        summary = summarize_article(llm, title, url, text or snippet, interests)

        output.append({
            "title": title,
            "url": url,
            "source": art.get("source", ""),
            "summary": summary
        })
    return output