from __future__ import annotations

from fastapi import APIRouter, File, Header, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from rag.services import ingest_pdf

router = APIRouter(tags=["ingestion"])


@router.post("/ingest", status_code=201)
async def ingest(
    file: UploadFile = File(...),
    x_user_id: str = Header(default="demo"),
):
    """Upload a PDF → chunk → embed → store as rag:doc:* keys in Redis.

    Keys are written with NO TTL (intentional — demonstrates Feature 2 TTL bug).
    """
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    content = await file.read()
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF too large (max 20 MB)")

    result = await ingest_pdf(content, file.filename)
    return JSONResponse(content=result, status_code=201)
