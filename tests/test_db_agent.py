
import os
import sqlite3
import sys
from pathlib import Path

import pytest
from sqlalchemy.exc import OperationalError

# ------------------------------------------------------------
# PROJECT PATH
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

sys.path.insert(0, str(SRC_PATH))

from db_agent import (
    get_customer_by_email,
    parse_interests,
    get_customer_interests,
    create_database_engine,
    run_customer_sql_agent
)

from config import CUSTOMER_DB_PATH


# ============================================================
# 1. CREATE TEMPORARY TEST DATABASE
# ============================================================

@pytest.fixture
def test_database(tmp_path):

    db_path = tmp_path / "test_customer.db"

    conn = sqlite3.connect(str(db_path))

    conn.execute("""
        CREATE TABLE customers (
            id INTEGER PRIMARY KEY,
            customer_id TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            interests TEXT NOT NULL,
            last_updated TIMESTAMP
        )
    """)

    conn.execute("""
        INSERT INTO customers
        (
            id,
            customer_id,
            name,
            email,
            interests,
            last_updated
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        1,
        "TEST001",
        "Test Customer",
        "test@example.com",
        '["Technology", "Automobile"]',
        "2026-12-19 10:00:00"
    ))

    conn.commit()
    conn.close()

    return str(db_path)


# ============================================================
# 2. TEST DATABASE CUSTOMER RETRIEVAL
# ============================================================

def test_get_customer_by_email(test_database):

    customer = get_customer_by_email(
        "test@example.com",
        test_database
    )

    assert customer is not None

    assert customer["name"] == "Test Customer"

    assert customer["customer_id"] == "TEST001"

    assert customer["email"] == "test@example.com"

    print("\nCustomer retrieval test passed.")


# ============================================================
# 3. TEST CASE-INSENSITIVE EMAIL VERIFICATION
# ============================================================

def test_email_case_insensitive(test_database):

    customer = get_customer_by_email(
        "TEST@EXAMPLE.COM",
        test_database
    )

    assert customer is not None

    assert customer["name"] == "Test Customer"


# ============================================================
# 4. TEST INVALID CUSTOMER EMAIL
# ============================================================

def test_customer_not_found(test_database):

    customer = get_customer_by_email(
        "unknown@example.com",
        test_database
    )

    assert customer is None


# ============================================================
# 5. TEST JSON INTEREST PARSING
# ============================================================

def test_parse_json_interests():

    interests = parse_interests(
        '["Technology", "Automobile", "Sports"]'
    )

    assert interests == [
        "Technology",
        "Automobile",
        "Sports"
    ]


# ============================================================
# 6. TEST COMMA-SEPARATED INTERESTS
# ============================================================

def test_parse_comma_separated_interests():

    interests = parse_interests(
        "Technology, Finance, Sports"
    )

    assert interests == [
        "Technology",
        "Finance",
        "Sports"
    ]


# ============================================================
# 7. TEST EMPTY INTERESTS
# ============================================================

def test_parse_empty_interests():

    assert parse_interests(None) == []

    assert parse_interests("") == []


# ============================================================
# 8. TEST CUSTOMER INTEREST RETRIEVAL
# ============================================================

def test_get_customer_interests(test_database):

    interests = get_customer_interests(
        "test@example.com",
        test_database
    )

    assert interests == [
        "Technology",
        "Automobile"
    ]


# ============================================================
# 9. TEST READ-ONLY DATABASE CONNECTION
# ============================================================

def test_database_is_read_only(test_database):

    engine = create_database_engine(test_database)

    try:

        with engine.connect() as connection:

            result = connection.exec_driver_sql(
                "SELECT name FROM customers"
            ).fetchone()

            assert result[0] == "Test Customer"

            with pytest.raises(OperationalError):

                connection.exec_driver_sql("""
                    UPDATE customers
                    SET name = 'Modified Customer'
                    WHERE id = 1
                """)

    finally:
        engine.dispose()


# ============================================================
# 10. OPTIONAL LIVE SQL AGENT INTEGRATION TEST
# ============================================================

@pytest.mark.skipif(
    os.getenv("RUN_LIVE_SQL_AGENT") != "1",
    reason="Set RUN_LIVE_SQL_AGENT=1 to run the live SQL Agent test."
)
def test_live_customer_sql_agent():

    email = os.getenv("TEST_CUSTOMER_EMAIL", "").strip()

    if not email:
        pytest.skip("TEST_CUSTOMER_EMAIL is not configured.")

    from llm_agent import load_llm

    llm = load_llm()

    result = run_customer_sql_agent(
        email=email,
        llm=llm,
        db_path=CUSTOMER_DB_PATH
    )

    assert result["found"] is True

    assert result["customer"] is not None

    assert "sql_db_query" in result["tool_names"]

    assert len(result["interests"]) > 0

    print("\nLive SQL Agent integration test passed.")
