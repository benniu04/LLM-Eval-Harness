"""BM25 retrieval over the corpus.

BM25 (``rank-bm25``) is chosen over embeddings deliberately: it is pure-Python,
needs no model download, and is fully deterministic -- which is essential for
the record-replay layer (Phase 2). A ``Retriever`` Protocol leaves room for an
embedding retriever as a later stretch goal.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Protocol

from rank_bm25 import BM25Okapi

from eval_harness.sut.corpus import Chunk, Corpus

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokenisation -- deterministic and dependency-free."""
    return _TOKEN_RE.findall(text.lower())


@dataclass(slots=True)
class RetrievalHit:
    """A retrieved chunk and its BM25 relevance score."""

    chunk: Chunk
    score: float


class Retriever(Protocol):
    """Anything that can rank corpus chunks against a query."""

    def search(self, query: str, k: int = 4) -> list[RetrievalHit]:
        """Return the top-``k`` chunks for ``query``, most relevant first."""
        ...


class BM25Retriever:
    """A deterministic BM25 retriever over a :class:`Corpus`."""

    def __init__(self, corpus: Corpus) -> None:
        self._chunks = corpus.chunks
        self._bm25 = BM25Okapi([tokenize(c.retrieval_text) for c in self._chunks])

    def search(self, query: str, k: int = 4) -> list[RetrievalHit]:
        """Return the top-``k`` chunks by BM25 score (ties broken by corpus order)."""
        scores = self._bm25.get_scores(tokenize(query))
        ranked = sorted(range(len(self._chunks)), key=lambda i: (scores[i], -i), reverse=True)
        return [RetrievalHit(self._chunks[i], float(scores[i])) for i in ranked[:k]]
