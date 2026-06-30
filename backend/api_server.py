"""FastAPI server exposing the agent.

Keeps the exact contract the Android app expects:
  POST /ask          -> {"answer": "..."}
  POST /ask/stream   -> text/plain token stream
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agent import get_agent_executor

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
