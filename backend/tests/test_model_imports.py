from app.models import Base


def test_model_metadata_loaded() -> None:
    expected_tables = {
        "users",
        "knowledge_bases",
        "sources",
        "document_chunks",
        "learning_goals",
        "learning_paths",
        "learning_path_nodes",
        "lessons",
        "quizzes",
        "quiz_questions",
        "quiz_attempts",
        "mastery_records",
        "agent_runs",
    }
    assert expected_tables.issubset(set(Base.metadata.tables.keys()))

