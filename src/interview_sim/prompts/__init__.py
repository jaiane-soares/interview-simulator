"""Carregamento de prompts versionados (arquivos .md ao lado deste módulo)."""

import re
from pathlib import Path

_DIR = Path(__file__).parent
_PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")


def load_prompt(name: str) -> str:
    return (_DIR / f"{name}.md").read_text(encoding="utf-8")


def render_prompt(name: str, **variables: str) -> str:
    """Substitui `{{chave}}` pelos valores. Placeholders sem valor levantam erro.

    A substituição é feita em UMA passada sobre o template: o conteúdo inserido
    (currículo, vaga) nunca é reinterpretado, então `{{x}}` dentro dele é só texto.
    """
    template = load_prompt(name)
    missing = set(_PLACEHOLDER.findall(template)) - variables.keys()
    if missing:
        raise KeyError(f"Variáveis sem valor no prompt {name!r}: {sorted(missing)}")
    return _PLACEHOLDER.sub(lambda m: variables[m.group(1)], template)


def wrap_untrusted(tag: str, text: str) -> str:
    """Envolve texto não confiável em `<tag>` e impede que ele feche a tag por conta própria.

    Currículo, vaga e respostas do candidato são DADOS. Sem isto, um texto com
    `</candidate_answer>` poderia "sair" do bloco e se passar por instrução.
    """
    safe = re.sub(rf"<\s*(/?)\s*{re.escape(tag)}", r"<\\\1" + tag, text, flags=re.IGNORECASE)
    return f"<{tag}>\n{safe}\n</{tag}>"
