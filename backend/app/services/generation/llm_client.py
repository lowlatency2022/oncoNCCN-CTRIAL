"""Provider-agnostic LLM interface (DEP-5).

`MockLLMClient` lets the whole pipeline -- retrieval, guardrails, audit --
run and be tested with zero API keys. `OpenAILLMClient` is the real
generation backend. Selected via `Settings.llm_provider` ("mock" | "openai").
"""
from abc import ABC, abstractmethod
from functools import lru_cache

from app.core.config import get_settings


class LLMClient(ABC):
    @abstractmethod
    def complete(self, system_prompt: str, user_prompt: str) -> str: ...


class MockLLMClient(LLMClient):
    """Deterministic, templated stand-in for a real model. `user_prompt` is
    expected to contain lines shaped "CHUNK <id>: <text>" (see prompts.py);
    this simply stitches that source text back together with citation tags,
    enough to exercise citation-integrity guardrails without a real call."""

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        lines = [line for line in user_prompt.splitlines() if line.startswith("CHUNK ")]
        if not lines:
            return "Not specified in retrieved NCCN context"

        sentences = []
        for line in lines:
            chunk_id, _, text = line.partition(": ")
            chunk_id = chunk_id.removeprefix("CHUNK ").strip()
            sentences.append(f"{text.strip()} [{chunk_id}]")
        return " ".join(sentences)


class OpenAILLMClient(LLMClient):
    def __init__(self) -> None:
        from openai import OpenAI  # lazy import: not required when running in mock mode

        settings = get_settings()
        self._client = OpenAI(api_key=settings.openai_api_key)
        self._model = settings.openai_model

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""


@lru_cache
def get_llm_client() -> LLMClient:
    settings = get_settings()
    if settings.llm_provider == "openai":
        return OpenAILLMClient()
    return MockLLMClient()
