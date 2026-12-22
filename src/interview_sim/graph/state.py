"""Estado compartilhado do grafo da entrevista."""

from typing import Literal, TypedDict

from interview_sim.schemas import (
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
    question_count: int
    phase: Phase
    feedback: FinalFeedback | None


def initial_state(config: InterviewConfig) -> InterviewState:
    return InterviewState(
        config=config,
        profile=None,
        plan=[],
        transcript=[],
        question_count=0,
        phase="start",
        feedback=None,
    )
