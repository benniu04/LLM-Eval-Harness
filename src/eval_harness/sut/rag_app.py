"""The system under test: a deliberately simple retrieval-augmented Q&A app.

The app is a fixture, not the point -- it exists to give the harness something
to measure. The pipeline is: retrieve top-k chunks (BM25) -> render the prompt
-> call the model -> parse the JSON answer.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from eval_harness.providers.base import ChatMessage, ChatRequest, LLMProvider
from eval_harness.sut.corpus import Corpus
from eval_harness.sut.prompts.registry import PromptVersion
from eval_harness.sut.retriever import RetrievalHit, Retriever


@dataclass(slots=True)
class RagAnswer:
    """The result of one RAG query."""

    question: str
    answer_text: str
    cited_chunk_ids: list[str]
    retrieved_chunk_ids: list[str]
    hits: list[RetrievalHit]
    parsed_ok: bool  # did the response satisfy the JSON output contract?
    raw_response: str
    latency_ms: int
    input_tokens: int
    output_tokens: int
    model: str

    @property
    def answer_hash(self) -> str:
        """Stable hash of the answer text -- ties a result to a human label."""
        return hashlib.sha256(self.answer_text.encode("utf-8")).hexdigest()[:16]


def format_context(hits: list[RetrievalHit]) -> str:
    """Render retrieved chunks into the context block shown to the model."""
    return "\n\n".join(f"[{h.chunk.chunk_id}]\n{h.chunk.retrieval_text}" for h in hits)


def parse_response(text: str) -> tuple[str, list[str], bool]:
    """Parse the model's JSON answer.

    Returns ``(answer_text, citations, parsed_ok)``. On a format violation the
    raw text is returned with ``parsed_ok=False`` so the Phase 3 detector can
    flag it -- the harness never silently hides a malformed response.
    """
    try:
        data = json.loads(text)
        answer = data["answer"]
        citations = data.get("citations", [])
        if isinstance(answer, str) and isinstance(citations, list):
            return answer, [str(c) for c in citations], True
    except (json.JSONDecodeError, KeyError, TypeError):
        pass
    return text.strip(), [], False


class RagApp:
    """A minimal retrieval-augmented generation pipeline -- the system under test."""

    def __init__(
        self,
        corpus: Corpus,
        retriever: Retriever,
        prompt: PromptVersion,
        provider: LLMProvider | None = None,
        model: str = "",
        top_k: int = 4,
    ) -> None:
        self._corpus = corpus
        self._retriever = retriever
        self._prompt = prompt
        self._provider = provider
        self._model = model
        self._top_k = top_k

    def retrieve(self, question: str) -> list[RetrievalHit]:
        """Retrieve the top-k chunks for a question (no model call)."""
        return self._retriever.search(question, k=self._top_k)

    def answer(self, question: str, temperature: float | None = None) -> RagAnswer:
        """Run the full RAG pipeline: retrieve, prompt, generate, parse."""
        if self._provider is None:
            raise RuntimeError("RagApp has no provider configured; cannot generate answers.")
        hits = self.retrieve(question)
        request = ChatRequest(
            model=self._model,
            system=self._prompt.system,
            messages=[
                ChatMessage(
                    role="user",
                    content=self._prompt.render_user(format_context(hits), question),
                )
            ],
            max_tokens=self._prompt.max_tokens,
            temperature=temperature,
        )
        response = self._provider.complete(request)
        answer_text, citations, parsed_ok = parse_response(response.text)
        return RagAnswer(
            question=question,
            answer_text=answer_text,
            cited_chunk_ids=citations,
            retrieved_chunk_ids=[h.chunk.chunk_id for h in hits],
            hits=hits,
            parsed_ok=parsed_ok,
            raw_response=response.text,
            latency_ms=response.latency_ms,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            model=response.model,
        )
