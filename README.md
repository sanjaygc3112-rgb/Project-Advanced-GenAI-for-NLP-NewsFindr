# NewsFindr
## Advanced Generative AI for Natural Language Processing

### AI-Powered Personalized News Retrieval Agent using Agentic AI

---

# 1. Project Overview

NewsFindr is an Agentic AI-based personalized news discovery system that retrieves relevant and trustworthy news articles based on individual customer interests.

The system combines:

- Large Language Models (LLM)
- SQL Database Agents
- Search Agents
- Natural Language Processing
- News Retrieval
- Article Summarization

to provide personalized news recommendations.

The objective of NewsFindr is to reduce information overload by automatically finding, filtering, ranking and summarizing the most relevant news for each customer.

---

# 2. Business Problem

Traditional news platforms provide thousands of articles every day. Users often face problems such as:

- Too much irrelevant information
- Difficulty finding trustworthy sources
- Lack of personalization
- Time-consuming manual search
- Outdated recommendations

NewsFindr solves this problem by creating an AI-powered news retrieval workflow.

The system understands customer preferences, searches latest news, validates trusted sources and generates personalized summaries.

---

# 3. Project Objectives

The main objectives are:

1. Retrieve customer profile information automatically.
2. Understand customer interests.
3. Generate intelligent search queries using LLM.
4. Retrieve latest news articles.
5. Filter trusted publishers.
6. Select the most relevant articles.
7. Generate concise summaries.
8. Provide explainable recommendations.

---

# 4. High-Level Architecture

```
                 User Email
                     |
                     |
                     v
          +--------------------+
          |   SQL Agent        |
          | Customer Retrieval |
          +--------------------+
                     |
                     |
                     v
             Customer Profile
        (Name, Email, Interests)
                     |
                     |
                     v
          +--------------------+
          |  Groq LLM Agent    |
          | Query Expansion    |
          +--------------------+
                     |
                     |
                     v
          Expanded News Queries
                     |
                     |
                     v
          +--------------------+
          | Search Agent       |
          | DuckDuckGo News    |
          +--------------------+
                     |
                     |
                     v
             News Articles
                     |
                     |
                     v
          +--------------------+
          | Validation Layer   |
          | Trusted Sources    |
          +--------------------+
                     |
                     |
                     v
          +--------------------+
          | LLM Ranking Agent  |
          | URL Selection      |
          +--------------------+
                     |
                     |
                     v
          +--------------------+
          | Summary Agent      |
          | Article Summary    |
          +--------------------+
                     |
                     |
                     v

          Personalized News Feed
```

---

# 5. Complete Program Execution Flow

The complete NewsFindr workflow works as follows:

---

## Step 1: Application Startup

When the user runs:

```
python main.py
```

the application performs:

- Loads environment variables
- Verifies customer database availability
- Initializes Groq LLM
- Tests LLM connectivity

Example:

```
Database verified successfully.

Groq LLM initialized successfully.

LLM Test Response:
Artificial Intelligence is...
```

---

# Step 2: User Authentication Using Email

The user provides a registered customer email.

Example:

```
Enter customer email address:

emma.a88fec03-c@gmail.com
```

The system sends this email to the SQL Agent.

---

# Step 3: SQL Agent Customer Retrieval

The SQL Agent performs the following actions:

### 1. Identify available tables

Tool:

```
sql_db_list_tables
```

Output:

```
customers
```

---

### 2. Read table structure

Tool:

```
sql_db_schema
```

The agent understands:

```
customers

id
customer_id
name
email
interests
last_updated
```

---

### 3. Generate SQL Query

The agent creates:

```sql
SELECT 
id,
customer_id,
name,
email,
interests,
last_updated

FROM customers

WHERE LOWER(email)
=
LOWER('customer_email');
```

---

### 4. Execute Query

Tool:

```
sql_db_query
```

Example result:

```
Customer Name:
Emma

Interests:
Technology, Automobile
```

---

# Step 4: Customer Interest Extraction

The system extracts customer preferences.

Example:

Input:

```
["Technology","Automobile"]
```

Converted into:

```
Technology

Automobile
```

These interests are passed to the Search Agent.

---

# Step 5: LLM Search Query Generation

The Groq LLM expands simple interests into meaningful news queries.

Example:

Customer Interest:

```
Technology
```

Generated Query:

```
latest technology news December 2026
```

Another example:

```
Automobile
```

Generated Query:

```
latest automobile industry news
```

This improves search accuracy.

---

# Step 6: News Retrieval Agent

The Search Agent uses DuckDuckGo News Search.

Responsibilities:

- Search latest news
- Retrieve article title
- Retrieve publisher
- Retrieve URL
- Retrieve publication date

Example:

```
Technology News

Reuters
https://reuters.com/technology/article

Published:
2026-12-19
```

---

# Step 7: Trusted Source Validation

The system validates publishers using configured trusted domains.

Example trusted sources:

```
reuters.com

bbc.com

apnews.com

cnbc.com

thehindu.com

indianexpress.com
```

Only trusted articles continue.

Example:

Accepted:

```
Reuters
True
```

Rejected:

```
Unknown Website
False
```

---

# Step 8: LLM Based Article Selection

The LLM receives:

- Customer interests
- Available news articles
- Article URLs
- Publisher information


The LLM selects:

- Relevant articles
- Latest articles
- Interest-matching articles

Example:

```
Top 3 Recommended Articles

1. AI Industry Growth Report
2. Latest Automobile Technology
3. Electric Vehicle Market Update
```

---

# Step 9: Article Summarization

The Summary Agent generates concise summaries.

Example:

Original article:

```
1000 words
```

Generated summary:

```
The article discusses the latest AI
developments and their impact on businesses.
```

---

# Step 10: Final Recommendation Output

The user receives:

```
================================

NEWSFINDR

Customer:
Emma

Interests:
Technology, Automobile


Recommended News:


1.
Title:
AI Industry Growth Report

Source:
Reuters

Summary:
AI investment continues to grow...


2.
Title:
Electric Vehicle Market Update

Source:
BBC

Summary:
EV adoption is increasing globally...


================================
```

---

# 6. Technology Stack

| Technology | Purpose |
|-|-|
| Python | Application Development |
| LangChain | Agent Framework |
| LangGraph | Agent Workflow |
| Groq LLM | Generative AI |
| SQLite | Customer Database |
| SQL Agent | Database Retrieval |
| DuckDuckGo News | News Search |
| BeautifulSoup | Article Extraction |
| SQLAlchemy | Database Connection |
| Pytest | Testing |
| Jupyter Notebook | Submission |

---

# 7. Project Folder Structure

```
NewsFindr/

│
├── main.py
├── customer.db
├── .env
├── .env.example
├── requirements.txt
├── README.md
│
├── src/
│
│   ├── config.py
│   ├── db_agent.py
│   ├── llm_agent.py
│   ├── search_agent.py
│   ├── summarize_agent.py
│   └── pipeline.py
│
├── tests/
│
│   ├── test_db_agent.py
│   ├── test_search_agent.py
│   └── test_pipeline.py
│
└── notebooks/

    └── NewsFindr.ipynb
```

---

# 8. File Responsibilities

## main.py

Application entry point.

Responsibilities:

- Start application
- Load LLM
- Accept customer email
- Execute pipeline
- Display final results


---

## config.py

Stores:

- API configuration
- Database path
- Model name
- Trusted publishers


---

## db_agent.py

SQL Agent implementation.

Responsibilities:

- Connect SQLite database
- Initialize SQL toolkit
- Retrieve customer profile
- Extract interests


---

## llm_agent.py

Groq LLM integration.

Responsibilities:

- Initialize LLM
- Generate search queries
- Select URLs
- Generate explanations


---

## search_agent.py

News retrieval module.

Responsibilities:

- DuckDuckGo search
- Normalize results
- Validate domains


---

## summarize_agent.py

Summary generation.

Responsibilities:

- Extract article content
- Generate summaries


---

## pipeline.py

Main orchestration layer.

Connects all agents:

```
SQL Agent
    |
Search Agent
    |
Validation
    |
LLM Ranking
    |
Summary Agent
```

---

# 9. Installation Guide

## Step 1: Clone Repository

```
git clone <repository-url>
```

Go inside project:

```
cd NewsFindr
```

---

## Step 2: Create Virtual Environment


Windows:

```
python -m venv .venv
```


Activate:

```
.venv\Scripts\activate
```

---

## Step 3: Install Dependencies


```
pip install -r requirements.txt
```

---

# 10. Environment Configuration


Create:

```
.env
```


Add:

```
GROQ_API_KEY=your_api_key

GROQ_MODEL=your_model_name

CUSTOMER_DB_PATH=customer.db

MAX_RESULTS=3
```

---

# 11. Run Application


Execute:

```
python main.py
```

Provide customer email:

```
Enter customer email address:
```

The system will generate personalized news.

---

# 12. Running Tests


Install:

```
pip install pytest
```


Run:

```
pytest -v
```


Test modules:

```
test_db_agent.py

test_search_agent.py

test_pipeline.py
```

---

# 13. Notebook Submission



```
NewsFindr.ipynb
```

Convert notebook to HTML:

```
jupyter nbconvert --to html NewsFindr.ipynb
```

Final submission:

```
NewsFindr.html
```

The notebook should contain:

- Introduction
- Architecture
- Code execution
- SQL Agent demonstration
- Search Agent demonstration
- Three customer queries
- News summaries
- Observations
- Conclusion


---

# 14. Security Considerations

Before uploading to GitHub:

Remove:

```
.env
customer.db
```

because they contain:

- API credentials
- Customer information


Use:

```
.env.example
```

for sharing configuration format.

---

# 15. Future Enhancements

Possible improvements:

- Streamlit Web Application
- User login system
- Vector database integration
- RAG based article retrieval
- News credibility scoring
- Multi-language news support
- Email news delivery


---

# 16. Conclusion

NewsFindr demonstrates an end-to-end Agentic AI workflow combining:

- Database Agents
- Large Language Models
- Search Agents
- NLP techniques
- Automated summarization

The project provides personalized, trustworthy and explainable news recommendations while reducing information overload.

---

## Author

Developed as part of:

**Advanced Generative AI for Natural Language Processing Project**

Project Name:

**NewsFindr**