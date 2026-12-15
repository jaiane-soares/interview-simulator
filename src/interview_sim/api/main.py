"""API FastAPI (sessões em memória; persistência entra na fase 4)."""

from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from interview_sim.graph import InterviewSession
from interview_sim.schemas import FinalFeedback, InterviewConfig

app = FastAPI(title="Interview Simulator", version="0.1.0")
_sessions: dict[str, InterviewSession] = {}


class StartResponse(BaseModel):
    session_id: str
    question: str


class AnswerRequest(BaseModel):
    answer: str


class AnswerResponse(BaseModel):
    question: str | None
    finished: bool


def _get(session_id: str) -> InterviewSession:
    session = _sessions.get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")
    return session


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/sessions", response_model=StartResponse)
def create_session(config: InterviewConfig) -> StartResponse:
    session = InterviewSession(config)
    session_id = uuid4().hex
    _sessions[session_id] = session
    return StartResponse(session_id=session_id, question=session.start())


@app.post("/sessions/{session_id}/answer", response_model=AnswerResponse)
def answer(session_id: str, body: AnswerRequest) -> AnswerResponse:
    session = _get(session_id)
    if session.finished:
        raise HTTPException(status_code=409, detail="A entrevista já terminou")
    question = session.answer(body.answer)
    return AnswerResponse(question=question, finished=session.finished)


@app.get("/sessions/{session_id}/feedback", response_model=FinalFeedback)
def feedback(session_id: str) -> FinalFeedback:
    session = _get(session_id)
    if session.feedback is None:
        raise HTTPException(status_code=409, detail="A entrevista ainda não terminou")
    return session.feedback
