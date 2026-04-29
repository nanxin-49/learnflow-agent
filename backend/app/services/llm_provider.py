import asyncio
import json
from typing import Protocol
from urllib import error, request

from app.core.config import Settings, settings


class LLMProviderConfigError(Exception):
    pass


class LLMProviderError(Exception):
    pass


class LLMProvider(Protocol):
    async def generate(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
    ) -> str: ...


def _open_url_without_proxy(req: request.Request, timeout_seconds: int):
    opener = request.build_opener(request.ProxyHandler({}))
    return opener.open(req, timeout=timeout_seconds)


class QwenChatModelProvider:
    def __init__(
        self,
        *,
        api_key: str | None,
        base_url: str,
        model: str,
        temperature: float = 0.2,
        max_tokens: int = 800,
        timeout_seconds: int = 45,
    ) -> None:
        if not api_key:
            raise LLMProviderConfigError(
                "Missing LLM API key. Set LLM_API_KEY or OPENAI_API_KEY."
            )
        if not base_url:
            raise LLMProviderConfigError("Missing LLM base URL. Set LLM_BASE_URL.")
        if not model:
            raise LLMProviderConfigError("Missing LLM model. Set LLM_MODEL.")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout_seconds = timeout_seconds

    async def generate(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        return await asyncio.to_thread(
            self._generate_sync,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

    def _generate_sync(self, *, system_prompt: str, user_prompt: str) -> str:
        endpoint = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        req = request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        try:
            with _open_url_without_proxy(req, self.timeout_seconds) as response:
                raw = response.read()
        except error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="ignore")
            raise LLMProviderError(
                f"LLM API request failed with HTTP {exc.code}: {details}"
            ) from exc
        except error.URLError as exc:
            raise LLMProviderError(f"LLM API request failed: {exc.reason}") from exc

        try:
            payload_obj = json.loads(raw.decode("utf-8"))
            answer = payload_obj["choices"][0]["message"]["content"]
        except Exception as exc:
            raise LLMProviderError("Invalid LLM API response payload.") from exc

        text = str(answer).strip()
        if not text:
            raise LLMProviderError("LLM API returned an empty answer.")
        return text


class FakeLLMProvider:
    def __init__(self, fixed_answer: str = "This is a fake grounded answer.") -> None:
        self.fixed_answer = fixed_answer

    async def generate(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        _ = system_prompt
        if "Create a learning path in JSON with this shape" in user_prompt:
            return json.dumps(
                {
                    "title": "Generated Learning Path (Fake)",
                    "description": "Deterministic path from fake provider.",
                    "nodes": [
                        {
                            "title": "Foundations",
                            "description": "Core fundamentals",
                            "difficulty": "beginner",
                            "estimated_minutes": 45,
                            "prerequisites": [],
                            "key_concepts": ["basics"],
                        },
                        {
                            "title": "Applied Practice",
                            "description": "Hands-on implementation",
                            "difficulty": "intermediate",
                            "estimated_minutes": 60,
                            "prerequisites": ["Foundations"],
                            "key_concepts": ["practice", "iteration"],
                        },
                    ],
                }
            )
        if "Create a lesson JSON with this shape" in user_prompt:
            return json.dumps(
                {
                    "title": "Generated Lesson (Fake)",
                    "content_markdown": (
                        "This lesson is generated by the fake provider. "
                        "Key point supported by [chunk:fake]."
                    ),
                    "summary": "Deterministic fake lesson summary.",
                    "examples": ["Example 1", "Example 2"],
                }
            )
        if "Create a quiz JSON with this shape" in user_prompt:
            return json.dumps(
                {
                    "title": "Generated Quiz (Fake)",
                    "questions": [
                        {
                            "type": "single_choice",
                            "question": "What is the main goal of this lesson?",
                            "options": ["A", "B", "C", "D"],
                            "correct_answer": {"value": "A"},
                            "explanation": "A is the expected fake answer.",
                            "concepts": ["foundations"],
                        },
                        {
                            "type": "single_choice",
                            "question": "Which concept comes next?",
                            "options": ["A", "B", "C", "D"],
                            "correct_answer": {"value": "B"},
                            "explanation": "B is the expected fake answer.",
                            "concepts": ["applied practice"],
                        },
                        {
                            "type": "single_choice",
                            "question": "What should be reviewed regularly?",
                            "options": ["A", "B", "C", "D"],
                            "correct_answer": {"value": "C"},
                            "explanation": "C is the expected fake answer.",
                            "concepts": ["review"],
                        },
                        {
                            "type": "single_choice",
                            "question": "Which option indicates a mastery checkpoint?",
                            "options": ["A", "B", "C", "D"],
                            "correct_answer": {"value": "D"},
                            "explanation": "D is the expected fake answer.",
                            "concepts": ["mastery"],
                        },
                        {
                            "type": "single_choice",
                            "question": "What drives the next learning step?",
                            "options": ["A", "B", "C", "D"],
                            "correct_answer": {"value": "A"},
                            "explanation": "A is the expected fake answer.",
                            "concepts": ["progress"],
                        },
                    ],
                }
            )
        return self.fixed_answer


def build_llm_provider(config: Settings | None = None) -> LLMProvider:
    cfg = config or settings
    provider_name = cfg.llm_provider.lower()
    if provider_name in {"qwen", "openai-compatible"}:
        return QwenChatModelProvider(
            api_key=cfg.llm_api_key,
            base_url=cfg.llm_base_url,
            model=cfg.llm_model,
            temperature=cfg.llm_temperature,
            max_tokens=cfg.llm_max_tokens,
        )
    if provider_name == "fake":
        return FakeLLMProvider()
    raise LLMProviderConfigError(f"Unsupported LLM provider: {cfg.llm_provider}")
