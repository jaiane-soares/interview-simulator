from fastapi.testclient import TestClient

from interview_sim.api import main
from interview_sim.config import Settings
from interview_sim.graph import InterviewSession
from interview_sim.schemas import InterviewConfig
from tests.fakes import FakeLLM


def test_health() -> None:
    assert TestClient(main.app).get("/health").json() == {"status": "ok"}


def test_unknown_session_returns_404() -> None:
    client = TestClient(main.app)
    assert client.post("/sessions/nope/answer", json={"answer": "x"}).status_code == 404
    assert client.get("/sessions/nope/feedback").status_code == 404


def test_flow_until_feedback() -> None:
    session = InterviewSession(
        InterviewConfig(role="Dev", max_questions=1, max_followups=0),
        llm=FakeLLM(),
        settings=Settings(anthropic_api_key="test"),
    )
    session.start()
    main._sessions["abc"] = session
    client = TestClient(main.app)

    assert client.get("/sessions/abc/feedback").status_code == 409
    res = client.post("/sessions/abc/answer", json={"answer": "minha resposta"})
    assert res.json() == {"question": None, "finished": True}
    assert client.get("/sessions/abc/feedback").json()["overall_score"] == 4.0
