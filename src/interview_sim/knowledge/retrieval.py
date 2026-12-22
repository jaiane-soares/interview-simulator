"""Select the Markdown guide section matching an interview's level and role."""

from importlib.resources import files

from interview_sim.schemas import JobRole, Level

_LEVEL_SECTION = "Expectativas do nível"
_QUESTION_PREFIX = "- Pergunta "
_OPENING_QUESTION_PREFIX = "- Pergunta inicial: "


def _read_sections(level: Level) -> dict[str, list[str]]:
    guide_path = files("interview_sim.knowledge").joinpath("levels", f"{level.value}.md")
    sections: dict[str, list[str]] = {}
    current_section: str | None = None

    for line in guide_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            current_section = line[3:].strip()
            sections[current_section] = []
        elif current_section is not None:
            sections[current_section].append(line)

    return sections


def retrieve_guide(level: Level, role: str) -> str:
    guide_path = files("interview_sim.knowledge").joinpath("levels", f"{level.value}.md")
    sections = _read_sections(level)
    level_context = sections.get(_LEVEL_SECTION)
    if level_context is None:
        raise ValueError(f"O guia {guide_path.name} não contém a seção {_LEVEL_SECTION!r}.")

    if role in {job_role.value for job_role in JobRole}:
        role_context = sections.get(role)
        if role_context is None:
            raise ValueError(f"O guia {guide_path.name} não contém a seção {role!r}.")
        role_text = "\n".join(line for line in role_context if not _is_question_line(line)).strip()
    else:
        role_text = (
            f"Não há guia específico para {role!r}. Use somente a expectativa geral deste nível "
            "e não presuma tecnologias ou responsabilidades específicas do cargo."
        )

    level_text = "\n".join(level_context).strip()
    return (
        f"Expectativas para o nível {level.value}:\n"
        f"{level_text}\n\n"
        f"Referência para {role}:\n{role_text}"
    )


def retrieve_opening_question(level: Level, role: str) -> str | None:
    questions = retrieve_questions(level, role)
    return questions[0] if questions else None


def retrieve_questions(level: Level, role: str) -> list[str]:
    if role not in {job_role.value for job_role in JobRole}:
        return []

    role_section = _read_sections(level).get(role)
    if role_section is None:
        raise ValueError(f"O guia do nível {level.value} não contém a seção {role!r}.")

    questions = [_extract_question(line) for line in role_section if _is_question_line(line)]
    if not questions:
        raise ValueError(f"O guia do nível {level.value} não contém perguntas para {role!r}.")
    if any(not question.endswith("?") for question in questions):
        raise ValueError(f"Todas as perguntas do guia para {role!r} devem terminar com '?'.")
    if len(questions) != len(set(questions)):
        raise ValueError(f"O guia para {role!r} contém perguntas repetidas.")
    return questions


def _is_question_line(line: str) -> bool:
    return line.startswith(_OPENING_QUESTION_PREFIX) or line.startswith(_QUESTION_PREFIX)


def _extract_question(line: str) -> str:
    if line.startswith(_OPENING_QUESTION_PREFIX):
        question = line.removeprefix(_OPENING_QUESTION_PREFIX)
    else:
        _, _, question = line.partition(":")
    return question.strip().strip('"')
