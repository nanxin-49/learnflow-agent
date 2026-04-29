from app.services.chunking_service import CharacterChunker


def test_character_chunking_with_overlap_is_deterministic() -> None:
    chunker = CharacterChunker(chunk_size=10, chunk_overlap=3)
    text = "abcdefghijklmnopqrstuvwxyz"
    chunks = chunker.split(text)

    assert [chunk.chunk_index for chunk in chunks] == [0, 1, 2, 3]
    assert chunks[0].content == "abcdefghij"
    assert chunks[1].content == "hijklmnopq"
    assert chunks[2].content == "opqrstuvwx"
    assert chunks[3].content == "vwxyz"
    assert chunks[1].metadata["start_char"] == 7
    assert chunks[1].metadata["end_char"] == 17
    assert chunks[3].char_count == 5

