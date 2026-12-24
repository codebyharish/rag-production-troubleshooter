import pytest

from app import retrieval
from app.store import SearchResult


def result(number: int, doc: str = "") -> SearchResult:
    return SearchResult(number, doc or f"doc{number}", "title", f"text {number}", {}, 0.0)


def test_fusion_prefers_chunks_found_by_both_searches():
    fused = retrieval.fuse([[result(1), result(2)], [result(3), result(2)]])
    assert fused[0].id == 2
    assert {item.id for item in fused} == {1, 2, 3}


def test_one_document_appears_once():
    found = retrieval.best_chunk_per_document([result(1, "a"), result(2, "a"), result(3, "b")], 3)
    assert [item.id for item in found] == [1, 3]


def test_query_keeps_errors_and_leaves_out_routine_lines():
    query = retrieval.build_query("alert text", {
        "pods": ["pod a ready=True", "pod b ready=False"],
        "events": ["now Normal Pulled", "now Warning BackOff"],
        "logs": ["INFO fine", "ERROR broken"],
    })
    assert query.splitlines() == ["alert text", "pod b ready=False", "now Warning BackOff",
                                  "ERROR broken"]


def test_rerank_orders_by_score(monkeypatch):
    monkeypatch.setattr(retrieval, "vector_search", lambda *args: [result(1), result(2)])
    monkeypatch.setattr(retrieval, "keyword_search", lambda *args: [])
    monkeypatch.setattr(retrieval.models, "rerank_scores", lambda query, texts: [0.1, 0.9])
    assert [r.id for r in retrieval.retrieve(None, "q", "rerank")] == [2, 1]


def test_unknown_mode_is_an_error():
    with pytest.raises(ValueError, match="mode"):
        retrieval.retrieve(None, "q", "magic")
