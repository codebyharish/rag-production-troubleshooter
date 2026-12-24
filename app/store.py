"""Store chunks in PostgreSQL and search them by meaning or by keyword.

Usage: python -m app.store     (reloads everything in knowledge/)
"""

from dataclasses import dataclass

import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector
from psycopg.rows import class_row
from psycopg.types.json import Jsonb

from app import models
from app.config import ROOT, load_settings
from app.knowledge import Chunk, load_chunks

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS chunks (
    id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    doc_id    TEXT NOT NULL,
    position  INTEGER NOT NULL,
    title     TEXT NOT NULL,
    text      TEXT NOT NULL,
    metadata  JSONB NOT NULL,
    embedding vector({models.EMBEDDING_SIZE}) NOT NULL,
    keywords  tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED,
    UNIQUE (doc_id, position)
);
CREATE INDEX IF NOT EXISTS chunks_keywords ON chunks USING gin (keywords);
"""

# "<=>" is pgvector's cosine distance: smaller means closer in meaning.
VECTOR_SEARCH = """
SELECT id, doc_id, title, text, metadata, 1 - (embedding <=> %(vector)s) AS score
FROM chunks ORDER BY embedding <=> %(vector)s, id LIMIT %(limit)s
"""

# plainto_tsquery joins words with AND, which almost never matches a long alert.
# Replacing "&" with "|" means a chunk can match on any of the words.
KEYWORD_SEARCH = """
WITH q AS (
    SELECT replace(plainto_tsquery('english', %(text)s)::text, '&', '|')::tsquery AS query
)
SELECT id, doc_id, title, text, metadata, ts_rank_cd(keywords, query)::float8 AS score
FROM chunks, q WHERE keywords @@ query ORDER BY score DESC, id LIMIT %(limit)s
"""


@dataclass(frozen=True)
class SearchResult:
    id: int
    doc_id: str
    title: str
    text: str
    metadata: dict[str, str]
    score: float


def connect(database_url: str) -> psycopg.Connection:
    conn = psycopg.connect(database_url, connect_timeout=5)
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    conn.commit()
    register_vector(conn)
    return conn


def replace_chunks(conn: psycopg.Connection, chunks: list[Chunk]) -> None:
    """Replace the whole index in one transaction, so searches never see half of it."""
    vectors = models.embed_passages([chunk.text for chunk in chunks])
    with conn.transaction():
        conn.execute(SCHEMA)
        conn.execute("DELETE FROM chunks")
        with conn.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO chunks (doc_id, position, title, text, metadata, embedding) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                [
                    (c.doc_id, c.position, c.title, c.text, Jsonb(c.metadata), Vector(vector))
                    for c, vector in zip(chunks, vectors, strict=True)
                ],
            )


def vector_search(conn: psycopg.Connection, query: str, limit: int) -> list[SearchResult]:
    parameters = {"vector": Vector(models.embed_query(query)), "limit": limit}
    with conn.cursor(row_factory=class_row(SearchResult)) as cursor:
        return cursor.execute(VECTOR_SEARCH, parameters).fetchall()


def keyword_search(conn: psycopg.Connection, query: str, limit: int) -> list[SearchResult]:
    with conn.cursor(row_factory=class_row(SearchResult)) as cursor:
        return cursor.execute(KEYWORD_SEARCH, {"text": query, "limit": limit}).fetchall()


def main() -> None:
    chunks = load_chunks(ROOT / "knowledge")
    if not chunks:
        raise SystemExit("No documents found in knowledge/. Write a runbook first.")
    with connect(load_settings().database_url) as conn:
        replace_chunks(conn, chunks)
    print(f"Indexed {len(chunks)} chunks from {len({c.doc_id for c in chunks})} documents.")


if __name__ == "__main__":
    main()
