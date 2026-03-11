"""
salesforce/sf_routes.py
/sf-query endpoint — delegates entirely to the Salesforce agent.
Mirrors routers/api_routes.py exactly.
"""

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from salesforce.sf_agent import stream_sf_query

router = APIRouter()


class ChatRequest(BaseModel):
    message: str


@router.post("/sf-query")
async def sf_query(request: ChatRequest):
    return StreamingResponse(
        stream_sf_query(request.message),
        media_type="text/event-stream",
    )