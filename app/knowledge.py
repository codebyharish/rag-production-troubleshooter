"""Read knowledge documents and split them into chunks for search.

Every document is a Markdown file that starts with a small metadata block:

    ---
    service: payments
    fault_type: example
    date: 2026-01-31
    source: Written by me
    ---
"""

import re
from dataclasses import dataclass
from pathlib import Path

REQUIRED_METADATA = ("service", "fault_type", "date", "source")
MAX_CHUNK_CHARS = 1500


@dataclass(frozen=True)
class Chunk:
    doc_id: str
    position: int
    title: str
    text: str
    metadata: dict[str, str]


def parse_document(text: str, doc_id: str) -> tuple[dict[str, str], str]:
    """Split a file into its metadata and its body."""
    match = re.match(r"---\n(.*?)\n---\n(.*)", text, re.DOTALL)
    if not match:
        raise ValueError(f"{doc_id}: missing metadata block")
    pairs = (line.partition(":") for line in match[1].splitlines() if line.strip())
    metadata = {name.strip(): value.strip() for name, _, value in pairs}
    missing = [name for name in REQUIRED_METADATA if not metadata.get(name)]
    if missing:
        raise ValueError(f"{doc_id}: missing metadata: {', '.join(missing)}")
    return metadata, match[2].strip()


def split_long(text: str) -> list[str]:
    """Pack paragraphs into pieces of at most MAX_CHUNK_CHARS where possible."""
    pieces: list[str] = []
    for paragraph in re.split(r"\n\s*\n", text):
        if pieces and len(pieces[-1]) + len(paragraph) + 2 <= MAX_CHUNK_CHARS:
            pieces[-1] += "\n\n" + paragraph
        else:
            pieces.append(paragraph)
    return pieces


def chunk_document(text: str, doc_id: str) -> list[Chunk]:
    """Make one chunk per "## " section, each starting with the document title."""
    metadata, body = parse_document(text, doc_id)
    title_match = re.search(r"^# (.+)$", body, re.MULTILINE)
    title = title_match[1].strip() if title_match else doc_id
    body = re.sub(r"^# .+$", "", body, count=1, flags=re.MULTILINE)
    sections = [part.strip() for part in re.split(r"^(?=## )", body, flags=re.MULTILINE)]
    pieces = [piece for section in sections if section for piece in split_long(section)]
    return [
        Chunk(doc_id, position, title, f"{title}\n\n{piece}", metadata)
        for position, piece in enumerate(pieces)
    ]


def load_chunks(folder: Path) -> list[Chunk]:
    """Load every document. Files starting with "_" are templates and are skipped."""
    paths = sorted(p for p in folder.rglob("*.md") if not p.name.startswith("_"))
    return [
        chunk
        for path in paths
        for chunk in chunk_document(
            path.read_text(encoding="utf-8"), path.relative_to(folder).with_suffix("").as_posix()
        )
    ]
