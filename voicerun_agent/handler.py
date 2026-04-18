"""VoiceRun handler: AI Onboarding Mentor.

Flow per turn:
  1. intern speaks -> VoiceRun STT emits TextEvent
  2. guardrails.check_query -> if blocked, speak the safe reply, done
  3. retriever.retrieve -> pull context from bundled approved docs (+ you.com if keyed)
  4. Baseten OpenAI-compat chat completion (streamed) -> TTS each sentence as it arrives
"""
from primfunctions.events import (
    Event,
    StartEvent,
    TextEvent,
    StopEvent,
    TextToSpeechEvent,
    TimeoutEvent,
    DebugEvent,
)
from primfunctions.context import Context

from config import (
    VOICE,
    BASETEN_MODEL_DEFAULT,
    MAX_TOKENS,
    TEMPERATURE,
    GREETING,
    ERROR_MESSAGE,
    TIMEOUT_MESSAGE,
    TIMEOUT_GOODBYE,
    GOODBYE_MESSAGE,
    TIMEOUT_MAX_COUNT,
    MENTOR_SYSTEM_PROMPT,
)
from guardrails import check_query
from retriever import retrieve, format_context
from baseten_client import stream_chat, split_sentences


def _history(context: Context) -> list[dict]:
    return context.get_data("history", [])


def _append_history(context: Context, role: str, content: str) -> None:
    h = _history(context)
    h.append({"role": role, "content": content})
    context.set_data("history", h[-20:])


def _trace(event_name: str, data: dict) -> DebugEvent:
    return DebugEvent(event_name=event_name, event_data=data, direction="output", context={})


async def handler(event: Event, context: Context):
    if isinstance(event, StartEvent):
        context.set_data("history", [])
        context.set_data("blocked_count", 0)
        yield _trace("mentor_started", {"ts": "session_open"})
        yield TextToSpeechEvent(text=GREETING, voice=VOICE)
        return

    if isinstance(event, TextEvent):
        user_text = (event.data.get("text") or "").strip()

        check = check_query(user_text)
        if not check.allowed:
            context.set_data("blocked_count", context.get_data("blocked_count", 0) + 1)
            yield _trace("guardrail_block", {"reason": check.reason, "query": user_text})
            yield TextToSpeechEvent(text=check.safe_reply, voice=VOICE)
            return

        you_key = context.variables.get("YOU_API_KEY")
        snippets = await retrieve(user_text, you_api_key=you_key)
        context_block = format_context(snippets)
        yield _trace(
            "retrieval",
            {"query": user_text, "sources": [s.source for s in snippets]},
        )

        baseten_key = context.variables.get("BASETEN_API_KEY")
        if not baseten_key:
            yield TextToSpeechEvent(
                text="My LLM isn't configured — please set the Baseten key in agent variables.",
                voice=VOICE,
            )
            return
        model = context.variables.get("BASETEN_MODEL") or BASETEN_MODEL_DEFAULT

        messages = [
            {"role": "system", "content": MENTOR_SYSTEM_PROMPT},
            *_history(context),
            {
                "role": "user",
                "content": (
                    f"Context from approved docs:\n{context_block}\n\n"
                    f"Intern question: {user_text}"
                ),
            },
        ]

        buffer = ""
        full = ""
        try:
            async for piece in stream_chat(
                api_key=baseten_key,
                model=model,
                messages=messages,
                max_tokens=MAX_TOKENS,
                temperature=TEMPERATURE,
            ):
                buffer += piece
                full += piece
                sentences, buffer = split_sentences(buffer)
                for sentence in sentences:
                    if sentence:
                        yield TextToSpeechEvent(text=sentence, voice=VOICE)

            if buffer.strip():
                yield TextToSpeechEvent(text=buffer.strip(), voice=VOICE)

        except Exception as exc:
            yield _trace("llm_error", {"error": str(exc)})
            yield TextToSpeechEvent(text=ERROR_MESSAGE, voice=VOICE)
            return

        _append_history(context, "user", user_text)
        _append_history(context, "assistant", full.strip())
        return

    if isinstance(event, TimeoutEvent):
        count = event.data.get("count", 0)
        if count >= TIMEOUT_MAX_COUNT:
            yield StopEvent(closing_speech=TIMEOUT_GOODBYE, voice=VOICE)
        elif count % 3 == 0:
            yield TextToSpeechEvent(text=TIMEOUT_MESSAGE, voice=VOICE)
        return

    if isinstance(event, StopEvent):
        yield TextToSpeechEvent(text=GOODBYE_MESSAGE, voice=VOICE)
        return
