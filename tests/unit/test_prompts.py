"""Tests for the RAG prompt registry."""

from __future__ import annotations

import pytest

from eval_harness.sut.prompts.registry import available_prompts, load_prompt


def test_available_prompts_includes_v1_and_v2() -> None:
    ids = available_prompts()
    assert "rag_v1" in ids
    assert "rag_v2" in ids


def test_load_rag_v1_and_v2_have_distinct_hashes() -> None:
    v1 = load_prompt("rag_v1")
    v2 = load_prompt("rag_v2")
    assert v1.id == "rag_v1"
    assert v2.id == "rag_v2"
    assert v1.prompt_hash != v2.prompt_hash
    assert len(v1.prompt_hash) == 16


def test_render_user_substitutes_context_and_question() -> None:
    rendered = load_prompt("rag_v2").render_user(context="CTX-BODY", question="What is X?")
    assert "CTX-BODY" in rendered
    assert "What is X?" in rendered


def test_rag_v2_system_mentions_not_in_context() -> None:
    """rag_v2 must explicitly instruct NOT_IN_CONTEXT refusal."""
    assert "NOT_IN_CONTEXT" in load_prompt("rag_v2").system


def test_rag_v1_does_not_mention_not_in_context() -> None:
    """rag_v1 is deliberately naive -- no refusal instruction."""
    assert "NOT_IN_CONTEXT" not in load_prompt("rag_v1").system


def test_unknown_prompt_raises() -> None:
    with pytest.raises(FileNotFoundError):
        load_prompt("does-not-exist")
