"""``evalharness`` command-line interface.

Phase 0 ships a working ``init-db`` plus stubs for every later-phase command, so
the full command surface and ``--help`` are meaningful from day one. Each stub
names the phase that will implement it.
"""

from __future__ import annotations

from typing import Annotated

import typer
from rich.console import Console

from eval_harness import __version__
from eval_harness.config import get_settings
from eval_harness.storage import db

app = typer.Typer(
    name="evalharness",
    help="LLM evaluation and reliability harness.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()


def _stub(command: str, phase: int) -> None:
    """Report that a command is not implemented yet, then exit non-zero."""
    console.print(
        f"[yellow]`{command}` is not implemented yet — arriving in Phase {phase}.[/yellow]"
    )
    raise typer.Exit(code=1)


@app.command()
def version() -> None:
    """Print the harness version."""
    console.print(f"eval-harness {__version__}")


@app.command("init-db")
def init_db_cmd() -> None:
    """Create the SQLite database and schema."""
    settings = get_settings()
    path = db.init_db(settings.db_path)
    console.print(
        f"[green]Initialised database[/green] at [bold]{path}[/bold] "
        f"(schema v{db.SCHEMA_VERSION})."
    )


@app.command("build-corpus")
def build_corpus_cmd() -> None:
    """Validate the synthetic corpus and build the retrieval index."""
    _stub("build-corpus", phase=1)


@app.command()
def ask(question: Annotated[str, typer.Argument(help="A question for the RAG app.")]) -> None:
    """Ask the system under test a single question (debug the RAG app)."""
    _stub("ask", phase=1)


@app.command()
def run() -> None:
    """Execute an evaluation run over a dataset."""
    _stub("run", phase=3)


@app.command()
def compare(
    run_a: Annotated[str, typer.Argument(help="Baseline run id.")],
    run_b: Annotated[str, typer.Argument(help="Candidate run id.")],
) -> None:
    """Diff two runs and report regressions."""
    _stub("compare", phase=3)


@app.command("list-runs")
def list_runs_cmd() -> None:
    """List the run history."""
    _stub("list-runs", phase=3)


@app.command("validate-judge")
def validate_judge_cmd() -> None:
    """Validate the LLM-as-judge against the human-labeled seed set."""
    _stub("validate-judge", phase=4)


@app.command()
def label() -> None:
    """Interactively collect human ground-truth labels."""
    _stub("label", phase=4)


@app.command()
def record() -> None:
    """Run in record mode to (re)build the replay cassettes."""
    _stub("record", phase=2)


@app.command()
def serve() -> None:
    """Launch the Streamlit dashboard."""
    _stub("serve", phase=6)


@app.command()
def export(run_id: Annotated[str, typer.Argument(help="Run id to export.")]) -> None:
    """Export a run to JSON for sharing."""
    _stub("export", phase=3)


def main() -> None:
    """Console-script entry point (see ``[project.scripts]`` in pyproject.toml)."""
    app()


if __name__ == "__main__":
    main()
