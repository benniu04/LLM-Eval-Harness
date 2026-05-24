"""Provider-agnostic LLM interface: request/response types and the Protocol.

Phase 1 implements only the Anthropic provider (``anthropic_provider.py``). The
Protocol keeps the door open for other providers without speculative code.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(slots=True)
class ChatMessage:
    """A single conversation turn."""

    role: str  # "user" | "assistant"
    content: str


@dataclass(slots=True)
class ChatRequest:
    """A model-agnostic completion request."""

    model: str
    messages: list[ChatMessage]
    system: str | None = None
    max_tokens: int = 1024
    temperature: float | None = None  # None => omit (required for Opus 4.7)
    tools: list[dict[str, Any]] | None = None
    tool_choice: dict[str, Any] | None = None


@dataclass(slots=True)
class ChatResponse:
    """A normalised completion response."""

    text: str
    model: str
    stop_reason: str | None
    input_tokens: int
    output_tokens: int
    cache_read_input_tokens: int = 0
    cache_creation_input_tokens: int = 0
    tool_use: dict[str, Any] | None = None  # {"name", "input"} from a forced tool call
    raw: dict[str, Any] | None = None  # raw provider payload (for record-replay, Phase 2)
    latency_ms: int = 0


class LLMProvider(Protocol):
    """Anything that can turn a :class:`ChatRequest` into a :class:`ChatResponse`."""

    def complete(self, request: ChatRequest) -> ChatResponse:
        """Execute a single completion."""
        ...
