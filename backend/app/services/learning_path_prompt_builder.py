LEARNING_PATH_SYSTEM_PROMPT = (
    "You are LearnFlow curriculum planner. "
    "Generate a concise and practical learning path as strict JSON."
)


def build_learning_path_user_prompt(
    *,
    goal_text: str,
    target_level: str | None,
    duration_days: int | None,
    background: str | None,
) -> str:
    return "\n".join(
        [
            "Create a learning path in JSON with this shape:",
            "{",
            '  "title": "string",',
            '  "description": "string",',
            '  "nodes": [',
            "    {",
            '      "title": "string",',
            '      "description": "string",',
            '      "difficulty": "beginner|intermediate|advanced",',
            '      "estimated_minutes": 45,',
            '      "prerequisites": ["string"],',
            '      "key_concepts": ["string"]',
            "    }",
            "  ]",
            "}",
            "Rules:",
            "- Return valid JSON only, no markdown fences.",
            "- Include 3 to 8 nodes.",
            "- Keep nodes ordered from fundamentals to advanced.",
            "",
            f"Goal: {goal_text}",
            f"Target level: {target_level or 'not specified'}",
            f"Duration days: {duration_days if duration_days is not None else 'not specified'}",
            f"Background: {background or 'not specified'}",
        ]
    )

