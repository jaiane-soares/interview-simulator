import pytest

from interview_sim.prompts import load_prompt, render_prompt


@pytest.mark.parametrize("name", ["interviewer_v1", "evaluator_v1", "coach_v1"])
def test_prompts_exist(name: str) -> None:
    assert load_prompt(name).strip()


def test_render_replaces_variables() -> None:
    text = render_prompt("evaluator_v1", role="Dev", level="senior")
    assert "Dev" in text
    assert "{{" not in text


def test_render_fails_on_missing_variable() -> None:
    with pytest.raises(KeyError):
        render_prompt("evaluator_v1", role="Dev")
