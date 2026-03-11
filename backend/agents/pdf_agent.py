"""
agents/pdf_agent.py
PDF Invoice Processing Agent.
Flow:
  1. Extract  — PDF bytes → DataFrame via pdf_tools
  2. Preview  — stream extracted data to user
  3. Approve  — user approves → posted to DB via /approve-sap-post
"""

import json
import os

import pandas as pd
from dotenv import load_dotenv

from tools.pdf_tools import execute_pdf_tool

load_dotenv()


# ── Helpers ────────────────────────────────────────────────────────────────────

def _sse(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"


def _clean(row: dict) -> dict:
    """Replace NaN values with None for JSON serialisation."""
    return {
        k: (None if (isinstance(v, float) and pd.isna(v)) else v)
        for k, v in row.items()
    }


# ── Main streaming generator ───────────────────────────────────────────────────

async def stream_pdf_agent(pdf_bytes: bytes, pdf_filename: str):
    """
    Async generator — runs the full PDF processing flow.
    SSE events: thinking, extraction, preview, sap_approval, done.
    """

    # ── Step 1: Extract ────────────────────────────────────────────────────────
    yield _sse({"type": "thinking", "content": f"Extracting data from {pdf_filename}..."})

    result = await execute_pdf_tool(
        tool_name="extract_and_parse_pdf",
        tool_input={"pdf_filename": pdf_filename},
        pdf_bytes=pdf_bytes,
    )

    if not result["success"]:
        yield _sse({"type": "error", "content": result["message"]})
        yield _sse({"type": "done"})
        return

    df: pd.DataFrame = result["dataframe"]
    method = result["extraction_method"]
    extracted = _clean(df.iloc[0].to_dict())

    yield _sse({
        "type": "extraction",
        "content": f"Extracted via {method}.",
        "data": extracted,
    })

    # ── Step 2: Preview to user ────────────────────────────────────────────────
    yield _sse({
        "type": "preview",
        "content": "Review the extracted invoice data below.",
        "data": extracted,
    })

    # ── Step 3: Emit approval event ────────────────────────────────────────────
    yield _sse({
        "type": "sap_approval",
        "content": "Approve to post this invoice to SAP.",
        "payload": extracted,
    })

    yield _sse({"type": "done"})