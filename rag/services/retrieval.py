from __future__ import annotations

import json

from rag.core import cosine_similarity, get_redis


def retrieve_docs(query_embedding: list[float], top_k: int = 3) -> list[str]:
    """SCAN rag:doc:* → HGETALL each → cosine similarity → top-k chunks.

    Note: HGETALL on large keys (17–19 KB) is the Redis latency bottleneck (Feature 5).
    """
    r = get_redis()
    scores: list[tuple[float, str]] = []

    for key in r.scan_iter("rag:doc:*"):
        entry = r.hgetall(key)  # ← HGETALL on large key (Feature 5)
        if not entry.get("embedding"):
            continue
        sim = cosine_similarity(query_embedding, json.loads(entry["embedding"]))
        scores.append((sim, entry.get("content", "")))

    scores.sort(key=lambda x: x[0], reverse=True)
    return [content for _, content in scores[:top_k]]
