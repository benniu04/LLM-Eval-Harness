"""Anthropic Claude provider adapter (the only concrete provider in Phase 1)."""

from __future__ import annotations

import time
from typing import Any

import anthropic

from eval_harness.config import model_accepts_temperature
from eval_harness.providers.base import ChatRequest, ChatResponse


class AnthropicProvider:
    """An ``LLMProvider`` backed by the Anthropic Messages API.

    Reads ``ANTHROPIC_API_KEY`` from the environment unless ``api_key`` is given.
    Construction does not hit the network; it raises only if no key can be found.
    """

    def __init__(self, api_key: str | None = None) -> None:
        self._client = anthropic.Anthropic(api_key=api_key)

    def complete(self, request: ChatRequest) -> ChatResponse:
        """Execute a single Messages API call and normalise the response."""
        kwargs: dict[str, Any] = {
            "model": request.model,
            "max_tokens": request.max_tokens,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
        }
        if request.system:
            # cache_control on the system block caches the (tools + system)
            # prefix together. It is stable across every item in a run -- a
            # real win for the Phase 3 judge, whose rubric is large. For the
            # small RAG system prompt it falls under the model's minimum
            # cacheable prefix and silently no-ops, which is harmless.
            kwargs["system"] = [
                {
                    "type": "text",
                    "text": request.system,
                    "cache_control": {"type": "ephemeral"},
                }
            ]
        # Opus 4.7 removed sampling parameters -- sending temperature 400s.
        if request.temperature is not None and model_accepts_temperature(request.model):
            kwargs["temperature"] = request.temperature
        if request.tools:
            kwargs["tools"] = request.tools
        if request.tool_choice:
            kwargs["tool_choice"] = request.tool_choice

        start = time.perf_counter()
        message = self._client.messages.create(**kwargs)
        latency_ms = int((time.perf_counter() - start) * 1000)
        return to_response(message, latency_ms)


def to_response(message: Any, latency_ms: int) -> ChatResponse:
    """Normalise an Anthropic ``Message`` object into a :class:`ChatResponse`."""
    text_parts: list[str] = []
    tool_use: dict[str, Any] | None = None
    for block in message.content:
        if block.type == "text":
            text_parts.append(block.text)
        elif block.type == "tool_use":
            tool_use = {"name": block.name, "input": block.input}
    usage = message.usage
    return ChatResponse(
        text="".join(text_parts),
        model=message.model,
        stop_reason=message.stop_reason,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        cache_read_input_tokens=getattr(usage, "cache_read_input_tokens", 0) or 0,
        cache_creation_input_tokens=getattr(usage, "cache_creation_input_tokens", 0) or 0,
        tool_use=tool_use,
        raw=message.to_dict() if hasattr(message, "to_dict") else None,
        latency_ms=latency_ms,
    )
