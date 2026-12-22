"""Agente entrevistador: conduz a conversa e adapta o tom conforme a persona."""

from collections.abc import Sequence
from typing import Literal

from interview_sim.llm import LLMClient, Message
from interview_sim.prompts import render_prompt, wrap_untrusted
from interview_sim.schemas import AnswerEvaluation, InterviewConfig, Persona, PlannedQuestion, Turn

PROMPT_NAME = "interviewer_v2"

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


def topic_directive(planned: PlannedQuestion) -> str:
    return (
        f"Faça a pergunta sobre o tema «{planned.topic}» (tipo: {planned.kind.value}). "
        f"Motivo interno, que você NÃO deve revelar: {planned.rationale}"
    )


class Interviewer:
    def __init__(self, llm: LLMClient, model: str, knowledge_context: str = "") -> None:
        self._llm = llm
        self._model = model
        self._knowledge_context = knowledge_context

    def _system(self, config: InterviewConfig, directive: str) -> str:
        return render_prompt(
            PROMPT_NAME,
            language=config.language,
            role=config.role,
            level=config.level.value,
            knowledge_context=self._knowledge_context,
            persona_description=PERSONA_DESCRIPTIONS[config.persona],
            job_description=wrap_untrusted(
                "job_description", config.job_description.strip() or "(não informada)"
            ),
            resume=wrap_untrusted("resume", config.resume.strip() or "(não informado)"),
            directive=directive,
        )

    def _ask(self, config: InterviewConfig, transcript: Sequence[Turn], directive: str) -> str:
        return self._llm.generate_text(
            system=self._system(config, directive),
            messages=transcript_to_messages(transcript),
            model=self._model,
            max_tokens=96,
        )

    def open(self, config: InterviewConfig, planned: PlannedQuestion | None = None) -> str:
        directive = "Faça diretamente a primeira pergunta, sem introdução ou cumprimento."
        if planned is not None:
            directive = f"Cumprimente o candidato brevemente. {topic_directive(planned)}"
        return self._ask(config, [], directive)

    def next_question(
        self,
        config: InterviewConfig,
        transcript: Sequence[Turn],
        planned: PlannedQuestion | None = None,
    ) -> str:
        directive = (
            "Reaja brevemente e de forma neutra à última resposta e faça a PRÓXIMA pergunta, "
            "sobre um tema ainda não abordado."
        )
        if planned is not None:
            directive = (
                "Reaja brevemente e de forma neutra à última resposta e passe para a próxima "
                f"pergunta. {topic_directive(planned)}"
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
