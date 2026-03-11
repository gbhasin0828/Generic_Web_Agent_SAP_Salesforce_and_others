"""
prompts/schema_context.py
Shared schema context for all agent prompts.
Combines live column metadata from get_schema_info() with rich business
descriptions and relationship rules.
"""

# ── Business descriptions per table ──────────────────────────────────────────
# Keys must match actual table names in SQLite.
# If a table exists in the DB but has no entry here, it still appears in the
# output — just without a business description.

TABLE_DESCRIPTIONS = {
    "vendor_master": (
        "Master list of all approved vendors/suppliers. "
        "PK format: VEND-001, VEND-002, etc."
    ),
    "purchase_orders": (
        "Purchase orders issued to vendors. Tracks order value, delivery, "
        "and fulfillment status. PK format: PO-2026-0001. "
        "Status is 'Open' or 'Closed'."
    ),
    "po_line_items": (
        "Individual line items within a purchase order — what was ordered, "
        "quantity, and price. PK: auto-increment integer."
    ),
    "posted_documents": (
        "Invoices that have been posted/processed against a purchase order. "
        "This is where ALL invoice data lives — there is NO separate "
        "'invoices' table. When a user mentions an invoice, query this table. "
        "PK format: DOC-2026-XXXX."
    ),
    "audit_log": (
        "Tracks every change made to any record in any table. "
        "PK: auto-increment integer. Read-only for agents — rows are "
        "inserted automatically by the system on every write."
    ),
}

# ── Relationship rules ───────────────────────────────────────────────────────

RELATIONSHIPS = """KEY RELATIONSHIPS:
- A vendor (vendor_master) can have many purchase_orders.
- A purchase_order has many po_line_items (the individual things ordered).
- A purchase_order can have many posted_documents (partial invoices against the same PO).
- To check remaining balance on a PO: purchase_orders.total_amount - SUM(posted_documents.total_amount WHERE po_id matches).
- When the sum of posted invoices equals or exceeds the PO total, update purchase_orders.status to 'Closed'.
- Every write operation must also insert a row into audit_log recording what changed."""


# ── Builder function ─────────────────────────────────────────────────────────

def build_schema_section(schema: dict) -> str:
    """
    Build a rich schema section string from the live schema dict.
    Combines TABLE_DESCRIPTIONS + live column metadata + RELATIONSHIPS.

    Parameters
    ----------
    schema : dict
        Output of get_schema_info() — {table_name: [col_dicts]}.

    Returns
    -------
    str
        Formatted multi-line string ready to inject into a system prompt.
    """
    lines = ["DATABASE SCHEMA & RELATIONSHIPS:", ""]

    for i, (table, columns) in enumerate(schema.items(), start=1):
        description = TABLE_DESCRIPTIONS.get(table, "")
        header = f"{i}. {table}"
        if description:
            header += f" — {description}"
        lines.append(header)

        for col in columns:
            parts = [f"  - {col['column']} ({col['type']})"]
            if col.get("pk") == 1:
                parts.append("[PK]")
            if col.get("notnull") == 1 and col.get("pk") != 1:
                parts.append("[NOT NULL]")
            if col.get("dflt_value") is not None:
                parts.append(f"[default: {col['dflt_value']}]")
            lines.append(" ".join(parts))

        lines.append("")  # blank line between tables

    lines.append(RELATIONSHIPS)
    return "\n".join(lines)
