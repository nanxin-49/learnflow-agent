from app.services.quiz_prompt_builder import build_quiz_user_prompt


def test_quiz_prompt_builder_includes_schema_and_lesson_context() -> None:
    prompt = build_quiz_user_prompt(
        lesson_title="Agent Basics",
        content_markdown="This lesson covers state and tools.",
        summary="Core foundations",
        question_count=5,
    )
    assert "Create a quiz JSON with this shape" in prompt
    assert "Return exactly 5 questions" in prompt
    assert "Agent Basics" in prompt
    assert "state and tools" in prompt

