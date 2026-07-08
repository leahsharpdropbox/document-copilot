from ingest.chunking import chunk_text


def test_chunk_text_returns_empty_for_blank_input():
    assert chunk_text("   ") == []


def test_chunk_text_returns_single_chunk_when_short():
    text = "hello world"
    chunks = chunk_text(text, chunk_size=100, overlap=10)
    assert len(chunks) == 1
    assert chunks[0].text == text


def test_chunk_text_splits_with_overlap():
    text = "a" * 100
    chunks = chunk_text(text, chunk_size=40, overlap=10)
    assert len(chunks) == 3
    assert all(len(chunk.text) == 40 for chunk in chunks)


def test_chunk_text_extracts_page_and_section():
    text = "\n".join(
        [
            "PART I",
            "",
            "Item 1. Business",
            "",
            "Company Background",
            "Some filing text here.",
            "",
            "Apple Inc. | 2025 Form 10-K | 1",
        ]
    )
    chunks = chunk_text(text, chunk_size=200, overlap=0)
    assert len(chunks) == 1
    chunk = chunks[0]
    assert chunk.page == 1
    assert chunk.section == "Item 1. Business"


def test_chunk_text_tracks_item_section_without_subsection():
    text = "\n".join(
        [
            "Item 7. Management Discussion",
            "Revenue increased during the year.",
        ]
    )
    chunk = chunk_text(text, chunk_size=500, overlap=0)[0]
    assert chunk.section == "Item 7. Management Discussion"
