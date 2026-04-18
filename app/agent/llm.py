"""Baseten LLM client via the OpenAI-compatible Model API.

Docs: https://docs.baseten.co/development/model-apis/overview
Auth header is `Api-Key <key>`, not `Bearer`.
"""
import httpx

from app.agent.guardrails import SYSTEM_PROMPT
from app.config import settings


def _mock_answer(question: str, context: str) -> str:
    preview = context.strip().split("\n", 1)[0][:200]
    if not preview or "no relevant context" in context:
        return (
            "I don't have that in the onboarding handbook yet. "
            "Your team lead or the people ops channel would be the right place to ask."
        )
    return (
        f"Based on the onboarding docs: {preview.rsplit('.', 1)[0]}. "
        "Let me know if you want me to go deeper on any part of that."
    )


def generate(question: str, context: str, history: list[dict] | None = None) -> str:
    history = history or []

    if settings.mock_mode or not settings.baseten_api_key:
        return _mock_answer(question, context)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *history,
        {
            "role": "user",
            "content": f"Context from approved docs:\n{context}\n\nIntern question: {question}",
        },
    ]

    try:
        resp = httpx.post(
            settings.baseten_base_url,
            headers={"Authorization": f"Api-Key {settings.baseten_api_key}"},
            json={
                "model": settings.baseten_model,
                "messages": messages,
                "max_tokens": 300,
                "temperature": 0.3,
            },
            timeout=30.0,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()
    except (httpx.HTTPError, KeyError, IndexError, ValueError):
        return _mock_answer(question, context)
