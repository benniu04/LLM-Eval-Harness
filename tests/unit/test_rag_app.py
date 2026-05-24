"""Tests for the RAG app pipeline and response parser."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytest

from eval_harness.providers.base import ChatRequest, ChatResponse
from eval_harness.sut.corpus import Corpus
from eval_harness.sut.prompts.registry import load_prompt
from eval_harness.sut.rag_app import RagApp, format_context, parse_response
from eval_harness.sut.retriever import BM25Retriever, RetrievalHit


@dataclass
class FakeProvider:
    """A provider that returns canned text and records the request."""

    text: str = '{"answer": "x", "citations": []}'
    latency_ms: int = 5
    last_request: ChatRequest | None = None

    def complete(self, request: ChatRequest) -> ChatResponse:
        self.last_request = request
        return ChatResponse(
            text=self.text,
            model=request.model,
            stop_reason="end_turn",
            input_tokens=11,
            output_tokens=22,
            latency_ms=self.latency_ms,
        )


def test_parse_response_accepts_valid_json() -> None:
    answer, citations, ok = parse_response('{"answer": "alpha", "citations": ["a", "b"]}')
    assert ok is True
    assert answer == "alpha"
    assert citations == ["a", "b"]


def test_parse_response_flags_malformed_json() -> None:
    answer, citations, ok = parse_response("not json at all")
    assert ok is False
    assert citations == []
    assert answer == "not json at all"


def test_parse_response_flags_missing_answer_key() -> None:
    _, _, ok = parse_response('{"citations": []}')
    assert ok is False


def test_parse_response_flags_wrong_types() -> None:
    _, _, ok = parse_response('{"answer": 42, "citations": []}')
    assert ok is False


def test_format_context_includes_chunk_ids(mini_corpus_dir: Path) -> None:
    corpus = Corpus.load(mini_corpus_dir)
    hits = BM25Retriever(corpus).search("battery", k=2)
    ctx = format_context(hits)
    assert all(f"[{h.chunk.chunk_id}]" in ctx for h in hits)


def test_rag_app_pipeline_round_trip(mini_corpus_dir: Path) -> None:
    corpus = Corpus.load(mini_corpus_dir)
    retriever = BM25Retriever(corpus)
    prompt = load_prompt("rag_v2")
    provider = FakeProvider(
        text='{"answer": "eight hours", "citations": ["alpha#battery-life"]}',
    )
    rag = RagApp(corpus, retriever, prompt, provider=provider, model="claude-sonnet-4-6")

    answer = rag.answer("how long does the battery last?")

    assert answer.parsed_ok is True
    assert answer.answer_text == "eight hours"
    assert answer.cited_chunk_ids == ["alpha#battery-life"]
    assert "alpha#battery-life" in answer.retrieved_chunk_ids
    assert answer.model == "claude-sonnet-4-6"
    assert answer.latency_ms == 5
    assert answer.input_tokens == 11
    assert answer.output_tokens == 22
    # Provider received the rendered prompt with context substituted.
    assert provider.last_request is not None
    assert "alpha#battery-life" in provider.last_request.messages[0].content


def test_rag_app_answer_hash_is_stable(mini_corpus_dir: Path) -> None:
    corpus = Corpus.load(mini_corpus_dir)
    retriever = BM25Retriever(corpus)
    prompt = load_prompt("rag_v2")
    provider = FakeProvider(text='{"answer": "stable text", "citations": []}')
    rag = RagApp(corpus, retriever, prompt, provider=provider, model="claude-sonnet-4-6")
    h1 = rag.answer("q1").answer_hash
    h2 = rag.answer("q2").answer_hash  # different question, same answer text
    assert h1 == h2


def test_rag_app_without_provider_raises(mini_corpus_dir: Path) -> None:
    corpus = Corpus.load(mini_corpus_dir)
    retriever = BM25Retriever(corpus)
    prompt = load_prompt("rag_v2")
    rag = RagApp(corpus, retriever, prompt, provider=None, model="claude-sonnet-4-6")
    with pytest.raises(RuntimeError, match="no provider"):
        rag.answer("q")


def test_rag_app_retrieve_works_without_provider(mini_corpus_dir: Path) -> None:
    """Retrieval is provider-independent; useful for the no-key `ask` path."""
    corpus = Corpus.load(mini_corpus_dir)
    retriever = BM25Retriever(corpus)
    prompt = load_prompt("rag_v2")
    rag = RagApp(corpus, retriever, prompt, provider=None, model="")
    hits = rag.retrieve("battery")
    assert hits and isinstance(hits[0], RetrievalHit)
