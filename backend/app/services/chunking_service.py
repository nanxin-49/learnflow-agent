from dataclasses import dataclass

from app.core.config import settings


@dataclass
class TextChunk:
    chunk_index: int
    content: str
    char_count: int
    metadata: dict


class CharacterChunker:
    def __init__(self, chunk_size: int, chunk_overlap: int) -> None:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than 0")
        if chunk_overlap < 0:
            raise ValueError("chunk_overlap must be >= 0")
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split(self, text: str) -> list[TextChunk]:
        clean_text = text.strip()
        if not clean_text:
            return []

        chunks: list[TextChunk] = []
        step = self.chunk_size - self.chunk_overlap
        text_length = len(clean_text)
        start = 0
        index = 0

        while start < text_length:
            end = min(start + self.chunk_size, text_length)
            content = clean_text[start:end]
            chunks.append(
                TextChunk(
                    chunk_index=index,
                    content=content,
                    char_count=len(content),
                    metadata={
                        "start_char": start,
                        "end_char": end,
                        "chunk_size": self.chunk_size,
                        "chunk_overlap": self.chunk_overlap,
                    },
                )
            )
            if end >= text_length:
                break
            start += step
            index += 1

        return chunks


chunking_service = CharacterChunker(
    chunk_size=settings.chunk_size,
    chunk_overlap=settings.chunk_overlap,
)

