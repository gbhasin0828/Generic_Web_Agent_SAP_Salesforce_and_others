"""
salesforce/sf_db_routes.py
Single generic read endpoint for any table in sf_database.db.
Mirrors routers/db_routes.py exactly — just points to Salesforce DB.
"""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from salesforce.sf_crud import get_records
from salesforce.sf_models import get_sf_connection

router = APIRouter(prefix="/sf-db")


def get_sf_tables() -> list[str]:
    """Discover all tables dynamically from sf_database.db."""
    with get_sf_connection() as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
    return [r["name"] for r in rows]


@router.get("/{table}")
async def list_sf_records(
    table: str,
    filter_field: Optional[str] = Query(None),
    filter_value: Optional[str] = Query(None),
):
    if table not in get_sf_tables():
        raise HTTPException(status_code=404, detail=f"Table '{table}' not found.")
    filters = {filter_field: filter_value} if filter_field and filter_value else {}
    return get_records(table, filters)