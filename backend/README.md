# World Cup Companion — Agent Backend

An **agentic RAG** backend. A Claude Sonnet model (on AWS Bedrock) acts as a
tool-calling agent that decides, per question, whether to search a pre-built
Wikipedia knowledge base (Pinecone) or look something up live on Wikipedia.

```
Android app
   │  POST /ask/stream  {"question": "..."}
   ▼
FastAPI (api_server.py)
   ▼
Claude Sonnet agent (AWS Bedrock, tool-calling)
   ├─ football_kb_search  → Pinecone (Titan-embedded World Cup KB)
   └─ wikipedia_search    → live Wikipedia
   ▼
streamed answer
```

## Files

| File | Purpose |
|------|---------|
| `config.py` | Env-driven configuration (no hardcoded secrets) |
| `ingest.py` | Wikipedia → chunk → Titan embeddings → Pinecone |
| `tools.py` | `football_kb_search` + `wikipedia_search` |
| `agent.py` | Bedrock Claude tool-calling agent |
| `api_server.py` | FastAPI `/ask` + `/ask/stream` |

## Setup

Requires Python 3.11.

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then fill in AWS + Pinecone values
```

### Prerequisites
- **AWS Bedrock** model access granted for **Claude Sonnet** and **Titan Text
  Embeddings v2** in your region, plus AWS credentials in the environment.
- A **Pinecone** account + API key. The index is created automatically by
  `ingest.py` (dimension 1024, cosine).

## Usage

```bash
python ingest.py                                   # build the KB (run once)
uvicorn api_server:app --host 0.0.0.0 --port 8000  # serve the API
```

Quick test:

```bash
curl -N -X POST http://localhost:8000/ask/stream \
  -H "Content-Type: application/json" \
  -d '{"question": "Who has won the most World Cups?"}'
```

You can also chat in the terminal without the API:

```bash
python agent.py
```

## Demo questions (each tends to hit a different tool)

1. "Explain the offside rule." → `football_kb_search`
2. "Who has won the most World Cups?" → `football_kb_search`
3. "Tell me about a player not in the knowledge base." → `wikipedia_search`

## Notes
- Data is **not real-time** — this is a knowledge companion, not a live-score app.
- The agent makes multiple model calls (reason → tool → answer), so responses
  are slower than a direct LLM call. The Android client's read timeout is set
  accordingly.
