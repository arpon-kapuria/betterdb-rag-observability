from __future__ import annotations

from fastapi import HTTPException

from rag.core import get_redis, get_settings, rate_key


def check_rate_limit(user_id: str) -> None:
    """INCR + EXPIRE pattern for per-minute and per-hour windows.

    Rate-limit keys get a TTL (unlike rag:doc:* and semantic_cache:*).
    """
    s = get_settings()
    r = get_redis()

    minute_k = rate_key(user_id, "minute")
    cnt = r.incr(minute_k)
    if cnt == 1:
        r.expire(minute_k, 60)

    hour_k = rate_key(user_id, "hour")
    cnt_h = r.incr(hour_k)
    if cnt_h == 1:
        r.expire(hour_k, 3600)

    if cnt > s.rate_limit_minute:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded: {cnt}/{s.rate_limit_minute} per minute",
        )
