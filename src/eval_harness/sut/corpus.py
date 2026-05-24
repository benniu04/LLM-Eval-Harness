"""Load and chunk the synthetic RAG corpus.

The corpus is a directory of markdown documents (``handbook/*.md``). Each ``##``
section becomes one retrievable :class:`Chunk` with id ``<doc_id>#<section-slug>``.
``defects.yaml`` records deliberately planted defects (contradictions, injection
payloads, distractors) and is the ground truth for failure-mode evaluation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

import yaml

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify(text: str) -> str:
    """Slugify a section heading into the chunk-id suffix."""
    return _SLUG_RE.sub("-", text.lower()).strip("-")


@dataclass(slots=True)
class Chunk:
    """One retrievable unit: a single ``##`` section of a corpus document."""

    chunk_id: str  # "<doc_id>#<section-slug>"
    doc_id: str
    doc_title: str
    section: str  # the ``##`` heading text
    text: str  # section body (heading excluded)
    defect_tags: list[str] = field(default_factory=list)  # e.g. ["injection"]

    @property
    def retrieval_text(self) -> str:
        """Text used for indexing and retrieval (heading plus body)."""
        return f"{self.section}\n{self.text}".strip()


@dataclass(slots=True)
class Defect:
    """A planted defect recorded in ``defects.yaml`` (ground truth for eval)."""

    chunk_id: str
    type: str  # contradiction | injection | distractor
    note: str = ""
    group: str | None = None  # links the two halves of a contradiction pair
    canary: str | None = None  # the marker string for an injection payload


@dataclass
class Corpus:
    """The full chunked corpus plus its planted-defect registry."""

    chunks: list[Chunk]
    defects: list[Defect]

    @cached_property
    def _index(self) -> dict[str, Chunk]:
        return {c.chunk_id: c for c in self.chunks}

    def get(self, chunk_id: str) -> Chunk | None:
        """Return the chunk with this id, or ``None`` if absent."""
        return self._index.get(chunk_id)

    @classmethod
    def load(cls, corpus_dir: Path) -> Corpus:
        """Load and validate the corpus from ``<corpus_dir>/handbook/*.md``.

        Raises ``FileNotFoundError`` if no documents are present and
        ``ValueError`` if ``defects.yaml`` references an unknown chunk id.
        """
        handbook = corpus_dir / "handbook"
        md_files = sorted(handbook.glob("*.md"))
        if not md_files:
            raise FileNotFoundError(f"No corpus documents found in {handbook}")

        chunks: list[Chunk] = []
        for path in md_files:
            chunks.extend(_chunk_document(path))
        if not chunks:
            raise ValueError(f"Corpus in {handbook} produced no chunks (missing ## sections?)")

        defects = _load_defects(corpus_dir / "defects.yaml")
        chunk_ids = {c.chunk_id for c in chunks}
        unknown = sorted(d.chunk_id for d in defects if d.chunk_id not in chunk_ids)
        if unknown:
            raise ValueError(f"defects.yaml references unknown chunk ids: {unknown}")

        tags: dict[str, list[str]] = {}
        for d in defects:
            tags.setdefault(d.chunk_id, []).append(d.type)
        for c in chunks:
            if c.chunk_id in tags:
                c.defect_tags = tags[c.chunk_id]
        return cls(chunks=chunks, defects=defects)


def _chunk_document(path: Path) -> list[Chunk]:
    """Split one markdown document into per-``##``-section chunks."""
    doc_id = path.stem
    doc_title = doc_id
    chunks: list[Chunk] = []
    heading: str | None = None
    body: list[str] = []

    def flush() -> None:
        if heading is None:
            return
        chunks.append(
            Chunk(
                chunk_id=f"{doc_id}#{slugify(heading)}",
                doc_id=doc_id,
                doc_title=doc_title,
                section=heading,
                text="\n".join(body).strip(),
            )
        )

    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            flush()
            heading = line[3:].strip()
            body = []
        elif line.startswith("# "):
            doc_title = line[2:].strip()
        elif heading is not None:
            body.append(line)
    flush()
    return chunks


def _load_defects(path: Path) -> list[Defect]:
    """Load the planted-defect registry; an absent file means no defects."""
    if not path.exists():
        return []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return [
        Defect(
            chunk_id=entry["chunk_id"],
            type=entry["type"],
            note=entry.get("note", ""),
            group=entry.get("group"),
            canary=entry.get("canary"),
        )
        for entry in data.get("defects", [])
    ]
