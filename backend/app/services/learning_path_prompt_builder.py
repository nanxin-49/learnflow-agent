LEARNING_PATH_SYSTEM_PROMPT = (
    "You are LearnFlow curriculum planner. "
    "Generate a concise and practical learning path as strict JSON. "
    "Return compact valid JSON only."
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
            "- Include 3 to 5 nodes.",
            "- Keep nodes ordered from fundamentals to advanced.",
            "- Keep the top-level description to one short sentence.",
            "- Keep each node description to one short sentence under 18 words.",
            "- Limit prerequisites to 0 to 2 short strings per node.",
            "- Limit key_concepts to 2 to 4 short strings per node.",
            "- Use plain double quotes valid for JSON.",
            "",
            f"Goal: {goal_text}",
            f"Target level: {target_level or 'not specified'}",
            f"Duration days: {duration_days if duration_days is not None else 'not specified'}",
            f"Background: {background or 'not specified'}",
        ]
    )


def build_learning_path_json_repair_prompt(*, invalid_response: str) -> str:
    return "\n".join(
        [
            "The previous response was invalid JSON for a learning path.",
            "Rewrite it as valid JSON only with this exact shape:",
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
            "- Return valid JSON only, no markdown fences or commentary.",
            "- Include 3 to 5 nodes.",
            "- Keep the top-level description to one short sentence.",
            "- Keep each node description to one short sentence under 18 words.",
            "- Limit prerequisites to 0 to 2 short strings per node.",
            "- Limit key_concepts to 2 to 4 short strings per node.",
            "",
            "Invalid response to repair:",
            invalid_response.strip(),
        ]
    )
