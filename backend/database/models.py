"""
database/models.py
Table creation and seed data.
Tables: vendor_master, purchase_orders, po_line_items, posted_documents, audit_log
No staging tables — extracted PDF data lives in a DataFrame, not the DB.
"""

from datetime import datetime
from database.connection import get_connection

# ── DDL ────────────────────────────────────────────────────────────────────────

_DDL = [
    """
    CREATE TABLE IF NOT EXISTS vendor_master (
        id              TEXT PRIMARY KEY,
        name            TEXT NOT NULL,
        tax_id          TEXT,
        payment_terms   TEXT,
        currency        TEXT NOT NULL,
        bank_account    TEXT,
        contact_email   TEXT,
        contact_phone   TEXT,
        address         TEXT,
        status          TEXT NOT NULL,
        created_at      TEXT NOT NULL,
        updated_at      TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS purchase_orders (
        id              TEXT PRIMARY KEY,
        vendor_id       TEXT NOT NULL,
        currency        TEXT NOT NULL,
        total_amount    REAL NOT NULL,
        status          TEXT NOT NULL,
        payment_terms   TEXT,
        delivery_date   TEXT,
        cost_center     TEXT,
        notes           TEXT,
        created_at      TEXT NOT NULL,
        updated_at      TEXT NOT NULL,
        FOREIGN KEY (vendor_id) REFERENCES vendor_master(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS po_line_items (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        po_id           TEXT NOT NULL,
        line_number     INTEGER NOT NULL,
        description     TEXT NOT NULL,
        quantity        REAL NOT NULL,
        unit_price      REAL NOT NULL,
        total_price     REAL NOT NULL,
        unit_of_measure TEXT,
        FOREIGN KEY (po_id) REFERENCES purchase_orders(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS posted_documents (
        doc_number      TEXT PRIMARY KEY,
        vendor_id       TEXT NOT NULL,
        po_id           TEXT,
        invoice_number  TEXT NOT NULL,
        invoice_date    TEXT,
        currency        TEXT NOT NULL,
        total_amount    REAL NOT NULL,
        tax_amount      REAL,
        pdf_source      TEXT,
        posted_by       TEXT,
        posted_at       TEXT NOT NULL,
        FOREIGN KEY (vendor_id) REFERENCES vendor_master(id),
        FOREIGN KEY (po_id) REFERENCES purchase_orders(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS audit_log (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        action          TEXT NOT NULL,
        record_id       TEXT NOT NULL,
        table_name      TEXT,
        changed_fields  TEXT,
        old_values      TEXT,
        new_values      TEXT,
        performed_by    TEXT,
        performed_at    TEXT NOT NULL
    )
    """,
]

# ── Seed data ──────────────────────────────────────────────────────────────────

def _seed(conn):
    now = datetime.utcnow().isoformat()

    conn.executemany(
        """INSERT INTO vendor_master
           (id, name, tax_id, payment_terms, currency, bank_account,
            contact_email, contact_phone, address, status, created_at, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        [
            ("VEND-001", "Pfizer Chemicals Ltd",   "TAX-PF-001", "Net30", "USD",
             "BANK-001", "ap@pfizer-chem.com",    "+1-212-555-0101",
             "235 E 42nd St, New York, NY 10017",      "Active", now, now),
            ("VEND-002", "BioSupply Europe GmbH",  "TAX-BS-002", "Net60", "EUR",
             "BANK-002", "invoices@biosupply.eu", "+49-89-555-0202",
             "Leopoldstr 12, 80802 Munich, Germany",   "Active", now, now),
            ("VEND-003", "MedPack India Pvt Ltd",  "TAX-MP-003", "Net45", "USD",
             "BANK-003", "accounts@medpack.in",   "+91-22-555-0303",
             "BKC Complex, Mumbai 400051, India",       "Active", now, now),
            ("VEND-004", "LabEquip Solutions Inc", "TAX-LE-004", "Net30", "USD",
             "BANK-004", "billing@labequip.com",  "+1-617-555-0404",
             "100 Cambridge St, Boston, MA 02114",      "Inactive", now, now),
            ("VEND-005", "CryoTech Supplies Corp", "TAX-CT-005", "Net60", "USD",
             "BANK-005", "ar@cryotech.com",       "+1-312-555-0505",
             "500 W Madison St, Chicago, IL 60661",     "Active", now, now),
        ]
    )

    conn.executemany(
        """INSERT INTO purchase_orders
           (id, vendor_id, currency, total_amount, status, payment_terms,
            delivery_date, cost_center, notes, created_at, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        [
            ("PO-2026-0001", "VEND-001", "USD", 45000.00, "Open",
             "Net30", "2026-04-15", "CC-1001",
             "API-grade raw materials for Q2 production batch.", now, now),
            ("PO-2026-0002", "VEND-002", "EUR", 28500.00, "Open",
             "Net60", "2026-03-30", "CC-1002",
             "Chromatography columns and buffer solutions.",     now, now),
            ("PO-2026-0003", "VEND-003", "USD", 12750.00, "Open",
             "Net45", "2026-05-01", "CC-1003",
             "Primary and secondary packaging materials.",        now, now),
            ("PO-2026-0004", "VEND-005", "USD", 67200.00, "Open",
             "Net60", "2026-06-01", "CC-1004",
             "Liquid nitrogen storage dewars and accessories.",   now, now),
            ("PO-2026-0005", "VEND-001", "USD", 18900.00, "Closed",
             "Net30", "2026-02-28", "CC-1001",
             "Excipients — fully invoiced and paid.",             now, now),
        ]
    )

    conn.executemany(
        """INSERT INTO po_line_items
           (po_id, line_number, description, quantity, unit_price, total_price, unit_of_measure)
           VALUES (?,?,?,?,?,?,?)""",
        [
            ("PO-2026-0001", 1, "Acetonitrile HPLC Grade",       500,  45.00, 22500.00, "L"),
            ("PO-2026-0001", 2, "Sodium Chloride USP",          1000,  12.50, 12500.00, "KG"),
            ("PO-2026-0001", 3, "Hydrochloric Acid 37%",         200,  50.00, 10000.00, "L"),
            ("PO-2026-0002", 1, "Protein A Chromatography Col",   10, 1500.00, 15000.00, "EA"),
            ("PO-2026-0002", 2, "Phosphate Buffer Solution",     500,  27.00, 13500.00, "L"),
            ("PO-2026-0003", 1, "HDPE Bottles 500ml",           5000,   1.50,  7500.00, "EA"),
            ("PO-2026-0003", 2, "Tamper-Evident Caps",          5000,   0.45,  2250.00, "EA"),
            ("PO-2026-0003", 3, "GMP Labels — Batch 2026-Q2",  10000,   0.30,  3000.00, "EA"),
            ("PO-2026-0004", 1, "LN2 Dewar 50L",                  20, 1800.00, 36000.00, "EA"),
            ("PO-2026-0004", 2, "LN2 Dewar 100L",                 10, 2800.00, 28000.00, "EA"),
            ("PO-2026-0004", 3, "Transfer Hose Assembly",          20,  160.00,  3200.00, "EA"),
            ("PO-2026-0005", 1, "Microcrystalline Cellulose",    300,   38.00, 11400.00, "KG"),
            ("PO-2026-0005", 2, "Magnesium Stearate",            150,   50.00,  7500.00, "KG"),
        ]
    )

    conn.commit()
    print("[DB] Seeded: 5 vendors, 5 POs, 13 PO line items.")


# ── Init ───────────────────────────────────────────────────────────────────────

def init_db():
    """Create all tables. Seed only if vendor_master is empty."""
    with get_connection() as conn:
        for ddl in _DDL:
            conn.execute(ddl)
        conn.commit()
        if conn.execute("SELECT COUNT(*) FROM vendor_master").fetchone()[0] == 0:
            _seed(conn)
        else:
            print(f"[DB] Database ready.")


# Initialise on import
init_db()