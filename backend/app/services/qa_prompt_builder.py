from app.services.retrieval_service import RetrievalChunkResult

QA_SYSTEM_PROMPT = (
    "You are LearnFlow QA assistant. Answer strictly from the provided context chunks. "
    "If context is insufficient, say you do not have enough information. "
    "Cite supporting chunks using [chunk:{chunk_id}] and include document IDs when relevant."
)


def build_qa_user_prompt(question: str, chunks: list[RetrievalChunkResult]) -> str:
    context_blocks: list[str] = []
    for chunk in chunks:
        context_blocks.append(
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

    context_text = "\n\n---\n\n".join(context_blocks) if context_blocks else "(no context)"
    return "\n\n".join(
        [
            "Question:",
            question.strip(),
            "Retrieved Context Chunks:",
            context_text,
            "Instructions:",
            "- Use only the retrieved context.",
            "- If information is missing, state that clearly.",
            "- Cite supporting chunk IDs in the final answer.",
        ]
    )
