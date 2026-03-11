"""
database/utils.py
Audit logging, schema inspection, and ad-hoc query helpers.
Generic — no hardcoded table or column names.
"""

import json
import sqlite3
from datetime import datetime

from database.connection import get_connection
from database.crud import get_record_by_id, update_record


# ── Audit log ──────────────────────────────────────────────────────────────────

def log_audit_entry(
    action: str,
    record_id: str,
    table_name: str,
    changed_fields: list,
    old_values: dict,
    new_values: dict,
    performed_by: str = "SAP Agent",
) -> dict:
    """Write an audit record. Works for any table."""
    now = datetime.utcnow().isoformat()
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO audit_log
              (action, record_id, table_name, changed_fields,
               old_values, new_values, performed_by, performed_at)
            VALUES (?,?,?,?,?,?,?,?)
            """,
            (
                action, record_id, table_name,
                json.dumps(changed_fields),
                json.dumps(old_values),
                json.dumps(new_values),
                performed_by, now,
            ),
        )
        conn.commit()
    return {
        "id": cursor.lastrowid,
        "action": action,
        "record_id": record_id,
        "table_name": table_name,
        "performed_by": performed_by,
        "performed_at": now,
    }


# ── Schema introspection ───────────────────────────────────────────────────────

def get_schema_info() -> dict:
    """
    Return full column metadata for every table.
    Each column dict contains: column, type, notnull, pk, dflt_value.
    - notnull=1  → field is required
    - pk=1       → primary key, system-managed, exclude from user-facing models
    - dflt_value → server-side default
    """
    schema = {}
    with get_connection() as conn:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        for row in tables:
            table = row["name"]
            cols = conn.execute(f"PRAGMA table_info({table})").fetchall()
            schema[table] = [
                {
                    "column":     c["name"],
                    "type":       c["type"],
                    "notnull":    c["notnull"],
                    "pk":         c["pk"],
                    "dflt_value": c["dflt_value"],
                }
                for c in cols
            ]
    return schema


# ── Write helper ───────────────────────────────────────────────────────────────

_SYSTEM_FIELDS = {"id", "created_at", "updated_at", "rowid"}


def execute_write_query(table: str, record_id: str, updates: dict, id_column: str = "id") -> dict:
    """
    Update a record using only fields that already exist on it,
    excluding system-managed columns. Returns updated record or {"error": ...}.
    """
    existing = get_record_by_id(table, record_id, id_column)
    if existing is None:
        return {"error": "Record not found"}
    allowed_fields = set(existing.keys()) - _SYSTEM_FIELDS
    try:
        result = update_record(table, record_id, updates, allowed_fields, id_column)
        return result if result is not None else {"error": "Record not found"}
    except Exception as exc:
        return {"error": str(exc)}


# ── Read helper ────────────────────────────────────────────────────────────────

def execute_natural_query(sql: str, params: list = None) -> list[dict] | dict:
    """Execute a SELECT-only query. Rejects anything else."""
    stripped = sql.strip()
    if not stripped.upper().startswith("SELECT"):
        return {"error": "Only SELECT queries are permitted."}
    if ";" in stripped[:-1]:
        return {"error": "Multi-statement queries are not allowed."}
    try:
        with get_connection() as conn:
            rows = conn.execute(stripped, params or []).fetchall()
        if not rows:
            return {"error": "Query executed successfully but returned no results."}
        return [dict(r) for r in rows]
    except sqlite3.OperationalError as exc:
        return {"error": f"SQL error: {exc}"}
    except Exception as exc:
        return {"error": f"Unexpected error: {exc}"}