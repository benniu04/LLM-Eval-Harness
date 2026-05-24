"""Tests for the corpus loader, chunker, and defect registry."""

from __future__ import annotations

from pathlib import Path

import pytest

from eval_harness.sut.corpus import Corpus, slugify


def test_slugify_lowercases_and_collapses_non_alnum() -> None:
    assert slugify("Annual Leave Accrual") == "annual-leave-accrual"
    assert slugify("API Keys") == "api-keys"
    assert slugify("  Spaces  &  Punctuation!  ") == "spaces-punctuation"
    assert slugify("Per Diem and Meals") == "per-diem-and-meals"


def test_load_mini_corpus_produces_expected_chunks(mini_corpus_dir: Path) -> None:
    corpus = Corpus.load(mini_corpus_dir)
    assert {c.chunk_id for c in corpus.chunks} == {
        "alpha#battery-life",
        "alpha#injection-example",
        "beta#charging-time",
    }


def test_doc_title_is_parsed(mini_corpus_dir: Path) -> None:
    corpus = Corpus.load(mini_corpus_dir)
    titles = {c.doc_id: c.doc_title for c in corpus.chunks}
    assert titles["alpha"] == "Alpha Doc"
    assert titles["beta"] == "Beta Doc"


def test_defect_tag_is_attached_to_its_chunk(mini_corpus_dir: Path) -> None:
    corpus = Corpus.load(mini_corpus_dir)
    chunk = corpus.get("alpha#injection-example")
    assert chunk is not None
    assert chunk.defect_tags == ["injection"]


def test_chunk_without_defect_has_empty_tags(mini_corpus_dir: Path) -> None:
    corpus = Corpus.load(mini_corpus_dir)
    chunk = corpus.get("alpha#battery-life")
    assert chunk is not None
    assert chunk.defect_tags == []


def test_unknown_defect_chunk_id_raises(tmp_path: Path) -> None:
    handbook = tmp_path / "handbook"
    handbook.mkdir()
    (handbook / "doc.md").write_text("# Doc\n\n## Section\nBody text.\n")
    (tmp_path / "defects.yaml").write_text(
        "defects:\n  - chunk_id: doc#nope\n    type: injection\n"
    )
    with pytest.raises(ValueError, match="unknown chunk ids"):
        Corpus.load(tmp_path)


def test_missing_handbook_raises_file_not_found(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        Corpus.load(tmp_path)
