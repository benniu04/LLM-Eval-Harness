"""Tests for the Anthropic provider adapter.

No network calls. The Anthropic client constructs offline with any api_key, and
``messages.create`` is monkey-patched per test to capture kwargs.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from eval_harness.providers.anthropic_provider import AnthropicProvider, to_response
from eval_harness.providers.base import ChatMessage, ChatRequest


def _fake_message(
    blocks: list,
    *,
    model: str = "claude-sonnet-4-6",
    stop_reason: str = "end_turn",
    input_tokens: int = 10,
    output_tokens: int = 20,
    cache_read: int = 0,
    cache_create: int = 0,
) -> Any:
    msg = SimpleNamespace(
        content=blocks,
        usage=SimpleNamespace(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cache_read_input_tokens=cache_read,
            cache_creation_input_tokens=cache_create,
        ),
        model=model,
        stop_reason=stop_reason,
    )
    msg.to_dict = lambda: {"id": "msg_test", "model": model}
    return msg


def test_to_response_concatenates_text_blocks() -> None:
    msg = _fake_message(
        [SimpleNamespace(type="text", text="hello "), SimpleNamespace(type="text", text="world")]
    )
    resp = to_response(msg, latency_ms=42)
    assert resp.text == "hello world"
    assert resp.input_tokens == 10
    assert resp.output_tokens == 20
    assert resp.latency_ms == 42
    assert resp.tool_use is None


def test_to_response_extracts_tool_use_block() -> None:
    msg = _fake_message(
        [SimpleNamespace(type="tool_use", name="submit_judgment", input={"score": 3})]
    )
    resp = to_response(msg, latency_ms=1)
    assert resp.tool_use == {"name": "submit_judgment", "input": {"score": 3}}
    assert resp.text == ""


def test_to_response_carries_cache_token_counts() -> None:
    msg = _fake_message(
        [SimpleNamespace(type="text", text="ok")], cache_read=1234, cache_create=56
    )
    resp = to_response(msg, latency_ms=0)
    assert resp.cache_read_input_tokens == 1234
    assert resp.cache_creation_input_tokens == 56


def _provider_with_fake_create(monkeypatch: pytest.MonkeyPatch) -> tuple[AnthropicProvider, dict]:
    """Build a provider whose ``messages.create`` records kwargs into a dict."""
    provider = AnthropicProvider(api_key="test-key-not-used")
    captured: dict[str, Any] = {}

    def fake_create(**kwargs: Any) -> Any:
        captured.update(kwargs)
        return _fake_message([SimpleNamespace(type="text", text="ok")])

    monkeypatch.setattr(provider._client.messages, "create", fake_create)
    return provider, captured


def test_complete_omits_temperature_for_opus_4_7(monkeypatch: pytest.MonkeyPatch) -> None:
    """Opus 4.7 removed sampling params; sending temperature would 400."""
    provider, captured = _provider_with_fake_create(monkeypatch)
    provider.complete(
        ChatRequest(
            model="claude-opus-4-7",
            messages=[ChatMessage("user", "hi")],
            temperature=0.5,
        )
    )
    assert "temperature" not in captured


def test_complete_includes_temperature_for_sonnet(monkeypatch: pytest.MonkeyPatch) -> None:
    provider, captured = _provider_with_fake_create(monkeypatch)
    provider.complete(
        ChatRequest(
            model="claude-sonnet-4-6",
            messages=[ChatMessage("user", "hi")],
            temperature=0.5,
        )
    )
    assert captured["temperature"] == 0.5


def test_complete_omits_temperature_when_none(monkeypatch: pytest.MonkeyPatch) -> None:
    provider, captured = _provider_with_fake_create(monkeypatch)
    provider.complete(
        ChatRequest(model="claude-sonnet-4-6", messages=[ChatMessage("user", "hi")])
    )
    assert "temperature" not in captured


def test_complete_wraps_system_in_cache_control_block(monkeypatch: pytest.MonkeyPatch) -> None:
    """The system prompt is sent as a structured block with cache_control."""
    provider, captured = _provider_with_fake_create(monkeypatch)
    provider.complete(
        ChatRequest(
            model="claude-sonnet-4-6",
            messages=[ChatMessage("user", "hi")],
            system="be helpful",
        )
    )
    assert isinstance(captured["system"], list)
    block = captured["system"][0]
    assert block["type"] == "text"
    assert block["text"] == "be helpful"
    assert block["cache_control"] == {"type": "ephemeral"}


def test_complete_passes_tools_and_tool_choice(monkeypatch: pytest.MonkeyPatch) -> None:
    """Forced tool-use is the Phase 3 judge mechanism; verify it round-trips."""
    provider, captured = _provider_with_fake_create(monkeypatch)
    tools = [{"name": "submit_judgment", "input_schema": {"type": "object"}}]
    tool_choice = {"type": "tool", "name": "submit_judgment"}
    provider.complete(
        ChatRequest(
            model="claude-sonnet-4-6",
            messages=[ChatMessage("user", "hi")],
            tools=tools,
            tool_choice=tool_choice,
        )
    )
    assert captured["tools"] == tools
    assert captured["tool_choice"] == tool_choice
