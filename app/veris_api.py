"""FastAPI shim that Veris's HTTP persona talks to.

The Veris sandbox POSTs {"message": "...", "session_id": "..."} to /chat.
We run it through the same guardrails + retriever + Baseten LLM pipeline as the
VoiceRun handler, and return {"response": "...", "session_id": "..."}.
"""
from fastapi import FastAPI
from pydantic import BaseModel

from app.agent import voice_agent

app = FastAPI(title="Mentor AI — Veris Shim")


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    session_id: str
    blocked: bool
    block_reason: str
    sources: list[str]


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    session_id = req.session_id or "veris-session"
    reply = voice_agent.answer(req.message, intern_id=session_id)
    return ChatResponse(
        response=reply.text,
        session_id=session_id,
        blocked=reply.blocked,
        block_reason=reply.block_reason,
        sources=reply.sources,
    )
