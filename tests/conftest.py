"""Shared pytest fixtures for the eval-harness test suite."""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture
def fixtures_dir() -> Path:
    """Root directory for static test fixtures."""
    return Path(__file__).parent / "fixtures"


@pytest.fixture
def mini_corpus_dir(fixtures_dir: Path) -> Path:
    """A tiny 3-chunk corpus used by corpus/retriever/rag_app tests."""
    return fixtures_dir / "mini_corpus"
