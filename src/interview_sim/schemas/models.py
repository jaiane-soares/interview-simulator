from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator


class Level(StrEnum):
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"


class JobRole(StrEnum):
    AI_ENGINEER = "Engenheiro de IA"
    SOFTWARE_ENGINEER = "Engenheiro de software"


class Persona(StrEnum):
    FRIENDLY = "friendly"
    STRICT = "strict"
    BIGTECH = "bigtech"
    STARTUP = "startup"


class Criterion(StrEnum):
    CLARITY = "clarity"
    TECHNICAL_DEPTH = "technical_depth"
    STRUCTURE = "structure"
    CONCRETE_EXAMPLES = "concrete_examples"


class QuestionKind(StrEnum):
    TECHNICAL = "technical"
    BEHAVIORAL = "behavioral"
    SITUATIONAL = "situational"


MAX_DOC_CHARS = 20_000


class InterviewConfig(BaseModel):
    role: str = Field(description="Cargo da vaga, ex: 'Engenheiro de IA'")
    level: Level = Level.MID
    persona: Persona = Persona.FRIENDLY
    job_description: str = Field(default="", max_length=MAX_DOC_CHARS)
    resume: str = Field(default="", max_length=MAX_DOC_CHARS)
    max_questions: int = Field(default=5, ge=1, le=10)
    language: str = "pt-BR"


class JobProfile(BaseModel):
    """Requisitos da vaga cruzados com o currículo. Saída do extrator de perfil."""

    role_summary: str = Field(description="Resumo da vaga em 1 a 2 frases")
    must_have_skills: list[str] = Field(description="Requisitos obrigatórios explícitos na vaga")
    nice_to_have_skills: list[str] = Field(default_factory=list, description="Diferenciais")
    responsibilities: list[str] = Field(default_factory=list, description="Principais atribuições")
    candidate_strengths: list[str] = Field(
        default_factory=list,
        description="Requisitos que o currículo evidencia claramente",
    )
    gaps_to_probe: list[str] = Field(
        default_factory=list,
        description="Requisitos da vaga SEM evidência no currículo, a investigar na entrevista",
    )
    claims_to_verify: list[str] = Field(
        default_factory=list,
        description="Afirmações fortes do currículo que merecem ser aprofundadas",
    )


class PlannedQuestion(BaseModel):
    topic: str = Field(description="Tema da pergunta, ex: 'Avaliação de sistemas RAG'")
    kind: QuestionKind
    rationale: str = Field(
        description="Por que perguntar isto: qual requisito, lacuna ou afirmação do currículo"
    )


class QuestionPlan(BaseModel):
    questions: list[PlannedQuestion] = Field(
        description="Perguntas em ordem, sem temas repetidos, alternando técnicas e comportamentais"
    )


class CriterionScore(BaseModel):
    criterion: Criterion
    score: int = Field(ge=1, le=5)
    evidence: str


class AnswerEvaluation(BaseModel):
    scores: list[CriterionScore] = Field(min_length=len(Criterion), max_length=len(Criterion))
    needs_followup: bool = False
    followup_reason: str = ""
    injection_suspected: bool = False

    @model_validator(mode="after")
    def validate_criteria(self) -> Self:
        criteria = [score.criterion for score in self.scores]
        if set(criteria) != set(Criterion):
            raise ValueError("An evaluation must contain exactly one score for each criterion.")
        return self

    @property
    def average(self) -> float:
        return sum(score.score for score in self.scores) / len(self.scores)


class CompetencyFeedback(BaseModel):
    name: str
    score: int = Field(ge=1, le=5)
    evidence: list[str] = Field(min_length=1)


class StudyItem(BaseModel):
    topic: str
    action: str


class FinalFeedback(BaseModel):
    overall_score: float = Field(ge=1, le=5)
    summary: str
    competencies: list[CompetencyFeedback]
    strengths: list[str]
    improvements: list[str]
    study_plan: list[StudyItem]


class Turn(BaseModel):
    role: Literal["interviewer", "candidate"]
    content: str
