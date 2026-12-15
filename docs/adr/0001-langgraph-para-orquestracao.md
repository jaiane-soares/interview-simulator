# ADR 0001: LangGraph para orquestração dos agentes

- **Status:** aceita
- **Data:** 2026-12-15

## Contexto

A entrevista é um fluxo com estado e ramificações: abertura, pergunta, avaliação,
decisão entre follow-up, próxima pergunta ou encerramento, e feedback final.
Um único prompt longo não deixa explícito o fluxo e dificulta testes e evals por etapa.

## Decisão

Modelar a entrevista como grafo de estados em **LangGraph**, com três agentes
especializados (entrevistador, avaliador, coach) atrás de um protocolo `LLMClient`.

## Alternativas consideradas

- **Prompt único:** simples, mas sem separação entre quem conduz e quem avalia.
- **CrewAI:** bom para papéis colaborativos, mas com menos controle sobre o roteamento
  condicional que a entrevista exige.
- **Loop manual em Python:** mais simples, porém sem a visualização e as garantias de
  um grafo explícito.

## Consequências

- (+) Roteamento testável isoladamente (`route_after_evaluation`).
- (+) Cada agente pode usar um modelo diferente (custo x qualidade).
- (−) Dependência adicional e curva de aprendizado do LangGraph.
