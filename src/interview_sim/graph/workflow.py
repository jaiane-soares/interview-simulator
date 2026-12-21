"""Máquina de estados da entrevista em LangGraph.

Cada `invoke` processa UM passo e termina, pois a entrevista precisa esperar o
candidato. Quem chama (a sessão) reinvoca o grafo a cada nova resposta.

    START ─┬─ phase=start ──────────► plan_interview ─► open_interview ─► END
           └─ phase=awaiting_answer ► evaluate_answer ─┬─► follow_up ─────► END
                                                       ├─► next_question ─► END
                                                       └─► finalize ──────► END

`plan_interview` extrai o perfil e planeja perguntas usando documentos da vaga/currículo.
Sem documentos, essa etapa é ignorada para iniciar diretamente pelo cargo e nível.
"""

import logging
from typing import Any, Literal

from langgraph.graph import END, START, StateGraph

from interview_sim.agents import Coach, Evaluator, Interviewer, Planner
from interview_sim.config import Settings
from interview_sim.graph.state import InterviewState
from interview_sim.llm import LLMClient
from interview_sim.schemas import PlannedQuestion, Turn

logger = logging.getLogger(__name__)

Update = dict[str, Any]


def route_entry(state: InterviewState) -> Literal["plan_interview", "evaluate_answer"]:
    return "plan_interview" if state["phase"] == "start" else "evaluate_answer"


def route_after_evaluation(
    state: InterviewState,
) -> Literal["follow_up", "next_question", "finalize"]:
    config = state["config"]
    last = state["evaluations"][-1]
    can_follow_up = state["followups_for_current"] < config.max_followups
    if last.needs_followup and can_follow_up and not last.injection_suspected:
        return "follow_up"
    if state["question_count"] >= config.max_questions:
        return "finalize"
    return "next_question"


def planned_question_at(state: InterviewState, index: int) -> PlannedQuestion | None:
    """Pergunta planejada para a posição `index` (0-based), ou None se o plano acabou."""
    plan = state["plan"]
    return plan[index] if index < len(plan) else None


def build_graph(llm: LLMClient, settings: Settings) -> Any:
    interviewer = Interviewer(llm, settings.interviewer_model)
    planner = Planner(llm, settings.planner_model)
    evaluator = Evaluator(llm, settings.evaluator_model)
    coach = Coach(llm, settings.coach_model)

    def plan_interview(state: InterviewState) -> Update:
        config = state["config"]
        if not planner.has_documents(config):
            return {"profile": None, "plan": []}
        try:
            profile = planner.build_profile(config)
            plan = planner.plan(config, profile)
        except Exception:
            logger.exception("Falha ao planejar a entrevista; seguindo sem plano.")
            return {"profile": None, "plan": []}
        return {"profile": profile, "plan": plan}

    def open_interview(state: InterviewState) -> Update:
        question = interviewer.open(state["config"], planned_question_at(state, 0))
        return {
            "transcript": [*state["transcript"], Turn(role="interviewer", content=question)],
            "question_count": 1,
            "followups_for_current": 0,
            "phase": "awaiting_answer",
        }

    def evaluate_answer(state: InterviewState) -> Update:
        transcript = state["transcript"]
        answer = transcript[-1].content
        question = next(t.content for t in reversed(transcript) if t.role == "interviewer")
        evaluation = evaluator.evaluate(state["config"], question, answer)
        return {"evaluations": [*state["evaluations"], evaluation]}

    def follow_up(state: InterviewState) -> Update:
        text = interviewer.follow_up(state["config"], state["transcript"], state["evaluations"][-1])
        return {
            "transcript": [*state["transcript"], Turn(role="interviewer", content=text)],
            "followups_for_current": state["followups_for_current"] + 1,
            "phase": "awaiting_answer",
        }

    def next_question(state: InterviewState) -> Update:
        planned = planned_question_at(state, state["question_count"])
        text = interviewer.next_question(state["config"], state["transcript"], planned)
        return {
            "transcript": [*state["transcript"], Turn(role="interviewer", content=text)],
            "question_count": state["question_count"] + 1,
            "followups_for_current": 0,
            "phase": "awaiting_answer",
        }

    def finalize(state: InterviewState) -> Update:
        feedback = coach.final_feedback(state["config"], state["transcript"], state["evaluations"])
        return {"feedback": feedback, "phase": "done"}

    graph = StateGraph(InterviewState)
    graph.add_node("plan_interview", plan_interview)
    graph.add_node("open_interview", open_interview)
    graph.add_node("evaluate_answer", evaluate_answer)
    graph.add_node("follow_up", follow_up)
    graph.add_node("next_question", next_question)
    graph.add_node("finalize", finalize)

    graph.add_conditional_edges(START, route_entry)
    graph.add_edge("plan_interview", "open_interview")
    graph.add_conditional_edges("evaluate_answer", route_after_evaluation)
    for node in ("open_interview", "follow_up", "next_question", "finalize"):
        graph.add_edge(node, END)

    return graph.compile()
