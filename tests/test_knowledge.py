import pytest

from interview_sim.knowledge import (
    retrieve_guide,
    retrieve_opening_question,
    retrieve_questions,
)
from interview_sim.schemas import JobRole, Level


@pytest.mark.parametrize("level", list(Level))
@pytest.mark.parametrize("role", list(JobRole))
def test_retrieve_guide_selects_only_the_requested_level_and_role(
    level: Level,
    role: JobRole,
) -> None:
    guide = retrieve_guide(level, role.value)
    other_roles = {item.value for item in JobRole} - {role.value}

    assert f"Expectativas para o nível {level.value}:" in guide
    assert f"Referência para {role.value}:" in guide
    assert all(f"Referência para {other_role}:" not in guide for other_role in other_roles)


def test_unknown_role_receives_level_guidance_without_role_assumptions() -> None:
    guide = retrieve_guide(Level.MID, "Analista de dados")

    assert "Expectativas para o nível mid:" in guide
    assert "Não há guia específico" in guide
    assert all(role.value not in guide for role in JobRole)


@pytest.mark.parametrize("level", list(Level))
@pytest.mark.parametrize("role", list(JobRole))
def test_retrieve_opening_question_for_selected_role_and_level(
    level: Level,
    role: JobRole,
) -> None:
    question = retrieve_opening_question(level, role.value)

    assert question is not None
    assert question.endswith("?")


@pytest.mark.parametrize("level", list(Level))
@pytest.mark.parametrize("role", list(JobRole))
def test_retrieve_ten_unique_curated_questions(
    level: Level,
    role: JobRole,
) -> None:
    questions = retrieve_questions(level, role.value)

    assert len(questions) == 10
    assert len(questions) == len(set(questions))
    assert all(question.endswith("?") for question in questions)


def test_unknown_role_has_no_curated_opening_question() -> None:
    assert retrieve_opening_question(Level.MID, "Analista de dados") is None
    assert retrieve_questions(Level.MID, "Analista de dados") == []
