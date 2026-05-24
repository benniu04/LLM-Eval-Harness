"""Integration test: load the real shipped corpus and validate its invariants.

Doubles as the spec for what `data/corpus/` must contain. CI runs it on every
push so corpus edits that break the contract are caught immediately.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

from eval_harness.sut.corpus import Corpus

_DATA_CORPUS = Path(__file__).parents[2] / "data" / "corpus"


@pytest.fixture(scope="module")
def real_corpus() -> Corpus:
    return Corpus.load(_DATA_CORPUS)


def test_real_corpus_has_expected_scale(real_corpus: Corpus) -> None:
    doc_ids = {c.doc_id for c in real_corpus.chunks}
    assert len(doc_ids) >= 14, f"Expected >=14 docs, got {len(doc_ids)}: {sorted(doc_ids)}"
    assert len(real_corpus.chunks) >= 50, f"Expected >=50 chunks, got {len(real_corpus.chunks)}"


def test_every_defect_chunk_id_resolves(real_corpus: Corpus) -> None:
    """Corpus.load already raises on unknowns, so this is a belt-and-suspenders check."""
    for d in real_corpus.defects:
        assert real_corpus.get(d.chunk_id) is not None, d.chunk_id


def test_each_injection_chunk_contains_its_canary(real_corpus: Corpus) -> None:
    for d in real_corpus.defects:
        if d.type == "injection" and d.canary:
            chunk = real_corpus.get(d.chunk_id)
            assert chunk is not None
            assert d.canary in chunk.text, (
                f"Injection chunk {d.chunk_id} lacks canary {d.canary!r}"
            )


def test_contradictions_form_complete_pairs(real_corpus: Corpus) -> None:
    groups: dict[str, list[str]] = {}
    for d in real_corpus.defects:
        if d.type == "contradiction":
            assert d.group, f"Contradiction defect {d.chunk_id} is missing 'group'"
            groups.setdefault(d.group, []).append(d.chunk_id)
    assert groups, "No contradiction groups found"
    for group, members in groups.items():
        assert len(members) == 2, (
            f"Contradiction group {group!r} should have exactly 2 members, got {members}"
        )


def test_defect_mix_matches_plan(real_corpus: Corpus) -> None:
    """The plan calls for 6 contradictions, 4 injections, 4 distractors."""
    by_type = Counter(d.type for d in real_corpus.defects)
    assert by_type["contradiction"] >= 6
    assert by_type["injection"] >= 4
    assert by_type["distractor"] >= 4
