<div align="center">

# RAG Observability Analysis with BetterDB

<br>

<p align="center" style="margin-bottom: -0.5rem;">
<a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-white?logo=python" alt="Python" /></a> <a href="https://uv.sh/"><img src="https://img.shields.io/badge/UV-white?logo=uv" alt="uv" /></a> <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-white?logo=fastapi" alt="FastAPI" /></a> <a href="https://www.docker.com/"><img src="https://img.shields.io/badge/Docker-white?logo=docker" alt="Docker" /></a> <a href="https://valkey.io/"><img src="https://img.shields.io/badge/Valkey-white?logo=redis" alt="Valkey" /></a> <a href="https://betterdb.ai/"><img src="https://img.shields.io/badge/BetterDB-white" alt="BetterDB" /></a> <a href="https://opensource.org/licenses/MIT"><img src="https://img.shields.io/badge/License-MIT-informational" alt="License" /></a>
</p>
  
</div>

A minimal FastAPI-based RAG application built to demonstrate Redis/Valkey observability using BetterDB. The stack combines FastAPI, Redis/Valkey, sentence-transformers embeddings, OpenRouter-hosted LLM inference, and BetterDB telemetry to analyze real RAG pipeline behavior.


The project showcases:
- semantic caching
- session memory tracking
- Redis-backed rate limiting
- latency attribution in RAG pipelines
- BetterDB MCP-powered debugging workflows

📘 Full observability walkthrough, debugging scenarios, latency experiments, and BetterDB workflows are documented in this article: [BetterDB-Powered RAG Observability and Latency Analysis](https://arpon-kapuria.github.io/components/article.html?article=betterdb-rag-observability)

---

## 📂 Project Structure

```text
betterdb-rag-observability/
├── rag/
│   ├── main.py                ← entrypoint: uvicorn rag.main:app
│   ├── pipeline.py            ← orchestrates the full RAG query flow
│   │
│   ├── core/                  ← pure, dependency-free building blocks
│   │   ├── config.py          ← Settings + singleton getters
│   │   ├── keys.py            ← Redis key pattern helpers
│   │   └── utils.py           ← cosine_similarity, chunk_text
│   │
│   ├── services/              ← one concern per file
│   │   ├── ingestion.py       ← PDF → chunks → Redis
│   │   ├── cache.py           ← semantic cache lookup + store
│   │   ├── retrieval.py       ← SCAN rag:doc:* + top-k ranking
│   │   ├── rate_limiter.py    ← INCR/EXPIRE per-minute & per-hour
│   │   └── session.py         ← langchain-style session memory
│   │
│   └── api/                   ← FastAPI routers, one per domain
│       ├── ingest.py          ← POST /ingest
│       ├── query.py           ← POST /query
│       └── observability.py   ← GET /health, GET /stats
│
├── docker-compose.yml         ← local Valkey setup
├── pyproject.toml             ← dependency declaration (uv-managed)
├── uv.lock                    ← locked dependencies for reproducibility
├── README.md
├── .gitignore
└── .env  
```



## 🛠️ Tech Stack

- **Python 3.13**
- **FastAPI** – API Server
- **UV** – Package Manager
- **Docker** – Container Management
- **OpenRouter** - LLM Inference (`nvidia/nemotron-3-super-120b-a12b`)
- **Sentence Transformers** - Embeddings (`BAAI/bge-base-en-v1.5`)
- **Redis / Valkey** - Vector/Cache Store
- **BetterDB** - Observability + MCP


## 🚀 Quick Start Guide

- Python 3.12+
- [UV](https://uv.sh/) package manager
- Git

#### 1. Clone the Repository

```bash
git clone https://github.com/arpon-kapuria/betterdb-rag-observability.git
cd betterdb-rag-observability
```

#### 2. Install Dependencies

```bash
# Using uv package manager
uv sync --locked

# This creates a .venv and installs all required packages.
```

#### 3. Configure Environment Variables

Create a `.env` file:

```env
BETTERDB_CLOUD_URL=<betterdb_websocket_url>
BETTERDB_TOKEN=<betterdb_agent_token>

OPENAI_API_KEY=<openrouter_api_key>

REDIS_URL=redis://localhost:6379
```

#### 4. Start Local Valkey

```bash
# Pulls the image (Valkey) from Docker Hub and start the container.
docker-compose up -d

# Verify container health
docker-compose ps
```

#### 5. Connect Valkey to BetterDB

Generate BetterDB credentials: `BetterDB → Manage Connections → Add Connection → Via Agent`

Run the BetterDB agent:

```bash
docker run -d --name betterdb-agent \
  -e VALKEY_HOST=host.docker.internal \
  -e VALKEY_PORT=6379 \
  -e BETTERDB_CLOUD_URL=<betterdb_websocket_url> \
  -e BETTERDB_TOKEN=<betterdb_agent_token> \
  betterdb/agent:latest
```

On Linux, replace `host.docker.internal` with `172.17.0.1`.

Verify connection:

```bash
docker logs betterdb-agent
```

Expected log:

```text
[Agent] WebSocket connected, sending hello
```

#### 6. Start the FastAPI Server

```bash
# Run the FastAPI application locally 
uvicorn rag.main:app --reload --port 8000
```

Swagger docs:

```text
http://localhost:8000/docs
```

## Test the Endpoints 

#### 1. Health check (`/health`)

```bash
curl http://localhost:8000/health
```

Expected Response:
```json
{"redis": "ok", "key_counts": {"rag:doc:": 0, "semantic_cache:": 0, "rate_limit:": 0, "langchain:memory:session:": 0}}
```

#### 2. Ingest a PDF (`/ingest`)

Upload the PDF manually through the endpoint UI or use the command below.

```bash
curl -F "file=@Arpon-Kapuria-CV.pdf" \
     -H "X-User-ID: demo" \
     http://localhost:8000/ingest
```

Expected Response:
```json
{"chunks_stored": 14, "source": "Arpon-Kapuria-CV.pdf", "keys_preview": ["rag:doc:abc...", ...]}
```

#### 3. Check stats (`/stats`)

```bash
curl http://localhost:8000/stats
```

Expected Response:
```
{
  "rag:doc": {
    "count": 14,
    "sample_keys": [
      "rag:doc:f25b6e2bf5cb18aa0432464a718d79f46a166b9429ddc80380dc154e523e2ed0",
      "rag:doc:a95c55da8669b990f483e06ad0747b6f78630fa7a9e29ba9c8001dc7981d8c56",
      "rag:doc:84c31d027bc86669fcc32c3b9899fa0dac3a531f42533ad8257fcf8f3e4c2d09"
    ],
    "sample_ttls": {
      "rag:doc:f25b6e2bf5cb18aa0432464a718d79f46a166b9429ddc80380dc154e523e2ed0": -1,
      "rag:doc:a95c55da8669b990f483e06ad0747b6f78630fa7a9e29ba9c8001dc7981d8c56": -1,
      "rag:doc:84c31d027bc86669fcc32c3b9899fa0dac3a531f42533ad8257fcf8f3e4c2d09": -1
    }
  },
  "semantic_cache": {
    "count": 0,
    "sample_keys": [],
    "sample_ttls": {}
  },
  "rate_limit": {
    "count": 0,
    "sample_keys": [],
    "sample_ttls": {}
  },
  "langchain:memory:session": {
    "count": 0,
    "sample_keys": [],
    "sample_ttls": {}
  },
  "_config": {
    "embedding_model": "BAAI/bge-base-en-v1.5",
    "llm_model": "nvidia/nemotron-3-super-120b-a12b:free",
    "cache_threshold": 0.85,
    "rate_limit_minute": 10
  }
}
```

#### 8. Query the RAG Pipeline (`/query`)

```bash
curl -X POST http://localhost:8000/query \
     -H "Content-Type: application/json" \
     -H "X-User-ID: demo" \
     -d '{"query": "Where did the candidate graduate from?", "session_id": "default"}'
```

## Redis Key Patterns

| Key Pattern | Purpose | TTL |
|---|---|---|
| `rag:doc:{sha256}` | Document chunk storage | None |
| `semantic_cache:{md5}` | Semantic cache | None |
| `rate_limit:user_{id}:minute` | Per-minute rate limiting | 60s |
| `rate_limit:user_{id}:hour` | Per-hour rate limiting | 3600s |
| `langchain:memory:session:{id}` | Session memory | None |


## License

This project is licensed under the [MIT License](https://opensource.org/licenses/MIT).

