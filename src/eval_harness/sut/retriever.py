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

# A small, curated English stopword list. Applied uniformly to indexed text and
# queries so BM25's IDF stays consistent. Filtering these dramatically improves
# short natural-language queries, where common function words otherwise inflate
# the score of chunks that happen to contain them ("how many do get" matching
# the 429-handling section, etc.).
_STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "an", "the",
        "is", "are", "was", "were", "be", "been", "being", "am",
        "do", "does", "did", "doing", "done",
        "have", "has", "had", "having",
        "will", "would", "shall", "should", "can", "could", "may", "might", "must",
        "to", "of", "in", "on", "at", "by", "for", "with", "from", "into", "onto",
        "about", "as", "up", "down", "out", "over", "under",
        "if", "or", "and", "but", "than", "then", "so", "not", "no",
        "i", "you", "he", "she", "we", "they", "it",
        "this", "that", "these", "those",
        "my", "your", "his", "her", "our", "their", "its",
        "me", "him", "us", "them",
        "how", "what", "when", "where", "why", "who", "whom", "whose", "which",
        "also", "just", "only", "very", "too",
        "more", "most", "less", "least",
        "all", "any", "some", "each", "every", "many",
        "get", "gets", "got", "getting",
        "here", "there", "now",
    }
)


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokens with common stopwords removed.

    Deterministic and dependency-free. Stopwords are filtered from both the
    corpus index and the query so BM25 scoring stays consistent.
    """
    return [t for t in _TOKEN_RE.findall(text.lower()) if t not in _STOPWORDS]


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
