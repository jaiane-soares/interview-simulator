# Evals

Esta pasta guardará a avaliação da **qualidade do avaliador (LLM-as-judge)**. Entra na fase 3.

Plano:

1. `dataset.jsonl`: 20-30 respostas de exemplo (boas, médias, ruins) com notas "ouro"
   atribuídas por você, por critério da rubrica.
2. `run_judge_eval.py`: roda o avaliador sobre o dataset e mede a concordância com as
   notas ouro (erro médio absoluto e correlação).
3. Rodar a cada mudança de prompt (`evaluator_vN.md`) e registrar o resultado em
   `docs/prompt-changelog.md`.

Formato sugerido de cada linha do dataset:

```json
{"role": "Engenheiro de IA", "level": "mid", "question": "...", "answer": "...",
 "gold": {"clarity": 4, "technical_depth": 3, "structure": 4, "concrete_examples": 2}}
```
