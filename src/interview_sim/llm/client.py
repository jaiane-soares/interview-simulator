"""Camada de abstração do provedor de LLM.

Os agentes dependem apenas do protocolo `LLMClient`, então trocar de provedor
(ou usar um fake nos testes) não exige mexer em nenhum agente.
"""

from collections.abc import Sequence
from typing import Literal, Protocol, TypedDict

from google import genai
from google.genai import types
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


class GeminiLLM:
    """Implementação do `LLMClient` sobre a Gemini API."""

    def __init__(self, api_key: str | None = None) -> None:
        self._client = genai.Client(api_key=api_key or None)

    @staticmethod
    def _contents(messages: Sequence[Message]) -> list[types.Content]:
        contents: list[types.Content] = []
        for message in messages:
            role: Literal["user", "model"] = "model" if message["role"] == "assistant" else "user"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=message["content"])],
                )
            )
        return contents

    def generate_text(
        self,
        *,
        system: str,
        messages: Sequence[Message],
        model: str,
        max_tokens: int = 1024,
    ) -> str:
        response = self._client.models.generate_content(
            model=model,
            contents=self._contents(messages),
            config=types.GenerateContentConfig(
                system_instruction=system,
                max_output_tokens=max_tokens,
            ),
        )
        if response.text is None:
            raise ValueError("Gemini did not return text content.")
        return response.text.strip()

    def generate_structured[T: BaseModel](
        self,
        *,
        system: str,
        messages: Sequence[Message],
        schema: type[T],
        model: str,
        max_tokens: int = 2048,
    ) -> T:
        """Gera JSON conforme o schema Pydantic e valida a resposta."""
        response = self._client.models.generate_content(
            model=model,
            contents=self._contents(messages),
            config=types.GenerateContentConfig(
                system_instruction=system,
                max_output_tokens=max_tokens,
                response_mime_type="application/json",
                response_json_schema=schema.model_json_schema(),
            ),
        )
        if response.text is None:
            raise ValueError("Gemini did not return structured text content.")
        return schema.model_validate_json(response.text)
