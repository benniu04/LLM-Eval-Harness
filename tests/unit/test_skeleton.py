"""Phase 0 skeleton smoke tests: package imports, config, and DB initialisation."""

from __future__ import annotations

from pathlib import Path

from eval_harness import __version__
from eval_harness.config import CacheMode, Settings
from eval_harness.storage import db

EXPECTED_TABLES = {
    "datasets",
    "eval_items",
    "human_labels",
    "runs",
    "item_results",
    "judge_scores",
    "detector_results",
    "run_metrics",
}


def test_version_is_set() -> None:
    assert __version__


def test_settings_derive_paths_from_data_dir() -> None:
    settings = Settings(data_dir=Path("/tmp/harness"))
    assert settings.db_path == Path("/tmp/harness/harness.db")
    assert settings.corpus_dir == Path("/tmp/harness/corpus")
    assert settings.cache_dir == Path("/tmp/harness/cache/replay")
    assert settings.cache_mode == CacheMode.REPLAY


def test_init_db_creates_full_schema(tmp_path: Path) -> None:
    db_path = db.init_db(tmp_path / "harness.db")
    assert db_path.exists()
    conn = db.get_connection(db_path)
    try:
        tables = {
            row["name"]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
    finally:
        conn.close()
    assert EXPECTED_TABLES <= tables


def test_init_db_is_idempotent_and_stamps_version(tmp_path: Path) -> None:
    db_path = tmp_path / "harness.db"
    db.init_db(db_path)
    db.init_db(db_path)  # second call must not raise
    assert db.schema_version(db_path) == db.SCHEMA_VERSION
