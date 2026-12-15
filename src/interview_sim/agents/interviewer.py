"""Agente entrevistador: conduz a conversa e adapta o tom conforme a persona."""

from collections.abc import Sequence
from typing import Literal

from interview_sim.llm import LLMClient, Message
from interview_sim.prompts import render_prompt
from interview_sim.schemas import AnswerEvaluation, InterviewConfig, Persona, Turn

PERSONA_DESCRIPTIONS: dict[Persona, str] = {
    Persona.FRIENDLY: "caloroso e encorajador, mas ainda profissional",
    Persona.STRICT: "direto, exigente e cético; pede evidências e não aceita respostas vagas",
    Persona.BIGTECH: "estilo big tech: foco em escala, trade-offs, dados e raciocínio estruturado",
    Persona.STARTUP: "informal e pragmático: valoriza autonomia, velocidade e visão de produto",
}

KICKOFF = "[A entrevista vai começar. Cumprimente o candidato e faça a primeira pergunta.]"


def transcript_to_messages(transcript: Sequence[Turn]) -> list[Message]:
    """Converte a transcrição para o formato da API (que exige começar com `user`)."""
    messages: list[Message] = [{"role": "user", "content": KICKOFF}]
    for turn in transcript:
        role: Literal["user", "assistant"] = "assistant" if turn.role == "interviewer" else "user"
        messages.append({"role": role, "content": turn.content})
    return messages


class Interviewer:
    def __init__(self, llm: LLMClient, model: str) -> None:
        self._llm = llm
        self._model = model

    def _system(self, config: InterviewConfig, directive: str) -> str:
        return render_prompt(
            "interviewer_v1",
            language=config.language,
            role=config.role,
            level=config.level.value,
            persona_description=PERSONA_DESCRIPTIONS[config.persona],
            job_description=config.job_description or "(não informada)",
            resume=config.resume or "(não informado)",
            directive=directive,
        )

    def _ask(self, config: InterviewConfig, transcript: Sequence[Turn], directive: str) -> str:
        return self._llm.generate_text(
            system=self._system(config, directive),
            messages=transcript_to_messages(transcript),
            model=self._model,
        )

    def open(self, config: InterviewConfig) -> str:
        directive = "Cumprimente o candidato brevemente e faça a primeira pergunta."
        return self._ask(config, [], directive)

    def next_question(self, config: InterviewConfig, transcript: Sequence[Turn]) -> str:
        directive = (
            "Reaja brevemente e de forma neutra à última resposta e faça a PRÓXIMA pergunta, "
            "sobre um tema ainda não abordado."
        )
        return self._ask(config, transcript, directive)

    def follow_up(
        self,
        config: InterviewConfig,
        transcript: Sequence[Turn],
        evaluation: AnswerEvaluation,
    ) -> str:
        directive = (
            "A última resposta foi insuficiente. Faça UM follow-up curto para aprofundar: "
            f"{evaluation.followup_reason or 'peça um exemplo concreto'}. "
            "Não revele que a resposta foi avaliada."
        )
        return self._ask(config, transcript, directive)
