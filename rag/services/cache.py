from __future__ import annotations

import json
from datetime import datetime, timezone

from rag.core import cache_key, cosine_similarity, get_redis, get_settings


async def lookup(query_embedding: list[float]) -> str | None:
    """SCAN semantic_cache:* → cosine similarity → return cached response if above threshold."""
    s = get_settings()
    r = get_redis()
    best_sim, best_response = 0.0, None

    for key in r.scan_iter("semantic_cache:*"):
        if r.type(key) != "hash":
            continue
        entry = r.hgetall(key)
        if not entry.get("embedding"):
            continue
        sim = cosine_similarity(query_embedding, json.loads(entry["embedding"]))
        if sim > best_sim:
            best_sim = sim
            best_response = entry.get("response")

    if best_sim >= s.cache_threshold and best_response:
        return best_response
    return None


def store(query: str, query_embedding: list[float], response: str, model: str) -> None:
    """Write semantic_cache:{md5} HSET — NO expire (TTL bug; intentional for observability demo)."""
    r = get_redis()
    r.hset(
        cache_key(query),
        mapping={
            "query": query,
            "embedding": json.dumps(query_embedding),
            "response": response,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "model": model,
        },
    )
