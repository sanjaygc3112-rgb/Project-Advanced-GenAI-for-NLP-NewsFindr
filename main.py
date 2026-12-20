
import sys
import traceback
from pathlib import Path

# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"

sys.path.insert(0, str(SRC_DIR))


# ============================================================
# 2. IMPORT PROJECT MODULES
# ============================================================

from config import CUSTOMER_DB_PATH, MAX_RESULTS

from llm_agent import (
    load_llm,
    test_llm
)

from pipeline import run_newsfindr


# ============================================================
# 3. DISPLAY CUSTOMER AND NEWS RESULTS
# ============================================================

def display_results(result):

    print("\n" + "=" * 75)
    print("                    NEWSFINDR")
    print("        AI-POWERED PERSONALIZED NEWS AGENT")
    print("=" * 75)

    if not result.get("found"):

        print("\nCustomer not found.")
        print(result.get("message", ""))

        return

    customer = result["customer"]

    # Customer Information
    print("\nCUSTOMER INFORMATION")
    print("-" * 55)

    print("Customer ID:", customer.get("customer_id"))
    print("Customer Name:", customer.get("name"))
    print("Email Verified: YES")

    print(
        "Customer Interests:",
        ", ".join(result.get("interests", []))
    )

    # SQL Agent Details
    print("\nSQL AGENT EXECUTION")
    print("-" * 55)

    print(
        "Executed Tools:",
        result.get("sql_tool_calls", [])
    )

    print(
        "SQL Agent Response:",
        result.get("sql_agent_answer", "")
    )

    # Search Query
    print("\nEXPANDED SEARCH QUERY")
    print("-" * 55)

    print(result.get("expanded_query", ""))

    print("\nSearch Results:", result.get("raw_results_count", 0))

    print(
        "Trusted Articles:",
        result.get("trusted_results_count", 0)
    )

    # Final News
    print("\nPERSONALIZED NEWS RECOMMENDATIONS")
    print("=" * 75)

    articles = result.get("final_articles", [])

    if not articles:

        print(
            result.get(
                "message",
                "No suitable articles were found."
            )
        )

        return

    for index, article in enumerate(articles, start=1):

        print(f"\nNEWS ARTICLE {index}")
        print("-" * 65)

        print("Title:", article.get("title", ""))
        print("Publisher:", article.get("source", ""))

        print(
            "Published Date:",
            article.get("published_date") or "Not available"
        )

        print("URL:", article.get("url", ""))

        print("\nSUMMARY:")
        print(article.get("summary", ""))

        print("\nRECOMMENDATION REASON:")
        print(article.get("reason", ""))

        print("-" * 65)

    print("\nNewsFindr execution completed.")


# ============================================================
# 4. MAIN FUNCTION
# ============================================================

def main():

    print("\nWelcome to NewsFindr")
    print("AI-Powered Personalized News Retrieval System")

    try:

        # --------------------------------------------
        # STEP 1: Verify Database
        # --------------------------------------------

        database_file = Path(CUSTOMER_DB_PATH)

        if not database_file.is_file():

            raise FileNotFoundError(
                f"Database not found: {database_file}"
            )

        print("\n[1] Customer database verified.")

        # --------------------------------------------
        # STEP 2: Load Groq LLM
        # --------------------------------------------

        print("\n[2] Loading Groq LLM...")

        llm = load_llm()

        print("Groq LLM initialized successfully.")

        # --------------------------------------------
        # STEP 3: Test LLM
        # --------------------------------------------

        print("\n[3] Testing Groq LLM...")

        llm_response = test_llm(llm)

        print("LLM Test Response:")
        print(llm_response)

        # --------------------------------------------
        # STEP 4: Get Customer Email
        # --------------------------------------------

        email = input(
            "\nEnter customer email address: "
        ).strip()

        if not email:

            print("Customer email cannot be empty.")
            return

        # --------------------------------------------
        # STEP 5: Run Complete NewsFindr Pipeline
        # --------------------------------------------

        print("\n[4] Starting NewsFindr pipeline...")

        result = run_newsfindr(
            email=email,
            llm=llm,
            max_results=MAX_RESULTS
        )

        # --------------------------------------------
        # STEP 6: Display Final Output
        # --------------------------------------------

        display_results(result)

    except KeyboardInterrupt:

        print("\nApplication stopped by user.")

    except Exception as error:

        print("\nNEWSFINDR EXECUTION ERROR")
        print("-" * 55)
        print(str(error))

        traceback.print_exc()


# ============================================================
# 5. APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
