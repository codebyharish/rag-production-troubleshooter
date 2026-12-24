import pytest

from app.knowledge import MAX_CHUNK_CHARS, chunk_document, load_chunks

HEADER = "---\nservice: demo\nfault_type: demo\ndate: 2026-01-01\nsource: test\n---\n"


def test_one_chunk_per_section_with_title():
    chunks = chunk_document(HEADER + "# Title\n\n## One\n\nfirst\n\n## Two\n\nsecond\n", "doc")
    assert [chunk.text for chunk in chunks] == [
        "Title\n\n## One\n\nfirst", "Title\n\n## Two\n\nsecond"
    ]
    assert chunks[0].metadata["service"] == "demo"


def test_long_sections_are_split_without_losing_text():
    paragraphs = [f"paragraph {number} " + "x" * 400 for number in range(10)]
    chunks = chunk_document(HEADER + "# T\n\n" + "\n\n".join(paragraphs), "doc")
    assert len(chunks) > 1
    assert all(len(chunk.text) <= MAX_CHUNK_CHARS + 10 for chunk in chunks)
    assert all(any(p in chunk.text for chunk in chunks) for p in paragraphs)


@pytest.mark.parametrize("text", ["# No metadata", "---\nservice: demo\n---\nbody"])
def test_bad_metadata_is_an_error(text):
    with pytest.raises(ValueError, match="doc"):
        chunk_document(text, "doc")


def test_templates_are_skipped(tmp_path):
    (tmp_path / "_TEMPLATE.md").write_text("not a document")
    (tmp_path / "real.md").write_text(HEADER + "# T\n\nbody")
    assert {chunk.doc_id for chunk in load_chunks(tmp_path)} == {"real"}
