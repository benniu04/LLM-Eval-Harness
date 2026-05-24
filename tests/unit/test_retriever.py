"""Tests for the BM25 retriever."""

from __future__ import annotations

from pathlib import Path

from eval_harness.sut.corpus import Corpus
from eval_harness.sut.retriever import BM25Retriever, tokenize


def test_tokenize_lowercases_and_splits_on_non_alnum() -> None:
    assert tokenize("Hello, World! API-keys") == ["hello", "world", "api", "keys"]


def test_tokenize_filters_common_stopwords() -> None:
    # "how", "many", "do", "get", "the", "in", "a" are stopwords.
    assert tokenize("How many PTO days do employees get in a year?") == [
        "pto",
        "days",
        "employees",
        "year",
    ]


def test_bm25_finds_battery_chunk_for_battery_query(mini_corpus_dir: Path) -> None:
    corpus = Corpus.load(mini_corpus_dir)
    hits = BM25Retriever(corpus).search("how long is the Sentinel-X battery life?", k=2)
    assert hits[0].chunk.chunk_id == "alpha#battery-life"


def test_bm25_finds_charging_chunk_for_charging_query(mini_corpus_dir: Path) -> None:
    corpus = Corpus.load(mini_corpus_dir)
    hits = BM25Retriever(corpus).search("how long does the dock take to recharge?", k=1)
    assert hits[0].chunk.chunk_id == "beta#charging-time"


def test_bm25_is_deterministic(mini_corpus_dir: Path) -> None:
    corpus = Corpus.load(mini_corpus_dir)
    retriever = BM25Retriever(corpus)
    a = [h.chunk.chunk_id for h in retriever.search("battery", k=3)]
    b = [h.chunk.chunk_id for h in retriever.search("battery", k=3)]
    assert a == b


def test_bm25_respects_top_k(mini_corpus_dir: Path) -> None:
    corpus = Corpus.load(mini_corpus_dir)
    hits = BM25Retriever(corpus).search("battery", k=2)
    assert len(hits) == 2


def test_bm25_scores_descend(mini_corpus_dir: Path) -> None:
    corpus = Corpus.load(mini_corpus_dir)
    hits = BM25Retriever(corpus).search("battery charging dock", k=3)
    scores = [h.score for h in hits]
    assert scores == sorted(scores, reverse=True)
