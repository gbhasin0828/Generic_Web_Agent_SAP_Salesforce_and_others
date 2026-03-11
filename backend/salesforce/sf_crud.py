"""
salesforce/sf_crud.py
Generic read/write helpers for sf_database.db.
Mirrors database/crud.py exactly — no hardcoded table or column names.
"""

from salesforce.sf_models import get_sf_connection


def get_records(table: str, filters: dict = None) -> list[dict]:
    """SELECT all rows from table, optionally filtered."""
    query  = f"SELECT * FROM {table} WHERE 1=1"
    params = []
    if filters:
        for column, value in filters.items():
            if value is not None:
                query += f" AND {column} = ?"
                params.append(value)
    with get_sf_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


def get_record_by_id(table: str, record_id: str, id_column: str = "id") -> dict | None:
    """Return a single row as a dict, or None if not found."""
    with get_sf_connection() as conn:
        row = conn.execute(
            f"SELECT * FROM {table} WHERE {id_column} = ?",
            (record_id,),
        ).fetchone()
    return dict(row) if row else None


def insert_record(table: str, data: dict) -> dict:
    """Insert a row and return the inserted record."""
    columns      = ", ".join(data.keys())
    placeholders = ", ".join("?" for _ in data)
    with get_sf_connection() as conn:
        cursor = conn.execute(
            f"INSERT INTO {table} ({columns}) VALUES ({placeholders})",
            list(data.values()),
        )
        conn.commit()
        row = conn.execute(
            f"SELECT * FROM {table} WHERE rowid = ?", (cursor.lastrowid,)
        ).fetchone()
    return dict(row) if row else dict(data)


def update_record(table: str, record_id: str, updates: dict, id_column: str = "id") -> dict | None:
    """Update a row and return the updated record."""
    existing = get_record_by_id(table, record_id, id_column)
    if existing is None:
        return None

    # Only update columns that actually exist on the record
    allowed  = set(existing.keys()) - {"id", "rowid"}
    filtered = {k: v for k, v in updates.items() if k in allowed}
    if not filtered:
        return existing

    set_clause = ", ".join(f"{k} = ?" for k in filtered)
    values     = list(filtered.values()) + [record_id]

    with get_sf_connection() as conn:
        conn.execute(
            f"UPDATE {table} SET {set_clause} WHERE {id_column} = ?",
            values,
        )
        conn.commit()
    return get_record_by_id(table, record_id, id_column)


def delete_record(table: str, record_id: str, id_column: str = "id") -> bool:
    """Delete a row. Returns True if deleted, False if not found."""
    existing = get_record_by_id(table, record_id, id_column)
    if existing is None:
        return False
    with get_sf_connection() as conn:
        conn.execute(
            f"DELETE FROM {table} WHERE {id_column} = ?", (record_id,)
        )
        conn.commit()
    return True