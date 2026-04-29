from app.services.retrieval_service import RetrievalChunkResult

LESSON_SYSTEM_PROMPT = (
    "You are LearnFlow lesson writer. "
    "Generate a concise lesson strictly from provided context as valid JSON."
)


def build_lesson_user_prompt(
    *,
    node_title: str,
    node_description: str | None,
    key_concepts: list,
    retrieved_chunks: list[RetrievalChunkResult],
) -> str:
    chunks_text = []
    for chunk in retrieved_chunks:
        chunks_text.append(
            "\n".join(
                [
                    f"Chunk ID: {chunk.chunk_id}",
                    f"Document ID: {chunk.document_id}",
                    f"Chunk Index: {chunk.chunk_index}",
                    f"Distance: {chunk.distance:.6f}",
                    "Content:",
                    chunk.content,
                ]
            )
        )

    return "\n\n".join(
        [
            "Create a lesson JSON with this shape:",
            "{",
            '  "title": "string",',
            '  "content_markdown": "string",',
            '  "summary": "string",',
            '  "examples": ["string"]',
            "}",
            "Rules:",
            "- Output valid JSON only (no markdown fences).",
            "- Use only provided chunks.",
            "- If context is insufficient, state limitations clearly.",
            "- Include chunk citations like [chunk:{chunk_id}] in content_markdown.",
            "",
            f"Learning Path Node Title: {node_title}",
            f"Learning Path Node Description: {node_description or 'N/A'}",
            f"Key Concepts: {', '.join([str(item) for item in key_concepts]) if key_concepts else 'N/A'}",
            "Retrieved Chunks:",
            "\n\n---\n\n".join(chunks_text) if chunks_text else "(no chunks)",
        ]
    )

