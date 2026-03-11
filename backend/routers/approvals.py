"""
routers/approvals.py
HITL approval endpoints.
PDF data arrives as a validated DataFrame payload — nothing is pre-staged in DB.
On approval, one single write goes to posted_documents.
"""

import asyncio
import json
import random
from datetime import datetime
from typing import Any, Dict

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from database.crud import get_record_by_id, insert_record
from database.utils import log_audit_entry, execute_write_query
from sap_browser import sap_browser

router = APIRouter()


# ── Pydantic models ────────────────────────────────────────────────────────────

# SQLite type → Python type — single source of truth, used by model builder
_TYPE_MAP = {"TEXT": str, "REAL": float, "INTEGER": int}


_SERVER_FIELDS = {"doc_number", "posted_by", "posted_at"}


def _build_approve_model():
    """
    Build ApprovePostRequest dynamically from posted_documents schema.
    - pk=1 columns are server-generated — excluded automatically
    - _SERVER_FIELDS are also excluded (server sets doc_number, posted_by, posted_at)
    - notnull=1 columns become required fields (no default)
    - notnull=0 columns become optional (type | None = None)
    Zero hardcoded field names.
    """
    from database.utils import get_schema_info
    from pydantic import create_model

    fields = {}
    for col in get_schema_info().get("posted_documents", []):
        if col["pk"] == 1 or col["column"] in _SERVER_FIELDS:
            continue
        base_type = _TYPE_MAP.get(col["type"].upper(), str)
        if col["notnull"] == 1:
            fields[col["column"]] = (base_type, ...)          # required
        else:
            fields[col["column"]] = (base_type | None, None)  # optional

    return create_model("ApprovePostRequest", **fields)


ApprovePostRequest = _build_approve_model()


class UpdateApproveRequest(BaseModel):
    table:     str           # required — no default, caller must be explicit
    record_id: str
    updates:   Dict[str, Any]


# ── Helpers ────────────────────────────────────────────────────────────────────

def _sse(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"


def _build_posted_document(payload, posted_by: str = "SAP Agent") -> dict:
    """
    Build posted_documents row from validated payload.
    pk=1 columns are excluded — server sets those.
    All other columns are copied from payload if present.
    """
    from database.utils import get_schema_info

    payload_dict = payload.model_dump()
    record = {
        col["column"]: payload_dict[col["column"]]
        for col in get_schema_info().get("posted_documents", [])
        if col["pk"] != 1 and col["column"] in payload_dict
    }
    record["doc_number"] = f"DOC-{datetime.utcnow().year}-{random.randint(1000, 9999)}"
    record["posted_by"]  = posted_by
    record["posted_at"]  = datetime.utcnow().isoformat()
    return record


# ── /approve-sap-post ──────────────────────────────────────────────────────────

@router.post("/approve-sap-post")
async def approve_sap_post(request: ApprovePostRequest):
    async def generate():
        yield _sse({"type": "thinking", "content": "Processing posting approval..."})
        await asyncio.sleep(0)

        # Browser: confirm post in SAP Fiori UI
        click_result = await sap_browser.click_element("Confirm Post button")
        if click_result.get("screenshot"):
            yield _sse({
                "type": "screenshot",
                "content": "Screen after posting",
                "screenshot": click_result["screenshot"],
            })
            await asyncio.sleep(0)

        # Single DB write — posted_documents only
        try:
            record = _build_posted_document(request, posted_by="SAP Agent")
            inserted = insert_record("posted_documents", record)
            doc_number = inserted.get("doc_number")

            log_audit_entry(
                action="post",
                record_id=doc_number,
                table_name="posted_documents",
                changed_fields=list(record.keys()),
                old_values={},
                new_values=record,
                performed_by="SAP Agent",
            )
        except Exception as exc:
            yield _sse({"type": "error", "content": str(exc)})
            yield _sse({"type": "done"})
            return

        yield _sse({
            "type": "final",
            "content": (
                f"Invoice **{request.invoice_number}** posted successfully.\n\n"
                f"**Document Number:** {doc_number}\n"
                f"**Vendor:** {request.vendor_id}\n"
                f"**PO:** {request.po_id}\n"
                f"**Amount:** {request.currency} {request.total_amount:,.2f}"
            ),
        })
        await asyncio.sleep(0)

        yield _sse({"type": "doc_posted", "doc_number": doc_number, "invoice_number": request.invoice_number})
        yield _sse({"type": "done"})
        await asyncio.sleep(0)

    return StreamingResponse(generate(), media_type="text/event-stream")


# ── /approve-sap-update ────────────────────────────────────────────────────────

@router.post("/approve-sap-update")
async def approve_sap_update(request: UpdateApproveRequest):
    async def generate():
        table     = request.table
        record_id = request.record_id
        updates   = request.updates

        yield _sse({"type": "thinking", "content": "Processing update approval..."})
        await asyncio.sleep(0)

        old_record = get_record_by_id(table, record_id)
        if old_record is None:
            yield _sse({"type": "error", "content": f"Record {record_id} not found in {table}."})
            yield _sse({"type": "done"})
            return

        new_record = execute_write_query(table, record_id, updates)
        if isinstance(new_record, dict) and "error" in new_record:
            yield _sse({"type": "error", "content": new_record["error"]})
            yield _sse({"type": "done"})
            return

        _SYSTEM      = {"id", "created_at", "updated_at", "rowid"}
        changed      = [k for k in updates if k in old_record and k not in _SYSTEM]
        old_values   = {k: old_record.get(k) for k in changed}
        new_values   = {k: new_record.get(k) for k in changed}

        try:
            log_audit_entry(
                action="update",
                record_id=record_id,
                table_name=table,
                changed_fields=changed,
                old_values=old_values,
                new_values=new_values,
                performed_by="SAP Agent",
            )
        except Exception as exc:
            print(f"[AUDIT] Warning: {exc}")

        changes_text = "\n".join(
            f"- **{k}**: {old_values.get(k)} → {new_values.get(k)}" for k in changed
        )
        yield _sse({"type": "final", "content": f"**{record_id}** in **{table}** updated.\n\n{changes_text}"})
        await asyncio.sleep(0)
        yield _sse({"type": "done"})
        await asyncio.sleep(0)

    return StreamingResponse(generate(), media_type="text/event-stream")