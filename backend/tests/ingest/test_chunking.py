from ingest.chunking import chunk_text


def test_chunk_text_returns_empty_for_blank_input():
    assert chunk_text("   ") == []


def test_chunk_text_returns_single_chunk_when_short():
    text = "hello world"
    assert chunk_text(text, chunk_size=100, overlap=10) == [text]


def test_chunk_text_splits_with_overlap():
    text = "a" * 100
    chunks = chunk_text(text, chunk_size=40, overlap=10)
    assert len(chunks) == 3
    assert all(len(chunk) == 40 for chunk in chunks)
