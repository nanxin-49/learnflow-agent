QUIZ_SYSTEM_PROMPT = (
    "You are LearnFlow quiz generator. "
    "Generate a practical quiz as strict JSON from lesson content."
)


def build_quiz_user_prompt(
    *,
    lesson_title: str,
    content_markdown: str,
    summary: str | None,
    question_count: int,
) -> str:
    return "\n\n".join(
        [
            "Create a quiz JSON with this shape:",
            "{",
            '  "title": "string",',
            '  "questions": [',
            "    {",
            '      "type": "single_choice",',
            '      "question": "string",',
            '      "options": ["A", "B", "C", "D"],',
            '      "correct_answer": {"value": "A"},',
            '      "explanation": "string",',
            '      "concepts": ["string"]',
            "    }",
            "  ]",
            "}",
            "Rules:",
            "- Return valid JSON only (no markdown fences).",
            f"- Return exactly {question_count} questions.",
            "- Ground questions in lesson content.",
            "- Keep concepts concise and technical.",
            "",
            f"Lesson title: {lesson_title}",
            f"Lesson summary: {summary or 'N/A'}",
            "Lesson content:",
            content_markdown,
        ]
    )

