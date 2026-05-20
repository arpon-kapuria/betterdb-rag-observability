from __future__ import annotations

import hashlib


def rag_doc_key(chunk: str) -> str:
    return f"rag:doc:{hashlib.sha256(chunk.encode()).hexdigest()}"


def cache_key(query: str) -> str:
    return f"semantic_cache:{hashlib.md5(query.encode()).hexdigest()}"


def rate_key(user_id: str, window: str) -> str:
    return f"rate_limit:user_{user_id}:{window}"


def session_key(session_id: str) -> str:
    return f"langchain:memory:session:{session_id}"
