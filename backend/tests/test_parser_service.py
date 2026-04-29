import asyncio

from app.services.parser_service import BasicDocumentParser


def test_txt_parser_returns_normalized_text_and_metadata() -> None:
    parser = BasicDocumentParser()
    parsed = asyncio.run(
        parser.parse(
            filename="notes.txt",
            file_bytes=b"Line 1\r\nLine 2\r\n",
            content_type="text/plain",
        )
    )
    assert parsed.text == "Line 1\nLine 2"
    assert parsed.metadata["parser"] == "basic_text_parser"
    assert parsed.metadata["file_extension"] == ".txt"
    assert parsed.metadata["char_count"] == len(parsed.text)


def test_markdown_parser_returns_text() -> None:
    parser = BasicDocumentParser()
    parsed = asyncio.run(
        parser.parse(
            filename="lesson.md",
            file_bytes=b"# Title\r\n\r\nContent block.\r\n",
            content_type="text/markdown",
        )
    )
    assert parsed.text == "# Title\n\nContent block."
    assert parsed.metadata["file_extension"] == ".md"
    assert parsed.metadata["line_count"] == 3

