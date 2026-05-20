from __future__ import annotations

import io
import json

import pypdf
from fastapi import HTTPException

from rag.core import chunk_text, get_embedding, get_redis, get_settings, rag_doc_key


async def ingest_pdf(file_bytes: bytes, filename: str) -> dict:
    """PDF → chunks → embeddings → rag:doc:* keys in Redis.

    Keys are stored with NO TTL (intentional; demonstrates Feature 2 TTL bug).
    """
    s = get_settings()
    r = get_redis()
    embedding_model = get_embedding()

    # Extract text
    reader = pypdf.PdfReader(io.BytesIO(file_bytes))
    full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    if not full_text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from PDF")

    # Chunk
    chunks = chunk_text(full_text, s.chunk_size, s.chunk_overlap)

    # Batch embed (OpenAI allows up to 2048 inputs per call)
    batch_size = 100
    all_embeddings: list[list[float]] = []
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        embeddings = embedding_model.encode(batch).tolist()
        all_embeddings.extend(embeddings)

    # Store each chunk as rag:doc:{sha256} HSET — NO expire (TTL=-1, the bug)
    pipe = r.pipeline(transaction=False)
    keys_written = []
    for idx, (chunk, vec) in enumerate(zip(chunks, all_embeddings)):
        key = rag_doc_key(chunk)
        pipe.hset(
            key,
            mapping={
                "content": chunk,
                "embedding": json.dumps(vec),
                "source": filename,
                "chunk_idx": str(idx),
                "chunk_size": str(len(chunk)),
            },
        )
        keys_written.append(key)
    pipe.execute()

    return {
        "chunks_stored": len(chunks),
        "source": filename,
        "keys_preview": keys_written[:3],
    }
