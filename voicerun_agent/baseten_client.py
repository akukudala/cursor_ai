"""Async Baseten LLM client (OpenAI-compatible chat completions).

VoiceRun's managed completions proxy doesn't support Baseten, so we call it
directly from the handler. Sentences are streamed back so TTS can start
speaking before the full response is done.

Docs: https://docs.baseten.co/development/model-apis/overview
"""
from typing import AsyncIterator
import json

import aiohttp


BASETEN_URL = "https://inference.baseten.co/v1/chat/completions"


async def stream_chat(
    api_key: str,
    model: str,
    messages: list[dict],
    max_tokens: int = 300,
    temperature: float = 0.3,
) -> AsyncIterator[str]:
    """Stream content tokens from Baseten. Yields text chunks as they arrive."""
    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": True,
    }
    headers = {
        "Authorization": f"Api-Key {api_key}",
        "Content-Type": "application/json",
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(
            BASETEN_URL, headers=headers, json=payload,
            timeout=aiohttp.ClientTimeout(total=60),
        ) as resp:
            resp.raise_for_status()
            async for raw_line in resp.content:
                line = raw_line.decode("utf-8").strip()
                if not line or not line.startswith("data:"):
                    continue
                data_str = line[len("data:"):].strip()
                if data_str == "[DONE]":
                    break
                try:
                    chunk = json.loads(data_str)
                except json.JSONDecodeError:
                    continue
                choices = chunk.get("choices") or []
                if not choices:
                    continue
                delta = choices[0].get("delta") or {}
                piece = delta.get("content")
                if piece:
                    yield piece


def split_sentences(buffer: str) -> tuple[list[str], str]:
    """Pull complete sentences off the front of buffer; return (sentences, remainder)."""
    sentences = []
    remainder = buffer
    for terminator in [". ", "! ", "? ", ".\n", "!\n", "?\n"]:
        while terminator in remainder:
            head, _, tail = remainder.partition(terminator)
            sentences.append((head + terminator).strip())
            remainder = tail
    return sentences, remainder
