"""Máquina de estados da entrevista em LangGraph.

Cada `invoke` processa UM passo e termina, pois a entrevista precisa esperar o
candidato. Quem chama (a sessão) reinvoca o grafo a cada nova resposta.

    START ─┬─ phase=start ──────────► open_interview ─► END
           └─ phase=awaiting_answer ► evaluate_answer ─┬─► follow_up ─────► END
                                                       ├─► next_question ─► END
                                                       └─► finalize ──────► END
"""

from typing import Any, Literal

from langgraph.graph import END, START, StateGraph

from interview_sim.agents import Coach, Evaluator, Interviewer
from interview_sim.config import Settings
from interview_sim.graph.state import InterviewState
from interview_sim.llm import LLMClient
from interview_sim.schemas import Turn

Update = dict[str, Any]


def route_entry(state: InterviewState) -> Literal["open_interview", "evaluate_answer"]:
    return "open_interview" if state["phase"] == "start" else "evaluate_answer"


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


def build_graph(llm: LLMClient, settings: Settings) -> Any:
    interviewer = Interviewer(llm, settings.interviewer_model)
    evaluator = Evaluator(llm, settings.evaluator_model)
    coach = Coach(llm, settings.coach_model)

    def open_interview(state: InterviewState) -> Update:
        question = interviewer.open(state["config"])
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
        text = interviewer.next_question(state["config"], state["transcript"])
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
    graph.add_node("open_interview", open_interview)
    graph.add_node("evaluate_answer", evaluate_answer)
    graph.add_node("follow_up", follow_up)
    graph.add_node("next_question", next_question)
    graph.add_node("finalize", finalize)

    graph.add_conditional_edges(START, route_entry)
    graph.add_conditional_edges("evaluate_answer", route_after_evaluation)
    for node in ("open_interview", "follow_up", "next_question", "finalize"):
        graph.add_edge(node, END)

    return graph.compile()
