"""Agente coach: consolida transcrição + avaliações no feedback final."""

from collections.abc import Sequence

from interview_sim.llm import LLMClient
from interview_sim.prompts import render_prompt, wrap_untrusted
from interview_sim.schemas import FinalFeedback, InterviewConfig, Turn


def format_transcript(transcript: Sequence[Turn]) -> str:
    labels = {"interviewer": "Entrevistador", "candidate": "Candidato"}
    return "\n\n".join(f"{labels[t.role]}: {t.content}" for t in transcript)


class Coach:
    def __init__(self, llm: LLMClient, model: str, knowledge_context: str = "") -> None:
        self._llm = llm
        self._model = model
        self._knowledge_context = knowledge_context

    def final_feedback(
        self,
        config: InterviewConfig,
        transcript: Sequence[Turn],
    ) -> FinalFeedback:
        system = render_prompt(
            "coach_v1",
            role=config.role,
            level=config.level.value,
            language=config.language,
            knowledge_context=self._knowledge_context,
        )
        content = (
            wrap_untrusted(
                "job_description",
                config.job_description.strip() or "(não informada)",
            )
            + "\n\n"
            + wrap_untrusted("resume", config.resume.strip() or "(não informado)")
            + "\n\n"
            + wrap_untrusted("transcript", format_transcript(transcript))
        )
        return self._llm.generate_structured(
            system=system,
            messages=[{"role": "user", "content": content}],
            schema=FinalFeedback,
            model=self._model,
            max_tokens=4096,
        )
