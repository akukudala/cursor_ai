"""Voice agent orchestration.

Pipeline: audio/text in -> STT -> guardrails -> retrieval -> LLM -> TTS -> audio/text out.
Wraps VoiceRun when its SDK is wired up; until then the orchestration is explicit
so the demo runs without the SDK in mock mode.
"""
from dataclasses import dataclass

from app.agent import guardrails, llm, stt_tts
from app.knowledge import retriever
from app.storage import sessions


@dataclass
class AgentReply:
    text: str
    audio_path: str | None
    sources: list[str]
    blocked: bool
    block_reason: str


def answer(question: str, intern_id: str, history: list[dict] | None = None) -> AgentReply:
    check = guardrails.check_query(question)
    if not check.allowed:
        sessions.log_turn(
            intern_id,
            question,
            check.safe_reply,
            blocked=True,
            block_reason=check.reason,
        )
        return AgentReply(
            text=check.safe_reply,
            audio_path=stt_tts.synthesize(check.safe_reply),
            sources=[],
            blocked=True,
            block_reason=check.reason,
        )

    snippets = retriever.retrieve(question)
    context = retriever.format_context(snippets)
    reply_text = llm.generate(question, context, history=history)

    sources = [s.source for s in snippets]
    sessions.log_turn(intern_id, question, reply_text, sources=sources)
    return AgentReply(
        text=reply_text,
        audio_path=stt_tts.synthesize(reply_text),
        sources=sources,
        blocked=False,
        block_reason="",
    )


def answer_from_audio(audio_path: str, intern_id: str) -> AgentReply:
    question = stt_tts.transcribe(audio_path)
    return answer(question, intern_id)
