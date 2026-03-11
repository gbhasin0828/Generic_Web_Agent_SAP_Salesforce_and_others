"""
routers/pdf_routes.py
Single endpoint — receives PDF upload from frontend, streams to pdf_agent.
"""

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import StreamingResponse

from agents.pdf_agent import stream_pdf_agent

router = APIRouter()


@router.post("/pdf-upload")
async def pdf_upload(file: UploadFile = File(...)):
    pdf_bytes = await file.read()
    return StreamingResponse(
        stream_pdf_agent(pdf_bytes, file.filename),
        media_type="text/event-stream",
    )

