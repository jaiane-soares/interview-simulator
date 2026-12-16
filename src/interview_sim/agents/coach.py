"""Agente coach: consolida transcrição + avaliações no feedback final."""

from collections.abc import Sequence
from interview_sim.prompts import render_prompt, wrap_untrusted

from interview_sim.llm import LLMClient
from interview_sim.prompts import render_prompt
from interview_sim.schemas import AnswerEvaluation, FinalFeedback, InterviewConfig, Turn


def format_transcript(transcript: Sequence[Turn]) -> str:
    labels = {"interviewer": "Entrevistador", "candidate": "Candidato"}
    return "\n\n".join(f"{labels[t.role]}: {t.content}" for t in transcript)


class Coach:
    def __init__(self, llm: LLMClient, model: str) -> None:
        self._llm = llm
        self._model = model

    def final_feedback(
        self,
        config: InterviewConfig,
        transcript: Sequence[Turn],
        evaluations: Sequence[AnswerEvaluation],
    ) -> FinalFeedback:
        system = render_prompt(
            "coach_v1",
            role=config.role,
            level=config.level.value,
            language=config.language,
        )
        evals = "\n".join(
            f"Resposta {i}: " + e.model_dump_json() for i, e in enumerate(evaluations, start=1)
        )
        content = (
           wrap_untrusted("transcript", format_transcript(transcript))
            + "\n\n"
            + f"<per_answer_evaluations>\n{evals}\n</per_answer_evaluations>"
        )
        return self._llm.generate_structured(
            system=system,
            messages=[{"role": "user", "content": content}],
            schema=FinalFeedback,
            model=self._model,
            max_tokens=4096,
        )
