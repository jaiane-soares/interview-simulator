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
    max_questions: int = Field(default=5, ge=1, le=15)
    max_followups: int = Field(default=1, ge=0, le=3, description="Follow-ups por pergunta")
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