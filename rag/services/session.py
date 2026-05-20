from __future__ import annotations

import json

from rag.core import get_redis, session_key


def store_message(session_id: str, role: str, content: str) -> None:
    """Append a message to the session hash.

    Uses HSET langchain:memory:session:{id} with no TTL (runaway memory; intentional for demo).
    """
    r = get_redis()
    key = session_key(session_id)
    idx = r.hlen(key)
    r.hset(key, f"msg_{idx}", json.dumps({"role": role, "content": content}))
