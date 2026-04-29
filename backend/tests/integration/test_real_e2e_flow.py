import json
import os
from dataclasses import dataclass
from uuid import uuid4
from urllib import error, request

import pytest


@dataclass
class HttpResult:
    status: int
    payload: object
    text: str


class HttpClient:
    def __init__(self, base_url: str, timeout_seconds: int = 180) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def request_json(
        self,
        method: str,
        path: str,
        *,
        body: dict | None = None,
        expected_status: int | set[int] = 200,
        headers: dict[str, str] | None = None,
    ) -> HttpResult:
        data = None
        req_headers = {"Accept": "application/json"}
        if headers:
            req_headers.update(headers)
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            req_headers["Content-Type"] = "application/json"

        req = request.Request(
            f"{self.base_url}{path}",
            data=data,
            headers=req_headers,
            method=method,
        )
        return self._send(req, expected_status=expected_status)

    def request_multipart_file(
        self,
        path: str,
        *,
        filename: str,
        content_type: str,
        content: bytes,
        expected_status: int | set[int] = 201,
    ) -> HttpResult:
        boundary = f"----learnflow-{uuid4().hex}"
        parts = [
            f"--{boundary}\r\n".encode("utf-8"),
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'.encode(
                "utf-8"
            ),
            f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"),
            content,
            b"\r\n",
            f"--{boundary}--\r\n".encode("utf-8"),
        ]
        body = b"".join(parts)
        req = request.Request(
            f"{self.base_url}{path}",
            data=body,
            headers={
                "Accept": "application/json",
                "Content-Type": f"multipart/form-data; boundary={boundary}",
            },
            method="POST",
        )
        return self._send(req, expected_status=expected_status)

    def _send(self, req: request.Request, *, expected_status: int | set[int]) -> HttpResult:
        expected = {expected_status} if isinstance(expected_status, int) else expected_status
        try:
            with request.urlopen(req, timeout=self.timeout_seconds) as response:
                status = response.getcode()
                raw = response.read()
        except error.HTTPError as exc:
            status = exc.code
            raw = exc.read()
        except error.URLError as exc:
            raise AssertionError(f"Request failed for {req.full_url}: {exc.reason}") from exc

        text = raw.decode("utf-8", errors="ignore")
        payload: object = text
        if text:
            try:
                payload = json.loads(text)
            except json.JSONDecodeError:
                payload = text

        if status not in expected:
            raise AssertionError(
                f"Unexpected status {status} for {req.method} {req.full_url}. "
                f"Expected {sorted(expected)}. Response: {text}"
            )
        return HttpResult(status=status, payload=payload, text=text)


def _assert_required_env() -> None:
    required = [
        "DATABASE_URL",
        "REDIS_URL",
        "OBJECT_STORAGE_ENDPOINT",
        "OBJECT_STORAGE_BUCKET",
        "OBJECT_STORAGE_ACCESS_KEY",
        "OBJECT_STORAGE_SECRET_KEY",
        "EMBEDDING_PROVIDER",
        "EMBEDDING_BASE_URL",
        "EMBEDDING_MODEL",
        "EMBEDDING_DIMENSION",
        "LLM_PROVIDER",
        "LLM_BASE_URL",
        "LLM_MODEL",
    ]
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        pytest.fail(
            "Missing required environment variables for real integration test: "
            + ", ".join(missing)
        )

    if not (os.getenv("EMBEDDING_API_KEY") or os.getenv("DASHSCOPE_API_KEY")):
        pytest.fail("Missing embedding API key: set EMBEDDING_API_KEY or DASHSCOPE_API_KEY.")

    if not (os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY")):
        pytest.fail("Missing LLM API key: set LLM_API_KEY or OPENAI_API_KEY.")


@pytest.mark.integration
def test_real_e2e_flow_http() -> None:
    if os.getenv("RUN_REAL_INTEGRATION_TESTS") != "1":
        pytest.skip("Set RUN_REAL_INTEGRATION_TESTS=1 to execute real integration tests.")

    _assert_required_env()

    base_url = os.getenv("E2E_BASE_URL", "http://localhost:8000")
    client = HttpClient(base_url)

    health = client.request_json("GET", "/health", expected_status=200)
    assert isinstance(health.payload, dict), health.text
    assert health.payload.get("status") == "ok", health.text

    knowledge_base_id: str | None = None
    try:
        create_kb = client.request_json(
            "POST",
            "/api/knowledge-bases",
            body={
                "name": f"Real E2E KB {uuid4().hex[:8]}",
                "description": "Real integration chain test",
                "topic": "Agent Engineering",
            },
            expected_status=201,
        )
        assert isinstance(create_kb.payload, dict), create_kb.text
        knowledge_base_id = str(create_kb.payload.get("id", ""))
        assert knowledge_base_id, create_kb.text

        sample_doc = (
            "# LearnFlow Integration Test\n"
            "LangGraph helps orchestrate agent workflows.\n"
            "LearnFlow focuses on knowledge-base driven personalized learning.\n"
        ).encode("utf-8")
        upload = client.request_multipart_file(
            f"/api/knowledge-bases/{knowledge_base_id}/documents/upload",
            filename="integration-sample.md",
            content_type="text/markdown",
            content=sample_doc,
            expected_status=201,
        )
        assert isinstance(upload.payload, dict), upload.text
        document_id = str(upload.payload.get("document_id", ""))
        assert document_id, upload.text

        processed = client.request_json(
            "POST",
            f"/api/documents/{document_id}/process",
            expected_status=200,
        )
        assert isinstance(processed.payload, dict), processed.text
        assert processed.payload.get("status") == "parsed", processed.text
        assert int(processed.payload.get("chunk_count", 0)) > 0, processed.text

        embedded = client.request_json(
            "POST",
            f"/api/documents/{document_id}/embed",
            expected_status=200,
        )
        assert isinstance(embedded.payload, dict), embedded.text
        assert embedded.payload.get("status") == "embedded", embedded.text
        assert int(embedded.payload.get("total_chunks", 0)) > 0, embedded.text

        qa = client.request_json(
            "POST",
            "/api/qa",
            body={
                "question": "What is LearnFlow Agent focused on?",
                "top_k": 5,
                "knowledge_base_id": knowledge_base_id,
            },
            expected_status=200,
        )
        assert isinstance(qa.payload, dict), qa.text
        assert isinstance(qa.payload.get("answer"), str) and qa.payload["answer"].strip(), qa.text
        retrieved_chunks = qa.payload.get("retrieved_chunks")
        assert isinstance(retrieved_chunks, list) and len(retrieved_chunks) > 0, qa.text

        learning_goal = client.request_json(
            "POST",
            f"/api/knowledge-bases/{knowledge_base_id}/learning-goals",
            body={
                "goal_text": "Learn agent development in 2 weeks",
                "target_level": "intermediate",
                "duration_days": 14,
                "background": "Python and FastAPI",
            },
            expected_status=201,
        )
        assert isinstance(learning_goal.payload, dict), learning_goal.text
        learning_goal_id = str(learning_goal.payload.get("id", ""))
        assert learning_goal_id, learning_goal.text

        generated_path = client.request_json(
            "POST",
            f"/api/learning-goals/{learning_goal_id}/generate-path",
            expected_status=200,
        )
        assert isinstance(generated_path.payload, dict), generated_path.text
        learning_path_id = str(generated_path.payload.get("learning_path_id", ""))
        assert learning_path_id, generated_path.text
        nodes = generated_path.payload.get("nodes")
        assert isinstance(nodes, list) and len(nodes) > 0, generated_path.text
        first_node = nodes[0]
        assert isinstance(first_node, dict) and first_node.get("id"), generated_path.text
        first_node_id = str(first_node["id"])

        lesson = client.request_json(
            "POST",
            f"/api/learning-path-nodes/{first_node_id}/generate-lesson?top_k=5",
            expected_status=200,
        )
        assert isinstance(lesson.payload, dict), lesson.text
        lesson_id = str(lesson.payload.get("lesson_id", ""))
        assert lesson_id, lesson.text
        assert isinstance(lesson.payload.get("content_markdown"), str), lesson.text
        assert lesson.payload["content_markdown"].strip(), lesson.text

        quiz = client.request_json(
            "POST",
            f"/api/lessons/{lesson_id}/generate-quiz?question_count=5",
            expected_status=200,
        )
        assert isinstance(quiz.payload, dict), quiz.text
        quiz_id = str(quiz.payload.get("quiz_id", ""))
        assert quiz_id, quiz.text
        questions = quiz.payload.get("questions")
        assert isinstance(questions, list) and len(questions) > 0, quiz.text

        answers: dict[str, str] = {}
        for question in questions:
            assert isinstance(question, dict), quiz.text
            qid = str(question.get("id", ""))
            options = question.get("options")
            if not qid or not isinstance(options, list) or len(options) == 0:
                continue
            answers[qid] = str(options[0])
        assert answers, "Quiz did not include answerable questions."

        attempt = client.request_json(
            "POST",
            f"/api/quizzes/{quiz_id}/attempts",
            body={"answers": answers},
            expected_status=200,
        )
        assert isinstance(attempt.payload, dict), attempt.text
        assert str(attempt.payload.get("attempt_id", "")).strip(), attempt.text
        score = attempt.payload.get("score")
        assert isinstance(score, (int, float)) and 0.0 <= float(score) <= 1.0, attempt.text
        assert isinstance(attempt.payload.get("feedback"), dict), attempt.text
        assert isinstance(attempt.payload.get("updated_mastery"), list), attempt.text
    finally:
        if knowledge_base_id:
            try:
                client.request_json(
                    "DELETE",
                    f"/api/knowledge-bases/{knowledge_base_id}",
                    expected_status={200, 404},
                )
            except Exception:
                # Best-effort cleanup only.
                pass
