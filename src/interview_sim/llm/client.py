"""Camada de abstração do provedor de LLM.

Os agentes dependem apenas do protocolo `LLMClient`, então trocar de provedor
(ou usar um fake nos testes) não exige mexer em nenhum agente.
"""

from collections.abc import Sequence
from typing import Literal, Protocol, TypedDict, cast

import anthropic
from anthropic.types import MessageParam, ToolChoiceToolParam, ToolParam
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


class AnthropicLLM:
    """Implementação do `LLMClient` sobre a API da Anthropic."""

    def __init__(self, api_key: str | None = None) -> None:
        # O SDK já faz retry com backoff em erros transitórios (429, 5xx, rede).
        self._client = anthropic.Anthropic(api_key=api_key or None, max_retries=3)

    def generate_text(
        self,
        *,
        system: str,
        messages: Sequence[Message],
        model: str,
        max_tokens: int = 1024,
    ) -> str:
        response = self._client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=cast("list[MessageParam]", list(messages)),
        )
        return "".join(b.text for b in response.content if b.type == "text").strip()

    def generate_structured[T: BaseModel](
        self,
        *,
        system: str,
        messages: Sequence[Message],
        schema: type[T],
        model: str,
        max_tokens: int = 2048,
    ) -> T:
        """Saída estruturada via tool use forçado: o JSON Schema vem do Pydantic."""
        tool: ToolParam = {
            "name": "respond",
            "description": "Devolve a resposta no formato estruturado exigido.",
            "input_schema": schema.model_json_schema(),
        }
        tool_choice: ToolChoiceToolParam = {"type": "tool", "name": "respond"}
        response = self._client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=cast("list[MessageParam]", list(messages)),
            tools=[tool],
            tool_choice=tool_choice,
        )
        for block in response.content:
            if block.type == "tool_use":
                return schema.model_validate(block.input)
        raise ValueError("O modelo não devolveu saída estruturada.")
