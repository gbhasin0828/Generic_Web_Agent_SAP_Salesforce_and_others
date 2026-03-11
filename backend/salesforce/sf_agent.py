"""
salesforce/sf_agent.py
Salesforce agent — the brain between the user and sf_crud.py.
No HTTP calls — imports sf_crud.py directly.

Flow:
  1. _get_schema()      → reads sf_database.db directly for tables + columns
  2. _decide_query()    → sends schema + user message to Claude
                          Claude returns which table/filter to use
  3. get_records()      → fetches data directly from sf_crud.py
  4. post filter        → filters results in Python if needed
  5. _format_response() → sends results to Claude to format nicely
  6. SSE stream         → streams formatted response back to FE
"""

import json
import os

import anthropic

from salesforce.sf_crud import get_records
from salesforce.sf_models import get_sf_connection

client = anthropic.Anthropic()


# ── Helpers ────────────────────────────────────────────────────────────────────

def _sse(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"


def _get_schema() -> dict:
    """
    Step 1 — read all tables and columns directly from sf_database.db.
    No HTTP call needed — sf_crud.py is in the same process.
    """
    schema = {}
    with get_sf_connection() as conn:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        for row in tables:
            table = row["name"]
            cols  = conn.execute(f"PRAGMA table_info({table})").fetchall()
            schema[table] = [c["name"] for c in cols]
    return schema


def _decide_query(user_message: str, schema: dict) -> dict:
    """
    Step 2 — send schema + user message to Claude.
    Claude decides which table to query and how to filter.
    Returns: { table, filter_field, filter_value, post_filter, return_fields }
    """
    prompt = f"""
You are a Salesforce data assistant.

User asked: "{user_message}"

Available tables and columns:
{json.dumps(schema, indent=2)}

Decide how to answer the user's question:
- Which table should be queried?
- Is there a simple equality filter (filter_field + filter_value)?
- Is there a Python post-filter needed (e.g. r['amount'] > 100000)?
- Which fields should be returned to the user?

Reply in JSON only, no explanation:
{{
    "table": "table_name",
    "filter_field": "column_name or null",
    "filter_value": "value or null",
    "post_filter": "python expression or null (e.g. r['amount'] > 100000)",
    "return_fields": ["field1", "field2"]
}}
"""
    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )
    raw   = response.content[0].text.strip()
    clean = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(clean)


def _format_response(user_message: str, records: list[dict]) -> str:
    """
    Step 5 — send results to Claude to format nicely for the user.
    """
    prompt = f"""
User asked: "{user_message}"

Here are the results:
{json.dumps(records, indent=2)}

Format a clear, concise response for the user.
Use markdown tables or bullet points where appropriate.
"""
    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text.strip()


# ── Main agent stream ──────────────────────────────────────────────────────────

async def stream_sf_query(user_message: str):
    """
    Entry point called by sf_routes.py.
    Streams SSE events back to the FE.
    """
    try:
        # Step 1 — get schema directly from sf_database.db
        yield _sse({"type": "thinking", "content": "Reading Salesforce schema..."})
        schema = _get_schema()

        # Step 2 — ask Claude which table and filter to use
        yield _sse({"type": "thinking", "content": "Deciding which data to query..."})
        query_plan    = _decide_query(user_message, schema)
        table         = query_plan.get("table")
        filter_field  = query_plan.get("filter_field")
        filter_value  = query_plan.get("filter_value")
        post_filter   = query_plan.get("post_filter")
        return_fields = query_plan.get("return_fields")

        # Step 3 — fetch records directly from sf_crud.py
        yield _sse({"type": "thinking", "content": f"Fetching records from '{table}'..."})
        filters = {filter_field: filter_value} if filter_field and filter_value else {}
        records = get_records(table, filters)

        # Step 4 — apply post filter in Python if Claude requested one
        if post_filter:
            records = [r for r in records if eval(post_filter, {"r": r})]

        # trim to only relevant fields
        if return_fields:
            records = [{k: r[k] for k in return_fields if k in r} for r in records]

        # Step 5 — ask Claude to format the results nicely
        yield _sse({"type": "thinking", "content": "Formatting results..."})
        formatted = _format_response(user_message, records)

        # Step 6 — stream final response back to FE
        yield _sse({"type": "final", "content": formatted})
        yield _sse({"type": "done"})

    except Exception as e:
        yield _sse({"type": "error", "content": str(e)})
        yield _sse({"type": "done"})