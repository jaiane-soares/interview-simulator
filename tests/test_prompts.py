import pytest

from interview_sim.prompts import load_prompt, render_prompt


@pytest.mark.parametrize(
    "name",
    [
        "interviewer_v1",
        "interviewer_v2",
        "question_planner_v1",
        "profile_extractor_v1",
        "evaluator_v1",
        "coach_v1",
    ],
)
def test_prompts_exist(name: str) -> None:
    assert load_prompt(name).strip()


def test_render_replaces_variables() -> None:
    text = render_prompt(
        "evaluator_v1",
        role="Dev",
        level="senior",
        knowledge_context="Guide for the role",
    )
    assert "Dev" in text
    assert "Guide for the role" in text
    assert "{{" not in text


def test_interviewer_prompt_forbids_assumed_candidate_experience() -> None:
    text = render_prompt(
        "interviewer_v2",
        language="pt-BR",
        role="Engenheiro de IA",
        level="mid",
        persona_description="direto",
        knowledge_context="Guia do cargo",
        job_description="(não informada)",
        resume="(não informado)",
        directive="Faça a primeira pergunta.",
    )

    assert "Não cumprimente nem invente nome ou dados do candidato" in text
    assert "não use placeholders" in text


def test_render_fails_on_missing_variable() -> None:
    with pytest.raises(KeyError):
        render_prompt("evaluator_v1", role="Dev")
