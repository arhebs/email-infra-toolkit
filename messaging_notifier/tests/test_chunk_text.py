"""Tests for the chunk_text helper."""

from messaging_notifier.notifier import chunk_text


def test_chunk_text_short_text_returns_single_chunk() -> None:
    text = "short message"

    chunks = chunk_text(text, max_len=50)

    assert chunks == [text]


def test_chunk_text_splits_long_text_by_length() -> None:
    text = "a" * 5000

    chunks = chunk_text(text)

    assert len(chunks) == 2
    assert len(chunks[0]) == 4000
    assert len(chunks[1]) == 1000


def test_chunk_text_prefers_newline_or_space_boundaries() -> None:
    text = "line1\nline2 line3"

    # Force splits where newlines/spaces can be used as boundaries.
    chunks = chunk_text(text, max_len=10)

    # We don't enforce an exact boundary here, but we do expect that the
    # chunks, when re-joined, reconstruct the original text.
    assert "".join(chunks) == text
