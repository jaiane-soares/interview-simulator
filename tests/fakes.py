"""LLM falso para testes determinísticos, sem rede e sem custo."""

from collections.abc import Sequence
from typing import Any, cast

from pydantic import BaseModel

from interview_sim.llm import Message
from interview_sim.schemas import (
    AnswerEvaluation,
    CompetencyFeedback,
    Criterion,
    CriterionScore,
    FinalFeedback,
    JobProfile,
    PlannedQuestion,
    QuestionKind,
    QuestionPlan,
    StudyItem,
)


def make_evaluation(score: int = 4, needs_followup: bool = False, **kw: Any) -> AnswerEvaluation:
    return AnswerEvaluation(
        scores=[CriterionScore(criterion=c, score=score, evidence="ok") for c in Criterion],
        needs_followup=needs_followup,
        followup_reason="peça um exemplo" if needs_followup else "",
        **kw,
    )


def make_feedback() -> FinalFeedback:
    return FinalFeedback(
        overall_score=4.0,
        summary="Bom desempenho.",
        competencies=[CompetencyFeedback(name="Comunicação", score=4, evidence=["Foi claro."])],
        strengths=["Clareza"],
        improvements=["Mais métricas"],
        study_plan=[StudyItem(topic="Evals", action="Montar dataset ouro")],
    )


class FakeLLM:
    def __init__(self, evaluations: list[AnswerEvaluation] | None = None) -> None:
        self._evaluations = list(evaluations or [])
        self.text_calls: list[dict[str, Any]] = []
        self.structured_calls: list[dict[str, Any]] = []

    def generate_text(
        self,
        *,
        system: str,
        messages: Sequence[Message],
        model: str,
        max_tokens: int = 1024,
    ) -> str:
        self.text_calls.append(
            {
                "system": system,
                "messages": list(messages),
                "model": model,
                "max_tokens": max_tokens,
            }
        )
        return f"Pergunta {len(self.text_calls)}"

    def generate_structured[T: BaseModel](
        self,
        *,
        system: str,
        messages: Sequence[Message],
        schema: type[T],
        model: str,
        max_tokens: int = 2048,
    ) -> T:
        self.structured_calls.append(
            {"schema": schema, "messages": list(messages), "system": system}
        )
        if schema is AnswerEvaluation:
            result = self._evaluations.pop(0) if self._evaluations else make_evaluation()
            return cast(T, result)
        if schema is FinalFeedback:
            return cast(T, make_feedback())
        if schema is JobProfile:
            return cast(
                T,
                JobProfile(
                    role_summary="Engenheiro de IA",
                    must_have_skills=["Python"],
                    candidate_strengths=["Experiência com Python"],
                ),
            )
        if schema is QuestionPlan:
            return cast(
                T,
                QuestionPlan(
                    questions=[
                        PlannedQuestion(
                            topic="Sistemas de IA",
                            kind=QuestionKind.TECHNICAL,
                            rationale="Avaliar conhecimento técnico",
                        ),
                        PlannedQuestion(
                            topic="Colaboração",
                            kind=QuestionKind.BEHAVIORAL,
                            rationale="Avaliar colaboração",
                        ),
                    ]
                ),
            )
        raise AssertionError(f"Schema inesperado: {schema}")
