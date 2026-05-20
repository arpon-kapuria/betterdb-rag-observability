from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from rag.pipeline import query_rag

router = APIRouter(tags=["query"])


class QueryRequest(BaseModel):
    query: str
    session_id: str = "default"


@router.post("/query")
async def query(
    body: QueryRequest,
    x_user_id: str = Header(default="demo"),
):
    """Query the RAG pipeline.

    Pipeline:
      1. Rate limit check  → rate_limit:user_{id}:minute / :hour  (Feature 4)
      2. Embed query
      3. Semantic cache    → semantic_cache:*                       (Feature 2)
      4. Retrieve top-3   → HGETALL rag:doc:*                      (Feature 5)
      5. LLM generation
      6. Cache store       → semantic_cache:*  NO TTL              (Feature 2)
      7. Session write     → langchain:memory:session:*  NO TTL    (Feature 3)
    """
    if not body.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    return await query_rag(body.query, x_user_id, body.session_id)
