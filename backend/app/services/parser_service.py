from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


class UnsupportedDocumentTypeError(Exception):
    pass


class DocumentParseError(Exception):
    pass


@dataclass
class ParsedDocument:
    text: str
    metadata: dict


class DocumentParser(Protocol):
    async def parse(
        self,
        *,
        filename: str,
        file_bytes: bytes,
        content_type: str | None = None,
    ) -> ParsedDocument: ...


class BasicDocumentParser:
    async def parse(
        self,
        *,
        filename: str,
        file_bytes: bytes,
        content_type: str | None = None,
    ) -> ParsedDocument:
        extension = Path(filename).suffix.lower()
        if extension in {".txt", ".md", ".markdown"}:
            text = self._decode_text(file_bytes)
            normalized_text = self._normalize_text(text)
            return ParsedDocument(
                text=normalized_text,
                metadata=self._build_metadata(
                    parser="basic_text_parser",
                    file_extension=extension or "",
                    text=normalized_text,
                ),
            )

        if extension == ".pdf":
            parsed_pdf = await self._parse_pdf_if_supported(file_bytes)
            if parsed_pdf is None:
                raise UnsupportedDocumentTypeError(
                    "PDF parsing is not enabled. TODO: add lightweight PDF parser dependency."
                )
            return parsed_pdf

        raise UnsupportedDocumentTypeError(
            f"Unsupported file type for parsing: {extension or 'unknown'}"
        )

    async def _parse_pdf_if_supported(self, file_bytes: bytes) -> ParsedDocument | None:
        try:
            from pypdf import PdfReader
            import io
        except Exception:
            return None

        reader = PdfReader(io.BytesIO(file_bytes))
        page_texts: list[str] = []
        for page in reader.pages:
            extracted = page.extract_text() or ""
            page_texts.append(extracted)
        merged = self._normalize_text("\n".join(page_texts))
        return ParsedDocument(
            text=merged,
            metadata=self._build_metadata(
                parser="pypdf_parser",
                file_extension=".pdf",
                text=merged,
            ),
        )

    @staticmethod
    def _decode_text(file_bytes: bytes) -> str:
        for encoding in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                return file_bytes.decode(encoding)
            except UnicodeDecodeError:
                continue
        raise DocumentParseError("Unable to decode text file.")

    @staticmethod
    def _normalize_text(text: str) -> str:
        normalized = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
        return normalized.strip()

    @staticmethod
    def _build_metadata(*, parser: str, file_extension: str, text: str) -> dict:
        return {
            "parser": parser,
            "file_extension": file_extension,
            "char_count": len(text),
            "line_count": text.count("\n") + (1 if text else 0),
        }


parser_service: DocumentParser = BasicDocumentParser()

