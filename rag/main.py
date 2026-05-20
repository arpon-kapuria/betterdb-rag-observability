from __future__ import annotations

from fastapi import FastAPI

from rag.api import ingest_router, observability_router, query_router

app = FastAPI(title="BetterDB RAG Observability", version="1.0.0")

app.include_router(observability_router)
app.include_router(ingest_router)
app.include_router(query_router)
