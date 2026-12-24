"""Runs against a real database, only when TEST_DATABASE_URL is set.

Use a separate, empty database: this test replaces everything in it.
"""

import os

import pytest

from app import store
from app.knowledge import Chunk
from app.retrieval import MODES, retrieve

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL is not set")

METADATA = {"service": "demo", "fault_type": "demo", "date": "2026-01-01", "source": "test"}
TEXTS = {
    "bread": "Bake the bread at a high temperature until the crust is brown.",
    "bicycle": "Pump air into the bicycle tyre and check the inner tube, part ZX81.",
    "garden": "Water the tomato plants early in the morning.",
}


@pytest.fixture(scope="module")
def conn():
    with store.connect(URL) as connection:
        store.replace_chunks(
            connection,
            [Chunk(name, 0, name, text, METADATA) for name, text in TEXTS.items()],
        )
        yield connection


@pytest.mark.parametrize("mode", MODES)
def test_every_mode_finds_the_right_document(conn, mode):
    assert retrieve(conn, "my bike has a flat tyre, low pressure", mode)[0].doc_id == "bicycle"


def test_vector_search_works_without_shared_words(conn):
    assert store.vector_search(conn, "cooking a loaf in the oven", 1)[0].doc_id == "bread"


def test_keyword_search_finds_exact_codes(conn):
    assert [r.doc_id for r in store.keyword_search(conn, "unknown code ZX81", 3)] == ["bicycle"]


@pytest.mark.parametrize("query", ["", "the and of", "'; DROP TABLE chunks; --", "a & | ! ( b"])
def test_keyword_search_survives_odd_input(conn, query):
    store.keyword_search(conn, query, 3)


def test_reindexing_replaces_old_chunks(conn):
    chunk = Chunk("only", 0, "only", "one document", METADATA)
    store.replace_chunks(conn, [chunk])
    assert conn.execute("SELECT count(*) FROM chunks").fetchone() == (1,)
