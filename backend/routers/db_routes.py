"""
routers/db_routes.py
Single generic read endpoint for any table in the database.
All writes go through the agent with HITL approval.
"""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from database.crud import get_records
from database.utils import get_schema_info

router = APIRouter(prefix="/db")


@router.get("/{table}")
async def list_records(
    table: str,
    filter_field: Optional[str] = Query(None),
    filter_value: Optional[str] = Query(None),
):
    if table not in get_schema_info():
        raise HTTPException(status_code=404, detail=f"Table '{table}' not found.")
    filters = {filter_field: filter_value} if filter_field and filter_value else {}
    return get_records(table, filters)