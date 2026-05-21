.PHONY: install lint test init-db clean

VENV := .venv
BIN := $(VENV)/bin
# Bare `python3` is ambiguous on machines with multiple Python installs; override
# PYTHON (e.g. `make install PYTHON=python3.13`) to pin a specific interpreter.
PYTHON ?= python3

# Always rebuild from scratch: re-running `venv` over an existing env can corrupt
# it (mixed interpreters -> ensurepip failure). `python -m pip` avoids the pip
# launcher script, which is the part that breaks in a half-built env.
install:
	rm -rf $(VENV)
	$(PYTHON) -m venv $(VENV)
	$(BIN)/python -m pip install --upgrade pip
	$(BIN)/python -m pip install -e ".[dev]"

lint:
	$(BIN)/ruff check .

test:
	$(BIN)/pytest

init-db:
	$(BIN)/evalharness init-db

clean:
	rm -rf $(VENV) data/harness.db .pytest_cache .ruff_cache .mypy_cache
