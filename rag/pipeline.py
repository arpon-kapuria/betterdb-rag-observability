from __future__ import annotations

import time

from fastapi import HTTPException

from rag.core import get_embedding, get_openai, get_settings
from rag.services import (
    cache_lookup,
    cache_store,
    check_rate_limit,
    retrieve_docs,
    session_store_message,
)


async def query_rag(query: str, user_id: str, session_id: str) -> dict:
    """Full RAG pipeline:

    1. Rate limit check          → rate_limit:user_{id}:minute / :hour  (Feature 4)
    2. Embed query
    3. Semantic cache lookup     → semantic_cache:*                       (Feature 2)
    4. Retrieve top-3 docs       → HGETALL rag:doc:*                     (Feature 5)
    5. LLM generation
    6. Cache store               → semantic_cache:*  NO TTL              (Feature 2)
    7. Session write             → langchain:memory:session:*  NO TTL    (Feature 3)
    """
    s = get_settings()
    client = get_openai()
    embedding_model = get_embedding()
    t0 = time.perf_counter()

    # 1. Rate limit
    check_rate_limit(user_id)

    # 2. Embed query
    query_embedding = embedding_model.encode(query).tolist()

    # 3. Semantic cache lookup
    cached = await cache_lookup(query_embedding)
    if cached:
        session_store_message(session_id, "user", query)
        session_store_message(session_id, "assistant", cached)
        return {
            "response": cached,
            "cache_hit": True,
            "session_id": session_id,
            "docs_used": 0,
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }

    # 4. Retrieve docs
    docs = retrieve_docs(query_embedding, top_k=3)
    if not docs:
        raise HTTPException(status_code=404, detail="No documents ingested yet. Call /ingest first.")

    # 5. LLM generation
    context = "\n\n---\n\n".join(docs)
    messages = [
        {"role": "system", "content": "Answer the question using only the context provided. Be concise."},
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"},
    ]
    completion = await client.chat.completions.create(
        model=s.chat_model,
        messages=messages,
        max_tokens=512,
    )
    response = completion.choices[0].message.content or ""

    # 6. Store in semantic cache (no TTL — Feature 2 bug)
    cache_store(query, query_embedding, response, s.chat_model)

    # 7. Store session messages (no TTL — Feature 3 bug)
    session_store_message(session_id, "user", query)
    session_store_message(session_id, "assistant", response)

    return {
        "response": response,
        "cache_hit": False,
        "session_id": session_id,
        "docs_used": len(docs),
        "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
    }
