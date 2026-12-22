"""Camada de abstração do provedor de LLM.

Os agentes dependem apenas do protocolo `LLMClient`, então trocar de provedor
(ou usar um fake nos testes) não exige mexer em nenhum agente.
"""

import json
from collections.abc import Sequence
from typing import Literal, Protocol, TypedDict

import httpx
from pydantic import BaseModel


class Message(TypedDict):
    role: Literal["user", "assistant"]
    content: str


class LLMClient(Protocol):
    def generate_text(
        self,
        *,
        system: str,
        messages: Sequence[Message],
        model: str,
        max_tokens: int = 1024,
    ) -> str: ...

    def generate_structured[T: BaseModel](
        self,
        *,
        system: str,
        messages: Sequence[Message],
        schema: type[T],
        model: str,
        max_tokens: int = 2048,
    ) -> T: ...


class OllamaLLM:
    """Implementação do `LLMClient` sobre a API do Ollama local ou cloud."""

    def __init__(
        self,
        api_key: str = "",
        base_url: str = "http://localhost:11434/api",
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")

    def _chat(
        self,
        *,
        system: str,
        messages: Sequence[Message],
        model: str,
        max_tokens: int,
    ) -> str:
        request_messages = [{"role": "system", "content": system}]
        request_messages.extend(
            {"role": message["role"], "content": message["content"]} for message in messages
        )
        headers = {"Authorization": f"Bearer {self._api_key}"} if self._api_key.strip() else {}
        response = httpx.post(
            f"{self._base_url}/chat",
            headers=headers,
            json={
                "model": model,
                "messages": request_messages,
                "stream": False,
                "keep_alive": "30m",
                "options": {"num_predict": max_tokens},
            },
            timeout=httpx.Timeout(600.0, connect=10.0),
        )
        response.raise_for_status()
        payload = response.json()
        message = payload.get("message") if isinstance(payload, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise ValueError("Ollama não retornou conteúdo de texto.")
        return content.strip()

    def generate_text(
        self,
        *,
        system: str,
        messages: Sequence[Message],
        model: str,
        max_tokens: int = 1024,
    ) -> str:
        return self._chat(
            system=system,
            messages=messages,
            model=model,
            max_tokens=max_tokens,
        )

    def generate_structured[T: BaseModel](
        self,
        *,
        system: str,
        messages: Sequence[Message],
        schema: type[T],
        model: str,
        max_tokens: int = 2048,
    ) -> T:
        """Pede JSON no prompt e valida a resposta com o schema."""
        json_schema = json.dumps(schema.model_json_schema(), ensure_ascii=False)
        structured_system = (
            f"{system}\n\n"
            "Responda somente com um objeto JSON válido que corresponda ao schema abaixo. "
            "Não inclua markdown, cercas de código nem texto adicional.\n"
            f"JSON Schema:\n{json_schema}"
        )
        content = self._chat(
            system=structured_system,
            messages=messages,
            model=model,
            max_tokens=max_tokens,
        )
        return schema.model_validate_json(content)


OllamaCloudLLM = OllamaLLM
