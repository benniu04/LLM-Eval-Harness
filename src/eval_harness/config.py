"""Runtime configuration for the eval harness.

All settings are overridable via ``EVALHARNESS_``-prefixed environment variables,
e.g. ``EVALHARNESS_CACHE_MODE=replay`` or ``EVALHARNESS_DATA_DIR=/tmp/run``.
"""

from __future__ import annotations

import enum
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class CacheMode(enum.StrEnum):
    """How provider calls are serviced. See ``providers/cache.py`` (Phase 2)."""

    LIVE = "live"  # always call the API, no caching
    RECORD = "record"  # call the API and persist responses to cassettes
    REPLAY = "replay"  # never call the API; read from cassettes only


# Anthropic model IDs. Verify against current Anthropic docs in Phase 1 before
# relying on these — model availability and the exact ID strings can change.
DEFAULT_SUT_MODEL = "claude-sonnet-4-6"
DEFAULT_JUDGE_MODEL = "claude-sonnet-4-6"
SUPPORTED_SUT_MODELS: tuple[str, ...] = (
    "claude-opus-4-7",
    "claude-sonnet-4-6",
    "claude-haiku-4-5",
)

# Opus 4.7 removed the sampling parameters: passing temperature/top_p/top_k
# returns HTTP 400. The provider omits temperature for these models.
MODELS_WITHOUT_TEMPERATURE: frozenset[str] = frozenset({"claude-opus-4-7"})


def model_accepts_temperature(model: str) -> bool:
    """Whether ``temperature`` can be sent to ``model`` without a 400 error."""
    return model not in MODELS_WITHOUT_TEMPERATURE


class Settings(BaseSettings):
    """Harness-wide settings, populated from the environment.

    Derived filesystem paths hang off :attr:`data_dir` so a single override
    relocates the whole harness workspace.
    """

    model_config = SettingsConfigDict(env_prefix="EVALHARNESS_", extra="ignore")

    data_dir: Path = Field(
        default=Path("data"), description="Root of all harness data (relative to CWD)."
    )
    cache_mode: CacheMode = Field(
        default=CacheMode.REPLAY, description="Provider call mode: live | record | replay."
    )
    sut_model: str = Field(
        default=DEFAULT_SUT_MODEL, description="Default model for the system under test."
    )
    judge_model: str = Field(
        default=DEFAULT_JUDGE_MODEL, description="Default model for the LLM-as-judge."
    )

    @property
    def db_path(self) -> Path:
        """Path to the SQLite database."""
        return self.data_dir / "harness.db"

    @property
    def corpus_dir(self) -> Path:
        """Directory holding the synthetic RAG corpus and its manifest."""
        return self.data_dir / "corpus"

    @property
    def datasets_dir(self) -> Path:
        """Directory holding eval datasets (e.g. ``seed_v1.yaml``)."""
        return self.data_dir / "datasets"

    @property
    def cache_dir(self) -> Path:
        """Directory holding record-replay cassettes."""
        return self.data_dir / "cache" / "replay"


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings singleton."""
    return Settings()
