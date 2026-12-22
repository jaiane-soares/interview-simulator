from typing import Any

import httpx
import pytest
from pydantic import BaseModel, ValidationError

from interview_sim.llm.client import OllamaLLM


class SampleResponse(BaseModel):
    message: str


def create_llm(
    monkeypatch: pytest.MonkeyPatch,
    response_payload: dict[str, Any],
) -> tuple[OllamaLLM, list[dict[str, Any]]]:
    calls: list[dict[str, Any]] = []

    def fake_post(
        url: str,
        *,
        headers: dict[str, str],
        json: dict[str, Any],
        timeout: httpx.Timeout,
    ) -> httpx.Response:
        calls.append({"url": url, "headers": headers, "json": json, "timeout": timeout})
        return httpx.Response(
            200,
            json=response_payload,
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr("interview_sim.llm.client.httpx.post", fake_post)
    return OllamaLLM("test-key", "https://ollama.com/api"), calls


def test_generate_text_sends_system_and_conversation_with_auth(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    llm, calls = create_llm(monkeypatch, {"message": {"content": "Hello"}})

    result = llm.generate_text(
        system="System prompt",
        messages=[
            {"role": "user", "content": "Question"},
            {"role": "assistant", "content": "Answer"},
        ],
        model="gemma4:31b",
        max_tokens=50,
    )

    call = calls[0]
    assert result == "Hello"
    assert call["url"] == "https://ollama.com/api/chat"
    assert call["headers"] == {"Authorization": "Bearer test-key"}
    assert call["json"]["model"] == "gemma4:31b"
    assert call["json"]["stream"] is False
    assert call["json"]["keep_alive"] == "30m"
    assert call["json"]["options"] == {"num_predict": 50}
    assert [message["role"] for message in call["json"]["messages"]] == [
        "system",
        "user",
        "assistant",
    ]


def test_generate_text_works_without_api_key_for_local_ollama(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, Any]] = []

    def fake_post(
        url: str,
        *,
        headers: dict[str, str],
        json: dict[str, Any],
        timeout: httpx.Timeout,
    ) -> httpx.Response:
        calls.append({"url": url, "headers": headers, "json": json, "timeout": timeout})
        return httpx.Response(
            200,
            json={"message": {"content": "Olá"}},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr("interview_sim.llm.client.httpx.post", fake_post)
    llm = OllamaLLM()

    assert (
        llm.generate_text(
            system="System prompt",
            messages=[{"role": "user", "content": "Question"}],
            model="qwen2.5:3b",
        )
        == "Olá"
    )
    assert calls[0]["url"] == "http://localhost:11434/api/chat"
    assert calls[0]["headers"] == {}
    assert calls[0]["json"]["keep_alive"] == "30m"
    assert calls[0]["timeout"].connect == 10.0
    assert calls[0]["timeout"].read == 600.0


def test_generate_structured_requests_json_and_validates_with_pydantic(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    llm, calls = create_llm(
        monkeypatch,
        {"message": {"content": '{"message":"Structured reply"}'}},
    )

    result = llm.generate_structured(
        system="Return structured output",
        messages=[{"role": "user", "content": "Respond"}],
        schema=SampleResponse,
        model="gemma4:31b",
    )

    call = calls[0]["json"]
    assert result == SampleResponse(message="Structured reply")
    assert "JSON Schema:" in call["messages"][0]["content"]
    assert '"message": {"title": "Message", "type": "string"}' in call["messages"][0]["content"]
    assert "format" not in call


def test_generate_text_raises_when_ollama_returns_no_content(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    llm, _ = create_llm(monkeypatch, {"message": {}})

    with pytest.raises(ValueError, match="Ollama não retornou conteúdo de texto"):
        llm.generate_text(
            system="System prompt",
            messages=[{"role": "user", "content": "Question"}],
            model="gemma4:31b",
        )


def test_generate_structured_rejects_invalid_json_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    llm, _ = create_llm(monkeypatch, {"message": {"content": '{"message":42}'}})

    with pytest.raises(ValidationError):
        llm.generate_structured(
            system="Return structured output",
            messages=[{"role": "user", "content": "Respond"}],
            schema=SampleResponse,
            model="gemma4:31b",
        )
