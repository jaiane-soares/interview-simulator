"""Interview state machine using reviewed questions and final AI feedback."""

from typing import Any, Literal

from langgraph.graph import END, START, StateGraph

from interview_sim.agents import Coach, Interviewer
from interview_sim.config import Settings
from interview_sim.graph.state import InterviewState
from interview_sim.llm import LLMClient
from interview_sim.schemas import Turn

Update = dict[str, Any]


def route_entry(
    state: InterviewState,
    curated_questions: list[str],
) -> Literal["open_interview", "next_question", "finalize"]:
    if state["phase"] == "start":
        return "open_interview"
    question_limit = min(state["config"].max_questions, len(curated_questions))
    if not curated_questions:
        question_limit = state["config"].max_questions
    return "finalize" if state["question_count"] >= question_limit else "next_question"


def build_graph(
    llm: LLMClient,
    settings: Settings,
    knowledge_context: str = "",
    questions: list[str] | None = None,
) -> Any:
    curated_questions = questions or []
    interviewer = Interviewer(llm, settings.interviewer_model, knowledge_context)
    coach = Coach(llm, settings.coach_model, knowledge_context)

    def open_interview(state: InterviewState) -> Update:
        question = curated_questions[0] if curated_questions else interviewer.open(state["config"])
        return {
            "transcript": [*state["transcript"], Turn(role="interviewer", content=question)],
            "question_count": 1,
            "phase": "awaiting_answer",
        }

    def next_question(state: InterviewState) -> Update:
        question_index = state["question_count"]
        text = (
            curated_questions[question_index]
            if question_index < len(curated_questions)
            else interviewer.next_question(state["config"], state["transcript"])
        )
        return {
            "transcript": [*state["transcript"], Turn(role="interviewer", content=text)],
            "question_count": state["question_count"] + 1,
            "phase": "awaiting_answer",
        }

    def finalize(state: InterviewState) -> Update:
        feedback = coach.final_feedback(state["config"], state["transcript"])
        return {"feedback": feedback, "phase": "done"}

    graph = StateGraph(InterviewState)
    graph.add_node("open_interview", open_interview)
    graph.add_node("next_question", next_question)
    graph.add_node("finalize", finalize)

    graph.add_conditional_edges(START, lambda state: route_entry(state, curated_questions))
    for node in ("open_interview", "next_question", "finalize"):
        graph.add_edge(node, END)

    return graph.compile()
