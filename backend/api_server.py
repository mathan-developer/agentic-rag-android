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
from chef_agent import get_chef_executor
from chunking import get_splitter
from config import AWS_REGION, BEDROCK_MODEL_ID, CHUNK_STRATEGY, EMBED_MODEL_NAME, FILE_TOP_K

MAX_FILE_BYTES = 2 * 1024 * 1024  # 2 MB — mirrors the Android client limit
IMAGE_TYPES = {"image/png", "image/jpeg", "image/jpg", "image/webp", "image/gif"}

FILE_SYSTEM_PROMPT = (
    "You are a helpful assistant. Answer the user's question using ONLY the "
    "attached file. If the file does not contain the answer, say so clearly. "
    "Keep answers concise."
)

INGREDIENT_VISION_PROMPT = (
    "List every food ingredient you can identify in this image. Reply with a "
    "short comma-separated list only (e.g. 'paneer, spinach, eggs, curd'). "
    "If nothing edible is visible, reply exactly: NONE"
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


def _agent_input(text: str) -> dict:
    """LangGraph agents take a messages list instead of a plain input string."""
    return {"messages": [{"role": "user", "content": text}]}


async def _stream_agent_tokens(agent, text: str):
    """Yield answer tokens from a LangGraph agent; log tool calls to the
    server console so the runtime tool choice stays visible (the old
    AgentExecutor verbose=True equivalent)."""
    try:
        async for event in agent.astream_events(_agent_input(text), version="v2"):
            kind = event["event"]
            if kind == "on_chat_model_stream":
                chunk_text = _extract_text(event["data"]["chunk"].content)
                if chunk_text:
                    yield chunk_text
            elif kind == "on_tool_start":
                print(f"[tool] {event['name']} <- {event['data'].get('input')}")
            elif kind == "on_tool_end":
                output = str(event["data"].get("output", ""))[:120]
                print(f"[tool] {event['name']} -> {output!r}")
    except Exception as exc:
        yield f"\n[error] {exc}"


@app.post("/ask")
async def ask(q: Question):
    try:
        result = await get_agent_executor().ainvoke(_agent_input(q.question))
    except Exception as exc:  # surface a clean error to the client
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"answer": _extract_text(result["messages"][-1].content)}


@app.post("/ask/stream")
async def ask_stream(q: Question):
    return StreamingResponse(
        _stream_agent_tokens(get_agent_executor(), q.question),
        media_type="text/plain; charset=utf-8",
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


async def _extract_ingredients_from_image(data: bytes, content_type: str) -> str:
    """One vision call: fridge/ingredient photo -> comma-separated ingredient
    list. The chef agent itself stays text-only."""
    media_type = "image/jpeg" if content_type == "image/jpg" else content_type
    llm = ChatBedrockConverse(
        model=BEDROCK_MODEL_ID, region_name=AWS_REGION, temperature=0
    )
    message = HumanMessage(
        content=[
            {"type": "text", "text": INGREDIENT_VISION_PROMPT},
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": media_type,
                    "data": base64.b64encode(data).decode(),
                },
            },
        ]
    )
    result = await llm.ainvoke([message])
    return _extract_text(result.content).strip()


@app.post("/cook/stream")
async def cook_stream(
    question: str = Form(...),
    file: UploadFile | None = File(None),
):
    """Fridge Chef: ingredients as text and/or a fridge photo. Streams the
    chef agent's answer as plain text tokens."""
    agent_input = question

    print(f"[question] {question}")

    if file is not None:
        data = await file.read()
        if len(data) > MAX_FILE_BYTES:
            raise HTTPException(status_code=413, detail="File exceeds 2 MB limit.")
        if not data:
            raise HTTPException(status_code=400, detail="Empty file.")
        ctype = (file.content_type or "").lower()
        if ctype not in IMAGE_TYPES:
            raise HTTPException(
                status_code=415, detail="Only image uploads are supported here."
            )

        try:
            ingredients = await _extract_ingredients_from_image(data, ctype)
        except Exception as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        if not ingredients or ingredients.upper() == "NONE":
            raise HTTPException(
                status_code=422,
                detail="Could not spot any ingredients in the photo. "
                "Try a clearer photo or type the ingredients instead.",
            )
        agent_input = (
            f"{question}\n\nIngredients visible in the user's photo: {ingredients}"
        )

    return StreamingResponse(
        _stream_agent_tokens(get_chef_executor(), agent_input),
        media_type="text/plain; charset=utf-8",
    )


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
                text = _extract_text(chunk.content)
                if text:
                    yield text
        except Exception as exc:
            yield f"\n[error] {exc}"

    return StreamingResponse(
        token_generator(), media_type="text/plain; charset=utf-8"
    )
