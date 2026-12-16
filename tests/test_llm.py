from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import BaseModel

from interview_sim.llm.client import GeminiLLM


class SampleResponse(BaseModel):
    message: str


class FakeModels:
    def __init__(self, response_text: str | None) -> None:
        self.response_text = response_text
        self.calls: list[dict[str, Any]] = []

    def generate_content(self, **kwargs: Any) -> SimpleNamespace:
        self.calls.append(kwargs)
        return SimpleNamespace(text=self.response_text)


class FakeGeminiClient:
    def __init__(self, response_text: str | None) -> None:
        self.models = FakeModels(response_text)


def create_llm(
    monkeypatch: pytest.MonkeyPatch, response_text: str | None
) -> tuple[GeminiLLM, FakeModels]:
    client = FakeGeminiClient(response_text)
    monkeypatch.setattr("interview_sim.llm.client.genai.Client", lambda **_: client)
    return GeminiLLM("test-key"), client.models


def test_generate_text_maps_assistant_role_and_generation_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    llm, models = create_llm(monkeypatch, "Hello")

    result = llm.generate_text(
        system="System prompt",
        messages=[
            {"role": "user", "content": "Question"},
            {"role": "assistant", "content": "Answer"},
        ],
        model="gemini-test",
        max_tokens=50,
    )

    call = models.calls[0]
    assert result == "Hello"
    assert [content.role for content in call["contents"]] == ["user", "model"]
    assert call["config"].system_instruction == "System prompt"
    assert call["config"].max_output_tokens == 50


def test_generate_structured_validates_json_with_requested_schema(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    llm, models = create_llm(monkeypatch, '{"message":"Structured reply"}')

    result = llm.generate_structured(
        system="Return structured output",
        messages=[{"role": "user", "content": "Respond"}],
        schema=SampleResponse,
        model="gemini-test",
    )

    call = models.calls[0]
    assert result == SampleResponse(message="Structured reply")
    assert call["config"].response_mime_type == "application/json"
    assert call["config"].response_json_schema == SampleResponse.model_json_schema()


def test_generate_text_raises_when_gemini_returns_no_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    llm, _ = create_llm(monkeypatch, None)

    with pytest.raises(ValueError, match="Gemini did not return text content"):
        llm.generate_text(
            system="System prompt",
            messages=[{"role": "user", "content": "Question"}],
            model="gemini-test",
        )
