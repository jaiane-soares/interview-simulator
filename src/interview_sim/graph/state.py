"""Estado compartilhado do grafo da entrevista."""

from typing import Literal, TypedDict

from interview_sim.schemas import (
    AnswerEvaluation,
    FinalFeedback,
    InterviewConfig,
    JobProfile,
    PlannedQuestion,
    Turn,
)

Phase = Literal["start", "awaiting_answer", "done"]


class InterviewState(TypedDict):
    config: InterviewConfig
    profile: JobProfile | None
    plan: list[PlannedQuestion]
    transcript: list[Turn]
    evaluations: list[AnswerEvaluation]
    question_count: int
    followups_for_current: int
    phase: Phase
    feedback: FinalFeedback | None


def initial_state(config: InterviewConfig) -> InterviewState:
    return InterviewState(
        config=config,
        profile=None,
        plan=[],
        transcript=[],
        evaluations=[],
        question_count=0,
        followups_for_current=0,
        phase="start",
        feedback=None,
    )
