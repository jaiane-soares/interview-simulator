import pytest

from interview_sim.config import Settings
from interview_sim.graph import InterviewSession
from interview_sim.knowledge import retrieve_questions
from interview_sim.schemas import FinalFeedback, InterviewConfig, Level
from tests.fakes import FakeLLM

SETTINGS = Settings(ollama_api_key="test")


def make_session(llm: FakeLLM, **config: int) -> InterviewSession:
    cfg = InterviewConfig(role="Engenheiro de IA", **config)
    return InterviewSession(cfg, llm=llm, settings=SETTINGS)


def test_curated_interview_defers_ai_feedback_until_the_final_answer() -> None:
    llm = FakeLLM()
    session = make_session(llm, max_questions=2)
    questions = retrieve_questions(Level.MID, "Engenheiro de IA")

    assert session.start() == questions[0]
    assert llm.structured_calls == []
    assert llm.text_calls == []

    assert session.answer("resposta 1") == questions[1]
    assert llm.structured_calls == []
    assert llm.text_calls == []

    assert session.answer("resposta 2") is None
    assert session.finished
    assert session.feedback is not None
    assert [call["schema"] for call in llm.structured_calls] == [FinalFeedback]
    assert [turn.role for turn in session.transcript] == [
        "interviewer",
        "candidate",
        "interviewer",
        "candidate",
    ]


def test_final_feedback_includes_job_and_resume_as_context() -> None:
    llm = FakeLLM()
    session = InterviewSession(
        InterviewConfig(
            role="Engenheiro de IA",
            job_description="Vaga para Engenheiro de IA",
            resume="Experiência com Python",
            max_questions=1,
        ),
        llm=llm,
        settings=SETTINGS,
    )

    session.start()
    assert llm.structured_calls == []
    assert session.answer("Usei Python para treinar um classificador.") is None

    assert [call["schema"].__name__ for call in llm.structured_calls] == ["FinalFeedback"]
    call = llm.structured_calls[0]
    content = call["messages"][0]["content"]
    assert "Vaga para Engenheiro de IA" in content
    assert "Experiência com Python" in content
    assert "<transcript>" in content


def test_custom_role_uses_dynamic_questions_but_defers_feedback() -> None:
    llm = FakeLLM()
    session = InterviewSession(
        InterviewConfig(role="Dev", max_questions=2),
        llm=llm,
        settings=SETTINGS,
    )

    assert session.start() == "Pergunta 1"
    assert llm.text_calls
    assert llm.structured_calls == []

    assert session.answer("resposta 1") == "Pergunta 2"
    assert len(llm.text_calls) == 2
    assert llm.structured_calls == []

    assert session.answer("resposta 2") is None
    assert [call["schema"] for call in llm.structured_calls] == [FinalFeedback]


def test_answer_after_finish_raises() -> None:
    session = make_session(FakeLLM(), max_questions=1)
    session.start()
    session.answer("fim")

    with pytest.raises(RuntimeError):
        session.answer("de novo")
