# Interview Simulator

Simulador de entrevistas com roteiros revisados por cargo e nível. Ao final, a IA avalia
a entrevista e gera um **feedback estruturado** com evidências, pontos fortes e plano de estudo.

> Status: **v0.1 (MVP)**. Veja o [roadmap](#roadmap).

## Arquitetura

```mermaid
flowchart TD
    S([START]) --> O[open_interview<br/>Pergunta do guia Markdown]
    S -->|resposta do candidato| N[next_question<br/>Pergunta do guia Markdown]
    S -->|última resposta| Z[finalize<br/>Avaliação e feedback por IA]
    O --> X([aguarda candidato])
    N --> X
    Z --> D([feedback final])
```

| Componente | Responsabilidade | Fonte |
|---|---|---|
| Banco de perguntas | Seleciona roteiro pelo cargo e nível | `knowledge/levels/*.md` |
| Avaliador e coach | Avalia a transcrição completa uma vez ao final e gera feedback com evidências | `prompts/coach_v1.md` |

Decisões de design ficam em [`docs/adr`](docs/adr).

## Destaques técnicos

- **Máquina de estados** (LangGraph): respostas não aguardam inferência do modelo.
- **Saída JSON** orientada por schema Pydantic e validada após a geração.
- **Rubrica com âncoras de nota** e evidência obrigatória por critério.
- **Guardrail contra prompt injection**: a transcrição é tratada como dado não confiável
  durante a avaliação final.
- **Provedor abstraído** (`LLMClient`): configure o modelo do feedback final via `.env`.
- **Ollama local**: usa `qwen2.5:3b` por padrão; os dados enviados à IA ficam no serviço
  local do Ollama.
- **Perguntas revisadas por cargo e nível**: sem avaliação ou aprofundamentos gerados entre
  respostas; o modelo avalia a entrevista e gera o feedback uma única vez no final.
- **Testes determinísticos** com LLM falso (sem rede, sem custo).

## Como rodar

Requisitos: Python 3.12+ e [uv](https://docs.astral.sh/uv/).

```bash
uv sync --all-groups
ollama pull qwen2.5:3b
cp .env.example .env        # a chave não é necessária para o Ollama local
uv run pre-commit install

# Interface (Streamlit)
uv run streamlit run src/interview_sim/ui/app.py

# API (FastAPI)
uv run uvicorn interview_sim.api.main:app --reload
```

Por padrão, o app usa `http://localhost:11434/api` e o modelo local `qwen2.5:3b`.
O Ollama precisa estar aberto e o modelo baixado. Currículos e respostas são enviados ao
serviço local para avaliação e feedback. As perguntas são recuperadas deterministicamente
dos guias Markdown em `src/interview_sim/knowledge/levels` conforme o cargo e nível. A IA
ainda pode levar tempo no encerramento ou cometer erros; os guias evitam perguntas
improvisadas, mas não eliminam totalmente alucinações.

## Desenvolvimento

```bash
uv run ruff check . && uv run ruff format .
uv run mypy
uv run pytest
```

Convenção de commits: [Conventional Commits](https://www.conventionalcommits.org/)
(`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`).

## Roadmap

- [x] **v0.1** Entrevistador + avaliador + coach, grafo, UI e API básicas
- [ ] **v0.2** Upload de currículo (PDF) e vaga → perguntas sob medida; streaming (SSE)
- [ ] **v0.3** Evals do avaliador (dataset ouro), Langfuse, comparação de modelos
- [ ] **v0.4** Memória entre sessões, voz, deploy público

## Checklist para fechar o MVP

- [x] Grafo LangGraph com estados e roteamento condicional
- [x] Entrevistador, avaliador com rubrica e coach
- [x] Saídas estruturadas validadas com Pydantic
- [x] Interface Streamlit básica
- [x] API FastAPI básica com sessões em memória
- [x] Guardrail contra tentativas de prompt injection
- [x] Testes determinísticos com LLM falso
- [x] Workflow de CI com Ruff, mypy e pytest
- [ ] Upload de currículo em PDF end-to-end na UI e na API
- [ ] Streaming das respostas da IA (SSE)
- [x] Corrigir os checks locais de lint e formatação
- [x] Definir e validar o ambiente de execução com Python 3.12 no Windows

## Limitações conhecidas

- Sessões vivem em memória (somem ao reiniciar a API).
- O avaliador ainda não foi calibrado contra notas humanas (fase 3).
