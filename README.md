# NewsFindr

NewsFindr is an Agentic AI-based personalized news retrieval system built for the **Advanced GenAI for NLP** project. Given a customer's email address, it looks up their profile and stored interests in a SQLite database, expands those interests into timely search queries using a Groq-hosted LLM, fetches live articles via DuckDuckGo News, filters for trusted publishers, ranks the best matches, and generates concise, explainable summaries.

---

## Why NewsFindr?

Most news feeds and search engines flood readers with clickbait, outdated stories, or content from unverified domains. NewsFindr tackles this with a structured multi-agent pipeline:

- **Personalization from Customer Profiles:** Reads customer interests directly from the `customers` table via a read-only LangChain SQL Agent.
- **Smart Query Expansion:** Uses Groq (`ChatGroq`) to turn broad topic tags (like `Technology`, `Automobile`, or `Science`) into focused latest-news queries.
- **Trusted Source Filtering:** Validates every candidate URL against a curated allow-list of credible international, Indian, automotive, and sports publishers.
- **Zero-Hallucination URL Selection:** Forces the LLM to pick only from verified search results and cross-checks every returned URL against the original candidate list.
- **Concise Summaries & Reasoning:** Extracts article content with `BeautifulSoup` and produces a 3–4 line summary along with a short explanation of why each article fits the reader.

---

## System Architecture

```text
Customer Email
      │
      ▼
┌───────────────────────────────┐
│   SQL Agent (LangChain)       │
│   Read-only SQLite lookup     │
└───────────────┬───────────────┘
                │ Customer Profile & Interests
                ▼
┌───────────────────────────────┐
│   Groq LLM Query Expansion    │
│   Interest -> News Query      │
└───────────────┬───────────────┘
                │ Expanded Queries
                ▼
┌───────────────────────────────┐
│   Search Agent (DuckDuckGo)   │
│   Live News Retrieval         │
└───────────────┬───────────────┘
                │ Raw Articles
                ▼
┌───────────────────────────────┐
│   Trusted Domain Filter       │
│   Allow-list + Deduplication  │
└───────────────┬───────────────┘
                │ Verified Candidates
                ▼
┌───────────────────────────────┐
│   LLM Selection & Ranking     │
│   Top 3 Verified URLs         │
└───────────────┬───────────────┘
                │ Selected Articles
                ▼
┌───────────────────────────────┐
│   Summarization Agent         │
│   BS4 Extract + Groq Summary  │
└───────────────┬───────────────┘
                │
                ▼
  Personalized News Report (Top 3)
```

---

## Database Schema

The SQLite database (`customer.db`) contains a single table named `customers`:

| Column | Description |
|---|---|
| `id` | Auto-incrementing internal numeric primary key |
| `customer_id` | External unique identifier for the customer |
| `name` | Customer's first name |
| `email` | Unique customer email address used for lookup |
| `interests` | List of topic interests (JSON array or comma-separated text) |
| `last_updated` | Timestamp of the last record creation or update |

---

## Tech Stack

- **Language:** Python 3.11
- **Agent & LLM Framework:** LangChain, LangGraph, `langchain-community`, `langchain-groq`
- **LLM Provider:** Groq (`openai/gpt-oss-120b` by default)
- **Database:** SQLite + SQLAlchemy (enforced read-only via `PRAGMA query_only = ON`)
- **News Search:** DuckDuckGo News (`ddgs`)
- **Article Extraction:** `requests`, `beautifulsoup4`, `lxml`
- **Testing & Notebook:** `pytest`, Jupyter Notebook

---

## Project Structure

```text
NewsFindr/
├── main.py                     # CLI entry point
├── customer.db                 # SQLite customer profile database
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
├── README.md
├── src/
│   ├── config.py               # Environment config, model settings, trusted domains
│   ├── db_agent.py             # Read-only LangChain SQL Agent and email verification
│   ├── llm_agent.py            # Groq LLM setup, query expansion, URL selection, reasoning
│   ├── search_agent.py         # DuckDuckGo news search, domain validation, normalization
│   ├── summarize_agent.py      # Web scraping with BeautifulSoup and Groq summarization
│   └── pipeline.py             # End-to-end NewsFindr orchestration pipeline
├── tests/
│   ├── test_db_agent.py
│   ├── test_search_agent.py
│   └── test_pipeline.py
└── notebooks/
    └── NewsFindr.ipynb         # Full executed project notebook
```

---

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/sanjaygc3112-rgb/Project-Advanced-GenAI-for-NLP-NewsFindr.git
cd Project-Advanced-GenAI-for-NLP-NewsFindr
```

### 2. Create a Virtual Environment & Install Dependencies

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

Install the required packages:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the project root with your Groq API key and settings:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
CUSTOMER_DB_PATH=customer.db
MAX_RESULTS=3
```

---

## Running the Project

### CLI Application

Run the interactive script and enter a registered customer email when prompted:

```bash
python main.py
```

### Jupyter Notebook

The complete walkthrough—covering LLM initialization, SQL Agent execution, DuckDuckGo search + trusted domain filtering, URL selection, summarization, and 3 end-to-end customer queries—is available in `notebooks/NewsFindr.ipynb`.

### Automated Tests

Run the test suite with:

```bash
pytest -v
```
