"""Agentes de preparação: extraem o perfil da vaga e planejam as perguntas."""

from interview_sim.llm import LLMClient
from interview_sim.prompts import render_prompt, wrap_untrusted
from interview_sim.schemas import InterviewConfig, JobProfile, PlannedQuestion, QuestionPlan

NO_DOCUMENT = "(não informado)"


class Planner:
    def __init__(self, llm: LLMClient, model: str, knowledge_context: str = "") -> None:
        self._llm = llm
        self._model = model
        self._knowledge_context = knowledge_context

    @staticmethod
    def has_documents(config: InterviewConfig) -> bool:
        return bool(config.job_description.strip() or config.resume.strip())

    def build_profile(self, config: InterviewConfig) -> JobProfile:
        system = render_prompt(
            "profile_extractor_v1",
            role=config.role,
            level=config.level.value,
            language=config.language,
            knowledge_context=self._knowledge_context,
        )
        content = (
            wrap_untrusted("job_description", config.job_description.strip() or NO_DOCUMENT)
            + "\n\n"
            + wrap_untrusted("resume", config.resume.strip() or NO_DOCUMENT)
        )
        return self._llm.generate_structured(
            system=system,
            messages=[{"role": "user", "content": content}],
            schema=JobProfile,
            model=self._model,
        )

    def plan(self, config: InterviewConfig, profile: JobProfile | None) -> list[PlannedQuestion]:
        system = render_prompt(
            "question_planner_v1",
            role=config.role,
            level=config.level.value,
            language=config.language,
            n=str(config.max_questions),
            knowledge_context=self._knowledge_context,
        )
        profile_json = profile.model_dump_json(indent=2) if profile else "{}"
        plan = self._llm.generate_structured(
            system=system,
            messages=[{"role": "user", "content": wrap_untrusted("job_profile", profile_json)}],
            schema=QuestionPlan,
            model=self._model,
        )
        return plan.questions[: config.max_questions]
