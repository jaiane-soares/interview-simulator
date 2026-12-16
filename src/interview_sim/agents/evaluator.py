"""Agente avaliador (LLM-as-judge): pontua uma resposta contra a rubrica."""

from interview_sim.llm import LLMClient
from interview_sim.prompts import render_prompt
from interview_sim.schemas import AnswerEvaluation, InterviewConfig
from interview_sim.prompts import render_prompt, wrap_untrusted

class Evaluator:
    def __init__(self, llm: LLMClient, model: str) -> None:
        self._llm = llm
        self._model = model

    def evaluate(self, config: InterviewConfig, question: str, answer: str) -> AnswerEvaluation:
        system = render_prompt("evaluator_v1", role=config.role, level=config.level.value)
        content = (
           f"<question>\n{question}\n</question>\n\n" + wrap_untrusted("candidate_answer", answer)
        )
        return self._llm.generate_structured(
            system=system,
            messages=[{"role": "user", "content": content}],
            schema=AnswerEvaluation,
            model=self._model,
        )
