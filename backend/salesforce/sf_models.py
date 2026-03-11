"""
salesforce/sf_models.py
Creates sf_database.db and seeds it from dummy_data.py.
Mirrors the pattern of database/models.py exactly.
Run automatically on import via init_sf_db() at the bottom.
"""

import os
import sqlite3

from salesforce.dummy_data import ACCOUNTS, OPPORTUNITIES, CONTACTS, LEADS

# DB lives in the same salesforce/ folder
DB_PATH = os.path.join(os.path.dirname(__file__), "sf_database.db")


def get_sf_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


# ── DDL ────────────────────────────────────────────────────────────────────────

_DDL = [
    """
    CREATE TABLE IF NOT EXISTS accounts (
        id              TEXT PRIMARY KEY,
        name            TEXT NOT NULL,
        type            TEXT,
        industry        TEXT,
        annual_revenue  REAL,
        billing_city    TEXT,
        billing_country TEXT,
        phone           TEXT,
        website         TEXT,
        status          TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS opportunities (
        id              TEXT PRIMARY KEY,
        name            TEXT NOT NULL,
        account_id      TEXT NOT NULL,
        account_name    TEXT,
        amount          REAL,
        stage           TEXT NOT NULL,
        close_date      TEXT,
        currency        TEXT,
        probability     INTEGER,
        FOREIGN KEY (account_id) REFERENCES accounts(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS contacts (
        id              TEXT PRIMARY KEY,
        first_name      TEXT,
        last_name       TEXT NOT NULL,
        account_id      TEXT,
        account_name    TEXT,
        title           TEXT,
        email           TEXT,
        phone           TEXT,
        FOREIGN KEY (account_id) REFERENCES accounts(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS leads (
        id              TEXT PRIMARY KEY,
        first_name      TEXT,
        last_name       TEXT NOT NULL,
        company         TEXT,
        title           TEXT,
        email           TEXT,
        phone           TEXT,
        status          TEXT,
        lead_source     TEXT
    )
    """,
]


# ── Seed ───────────────────────────────────────────────────────────────────────

def _seed(conn):
    conn.executemany(
        """INSERT INTO accounts
           (id, name, type, industry, annual_revenue, billing_city,
            billing_country, phone, website, status)
           VALUES (:Id,:Name,:Type,:Industry,:AnnualRevenue,:BillingCity,
                   :BillingCountry,:Phone,:Website,:Status__c)""",
        ACCOUNTS,
    )

    conn.executemany(
        """INSERT INTO opportunities
           (id, name, account_id, account_name, amount, stage, close_date, currency, probability)
           VALUES (:Id,:Name,:AccountId,:AccountName,:Amount,:StageName,
                   :CloseDate,:Currency,:Probability)""",
        OPPORTUNITIES,
    )

    conn.executemany(
        """INSERT INTO contacts
           (id, first_name, last_name, account_id, account_name, title, email, phone)
           VALUES (:Id,:FirstName,:LastName,:AccountId,:AccountName,:Title,:Email,:Phone)""",
        CONTACTS,
    )

    conn.executemany(
        """INSERT INTO leads
           (id, first_name, last_name, company, title, email, phone, status, lead_source)
           VALUES (:Id,:FirstName,:LastName,:Company,:Title,:Email,:Phone,:Status,:LeadSource)""",
        LEADS,
    )

    conn.commit()
    print("[SF DB] Seeded: accounts, opportunities, contacts, leads.")


# ── Init ───────────────────────────────────────────────────────────────────────

def init_sf_db():
    with get_sf_connection() as conn:
        for ddl in _DDL:
            conn.execute(ddl)
        conn.commit()
        if conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 0:
            _seed(conn)
        else:
            print("[SF DB] Database ready.")


# Initialise on import — same pattern as models.py
init_sf_db()