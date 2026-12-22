import pytest
from pydantic import ValidationError

from interview_sim.schemas import AnswerEvaluation, Criterion, CriterionScore, InterviewConfig
from tests.fakes import make_evaluation


def test_average_score() -> None:
    assert make_evaluation(score=4).average == 4.0


def test_score_out_of_range_is_rejected() -> None:
    with pytest.raises(ValidationError):
        CriterionScore(criterion=Criterion.CLARITY, score=6, evidence="x")


def test_evaluation_requires_each_criterion_exactly_once() -> None:
    evaluation = make_evaluation().model_dump()
    evaluation["scores"][-1]["criterion"] = Criterion.CLARITY

    with pytest.raises(ValidationError, match="exactly one score"):
        AnswerEvaluation.model_validate(evaluation)


def test_config_limits() -> None:
    with pytest.raises(ValidationError):
        InterviewConfig(role="Dev", max_questions=0)
    with pytest.raises(ValidationError):
        InterviewConfig(role="Dev", max_questions=11)
