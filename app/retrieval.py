"""Find the knowledge chunks that best match an alert."""

import psycopg

from app import models
from app.store import SearchResult, keyword_search, vector_search

MODES = ("vector", "hybrid", "rerank")
CANDIDATES = 20
RRF_K = 60


def build_query(alert: str, context: dict[str, list[str]]) -> str:
    """Search with the alert plus the most telling context, not the full log dump."""
    states = [line for line in context.get("pods", []) if "ready=False" in line]
    warnings = [line for line in context.get("events", []) if " Warning " in line]
    errors = [
        line for line in context.get("logs", [])
        if any(word in line.lower() for word in ("error", "fatal", "panic"))
    ]
    return "\n".join([alert, *states[-3:], *warnings[-3:], *errors[-3:]])[:2000]


def fuse(rankings: list[list[SearchResult]]) -> list[SearchResult]:
    """Reciprocal rank fusion: reward chunks that rank high in either list.

    It uses positions, not scores, because the two scores are on different scales.
    """
    scores: dict[int, float] = {}
    results: dict[int, SearchResult] = {}
    for ranking in rankings:
        for rank, result in enumerate(ranking, start=1):
            scores[result.id] = scores.get(result.id, 0) + 1 / (RRF_K + rank)
            results[result.id] = result
    return [results[i] for i in sorted(scores, key=lambda i: (-scores[i], i))]


def best_chunk_per_document(results: list[SearchResult], limit: int) -> list[SearchResult]:
    """Keep each document's best chunk, so one long document cannot fill the top 3."""
    seen: dict[str, SearchResult] = {}
    for result in results:
        seen.setdefault(result.doc_id, result)
    return list(seen.values())[:limit]


def retrieve(
    conn: psycopg.Connection, query: str, mode: str = "vector", limit: int = 5
) -> list[SearchResult]:
    if mode not in MODES:
        raise ValueError(f"unknown retrieval mode {mode!r}, expected one of {MODES}")
    results = vector_search(conn, query, CANDIDATES)
    if mode in ("hybrid", "rerank"):
        results = fuse([results, keyword_search(conn, query, CANDIDATES)])
    if mode == "rerank" and results:
        scores = models.rerank_scores(query, [result.text for result in results])
        order = sorted(range(len(results)), key=lambda i: -scores[i])
        results = [results[i] for i in order]
    return best_chunk_per_document(results, limit)
