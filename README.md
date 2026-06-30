# World Cup Companion - Agentic RAG App

An **Agentic RAG** chatbot about the FIFA World Cup, with an Android frontend and
a Python agent backend.

- **Frontend:** Android (Jetpack Compose + Redux + Hilt + Retrofit), token
  streaming UI.
- **Backend:** FastAPI serving a **Claude Sonnet** tool-calling agent on **AWS
  Bedrock**, with retrieval over a **Pinecone** vector store built from
  Wikipedia, plus a live Wikipedia tool.

This is "Agentic RAG": the LLM decides at runtime which tool to use - the indexed
knowledge base or live Wikipedia - rather than running a fixed retrieve-then-answer
pipeline.

```
Android (Compose/Redux/Hilt/Retrofit)
   │  POST /ask/stream
   ▼
FastAPI  ──►  Claude Sonnet agent (AWS Bedrock)
                  ├─ football_kb_search → Pinecone (Titan embeddings)
                  └─ wikipedia_search   → live Wikipedia
```

## Structure

```
worldcup-agent/
├── android-app/      # Jetpack Compose app (package com.mathan.worldcup)
└── backend/         # FastAPI + LangChain agent backend
```

## Architecture

```
┌─────────────────┐   POST /ask/stream    ┌──────────────────────┐
│  Android App    │ ────────────────────► │   FastAPI server     │
│ (Compose/Redux) │ ◄──── token stream ── │   (api_server.py)    │
└─────────────────┘                       └──────────┬───────────┘
                                                      │
                                          ┌───────────▼────────────┐
                                          │  Claude agent (Bedrock) │
                                          │  picks a tool at runtime│
                                          └─────┬──────────────┬────┘
                                                │              │
                                  football_kb_search      wikipedia_search
                                                │              │
                                       ┌────────▼──────┐  ┌────▼─────────┐
                                       │   Pinecone    │  │ Live         │
                                       │ (vector store)│  │ Wikipedia    │
                                       └───────────────┘  └──────────────┘

Titan embeddings (Bedrock) turn text into vectors for both ingest and KB search.
```

### Components

| Layer | Tech | Role |
|-------|------|------|
| Frontend | Android (Compose, Redux, Hilt, Retrofit) | Asks questions, streams answers |
| API | FastAPI (`api_server.py`) | `/ask` and `/ask/stream` endpoints |
| Agent | Claude Sonnet on AWS Bedrock (`agent.py`) | Chooses a tool at runtime, writes the answer |
| Retrieval | Pinecone + Titan embeddings (`tools.py`) | Semantic search over the knowledge base |
| Live tool | Wikipedia API (`tools.py`) | Fallback for facts not in the KB |
| Ingest | `ingest.py` | One-time: Wikipedia → chunks → embeddings → Pinecone |

### Flow

**Build time (`python ingest.py`, run once):**
1. Download the Wikipedia articles listed in `WIKIPEDIA_TOPICS`.
2. Split them into ~800-char chunks (120-char overlap).
3. Embed each chunk with Titan → 1024-dim vectors.
4. Upsert vectors + text into the Pinecone index.

**Request time (per question):**
1. The Android app sends the question to `/ask/stream`.
2. The Claude agent decides which tool to use:
   - `football_kb_search` → embed query → Pinecone returns the top `TOP_K` (4) chunks.
   - `wikipedia_search` → live Wikipedia lookup.
3. Claude reads the retrieved text and writes a grounded answer.
4. Tokens stream back through FastAPI to the app in real time.

This is **Agentic RAG**: the LLM chooses *whether* and *how* to retrieve at
runtime, rather than following a fixed retrieve-then-answer pipeline.

## Quick start

### 1. Backend
```bash
cd backend
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # fill in AWS + Pinecone credentials
python ingest.py              # build the knowledge base (run once)
uvicorn api_server:app --host 0.0.0.0 --port 8000
```

### 2. Frontend
Open `android-app/` in Android Studio and run on an **emulator** (so
`http://10.0.2.2:8000` reaches the backend). For a physical device, change the
`baseUrl` in `di/AppModule.kt` to your host's LAN IP.

## API contract

| Endpoint | Body | Response |
|----------|------|----------|
| `POST /ask` | `{"question": "..."}` | `{"answer": "..."}` |
| `POST /ask/stream` | `{"question": "..."}` | `text/plain` token stream |

See `backend/README.md` for backend details and demo questions.

## Concepts demonstrated
- **LLM** generation (Claude Sonnet via AWS Bedrock)
- **RAG** (retrieval over an external Wikipedia knowledge base)
- **External knowledge** (Pinecone vector store + live Wikipedia)
- **Agentic AI** (a tool-calling agent that chooses tools at runtime)
- End-to-end **Android + FastAPI** integration with streaming
