from __future__ import annotations

from fastapi import APIRouter

from rag.core import get_redis, get_settings

router = APIRouter(tags=["observability"])


@router.get("/health")
def health():
    """Redis ping + key count per namespace."""
    r = get_redis()
    try:
        r.ping()
        redis_ok = True
    except Exception:
        redis_ok = False

    namespaces = [
        "rag:doc:*",
        "semantic_cache:*",
        "rate_limit:*",
        "langchain:memory:session:*",
    ]
    counts = {}
    if redis_ok:
        for pattern in namespaces:
            counts[pattern.rstrip("*")] = sum(1 for _ in r.scan_iter(pattern))

    return {"redis": "ok" if redis_ok else "error", "key_counts": counts}


@router.get("/stats")
def stats():
    """Scan Redis and return key counts + sample keys + TTLs for all 4 namespaces."""
    r = get_redis()
    s = get_settings()

    namespaces = {
        "rag:doc": "rag:doc:*",
        "semantic_cache": "semantic_cache:*",
        "rate_limit": "rate_limit:*",
        "langchain:memory:session": "langchain:memory:session:*",
    }

    result = {}
    for ns, pattern in namespaces.items():
        keys = list(r.scan_iter(pattern))
        sample = keys[:3]
        ttls = {k: r.ttl(k) for k in sample}
        result[ns] = {
            "count": len(keys),
            "sample_keys": sample,
            "sample_ttls": ttls,
        }

    result["_config"] = {
        "embedding_model": s.embedding_model,
        "llm_model": s.chat_model,
        "cache_threshold": s.cache_threshold,
        "rate_limit_minute": s.rate_limit_minute,
    }
    return result
