"""Fachada de alto nível usada pela UI e pela API."""

from typing import Any

from interview_sim.config import Settings, get_settings
from interview_sim.graph.state import InterviewState, initial_state
from interview_sim.graph.workflow import build_graph
from interview_sim.knowledge import retrieve_guide, retrieve_questions
from interview_sim.llm import LLMClient, OllamaLLM
from interview_sim.schemas import FinalFeedback, InterviewConfig, Turn


class InterviewSession:
    def __init__(
        self,
        config: InterviewConfig,
        llm: LLMClient | None = None,
        settings: Settings | None = None,
    ) -> None:
        settings = settings or get_settings()
        client: LLMClient = llm or OllamaLLM(
            settings.ollama_api_key,
            settings.ollama_base_url,
        )
        knowledge_context = retrieve_guide(config.level, config.role)
        questions = retrieve_questions(config.level, config.role)
        self._graph: Any = build_graph(client, settings, knowledge_context, questions)
        self.state: InterviewState = initial_state(config)

    @property
    def transcript(self) -> list[Turn]:
        return self.state["transcript"]

    @property
    def finished(self) -> bool:
        return self.state["phase"] == "done"

    @property
    def feedback(self) -> FinalFeedback | None:
        return self.state["feedback"]

    def start(self) -> str:
        """Inicia a entrevista e devolve a primeira fala do entrevistador."""
        self.state = self._graph.invoke(self.state)
        return self.transcript[-1].content

    def answer(self, text: str) -> str | None:
        """Registra a resposta. Devolve a próxima fala, ou None se a entrevista acabou."""
        if self.state["phase"] != "awaiting_answer":
            raise RuntimeError("A entrevista não está aguardando uma resposta.")
        transcript = [*self.state["transcript"], Turn(role="candidate", content=text)]
        self.state = self._graph.invoke({**self.state, "transcript": transcript})
        return None if self.finished else self.transcript[-1].content
