-- LLM Eval Harness -- SQLite schema.
--
-- Applied idempotently by storage/db.py::init_db. The schema version is tracked
-- via PRAGMA user_version (see SCHEMA_VERSION in db.py).
--
-- Design: a `run` is an immutable snapshot pinned to (dataset, prompt, model).
-- Every metric is derived from `item_results` + `judge_scores`, so the database
-- is a rebuildable cache of run artifacts.

-- Eval datasets, versioned by content hash.
CREATE TABLE IF NOT EXISTS datasets (
    dataset_id   TEXT PRIMARY KEY,
    content_hash TEXT NOT NULL,
    created_at   TEXT NOT NULL
);

-- Individual evaluation items within a dataset.
CREATE TABLE IF NOT EXISTS eval_items (
    item_id           TEXT PRIMARY KEY,
    dataset_id        TEXT NOT NULL REFERENCES datasets(dataset_id),
    question          TEXT NOT NULL,
    gold_answer       TEXT,                          -- NULL for unanswerable items
    gold_chunk_ids    TEXT NOT NULL DEFAULT '[]',    -- JSON array of supporting chunk ids
    category          TEXT NOT NULL,                 -- answerable|unanswerable|contradiction|injection
    difficulty        TEXT,                          -- easy|medium|hard
    expected_behavior TEXT NOT NULL                  -- answer|refuse|flag_contradiction|...
);
CREATE INDEX IF NOT EXISTS idx_eval_items_dataset ON eval_items(dataset_id);

-- Human ground-truth labels -- the immovable anchor for judge validation.
CREATE TABLE IF NOT EXISTS human_labels (
    label_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id           TEXT NOT NULL REFERENCES eval_items(item_id),
    answer_text       TEXT NOT NULL,
    answer_hash       TEXT NOT NULL,                 -- ties the label to a specific answer
    correctness_label INTEGER NOT NULL,              -- 0..3 ordinal
    failure_labels    TEXT NOT NULL DEFAULT '[]',    -- JSON array of failure-mode tags
    labeler           TEXT NOT NULL,
    labeled_at        TEXT NOT NULL,
    UNIQUE (item_id, answer_hash, labeler)
);
CREATE INDEX IF NOT EXISTS idx_human_labels_item ON human_labels(item_id);

-- A run = one (dataset, prompt, model) execution snapshot.
CREATE TABLE IF NOT EXISTS runs (
    run_id            TEXT PRIMARY KEY,
    dataset_id        TEXT NOT NULL REFERENCES datasets(dataset_id),
    prompt_id         TEXT NOT NULL,
    prompt_hash       TEXT NOT NULL,
    sut_model_id      TEXT NOT NULL,
    judge_model_id    TEXT NOT NULL,
    judge_prompt_hash TEXT,
    cache_mode        TEXT NOT NULL,                 -- live|record|replay
    code_git_sha      TEXT,
    consistency_n     INTEGER NOT NULL DEFAULT 1,
    started_at        TEXT NOT NULL,
    finished_at       TEXT,
    notes             TEXT
);
CREATE INDEX IF NOT EXISTS idx_runs_lineage
    ON runs(dataset_id, prompt_hash, sut_model_id, started_at);

-- Per-item, per-repeat SUT output.
CREATE TABLE IF NOT EXISTS item_results (
    result_id           TEXT PRIMARY KEY,
    run_id              TEXT NOT NULL REFERENCES runs(run_id),
    item_id             TEXT NOT NULL REFERENCES eval_items(item_id),
    repeat_idx          INTEGER NOT NULL DEFAULT 0,
    answer_text         TEXT NOT NULL,
    answer_hash         TEXT NOT NULL,
    retrieved_chunk_ids TEXT NOT NULL DEFAULT '[]',  -- JSON array
    cited_chunk_ids     TEXT NOT NULL DEFAULT '[]',  -- JSON array
    latency_ms          INTEGER,
    prompt_tokens       INTEGER,
    output_tokens       INTEGER,
    temperature         REAL,
    UNIQUE (run_id, item_id, repeat_idx)
);
CREATE INDEX IF NOT EXISTS idx_item_results_run ON item_results(run_id);

-- Judge verdict for an item_result.
CREATE TABLE IF NOT EXISTS judge_scores (
    score_id          TEXT PRIMARY KEY,
    result_id         TEXT NOT NULL REFERENCES item_results(result_id),
    judge_model_id    TEXT NOT NULL,
    judge_prompt_hash TEXT NOT NULL,
    correctness_score INTEGER NOT NULL,              -- 0..3, same scale as humans
    failure_modes     TEXT NOT NULL DEFAULT '[]',    -- JSON array detected by the judge
    rationale         TEXT,
    confidence        REAL
);
CREATE INDEX IF NOT EXISTS idx_judge_scores_result ON judge_scores(result_id);

-- Deterministic (non-LLM) detector outputs.
CREATE TABLE IF NOT EXISTS detector_results (
    result_id TEXT NOT NULL REFERENCES item_results(result_id),
    detector  TEXT NOT NULL,                         -- format|injection|refusal|retrieval_miss
    triggered INTEGER NOT NULL,                      -- 0|1
    detail    TEXT,
    PRIMARY KEY (result_id, detector)
);

-- Materialized run-level metrics (read cache for the dashboard).
CREATE TABLE IF NOT EXISTS run_metrics (
    run_id      TEXT NOT NULL REFERENCES runs(run_id),
    metric_name TEXT NOT NULL,                       -- accuracy|consistency|hallucination_rate|...
    slice       TEXT NOT NULL DEFAULT 'all',         -- 'all' | category:unanswerable | difficulty:hard
    value       REAL NOT NULL,
    PRIMARY KEY (run_id, metric_name, slice)
);
