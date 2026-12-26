import pytest

from app.common.enums import ContentType
from app.rag.chunking import SlidingWindowChunker
from app.rag.models import ContentUnit, LoadedDocument


def document(*pages: str) -> LoadedDocument:
    return LoadedDocument(
        title="doc",
        source="doc.pdf",
        content_type=ContentType.PDF,
        content_units=[ContentUnit(index=i, content=text) for i, text in enumerate(pages, 1)],
        metadata={},
    )


def contents(chunker: SlidingWindowChunker, text: str) -> list[str]:
    return [chunk.content for chunk in chunker.chunk(document(text))]


def test_empty_text_yields_no_chunks() -> None:
    assert contents(SlidingWindowChunker(10, 3), "") == []


@pytest.mark.parametrize("length", [1, 9, 10])
def test_text_up_to_one_chunk_long_yields_one_chunk(length: int) -> None:
    text = "x" * length

    assert contents(SlidingWindowChunker(10, 3), text) == [text]


def test_consecutive_windows_overlap() -> None:
    chunks = contents(SlidingWindowChunker(10, 3), "abcdefghijklmnopqrstuvwxyz")

    assert chunks == ["abcdefghij", "hijklmnopq", "opqrstuvwx", "vwxyz"]
    for previous, current in zip(chunks, chunks[1:], strict=False):
        assert previous[-3:] == current[:3]


@pytest.mark.parametrize("length", range(1, 40))
def test_every_character_is_covered_and_no_chunk_is_redundant(length: int) -> None:
    text = "".join(chr(ord("a") + i % 26) for i in range(length))
    chunker = SlidingWindowChunker(10, 3)

    chunks = contents(chunker, text)

    rebuilt = chunks[0] + "".join(chunk[3:] for chunk in chunks[1:])
    assert rebuilt == text
    # The last chunk must add something the previous one did not already hold.
    assert all(len(chunk) > 3 for chunk in chunks[1:])


@pytest.mark.parametrize(("size", "overlap"), [(10, 10), (10, 11), (0, 0), (10, -1)])
def test_invalid_sizes_are_rejected(size: int, overlap: int) -> None:
    with pytest.raises(ValueError):
        SlidingWindowChunker(size, overlap)


def test_index_is_global_and_metadata_records_the_unit() -> None:
    chunks = SlidingWindowChunker(4, 0).chunk(document("aaaabbbb", "cccc"))

    assert [chunk.index for chunk in chunks] == [0, 1, 2]
    assert [chunk.metadata["content_unit"] for chunk in chunks] == [1, 1, 2]
    assert all(chunk.metadata["source"] == "doc.pdf" for chunk in chunks)
