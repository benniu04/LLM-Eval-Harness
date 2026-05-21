# LLM Evaluation & Reliability Harness

Everyone can build an LLM app. Almost nobody can answer *"is it actually good, and how do
I know when it breaks?"*

This project is the answer: a harness that systematically tests an LLM-powered application
for **correctness**, **consistency**, and **failure modes**, and tracks how those metrics
move across prompt versions, model versions, and time. The system under test is a
deliberately simple RAG Q&A app — a fixture. The harness is the point.

The hardest sub-problem, and the centre of this project: **you cannot trust an automated
evaluator blindly.** A first-class subsystem validates the LLM-as-judge against human
judgment and reports, per slice, whether the judge can be trusted at all.

## Status

Built incrementally, one phase at a time.

- [x] **Phase 0 — Skeleton:** package layout, config, SQLite schema, CLI surface, CI.
- [ ] Phase 1 — System under test (synthetic-corpus RAG app).
- [ ] Phase 2 — Record-replay cache (deterministic, key-free runs).
- [ ] Phase 3 — Evaluation loop (judge scoring, persisted comparable runs).
- [ ] Phase 4 — Human labels + judge validation (the crux).
- [ ] Phases 5–7 (bonus) — consistency metrics, Streamlit dashboard, polish.

## Quickstart

```sh
make install      # create .venv and install the package
make init-db      # create the SQLite database and schema
.venv/bin/evalharness --help
```

## Development

```sh
make lint         # ruff
make test         # pytest
```
