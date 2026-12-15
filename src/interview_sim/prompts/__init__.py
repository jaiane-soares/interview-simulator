"""Carregamento de prompts versionados (arquivos .md ao lado deste módulo)."""

from pathlib import Path

_DIR = Path(__file__).parent


def load_prompt(name: str) -> str:
    return (_DIR / f"{name}.md").read_text(encoding="utf-8")


def render_prompt(name: str, **variables: str) -> str:
    """Substitui `{{chave}}` pelos valores. Chaves ausentes levantam erro."""
    text = load_prompt(name)
    for key, value in variables.items():
        text = text.replace("{{" + key + "}}", value)
    if "{{" in text:
        start = text.index("{{")
        raise KeyError(f"Variável sem valor no prompt {name!r}: {text[start : start + 30]!r}")
    return text
