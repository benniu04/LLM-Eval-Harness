"""Versioned, content-hashed RAG prompt templates.

Each prompt version is a YAML file in this directory. The ``prompt_hash`` is a
hash of the file's raw bytes, so any edit produces a new, separately comparable
artifact -- runs pin to the hash, not just the id.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

_PROMPTS_DIR = Path(__file__).parent


@dataclass(frozen=True, slots=True)
class PromptVersion:
    """A loaded, content-hashed RAG prompt template."""

    id: str
    description: str
    system: str
    user_template: str
    max_tokens: int
    output_contract: dict[str, Any]
    prompt_hash: str

    def render_user(self, context: str, question: str) -> str:
        """Fill the user template with retrieved context and the question."""
        return self.user_template.format(context=context, question=question)


def load_prompt(prompt_id: str) -> PromptVersion:
    """Load a prompt version by id from ``sut/prompts/<id>.yaml``."""
    path = _PROMPTS_DIR / f"{prompt_id}.yaml"
    if not path.exists():
        raise FileNotFoundError(
            f"No prompt template '{prompt_id}'. Available: {available_prompts()}"
        )
    raw = path.read_text(encoding="utf-8")
    data = yaml.safe_load(raw)
    return PromptVersion(
        id=data["id"],
        description=data.get("description", ""),
        system=data["system"],
        user_template=data["user_template"],
        max_tokens=int(data.get("max_tokens", 1024)),
        output_contract=data.get("output_contract", {}),
        prompt_hash=hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16],
    )


def available_prompts() -> list[str]:
    """List the prompt ids shipped in ``sut/prompts/``."""
    return sorted(p.stem for p in _PROMPTS_DIR.glob("*.yaml"))
