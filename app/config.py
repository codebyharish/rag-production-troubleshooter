"""Settings, read from environment variables or a local .env file."""

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).parent.parent


def load_env_file(path: Path = ROOT / ".env") -> None:
    """Load KEY=value lines. Variables that are already set win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        name, separator, value = line.partition("=")
        if separator and not name.lstrip().startswith("#") and value.strip():
            os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


@dataclass(frozen=True)
class Settings:
    database_url: str
    model: str
    retrieval_mode: str


def load_settings() -> Settings:
    load_env_file()
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is not set. Copy .env.example to .env and fill it in.")
    return Settings(
        database_url=database_url,
        model=os.environ.get("LLM_MODEL", "claude-opus-5-6"),
        retrieval_mode=os.environ.get("RETRIEVAL_MODE", "vector"),
    )
