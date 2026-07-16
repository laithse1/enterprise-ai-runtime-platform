from app.retrieval.chunking import chunk_text


def test_chunk_text_keeps_short_text_as_single_chunk() -> None:
    assert chunk_text("hello   world", chunk_size=100, overlap=10) == ["hello world"]


def test_chunk_text_splits_long_text() -> None:
    chunks = chunk_text("alpha beta gamma delta epsilon zeta", chunk_size=18, overlap=4)

    assert len(chunks) > 1
    assert all(chunk for chunk in chunks)
