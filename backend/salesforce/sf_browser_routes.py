"""
salesforce/sf_browser_routes.py
/sf-browser-chat endpoint — delegates entirely to the Salesforce browser agent.
Mirrors routers/chat.py exactly.
"""

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from salesforce.sf_browser_agent import run_sf_browser_agent

router = APIRouter()


class ChatRequest(BaseModel):
    message: str


@router.post("/sf-browser-chat")
async def sf_browser_chat(request: ChatRequest):
    return StreamingResponse(
        run_sf_browser_agent(request.message),
        media_type="text/event-stream",
    )