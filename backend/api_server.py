"""FastAPI server exposing the agent.

Keeps the exact contract the Android app expects:
  POST /ask          -> {"answer": "..."}
  POST /ask/stream   -> text/plain token stream
"""

import base64
from io import BytesIO

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langchain_aws import ChatBedrockConverse
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_huggingface import HuggingFaceEndpointEmbeddings
from pydantic import BaseModel

from agent import get_agent_executor
from chunking import get_splitter
from config import AWS_REGION, BEDROCK_MODEL_ID, CHUNK_STRATEGY, EMBED_MODEL_NAME, FILE_TOP_K

MAX_FILE_BYTES = 2 * 1024 * 1024  # 2 MB — mirrors the Android client limit
IMAGE_TYPES = {"image/png", "image/jpeg", "image/jpg", "image/webp", "image/gif"}

FILE_SYSTEM_PROMPT = (
    "You are a helpful assistant. Answer the user's question using ONLY the "
    "attached file. If the file does not contain the answer, say so clearly. "
    "Keep answers concise."
)

app = FastAPI(title="World Cup Companion Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Question(BaseModel):
    question: str


def _extract_text(content) -> str:
    """Bedrock Converse chunks may carry content as a string or a list of
    content blocks. Normalize both to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                parts.append(block.get("text", ""))
            elif isinstance(block, str):
                parts.append(block)
        return "".join(parts)
    return ""


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
async def ask(q: Question):
    try:
        result = await get_agent_executor().ainvoke({"input": q.question})
    except Exception as exc:  # surface a clean error to the client
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"answer": result["output"]}


@app.post("/ask/stream")
async def ask_stream(q: Question):
    executor = get_agent_executor()

    async def token_generator():
        try:
            async for event in executor.astream_events(
                {"input": q.question}, version="v2"
            ):
                if event["event"] == "on_chat_model_stream":
                    text = _extract_text(event["data"]["chunk"].content)
                    if text:
                        yield text
        except Exception as exc:
            yield f"\n[error] {exc}"

    return StreamingResponse(
        token_generator(), media_type="text/plain; charset=utf-8"
    )


def _extract_file_text(data: bytes, content_type: str, filename: str) -> str:
    """Pull plain text out of a text/PDF/CSV upload."""
    ctype = (content_type or "").lower()
    if ctype == "application/pdf" or filename.lower().endswith(".pdf"):
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    return data.decode("utf-8", errors="ignore")


def _retrieve_context(text: str, question: str) -> str:
    """Mini-RAG over a single uploaded file: chunk -> embed (in-memory) ->
    retrieve the top-k chunks most relevant to the question.

    The chunking strategy is swappable via CHUNK_STRATEGY (see chunking.py).
    Nothing is persisted — the vector store lives only for this request.
    """
    chunks = get_splitter().split_text(text)
    if not chunks:
        return text

    embeddings = HuggingFaceEndpointEmbeddings(model=EMBED_MODEL_NAME)
    store = InMemoryVectorStore.from_texts(chunks, embeddings)
    hits = store.similarity_search(question, k=FILE_TOP_K)

    # Visible in the server log so you can compare strategies on the same file.
    print(f"[chunking:{CHUNK_STRATEGY}] {len(chunks)} chunks, retrieved {len(hits)}:")
    for i, doc in enumerate(hits):
        preview = doc.page_content[:80].replace("\n", " ")
        print(f"  #{i}: {preview!r}")

    return "\n\n---\n\n".join(doc.page_content for doc in hits)


def _build_file_content(question: str, data: bytes, content_type: str, filename: str):
    """Build a multimodal HumanMessage content list for Bedrock Converse.

    Images are passed as an image block (Claude vision). Text/PDF/CSV are
    chunked, embedded, and retrieved (mini-RAG) so only the most relevant
    chunks are sent to the model.
    """
    ctype = (content_type or "").lower()

    if ctype in IMAGE_TYPES:
        media_type = "image/jpeg" if ctype == "image/jpg" else ctype
        return [
            {"type": "text", "text": question},
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": media_type,
                    "data": base64.b64encode(data).decode(),
                },
            },
        ]

    text = _extract_file_text(data, content_type, filename)
    context = _retrieve_context(text, question)
    return [
        {
            "type": "text",
            "text": f"Context from '{filename}':\n\n{context}\n\nQuestion: {question}",
        }
    ]


@app.post("/ask/file/stream")
async def ask_file_stream(
    question: str = Form(...),
    file: UploadFile = File(...),
):
    data = await file.read()
    if len(data) > MAX_FILE_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 2 MB limit.")
    if not data:
        raise HTTPException(status_code=400, detail="Empty file.")

    llm = ChatBedrockConverse(
        model=BEDROCK_MODEL_ID, region_name=AWS_REGION, temperature=0
    )
    messages = [
        SystemMessage(content=FILE_SYSTEM_PROMPT),
        HumanMessage(
            content=_build_file_content(
                question, data, file.content_type, file.filename or "attachment"
            )
        ),
    ]
    print(messages)

    async def token_generator():
        try:
            async for chunk in llm.astream(messages):
                print("FFFFFFFFF", chunk)
                text = _extract_text(chunk.content)
                if text:
                    yield text
        except Exception as exc:
            yield f"\n[error] {exc}"

    return StreamingResponse(
        token_generator(), media_type="text/plain; charset=utf-8"
    )
