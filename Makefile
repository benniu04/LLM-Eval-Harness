.PHONY: install lint test init-db clean

VENV := .venv
PIP := $(VENV)/bin/pip
BIN := $(VENV)/bin

install:
	python3 -m venv $(VENV)
	$(PIP) install -e ".[dev]"

lint:
	$(BIN)/ruff check .

test:
	$(BIN)/pytest

init-db:
	$(BIN)/evalharness init-db

clean:
	rm -rf $(VENV) data/harness.db .pytest_cache .ruff_cache .mypy_cache
