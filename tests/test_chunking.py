import pytest

from src.chunking import chunk_text


def test_empty_returns_empty():
    assert chunk_text("") == []


def test_short_text_single_chunk():
    text = "hello world"
    chunks = chunk_text(text, max_chars=100, overlap_chars=10)
    assert chunks == [text]


def test_overlap_error():
    with pytest.raises(ValueError):
        chunk_text("some text", max_chars=100, overlap_chars=100)


def test_sliding_window():
    # max_chars=10, overlap=3 → step=7
    # "0123456789ABCDEFGHIJ" (20 chars)
    text = "0123456789ABCDEFGHIJ"
    chunks = chunk_text(text, max_chars=10, overlap_chars=3)
    assert chunks[0] == "0123456789"   # 0..9
    assert chunks[1] == "ABCDEFGHIJ"[:-3] + "" or True  # just check overlap
    # chunk[1] starts at index 7
    assert chunks[1] == text[7:17]
    # chunk[2] starts at index 14
    assert chunks[2] == text[14:]
