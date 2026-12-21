# Interview Simulator

Simulador de entrevistas com **agentes de IA**. Um entrevistador conduz a conversa,
um avaliador (LLM-as-judge) pontua cada resposta contra uma rubrica e um coach gera
um **feedback final estruturado** com evidências, pontos fortes e plano de estudo.

> Status: **v0.1 (MVP)**. Veja o [roadmap](#roadmap).

## Arquitetura

```mermaid
flowchart TD
    S([START]) -->|início| P[plan_interview<br/>Agente planejador]
    P --> O[open_interview<br/>Agente entrevistador]
    S -->|resposta do candidato| E[evaluate_answer<br/>Agente avaliador]
    E -->|resposta vaga| F[follow_up]
    E -->|ok| N[next_question]
    E -->|limite de perguntas| Z[finalize<br/>Agente coach]
    O --> X([aguarda candidato])
    F --> X
    N --> X
    Z --> D([feedback final])
```

| Agente | Responsabilidade | Prompt |
|---|---|---|
| Planejador | Extrai o perfil da vaga/currículo e organiza as perguntas | `prompts/profile_extractor_v1.md`, `prompts/question_planner_v1.md` |
| Entrevistador | Conduz a conversa, adapta persona e nível | `prompts/interviewer_v2.md` |
| Avaliador | Pontua cada resposta (rubrica de 4 critérios, saída estruturada) | `prompts/evaluator_v1.md` |
| Coach | Consolida tudo no feedback final com evidências | `prompts/coach_v1.md` |

Decisões de design ficam em [`docs/adr`](docs/adr).

## Destaques técnicos

- **Multi-agente com máquina de estados** (LangGraph), roteamento condicional testado.
- **Saída JSON** orientada por schema Pydantic e validada após a geração.
- **Rubrica com âncoras de nota** e evidência obrigatória por critério.
- **Guardrail contra prompt injection**: o avaliador sinaliza tentativas de manipulação
  e o fluxo não recompensa a resposta.
- **Provedor abstraído** (`LLMClient`): troque o modelo por agente via `.env`.
- **Ollama local**: usa `qwen2.5:3b` por padrão; os dados enviados à IA ficam no serviço
  local do Ollama.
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
O Ollama precisa estar aberto e o modelo baixado. Para usar outro modelo, configure as
variáveis `INTERVIEWER_MODEL`, `PLANNER_MODEL`, `EVALUATOR_MODEL` e `COACH_MODEL` no `.env`.
Currículos e respostas são enviados ao serviço local do Ollama para processamento.
Sem currículo ou descrição da vaga, o planejamento é pulado e a entrevista começa direto
pelo cargo e nível informados.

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
